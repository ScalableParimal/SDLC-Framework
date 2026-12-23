"""Milestones, tasks (including bugs) and task impact."""
from __future__ import annotations

import datetime as _dt
import re
import subprocess

from . import (
    apicm_cli, autonomy_policy, documentation, requirement_register, seams, state_store,
    verification_runner,
)
from .core import CODE_TASK_TYPES, SdlcError, TASK_STATUSES


def cmd_milestone_add(args) -> int:
    s = state_store.open_store(args)
    requirement_register.require_requirements_approval(s, "add a milestone")
    milestone_id = args.id.upper()
    if not re.fullmatch(r"M\d+", milestone_id):
        raise SdlcError("Milestone ID must use the format M<number>, for example M6.")
    if any(m["id"].upper() == milestone_id for m in s.milestones):
        raise SdlcError(f"Milestone {milestone_id} already exists.")
    title = args.title.strip()
    if not title:
        raise SdlcError("Milestone title cannot be empty.")
    due_date = None
    if args.due:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.due):
            raise SdlcError("Due date must use YYYY-MM-DD.")
        try:
            due_date = _dt.date.fromisoformat(args.due).isoformat()
        except ValueError as exc:
            raise SdlcError("Due date must be a valid calendar date in YYYY-MM-DD format.") from exc

    milestone = {
        "id": milestone_id,
        "title": title,
        "due_date": due_date,
        "created_at": seams.now(),
    }
    s.milestones.append(milestone)
    s.save_all()
    s.log("milestone-add", id=milestone_id, title=title, due_date=due_date)
    print(f"Added {milestone_id}: {title}" + (f" (due {due_date})" if due_date else ""))
    return 0


def cmd_milestone_list(args) -> int:
    s = state_store.open_store(args)
    if not s.milestones:
        print("No milestones defined.")
        return 0
    for milestone in s.milestones:
        milestone_id = milestone["id"]
        counts = {
            status: sum(
                1 for task in s.tasks
                if task.get("milestone") == milestone_id and task["status"] == status
            )
            for status in TASK_STATUSES
        }
        due = f" | due {milestone['due_date']}" if milestone.get("due_date") else ""
        status_counts = " ".join(f"{status}={count}" for status, count in counts.items())
        print(f"{milestone_id:<6} {milestone['title']}{due} | {status_counts}")
    return 0


def cmd_task_add(args) -> int:
    s = state_store.open_store(args)
    requirement_register.require_requirements_approval(s, "add a task")
    reqs = [s.find(s.requirements, r, "requirement")["id"] for r in (args.req or [])]
    if args.type in ("feature", "change") and not reqs:
        raise SdlcError("Feature/change tasks must trace to at least one requirement (--req).")
    change_requests = list(dict.fromkeys(
        s.find(s.change_requests, cr_id, "change request")["id"] for cr_id in (args.cr or [])
    ))
    deps = [s.find(s.tasks, d, "task")["id"] for d in (args.depends or [])]
    milestone_id = (
        s.find(s.milestones, args.milestone, "milestone")["id"]
        if args.milestone else None
    )
    task = {
        "id": state_store.next_id(s.tasks, "T"),
        "title": args.title,
        "type": args.type,
        "status": "todo",
        "requirements": reqs,
        "change_requests": change_requests,
        "impact_assessments": [],
        "depends_on": deps,
        "milestone": milestone_id,
        "estimate": args.estimate or "",
        "evidence": [],
        "notes": [],
        "created_at": seams.now(),
        "updated_at": seams.now(),
    }
    ui_details = {"ui": args.ui} if args.ui is not None else {}
    task.update(ui_details)
    s.tasks.append(task)
    s.save_all()
    s.log(
        "task-add", id=task["id"], title=args.title,
        requirements=task["requirements"], change_requests=task["change_requests"], **ui_details,
    )
    print(f"Added {task['id']} [{args.type}] {args.title}")
    return 0


def cmd_task_update(args) -> int:
    s = state_store.open_store(args)
    if args.autonomous and args.status != "done":
        raise SdlcError("--autonomous can be used only with --status done.")
    if args.milestone or args.cr or args.status in ("in-progress", "review", "done"):
        requirement_register.require_requirements_approval(
            s, "update task planning or work status",
            allow_retained_baseline=(
                args.status in ("in-progress", "review", "done") and not args.cr and not args.milestone
            ),
        )
    task = s.find(s.tasks, args.id, "task")
    autonomy_start = None
    autonomy_completion = None
    apicm_summary = None
    docs_details = {}
    if args.docs_updated:
        paths = list(dict.fromkeys(documentation.documentation_update_path(s, path) for path in args.docs_updated))
        docs_details["documentation_outcome"] = {"paths": paths}
    elif args.docs_not_needed is not None:
        reason = args.docs_not_needed.strip()
        if not reason:
            raise SdlcError("Provide a non-empty reason with --docs-not-needed.")
        docs_details["documentation_outcome"] = {"reason": reason}
    task.update(docs_details)
    ui_details = {"ui": args.ui} if args.ui is not None else {}
    task.update(ui_details)
    linked = task.get("change_requests", [])
    if not isinstance(linked, list) or any(not isinstance(cr_id, str) for cr_id in linked):
        raise SdlcError(f"{task['id']} has invalid change-request links.")
    added_change_requests = []
    if args.cr:
        added_change_requests = list(dict.fromkeys(
            s.find(s.change_requests, cr_id, "change request")["id"] for cr_id in args.cr
        ))
        for cr_id in added_change_requests:
            if cr_id not in linked:
                linked.append(cr_id)
        task["change_requests"] = linked
    if args.milestone:
        task["milestone"] = s.find(s.milestones, args.milestone, "milestone")["id"]
    if args.evidence:
        task["evidence"].extend(args.evidence)
    if args.note:
        task["notes"].append(f"{seams.now()} {args.note}")
    if args.status:
        if args.status in ("in-progress", "review", "done") and task["type"] in CODE_TASK_TYPES:
            if not s.approved("G3"):
                raise SdlcError("G3 (delivery plan) must be approved before code work starts.")
        if args.status in ("in-progress", "review", "done"):
            pending = {r["id"] for r in s.requirements if r["status"] == "change-pending"}
            pending_crs = [cr for cr in s.change_requests if cr["status"] == "approved"]
            pending.update(rid for cr in pending_crs for rid in cr["requirements"])
            affected = sorted(pending.intersection(task["requirements"]))
            if affected:
                raise SdlcError(f"{task['id']} is paused until G1 baselines changes to {', '.join(affected)}.")
            linked_changes = sorted(
                cr_id for cr_id in task.get("change_requests", [])
                if any(cr["id"] == cr_id for cr in pending_crs)
            )
            if linked_changes:
                raise SdlcError(
                    f"{task['id']} is paused until G1 baselines linked change request(s): "
                    + ", ".join(linked_changes) + "."
                )
            for cr in pending_crs:
                assessment = latest_task_impact(task, cr["id"])
                if assessment is None:
                    raise SdlcError(
                        f"{task['id']} is paused because impact from {cr['id']} is unresolved; "
                        "record an owner impact assessment first."
                    )
                if assessment.get("decision") != "unrelated":
                    raise SdlcError(
                        f"{task['id']} is paused because impact from {cr['id']} is "
                        f"{assessment.get('decision', 'unresolved')}."
                    )
        if args.status == "in-progress":
            if "ux" in s.project:
                if task["type"] in CODE_TASK_TYPES and "ui" not in task:
                    raise SdlcError(f"{task['id']} needs explicit UI classification (--ui or --no-ui).")
                if task.get("ui") is True and not s.approved("UX"):
                    raise SdlcError(f"{task['id']} requires UX approval for the current G1 baseline.")
            blocked_by = [
                d for d in task.get("depends_on", [])
                if s.find(s.tasks, d, "task")["status"] not in ("done", "cancelled")
            ]
            if blocked_by:
                raise SdlcError(f"{task['id']} depends on unfinished task(s): {', '.join(blocked_by)}")
            if task["status"] != "in-progress":
                task.pop("autonomy_start", None)
                try:
                    autonomy_start = autonomy_task_start_snapshot(s, task)
                except SdlcError as exc:
                    print(
                        f"Autonomous completion is not armed for {task['id']}; "
                        f"the human-review path remains required: {exc}"
                    )
                if autonomy_start is not None:
                    task["autonomy_start"] = autonomy_start
        if (
            args.status in ("review", "done") and task["type"] in CODE_TASK_TYPES
            and documentation.documentation_enabled(s) and not documentation.has_documentation_outcome(task)
        ):
            raise SdlcError(documentation.documentation_outcome_message([task["id"]]))
        if args.status == "done" and not task["evidence"]:
            raise SdlcError("A task can only be done with verification evidence (--evidence).")
        if args.status == "done":
            autonomy = autonomy_policy.load_autonomy(s)
            if args.autonomous:
                autonomy_completion = autonomy_task_completion(s, task, autonomy)
                task["autonomy_completion"] = autonomy_completion
            elif autonomy["profile"] == "autonomous" and task["status"] != "review":
                raise SdlcError(
                    "In Autonomous, non-bypassed tasks must reach review before completion. "
                    "Use --autonomous only when the approved G3 eligibility checks pass."
                )
        task["status"] = args.status
    task["updated_at"] = seams.now()
    s.save_all()
    s.log(
        "task-update", id=task["id"], status=task["status"],
        milestone=task.get("milestone"), evidence=args.evidence or [],
        change_requests=added_change_requests, **ui_details, **docs_details,
        **({"autonomy_start": autonomy_start} if autonomy_start is not None else {}),
        **({"autonomy_completion": autonomy_completion} if autonomy_completion is not None else {}),
    )
    if autonomy_completion is not None:
        s.log("autonomous-task-completion", id=task["id"], **autonomy_completion)
    print(f"{task['id']} -> {task['status']}")
    if args.status == "review" and task["type"] in CODE_TASK_TYPES:
        apicm_summary = apicm_cli.apicm_lifecycle_summary(s)
        if apicm_summary is not None:
            print(apicm_cli.format_apicm_lifecycle_summary(apicm_summary))
    return 0


def autonomy_task_start_snapshot(s: state_store.Store, task: dict) -> dict | None:
    state = autonomy_policy.load_autonomy(s)
    if state["profile"] != "autonomous":
        return None
    eligibility_path = autonomy_policy.autonomy_eligibility_path(s)
    gate = s.gate("G3")
    if not (s.root / eligibility_path).exists() and eligibility_path not in gate.get("artifacts", []):
        return None
    policy = autonomy_policy.approved_autonomy_policy(s)
    if policy is None:
        return None
    entry = next((item for item in policy["tasks"] if item["id"] == task["id"]), None)
    if entry is None:
        return None
    if task["type"] != entry["type"] or set(task.get("requirements", [])) != set(entry["requirements"]):
        raise SdlcError(f"{task['id']} no longer matches its G3-approved eligibility classification.")
    status = subprocess.run(
        ["git", "-C", str(s.root), "status", "--porcelain=v1", "--untracked-files=all", "-z"],
        capture_output=True,
        check=False,
    )
    if status.returncode != 0:
        raise SdlcError("Cannot verify a clean Git worktree before starting an autonomous-eligible task.")
    ignored = {
        ".sdlc/tasks.json",
        ".sdlc/history.jsonl",
        ".sdlc/autonomy.json",
    }
    dirty_paths = []
    for record in status.stdout.decode("utf-8", errors="surrogateescape").split("\0"):
        if not record:
            continue
        path = record[3:].replace("\\", "/").casefold()
        if path not in ignored:
            dirty_paths.append(path)
    if dirty_paths:
        raise SdlcError(
            "The worktree has pre-existing product changes; commit or review them before "
            "starting autonomous-eligible work."
        )
    revision = subprocess.run(
        ["git", "-C", str(s.root), "rev-parse", "--verify", "HEAD"],
        capture_output=True,
        check=False,
        text=True,
    )
    commit = revision.stdout.strip().lower()
    if revision.returncode != 0 or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise SdlcError("Cannot capture a valid Git revision for autonomous scope verification.")
    return {"commit": commit, "history_length": len(s.history())}


def autonomy_changed_paths(s: state_store.Store, start_commit: str) -> list[str]:
    diff = subprocess.run(
        ["git", "-C", str(s.root), "diff", "--name-only", "--no-renames", "-z", start_commit, "--"],
        capture_output=True,
        check=False,
    )
    untracked = subprocess.run(
        ["git", "-C", str(s.root), "ls-files", "--others", "--exclude-standard", "-z"],
        capture_output=True,
        check=False,
    )
    if diff.returncode != 0 or untracked.returncode != 0:
        raise SdlcError("Cannot verify changed repository paths for autonomous completion.")
    ignored = {
        ".sdlc/tasks.json",
        ".sdlc/history.jsonl",
        ".sdlc/autonomy.json",
    }
    paths = {
        path.decode("utf-8", errors="surrogateescape").replace("\\", "/")
        for output in (diff.stdout, untracked.stdout)
        for path in output.split(b"\0")
        if path
    }
    return sorted(
        path for path in paths
        if path.casefold() not in ignored
    )


def autonomy_task_completion(s: state_store.Store, task: dict, state: dict) -> dict:
    if state["profile"] != "autonomous":
        raise SdlcError("--autonomous completion requires the owner-selected Autonomous profile.")
    if task["status"] != "in-progress":
        raise SdlcError("Autonomous completion can bypass review only from in-progress status.")
    start = task.get("autonomy_start")
    if (
        not isinstance(start, dict)
        or set(start) != {"commit", "history_length"}
        or not isinstance(start.get("commit"), str)
        or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", start["commit"])
        or type(start.get("history_length")) is not int
        or start["history_length"] < 0
    ):
        raise SdlcError("No verified task-start Git snapshot exists; route this task to human review.")
    gate = s.gate("G3")
    policy = autonomy_policy.approved_autonomy_policy(s)
    if policy is None:
        raise SdlcError("The approved G3 plan has no autonomy eligibility artifact.")
    entry = next((item for item in policy["tasks"] if item["id"] == task["id"]), None)
    if entry is None:
        raise SdlcError(f"{task['id']} is not explicitly allowlisted by the approved G3 plan.")
    if (
        task["type"] != entry["type"]
        or set(task.get("requirements", [])) != set(entry["requirements"])
        or task.get("change_requests")
        or task.get("ui") is True
    ):
        raise SdlcError(f"{task['id']} no longer matches its G3-approved eligibility classification.")
    if not task.get("requirements"):
        raise SdlcError(f"{task['id']} has no complete requirement links.")
    current_requirement_ids = {requirement["id"] for requirement in s.requirements}
    if any(req_id not in current_requirement_ids for req_id in task["requirements"]):
        raise SdlcError(f"{task['id']} has an unresolved requirement link.")
    changed_paths = autonomy_changed_paths(s, start["commit"])
    allowed_paths = set(entry["allowed_paths"])
    out_of_scope = sorted(set(changed_paths) - allowed_paths)
    if out_of_scope:
        raise SdlcError(
            f"{task['id']} changed paths outside its G3 allowlist: {', '.join(out_of_scope)}."
        )
    if not changed_paths:
        raise SdlcError(f"{task['id']} has no repository changes to verify.")
    if not documentation.has_documentation_outcome(task):
        raise SdlcError(documentation.documentation_outcome_message([task["id"]]))
    if not task.get("evidence"):
        raise SdlcError(f"{task['id']} has no task verification evidence.")

    commands = {command["name"]: command for command in verification_runner.load_verification_commands(s)}
    events = s.history()
    start_index = start["history_length"] + 1
    if start_index > len(events):
        raise SdlcError(f"{task['id']} has an invalid verification history boundary.")
    verified_checks = {}
    for name in entry["required_checks"]:
        command = commands.get(name)
        if command is None or command.get("effects"):
            raise SdlcError(f"Required check {name!r} is missing, changed, or has effects.")
        fingerprint = verification_runner.select_verification_command(s, name)["fingerprint"]
        runs = [event for event in events[start_index:]
                if event.get("event") == "verification-run" and event.get("name") == name]
        if not runs:
            raise SdlcError(f"Required check {name!r} has not run since {task['id']} started.")
        latest = runs[-1]
        if (
            latest.get("result") != "passed"
            or type(latest.get("exit_code")) is not int
            or latest.get("exit_code") != 0
            or latest.get("fingerprint") != fingerprint
        ):
            raise SdlcError(
                f"Required check {name!r} is not passing with the current configuration; "
                "failures, skips, and unsupported results require human review."
            )
        verified_checks[name] = latest["fingerprint"]
    binding = gate["autonomy_binding"]
    return {
        "policy_sha256": binding["sha256"],
        "start_commit": start["commit"],
        "changed_paths": changed_paths,
        "checks": verified_checks,
        "completed_at": seams.now(),
    }


def latest_task_impact(task: dict, cr_id: str) -> dict | None:
    assessments = task.get("impact_assessments", [])
    if not isinstance(assessments, list) or any(
        not isinstance(assessment, dict) for assessment in assessments
    ):
        raise SdlcError(f"{task['id']} has invalid impact assessment records.")
    return next(
        (
            assessment for assessment in reversed(assessments)
            if assessment.get("change_request") == cr_id
        ),
        None,
    )


def cmd_task_impact(args) -> int:
    s = state_store.open_store(args)
    task = s.find(s.tasks, args.id, "task")
    cr = s.find(s.change_requests, args.cr, "change request")
    by, rationale = args.by.strip(), args.rationale.strip()
    if not by:
        raise SdlcError("Impact assessment requires a non-blank owner (--by).")
    if not rationale:
        raise SdlcError("Impact assessment requires a non-blank rationale.")
    if cr["status"] != "approved":
        raise SdlcError(f"{cr['id']} must be approved and awaiting G1 before task impact can be assessed.")
    linked_changes = task.get("change_requests", [])
    if not isinstance(linked_changes, list) or any(
        not isinstance(change_id, str) for change_id in linked_changes
    ):
        raise SdlcError(f"{task['id']} has invalid change-request links.")
    if args.decision == "unrelated" and (
        cr["id"] in linked_changes
        or set(cr["requirements"]).intersection(task["requirements"])
    ):
        raise SdlcError(
            f"{task['id']} is directly linked to {cr['id']} or one of its requirements "
            "and cannot be confirmed unrelated."
        )
    at = seams.now()
    assessment = {
        "change_request": cr["id"],
        "decision": args.decision,
        "by": by,
        "rationale": rationale,
        "at": at,
    }
    assessments = task.setdefault("impact_assessments", [])
    if not isinstance(assessments, list):
        raise SdlcError(f"{task['id']} has invalid impact assessment records.")
    assessments.append(assessment)
    s.save_all()
    s.log("task-impact", id=task["id"], **assessment)
    print(f"{task['id']} impact from {cr['id']} recorded as {args.decision} by {by}.")
    return 0


def cmd_task_list(args) -> int:
    s = state_store.open_store(args)
    for t in s.tasks:
        if args.status and t["status"] != args.status:
            continue
        reqs = ",".join(t["requirements"]) or "-"
        change_requests = ",".join(t.get("change_requests", [])) or "-"
        impacts = ",".join(
            f"{item['change_request']}={item['decision']}"
            for item in t.get("impact_assessments", [])
            if isinstance(item, dict)
        ) or "-"
        milestone = t.get("milestone") or "-"
        issue = f"  (#{t['issue']})" if t.get("issue") else ""
        source_issue = f"  [source: {t['source_issue']}]" if t.get("source_issue") else ""
        print(
            f"{t['id']:<6} {t['status']:<12} {t['type']:<8} {reqs:<16} "
            f"{milestone:<6} {t['title']}{issue}{source_issue} "
            f"[CRs: {change_requests}; impact: {impacts}]"
        )
    return 0
