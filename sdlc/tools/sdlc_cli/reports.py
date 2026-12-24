"""Traceability and cycle-time reports."""
from __future__ import annotations

import datetime as _dt
from pathlib import Path

from . import (
    baseline_records, deployment_records, qa, requirement_discussion, risk_routing, seams, state_store,
    verification_runner,
)
from .core import SdlcError


def cycle_time_datetime(value: object) -> _dt.datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(_dt.timezone.utc)


def cycle_time_interval(
    label: str,
    category: str,
    start_event: dict | None,
    end_event: dict | None,
    missing: list[str],
) -> dict:
    start_raw = start_event.get("at") if start_event else None
    end_raw = end_event.get("at") if end_event else None
    start = cycle_time_datetime(start_raw)
    end = cycle_time_datetime(end_raw)
    if start_event is None:
        missing.append(f"{label}: start event is unavailable.")
    elif start is None:
        missing.append(f"{label}: start timestamp is missing or invalid.")
    if end_event is None:
        missing.append(f"{label}: end event is unavailable.")
    elif end is None:
        missing.append(f"{label}: end timestamp is missing or invalid.")
    status = "measured"
    duration = None
    if start is None or end is None:
        status = "unavailable"
    elif end < start:
        status = "invalid-order"
        missing.append(f"{label}: end timestamp precedes its start timestamp.")
    else:
        duration = round((end - start).total_seconds(), 3)
    return {
        "label": label,
        "category": category,
        "start_at": start.isoformat() if start else start_raw,
        "end_at": end.isoformat() if end else end_raw,
        "duration_seconds": duration,
        "status": status,
        "_start": start,
        "_end": end,
    }


def cycle_time_duration_interval(
    label: str,
    event: dict,
    missing: list[str],
) -> dict:
    at_value = event.get("at")
    end = cycle_time_datetime(at_value)
    duration_ms = event.get("duration_ms")
    valid_duration = type(duration_ms) is int and duration_ms >= 0
    if end is None:
        missing.append(f"{label}: verification timestamp is missing or invalid.")
    if not valid_duration:
        missing.append(f"{label}: recorded verification duration is unavailable.")
    start = end - _dt.timedelta(milliseconds=duration_ms) if end and valid_duration else None
    status = "measured" if start is not None and end is not None else "unavailable"
    return {
        "label": label,
        "category": "verification",
        "start_at": start.isoformat() if start else None,
        "end_at": end.isoformat() if end else at_value,
        "duration_seconds": round(duration_ms / 1000, 3) if valid_duration else None,
        "status": status,
        "_start": start,
        "_end": end,
        "duration_ms": duration_ms if valid_duration else None,
        "result": event.get("result"),
        "stage": event.get("stage", "focused"),
    }


def cycle_time_overlaps(intervals: list[dict]) -> list[dict]:
    measured = sorted(
        (
            interval for interval in intervals
            if interval["status"] == "measured"
            and interval["_start"] is not None
            and interval["_end"] is not None
        ),
        key=lambda interval: (
            interval["_start"], interval["_end"], interval["label"]
        ),
    )
    overlaps = []
    for index, left in enumerate(measured):
        for right in measured[index + 1:]:
            start = max(left["_start"], right["_start"])
            end = min(left["_end"], right["_end"])
            if start < end:
                overlaps.append({
                    "left": left["label"],
                    "right": right["label"],
                    "start_at": start.isoformat(),
                    "end_at": end.isoformat(),
                    "duration_seconds": round((end - start).total_seconds(), 3),
                })
    return overlaps


def cycle_time_report_data(s: state_store.Store, requested_cr_id: str) -> dict:
    cr = s.find(s.change_requests, requested_cr_id, "change request")
    cr_id = cr["id"]
    try:
        events = s.history()
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read structured history for cycle-time report: {exc}") from exc

    missing = []
    notes = [
        "Only recorded tracker events and local CI provenance metadata are used; no CI logs are fetched.",
        "Interval durations are reported individually. Overlapping intervals are listed and are not summed.",
        "Project gate and sync events without a CR link are shown only as events in the observed CR window.",
    ]
    approval_matches = [
        (index, event) for index, event in enumerate(events)
        if event.get("event") == "cr-approve" and event.get("id") == cr_id
    ]
    approval_index = approval_matches[0][0] if len(approval_matches) == 1 else None
    approval_event = approval_matches[0][1] if len(approval_matches) == 1 else None
    if not approval_matches:
        missing.append(f"{cr_id}: no CR approval event is recorded.")
    elif len(approval_matches) > 1:
        missing.append(f"{cr_id}: multiple CR approval events make the start ambiguous.")

    submission_matches = [
        event for event in events
        if event.get("event") == "cr-add" and event.get("id") == cr_id
    ]
    human_waits = []
    if len(submission_matches) == 1 and approval_event is not None:
        human_waits.append(cycle_time_interval(
            f"{cr_id} submission to approval",
            "human decision wait",
            submission_matches[0],
            approval_event,
            missing,
        ))
    elif not submission_matches:
        missing.append(f"{cr_id}: no tracker submission event is recorded for its approval wait.")
    elif len(submission_matches) > 1:
        missing.append(f"{cr_id}: multiple submission events make its approval wait ambiguous.")

    linked_tasks = sorted(
        (
            task for task in s.tasks
            if cr_id in task.get("change_requests", [])
        ),
        key=lambda task: task["id"],
    )
    task_ids = {task["id"] for task in linked_tasks}

    release_matches = []
    for deployment in s.project.get("deployments", []):
        deployment_id = deployment.get("id")
        baseline_id = deployment.get("baseline_id")
        successful_events = [
            (index, event) for index, event in enumerate(events)
            if event.get("event") == "deploy-record"
            and event.get("id") == deployment_id
            and event.get("result") == "succeeded"
        ]
        if not successful_events:
            continue
        if not baseline_id:
            notes.append(
                f"{deployment_id}: deployment has no recorded requirement baseline and cannot be linked to {cr_id}."
            )
            continue
        try:
            manifest, _ = baseline_records.load_baseline(s, baseline_id)
        except SdlcError as exc:
            notes.append(f"{deployment_id}: baseline linkage unavailable ({exc}).")
            continue
        baseline_crs = manifest.get("change_requests", [])
        if not any(
            isinstance(change, dict) and change.get("id") == cr_id
            for change in baseline_crs
        ):
            continue
        for index, event in successful_events:
            if approval_index is None or index > approval_index:
                release_matches.append((index, event, deployment))

    release_match = min(release_matches, key=lambda match: match[0]) if release_matches else None
    release_index = release_match[0] if release_match else None
    release_event = release_match[1] if release_match else None
    deployment = release_match[2] if release_match else None
    if release_event is None:
        missing.append(
            f"{cr_id}: no successful deployment with an approved baseline containing the CR is recorded."
        )

    if approval_index is not None:
        window_end = release_index if release_index is not None else len(events)
        window = [
            (index, event) for index, event in enumerate(events)
            if approval_index < index < window_end
        ]
    else:
        window = []

    pending_gate_requests: dict[str, list[dict]] = {}
    for _, event in window:
        event_type = event.get("event")
        gate_id = event.get("gate")
        if not isinstance(gate_id, str):
            continue
        if event_type == "gate-request":
            pending_gate_requests.setdefault(gate_id, []).append(event)
        elif event_type in ("gate-approve", "gate-reject"):
            requests = pending_gate_requests.get(gate_id, [])
            if requests:
                request = requests.pop(0)
                decision = "approval" if event_type == "gate-approve" else "rejection"
                human_waits.append(cycle_time_interval(
                    f"{gate_id} request to {decision}",
                    "human decision wait",
                    request,
                    event,
                    missing,
                ))
            else:
                missing.append(f"{gate_id}: a gate decision has no preceding request in the CR window.")
    for gate_id, requests in sorted(pending_gate_requests.items()):
        for request in requests:
            human_waits.append(cycle_time_interval(
                f"{gate_id} request to decision",
                "human decision wait",
                request,
                None,
                missing,
            ))

    implementation = []
    for task in linked_tasks:
        task_events = [
            event for _, event in window
            if event.get("event") == "task-update" and event.get("id") == task["id"]
        ]
        open_starts = []
        open_reviews = []
        for event in task_events:
            status = event.get("status")
            if status == "in-progress":
                if open_starts:
                    implementation.append(cycle_time_interval(
                        f"{task['id']} implementation",
                        "implementation",
                        open_starts.pop(0),
                        None,
                        missing,
                    ))
                open_starts.append(event)
            elif status == "review":
                if open_starts:
                    implementation.append(cycle_time_interval(
                        f"{task['id']} implementation",
                        "implementation",
                        open_starts.pop(0),
                        event,
                        missing,
                    ))
                open_reviews.append(event)
            elif status == "done":
                if open_starts:
                    implementation.append(cycle_time_interval(
                        f"{task['id']} implementation",
                        "implementation",
                        open_starts.pop(0),
                        event,
                        missing,
                    ))
                if open_reviews:
                    human_waits.append(cycle_time_interval(
                        f"{task['id']} review to completion",
                        "human decision wait",
                        open_reviews.pop(0),
                        event,
                        missing,
                    ))
        for start_event in open_starts:
            implementation.append(cycle_time_interval(
                f"{task['id']} implementation",
                "implementation",
                start_event,
                None,
                missing,
            ))
        for review_event in open_reviews:
            human_waits.append(cycle_time_interval(
                f"{task['id']} review to completion",
                "human decision wait",
                review_event,
                None,
                missing,
            ))
    if not linked_tasks:
        notes.append(f"No task is explicitly linked to {cr_id}; task intervals are unavailable.")

    if deployment is not None and release_event is not None:
        deploy_requests = [
            event for index, event in enumerate(events)
            if index < release_index
            and event.get("event") == "deploy-request"
            and event.get("id") == deployment["id"]
        ]
        deploy_approvals = [
            event for index, event in enumerate(events)
            if index < release_index
            and event.get("event") == "deploy-approve"
            and event.get("id") == deployment["id"]
        ]
        if len(deploy_requests) == 1 and len(deploy_approvals) == 1:
            human_waits.append(cycle_time_interval(
                f"{deployment['id']} deployment request to approval",
                "human decision wait",
                deploy_requests[0],
                deploy_approvals[0],
                missing,
            ))
        else:
            missing.append(
                f"{deployment['id']}: deployment approval wait lacks a unique request/approval pair."
            )
        gate4_approvals = [
            (index, event) for index, event in enumerate(events)
            if event.get("event") == "gate-approve"
            and event.get("gate") == "G4"
            and (approval_index is None or index > approval_index)
            and index < release_index
        ]
        g4_approval = gate4_approvals[-1][1] if gate4_approvals else None
        release_intervals = [
            cycle_time_interval(
                f"G4 approval to {deployment['id']} successful deployment",
                "release",
                g4_approval,
                release_event,
                missing,
            ),
        ]
        if len(deploy_requests) == 1:
            release_intervals.append(cycle_time_interval(
                f"{deployment['id']} deployment request to successful deployment",
                "release",
                deploy_requests[0],
                release_event,
                missing,
            ))
    else:
        release_intervals = [cycle_time_interval(
            "G4 approval to successful deployment",
            "release",
            None,
            None,
            missing,
        )]

    end_to_end = cycle_time_interval(
        f"{cr_id} approval to first linked successful deployment",
        "end-to-end",
        approval_event,
        release_event,
        missing,
    )

    verification = []
    for _, event in window:
        if event.get("event") != "verification-run" or event.get("task_id") not in task_ids:
            continue
        label = f"{event.get('name', 'verification')} ({event.get('stage', 'focused')})"
        verification.append(cycle_time_duration_interval(label, event, missing))
        verification[-1]["result"] = event.get("result")
        verification[-1]["freshness"] = event.get("freshness")
    if linked_tasks and not verification:
        notes.append(f"No task-linked verification-run events are recorded for {cr_id}.")

    sync_events = []
    for _, event in window:
        if event.get("event") != "issues-sync":
            continue
        at = cycle_time_datetime(event.get("at"))
        if at is None:
            missing.append("A Project sync event has a missing or invalid timestamp.")
        sync_events.append({
            "checkpoint": event.get("checkpoint", "manual"),
            "at": at.isoformat() if at else event.get("at"),
            "action_count": len(event.get("action_ids", []))
            if isinstance(event.get("action_ids"), list) else None,
        })
    if sync_events:
        notes.append(
            "Sync events record completion timestamps but not start timestamps; sync elapsed durations are unavailable."
        )
    else:
        notes.append("No successful Project sync event is recorded in the observed CR window.")

    ci_evidence = []
    try:
        external_evidence = verification_runner.load_external_evidence(s)
    except SdlcError as exc:
        notes.append(f"External CI provenance is unavailable ({exc}).")
        external_evidence = []
    linked_deployments = {deployment["id"]} if deployment else set()
    for record in sorted(external_evidence, key=lambda item: item["id"]):
        if (
            cr_id not in record["crs"]
            and not task_ids.intersection(record["tasks"])
            and not linked_deployments.intersection(record["deployments"])
        ):
            continue
        ci_timestamp = cycle_time_datetime(record.get("recorded_at"))
        if ci_timestamp is None:
            missing.append(f"{record['id']}: CI provenance timestamp is missing or invalid.")
        ci_evidence.append({
            "id": record["id"],
            "kind": record["kind"],
            "provenance_status": record["provenance_status"],
            "source_reported_result": record["source_reported_result"],
            "recorded_at": ci_timestamp.isoformat() if ci_timestamp else record.get("recorded_at"),
        })
    if ci_evidence:
        notes.append(
            "External CI provenance has no recorded duration; no hosted CI elapsed time is inferred."
        )
    else:
        notes.append(f"No external CI provenance is linked to {cr_id} or its tasks/deployment.")

    timing_intervals = [
        *human_waits,
        *implementation,
        *verification,
        *release_intervals,
    ]
    return {
        "change_request": {
            "id": cr_id,
            "title": cr.get("title"),
            "status": cr.get("status"),
        },
        "approval_at": (
            cycle_time_datetime(approval_event.get("at")).isoformat()
            if approval_event and cycle_time_datetime(approval_event.get("at"))
            else None
        ),
        "release_deployment": (
            {
                "id": deployment["id"],
                "environment": deployment.get("env"),
                "version": deployment.get("version"),
            }
            if deployment else None
        ),
        "end_to_end": end_to_end,
        "human_waits": human_waits,
        "implementation": implementation,
        "verification": verification,
        "sync_events": sync_events,
        "ci_evidence": ci_evidence,
        "release_intervals": release_intervals,
        "overlaps": cycle_time_overlaps(timing_intervals),
        "missing": list(dict.fromkeys(missing)),
        "notes": list(dict.fromkeys(notes)),
    }


def cycle_time_intervals_markdown(intervals: list[dict]) -> list[str]:
    lines = [
        "| Interval | Start (UTC) | End (UTC) | Duration (seconds) | Status |",
        "|---|---|---|---:|---|",
    ]
    if not intervals:
        lines.append("| - | - | - | - | unavailable |")
        return lines
    for interval in intervals:
        duration = (
            f"{interval['duration_seconds']:.3f}"
            if interval["duration_seconds"] is not None else "-"
        )
        lines.append(
            f"| {baseline_records.markdown_table_cell(interval['label'])} | "
            f"{baseline_records.markdown_table_cell(interval['start_at']) or '-'} | "
            f"{baseline_records.markdown_table_cell(interval['end_at']) or '-'} | "
            f"{duration} | {baseline_records.markdown_table_cell(interval['status'])} |"
        )
    return lines


def cycle_time_report_markdown(report: dict) -> str:
    cr = report["change_request"]
    deployment = report["release_deployment"]
    deployment_label = (
        f"{deployment['id']} ({deployment['version']} to {deployment['environment']})"
        if deployment else "unavailable"
    )
    lines = [
        f"# Cycle-time report - {baseline_records.markdown_table_cell(cr['id'])}",
        "",
        f"Change request: **{baseline_records.markdown_table_cell(cr['title'])}** ({baseline_records.markdown_table_cell(cr['status'])})",
        f"CR approval timestamp: {baseline_records.markdown_table_cell(report['approval_at']) or 'unavailable'}",
        f"First linked successful deployment: {baseline_records.markdown_table_cell(deployment_label)}",
        "",
        "All durations come from structured timestamps or recorded verification durations. "
        "Overlapping intervals are shown separately and are never added together.",
        "",
        "## End-to-end",
        "",
        *cycle_time_intervals_markdown([report["end_to_end"]]),
        "",
        "## Human decision waits",
        "",
        *cycle_time_intervals_markdown(report["human_waits"]),
        "",
        "## Implementation",
        "",
        *cycle_time_intervals_markdown(report["implementation"]),
        "",
        "## Verification",
        "",
        *cycle_time_intervals_markdown(report["verification"]),
        "",
        "| Verification result | Freshness | Duration (ms) |",
        "|---|---|---:|",
    ]
    if report["verification"]:
        for interval in report["verification"]:
            lines.append(
                f"| {baseline_records.markdown_table_cell(interval.get('result')) or '-'} | "
                f"{baseline_records.markdown_table_cell(interval.get('freshness')) or '-'} | "
                f"{interval.get('duration_ms') if interval.get('duration_ms') is not None else '-'} |"
            )
    else:
        lines.append("| - | - | - |")
    lines.extend(["", "## Hosted CI provenance", ""])
    if report["ci_evidence"]:
        lines.extend([
            "| ID | Kind | Provenance | Source result | Recorded at (UTC) | Duration |",
            "|---|---|---|---|---|---|",
        ])
        for item in report["ci_evidence"]:
            lines.append(
                f"| {baseline_records.markdown_table_cell(item['id'])} | {baseline_records.markdown_table_cell(item['kind'])} | "
                f"{baseline_records.markdown_table_cell(item['provenance_status'])} | "
                f"{baseline_records.markdown_table_cell(item['source_reported_result']) or '-'} | "
                f"{baseline_records.markdown_table_cell(item['recorded_at']) or '-'} | unavailable |"
            )
    else:
        lines.append("No linked hosted CI provenance is recorded.")
    lines.extend(["", "## Project sync events", ""])
    if report["sync_events"]:
        lines.extend([
            "| Checkpoint | Recorded at (UTC) | Actions | Elapsed duration |",
            "|---|---|---:|---|",
        ])
        for item in report["sync_events"]:
            lines.append(
                f"| {baseline_records.markdown_table_cell(item['checkpoint'])} | "
                f"{baseline_records.markdown_table_cell(item['at']) or '-'} | "
                f"{item['action_count'] if item['action_count'] is not None else '-'} | unavailable |"
            )
    else:
        lines.append("No successful sync event is recorded in the observed CR window.")
    lines.extend([
        "",
        "## Release",
        "",
        *cycle_time_intervals_markdown(report["release_intervals"]),
        "",
        "## Overlapping intervals",
        "",
    ])
    if report["overlaps"]:
        lines.extend([
            "| Interval A | Interval B | Overlap start (UTC) | Overlap end (UTC) | Overlap (seconds) |",
            "|---|---|---|---|---:|",
        ])
        for item in report["overlaps"]:
            lines.append(
                f"| {baseline_records.markdown_table_cell(item['left'])} | {baseline_records.markdown_table_cell(item['right'])} | "
                f"{baseline_records.markdown_table_cell(item['start_at'])} | {baseline_records.markdown_table_cell(item['end_at'])} | "
                f"{item['duration_seconds']:.3f} |"
            )
    else:
        lines.append("No overlapping measured stage intervals were found.")
    lines.extend(["", "## Missing timestamps and evidence gaps", ""])
    if report["missing"]:
        lines.extend(f"- {baseline_records.markdown_table_cell(item)}" for item in report["missing"])
    else:
        lines.append("None.")
    lines.extend(["", "## Notes", ""])
    lines.extend(f"- {baseline_records.markdown_table_cell(item)}" for item in report["notes"])
    return "\n".join(lines) + "\n"


def cmd_cr_timing(args) -> int:
    s = state_store.open_store(args)
    report = cycle_time_report_data(s, args.id)
    text = cycle_time_report_markdown(report)
    cr_id = report["change_request"]["id"]
    requested = Path(args.out) if args.out else Path(
        s.docs_relative("pm", f"cycle-time-{cr_id}.md")
    )
    if requested.is_absolute():
        try:
            relative = requested.relative_to(s.root)
        except ValueError as exc:
            raise SdlcError("--out must be inside the project directory.") from exc
    else:
        relative = requested
    if not relative.parts or any(part == ".." for part in relative.parts):
        raise SdlcError("--out must be a project-relative path without parent traversal.")
    target = s.project_path(relative)
    if target.resolve().is_relative_to((s.root / ".sdlc").resolve()):
        raise SdlcError("--out must not target SDLC tracker state under .sdlc.")
    requirement_discussion.refuse_symlink_components(s.root, target, "Cycle-time report path")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.resolve().is_relative_to(s.root.resolve()):
            raise SdlcError("--out must resolve inside the project directory.")
        target.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise SdlcError(f"Cannot write cycle-time report {target}: {exc}") from exc
    print(f"Wrote {target.relative_to(s.root).as_posix()}")
    return 0


# ---------------------------------------------------------- trace / validate

def trace_markdown(
    s: state_store.Store, *, include_qa: bool = True, include_generated: bool = True,
    escape_cells: bool = False,
) -> str:
    cell = baseline_records.markdown_table_cell if escape_cells else str
    lines = [
        f"# Traceability matrix - {cell(s.project['name'])}",
        "",
    ]
    if include_generated:
        lines.extend([f"Generated {seams.now()} by `sdlc trace`.", ""])
    lines.extend([
        "| Requirement | Priority | Status | Implementation tasks | Test tasks | Covered |",
        "|---|---|---|---|---|---|",
    ])
    for r in s.requirements:
        if r["status"] == "removed":
            continue
        linked = [t for t in s.tasks if r["id"] in t["requirements"]]
        impl = [f"{t['id']} ({t['status']})" for t in linked if t["type"] != "test"]
        tests = [f"{t['id']} ({t['status']})" for t in linked if t["type"] == "test"]
        covered = "yes" if linked and all(t["status"] in ("done", "cancelled") for t in linked) else "no"
        lines.append(
            f"| {cell(r['id'])} {cell(r['title'])} | {cell(r['priority'])} | "
            f"{cell(r['status'])} | {cell(', '.join(impl) or '-')} | "
            f"{cell(', '.join(tests) or '-')} | {cell(covered)} |"
        )
    lines.extend([
        "",
        "## Deployment baseline traceability",
        "",
        "| Deployment | Status | Environment | Version | Requirement baseline |",
        "|---|---|---|---|---|",
    ])
    for deployment in s.project["deployments"]:
        baseline = deployment.get("baseline_id") or "not recorded (legacy)"
        lines.append(
            f"| {cell(deployment['id'])} | {cell(deployment_records.deployment_status_label(deployment))} | "
            f"{cell(deployment['env'])} | {cell(deployment['version'])} | {cell(baseline)} |"
        )
    if risk_routing.risk_reporting_active(s):
        lines.extend(["", risk_routing.risk_routing_markdown(risk_routing.risk_routing_snapshot(s), cell).rstrip()])
    if include_qa:
        try:
            qa_state = qa.read_qa_state(s)
            if qa_state["enabled"]:
                lines.extend(["", qa.qa_coverage_markdown(qa.qa_scoped_requirements(s), qa_state)])
        except SdlcError as exc:
            lines.extend(["", f"QA design coverage unavailable: {baseline_records.markdown_table_cell(str(exc))}"])
    return "\n".join(lines) + "\n"


def cmd_trace(args) -> int:
    s = state_store.open_store(args)
    text = trace_markdown(s, include_qa=not args.skip_qa)
    if args.out:
        out = s.project_path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out.relative_to(s.root).as_posix()}")
    else:
        print(text)
    return 0
