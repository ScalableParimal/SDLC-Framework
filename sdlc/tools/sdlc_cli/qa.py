"""Opt-in QA integration: defects, cases, plans, runs, metrics and readiness."""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import json
import re
import sys
from collections.abc import Iterator

from . import baseline_records, change_control, seams, state_store, verification_runner
from .core import (
    QA_CASE_LEVELS, QA_CASE_PRIORITIES, QA_CASE_TYPES, QA_COMMAND_RESULTS, QA_CRITERION_ID,
    QA_DATA_KINDS, QA_DEFECT_PRIORITIES, QA_DEFECT_SEVERITIES, QA_DEFECT_STATUSES,
    QA_DEFECT_TRANSITIONS, QA_FILENAME, QA_LOCK_FILENAME, QA_MANUAL_RESULTS,
    QA_OBSERVABLE_OUTCOME, QA_PLAN_FIELDS, QA_READINESS_BOUNDARIES, QA_READINESS_CHECKS,
    QA_REGRESSION_TIERS, QA_RELEASE_PHASES, QA_RETEST_STATUSES, QA_ROOT_CAUSES,
    QA_SCENARIO_HINTS, QA_SCOPE_LABEL, QA_SESSION_PREFIX, QA_SESSION_RESULTS, QA_VERSION,
    REQ_VERIFICATION_METHODS, SdlcError, STATE_DIR, VAGUE_REQ_TERMS,
)


def read_qa_state(s: state_store.Store) -> dict:
    path = s.project_path(f"{STATE_DIR}/{QA_FILENAME}")
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"version": QA_VERSION, "enabled": False, "skips": []}
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"Cannot read {QA_FILENAME}: {exc}") from exc
    version = state.get("version") if isinstance(state, dict) else None
    if type(version) is not int or version != QA_VERSION:
        raise SdlcError(f"{QA_FILENAME} must contain a supported QA state version (version {QA_VERSION}).")
    if type(state.get("enabled")) is not bool:
        raise SdlcError(f"{QA_FILENAME} must contain a boolean enabled flag.")
    return state


def load_qa(s: state_store.Store) -> dict:
    state = read_qa_state(s)
    if not isinstance(state.get("skips"), list):
        raise SdlcError(f"{QA_FILENAME} must contain a skips list.")
    for index, record in enumerate(state["skips"], 1):
        if (
            not isinstance(record, dict)
            or any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("step", "by", "at")
            )
            or record.get("status") != "skipped"
            or ("reason" in record and (
                not isinstance(record["reason"], str) or not record["reason"].strip()
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} skip record {index} is invalid.")
        try:
            timestamp = _dt.datetime.fromisoformat(record["at"])
        except ValueError as exc:
            raise SdlcError(f"{QA_FILENAME} skip record {index} has an invalid timestamp.") from exc
        if timestamp.utcoffset() != _dt.timedelta(0):
            raise SdlcError(f"{QA_FILENAME} skip record {index} must have a UTC timestamp.")
    return state


@contextlib.contextmanager
def qa_write_lock(s: state_store.Store) -> Iterator[None]:
    lock = s.project_path(f"{STATE_DIR}/{QA_LOCK_FILENAME}")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as exc:
        raise SdlcError(
            "QA state is locked. Retry after the other QA write finishes; if it was interrupted, "
            f"confirm no QA writer is active before removing {STATE_DIR}/{QA_LOCK_FILENAME}."
        ) from exc
    except OSError as exc:
        raise SdlcError(f"Cannot lock QA state: {exc}") from exc
    try:
        yield
    finally:
        try:
            lock.unlink()
        except OSError as exc:
            raise SdlcError(f"Cannot release the QA state lock: {exc}") from exc


def save_qa(s: state_store.Store, state: dict, event: str, **details) -> None:
    s.project_path(f"{STATE_DIR}/{QA_FILENAME}.tmp")
    try:
        s._save(QA_FILENAME, state)
    except OSError as exc:
        raise SdlcError(f"Cannot write {QA_FILENAME}: {exc}") from exc
    try:
        s.log(event, **details)
    except OSError as exc:
        raise SdlcError(
            f"{QA_FILENAME} was saved, but the audit event could not be written. "
            f"Check history.jsonl permissions and inspect QA status before retrying: {exc}"
        ) from exc


def qa_nonblank(value: str, name: str) -> str:
    value = value.strip()
    if not value:
        raise SdlcError(f"Provide a non-empty value for {name}.")
    return value


def qa_short_text(value: str, name: str, description: str) -> str:
    value = qa_nonblank(value, name)
    if len(value) > 300 or not value.isprintable():
        raise SdlcError(f"{name} must be a concise single-line redacted {description} (up to 300 characters).")
    return value


def qa_integration_label(state: dict) -> str:
    if not state["enabled"]:
        return "disabled"
    return "enabled (selected strict checks)" if any(qa_strict_checks(state).values()) else "enabled (advisory)"


def cmd_qa_status(args) -> int:
    state = load_qa(state_store.open_store(args))
    strict = qa_strict_checks(state)
    print(f"QA integration: {qa_integration_label(state)}")
    print("Explicit QA commands remain available on demand.")
    for boundary in QA_READINESS_BOUNDARIES:
        if strict.get(boundary):
            print(f"Strict at {boundary}: {', '.join(strict[boundary])}{'' if state['enabled'] else ' (inactive)'}")
    print(f"Recorded skips: {len(state['skips'])}")
    for record in state["skips"]:
        reason = f"; reason: {record['reason']!r}" if "reason" in record else ""
        print(f"  {record['at']} {record['step']!r}: skipped by {record['by']!r}{reason}")
    return 0


def cmd_qa_configure(args) -> int:
    s = state_store.open_store(args)
    by = qa_nonblank(args.by, "--by")
    enabled = args.action == "enable"
    seams.confirm_human("ENABLE QA" if enabled else "DISABLE QA")
    with qa_write_lock(s):
        state = load_qa(s)
        if state["enabled"] == enabled:
            raise SdlcError(f"QA integration is already {'enabled' if enabled else 'disabled'}.")
        state["enabled"] = enabled
        label = qa_integration_label(state)
        save_qa(s, state, f"qa-{args.action}", enabled=enabled, by=by)
    print(f"QA integration: {label}")
    return 0


def cmd_qa_skip(args) -> int:
    s = state_store.open_store(args)
    step = qa_nonblank(args.step, "step")
    by = qa_nonblank(args.by, "--by")
    reason = qa_nonblank(args.reason, "--reason") if args.reason is not None else None
    qa_record_skip(s, step, by, reason)
    print(f"Recorded {step!r} as skipped. You can run it later; this is not a pass.")
    return 0


def qa_record_skip(s: state_store.Store, step: str, by: str, reason: str | None) -> None:
    with qa_write_lock(s):
        state = load_qa(s)
        record = {"step": step, "by": by, "at": seams.now(), "status": "skipped"}
        if reason is not None:
            record["reason"] = reason
        state["skips"].append(record)
        save_qa(s, state, "qa-skip", **record)


def qa_defects(state: dict) -> list[dict]:
    defects = state.get("defects", [])
    if not isinstance(defects, list):
        raise SdlcError(f"{QA_FILENAME} defects must be a list.")
    ids = set()
    for index, defect in enumerate(defects, 1):
        if (
            not isinstance(defect, dict)
            or any(
                not isinstance(defect.get(key), str) or not defect[key].strip()
                for key in ("id", "title", "environment", "found_build")
            )
            or not re.fullmatch(r"DEF-\d{3,}", defect["id"])
            or defect["id"] in ids
            or defect.get("severity") not in QA_DEFECT_SEVERITIES
            or defect.get("priority") not in QA_DEFECT_PRIORITIES
            or defect.get("status") not in QA_DEFECT_STATUSES
            or defect.get("root_cause") not in (*QA_ROOT_CAUSES, None)
            or any(
                not isinstance(defect.get(key), list)
                or any(not isinstance(value, str) or not value.strip() for value in defect[key])
                for key in ("requirements", "tasks", "tests")
            )
            or not isinstance(defect.get("history"), list)
            or not defect["history"]
            or any(
                not isinstance(entry, dict)
                or entry.get("status") not in QA_DEFECT_STATUSES
                or any(not isinstance(entry.get(key), str) or not entry[key].strip() for key in ("at", "by"))
                for entry in defect["history"]
            )
            or defect["history"][-1]["status"] != defect["status"]
        ):
            raise SdlcError(f"{QA_FILENAME} defect record {index} is invalid.")
        if ("release" in defect or "release_phase" in defect) and (
            not isinstance(defect.get("release"), str) or not QA_SCOPE_LABEL.fullmatch(defect["release"])
            or defect.get("release_phase") not in QA_RELEASE_PHASES
        ):
            raise SdlcError(f"{defect['id']} has an invalid declared release classification.")
        has_fix = "fixed_build" in defect or "fixer" in defect
        needs_fix = defect["status"] in ("fixed", "retest", "verified", "reopened", "closed")
        if (has_fix or needs_fix) and any(
            not isinstance(defect.get(key), str) or not defect[key].strip() for key in ("fixed_build", "fixer")
        ):
            raise SdlcError(f"{defect['id']} is missing its fixed build or declared fixer.")
        for entry in defect["history"]:
            if entry["status"] not in QA_RETEST_STATUSES.values():
                continue
            result = entry.get("result")
            if (
                not isinstance(result, str)
                or QA_RETEST_STATUSES.get(result) != entry["status"]
                or any(
                    not isinstance(entry.get(key), str) or not entry[key].strip()
                    for key in ("build", "fixed_build", "fixer")
                )
                or qa_actor_key(entry["by"]) == qa_actor_key(entry["fixer"])
            ):
                raise SdlcError(f"{defect['id']} has invalid independent retest history.")
        ids.add(defect["id"])
    return defects


def qa_defect_metadata(s: state_store.Store, state: dict, args) -> dict:
    updates = {}
    if args.title is not None:
        updates["title"] = qa_nonblank(args.title, "--title")
    for field in ("severity", "priority", "root_cause"):
        if (value := getattr(args, field)) is not None:
            updates[field] = value
    if args.release is not None or args.release_phase is not None:
        if args.release is None or args.release_phase is None:
            raise SdlcError("Supply both --release and --release-phase to classify a defect.")
        updates.update(release=qa_scope_label(args.release, "--release"), release_phase=args.release_phase)
    for arg, key, records, kind in (("req", "requirements", s.requirements, "requirement"),
                                    ("task", "tasks", s.tasks, "task")):
        if (values := getattr(args, arg)) is not None:
            updates[key] = list(dict.fromkeys(
                s.find(records, qa_nonblank(value, f"--{arg}"), kind)["id"] for value in values
            ))
    if args.test is not None:
        test_tasks = [task for task in s.tasks if task["type"] == "test"]
        refs = []
        for ref in dict.fromkeys(qa_nonblank(value, "--test").upper() for value in args.test):
            entries, kind = (qa_cases(state), "test case") if ref.startswith("TC-") else (test_tasks, "test task")
            refs.append(s.find(entries, ref, kind)["id"])
        updates["tests"] = refs
    return updates


def qa_defect_transition(defect: dict, status: str, by: str, at: str, **details: str) -> None:
    defect["status"] = status
    entry = {"status": status, "at": at, "by": by, **details}
    if status == "fixed":
        entry["build"] = defect["fixed_build"]
    defect["history"].append(entry)


def cmd_qa_defect_add(args) -> int:
    s = state_store.open_store(args)
    by = qa_nonblank(args.by, "--by")
    environment = qa_nonblank(args.environment, "--environment")
    found_build = qa_nonblank(args.found_build, "--found-build")
    with qa_write_lock(s):
        state = load_qa(s)
        metadata = qa_defect_metadata(s, state, args)
        defects = qa_defects(state)
        defect = {
            "id": state_store.next_id(defects, "DEF"),
            "environment": environment,
            "found_build": found_build,
            "requirements": [],
            "tasks": [],
            "tests": [],
            "history": [],
            **metadata,
        }
        at = seams.now()
        qa_defect_transition(defect, "new", by, at)
        defects.append(defect)
        state["defects"] = defects
        release_details = {key: metadata[key] for key in ("release", "release_phase") if key in metadata}
        save_qa(s, state, "qa-defect-add", id=defect["id"], status="new", by=by, at=at, **release_details)
    print(f"{defect['id']} -> new")
    return 0


def cmd_qa_defect_update(args) -> int:
    s = state_store.open_store(args)
    by = qa_nonblank(args.by, "--by")
    fix = {}
    if args.status == "fixed":
        if args.fixed_build is None:
            raise SdlcError("Provide --fixed-build when recording a fix.")
        fix = {"fixed_build": qa_nonblank(args.fixed_build, "--fixed-build"), "fixer": by}
    elif args.fixed_build is not None:
        raise SdlcError("--fixed-build is only accepted with --status fixed.")
    with qa_write_lock(s):
        state = load_qa(s)
        updates = {**qa_defect_metadata(s, state, args), **fix}
        defect = s.find(qa_defects(state), args.id, "QA defect")
        current = defect["status"]
        if args.status and QA_DEFECT_TRANSITIONS.get(current) != args.status:
            raise SdlcError(f"{defect['id']} cannot move from {current} to {args.status} with defect update.")
        updates = {key: value for key, value in updates.items() if defect.get(key) != value}
        if not updates and not args.status:
            raise SdlcError(f"No changes supplied for {defect['id']}.")
        at = seams.now()
        defect.update(updates)
        if args.status:
            qa_defect_transition(defect, args.status, by, at)
        release_details = (
            {"release": defect["release"], "release_phase": defect["release_phase"]}
            if "release" in updates or "release_phase" in updates else {}
        )
        save_qa(
            s, state, "qa-defect-update", id=defect["id"], previous_status=current,
            status=defect["status"], fields=sorted(updates), by=by, at=at, **release_details,
        )
    print(f"{defect['id']} -> {defect['status']}")
    return 0


def qa_actor_key(name: str) -> str:
    return " ".join(name.split()).casefold()


def cmd_qa_defect_verify(args) -> int:
    s = state_store.open_store(args)
    by = qa_nonblank(args.by, "--by")
    build = qa_nonblank(args.build, "--build")
    with qa_write_lock(s):
        state = load_qa(s)
        defect = s.find(qa_defects(state), args.id, "QA defect")
        if defect["status"] != "retest":
            raise SdlcError(f"{defect['id']} must be in retest before recording a verification result.")
        if qa_actor_key(by) == qa_actor_key(defect["fixer"]):
            raise SdlcError("The declared verifier must be a different person from the declared fixer.")
        at = seams.now()
        status = QA_RETEST_STATUSES[args.result]
        verification = {
            "result": args.result,
            "build": build,
            "fixed_build": defect["fixed_build"],
            "fixer": defect["fixer"],
        }
        qa_defect_transition(defect, status, by, at, **verification)
        save_qa(
            s, state, "qa-defect-verify", id=defect["id"], status=status, by=by, at=at, **verification
        )
    print(f"{defect['id']} -> {status}: {args.result} on {build!r} by {by!r} (self-reported name)")
    return 0


def cmd_qa_defect_list(args) -> int:
    s = state_store.open_store(args)
    defects = qa_defects(load_qa(s))
    if args.id is not None:
        defects = [s.find(defects, args.id, "QA defect")]
    print(f"QA defects: {len(defects)}")
    for defect in defects:
        cause = defect.get("root_cause") or "unclassified"
        print(
            f"{defect['id']} [{defect['status']}] {defect['title']!r} | "
            f"severity={defect['severity']}, priority={defect['priority']}, root cause={cause}"
        )
        print(f"  Found in {defect['found_build']!r} ({defect['environment']!r})")
        if "release" in defect:
            print(f"  Release: {defect['release']!r} ({defect['release_phase']}; declared)")
        if "fixed_build" in defect:
            print(f"  Fixed in {defect['fixed_build']!r} by {defect['fixer']!r} (declared)")
        print("  " + "; ".join(
            f"{key}: {', '.join(defect[key]) or 'none'}" for key in ("requirements", "tasks", "tests")
        ))
        for entry in defect["history"]:
            build = f" in {entry['build']!r}" if "build" in entry else ""
            result = f" ({entry['result']} retest; self-reported name)" if "result" in entry else ""
            print(f"  {entry['at']} {entry['status']}{build} by {entry['by']!r}{result}")
    return 0


def qa_criteria(state: dict) -> list[dict]:
    records = state.get("criteria", [])
    if not isinstance(records, list):
        raise SdlcError(f"{QA_FILENAME} criteria must be a list.")
    ids = set()
    active_keys = set()
    for index, record in enumerate(records, 1):
        criterion_id = record.get("id") if isinstance(record, dict) else None
        match = QA_CRITERION_ID.fullmatch(criterion_id) if isinstance(criterion_id, str) else None
        if (
            not match
            or criterion_id in ids
            or record.get("requirement") != match.group(1)
            or not isinstance(record.get("text"), str)
            or not record["text"].strip()
            or not isinstance(record.get("registered_at"), str)
            or not record["registered_at"].strip()
            or ("retired_at" in record and (
                not isinstance(record["retired_at"], str) or not record["retired_at"].strip()
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} criterion record {index} is invalid.")
        ids.add(criterion_id)
        if "retired_at" not in record:
            key = (record["requirement"], record["text"])
            if key in active_keys:
                raise SdlcError(f"{QA_FILENAME} has duplicate active identities for {record['requirement']}.")
            active_keys.add(key)
    return records


def qa_requirement_criteria(requirement: dict) -> list[str]:
    acceptance = requirement.get("acceptance", [])
    if not isinstance(acceptance, list) or any(not isinstance(text, str) for text in acceptance):
        raise SdlcError(f"{requirement['id']} does not have a valid acceptance criteria list.")
    return [text.strip() for text in acceptance]


def qa_active_criterion_ids(records: list[dict], requirement_id: str) -> dict[str, str]:
    return {
        record["text"]: record["id"]
        for record in records
        if record["requirement"] == requirement_id and "retired_at" not in record
    }


def qa_scoped_requirements(s: state_store.Store, requested: list[str] | None = None) -> list[dict]:
    if requested:
        ids = dict.fromkeys(qa_nonblank(value, "--req").upper() for value in requested)
        return [s.find(s.requirements, value, "requirement") for value in ids]
    return [requirement for requirement in s.requirements if requirement["status"] != "removed"]


def qa_register_criteria(
    records: list[dict], requirements: list[dict], at: str
) -> tuple[list[str], list[str]]:
    added, retired = [], []
    for requirement in requirements:
        requirement_id = requirement["id"]
        if requirement["status"] in ("removed", "change-pending") or not re.fullmatch(r"REQ-\d+", requirement_id):
            continue
        texts = list(dict.fromkeys(text for text in qa_requirement_criteria(requirement) if text))
        existing = [record for record in records if record["requirement"] == requirement_id]
        active = qa_active_criterion_ids(existing, requirement_id)
        for record in existing:
            if "retired_at" not in record and record["text"] not in texts:
                record["retired_at"] = at
                retired.append(record["id"])
        number = max((int(record["id"].rsplit("-", 1)[-1]) for record in existing), default=0)
        for text in texts:
            if text in active:
                continue
            number += 1
            criterion_id = f"{requirement_id}.AC-{number:02d}"
            records.append({
                "id": criterion_id, "requirement": requirement_id, "text": text, "registered_at": at,
            })
            added.append(criterion_id)
    return added, retired


def print_qa_testability_review(requirements: list[dict], records: list[dict]) -> None:
    print("QA testability review (advisory; text clues, not proof of test coverage)")
    for requirement in requirements:
        requirement_id = requirement["id"]
        status = requirement["status"]
        print(f"{requirement_id} [{status}] {requirement['title']}")
        criteria = qa_requirement_criteria(requirement) if status != "removed" else []
        retained = [
            record["id"] for record in records if record["requirement"] == requirement_id and (
                "retired_at" in record or record["text"] not in criteria
            )
        ]
        if retained:
            print(f"  Historical or unmatched IDs (not current criteria): {', '.join(retained)}")
        if status == "removed":
            print("  Removed requirement; not reviewed for active testing.")
            continue
        if status == "change-pending":
            print("  Pending requirement change; registration waits for G1 re-baselining.")
        if not re.fullmatch(r"REQ-\d+", requirement_id):
            print("  Nonstandard requirement ID; stable QA IDs require REQ-nnn format.")
        active = qa_active_criterion_ids(records, requirement_id)
        if not any(criteria):
            print("  Finding: no acceptance criteria.")
            continue
        seen = set()
        for text in criteria:
            if not text:
                print("  Finding: blank acceptance criterion.")
                continue
            print(f"  {active.get(text, 'unregistered')}: {text}")
            if text in seen:
                print("    Finding: duplicate criterion text.")
                continue
            seen.add(text)
            vague = sorted({term.casefold() for term in VAGUE_REQ_TERMS.findall(text)})
            if vague:
                print(f"    Finding: vague terms ({', '.join(vague)}); clarify the expectation.")
            if not QA_OBSERVABLE_OUTCOME.search(text):
                print("    Finding: no clear observable outcome in the wording; confirm the expected result.")
        for kind, pattern in QA_SCENARIO_HINTS.items():
            if not any(pattern.search(text) for text in criteria):
                print(f"  Finding: no {kind} scenario evident; confirm or record why it does not apply.")


def cmd_qa_review(args) -> int:
    s = state_store.open_store(args)
    if args.register != (args.by is not None):
        raise SdlcError("Use --register and --by together to register criterion IDs.")
    requirements = qa_scoped_requirements(s, args.req)
    if args.register:
        by = qa_nonblank(args.by, "--by")
        with qa_write_lock(s):
            state = load_qa(s)
            records = qa_criteria(state)
            added, retired = qa_register_criteria(records, requirements, seams.now())
            if added or retired:
                state["criteria"] = records
                save_qa(s, state, "qa-criteria-register", by=by, added=added, retired=retired)
        print(f"Criterion IDs registered: {len(added)}; retired: {len(retired)}")
    else:
        records = qa_criteria(load_qa(s))
    print_qa_testability_review(requirements, records)
    return 0


def qa_cases(state: dict) -> list[dict]:
    cases = state.get("cases", [])
    if not isinstance(cases, list):
        raise SdlcError(f"{QA_FILENAME} cases must be a list.")
    ids = set()
    for index, case in enumerate(cases, 1):
        if (
            not isinstance(case, dict)
            or any(
                not isinstance(case.get(key), str) or not case[key].strip()
                for key in ("id", "title", "expected", "by", "at")
            )
            or not re.fullmatch(r"TC-\d{3,}", case["id"])
            or case["id"] in ids
            or case.get("level") not in QA_CASE_LEVELS
            or case.get("type") not in QA_CASE_TYPES
            or case.get("priority") not in QA_CASE_PRIORITIES
            or case.get("coverage") not in ("full", "partial")
            or any(
                not isinstance(case.get(key), list)
                or any(not isinstance(value, str) or not value.strip() for value in case[key])
                for key in ("criteria", "preconditions", "steps")
            )
            or not case["criteria"]
            or any(not QA_CRITERION_ID.fullmatch(value) for value in case["criteria"])
            or not case["steps"]
            or ("verification_command" in case and (
                not isinstance(case["verification_command"], str) or not case["verification_command"].strip()
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} test case record {index} is invalid.")
        ids.add(case["id"])
    return cases


def cmd_qa_case_add(args) -> int:
    s = state_store.open_store(args)
    title = qa_nonblank(args.title, "--title")
    by = qa_nonblank(args.by, "--by")
    expected = qa_nonblank(args.expected, "--expected")
    criteria = list(dict.fromkeys(qa_nonblank(value, "--ac").upper() for value in args.ac))
    preconditions = [qa_nonblank(value, "--precondition") for value in args.precondition]
    steps = [qa_nonblank(value, "--step") for value in args.step]
    command = None
    if args.verify_command is not None:
        command = qa_nonblank(args.verify_command, "--verify-command")
        if not any(entry["name"] == command for entry in verification_runner.load_verification_commands(s)):
            raise SdlcError(f"Unknown verification command: {command}")
    with qa_write_lock(s):
        state = load_qa(s)
        records = qa_criteria(state)
        current_ids = set()
        for requirement in qa_scoped_requirements(s):
            registered = qa_active_criterion_ids(records, requirement["id"])
            current_ids.update(
                registered[text] for text in qa_requirement_criteria(requirement) if text in registered
            )
        for criterion_id in criteria:
            if criterion_id not in current_ids:
                raise SdlcError(
                    f"{criterion_id} is not a current registered criterion. "
                    "Inspect it with `qa review` and register current criteria before linking."
                )
        cases = qa_cases(state)
        case = {
            "id": state_store.next_id(cases, "TC"), "title": title, "criteria": criteria, "coverage": args.coverage,
            "level": args.level, "type": args.type, "priority": args.priority,
            "preconditions": preconditions, "steps": steps, "expected": expected, "by": by, "at": seams.now(),
        }
        if command is not None:
            case["verification_command"] = command
        cases.append(case)
        state["cases"] = cases
        save_qa(s, state, "qa-case-add", id=case["id"], by=by, criteria=criteria, coverage=args.coverage)
    print(f"Added {case['id']}: {title!r}")
    return 0


def cmd_qa_case_list(args) -> int:
    s = state_store.open_store(args)
    cases = qa_cases(load_qa(s))
    if args.id is not None:
        cases = [s.find(cases, args.id, "QA test case")]
    print(f"QA test cases: {len(cases)}")
    for case in cases:
        command = case.get("verification_command") or "manual"
        print(f"{case['id']} {case['title']!r} | {case['level']}, {case['type']}, priority={case['priority']}")
        print(f"  Design coverage: {case['coverage']} for {', '.join(case['criteria'])}")
        print(f"  Verification command: {command}")
        if case["preconditions"]:
            print(f"  Preconditions: {'; '.join(case['preconditions'])}")
        for index, step in enumerate(case["steps"], 1):
            print(f"  {index}. {step}")
        print(f"  Expected: {case['expected']}")
    return 0


def qa_coverage_markdown(requirements: list[dict], state: dict) -> str:
    records = qa_criteria(state)
    cases_by_criterion: dict[str, list[dict]] = {}
    for case in qa_cases(state):
        for criterion_id in case["criteria"]:
            cases_by_criterion.setdefault(criterion_id, []).append(case)
    lines = [
        "## QA criterion design coverage",
        "",
        "Based on declared case links, not execution results or tracker task completion.",
        "",
        "| Requirement | Criterion ID | Criterion | Design coverage | Cases (level) |",
        "|---|---|---|---|---|",
    ]
    for requirement in requirements:
        requirement_id = requirement["id"]
        status = requirement["status"]
        if status == "removed":
            continue
        registered = qa_active_criterion_ids(records, requirement_id)
        texts = list(dict.fromkeys(qa_requirement_criteria(requirement)))
        for text in texts or [""]:
            criterion_id = registered.get(text, "")
            linked = cases_by_criterion.get(criterion_id, [])
            coverage = (
                "covered" if any(case["coverage"] == "full" for case in linked)
                else "partial" if linked else "uncovered"
            )
            case_refs = ", ".join(f"{case['id']} ({case['level']})" for case in linked) or "-"
            lines.append(
                f"| {requirement_id} [{status}] | {criterion_id or 'unregistered'} | "
                f"{baseline_records.markdown_table_cell(text or 'No acceptance text recorded')} | {coverage} | {case_refs} |"
            )
    return "\n".join(lines)


def cmd_qa_coverage(args) -> int:
    s = state_store.open_store(args)
    print(qa_coverage_markdown(qa_scoped_requirements(s, args.req), load_qa(s)))
    return 0


def qa_plans(state: dict) -> list[dict]:
    plans = state.get("plans", [])
    if not isinstance(plans, list):
        raise SdlcError(f"{QA_FILENAME} plans must be a list.")
    ids = set()
    for index, plan in enumerate(plans, 1):
        if (
            not isinstance(plan, dict)
            or any(
                not isinstance(plan.get(key), str) or not plan[key].strip()
                for key in ("id", "requirement", "by", "at")
            )
            or not re.fullmatch(r"QP-\d{3,}", plan["id"])
            or plan["id"] in ids
            or plan.get("data") not in QA_DATA_KINDS
            or ("method" in plan and plan["method"] not in REQ_VERIFICATION_METHODS)
            or any(
                not isinstance(plan[key], str) or not plan[key].strip()
                for key in QA_PLAN_FIELDS if key in plan
            )
            or any(
                not QA_SCOPE_LABEL.fullmatch(plan[key])
                for key in ("environment", "build", "configuration") if key in plan
            )
        ):
            raise SdlcError(f"{QA_FILENAME} test plan record {index} is invalid.")
        ids.add(plan["id"])
    return plans


def cmd_qa_plan_save(args) -> int:
    s = state_store.open_store(args)
    by = qa_nonblank(args.by, "--by")
    changes = {
        key: qa_nonblank(value, f"--{key}")
        for key in QA_PLAN_FIELDS if (value := getattr(args, key)) is not None
    }
    for key in ("environment", "build", "configuration"):
        if key in changes and not QA_SCOPE_LABEL.fullmatch(changes[key]):
            raise SdlcError(f"--{key} must be a short identifier, not a URL, setting value or raw configuration.")
    with qa_write_lock(s):
        state = load_qa(s)
        plans = qa_plans(state)
        if args.action == "add":
            requirement = s.find(s.requirements, qa_nonblank(args.req, "--req"), "requirement")
            if requirement["status"] == "removed":
                raise SdlcError(f"{requirement['id']} was removed; choose an active requirement for a new plan.")
            plan = {"id": state_store.next_id(plans, "QP"), "requirement": requirement["id"], "data": "input-needed"}
            plans.append(plan)
        else:
            plan = s.find(plans, args.id, "QA test plan")
            if not any(plan.get(key) != value for key, value in changes.items()):
                raise SdlcError(f"No changes supplied for {plan['id']}.")
        plan.update(changes, by=by, at=seams.now())
        state["plans"] = plans
        save_qa(
            s, state, f"qa-plan-{args.action}", id=plan["id"], requirement=plan["requirement"],
            by=by, fields=sorted(changes),
        )
    print(f"Recorded {plan['id']} for {plan['requirement']}; this plan is not execution evidence.")
    return 0


def cmd_qa_plan_list(args) -> int:
    s = state_store.open_store(args)
    plans = qa_plans(load_qa(s))
    if args.id is not None:
        plans = [s.find(plans, args.id, "QA test plan")]
    print(f"QA test plans: {len(plans)}")
    for plan in plans:
        print(f"{plan['id']} {plan['requirement']}:")
        for key in QA_PLAN_FIELDS:
            value = plan.get(key, "input-needed")
            print(f"  {key}: {'input needed' if value == 'input-needed' else value}")
    return 0


def qa_runs(state: dict) -> list[dict]:
    runs = state.get("runs", [])
    if not isinstance(runs, list):
        raise SdlcError(f"{QA_FILENAME} runs must be a list.")
    ids = set()
    for index, run in enumerate(runs, 1):
        if (
            not isinstance(run, dict)
            or any(
                not isinstance(run.get(key), str) or not run[key].strip()
                for key in ("id", "by", "at", "build", "environment")
            )
            or not re.fullmatch(r"RUN-\d{3,}", run["id"])
            or run["id"] in ids
            or not isinstance(run.get("cases"), list)
            or any(not isinstance(case, str) or not re.fullmatch(r"TC-\d{3,}", case) for case in run["cases"])
            or (not run["cases"] and "suite" not in run)
            or any(
                not isinstance(run[key], str) or not QA_SCOPE_LABEL.fullmatch(run[key])
                for key in ("build", "environment", "suite") if key in run
            )
            or run.get("source") not in ("manual", "verification")
        ):
            raise SdlcError(f"{QA_FILENAME} QA run record {index} is invalid.")
        if run["source"] == "manual":
            if (
                run.get("result") not in QA_MANUAL_RESULTS
                or not isinstance(run.get("evidence"), str)
                or not run["evidence"].strip()
            ):
                raise SdlcError(f"{run['id']} has invalid manual result evidence.")
        else:
            command = run.get("command")
            if (
                run.get("result") not in QA_COMMAND_RESULTS
                or not isinstance(command, dict)
                or not isinstance(command.get("name"), str)
                or not command["name"].strip()
                or not isinstance(command.get("fingerprint"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", command["fingerprint"])
            ):
                raise SdlcError(f"{run['id']} has invalid verification command evidence.")
        if ("quarantines" in run or "observed_result" in run) and (
            run["result"] != "quarantined" or not isinstance(run.get("quarantines"), list)
            or not run["quarantines"] or any(
                not isinstance(item, str) or not re.fullmatch(r"QN-\d{3,}", item)
                for item in run["quarantines"]
            )
            or run.get("observed_result") not in (*QA_MANUAL_RESULTS, *QA_COMMAND_RESULTS)
        ):
            raise SdlcError(f"{run['id']} has invalid quarantine evidence.")
        ids.add(run["id"])
    return runs


def qa_scope_label(value: str, name: str) -> str:
    value = qa_nonblank(value, name)
    if not QA_SCOPE_LABEL.fullmatch(value):
        raise SdlcError(f"{name} must be a short identifier, not a URL or raw value.")
    return value


def qa_run_scope(args) -> dict:
    scope = {
        "build": qa_scope_label(args.build, "--build"),
        "environment": qa_scope_label(args.environment, "--environment"),
        "by": qa_nonblank(args.by, "--by"),
        "cases": list(dict.fromkeys(qa_nonblank(value, "--case").upper() for value in args.case)),
    }
    if args.suite is not None:
        scope["suite"] = qa_scope_label(args.suite, "--suite")
    if not scope["cases"] and "suite" not in scope:
        raise SdlcError("Supply at least one --case or a named --suite to scope the QA run.")
    return scope


def qa_validate_run_cases(s: state_store.Store, state: dict, case_ids: list[str], command: str | None = None) -> None:
    cases = qa_cases(state)
    for case_id in case_ids:
        case = s.find(cases, case_id, "QA test case")
        if command is not None and case.get("verification_command") != command:
            raise SdlcError(f"{case_id} is not mapped to verification command {command!r}.")


def qa_append_run(s: state_store.Store, scope: dict, result: str, **evidence) -> dict:
    with qa_write_lock(s):
        state = load_qa(s)
        command = evidence.get("command")
        qa_validate_run_cases(s, state, scope["cases"], command["name"] if command else None)
        runs = qa_runs(state)
        quarantines = [
            item["id"] for item in qa_quarantines(state)
            if item["case"] in scope["cases"] and "resolved_at" not in item
        ]
        if quarantines:
            evidence.update(observed_result=result, quarantines=quarantines)
            result = "quarantined"
        run = {"id": state_store.next_id(runs, "RUN"), "at": seams.now(), "result": result, **scope, **evidence}
        runs.append(run)
        state["runs"] = runs
        save_qa(s, state, "qa-run-record", **run)
    return run


def cmd_qa_run_record(args) -> int:
    s = state_store.open_store(args)
    scope = qa_run_scope(args)
    evidence = qa_short_text(args.evidence, "--evidence", "reference")
    run = qa_append_run(s, scope, args.result, source="manual", evidence=evidence)
    print(f"Recorded {run['id']}: {run['result']} (manual declaration; no test command executed).")
    if "quarantines" in run:
        print(f"  Observed {run['observed_result']}; excluded by {', '.join(run['quarantines'])}.")
    return 0


def cmd_qa_run_execute(args) -> int:
    s = state_store.open_store(args)
    scope = qa_run_scope(args)
    name = qa_nonblank(args.verify_command, "--verify-command")
    state = load_qa(s)
    qa_validate_run_cases(s, state, scope["cases"], name)
    qa_runs(state)
    qa_quarantines(state)
    evidence = verification_runner.run_named_verification(s, name, args.grant_id, args.session)
    command = {
        key: evidence[key]
        for key in ("name", "fingerprint", "platform", "exit_code", "duration_ms", "grant_id", "input_fingerprint")
        if key in evidence
    }
    try:
        run = qa_append_run(s, scope, evidence["result"], source="verification", command=command)
    except SdlcError as exc:
        raise SdlcError(
            f"The verification command recorded its outcome, but QA run recording did not finish: {exc}"
        ) from exc
    print(f"Recorded {run['id']}: {run['result']} (command result; not an individual case result).")
    if "quarantines" in run:
        print(f"  Observed {run['observed_result']}; excluded by {', '.join(run['quarantines'])}.")
    return 0 if run["result"] == "passed" else 1


def cmd_qa_run_list(args) -> int:
    runs = [
        run for run in qa_runs(load_qa(state_store.open_store(args)))
        if (args.build is None or run["build"] == args.build)
        and (args.environment is None or run["environment"] == args.environment)
    ]
    print(f"QA test runs: {len(runs)}")
    print(", ".join(
        f"{result}={sum(run['result'] == result for run in runs)}"
        for result in dict.fromkeys((*QA_MANUAL_RESULTS, *QA_COMMAND_RESULTS))
    ))
    for run in runs:
        source = "manual declaration" if run["source"] == "manual" else "command result, not a case result"
        print(
            f"{run['id']} [{run['result']}] {run['build']} / {run['environment']} | "
            f"{run.get('suite', '-')} | {', '.join(run['cases']) or '-'} | {source}"
        )
        if run["source"] == "manual":
            print(f"  Evidence: {run['evidence']!r}")
        else:
            print(f"  Verification: {run['command']['name']} ({run['command']['fingerprint']})")
        if "quarantines" in run:
            print(f"  Observed {run['observed_result']}; excluded by {', '.join(run['quarantines'])}.")
    return 0


def qa_regression_plans(state: dict) -> list[dict]:
    plans = state.get("regression_plans", [])
    if not isinstance(plans, list):
        raise SdlcError(f"{QA_FILENAME} regression plans must be a list.")
    ids = set()
    for index, plan in enumerate(plans, 1):
        if (
            not isinstance(plan, dict)
            or any(
                not isinstance(plan.get(key), str) or not plan[key].strip()
                for key in ("id", "source", "by", "at", "build", "environment", "rationale")
            )
            or not re.fullmatch(r"RP-\d{3,}", plan["id"])
            or plan["id"] in ids
            or not re.fullmatch(r"(?:CR|T)-\d{3,}", plan["source"])
            or plan.get("tier") not in QA_REGRESSION_TIERS
            or any(
                not isinstance(plan.get(key), list)
                or any(not isinstance(value, str) or not value.strip() for value in plan[key])
                for key in ("suites", "cases", "candidate_code", "candidate_tests", "impact_gaps")
            )
            or not plan["suites"]
            or any(
                not QA_SCOPE_LABEL.fullmatch(label)
                for label in (plan["build"], plan["environment"], *plan["suites"])
            )
            or any(not re.fullmatch(r"TC-\d{3,}", case_id) for case_id in plan["cases"])
        ):
            raise SdlcError(f"{QA_FILENAME} regression plan {index} is invalid.")
        ids.add(plan["id"])
    return plans


def cmd_qa_regression_plan(args) -> int:
    s = state_store.open_store(args)
    build = qa_scope_label(args.build, "--build")
    environment = qa_scope_label(args.environment, "--environment")
    by = qa_nonblank(args.by, "--by")
    rationale = qa_short_text(args.rationale, "--rationale", "rationale")
    suites = list(dict.fromkeys(qa_scope_label(value, "--suite") for value in args.suite))
    cases = list(dict.fromkeys(qa_nonblank(value, "--case").upper() for value in args.case))
    document = None
    if args.cr is not None:
        source = s.find(s.change_requests, args.cr.strip().upper(), "change request")
        document = source["document"]
    else:
        source = s.find(s.tasks, args.bug.strip().upper(), "bug task")
        if source["type"] != "bug":
            raise SdlcError(f"{source['id']} is not a bug task; use --cr for a change request.")
    impact = change_control.repository_impact_candidates(s, set(source["requirements"]), args.path, document)
    with qa_write_lock(s):
        state = load_qa(s)
        qa_validate_run_cases(s, state, cases)
        plans = qa_regression_plans(state)
        plan = {
            "id": state_store.next_id(plans, "RP"), "source": source["id"], "tier": args.tier,
            "build": build, "environment": environment, "suites": suites, "cases": cases,
            "rationale": rationale, "by": by, "at": seams.now(),
            "candidate_code": impact["candidate_code"], "candidate_tests": impact["candidate_tests"],
            "impact_gaps": impact["missing_evidence"] + [
                f"Unreadable candidate: {path}" for path in impact["unreadable_candidates"]
            ],
        }
        plans.append(plan)
        state["regression_plans"] = plans
        save_qa(s, state, "qa-regression-plan", **plan)
    print(f"Recorded {plan['id']}: {plan['tier']} regression for {plan['source']} (advisory; no tests executed).")
    for gap in plan["impact_gaps"]:
        print(f"  Impact gap: {gap!r}")
    return 0


def qa_regression_suite_runs(plan: dict, runs: list[dict]) -> dict[str, dict]:
    return {
        run["suite"]: run for run in runs
        if run.get("suite") in plan["suites"] and not run["cases"]
        and run["build"] == plan["build"] and run["environment"] == plan["environment"]
    }


def cmd_qa_regression_list(args) -> int:
    s = state_store.open_store(args)
    state = load_qa(s)
    plans = qa_regression_plans(state)
    if args.id is not None:
        plans = [s.find(plans, args.id.upper(), "QA regression plan")]
    runs = qa_runs(state) if plans else []
    print(f"QA regression plans: {len(plans)} (advisory)")
    for plan in plans:
        print(f"{plan['id']} {plan['tier']} for {plan['source']} | {plan['build']} / {plan['environment']}")
        print(f"  Rationale: {plan['rationale']!r}")
        print(f"  Planned cases: {', '.join(plan['cases']) or 'input needed'}")
        for key, label in (("candidate_code", "Source candidates"), ("candidate_tests", "Test candidates")):
            print(f"  {label}: {', '.join(repr(path) for path in plan[key]) or 'none found'}")
        print("  Impact candidates are not confirmed or exhaustive.")
        for gap in plan["impact_gaps"]:
            print(f"  Impact gap: {gap!r}")
        suite_runs = qa_regression_suite_runs(plan, runs)
        case_runs: dict[str, list[dict]] = {}
        for run in runs:
            if (
                run.get("suite") in plan["suites"] and run["cases"]
                and run["build"] == plan["build"] and run["environment"] == plan["environment"]
            ):
                case_runs.setdefault(run["suite"], []).append(run)
        for suite in plan["suites"]:
            run = suite_runs.get(suite)
            if run is None:
                print(f"  {suite}: unrun (no suite-level record)")
            else:
                source = "manual declaration" if run["source"] == "manual" else "command result"
                print(f"  {suite}: {run['result']} ({run['id']}, {source})")
            for case_run in case_runs.get(suite, []):
                source = "manual declaration" if case_run["source"] == "manual" else "command result, not a case result"
                print(
                    f"    Case-scoped: {case_run['id']} {case_run['result']} "
                    f"({', '.join(case_run['cases'])}; {source})"
                )
    return 0


def qa_metrics_day(value: str, flag: str) -> _dt.datetime:
    try:
        day = _dt.date.fromisoformat(value)
    except ValueError as exc:
        raise SdlcError(f"{flag} must be a UTC date in YYYY-MM-DD format.") from exc
    if day.isoformat() != value:
        raise SdlcError(f"{flag} must be a UTC date in YYYY-MM-DD format.")
    return _dt.datetime.combine(day, _dt.time(), tzinfo=_dt.timezone.utc)


def qa_metrics_at(value: str, record_id: str) -> _dt.datetime:
    try:
        at = _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SdlcError(f"{record_id} has an invalid QA timestamp.") from exc
    if at.utcoffset() is None:
        raise SdlcError(f"{record_id} is missing the time zone on its QA timestamp.")
    return at


def qa_percentage(numerator: int, denominator: int) -> str:
    return f"{100 * numerator / denominator:.1f}%" if denominator else "unavailable"


def qa_execution_progress(plan: dict, runs: list[dict]) -> str:
    planned = set(plan["cases"])
    executed = set()
    latest = {}
    for run in runs:
        if run["source"] != "manual" or ("suite" in run and run["suite"] not in plan["suites"]):
            continue
        for case in planned.intersection(run["cases"]):
            latest[case] = run["result"]
            if run["result"] in ("passed", "failed"):
                executed.add(case)
    counts = {
        outcome: sum(latest.get(case, "unrun") == outcome for case in planned - executed)
        for outcome in ("skipped", "blocked", "quarantined", "unsupported", "unrun")
    }
    return (
        f"{qa_percentage(len(executed), len(planned))} ({plan['id']}, executed={len(executed)}, "
        f"planned={len(planned)}; {', '.join(f'{key}={value}' for key, value in counts.items())})"
    )


def cmd_qa_metrics(args) -> int:
    s = state_store.open_store(args)
    state = load_qa(s)
    builds = list(dict.fromkeys(qa_scope_label(value, "--build") for value in args.build))
    environment = qa_scope_label(args.environment, "--environment")
    start = qa_metrics_day(args.start, "--from")
    end = qa_metrics_day(args.until, "--until")
    if start >= end:
        raise SdlcError("--until must be after --from; the UTC end date is exclusive.")
    release = None if args.release is None else qa_scope_label(args.release, "--release")
    loc = args.loc
    if loc is not None and (loc < 0 or len(builds) != 1):
        raise SdlcError("--loc must be a nonnegative measured source line count for exactly one --build.")
    loc_evidence = None
    if args.loc_evidence is not None:
        if loc is None:
            raise SdlcError("--loc-evidence requires --loc.")
        loc_evidence = qa_short_text(args.loc_evidence, "--loc-evidence", "measurement reference")

    plan = None
    if args.plan is not None:
        plan = s.find(qa_regression_plans(state), args.plan.upper(), "QA regression plan")
        if plan["build"] not in builds or plan["environment"] != environment:
            raise SdlcError(f"{plan['id']} does not match the selected build(s) and environment.")
        if qa_metrics_at(plan["at"], plan["id"]) >= end:
            raise SdlcError(f"{plan['id']} was not recorded before the observation window ended.")

    defects = [defect for defect in qa_defects(state) if defect["environment"] == environment]
    found = [
        defect for defect in defects if defect["found_build"] in builds
        and start <= qa_metrics_at(defect["history"][0]["at"], defect["id"]) < end
    ]
    retests = [
        entry for defect in defects for entry in defect["history"]
        if entry["status"] in QA_RETEST_STATUSES.values() and entry["build"] in builds
        and start <= qa_metrics_at(entry["at"], defect["id"]) < end
    ]
    runs = [
        run for run in qa_runs(state) if run["build"] in builds and run["environment"] == environment
        and start <= qa_metrics_at(run["at"], run["id"]) < end
    ]

    print(f"QA metrics (advisory) | {environment} | UTC {args.start} inclusive to {args.until} exclusive")
    print(f"Builds: {', '.join(builds)}")
    print("Release ratios use classified defect records; retests use verification build and declared defect environment.")
    if release is None:
        print("Defect leakage / removal efficiency: unavailable (select a declared --release cohort)")
    else:
        cohort = [defect for defect in found if defect.get("release") == release]
        unclassified = sum("release" not in defect for defect in found)
        pre = sum(defect["release_phase"] == "pre-release" for defect in cohort)
        post = len(cohort) - pre
        leakage = "unavailable" if unclassified else qa_percentage(post, len(cohort))
        removal = "unavailable" if unclassified else qa_percentage(pre, len(cohort))
        print(
            f"Release {release!r}: pre-release={pre}, post-release={post}, "
            f"unclassified={unclassified}, other-release={len(found) - len(cohort) - unclassified}"
        )
        print(f"  Defect leakage: {leakage} (post-release / classified release defects)")
        print(f"  Defect removal efficiency: {removal} (pre-release / classified release defects)")

    for build in builds:
        print(f"Build {build}:")
        found_count = sum(defect["found_build"] == build for defect in found)
        if loc and loc_evidence is not None:
            print(f"  Defect density: {1000 * found_count / loc:.2f} per KLOC "
                  f"(defects={found_count}, declared source LOC={loc}, evidence={loc_evidence!r})")
        else:
            loc_note = "not supplied" if loc is None else str(loc)
            print(
                f"  Defect density: unavailable (defects={found_count}, LOC={loc_note}; "
                "needs positive measured LOC and evidence)"
            )
        reopened = sum(entry["build"] == build and entry["status"] == "reopened" for entry in retests)
        verified = sum(entry["build"] == build and entry["status"] == "verified" for entry in retests)
        print(f"  Reopen rate: {qa_percentage(reopened, verified)} (reopened fixes={reopened}, verified fixes={verified})")
        build_runs = [run for run in runs if run["build"] == build]
        progress = (
            qa_execution_progress(plan, build_runs) if plan is not None and plan["build"] == build
            else "unavailable (no selected plan for this build; use --plan)"
        )
        print(f"  Execution progress: {progress}")
        counts = {
            outcome: sum(run["result"] == outcome for run in build_runs)
            for outcome in dict.fromkeys((*QA_MANUAL_RESULTS, *QA_COMMAND_RESULTS))
        }
        manual = sum(run["source"] == "manual" for run in build_runs)
        print(
            f"  Pass-rate trend: {qa_percentage(counts['passed'], counts['passed'] + counts['failed'])} "
            f"(manual records={manual}, command records={len(build_runs) - manual}; "
            f"{', '.join(f'{key}={value}' for key, value in counts.items())})"
        )
    return 0


def qa_quarantines(state: dict) -> list[dict]:
    records = state.get("quarantines", [])
    if not isinstance(records, list):
        raise SdlcError(f"{QA_FILENAME} quarantines must be a list.")
    ids, unresolved = set(), set()
    for index, record in enumerate(records, 1):
        if (
            not isinstance(record, dict)
            or any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("id", "case", "owner", "reason", "at", "until")
            )
            or not re.fullmatch(r"QN-\d{3,}", record["id"])
            or record["id"] in ids
            or not re.fullmatch(r"TC-\d{3,}", record["case"])
            or ("resolved_at" not in record and record["case"] in unresolved)
            or ("resolved_at" in record and any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("resolved_at", "resolved_by", "resolution")
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} quarantine record {index} is invalid.")
        if qa_metrics_day(record["until"], f"{record['id']} expiry") <= qa_metrics_at(record["at"], record["id"]):
            raise SdlcError(f"{record['id']} expires before it starts.")
        ids.add(record["id"])
        if "resolved_at" not in record:
            unresolved.add(record["case"])
    return records


def cmd_qa_quarantine(args) -> int:
    s = state_store.open_store(args)
    if args.action == "list":
        records = qa_quarantines(load_qa(s))
        at = qa_metrics_at(seams.now(), "Current time")
        print(f"QA quarantines: {len(records)}")
        for record in records:
            status = "resolved" if "resolved_at" in record else (
                "expired" if qa_metrics_day(record["until"], "Quarantine expiry") <= at else "active"
            )
            print(f"{record['id']} {record['case']} [{status}] owner={record['owner']!r}; "
                  f"starts {record['at']}; expires {record['until']} UTC: {record['reason']!r}")
            if status == "resolved":
                print(f"  Resolved by {record['resolved_by']!r}: {record['resolution']!r}")
        return 0
    by = qa_nonblank(args.by, "--by")
    reason = qa_short_text(args.reason, "--reason", "reason")
    with qa_write_lock(s):
        state = load_qa(s)
        records = qa_quarantines(state)
        at = seams.now()
        if args.action == "add":
            case = args.case.strip().upper()
            qa_validate_run_cases(s, state, [case])
            if any(item["case"] == case and "resolved_at" not in item for item in records):
                raise SdlcError(f"{case} already has an unresolved quarantine.")
            if qa_metrics_day(args.until, "--until") <= qa_metrics_at(at, "Current time"):
                raise SdlcError("--until must be a future UTC date.")
            record = {
                "id": state_store.next_id(records, "QN"), "case": case, "owner": qa_nonblank(args.owner, "--owner"),
                "reason": reason, "at": at, "until": args.until,
            }
            records.append(record)
            state["quarantines"] = records
        else:
            record = s.find(records, args.id.upper(), "QA quarantine")
            if "resolved_at" in record:
                raise SdlcError(f"{record['id']} is already resolved.")
            record.update(resolved_at=at, resolved_by=by, resolution=reason)
        save_qa(s, state, f"qa-quarantine-{args.action}", **record, by=by)
    print(f"{record['id']} {record['case']}: {'quarantined' if args.action == 'add' else 'resolved'}.")
    return 0


def qa_deferrals(state: dict) -> list[dict]:
    records = state.get("deferrals", [])
    if not isinstance(records, list):
        raise SdlcError(f"{QA_FILENAME} defect deferrals must be a list.")
    keys = set()
    for index, record in enumerate(records, 1):
        if (
            not isinstance(record, dict)
            or any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("defect", "build", "by", "reason", "at")
            )
            or not re.fullmatch(r"DEF-\d{3,}", record["defect"])
            or not QA_SCOPE_LABEL.fullmatch(record["build"])
            or (record["defect"], record["build"]) in keys
            or ("accepted" in record and (
                not isinstance(record["accepted"], dict)
                or any(
                    not isinstance(record["accepted"].get(key), str) or not record["accepted"][key].strip()
                    for key in ("by", "reason", "at")
                )
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} defect deferral record {index} is invalid.")
        keys.add((record["defect"], record["build"]))
    return records


def cmd_qa_deferral(args) -> int:
    s = state_store.open_store(args)
    if args.action == "list":
        records = qa_deferrals(load_qa(s))
        print(f"QA defect deferrals: {len(records)}")
        for record in records:
            accepted = record.get("accepted")
            print(f"{record['defect']} for {record['build']}: proposed by {record['by']!r}: {record['reason']!r}")
            if accepted:
                print(f"  Accepted by {accepted['by']!r}: {accepted['reason']!r}")
            else:
                print("  Awaiting human acceptance.")
        return 0
    defect_id = args.defect.strip().upper()
    build = qa_scope_label(args.build, "--build")
    by = qa_nonblank(args.by, "--by")
    reason = qa_short_text(args.reason, "--reason", "reason")

    def selected(records: list[dict]) -> dict | None:
        return next((item for item in records if (item["defect"], item["build"]) == (defect_id, build)), None)

    reviewed = None
    if args.action == "accept":
        reviewed = selected(qa_deferrals(load_qa(s)))
        if reviewed is None or "accepted" in reviewed:
            raise SdlcError(f"No pending deferral for {defect_id} on {build}.")
        print(f"{defect_id} for {build}: proposed by {reviewed['by']!r}: {reviewed['reason']!r}")
        seams.confirm_human(f"ACCEPT DEFERRAL {defect_id} FOR {build}")
    with qa_write_lock(s):
        state = load_qa(s)
        s.find(qa_defects(state), defect_id, "QA defect")
        records = qa_deferrals(state)
        record = selected(records)
        details = {"by": by, "at": seams.now(), "reason": reason}
        if args.action == "accept":
            if record is None or record != reviewed:
                raise SdlcError("The deferral changed during confirmation; inspect it again.")
            record["accepted"] = details
        else:
            if record is not None:
                raise SdlcError(f"A deferral already exists for {defect_id} on {build}.")
            records.append({"defect": defect_id, "build": build, **details})
            state["deferrals"] = records
        save_qa(s, state, f"qa-deferral-{args.action}", defect=defect_id, build=build, **details)
    print(f"{defect_id} for {build}: deferral {'accepted' if args.action == 'accept' else 'proposed'}; no lifecycle approval.")
    return 0


def qa_strict_checks(state: dict) -> dict[str, list[str]]:
    strict = state.get("strict", {})
    if not isinstance(strict, dict) or any(
        boundary not in QA_READINESS_BOUNDARIES or not isinstance(checks, list)
        or any(check not in QA_READINESS_CHECKS for check in checks)
        for boundary, checks in strict.items()
    ):
        raise SdlcError(f"{QA_FILENAME} has an invalid strict readiness configuration.")
    return strict


def cmd_qa_strict(args) -> int:
    s = state_store.open_store(args)
    by = qa_nonblank(args.by, "--by")
    reason = qa_short_text(args.reason, "--reason", "reason")
    action = "ENABLE" if args.on else "DISABLE"
    seams.confirm_human(f"{action} QA STRICT {args.boundary} {args.check}")
    with qa_write_lock(s):
        state = load_qa(s)
        strict = qa_strict_checks(state)
        checks = strict.setdefault(args.boundary, [])
        if (args.check in checks) == args.on:
            raise SdlcError(f"{args.check} is already {'enabled' if args.on else 'disabled'} for {args.boundary}.")
        if args.on:
            checks.append(args.check)
        else:
            checks.remove(args.check)
        state["strict"] = strict
        save_qa(
            s, state, "qa-strict", boundary=args.boundary, check=args.check, enabled=args.on,
            by=by, at=seams.now(), reason=reason,
        )
    print(f"Strict {args.check} {'enabled' if args.on else 'disabled'} for {args.boundary} requests only.")
    return 0


def qa_readiness_scope(args) -> tuple[str | None, str | None, str | None]:
    build = qa_scope_label(args.qa_build, "--qa-build") if args.qa_build is not None else None
    environment = (
        qa_scope_label(args.qa_environment, "--qa-environment") if args.qa_environment is not None else None
    )
    plan = qa_nonblank(args.qa_plan, "--qa-plan").upper() if args.qa_plan is not None else None
    return build, environment, plan


def qa_readiness_summary(findings: list[tuple[str, str]], passed: str) -> tuple[str, str]:
    if not findings:
        return "pass", passed
    for status in ("fail", "unavailable", "skipped"):
        if any(result == status for result, _ in findings):
            return status, "; ".join(f"{label}={result}" for result, label in findings)
    raise SdlcError("Unexpected QA readiness finding.")


def qa_must_readiness(s: state_store.Store, state: dict, runs: list[dict]) -> tuple[str, str]:
    requirements = [requirement for requirement in qa_scoped_requirements(s) if requirement["priority"] == "must"]
    if not requirements:
        return "unavailable", "no active must requirements"
    records = qa_criteria(state)
    cases = qa_cases(state)
    quarantined = {item["case"] for item in qa_quarantines(state) if "resolved_at" not in item}
    latest = {
        case: run["result"] for run in runs if run["source"] == "manual" for case in run["cases"]
    }
    findings = []
    for requirement in requirements:
        criteria = qa_requirement_criteria(requirement)
        if not criteria:
            findings.append(("unavailable", requirement["id"]))
            continue
        registered = qa_active_criterion_ids(records, requirement["id"])
        for index, text in enumerate(criteria, 1):
            criterion = registered.get(text)
            if criterion is None:
                findings.append(("unavailable", f"{requirement['id']} criterion {index} (unregistered)"))
                continue
            outcomes = {
                latest.get(case["id"]) for case in cases if case["coverage"] == "full"
                and criterion in case["criteria"] and case["id"] not in quarantined
            }
            if "failed" in outcomes:
                findings.append(("fail", criterion))
            elif "passed" not in outcomes:
                status = "skipped" if outcomes == {"skipped"} else "unavailable"
                findings.append((status, criterion))
    return qa_readiness_summary(findings, "must criteria have scoped manual pass evidence for full-coverage cases")


def qa_readiness_check(
    s: state_store.Store, state: dict, check: str, build: str | None, environment: str | None, plan_id: str | None,
) -> tuple[str, str]:
    if check == "open-severe-defects":
        open_defects = [
            defect["id"] for defect in qa_defects(state) if defect["severity"] in ("critical", "high")
            and defect["status"] not in ("verified", "closed")
        ]
        return ("fail", ", ".join(open_defects)) if open_defects else ("pass", "no recorded open critical/high defects")
    if check == "quarantine-review":
        at = qa_metrics_at(seams.now(), "Current time")
        pending = [item for item in qa_quarantines(state) if "resolved_at" not in item]
        expired = [item["id"] for item in pending if qa_metrics_day(item["until"], "Quarantine expiry") <= at]
        details = f"{len(pending)} unresolved; {len(expired)} expired"
        return ("fail", f"{details}: {', '.join(expired)}") if expired else ("pass", details)
    if build is None or environment is None:
        return "unavailable", "supply --qa-build and --qa-environment"
    if check == "unverified-fixes":
        unverified = [
            defect["id"] for defect in qa_defects(state)
            if defect.get("fixed_build") == build and defect["environment"] == environment
            and (
                defect["status"] not in ("verified", "closed")
                or next((
                    entry["build"] for entry in reversed(defect["history"]) if entry["status"] == "verified"
                ), None) != build
            )
        ]
        return ("fail", ", ".join(unverified)) if unverified else ("pass", "no recorded unverified fixes in scope")
    if check == "deferred-defects":
        defects = {item["id"] for item in qa_defects(state) if item["environment"] == environment}
        records = [
            item for item in qa_deferrals(state) if item["build"] == build and item["defect"] in defects
        ]
        pending = [item["defect"] for item in records if "accepted" not in item]
        if pending:
            return "fail", "awaiting named human acceptance: " + ", ".join(pending)
        if records:
            try:
                decisions = [
                    event for event in s.history()
                    if isinstance(event, dict) and event.get("event") == "qa-deferral-accept"
                ]
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise SdlcError(f"Unable to read deferral acceptance history: {exc}") from exc
            missing = [
                item["defect"] for item in records
                if {"event": "qa-deferral-accept", "defect": item["defect"], "build": build,
                    **item["accepted"]} not in decisions
            ]
            if missing:
                return "unavailable", "missing matching human decision history: " + ", ".join(missing)
        return "pass", f"{len(records)} recorded deferrals; all accepted for {build}"
    runs = [run for run in qa_runs(state) if run["build"] == build and run["environment"] == environment]
    if check == "must-criteria":
        return qa_must_readiness(s, state, runs)
    if check == "regression":
        if plan_id is None:
            return "unavailable", "supply --qa-plan for the release-candidate regression scope"
        plan = s.find(qa_regression_plans(state), plan_id, "QA regression plan")
        if plan["build"] != build or plan["environment"] != environment:
            return "unavailable", f"{plan_id} does not match the candidate build and environment"
        quarantined = {item["case"] for item in qa_quarantines(state) if "resolved_at" not in item}
        findings = [("unavailable", case) for case in sorted(quarantined.intersection(plan["cases"]))]
        latest = qa_regression_suite_runs(plan, runs)
        for suite in plan["suites"]:
            run = latest.get(suite)
            if run is None:
                findings.append(("unavailable", f"{suite} (unrun)"))
            elif run["result"] != "passed":
                result = {"failed": "fail", "skipped": "skipped"}.get(run["result"], "unavailable")
                findings.append((result, f"{suite} ({run['result']}, {run['id']})"))
        return qa_readiness_summary(findings, f"suite evidence passed for {plan_id} ({plan['tier']})")
    raise SdlcError(f"Unknown QA readiness check: {check}")


def cmd_qa_readiness(args) -> int:
    s = state_store.open_store(args)
    state = load_qa(s)
    scope = qa_readiness_scope(args)
    checks = [args.check] if args.check is not None else QA_READINESS_CHECKS
    if args.skip is not None:
        if args.by is None:
            raise SdlcError("--by is required to audit a skipped readiness check.")
        if args.skip not in checks:
            raise SdlcError("--skip must name the selected readiness check.")
        build, environment, plan = scope
        qa_record_skip(
            s, f"readiness {args.skip} ({build or '-'} / {environment or '-'} / {plan or '-'})",
            qa_nonblank(args.by, "--by"),
            qa_short_text(args.reason, "--reason", "reason") if args.reason is not None else None,
        )
    print("QA readiness (on demand; no lifecycle approval)")
    for check in checks:
        status, details = ("skipped", "recorded skip; run the check later") if check == args.skip else (
            qa_readiness_check(s, state, check, *scope)
        )
        print(f"  {check}: {status} - {details}")
    return 0


def qa_unavailable_request_settings(s: state_store.Store, boundary: str, error: SdlcError) -> None:
    enabled = False
    selected: set[str] = set()
    try:
        history = s.history()
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"[warning] QA settings and strict decision history unavailable: {error}; {exc}", file=sys.stderr)
        return
    for event in history:
        if not isinstance(event, dict):
            continue
        if event.get("event") in ("qa-enable", "qa-disable"):
            enabled = event["event"] == "qa-enable"
        elif event.get("event") == "qa-strict" and event.get("boundary") == boundary:
            check = event.get("check")
            if check in QA_READINESS_CHECKS:
                if event.get("enabled") is True:
                    selected.add(check)
                elif event.get("enabled") is False:
                    selected.discard(check)
    if enabled and selected:
        raise SdlcError(
            f"Selected strict QA checks for {boundary} cannot be evaluated ({', '.join(sorted(selected))}): "
            f"{error} Inspect `qa status` and restore valid QA settings before requesting {boundary}."
        ) from error
    print(f"[warning] Optional QA settings unavailable: {error}", file=sys.stderr)


def qa_request_checks(s: state_store.Store, args, boundary: str) -> None:
    try:
        state = read_qa_state(s)
    except SdlcError as exc:
        qa_unavailable_request_settings(s, boundary, exc)
        return
    if not state["enabled"]:
        return
    try:
        strict = qa_strict_checks(state).get(boundary, [])
    except SdlcError as exc:
        qa_unavailable_request_settings(s, boundary, exc)
        return
    if args.skip_qa:
        if strict:
            raise SdlcError(
                f"Cannot skip selected strict QA checks for {boundary}: {', '.join(strict)}. "
                "Run `qa readiness` or have the owner disable the individual check for this boundary."
            )
        if args.qa_by is None:
            raise SdlcError("--qa-by is required to audit --skip-qa.")
        qa_record_skip(s, f"{boundary} readiness", qa_nonblank(args.qa_by, "--qa-by"), None)
        print(f"QA readiness skipped for this {boundary} request; not a pass.")
        return
    scope = qa_readiness_scope(args)
    failed = []
    for check in QA_READINESS_CHECKS:
        try:
            status, details = qa_readiness_check(s, state, check, *scope)
        except SdlcError as exc:
            status, details = "unavailable", str(exc)
        if status != "pass":
            message = f"{check}: {status} ({details})"
            print(f"[warning] QA {message}", file=sys.stderr)
            if check in strict:
                failed.append(message)
    if failed:
        raise SdlcError(
            f"Selected strict QA checks refused the {boundary} request: {'; '.join(failed)}. "
            "Run `qa readiness` with the same scope and resolve the findings, or have the owner "
            "disable the individual check for this boundary."
        )


def qa_sessions(state: dict) -> list[dict]:
    sessions = state.get("sessions", [])
    if not isinstance(sessions, list):
        raise SdlcError(f"{QA_FILENAME} QA sessions must be a list.")
    ids = set()
    for index, session in enumerate(sessions, 1):
        if (
            not isinstance(session, dict)
            or session.get("kind") not in ("uat", "explore")
            or any(
                not isinstance(session.get(key), str) or not session[key].strip()
                for key in ("id", "by", "at", "build", "environment")
            )
            or not re.fullmatch(rf"{QA_SESSION_PREFIX[session['kind']]}-\d{{3,}}", session["id"])
            or session["id"] in ids
            or any(not QA_SCOPE_LABEL.fullmatch(session[key]) for key in ("build", "environment"))
            or not isinstance(session.get("history"), list)
        ):
            raise SdlcError(f"{QA_FILENAME} QA session {index} is invalid.")
        if session["kind"] == "uat":
            if (
                any(
                    not isinstance(session.get(key), str) or not session[key].strip()
                    for key in ("scope", "expected")
                )
                or not isinstance(session.get("steps"), list)
                or not session["steps"]
                or any(not isinstance(step, str) or not step.strip() for step in session["steps"])
            ):
                raise SdlcError(f"{session['id']} has no valid UAT script.")
        elif (
            not isinstance(session.get("charter"), str) or not session["charter"].strip()
            or type(session.get("minutes")) is not int or session["minutes"] <= 0
        ):
            raise SdlcError(f"{session['id']} has no valid time-boxed charter.")
        for outcome in session["history"]:
            if (
                not isinstance(outcome, dict)
                or outcome.get("result") not in QA_SESSION_RESULTS[session["kind"]]
                or any(
                    not isinstance(outcome.get(key), str) or not outcome[key].strip()
                    for key in ("by", "at", "note")
                )
                or not isinstance(outcome.get("defects"), list)
                or any(
                    not isinstance(defect, str) or not re.fullmatch(r"DEF-\d{3,}", defect)
                    for defect in outcome["defects"]
                )
            ):
                raise SdlcError(f"{session['id']} has an invalid session outcome.")
        ids.add(session["id"])
    return sessions


def cmd_qa_session_plan(args) -> int:
    s = state_store.open_store(args)
    kind = args.session_kind
    by = qa_nonblank(args.by, "--by")
    build = qa_scope_label(args.build, "--build")
    environment = qa_scope_label(args.environment, "--environment")
    if kind == "uat":
        details = {
            "scope": qa_short_text(args.scope, "--scope", "business scope"),
            "steps": [qa_short_text(step, "--step", "script step") for step in args.step],
            "expected": qa_short_text(args.expected, "--expected", "expected outcome"),
        }
    else:
        if args.minutes <= 0:
            raise SdlcError("--minutes must be a positive number of minutes.")
        details = {"charter": qa_short_text(args.charter, "--charter", "charter"), "minutes": args.minutes}
    with qa_write_lock(s):
        state = load_qa(s)
        sessions = qa_sessions(state)
        session = {
            "id": state_store.next_id(sessions, QA_SESSION_PREFIX[kind]), "kind": kind, "by": by, "at": seams.now(),
            "build": build, "environment": environment, "history": [], **details,
        }
        sessions.append(session)
        state["sessions"] = sessions
        save_qa(s, state, f"qa-{kind}-plan", id=session["id"], by=by, build=build, environment=environment)
    print(f"Planned {session['id']} (unrun; no lifecycle approval).")
    return 0


def cmd_qa_session_record(args) -> int:
    s = state_store.open_store(args)
    kind = args.session_kind
    by = qa_nonblank(args.by, "--by")
    note = qa_short_text(args.note, "--note", "outcome note")
    with qa_write_lock(s):
        state = load_qa(s)
        session = s.find(
            [item for item in qa_sessions(state) if item["kind"] == kind], args.id.upper(), "QA session"
        )
        defects = []
        if args.defect:
            records = qa_defects(state)
            defects = list(dict.fromkeys(
                s.find(records, qa_nonblank(ref, "--defect").upper(), "QA defect")["id"]
                for ref in args.defect
            ))
        outcome = {"result": args.result, "by": by, "at": seams.now(), "note": note, "defects": defects}
        session["history"].append(outcome)
        save_qa(s, state, f"qa-{kind}-record", id=session["id"], **outcome)
    print(f"Recorded {session['id']}: {args.result} (manual declaration; no lifecycle approval).")
    return 0


def cmd_qa_session_list(args) -> int:
    s = state_store.open_store(args)
    kind = args.session_kind
    sessions = [session for session in qa_sessions(load_qa(s)) if session["kind"] == kind]
    if args.id is not None:
        sessions = [s.find(sessions, args.id.upper(), "QA session")]
    label = "UAT" if kind == "uat" else "Exploratory"
    print(f"{label} sessions: {len(sessions)} (manual records, not lifecycle approvals)")
    for session in sessions:
        history = session["history"]
        result = history[-1]["result"] if history else "unrun"
        print(f"{session['id']} [{result}] {session['build']} / {session['environment']} | by {session['by']!r}")
        if kind == "uat":
            print(f"  Business scope: {session['scope']!r}")
            for step in session["steps"]:
                print(f"  Step: {step!r}")
            print(f"  Expected: {session['expected']!r}")
        else:
            print(f"  Charter ({session['minutes']} minutes planned): {session['charter']!r}")
        for outcome in history:
            print(f"  {outcome['at']} {outcome['result']} by {outcome['by']!r}: {outcome['note']!r}")
            if outcome["defects"]:
                print(f"    Linked defects: {', '.join(outcome['defects'])}")
    return 0


def add_qa_readiness_scope(p: argparse.ArgumentParser) -> None:
    p.add_argument("--qa-build", help="Candidate QA build identifier")
    p.add_argument("--qa-environment", help="Candidate QA evidence environment")
    p.add_argument("--qa-plan", help="Regression plan ID for candidate suite evidence")
