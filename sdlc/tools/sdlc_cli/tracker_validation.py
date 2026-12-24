"""Tracker validation, audits and freshness warnings."""
from __future__ import annotations

import datetime as _dt
import re
import subprocess
from pathlib import Path

from . import (
    autonomy_policy, baseline_records, change_control, change_review, deployment_records, documentation, gates,
    github_approvals, issue_projection, lifecycle, requirement_discussion, requirement_register, risk_routing, seams,
    state_store, sync_state, task_batches, ux_workflow, verification_runner,
)
from .core import (
    GATE_ORDER, GITHUB_PROJECT_REF, PHASE_GATE, REQ_ENDORSEMENT_DECISIONS, REQ_MATURITIES,
    SdlcError, TASK_IMPACT_DECISIONS, VAGUE_REQ_TERMS,
)


def proposal_warnings(s: state_store.Store) -> list[str]:
    path = s.project_path("docs/business/proposal.md")
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError) as exc:
        return [f"Proposal could not be read: {exc}"]
    references = {ref.upper() for ref in re.findall(r"\bREQ-\d+\b", text, re.IGNORECASE)}
    requirements = {r["id"]: r for r in s.requirements}
    active_must = {rid for rid, r in requirements.items()
                   if r["priority"] == "must" and r["status"] != "removed"}
    warnings = []
    for rid in sorted(references):
        if rid not in requirements:
            warnings.append(f"Proposal references unknown requirement {rid}.")
        elif requirements[rid]["status"] == "removed":
            warnings.append(f"Proposal references removed requirement {rid}.")
    for rid in sorted(active_must - references):
        warnings.append(f"Proposal omits active must-have requirement {rid}.")
    return warnings


def has_verification_tier_section(text: str) -> bool:
    fence_char = None
    fence_length = 0
    heading = re.compile(r"^#{1,6}[ \t]+Verification[ \t]+tier[ \t]*#*[ \t]*$", re.IGNORECASE)
    for line in text.splitlines():
        fence = re.match(r"^[ \t]*(`{3,}|~{3,})", line)
        if fence:
            marker = fence.group(1)
            if fence_char is None:
                fence_char, fence_length = marker[0], len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_length:
                fence_char, fence_length = None, 0
            continue
        if fence_char is None and heading.match(line):
            return True
    return False


def verification_tier_warnings(s: state_store.Store) -> list[str]:
    warnings = []
    for cr in s.change_requests:
        if cr.get("status") == "historical" or cr.get("verification_tier_required") is not True:
            continue
        cr_id = cr.get("id", "Change request")
        document = cr.get("document")
        if not isinstance(document, str) or not document:
            warnings.append(f"{cr_id} has no document to check for a Verification tier section.")
            continue
        if not s.project_path(document).is_file():
            warnings.append(f"{cr_id} document is missing a Verification tier section: {document}.")
            continue
        try:
            text = gates.artifact_bytes(s, document).decode("utf-8")
        except SdlcError as exc:
            warnings.append(f"{cr_id} document could not be checked for a Verification tier section: {exc}")
            continue
        except UnicodeDecodeError:
            warnings.append(f"{cr_id} document must be UTF-8 to check for a Verification tier section.")
            continue
        if not has_verification_tier_section(text):
            warnings.append(f"{cr_id} document is missing a 'Verification tier' section.")
    return warnings


def srs_header_warnings(s: state_store.Store) -> list[str]:
    srs_artifact = s.docs_relative("requirements", "srs.md")
    path = s.project_path(srs_artifact)
    if not path.exists():
        return []
    try:
        text = gates.artifact_bytes(s, srs_artifact).decode("utf-8")
    except (SdlcError, UnicodeError) as exc:
        return [f"{srs_artifact} header could not be checked: {exc}"]
    first_section = re.search(r"(?m)^##[ \t]+", text)
    header = text[:first_section.start()] if first_section else text
    statuses = sorted({
        status.casefold() for status in re.findall(r"\b(?:approved|pending|baselined)\b", header, re.IGNORECASE)
    })
    if not statuses:
        return []
    return [
        f"{srs_artifact} header contains approval-status wording ({', '.join(statuses)}); "
        "use status, the baseline manifest, or an approved edition to check approval."
    ]


def file_change_time(root: Path, relative_path: str) -> float | None:
    path = root / relative_path
    if not path.is_file():
        return None
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", relative_path],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if status.returncode == 0 and not status.stdout.strip():
            tracked = subprocess.run(
                ["git", "ls-files", "--error-unmatch", "--", relative_path],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if tracked.returncode == 0:
                commit = subprocess.run(
                    ["git", "log", "-1", "--format=%ct", "--", relative_path],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                value = commit.stdout.strip()
                if commit.returncode == 0 and re.fullmatch(r"\d+", value):
                    return float(value)
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def accepted_adr_sources(s: state_store.Store, warnings: list[str]) -> list[str]:
    sources = []
    adr_dir = s.project_path("docs/adr")
    if adr_dir.is_dir():
        for path in sorted(adr_dir.glob("*.md")):
            relative_path = path.relative_to(s.root).as_posix()
            try:
                header = "\n".join(path.read_text(encoding="utf-8").splitlines()[:5])
            except (OSError, UnicodeError) as exc:
                warnings.append(
                    f"Could not inspect {relative_path} to determine whether it is an accepted ADR: {exc}"
                )
                continue
            if re.search(r"(?m)^Status:\s*Accepted\b", header, re.IGNORECASE):
                sources.append(relative_path)
    return sources


def instruction_freshness_warnings(
    s: state_store.Store,
    instruction_path: str,
    sources: list[str],
    required: bool,
) -> list[str]:
    warnings = []
    instruction = s.root / instruction_path
    if not instruction.is_file():
        if required:
            warnings.append(
                f"{instruction_path} is missing after G3 approval or started/completed work; "
                "create it from approved sources."
            )
        return warnings
    if not sources:
        return warnings

    instruction_time = file_change_time(s.root, instruction_path)
    if instruction_time is None:
        warnings.append(f"Could not determine the modification time of {instruction_path}.")
        return warnings

    source_times = []
    for source in sources:
        source_time = file_change_time(s.root, source)
        if source_time is None:
            warnings.append(f"Could not determine the modification time of freshness source {source}.")
        else:
            source_times.append((source_time, source))
    if source_times:
        newest_time, newest_source = max(source_times)
        if instruction_time < newest_time:
            warnings.append(
                f"{instruction_path} is older than {newest_source}; review and update it from "
                "the approved source."
            )
    return warnings


def product_instruction_warnings(s: state_store.Store) -> list[str]:
    warnings = []
    implementation_started = s.approved("G3") or any(
        task["status"] in ("in-progress", "done") for task in s.tasks
    )
    product_path = ".github/instructions/product.instructions.md"
    product_file = s.root / product_path
    sources = []
    if product_file.is_file():
        sources = accepted_adr_sources(s, warnings)
        sources.extend(
            relative_path
            for relative_path in (
                s.docs_relative("design", "architecture.md"),
                s.docs_relative("architecture", "architecture.md"),
            )
            if s.project_path(relative_path).is_file()
        )
    warnings.extend(
        instruction_freshness_warnings(s, product_path, sources, implementation_started)
    )

    if s.project.get("ux") is not None and s.approved("UX"):
        ux_spec = s.docs_relative("ux", "ux-spec.md")
        ux_sources = [ux_spec] if s.project_path(ux_spec).is_file() else []
        warnings.extend(
            instruction_freshness_warnings(
                s,
                ".github/instructions/frontend.instructions.md",
                ux_sources,
                implementation_started,
            )
        )
    return warnings


def discussion_state_issues(s: state_store.Store) -> list[str]:
    errors = []
    try:
        questions, decisions = requirement_discussion.discussion_records(s)
    except SdlcError as exc:
        return [str(exc)]

    requirement_ids = {req.get("id") for req in s.requirements if isinstance(req, dict)}
    question_ids = set()
    decision_ids = set()

    def valid_links(record: dict, key: str, valid_ids: set[str], label: str) -> None:
        links = record.get(key)
        if not isinstance(links, list) or not links:
            errors.append(f"{record.get('id', 'Discussion record')} needs linked {label} IDs.")
            return
        if any(not isinstance(value, str) or not value.strip() for value in links):
            errors.append(f"{record.get('id', 'Discussion record')} has invalid {label} links.")
            return
        if len({value.casefold() for value in links}) != len(links):
            errors.append(f"{record.get('id', 'Discussion record')} has duplicate {label} links.")
        for value in links:
            if value not in valid_ids:
                errors.append(f"{record.get('id', 'Discussion record')} links unknown {label} {value}.")

    for record in questions:
        if not isinstance(record, dict):
            errors.append("Requirement discussion contains an invalid question record.")
            continue
        question_id = record.get("id")
        if not isinstance(question_id, str) or not re.fullmatch(r"Q-\d+", question_id):
            errors.append(f"Question has invalid ID {question_id!r}; expected Q-<number>.")
        elif question_id in question_ids:
            errors.append(f"Duplicate question ID {question_id}.")
        else:
            question_ids.add(question_id)
        for field in ("text", "source", "owner", "created_at"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"{question_id or 'Question'} needs a non-empty {field}.")
        if not isinstance(record.get("blocking"), bool):
            errors.append(f"{question_id or 'Question'} has an invalid blocking flag.")
        valid_links(record, "requirements", requirement_ids, "requirement")
        default = record.get("recommended_default")
        if default is not None and (not isinstance(default, str) or not default.strip()):
            errors.append(f"{question_id or 'Question'} has an invalid recommended default.")
        status = record.get("status")
        if status not in ("open", "answered"):
            errors.append(f"{question_id or 'Question'} has invalid status {status!r}.")
        if status == "open":
            if any(record.get(field) is not None for field in ("answer", "responder", "answered_at")):
                errors.append(f"{question_id or 'Question'} is open but contains answer metadata.")
        elif status == "answered":
            for field in ("answer", "responder", "answered_at"):
                if not isinstance(record.get(field), str) or not record[field].strip():
                    errors.append(f"{question_id or 'Question'} is answered but has no {field}.")

    for record in decisions:
        if not isinstance(record, dict):
            errors.append("Requirement discussion contains an invalid decision record.")
            continue
        decision_id = record.get("id")
        if not isinstance(decision_id, str) or not re.fullmatch(r"D-\d+", decision_id):
            errors.append(f"Decision has invalid ID {decision_id!r}; expected D-<number>.")
        elif decision_id in decision_ids:
            errors.append(f"Duplicate decision ID {decision_id}.")
        else:
            decision_ids.add(decision_id)
        for field in ("outcome", "rationale", "created_by", "created_at", "updated_by", "updated_at"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"{decision_id or 'Decision'} needs a non-empty {field}.")
        if not record.get("requirements") and not record.get("questions"):
            errors.append(f"{decision_id or 'Decision'} needs a linked question or requirement.")
        if record.get("requirements"):
            valid_links(record, "requirements", requirement_ids, "requirement")
        if record.get("questions"):
            valid_links(record, "questions", question_ids, "question")

    events = s.history()
    for records, prefix, label in (
        (questions, "discussion-question-", "question"),
        (decisions, "discussion-decision-", "decision"),
    ):
        by_id = {
            record.get("id"): record for record in records
            if isinstance(record, dict) and isinstance(record.get("id"), str)
        }
        grouped = {}
        for event in events:
            event_type = event.get("event", "")
            if not isinstance(event_type, str) or not event_type.startswith(prefix):
                continue
            snapshot = event.get("record")
            record_id = event.get("id")
            if record_id is None and isinstance(snapshot, dict):
                record_id = snapshot.get("id")
            if not isinstance(record_id, str):
                errors.append(f"History contains a {label} event with an invalid ID.")
                continue
            grouped.setdefault(record_id, []).append(event)
        for record_id, record in by_id.items():
            record_events = grouped.pop(record_id, [])
            if not record_events or record_events[0].get("event") != f"{prefix}add":
                errors.append(f"{record_id} has no matching {label} creation history event.")
                continue
            prior = None
            seen_events = []
            for index, event in enumerate(record_events):
                if event in seen_events:
                    continue
                seen_events.append(event)
                snapshot = event.get("record")
                if not isinstance(snapshot, dict) or snapshot.get("id") != record_id:
                    errors.append(f"{record_id} has an invalid {label} history snapshot.")
                    break
                if prior is None:
                    if "previous" in event:
                        errors.append(f"{record_id} creation history unexpectedly has a previous snapshot.")
                elif event.get("previous") != prior:
                    errors.append(f"{record_id} {label} history does not preserve its prior snapshot.")
                prior = snapshot
            if prior is not None and prior != record:
                errors.append(f"{record_id} does not match its latest {label} history snapshot.")
        for record_id in grouped:
            errors.append(f"History contains {label} {record_id} that is missing from the registry.")
    return errors


def find_issues(s: state_store.Store) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    p = s.project
    events = s.history()
    try:
        batches = task_batches.load_batch_state(s)["batches"]
        batch_events = {}
        for event in events:
            if event.get("event") in (
                "task-batch-plan", "task-batch-authorize", "task-batch-stop",
                "task-batch-complete", "task-batch-task-start",
            ):
                batch_events.setdefault((event["event"], event.get("id")), []).append(event)
        task_ids = {task["id"] for task in s.tasks}
        for batch in batches:
            batch_id = batch["id"]
            if not set(batch["task_ids"]).issubset(task_ids):
                errors.append(f"{batch_id} references unknown tasks.")
            for event_name, details in (
                ("task-batch-plan", {
                    key: batch[key] for key in
                    ("task_ids", "dependency_order", "task_paths", "g3_fingerprint", "plan_fingerprint")
                }),
                ("task-batch-authorize", {
                    "task_ids": batch["task_ids"],
                    "by": batch["authorized_by"],
                    "authorized_at": batch["authorized_at"],
                    "plan_fingerprint": batch["plan_fingerprint"],
                }),
            ):
                matches = batch_events.pop((event_name, batch_id), [])
                if event_name == "task-batch-authorize" and batch["authorized_by"] is None:
                    if not matches and batch["status"] in ("planned", "stopped"):
                        continue
                elif len(matches) == 1 and all(matches[0].get(k) == v for k, v in details.items()):
                    continue
                errors.append(f"{batch_id} does not match its {event_name} history.")
            if batch["status"] == "stopped":
                stop_events = batch_events.pop(("task-batch-stop", batch_id), [])
                if (
                    len(stop_events) != 1
                    or stop_events[0].get("reason") != batch["stop_reason"]
                    or stop_events[0].get("completed_task_ids") != batch["completed_task_ids"]
                    or stop_events[0].get("outstanding_task_ids") != batch["outstanding_task_ids"]
                ):
                    errors.append(f"{batch_id} does not match its task-batch-stop history.")
            elif batch["status"] == "completed":
                completion_events = batch_events.pop(("task-batch-complete", batch_id), [])
                if (
                    len(completion_events) != 1
                    or completion_events[0].get("completed_task_ids") != batch["completed_task_ids"]
                ):
                    errors.append(f"{batch_id} does not match its task-batch-complete history.")
            starts = batch_events.pop(("task-batch-task-start", batch_id), [])
            started_ids = [event.get("task_id") for event in starts]
            if len(started_ids) != len(set(started_ids)) or any(
                task_id not in batch["task_ids"] for task_id in started_ids
            ):
                errors.append(f"{batch_id} contains invalid task-start history.")
            if any(
                event.get("paths") != batch["task_paths"].get(event.get("task_id"))
                for event in starts
            ):
                errors.append(f"{batch_id} task-start history does not match its path scope.")
            expected_started = set(batch["completed_task_ids"])
            if batch["active_task_id"] is not None:
                expected_started.add(batch["active_task_id"])
            if set(started_ids) != expected_started:
                errors.append(f"{batch_id} task-start history does not match its progress.")
            try:
                scoped_paths = task_batches.batch_task_paths(
                    s,
                    batch["task_ids"],
                    [
                        f"{task_id}={path}"
                        for task_id, paths in batch["task_paths"].items()
                        for path in paths
                    ],
                )
                if scoped_paths != batch["task_paths"]:
                    errors.append(f"{batch_id} task paths are not normalized.")
            except SdlcError as exc:
                errors.append(f"{batch_id}: {exc}")
        for event_name, batch_id in batch_events:
            errors.append(f"{event_name} history for {batch_id} has no batch record.")
    except SdlcError as exc:
        errors.append(str(exc))
    try:
        pending_entries = sync_state.load_pending_sync_state(s)["entries"]
        record_events = {}
        resolution_events = {}
        verification_events = {}
        successful_syncs = {}
        for event in events:
            if event.get("event") == "issues-pending-record":
                snapshot = event.get("entry")
                if isinstance(snapshot, dict) and isinstance(snapshot.get("id"), str):
                    record_events.setdefault(snapshot["id"], []).append(event)
            elif event.get("event") == "issues-pending-resolve":
                record_id = event.get("id")
                if isinstance(record_id, str):
                    resolution_events.setdefault(record_id, []).append(event)
            elif event.get("event") == "issues-pending-verify":
                entry_id = event.get("id")
                action_results = event.get("action_results")
                verified_action_ids = event.get("verified_action_ids")
                verification_sha256 = event.get("verification_sha256")
                verification_valid = (
                    not isinstance(entry_id, str)
                    or not isinstance(event.get("repository"), str)
                    or not isinstance(event.get("project"), str)
                    or not isinstance(event.get("at"), str)
                    or not isinstance(action_results, list)
                    or not isinstance(verified_action_ids, list)
                    or any(
                        not isinstance(result, dict)
                        or set(result) != {"action_id", "outcome", "verified", "reason"}
                        or not isinstance(result.get("action_id"), str)
                        or not re.fullmatch(r"[0-9a-f]{64}", result["action_id"])
                        or result.get("outcome") not in ("applied", "failed", "unknown")
                        or type(result.get("verified")) is not bool
                        or not isinstance(result.get("reason"), str)
                        for result in action_results or []
                    )
                    or len({
                        result["action_id"] for result in action_results or []
                        if isinstance(result, dict) and isinstance(result.get("action_id"), str)
                    }) != len(action_results or [])
                    or any(
                        not isinstance(action_id, str)
                        or not re.fullmatch(r"[0-9a-f]{64}", action_id)
                        for action_id in verified_action_ids or []
                    )
                    or verified_action_ids != sorted({
                        result["action_id"] for result in action_results or []
                        if isinstance(result, dict) and result.get("verified") is True
                    })
                    or not isinstance(verification_sha256, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", verification_sha256)
                    or sync_state.pending_sync_verification_fingerprint(
                        entry_id,
                        event["repository"],
                        event["project"],
                        action_results or [],
                        event["at"],
                    ) != verification_sha256
                )
                if verification_valid:
                    errors.append("An issues-pending-verify history event is invalid.")
                elif isinstance(entry_id, str) and isinstance(verification_sha256, str):
                    verification_events.setdefault((entry_id, verification_sha256), []).append(event)
            elif event.get("event") == "issues-sync" and event.get("sync_sha256"):
                sync_digest = event.get("sync_sha256")
                sync_actions = event.get("action_ids")
                sync_valid = (
                    not isinstance(sync_digest, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", sync_digest)
                    or not isinstance(sync_actions, list)
                    or any(not isinstance(action_id, str) for action_id in sync_actions)
                    or len(sync_actions) != len(set(sync_actions))
                    or not isinstance(event.get("repo"), str)
                    or not isinstance(event.get("project"), str)
                    or not isinstance(event.get("checkpoint", "manual"), str)
                    or (
                        event.get("records_sha256") is not None
                        and (
                            not isinstance(event["records_sha256"], str)
                            or not re.fullmatch(r"[0-9a-f]{64}", event["records_sha256"])
                        )
                    )
                    or sync_state.pending_sync_fingerprint(
                        event["repo"],
                        event["project"],
                        sync_actions,
                        event.get("records_sha256"),
                        event.get("checkpoint", "manual"),
                    ) != event["sync_sha256"]
                )
                if sync_valid:
                    errors.append("An issues-sync history event has an invalid sync fingerprint.")
                elif isinstance(sync_digest, str):
                    successful_syncs.setdefault(sync_digest, []).append(event)
        pending_ids = set()
        for entry in pending_entries:
            entry_id = entry["id"]
            pending_ids.add(entry_id)
            creates = record_events.pop(entry_id, [])
            creation_event = creates[0] if len(creates) == 1 else None
            if len(creates) != 1:
                errors.append(f"{entry_id} has no unique pending-sync creation history.")
                original = None
            else:
                original = creation_event.get("entry")
                if (
                    not isinstance(original, dict)
                    or original.get("preview_sha256") != entry["preview_sha256"]
                    or original.get("repository") != entry["repository"]
                    or original.get("project") != entry["project"]
                    or original.get("checkpoint") != entry["checkpoint"]
                    or original.get("decision") != entry["decision"]
                    or original.get("records_sha256") != entry["records_sha256"]
                ):
                    errors.append(f"{entry_id} does not match its pending-sync creation history.")
                    original = None
            resolves = resolution_events.pop(entry_id, [])
            if original is None:
                continue
            original_ids = original.get("action_ids")
            if (
                not isinstance(original_ids, list)
                or not original_ids
                or any(not isinstance(action_id, str) for action_id in original_ids)
                or len(original_ids) != len(set(original_ids))
                or any(not re.fullmatch(r"[0-9a-f]{64}", action_id) for action_id in original_ids)
            ):
                errors.append(f"{entry_id} has invalid original action history.")
                continue
            action_outcomes = (
                creation_event.get("action_outcomes", [])
                if creation_event is not None else []
            )
            if (
                not isinstance(action_outcomes, list)
                or any(
                    not sync_state.valid_sync_action_outcome(outcome, set(original_ids))
                    for outcome in action_outcomes or []
                )
                or len({
                    outcome["action_id"] for outcome in action_outcomes or []
                    if isinstance(outcome, dict) and isinstance(outcome.get("action_id"), str)
                }) != len(action_outcomes or [])
            ):
                errors.append(f"{entry_id} has invalid per-action outcome history.")
                continue
            current_original_ids = sorted(
                set(entry["action_ids"]).union(entry["resolved_action_ids"])
            )
            if (
                sorted(original_ids) != current_original_ids
                or sync_state.pending_sync_fingerprint(
                    entry["repository"],
                    entry["project"],
                    original_ids,
                    entry["records_sha256"],
                    entry["checkpoint"],
                ) != entry["preview_sha256"]
            ):
                errors.append(f"{entry_id} original action scope does not match its preview.")
                continue
            remaining = set(original_ids)
            resolved = set()
            for resolution in resolves:
                covered = resolution.get("covered_action_ids")
                sync_sha = resolution.get("sync_sha256")
                verification_sha = resolution.get("verification_sha256")
                valid_resolution = (
                    not isinstance(covered, list)
                    or not covered
                    or any(not isinstance(action_id, str) for action_id in covered)
                    or len(covered) != len(set(covered))
                    or not set(covered).issubset(remaining)
                )
                if valid_resolution:
                    errors.append(f"{entry_id} has an invalid pending-sync resolution scope.")
                    continue
                if isinstance(verification_sha, str):
                    verification_matches = verification_events.get(
                        (entry_id, verification_sha), []
                    )
                    if (
                        len(verification_matches) != 1
                        or verification_matches[0].get("repository", "").casefold()
                        != entry["repository"].casefold()
                        or verification_matches[0].get("project", "").casefold()
                        != entry["project"].casefold()
                        or not set(covered).issubset(
                            verification_matches[0].get("verified_action_ids", [])
                        )
                    ):
                        errors.append(
                            f"{entry_id} has a resolution not covered by read-only verification."
                        )
                        continue
                else:
                    sync_matches = (
                        successful_syncs.get(sync_sha, [])
                        if isinstance(sync_sha, str) else []
                    )
                    if (
                        len(sync_matches) != 1
                        or not isinstance(sync_matches[0].get("repo"), str)
                        or not isinstance(sync_matches[0].get("project"), str)
                        or sync_matches[0].get("repo", "").casefold()
                        != entry["repository"].casefold()
                        or sync_matches[0].get("project", "").casefold()
                        != entry["project"].casefold()
                        or not set(covered).issubset(sync_matches[0].get("action_ids", []))
                    ):
                        errors.append(
                            f"{entry_id} has a resolution not covered by a successful matching sync."
                        )
                        continue
                remaining.difference_update(covered)
                resolved.update(covered)
                if resolution.get("remaining_action_ids") != sorted(remaining):
                    errors.append(f"{entry_id} resolution history has an inconsistent remainder.")
            if sorted(remaining) != entry["action_ids"] or sorted(resolved) != entry["resolved_action_ids"]:
                errors.append(f"{entry_id} current action state does not match its resolution history.")
            if resolves:
                last_sync_resolution = next(
                    (
                        resolution for resolution in reversed(resolves)
                        if isinstance(resolution.get("sync_sha256"), str)
                    ),
                    None,
                )
                if (
                    entry.get("last_sync_sha256")
                    != (
                        last_sync_resolution.get("sync_sha256")
                        if last_sync_resolution else None
                    )
                    or (
                        entry["status"] == "resolved"
                        and entry.get("resolved_at") != resolves[-1].get("at")
                    )
                ):
                    errors.append(f"{entry_id} resolution metadata does not match its audit history.")
            elif entry["resolved_action_ids"] or entry["last_sync_sha256"] is not None:
                errors.append(f"{entry_id} has resolution metadata without matching history.")
        for orphan_id in record_events:
            errors.append(f"Pending-sync creation history for {orphan_id} has no registry entry.")
        for orphan_id in resolution_events:
            if orphan_id not in pending_ids:
                errors.append(f"Pending-sync resolution history for {orphan_id} has no registry entry.")
        for orphan_id, _ in verification_events:
            if orphan_id not in pending_ids:
                errors.append(f"Pending-sync verification history for {orphan_id} has no registry entry.")
    except SdlcError as exc:
        errors.append(str(exc))
    if documentation.documentation_enabled(s) and (missing := documentation.missing_documentation_outcomes(s)):
        errors.append(documentation.documentation_outcome_message(missing))
    if p.get("synthetic_fixture") is True:
        warnings.append(
            "Project is a synthetic sample fixture; its artifacts and gate decisions are test data, not real project evidence."
        )
    project_ref = p.get("github_project")
    if project_ref is not None and (
        not isinstance(project_ref, str) or not GITHUB_PROJECT_REF.fullmatch(project_ref)
    ):
        errors.append("Configured GitHub Project must use OWNER/NUMBER format.")

    def has_github_issue_number(record: dict) -> bool:
        number = record.get("issue")
        return isinstance(number, int) and not isinstance(number, bool) and number > 0

    sync_records = [*s.milestones, *s.requirements, *s.tasks]
    sync_in_use = project_ref is not None or any(
        has_github_issue_number(record) for record in sync_records
    )
    if sync_in_use:
        for milestone in s.milestones:
            if not has_github_issue_number(milestone):
                warnings.append(
                    f"{milestone.get('id', 'Milestone')} has no GitHub issue number; "
                    "run `issues sync` to reconcile it."
                )
        for requirement in s.requirements:
            if requirement["status"] != "removed" and not has_github_issue_number(requirement):
                warnings.append(
                    f"{requirement['id']} has no GitHub issue number; "
                    "run `issues sync` to reconcile it."
                )
        for task in s.tasks:
            if not has_github_issue_number(task):
                warnings.append(
                    f"{task['id']} has no GitHub issue number; "
                    "run `issues sync` to reconcile it."
                )
    gate_id = PHASE_GATE.get(p["phase"])
    phase_approved = s.approved(gate_id) if gate_id else True
    if gate_id == "G1" and not phase_approved:
        try:
            phase_approved = (
                requirement_register.retained_g1_baseline(s) is not None
                and any(cr["status"] == "approved" for cr in s.change_requests)
            )
        except SdlcError as exc:
            errors.append(str(exc))
    if gate_id and not phase_approved:
        errors.append(f"Phase '{p['phase']}' requires {gate_id} approval, which is '{p['gates'][gate_id]['status']}'.")
    if warning := ux_workflow.ux_classification_warning(s):
        warnings.append(warning)
    if p["gates"].get("UX", {}).get("status") == "approved" and not s.approved("UX"):
        warnings.append("UX approval is stale; request UX against the current G1 baseline.")
    for gid in [*GATE_ORDER, *(["UX"] if "UX" in p["gates"] else [])]:
        g = p["gates"][gid]
        if g.get("synthetic") is True:
            warnings.append(f"{gid} is a synthetic sample-fixture decision, not a human approval.")
        if g["status"] == "approved" and "artifact_hashes" not in g:
            warnings.append(f"{gid} approved without artifact hashes (legacy/unbound).")
        if g["status"] in ("pending", "approved"):
            for a in g.get("artifacts", []):
                if not s.project_path(a).exists():
                    errors.append(f"{gid} artifact missing: {a}")
    req_ids = {r["id"] for r in s.requirements}
    cr_ids = {cr["id"] for cr in s.change_requests}
    milestone_ids = set()
    for milestone in s.milestones:
        milestone_id = milestone.get("id", "")
        if not isinstance(milestone_id, str) or not re.fullmatch(r"M\d+", milestone_id):
            errors.append(f"Milestone has invalid ID {milestone_id!r}; expected M<number>.")
        elif milestone_id in milestone_ids:
            errors.append(f"Duplicate milestone ID {milestone_id}.")
        else:
            milestone_ids.add(milestone_id)
        title = milestone.get("title")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"{milestone_id or 'Milestone'} has an empty title.")
        due_date = milestone.get("due_date")
        if due_date:
            try:
                if not isinstance(due_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date):
                    raise ValueError
                _dt.date.fromisoformat(due_date)
            except (TypeError, ValueError):
                errors.append(f"{milestone_id} has invalid due date {due_date!r}; expected YYYY-MM-DD.")
    source_issue_ids = set()
    for t in s.tasks:
        for r in t["requirements"]:
            if r not in req_ids:
                errors.append(f"{t['id']} references unknown requirement {r}")
        task_crs = t.get("change_requests", [])
        if not isinstance(task_crs, list) or any(
            not isinstance(cr_id, str) or cr_id not in cr_ids for cr_id in task_crs
        ):
            errors.append(f"{t['id']} has invalid change-request links.")
            task_crs = []
        if len({cr_id.casefold() for cr_id in task_crs}) != len(task_crs):
            errors.append(f"{t['id']} has duplicate change-request links.")
        assessments = t.get("impact_assessments", [])
        if not isinstance(assessments, list):
            errors.append(f"{t['id']} has invalid impact assessment records.")
            assessments = []
        for assessment in assessments:
            if not isinstance(assessment, dict):
                errors.append(f"{t['id']} has an invalid impact assessment.")
                continue
            if assessment.get("change_request") not in cr_ids:
                errors.append(f"{t['id']} impact assessment references an unknown change request.")
            if assessment.get("decision") not in TASK_IMPACT_DECISIONS:
                errors.append(f"{t['id']} has an invalid impact decision.")
            if not str(assessment.get("by") or "").strip():
                errors.append(f"{t['id']} impact assessment has no owner.")
            if not str(assessment.get("rationale") or "").strip():
                errors.append(f"{t['id']} impact assessment has no rationale.")
            if not str(assessment.get("at") or "").strip():
                errors.append(f"{t['id']} impact assessment has no timestamp.")
        source_issue = t.get("source_issue")
        if source_issue is not None:
            match = (
                issue_projection.GITHUB_ISSUE_IDENTITY.fullmatch(source_issue)
                if isinstance(source_issue, str) else None
            )
            if not match:
                errors.append(f"{t['id']} has invalid source issue identity {source_issue!r}.")
            elif source_issue.casefold() in source_issue_ids:
                errors.append(f"Duplicate source issue identity {source_issue}.")
            else:
                source_issue_ids.add(source_issue.casefold())
        milestone_id = t.get("milestone")
        if milestone_id and (not isinstance(milestone_id, str) or milestone_id not in milestone_ids):
            errors.append(f"{t['id']} references unknown milestone {milestone_id}")
        if t["status"] == "done" and not t["evidence"]:
            errors.append(f"{t['id']} is done without evidence")
        autonomy_start = t.get("autonomy_start")
        if autonomy_start is not None:
            start_events = [
                event for event in events
                if event.get("event") == "task-update"
                and event.get("id") == t["id"]
                and event.get("status") == "in-progress"
            ]
            if (
                not isinstance(autonomy_start, dict)
                or set(autonomy_start) != {"commit", "history_length"}
                or not isinstance(autonomy_start.get("commit"), str)
                or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", autonomy_start["commit"])
                or type(autonomy_start.get("history_length")) is not int
                or autonomy_start["history_length"] < 0
                or not start_events
                or start_events[-1].get("autonomy_start") != autonomy_start
            ):
                errors.append(f"{t['id']} autonomous task-start snapshot does not match history.")
        autonomy_completion = t.get("autonomy_completion")
        if autonomy_completion is not None:
            matching_completion = any(
                event.get("event") == "autonomous-task-completion"
                and event.get("id") == t["id"]
                and all(event.get(key) == value for key, value in autonomy_completion.items())
                for event in events
            ) if isinstance(autonomy_completion, dict) else False
            if (
                not isinstance(autonomy_completion, dict)
                or set(autonomy_completion) != {
                    "policy_sha256", "start_commit", "changed_paths", "checks", "completed_at"
                }
                or not isinstance(autonomy_completion.get("policy_sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", autonomy_completion["policy_sha256"])
                or not isinstance(autonomy_completion.get("start_commit"), str)
                or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", autonomy_completion["start_commit"])
                or not isinstance(autonomy_completion.get("changed_paths"), list)
                or not autonomy_completion["changed_paths"]
                or any(not isinstance(path, str) or not path for path in autonomy_completion["changed_paths"])
                or len(autonomy_completion["changed_paths"]) != len(set(autonomy_completion["changed_paths"]))
                or not isinstance(autonomy_completion.get("checks"), dict)
                or not autonomy_completion["checks"]
                or any(
                    not isinstance(name, str) or not isinstance(digest, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", digest)
                    for name, digest in autonomy_completion["checks"].items()
                )
                or not isinstance(autonomy_completion.get("completed_at"), str)
                or t["status"] != "done"
                or not matching_completion
            ):
                errors.append(f"{t['id']} autonomous completion does not match a valid audit record.")
    for r in s.requirements:
        if r["status"] == "removed":
            continue
        maturity = r.get("maturity")
        if "maturity" in r and (
            not isinstance(maturity, str) or maturity not in REQ_MATURITIES
        ):
            errors.append(f"{r['id']} has invalid maturity {maturity!r}.")
        owners = r.get("owners", [])
        if not isinstance(owners, list) or any(
            not isinstance(owner, str) or not owner.strip() for owner in owners
        ):
            errors.append(f"{r['id']} has invalid owner records.")
            owners = []
        normalized_owners = [owner.strip() for owner in owners]
        if len({owner.casefold() for owner in normalized_owners}) != len(normalized_owners):
            errors.append(f"{r['id']} has duplicate owners.")
        endorsements = r.get("endorsements", [])
        if not isinstance(endorsements, list):
            errors.append(f"{r['id']} has invalid endorsement records.")
            endorsements = []
        latest_endorsements = {}
        for endorsement in endorsements:
            if not isinstance(endorsement, dict):
                errors.append(f"{r['id']} has an invalid owner endorsement.")
                continue
            owner = endorsement.get("owner")
            decision = endorsement.get("decision")
            recorded_at = endorsement.get("at")
            if (
                not isinstance(owner, str)
                or owner.casefold() not in {name.casefold() for name in normalized_owners}
                or decision not in REQ_ENDORSEMENT_DECISIONS
                or not isinstance(recorded_at, str)
                or not recorded_at.strip()
            ):
                errors.append(f"{r['id']} has an invalid owner endorsement.")
                continue
            owner_key = owner.casefold()
            if owner_key in latest_endorsements:
                errors.append(f"{r['id']} has duplicate current endorsements for {owner}.")
            latest_endorsements[owner_key] = decision
        reason = r.get("deferral_reason")
        target_release = r.get("target_release")
        if (reason is None) != (target_release is None) or (
            reason is not None
            and (
                not isinstance(reason, str) or not reason.strip()
                or not isinstance(target_release, str) or not target_release.strip()
            )
        ):
            errors.append(f"{r['id']} has incomplete deferral metadata.")
        if "maturity" in r and maturity == "agreed":
            missing = [
                owner for owner in normalized_owners
                if latest_endorsements.get(owner.casefold()) != "endorsed"
            ]
            if not normalized_owners:
                errors.append(f"{r['id']} cannot be agreed without an assigned owner.")
            elif missing:
                errors.append(
                    f"{r['id']} is agreed without endorsements from: {', '.join(missing)}."
                )
        if r["status"] == "change-pending":
            warnings.append(f"{r['id']} has an unapproved change; re-request G1.")
        acceptance = r.get("acceptance") or []
        if not acceptance:
            warnings.append(f"{r['id']} has no acceptance criteria.")
        terms = {term.casefold() for text in (r["title"], *acceptance)
                 for term in VAGUE_REQ_TERMS.findall(text)}
        for term in sorted(terms):
            warnings.append(f"{r['id']} uses vague term '{term}' in its title or acceptance criteria.")
    for deployment in p["deployments"]:
        if deployment.get("baseline_id") is None:
            warnings.append(
                f"{deployment['id']} has no linked approved requirement baseline (legacy or unrecorded)."
            )
    if s.approved("G3"):
        for r in s.requirements:
            if r["priority"] == "must" and r["status"] != "removed" and not any(
                r["id"] in t["requirements"] for t in s.tasks
            ):
                errors.append(f"Must-have {r['id']} has no task.")
    warnings.extend(proposal_warnings(s))
    warnings.extend(verification_tier_warnings(s))
    warnings.extend(risk_routing.risk_routing_warnings(s))
    warnings.extend(srs_header_warnings(s))
    warnings.extend(product_instruction_warnings(s))
    for baseline_id, event in baseline_records.baseline_events(s).items():
        try:
            manifest, _ = baseline_records.read_baseline(s, baseline_id, event)
        except SdlcError as exc:
            errors.append(str(exc))
            continue
        errors.extend(
            gates.baseline_change_request_issues(s, baseline_id, manifest, event, s.history())
        )
        if warning := baseline_records.approved_edition_drift_warning(s, baseline_id):
            warnings.append(warning)
    errors.extend(audit_issues(s))
    errors.extend(discussion_state_issues(s))
    errors.extend(requirement_discussion.discussion_round_issues(s))
    errors.extend(clarification_state_issues(s))
    return errors, warnings


def cr_audit_issues(cr: dict, events: list[dict], s: state_store.Store | None = None) -> list[str]:
    errors = []
    cr_id = cr["id"]
    if cr.get("status") == "historical":
        imported = [e for e in events if e["event"] == "cr-import" and e.get("id") == cr_id]
        if len(imported) != 1:
            errors.append(f"{cr_id} is historical but history.jsonl has no unique import event.")
        else:
            event = imported[0]
            expected = {
                "title": cr.get("title"),
                "requester": cr.get("requester"),
                "reason": cr.get("reason"),
                "decided_on": cr.get("decided_on"),
                "requirements": cr.get("requirements"),
                "document": cr.get("document"),
                "document_hash": cr.get("document_hash"),
                "source_commit": cr.get("source_commit"),
                "provenance": "Approval recorded outside the tracker; imported for historical traceability only.",
            }
            if any(event.get(key) != value for key, value in expected.items()):
                errors.append(f"{cr_id} does not match its historical import in history.jsonl.")
        if not str(cr.get("requester") or "").strip():
            errors.append(f"{cr_id} has no historical requester.")
        try:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", str(cr.get("decided_on", ""))):
                raise ValueError
            _dt.date.fromisoformat(cr["decided_on"])
        except ValueError:
            errors.append(f"{cr_id} has an invalid historical decision date.")
        if not cr.get("document_hash"):
            errors.append(f"{cr_id} has no historical document hash.")
        if not isinstance(cr.get("requirements"), list) or not cr["requirements"] or any(
            not isinstance(rid, str) or not re.fullmatch(r"REQ-[0-9]{3,}", rid)
            for rid in cr.get("requirements", [])
        ):
            errors.append(f"{cr_id} has invalid historical requirement IDs.")
        source_commit = cr.get("source_commit")
        if source_commit is not None and not re.fullmatch(r"[0-9a-fA-F]{7,40}", str(source_commit)):
            errors.append(f"{cr_id} has an invalid source commit SHA.")
        if s is not None:
            try:
                document = cr["document"]
                cr_docs_dir = s.docs_relative("requirements", "changes")
                if not isinstance(document, str) or not document.startswith(f"{cr_docs_dir}/") or not re.match(
                    re.escape(cr_id) + r"(?:-|\.md$)", Path(document).name, re.IGNORECASE
                ):
                    raise SdlcError(f"{cr_id} historical document is outside its expected change-request path.")
                if gates.artifact_digest(gates.artifact_bytes(s, document), document) != cr.get("document_hash"):
                    raise SdlcError(f"{cr_id} historical document changed after import.")
            except (KeyError, SdlcError) as exc:
                errors.append(str(exc))
        return errors

    try:
        gates.neutral_classification(cr, events)
    except SdlcError as exc:
        errors.append(str(exc))
    added = next((e for e in events if e["event"] == "cr-add" and e.get("id") == cr_id), {})
    if any(added.get(key) != cr[key] for key in ("title", "requester", "reason", "requirements", "document")):
        errors.append(f"{cr_id} does not match its change registration in history.jsonl.")
    if "verification_tier_required" in added and (
        added.get("verification_tier_required") != cr.get("verification_tier_required")
    ):
        errors.append(f"{cr_id} verification-tier policy does not match its registration event.")
    if cr["status"] in ("proposed", "submitted"):
        registered_status = added.get("status", "proposed")
        if cr["status"] != registered_status:
            errors.append(f"{cr_id} submission status does not match its registration event.")
        if any(e["event"] == "cr-triage" and e.get("id") == cr_id for e in events):
            errors.append(f"{cr_id} has triage history but remains in a submission status.")
        return errors
    if cr["status"] not in (
        "triaged", "deferred", "withdrawn", "approved", "rejected", "baselined", "clarified"
    ):
        return [*errors, f"{cr_id} has invalid status {cr['status']!r}."]

    triage_events = [
        e for e in events if e["event"] == "cr-triage" and e.get("id") == cr_id
    ]
    triage_fields = ("triage_owner", "triaged_at", "priority", "urgency")
    if cr["status"] in ("triaged", "deferred", "withdrawn") and not triage_events:
        errors.append(f"{cr_id} is {cr['status']} but history.jsonl has no triage record.")
    if (
        cr["status"] in ("approved", "rejected", "baselined", "clarified")
        and added.get("status", "proposed") == "submitted"
        and not triage_events
    ):
        errors.append(f"{cr_id} has a formal decision without a preceding triage record.")
    if triage_events:
        latest_triage = triage_events[-1]
        if any(
            latest_triage.get(event_field) != cr.get(record_field)
            for event_field, record_field in zip(
                ("by", "at", "priority", "urgency"), triage_fields
            )
        ):
            errors.append(f"{cr_id} triage details do not match history.jsonl.")
        if latest_triage.get("requirements") != cr.get("requirements"):
            errors.append(f"{cr_id} triage scope does not match history.jsonl.")

    disposition_event = {"deferred": "cr-defer", "withdrawn": "cr-withdraw"}.get(cr["status"])
    if disposition_event:
        if not str(cr.get("disposition_by") or "").strip():
            errors.append(f"{cr_id} {cr['status']} status has no decision owner.")
        if not str(cr.get("disposition_rationale") or "").strip():
            errors.append(f"{cr_id} {cr['status']} status has no rationale.")
        if not any(
            e["event"] == disposition_event
            and e.get("id") == cr_id
            and e.get("by") == cr.get("disposition_by")
            and e.get("at") == cr.get("disposition_at")
            and e.get("rationale") == cr.get("disposition_rationale")
            for e in events
        ):
            errors.append(f"{cr_id} is {cr['status']} but history.jsonl has no matching disposition.")
        return errors

    if cr["status"] == "triaged":
        if not all(str(cr.get(field) or "").strip() for field in triage_fields):
            errors.append(f"{cr_id} is triaged without complete triage details.")
        return errors

    if not str(cr.get("decided_by") or "").strip():
        errors.append(f"{cr_id} has no approver name.")
    decision = "cr-reject" if cr["status"] == "rejected" else "cr-approve"
    if not any(e["event"] == decision and e.get("id") == cr_id and e.get("by") == cr.get("decided_by")
               and e["at"] == cr.get("decided_at") and e.get("note") == cr.get("note")
               and e.get("document_hash") == cr.get("document_hash") for e in events):
        errors.append(f"{cr_id} is {cr['status']} but history.jsonl has no matching human change decision.")
    if cr["status"] == "clarified":
        if not str(cr.get("clarification_id") or "").strip():
            errors.append(f"{cr_id} is clarified without a linked addendum.")
        if not str(cr.get("clarification_by") or "").strip():
            errors.append(f"{cr_id} is clarified without a reviewer.")
        if not str(cr.get("clarification_at") or "").strip():
            errors.append(f"{cr_id} is clarified without a review timestamp.")
        if not any(
            event["event"] == "cr-clarified"
            and event.get("id") == cr_id
            and event.get("addendum") == cr.get("clarification_id")
            and event.get("by") == cr.get("clarification_by")
            and event.get("at") == cr.get("clarification_at")
            and event.get("baseline") == cr.get("clarification_baseline")
            for event in events
        ):
            errors.append(f"{cr_id} is clarified but history.jsonl has no matching addendum closure.")
    return errors


def clarification_state_issues(s: state_store.Store) -> list[str]:
    errors = []
    events = s.history()
    addenda_by_id = {}
    addenda_by_cr = {}
    for record in s.clarifications:
        if not isinstance(record, dict):
            errors.append("Clarification registry contains an invalid addendum record.")
            continue
        addendum_id = record.get("id")
        if not isinstance(addendum_id, str) or not re.fullmatch(r"CL-\d+", addendum_id):
            errors.append(f"Clarification has invalid ID {addendum_id!r}; expected CL-<number>.")
            continue
        if addendum_id in addenda_by_id:
            errors.append(f"Duplicate clarification ID {addendum_id}.")
            continue
        addenda_by_id[addendum_id] = record
        cr_id = record.get("change_request")
        baseline_id = record.get("baseline")
        requirements = record.get("requirements")
        if not isinstance(cr_id, str) or not re.fullmatch(r"CR-\d{3,}", cr_id):
            errors.append(f"{addendum_id} has an invalid change-request link.")
            continue
        addenda_by_cr.setdefault(cr_id, []).append(record)
        if not isinstance(baseline_id, str) or not re.fullmatch(r"BL-\d+", baseline_id):
            errors.append(f"{addendum_id} has an invalid baseline link.")
        if not isinstance(requirements, list) or not requirements or any(
            not isinstance(req_id, str) or not re.fullmatch(r"REQ-\d{3,}", req_id)
            for req_id in requirements
        ):
            errors.append(f"{addendum_id} needs valid linked requirement IDs.")
            requirements = []
        elif len(set(requirements)) != len(requirements):
            errors.append(f"{addendum_id} has duplicate requirement links.")
        for field in ("original_context", "clarification", "rationale", "reviewed_by", "reviewed_at"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"{addendum_id} needs a non-empty {field}.")
        if record.get("no_behavior_change_confirmed") is not True:
            errors.append(f"{addendum_id} has no recorded no-behavior-change confirmation.")
        expected_confirmation = change_control.clarification_confirmation_phrase(
            cr_id, requirements, baseline_id
        )
        if record.get("confirmation") != expected_confirmation:
            errors.append(f"{addendum_id} has an invalid human confirmation record.")

        cr = next((item for item in s.change_requests if item.get("id") == cr_id), None)
        if cr is None:
            errors.append(f"{addendum_id} references unknown change request {cr_id}.")
        else:
            if cr.get("status") != "clarified":
                errors.append(f"{addendum_id} exists but {cr_id} is not closed as clarified.")
            if cr.get("clarification_id") != addendum_id:
                errors.append(f"{addendum_id} does not match the clarification linked by {cr_id}.")
            if cr.get("clarification_baseline") != baseline_id:
                errors.append(f"{addendum_id} baseline does not match {cr_id}.")
            cr_scope = cr.get("requirements")
            if not isinstance(cr_scope, list) or any(
                not isinstance(req_id, str) for req_id in cr_scope
            ):
                errors.append(f"{cr_id} has invalid requirement scope.")
            elif set(requirements) != set(cr_scope):
                errors.append(f"{addendum_id} does not cover the full scope of {cr_id}.")

        if isinstance(baseline_id, str) and re.fullmatch(r"BL-\d+", baseline_id):
            try:
                _, baseline_requirements = baseline_records.load_baseline(s, baseline_id)
                baseline_req_ids = {
                    item.get("id") for item in baseline_requirements
                    if isinstance(item, dict) and item.get("status") != "removed"
                }
                if not set(requirements).issubset(baseline_req_ids):
                    errors.append(f"{addendum_id} links requirements outside {baseline_id}.")
            except (SdlcError, OSError, ValueError, KeyError, TypeError) as exc:
                errors.append(f"{addendum_id} has an invalid approved baseline: {exc}")

        docs_dir = s.docs_relative("requirements", "clarifications")
        expected_document = f"{docs_dir}/{addendum_id}.md"
        document = record.get("document")
        if document != expected_document:
            errors.append(f"{addendum_id} document path must be {expected_document}.")
        elif isinstance(record.get("document_hash"), str):
            try:
                document_path = s.project_path(document)
                requirement_discussion.refuse_symlink_components(s.root, document_path, "Clarification document path")
                if gates.artifact_digest(gates.artifact_bytes(s, document), document) != record["document_hash"]:
                    errors.append(f"{addendum_id} document hash does not match its registry record.")
            except SdlcError as exc:
                errors.append(str(exc))
        else:
            errors.append(f"{addendum_id} has no document hash.")

        add_events = [
            event for event in events
            if event.get("event") == "clarification-add" and event.get("id") == addendum_id
        ]
        if not add_events or any(event.get("record") != record for event in add_events):
            errors.append(f"{addendum_id} has no matching creation event in history.jsonl.")
        if cr is not None and not any(
            event.get("event") == "cr-clarified"
            and event.get("id") == cr_id
            and event.get("addendum") == addendum_id
            and event.get("by") == record.get("reviewed_by")
            and event.get("at") == record.get("reviewed_at")
            and event.get("baseline") == baseline_id
            for event in events
        ):
            errors.append(f"{addendum_id} has no matching CR closure event in history.jsonl.")

    for cr in s.change_requests:
        linked_addenda = addenda_by_cr.get(cr.get("id"), [])
        if cr.get("status") == "clarified" and len(linked_addenda) != 1:
            errors.append(f"{cr['id']} is clarified but does not have exactly one registered addendum.")
        if len(linked_addenda) > 1:
            errors.append(f"{cr['id']} has multiple clarification addenda.")

    try:
        docs_root = s.project_path(s.docs_relative("requirements", "clarifications"))
        requirement_discussion.refuse_symlink_components(s.root, docs_root, "Clarification document directory")
        if docs_root.exists() and not docs_root.is_dir():
            errors.append(f"Clarification document path is not a directory: {docs_root.relative_to(s.root).as_posix()}.")
        elif docs_root.is_dir():
            try:
                for path in docs_root.glob("CL-*.md"):
                    if re.fullmatch(r"CL-\d+\.md", path.name) and path.stem not in addenda_by_id:
                        errors.append(f"Unregistered clarification document: {path.relative_to(s.root).as_posix()}.")
            except OSError as exc:
                errors.append(f"Cannot inspect clarification documents under {docs_root}: {exc}")
    except SdlcError as exc:
        errors.append(str(exc))
    return errors


def missing_change_records(s: state_store.Store, events: list[dict]) -> list[str]:
    registered = {event["id"] for event in events if event["event"] in ("cr-add", "cr-import")}
    present = {cr["id"] for cr in s.change_requests}
    return [f"{cr_id} is missing from the change register but exists in history.jsonl."
            for cr_id in sorted(registered - present)]


def supersession_audit_issues(deployments: list[dict], events: list[dict]) -> list[str]:
    errors = []
    by_id: dict[str, list[dict]] = {}
    for deployment in deployments:
        by_id.setdefault(deployment["id"], []).append(deployment)
    for event in events:
        if event.get("event") != "deploy-supersede":
            continue
        deploy_id = event.get("id")
        records = by_id.get(deploy_id, []) if isinstance(deploy_id, str) else []
        if len(records) != 1 or records[0]["status"] != "superseded":
            errors.append(f"{deploy_id!r} has a deploy-supersede audit event without a unique superseded source.")

    fields = ("replacement_id", "by", "reason", "at")
    for source in deployments:
        source_id = source["id"]
        if source["status"] != "superseded":
            if "supersession" in source:
                errors.append(f"{source_id} has supersession details but is not superseded.")
            continue
        decision = source.get("supersession")
        if not isinstance(decision, dict) or any(
            not isinstance(decision.get(key), str) or not decision[key].strip() for key in fields
        ):
            errors.append(f"{source_id} is superseded but has incomplete supersession details.")
            continue
        replacements = by_id.get(decision["replacement_id"], [])
        if len(replacements) != 1:
            errors.append(f"{source_id} has an unknown or ambiguous replacement {decision['replacement_id']}.")
            continue
        try:
            index, event = deployment_records.deployment_event(events, source_id, "deploy-supersede")
            if any(event.get(key) != decision[key] for key in fields):
                raise SdlcError(f"{source_id} does not match its deploy-supersede audit event.")
            deployment_records.check_supersession_evidence(source, replacements[0], events, before=index)
        except SdlcError as exc:
            errors.append(str(exc))
    return errors


def audit_issues(s: state_store.Store) -> list[str]:
    """Decisions must match human or explicitly synthetic audit history."""
    from security_policy import SecurityPolicyError, audit_decisions, read_decision_state

    events = s.history()
    errors = []
    for task in s.tasks:
        assessments = task.get("impact_assessments", [])
        if not isinstance(assessments, list):
            continue
        for assessment in assessments:
            if not isinstance(assessment, dict):
                continue
            if not any(
                event["event"] == "task-impact"
                and event.get("id") == task["id"]
                and event.get("change_request") == assessment.get("change_request")
                and event.get("decision") == assessment.get("decision")
                and event.get("by") == assessment.get("by")
                and event.get("rationale") == assessment.get("rationale")
                and event.get("at") == assessment.get("at")
                for event in events
            ):
                errors.append(
                    f"{task['id']} impact assessment for {assessment.get('change_request')} "
                    "has no matching history.jsonl event."
                )
    ux_events = [event for event in events if event["event"] in (
        "ux-enable", "ux-set-level", "ux-disable",
    )]
    ux = s.project.get("ux")
    if ux != (ux_events[-1].get("configuration") if ux_events else None):
        errors.append("UX gate configuration does not match history.jsonl.")
    if any(not str(event.get("by") or "").strip() for event in ux_events):
        errors.append("UX configuration history has an unnamed decision maker.")
    if ("ux" in s.project) != ("UX" in s.project["gates"]):
        errors.append("UX gate state does not match its configuration.")
    if "ux" in s.project:
        if (
            not isinstance(ux, dict) or ux.get("level") not in ux_workflow.UX_LEVELS
            or not isinstance(ux.get("surfaces"), list) or not ux["surfaces"]
            or any(not isinstance(surface, str) or not surface.strip() for surface in ux["surfaces"])
            or len({surface.casefold() for surface in ux["surfaces"]}) != len(ux["surfaces"])
        ):
            errors.append("UX gate configuration requires a valid level and unique non-empty surfaces.")
    synthetic_project = s.project.get("synthetic_fixture") is True
    sample_events = [
        event for event in events
        if event["event"] == "sample-create" and event.get("fixture") == "sdlc-sample-v1"
    ]
    if s.project.get("synthetic_fixture") is not None and not synthetic_project:
        errors.append("Project has an invalid synthetic fixture marker.")
    if synthetic_project and not sample_events:
        errors.append("Project is marked synthetic but history.jsonl has no sample creation event.")
    if sample_events and not synthetic_project:
        errors.append("Sample creation is recorded in history.jsonl but the project is not marked synthetic.")

    for gid in [*GATE_ORDER, *(["UX"] if "UX" in s.project["gates"] else [])]:
        gate = s.project["gates"][gid]
        status = gate["status"]
        if "effective_baseline" in gate:
            if gid != "G1" or status not in ("pending", "rejected"):
                errors.append(f"{gid} has an effective baseline outside a pending G1 re-baseline.")
            elif not isinstance(gate["effective_baseline"], str) or not gate["effective_baseline"]:
                errors.append("G1 has an invalid retained effective baseline.")
            else:
                try:
                    latest = baseline_records.latest_baseline_id(s)
                    latest_request = next(
                        (
                            event for event in reversed(events)
                            if event["event"] == "gate-request" and event.get("gate") == "G1"
                        ),
                        None,
                    )
                    if latest != gate["effective_baseline"]:
                        errors.append("G1 retained effective baseline is not the latest approved snapshot.")
                    if latest_request is None or latest_request.get("effective_baseline") != gate["effective_baseline"]:
                        errors.append("G1 retained effective baseline does not match request history.")
                except SdlcError as exc:
                    errors.append(str(exc))
        synthetic_event = lifecycle.gate_has_synthetic_decision(gid, gate, events)
        if synthetic_event and gate.get("synthetic") is not True:
            errors.append(f"{gid} has a synthetic decision in history.jsonl but is not marked synthetic in state.")
        if "synthetic" in gate and gate.get("synthetic") is not True:
            errors.append(f"{gid} has an invalid synthetic decision marker.")
        if gate.get("synthetic") is True:
            if not synthetic_project:
                errors.append(f"{gid} is marked synthetic outside a synthetic sample project.")
            if status != "approved":
                errors.append(f"{gid} synthetic fixture decision must have approved status.")
            if gate.get("decided_by") != "sample-fixture":
                errors.append(f"{gid} synthetic fixture decision must be attributed to sample-fixture.")
            last_request = max(
                (i for i, event in enumerate(events)
                 if event["event"] == "gate-request" and event.get("gate") == gid),
                default=None,
            )
            if last_request is None:
                errors.append(f"{gid} synthetic decision has no matching fixture request in history.jsonl.")
            else:
                request = events[last_request]
                if request.get("synthetic") is not True or request.get("fixture") != "sdlc-sample-v1":
                    errors.append(f"{gid} synthetic decision request is not identified as fixture data.")
                if request.get("artifact_hashes") != gate.get("artifact_hashes"):
                    errors.append(f"{gid} synthetic decision request does not match its artifact hashes.")
                decision = next((
                    event for event in events[last_request + 1:]
                    if event["event"] == "gate-approve" and event.get("gate") == gid
                    and event.get("by") == "sample-fixture" and event.get("synthetic") is True
                    and event.get("fixture") == "sdlc-sample-v1"
                    and event.get("artifact_hashes") == gate.get("artifact_hashes")
                ), None)
                if decision is None:
                    errors.append(f"{gid} synthetic approval has no matching fixture decision in history.jsonl.")
            continue
        if status not in ("approved", "rejected"):
            continue
        if not str(gate.get("decided_by") or "").strip():
            errors.append(f"{gid} has no approver name.")
        decision = "gate-approve" if status == "approved" else "gate-reject"
        last_request = max(
            (i for i, e in enumerate(events) if e["event"] == "gate-request" and e.get("gate") == gid),
            default=None,
        )
        if last_request is None or not any(
            e["event"] == decision and e.get("gate") == gid and e.get("by") == gate.get("decided_by") and
            e.get("synthetic") is not True and
            all(e.get(key) == gate.get(key) for key in
                ("artifact_hashes", "baseline", "manifest_sha256", "baselined_changes",
                 "requirements_baseline", "autonomy_binding"))
            for e in events[last_request + 1:]
        ):
            errors.append(f"{gid} is {status} but history.jsonl has no matching human decision (state edited by hand?).")
        elif events[last_request].get("artifact_hashes") != gate.get("artifact_hashes"):
            errors.append(f"{gid} artifact hashes do not match its request in history.jsonl.")
        elif gid == "UX" and (
            events[last_request].get("requirements_baseline") != gate.get("requirements_baseline")
            or any(e["event"] == "ux-enable" for e in events[last_request + 1:])
        ):
            errors.append("UX decision does not match the request for the current configuration in history.jsonl.")
    g3 = s.project["gates"]["G3"]
    eligibility_path = autonomy_policy.autonomy_eligibility_path(s)
    if g3.get("status") == "approved" and (
        (s.root / eligibility_path).exists() or g3.get("autonomy_binding") is not None
    ):
        try:
            change_control.reuse_gate_evidence(s, "G3", events)
        except SdlcError as exc:
            errors.append(str(exc))
    requested_deploys = {e.get("id"): e for e in events if e["event"] == "deploy-request"}
    approved_deploys = {e.get("id"): e for e in events if e["event"] == "deploy-approve"}
    for d in s.project["deployments"]:
        baseline_id = d.get("baseline_id")
        if baseline_id is not None and baseline_id not in baseline_records.baseline_events(s):
            errors.append(f"{d['id']} references unknown requirement baseline {baseline_id}.")
        request = requested_deploys.get(d["id"])
        if request is None or request.get("baseline_id") != baseline_id:
            errors.append(f"{d['id']} requirement baseline does not match its deploy-request audit event.")
        if d["status"] == "requested":
            continue
        if not str(d.get("approved_by") or "").strip():
            errors.append(f"{d['id']} has no approver name.")
        approval = approved_deploys.get(d["id"])
        if approval is None or approval.get("by") != d.get("approved_by"):
            errors.append(f"{d['id']} is {d['status']} but history.jsonl has no matching human deploy approval.")
    errors.extend(supersession_audit_issues(s.project["deployments"], events))
    errors.extend(missing_change_records(s, events))
    for cr in s.change_requests:
        errors.extend(cr_audit_issues(cr, events, s))
        recorded = next((e.get("baseline") for e in events if e["event"] == "gate-approve"
                         and e.get("gate") == "G1" and cr["id"] in e.get("baselined_changes", [])), None)
        if (cr["status"] == "baselined") != (recorded is not None) or cr.get("baseline") != recorded:
            errors.append(f"{cr['id']} does not match G1 baseline history.")
    for requirement in s.requirements:
        req_id = requirement["id"]
        entries = [
            {key: event[key] for key in ("revision", "cr", "at", "changes")}
            for event in events
            if event["event"] in (
                "req-add", "req-update", "req-maturity", "req-owner", "req-endorse"
            ) and event.get("id") == req_id and "revision" in event
        ]
        if requirement.get("history", []) != entries or (
            entries and requirement.get("revision") != entries[-1]["revision"]
        ):
            errors.append(f"{req_id} revision history does not match history.jsonl.")
    try:
        decision_state = read_decision_state(s.dir / "security-decisions.json")
    except SecurityPolicyError as exc:
        errors.append(f"security decision state is invalid: {exc}")
    else:
        errors.extend(audit_decisions(decision_state, events))
    errors.extend(risk_routing.risk_routing_issues(s))
    errors.extend(change_review.change_review_issues(s))
    errors.extend(github_approvals.github_approvals_issues(s))
    return errors


def validation_snapshot(s: state_store.Store) -> dict:
    errors, warnings = find_issues(s)
    try:
        verification_runner.load_verification_commands(s)
    except SdlcError as exc:
        errors.append(str(exc))
    try:
        verification_runner.load_external_evidence(s)
    except SdlcError as exc:
        errors.append(str(exc))
    try:
        autonomy = autonomy_policy.load_autonomy(s)
        at = autonomy_policy.autonomy_utc(seams.now())
        for grant in autonomy["grants"]:
            disposition = autonomy_policy.autonomy_grant_status(grant, at)
            if disposition in {"expired", "not-yet-valid", "stale-policy"}:
                errors.append(f"Autonomy grant {grant['id']} is {disposition}; retire it with `autonomy revoke`.")
    except SdlcError as exc:
        errors.append(str(exc))
    return {
        "exit_code": 1 if errors else 0,
        "errors": errors,
        "warnings": warnings,
    }


def cmd_validate(args) -> int:
    report = validation_snapshot(state_store.open_store(args))
    errors = report["errors"]
    warnings = report["warnings"]
    for e in errors:
        print(f"ERROR   {e}")
    for w in warnings:
        print(f"WARNING {w}")
    if not errors and not warnings:
        print("OK - state is consistent.")
    return 1 if errors else 0
