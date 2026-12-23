"""Requirement discussion questions, decisions and named discussion rounds."""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from pathlib import Path, PureWindowsPath

from . import baseline_records, seams, state_store, tracker_validation
from .core import DISCUSSION_ARTIFACT, REQUIREMENTS_ARTIFACT, SdlcError


def discussion_records(s: state_store.Store) -> tuple[list[dict], list[dict]]:
    if not isinstance(s.discussions, dict):
        raise SdlcError("Requirement discussion state must be an object.")
    questions = s.discussions.get("questions")
    decisions = s.discussions.get("decisions")
    if not isinstance(questions, list) or not isinstance(decisions, list):
        raise SdlcError("Requirement discussion state needs question and decision lists.")
    return questions, decisions


def unique_linked_ids(values: list[str], label: str) -> list[str]:
    result = []
    seen = set()
    for value in values:
        normalized = value.strip().upper()
        if not normalized:
            raise SdlcError(f"{label} IDs cannot be blank.")
        if normalized in seen:
            raise SdlcError(f"Duplicate {label} ID {normalized}.")
        seen.add(normalized)
        result.append(normalized)
    return result


def cmd_discussion_question_add(args) -> int:
    s = state_store.open_store(args)
    questions, _ = discussion_records(s)
    requirements = unique_linked_ids(args.req, "requirement")
    for req_id in requirements:
        s.find(s.requirements, req_id, "requirement")
    question_id = state_store.next_id(questions, "Q")
    question = {
        "id": question_id,
        "text": args.text.strip(),
        "blocking": args.blocking,
        "requirements": requirements,
        "source": args.source.strip(),
        "recommended_default": args.default.strip() if args.default else None,
        "owner": args.owner.strip(),
        "status": "open",
        "answer": None,
        "responder": None,
        "created_at": seams.now(),
        "answered_at": None,
    }
    if not question["text"] or not question["source"] or not question["owner"]:
        raise SdlcError("Question text, source and owner cannot be blank.")
    questions.append(question)
    s.save_discussions()
    s.log("discussion-question-add", record=question)
    print(f"Added {question_id} [open] linked to {', '.join(requirements)}.")
    return 0


def cmd_discussion_question_answer(args) -> int:
    s = state_store.open_store(args)
    questions, _ = discussion_records(s)
    question = s.find(questions, args.id.upper(), "question")
    if question.get("status") != "open":
        raise SdlcError(f"{question['id']} is not open; reopen it before recording another answer.")
    answer = args.answer.strip()
    responder = args.by.strip()
    if not answer or not responder:
        raise SdlcError("Question answer and responder cannot be blank.")
    previous = question.copy()
    question.update({
        "status": "answered",
        "answer": answer,
        "responder": responder,
        "answered_at": seams.now(),
    })
    s.save_discussions()
    s.log("discussion-question-answer", id=question["id"], previous=previous, record=question)
    print(f"Answered {question['id']} by {responder}.")
    return 0


def cmd_discussion_question_reopen(args) -> int:
    s = state_store.open_store(args)
    questions, _ = discussion_records(s)
    question = s.find(questions, args.id.upper(), "question")
    if question.get("status") != "answered":
        raise SdlcError(f"{question['id']} is not answered and cannot be reopened.")
    by = args.by.strip()
    rationale = args.rationale.strip()
    if not by or not rationale:
        raise SdlcError("Question reopening requires a named owner and rationale.")
    previous = question.copy()
    question.update({
        "status": "open",
        "answer": None,
        "responder": None,
        "answered_at": None,
    })
    s.save_discussions()
    s.log(
        "discussion-question-reopen",
        id=question["id"],
        by=by,
        rationale=rationale,
        previous=previous,
        record=question,
    )
    print(f"Reopened {question['id']} by {by}.")
    return 0


def cmd_discussion_question_list(args) -> int:
    s = state_store.open_store(args)
    questions, _ = discussion_records(s)
    for question in questions:
        blocking = "blocking" if question.get("blocking") else "non-blocking"
        print(
            f"{question['id']} [{question['status']}, {blocking}] "
            f"REQs: {', '.join(question.get('requirements', []))} - {question['text']}"
        )
        print(f"  Owner: {question.get('owner')}; source: {question.get('source')}")
        if question.get("recommended_default"):
            print(f"  Recommended default (not accepted): {question['recommended_default']}")
        if question.get("answer"):
            print(
                f"  Answer: {question['answer']} "
                f"({question.get('responder')}, {question.get('answered_at')})"
            )
    if not questions:
        print("No requirement questions.")
    return 0


def cmd_discussion_decision_add(args) -> int:
    s = state_store.open_store(args)
    questions, decisions = discussion_records(s)
    requirement_ids = unique_linked_ids(args.req, "requirement")
    question_ids = unique_linked_ids(args.question, "question")
    if not requirement_ids and not question_ids:
        raise SdlcError("A decision must link to at least one question or requirement.")
    for req_id in requirement_ids:
        s.find(s.requirements, req_id, "requirement")
    for question_id in question_ids:
        s.find(questions, question_id, "question")
    by = args.by.strip()
    outcome = args.outcome.strip()
    rationale = args.rationale.strip()
    if not by or not outcome or not rationale:
        raise SdlcError("Decision outcome, rationale and decision maker cannot be blank.")
    timestamp = seams.now()
    decision = {
        "id": state_store.next_id(decisions, "D"),
        "outcome": outcome,
        "rationale": rationale,
        "requirements": requirement_ids,
        "questions": question_ids,
        "created_by": by,
        "created_at": timestamp,
        "updated_by": by,
        "updated_at": timestamp,
    }
    decisions.append(decision)
    s.save_discussions()
    s.log("discussion-decision-add", record=decision)
    print(f"Added {decision['id']} linked to questions/requirements.")
    return 0


def cmd_discussion_decision_update(args) -> int:
    s = state_store.open_store(args)
    _, decisions = discussion_records(s)
    decision = s.find(decisions, args.id.upper(), "decision")
    if args.outcome is None and args.rationale is None:
        raise SdlcError("Provide --outcome or --rationale to update the decision.")
    by = args.by.strip()
    if not by:
        raise SdlcError("Decision maker cannot be blank.")
    previous = decision.copy()
    if args.outcome is not None:
        outcome = args.outcome.strip()
        if not outcome:
            raise SdlcError("Decision outcome cannot be blank.")
        decision["outcome"] = outcome
    if args.rationale is not None:
        rationale = args.rationale.strip()
        if not rationale:
            raise SdlcError("Decision rationale cannot be blank.")
        decision["rationale"] = rationale
    decision["updated_by"] = by
    decision["updated_at"] = seams.now()
    s.save_discussions()
    s.log(
        "discussion-decision-update",
        id=decision["id"],
        previous=previous,
        record=decision,
    )
    print(f"Updated {decision['id']} by {by}.")
    return 0


def cmd_discussion_decision_list(args) -> int:
    s = state_store.open_store(args)
    _, decisions = discussion_records(s)
    for decision in decisions:
        links = [*decision.get("questions", []), *decision.get("requirements", [])]
        print(
            f"{decision['id']} [{', '.join(links)}] {decision['outcome']} "
            f"(updated by {decision.get('updated_by')} at {decision.get('updated_at')})"
        )
        print(f"  Rationale: {decision['rationale']}")
    if not decisions:
        print("No requirement decisions.")
    return 0


def discussion_round_root(s: state_store.Store) -> Path:
    root = s.project_path(s.docs_relative("requirements", "discussions"))
    refuse_symlink_components(s.root, root, "Discussion-round path")
    return root


def refuse_symlink_components(root: Path, target: Path, label: str) -> None:
    try:
        relative = target.relative_to(root)
    except ValueError as exc:
        raise SdlcError(f"{label} must remain inside the project.") from exc
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise SdlcError(f"{label} must not contain symlinks: {current}")
    if not target.resolve().is_relative_to(root.resolve()):
        raise SdlcError(f"{label} must remain inside the project.")


def round_source_bytes(s: state_store.Store, source: str, *, optional: bool = False) -> bytes | None:
    path = s.project_path(source)
    refuse_symlink_components(s.root, path, "Discussion-round source")
    if not path.exists():
        if optional:
            return None
        raise SdlcError(f"Required discussion-round source is missing: {source}")
    if not path.is_file():
        raise SdlcError(f"Discussion-round source must be a regular file: {source}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise SdlcError(f"Cannot read discussion-round source {source}: {exc}") from exc


def round_manifest_ids(values: object, label: str, prefix: str) -> list[str]:
    if not isinstance(values, list) or any(
        not isinstance(value, str) or not re.fullmatch(rf"{prefix}-\d+", value)
        for value in values
    ):
        raise SdlcError(f"Discussion-round manifest has invalid {label} IDs.")
    if len(set(values)) != len(values):
        raise SdlcError(f"Discussion-round manifest has duplicate {label} IDs.")
    return values


def load_discussion_round(
    s: state_store.Store, round_id: str
) -> tuple[dict, list[dict], dict]:
    round_id = round_id.upper()
    if not re.fullmatch(r"RD-\d+", round_id):
        raise SdlcError(f"Invalid discussion-round ID {round_id!r}; expected RD-<number>.")
    rounds_root = discussion_round_root(s)
    directory = rounds_root / round_id
    refuse_symlink_components(s.root, directory, "Discussion-round directory")
    if not directory.is_dir():
        raise SdlcError(f"Unknown discussion round {round_id}.")
    manifest_path = directory / "manifest.json"
    refuse_symlink_components(s.root, manifest_path, "Discussion-round manifest")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"Cannot read discussion-round manifest {round_id}: {exc}") from exc
    if not isinstance(manifest, dict):
        raise SdlcError(f"{round_id} manifest must be an object.")
    if manifest.get("version") != 1 or manifest.get("id") != round_id:
        raise SdlcError(f"{round_id} manifest has an unsupported version or mismatched ID.")
    for field in ("label", "captured_at"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            raise SdlcError(f"{round_id} manifest needs a non-empty {field}.")
    if not isinstance(manifest.get("summary"), str):
        raise SdlcError(f"{round_id} manifest has an invalid summary.")

    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        raise SdlcError(f"{round_id} manifest needs an artifact hash map.")
    contents = {}
    for source, metadata in artifacts.items():
        source_path = Path(source) if isinstance(source, str) else Path()
        if (
            not isinstance(source, str)
            or not source
            or source_path.is_absolute()
            or PureWindowsPath(source).drive
            or source_path.as_posix() != source
            or any(part in ("", ".", "..") for part in source_path.parts)
        ):
            raise SdlcError(f"{round_id} contains an unsafe artifact path {source!r}.")
        if (
            not isinstance(metadata, dict)
            or not isinstance(metadata.get("sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", metadata["sha256"])
        ):
            raise SdlcError(f"{round_id} has invalid hash metadata for {source}.")
        artifact_path = directory / "files" / source_path
        refuse_symlink_components(directory, artifact_path, "Discussion-round artifact")
        if not artifact_path.is_file():
            raise SdlcError(f"{round_id} artifact is missing: {source}.")
        try:
            content = artifact_path.read_bytes()
        except OSError as exc:
            raise SdlcError(f"Cannot read {round_id} artifact {source}: {exc}") from exc
        if hashlib.sha256(content).hexdigest() != metadata["sha256"]:
            raise SdlcError(f"{round_id} artifact changed: {source}.")
        contents[source] = content
    for required in (REQUIREMENTS_ARTIFACT, DISCUSSION_ARTIFACT):
        if required not in contents:
            raise SdlcError(f"{round_id} is missing required artifact {required}.")
    try:
        requirements = json.loads(contents[REQUIREMENTS_ARTIFACT])
        discussions = json.loads(contents[DISCUSSION_ARTIFACT])
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"{round_id} contains invalid JSON snapshot data: {exc}") from exc
    if not isinstance(requirements, list) or any(
        not isinstance(item, dict) or not isinstance(item.get("id"), str)
        for item in requirements
    ):
        raise SdlcError(f"{round_id} has an invalid requirement-register snapshot.")
    if (
        not isinstance(discussions, dict)
        or not isinstance(discussions.get("questions"), list)
        or not isinstance(discussions.get("decisions"), list)
        or any(
            not isinstance(item, dict) or not isinstance(item.get("id"), str)
            for item in discussions["questions"] + discussions["decisions"]
        )
    ):
        raise SdlcError(f"{round_id} has an invalid question/decision snapshot.")
    req_ids = round_manifest_ids(manifest.get("requirements"), "requirement", "REQ")
    question_ids = round_manifest_ids(manifest.get("questions"), "question", "Q")
    decision_ids = round_manifest_ids(manifest.get("decisions"), "decision", "D")
    if req_ids != sorted(item["id"] for item in requirements):
        raise SdlcError(f"{round_id} requirement links do not match its register snapshot.")
    if question_ids != sorted(
        item.get("id") for item in discussions["questions"] if isinstance(item, dict)
    ):
        raise SdlcError(f"{round_id} question links do not match its discussion snapshot.")
    if decision_ids != sorted(
        item.get("id") for item in discussions["decisions"] if isinstance(item, dict)
    ):
        raise SdlcError(f"{round_id} decision links do not match its discussion snapshot.")
    return manifest, requirements, discussions


def discussion_round_issues(s: state_store.Store) -> list[str]:
    errors = []
    try:
        rounds_root = discussion_round_root(s)
    except SdlcError as exc:
        return [str(exc)]
    if not rounds_root.exists():
        return errors
    if not rounds_root.is_dir():
        return [f"Discussion-round path is not a directory: {rounds_root.relative_to(s.root).as_posix()}."]
    manifests = []
    try:
        directories = sorted(rounds_root.iterdir())
    except OSError as exc:
        return [f"Cannot read discussion-round directory {rounds_root}: {exc}"]
    for directory in directories:
        if not directory.name.startswith("RD-"):
            continue
        if not re.fullmatch(r"RD-\d+", directory.name):
            errors.append(f"Invalid discussion-round directory name {directory.name!r}.")
            continue
        try:
            manifest, _, _ = load_discussion_round(s, directory.name)
        except SdlcError as exc:
            errors.append(str(exc))
            continue
        manifests.append(manifest)
    labels = {}
    for manifest in manifests:
        key = manifest["label"].casefold()
        if key in labels:
            errors.append(
                f"Discussion rounds {labels[key]} and {manifest['id']} have duplicate labels."
            )
        else:
            labels[key] = manifest["id"]
    return errors


def cmd_req_round_capture(args) -> int:
    s = state_store.open_store(args)
    label = args.label.strip()
    summary = args.summary.strip() if args.summary is not None else ""
    if not label:
        raise SdlcError("Discussion-round label cannot be blank.")
    if args.summary is not None and not summary:
        raise SdlcError("Discussion-round summary cannot be blank when supplied.")
    if issues := discussion_round_issues(s):
        raise SdlcError(issues[0])
    rounds_root = discussion_round_root(s)
    existing = []
    if rounds_root.is_dir():
        for directory in rounds_root.iterdir():
            if re.fullmatch(r"RD-\d+", directory.name):
                manifest, _, _ = load_discussion_round(s, directory.name)
                existing.append(manifest)
    if any(manifest["label"].casefold() == label.casefold() for manifest in existing):
        raise SdlcError(f"Discussion-round label {label!r} is already in use.")
    if issues := tracker_validation.discussion_state_issues(s):
        raise SdlcError(issues[0])

    questions, decisions = discussion_records(s)
    if any(not isinstance(item.get("id"), str) for item in s.requirements):
        raise SdlcError("Cannot capture a register with invalid requirement IDs.")
    round_id = state_store.next_id([{"id": item["id"]} for item in existing], "RD")
    if (rounds_root / round_id).exists() or (rounds_root / round_id).is_symlink():
        raise SdlcError(f"Discussion round {round_id} already exists; it was not overwritten.")

    contents = {}
    srs_source = s.docs_relative("requirements", "srs.md")
    srs_bytes = round_source_bytes(s, srs_source, optional=True)
    if srs_bytes is not None:
        contents[srs_source] = srs_bytes
    contents[REQUIREMENTS_ARTIFACT] = round_source_bytes(s, REQUIREMENTS_ARTIFACT)
    discussion_bytes = round_source_bytes(s, DISCUSSION_ARTIFACT, optional=True)
    contents[DISCUSSION_ARTIFACT] = (
        discussion_bytes
        if discussion_bytes is not None
        else (json.dumps(s.discussions, indent=2) + "\n").encode("utf-8")
    )
    manifest = {
        "version": 1,
        "id": round_id,
        "label": label,
        "summary": summary,
        "captured_at": seams.now(),
        "requirements": sorted(item["id"] for item in s.requirements),
        "questions": sorted(item["id"] for item in questions),
        "decisions": sorted(item["id"] for item in decisions),
        "artifacts": {
            source: {"sha256": hashlib.sha256(data).hexdigest()}
            for source, data in sorted(contents.items())
        },
    }
    try:
        rounds_root.mkdir(parents=True, exist_ok=True)
        refuse_symlink_components(s.root, rounds_root, "Discussion-round path")
        target = rounds_root / round_id
        if target.exists() or target.is_symlink():
            raise SdlcError(
                f"Discussion round {round_id} already exists; it was not overwritten."
            )
        with tempfile.TemporaryDirectory(prefix=".staging-", dir=rounds_root) as temporary:
            staged = Path(temporary) / round_id
            staged.mkdir()
            for source, data in contents.items():
                destination = staged / "files" / Path(source)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
            (staged / "manifest.json").write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            staged.rename(target)
    except SdlcError:
        raise
    except OSError as exc:
        raise SdlcError(f"Cannot capture discussion round {round_id}: {exc}") from exc
    print(f"Captured {round_id} ({label}) at {target.relative_to(s.root).as_posix()}.")
    return 0


def round_requirement_map(records: list[dict]) -> dict[str, dict]:
    return {record["id"]: record for record in records}


def round_linked_ids(requirement_id: str, discussions: dict) -> tuple[list[str], list[str]]:
    questions = [
        item["id"] for item in discussions["questions"]
        if requirement_id in item.get("requirements", [])
    ]
    question_ids = set(questions)
    decisions = [
        item["id"] for item in discussions["decisions"]
        if requirement_id in item.get("requirements", [])
        or question_ids.intersection(item.get("questions", []))
    ]
    return sorted(questions), sorted(decisions)


def discussion_round_diff_markdown(
    old_manifest: dict,
    old_requirements: list[dict],
    old_discussions: dict,
    new_manifest: dict,
    new_requirements: list[dict],
    new_discussions: dict,
) -> str:
    before = round_requirement_map(old_requirements)
    after = round_requirement_map(new_requirements)
    lines = [
        f"# Discussion round diff: {old_manifest['id']} -> {new_manifest['id']}",
        "",
        f"- **Earlier round:** {old_manifest['label']} ({old_manifest['captured_at']})",
        f"- **Later round:** {new_manifest['label']} ({new_manifest['captured_at']})",
        "",
    ]
    missing = object()

    def is_deferred(requirement: dict) -> bool:
        return bool(requirement.get("deferral_reason") and requirement.get("target_release"))

    added_ids = sorted(after.keys() - before.keys())
    removed_ids = sorted(
        (before.keys() - after.keys())
        | {req_id for req_id, req in after.items() if req.get("status") == "removed"}
    )
    deferred_ids = sorted(
        req_id for req_id in before.keys() & after.keys()
        if is_deferred(after[req_id]) and not is_deferred(before[req_id])
        and req_id not in removed_ids
    )
    ignored_fields = {"id", "created_at", "updated_at", "revision", "history", "status"}

    def requirement_fields(req_id: str) -> set[str]:
        return (before[req_id].keys() | after[req_id].keys()) - ignored_fields

    changed_ids = sorted(
        req_id for req_id in before.keys() & after.keys()
        if req_id not in removed_ids and req_id not in deferred_ids
        and any(
            before[req_id].get(field) != after[req_id].get(field)
            for field in requirement_fields(req_id)
        )
    )
    lines.extend(("## Requirements added", ""))
    if not added_ids:
        lines.extend(("_None._", ""))
    for req_id in added_ids:
        record = after[req_id]
        lines.append(f"- **{req_id}**: {baseline_records.markdown_json_value(record.get('title'))}")
        if is_deferred(record):
            lines.append(
                f"  - Deferred to {baseline_records.markdown_json_value(record.get('target_release'))}; "
                f"rationale: {baseline_records.markdown_json_value(record.get('deferral_reason'))}"
            )
    lines.extend(("## Requirements changed", ""))
    if not changed_ids:
        lines.extend(("_None._", ""))
    for req_id in changed_ids:
        lines.extend((f"### {req_id}", ""))
        for field in sorted(requirement_fields(req_id)):
            old_value, new_value = before[req_id].get(field, missing), after[req_id].get(field, missing)
            if old_value == new_value:
                continue
            old_text = "`(not set)`" if old_value is missing else baseline_records.markdown_json_value(old_value)
            new_text = "`(not set)`" if new_value is missing else baseline_records.markdown_json_value(new_value)
            lines.append(f"- **{field}**: old {old_text} -> new {new_text}")
        linked_questions, linked_decisions = round_linked_ids(req_id, new_discussions)
        if linked_questions:
            lines.append(f"- **Linked questions:** {', '.join(linked_questions)}")
        if linked_decisions:
            lines.append(f"- **Linked decisions:** {', '.join(linked_decisions)}")
        lines.append("")
    lines.extend(("## Requirements deferred", ""))
    if not deferred_ids:
        lines.extend(("_None._", ""))
    for req_id in deferred_ids:
        record = after[req_id]
        lines.append(
            f"- **{req_id}** to {baseline_records.markdown_json_value(record.get('target_release'))}; "
            f"rationale: {baseline_records.markdown_json_value(record.get('deferral_reason'))}"
        )
        linked_questions, linked_decisions = round_linked_ids(req_id, new_discussions)
        if linked_questions:
            lines.append(f"  - Linked questions: {', '.join(linked_questions)}")
        if linked_decisions:
            lines.append(f"  - Linked decisions: {', '.join(linked_decisions)}")
    lines.extend(("## Requirements removed", ""))
    if not removed_ids:
        lines.extend(("_None._", ""))
    for req_id in removed_ids:
        record = after.get(req_id, before.get(req_id, {}))
        rationale = record.get("rationale") or "Not recorded"
        lines.append(f"- **{req_id}**: {baseline_records.markdown_json_value(record.get('title'))}")
        lines.append(f"  - Rationale: {baseline_records.markdown_json_value(rationale)}")

    def append_record_changes(
        title: str, old_records: list[dict], new_records: list[dict], id_field: str
    ) -> None:
        old_map = {item[id_field]: item for item in old_records}
        new_map = {item[id_field]: item for item in new_records}
        additions = sorted(new_map.keys() - old_map.keys())
        removals = sorted(old_map.keys() - new_map.keys())
        changes = sorted(
            record_id for record_id in old_map.keys() & new_map.keys()
            if old_map[record_id] != new_map[record_id]
        )
        lines.extend((f"## {title}", ""))
        if not additions and not removals and not changes:
            lines.extend(("_None._", ""))
            return
        for record_id in additions:
            lines.append(f"- **{record_id}** added: {baseline_records.markdown_json_value(new_map[record_id])}")
        for record_id in removals:
            lines.append(f"- **{record_id}** removed: {baseline_records.markdown_json_value(old_map[record_id])}")
        for record_id in changes:
            lines.append(f"- **{record_id}** changed:")
            for field in sorted(old_map[record_id].keys() | new_map[record_id].keys()):
                old_value = old_map[record_id].get(field, missing)
                new_value = new_map[record_id].get(field, missing)
                if old_value == new_value:
                    continue
                old_text = "`(not set)`" if old_value is missing else baseline_records.markdown_json_value(old_value)
                new_text = "`(not set)`" if new_value is missing else baseline_records.markdown_json_value(new_value)
                lines.append(f"  - **{field}**: old {old_text} -> new {new_text}")
        lines.append("")

    append_record_changes(
        "Questions", old_discussions["questions"], new_discussions["questions"], "id"
    )
    append_record_changes(
        "Decisions", old_discussions["decisions"], new_discussions["decisions"], "id"
    )
    return "\n".join(lines).rstrip() + "\n"


def cmd_req_round_diff(args) -> int:
    s = state_store.open_store(args)
    old_manifest, old_requirements, old_discussions = load_discussion_round(s, args.old)
    new_manifest, new_requirements, new_discussions = load_discussion_round(s, args.new)
    print(
        discussion_round_diff_markdown(
            old_manifest, old_requirements, old_discussions,
            new_manifest, new_requirements, new_discussions,
        ),
        end="",
    )
    return 0
