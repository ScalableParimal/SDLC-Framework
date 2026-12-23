"""GitHub issue import, labels, bodies and roll-up status."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Callable

from . import qa, requirement_register, seams, state_store
from .core import QA_ISSUE_BLOCK, REQ_PRIORITIES, SdlcError

# -------------------------------------------------------------- GitHub issues

ISSUE_LABEL = "sdlc"
ISSUE_CLOSED_STATUSES = ("done", "cancelled")
ISSUE_TYPES = ("epic", "feature", "task", "bug", "test", "doc", "chore", "deploy")
GITHUB_ISSUE_IDENTITY = re.compile(
    r"(?P<owner>[A-Za-z0-9-]+)/(?P<repo>[A-Za-z0-9._-]+)#(?P<number>[1-9]\d*)"
)


def github_issue_identity(repository: str, number: int) -> str:
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", repository):
        raise SdlcError("GitHub repository must use OWNER/REPO format.")
    if type(number) is not int or number < 1:
        raise SdlcError("GitHub issue number must be a positive integer.")
    return f"{repository.casefold()}#{number}"


def cmd_issues_import(args) -> int:
    s = state_store.open_store(args)
    identity = github_issue_identity(args.repo, args.number)
    existing = next(
        (task for task in s.tasks
         if str(task.get("source_issue", "")).casefold() == identity),
        None,
    )
    if existing:
        print(
            f"{identity} is already imported as {existing['id']} "
            f"[{existing['type']}]: {existing['title']}"
        )
        return 0

    if args.apply:
        if not args.type:
            raise SdlcError("Applying an issue import requires an explicit --type.")
        requirement_register.require_requirements_approval(s, "import a GitHub issue")

    requirements = [
        s.find(s.requirements, req_id, "requirement")
        for req_id in (args.req or [])
    ]
    req_ids = [req["id"] for req in requirements]
    if any(req["status"] == "removed" for req in requirements):
        raise SdlcError("Imported work cannot link to removed requirements.")
    if len(set(req_ids)) != len(req_ids):
        raise SdlcError("Requirement links must be unique.")
    if args.apply and args.type in ("feature", "change") and not req_ids:
        raise SdlcError("Feature/change imports must link to at least one requirement (--req).")

    try:
        issue = json.loads(seams.run_gh([
            "issue", "view", str(args.number), "--repo", args.repo,
            "--json", "number,title,body,state",
        ]))
    except (TypeError, ValueError) as exc:
        raise SdlcError("GitHub returned invalid issue metadata.") from exc
    if (
        not isinstance(issue, dict)
        or type(issue.get("number")) is not int
        or issue["number"] != args.number
        or not isinstance(issue.get("title"), str)
        or not issue["title"].strip()
    ):
        raise SdlcError("GitHub returned incomplete or mismatched issue metadata.")

    title = re.sub(r"[\x00-\x1f\x7f]+", " ", issue["title"]).strip()
    if not title:
        raise SdlcError("GitHub issue title is empty after removing control characters.")
    active_req_ids = {
        req["id"] for req in s.requirements if req["status"] != "removed"
    }
    candidates = sorted({
        req_id.upper()
        for req_id in re.findall(
            r"\bREQ-\d+\b", f"{issue['title']}\n{issue.get('body') or ''}", re.IGNORECASE
        )
        if req_id.upper() in active_req_ids
    })
    state = re.sub(r"[\x00-\x1f\x7f]+", " ", str(issue.get("state") or "unknown")).strip()
    print(f"Issue: {identity} (state: {state or 'unknown'})")
    print(f"Proposed local task: {title}")
    print(f"Candidate requirement links: {', '.join(candidates) if candidates else 'none'}")
    print(f"Owner-selected requirement links: {', '.join(req_ids) if req_ids else 'none'}")
    print(f"Type: {args.type or 'not selected'}")
    if not args.apply:
        print("Preview only; no tracker or GitHub changes made.")
        print(
            f"To apply: issues import --repo {args.repo} --number {args.number} "
            "--apply --type TYPE [--req REQ-001]"
        )
        return 0

    task = {
        "id": state_store.next_id(s.tasks, "T"),
        "title": title,
        "type": args.type,
        "status": "todo",
        "requirements": req_ids,
        "depends_on": [],
        "milestone": None,
        "estimate": "",
        "evidence": [],
        "notes": [],
        "source_issue": identity,
        "created_at": seams.now(),
        "updated_at": seams.now(),
    }
    if args.ui is not None:
        task["ui"] = args.ui
    s.tasks.append(task)
    s.save_all()
    s.log(
        "issue-import", id=task["id"], source_issue=identity,
        type=task["type"], requirements=req_ids,
    )
    print(f"Imported {identity} as {task['id']} [{task['type']}] {task['title']}")
    return 0


def issue_type_label(entity_type: str, task: bool = False) -> str:
    if task and entity_type in ("feature", "change"):
        entity_type = "task"
    return f"type:{entity_type}"


def issue_priority_label(s: state_store.Store, req_ids: list[str]) -> str | None:
    priorities = {
        requirement["id"]: requirement["priority"]
        for requirement in s.requirements
        if requirement["status"] != "removed"
    }
    linked = [priorities[req_id] for req_id in req_ids if req_id in priorities]
    if not linked:
        return None
    priority = min(linked, key=REQ_PRIORITIES.index)
    return f"priority:{priority}"


def _milestone_description(milestone_id: str) -> str:
    return (
        f"<!-- sdlc:{milestone_id} -->\n"
        "_Managed by `sdlc issues sync`; tracker changes are authoritative._"
    )


def _label_names(issue: dict) -> set[str]:
    return {
        label["name"] if isinstance(label, dict) else label
        for label in issue.get("labels", [])
        if isinstance(label, (dict, str))
    }


def _managed_issue_label(label: str) -> bool:
    return label == ISSUE_LABEL or label.startswith(("sdlc:", "type:", "priority:"))


def issue_marker(entity_id: str) -> str:
    return f"<!-- sdlc:{entity_id} -->"


def issue_title(entity_id: str, title: str) -> str:
    return f"[{entity_id}] {title}"


def issue_body(s: state_store.Store, task: dict) -> str:
    lines = [
        issue_marker(task["id"]),
        f"**SDLC task** `{task['id']}` · type: {task['type']} · status: **{task['status']}**"
        + (f" · estimate: {task['estimate']}" if task.get("estimate") else ""),
        "",
    ]
    if task["requirements"]:
        lines.append("### Requirements")
        for req_id in task["requirements"]:
            req = next((r for r in s.requirements if r["id"] == req_id), None)
            lines.append(f"- **{req_id}** {req['title'] if req else '(unknown)'}")
            for criterion in (req or {}).get("acceptance", []):
                lines.append(f"  - [ ] {criterion}")
        lines.append("")
    if task.get("depends_on"):
        lines.append("### Depends on")
        for dep_id in task["depends_on"]:
            dep = next((t for t in s.tasks if t["id"] == dep_id), {})
            ref = f" (#{dep['issue']})" if dep.get("issue") else ""
            lines.append(f"- {dep_id}{ref} {dep.get('title', '')}".rstrip())
        lines.append("")
    if task["evidence"]:
        lines.append("### Verification evidence")
        lines.extend(f"- {e}" for e in task["evidence"])
        lines.append("")
    lines.append(
        "_Managed by `sdlc issues sync`. Change the task with `python sdlc/tools/sdlc.py task update`; "
        "edits to this title or body are overwritten._"
    )
    return "\n".join(lines)


def qa_defects_by_bug_task(s: state_store.Store) -> dict[str, dict]:
    state = qa.read_qa_state(s)
    if not state["enabled"]:
        return {}
    bugs = {task["id"] for task in s.tasks if task["type"] == "bug"}
    by_task: dict[str, list[dict]] = {}
    for defect in qa.qa_defects(state):
        for task_id in bugs.intersection(defect["tasks"]):
            by_task.setdefault(task_id, []).append(defect)
    for task_id, defects in sorted(by_task.items()):
        if len(defects) > 1:
            ids = ", ".join(defect["id"] for defect in defects)
            print(
                f"WARNING: QA projection skipped for {task_id}: multiple linked defects ({ids}).",
                file=sys.stderr,
            )
    return {task_id: defects[0] for task_id, defects in by_task.items() if len(defects) == 1}


def project_defect_values(defect: dict) -> dict[str, str]:
    return {
        "Defect Severity": defect["severity"],
        "Defect Priority": defect["priority"],
        "Defect Status": defect["status"],
    }


def project_defect_issue_body(record: dict, issue: dict | None, act: Callable[..., int]) -> str:
    body = record["body"]
    task = record["task"]
    if task is None or task["type"] != "bug":
        return body
    previous = QA_ISSUE_BLOCK.search(_norm(issue.get("body")) if issue else "")
    existing_block = previous.group() if previous else ""
    defect = record.get("qa_defect")
    if defect is None:
        return f"{body}\n\n{existing_block}" if existing_block else body
    values = project_defect_values(defect)
    block = "\n".join([
        "<!-- sdlc:qa-defect -->",
        f"### QA defect `{defect['id']}`",
        *(f"- **{field}:** {value}" for field, value in values.items()),
        "<!-- /sdlc:qa-defect -->",
    ])
    if block != existing_block:
        detail = ", ".join(f"{field}={value}" for field, value in values.items())
        result = f"{body}\n\n{block}"
        if issue:
            postcondition = {
                "kind": "issue-fields",
                "number": issue["number"],
                "fields": {
                    "body_sha256": hashlib.sha256(result.encode("utf-8")).hexdigest(),
                },
            }
        else:
            postcondition = {
                "kind": "issue-create",
                "entity_id": record["id"],
                "title_sha256": hashlib.sha256(record["title"].encode("utf-8")).hexdigest(),
                "body_sha256": hashlib.sha256(result.encode("utf-8")).hexdigest(),
                "labels": sorted(record["labels"]),
                "milestone_title_sha256": (
                    hashlib.sha256(record["milestone"].encode("utf-8")).hexdigest()
                    if record["milestone"] else None
                ),
            }
        record["qa_issue_body_action_index"] = act(
            f"project QA defect {defect['id']} on {task['id']}: {detail}",
            postcondition=postcondition,
        )
        return result
    return f"{body}\n\n{block}"


def issue_parent_map(s: state_store.Store) -> dict[str, str]:
    active_requirements = {
        requirement["id"]
        for requirement in s.requirements
        if requirement["status"] != "removed"
    }
    milestone_ids = {milestone["id"] for milestone in s.milestones}
    parents = {}

    for requirement in s.requirements:
        if requirement["id"] not in active_requirements:
            continue
        assigned_tasks = [
            task for task in s.tasks
            if requirement["id"] in task["requirements"]
            and task.get("milestone") in milestone_ids
        ]
        if assigned_tasks:
            earliest = min(
                assigned_tasks,
                key=lambda task: (task.get("created_at", ""), task["id"]),
            )
            parents[requirement["id"]] = earliest["milestone"]

    for task in s.tasks:
        requirements = task["requirements"]
        if requirements and requirements[0] in active_requirements:
            parents[task["id"]] = requirements[0]
        elif not requirements and task.get("milestone") in milestone_ids:
            parents[task["id"]] = task["milestone"]
    return parents


def milestone_rollup_tasks(s: state_store.Store, milestone_id: str) -> list[dict]:
    return [task for task in s.tasks if task.get("milestone") == milestone_id]


def requirement_rollup_tasks(s: state_store.Store, requirement_id: str) -> list[dict]:
    return [task for task in s.tasks if requirement_id in task["requirements"]]


def issue_rollup_status(tasks: list[dict]) -> str:
    if not tasks:
        return "Todo"
    statuses = [task["status"] for task in tasks]
    if all(status in ISSUE_CLOSED_STATUSES for status in statuses) and "done" in statuses:
        return "Done"
    if "blocked" in statuses:
        return "Blocked"
    if "in-progress" in statuses:
        return "In progress"
    if "review" in statuses:
        return "In review"
    return "Todo"


def project_task_status(task_status: str) -> str:
    return {
        "todo": "Todo",
        "in-progress": "In progress",
        "review": "In review",
        "blocked": "Blocked",
        "done": "Done",
        "cancelled": "Cancelled",
    }[task_status]


def milestone_issue_body(s: state_store.Store, milestone: dict) -> str:
    milestone_id = milestone["id"]
    tasks = milestone_rollup_tasks(s, milestone_id)
    status = issue_rollup_status(tasks)
    lines = [
        issue_marker(milestone_id),
        f"**SDLC milestone** `{milestone_id}` · status: **{status}**",
    ]
    if milestone.get("due_date"):
        lines.append(f"Due date: {milestone['due_date']}")
    lines.extend(["", "### Tasks"])
    if tasks:
        lines.extend(
            f"- `{task['id']}` {task['title']} — **{task['status']}**"
            for task in tasks
        )
    else:
        lines.append("- No tasks assigned.")
    lines.extend([
        "",
        "_Managed by `sdlc issues sync`; tracker changes are authoritative._",
    ])
    return "\n".join(lines)


def requirement_issue_body(
    s: state_store.Store, requirement: dict
) -> str:
    req_id = requirement["id"]
    tasks = requirement_rollup_tasks(s, req_id)
    status = issue_rollup_status(tasks)
    lines = [
        issue_marker(req_id),
        f"**SDLC requirement** `{req_id}` · priority: **{requirement['priority']}** "
        f"· lifecycle: **{requirement['status']}** · delivery: **{status}**",
        "",
    ]
    if requirement.get("acceptance"):
        lines.append("### Acceptance criteria")
        lines.extend(f"- [ ] {criterion}" for criterion in requirement["acceptance"])
        lines.append("")
    lines.append("### Tasks")
    if tasks:
        lines.extend(
            f"- `{task['id']}` {task['title']} — **{task['status']}**"
            for task in tasks
        )
    else:
        lines.append("- No tasks linked.")
    lines.extend([
        "",
        "_Managed by `sdlc issues sync`; tracker changes are authoritative._",
    ])
    return "\n".join(lines)


def _norm(text: str) -> str:
    return (text or "").replace("\r\n", "\n").strip()


def resolve_sync_repository(args) -> str:
    if args.repo:
        repository = args.repo
    else:
        try:
            repository = json.loads(seams.run_gh(["repo", "view", "--json", "nameWithOwner"])).get("nameWithOwner")
        except (AttributeError, TypeError, ValueError) as exc:
            raise SdlcError("Cannot determine the current GitHub repository for sync authorization.") from exc
    if not isinstance(repository, str) or not re.fullmatch(
        r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", repository
    ):
        raise SdlcError("GitHub repository must use OWNER/REPO format.")
    return repository
