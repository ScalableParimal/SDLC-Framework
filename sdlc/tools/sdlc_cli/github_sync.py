"""GitHub issue and Project synchronization."""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import re
import sys

from . import autonomy_policy, cli, github_project, issue_projection, seams, state_store, sync_state
from .core import PENDING_SYNC_FILENAME, REQ_PRIORITIES, SdlcError


def capture_github_sync_plan(args, repository: str, project: str, state: dict, grant: dict) -> dict:
    plan_args = argparse.Namespace(**vars(args))
    plan_args.repo = repository
    plan_args.project = project
    plan_args.dry_run = True
    plan_args.grant_id = None
    output = io.StringIO()
    read_fingerprints = []
    original_run_gh = seams.run_gh

    def fingerprinted_run_gh(command: list[str], stdin: str | None = None) -> str:
        result = original_run_gh(command, stdin)
        input_record = {
            "command": command,
            "stdin_sha256": hashlib.sha256((stdin or "").encode("utf-8")).hexdigest(),
            "result_sha256": hashlib.sha256(result.encode("utf-8")).hexdigest(),
        }
        read_fingerprints.append(autonomy_policy.autonomy_digest(input_record))
        return result

    seams.run_gh = fingerprinted_run_gh
    try:
        with contextlib.redirect_stdout(output):
            result = cmd_issues_sync(plan_args)
    finally:
        seams.run_gh = original_run_gh
    if result != 0 or not hasattr(plan_args, "_sync_plan"):
        raise SdlcError("Could not produce a complete read-only GitHub sync plan.")

    store = state_store.open_store(plan_args)
    tracker_fingerprint = autonomy_policy.autonomy_digest({
        "project": store.project,
        "requirements": store.requirements,
        "tasks": store.tasks,
        "milestones": store.milestones,
    })
    plan = {
        "repository": repository,
        "project": project,
        "authorization": grant["scope"]["authorization"],
        "policy_version": grant["policy_version"],
        "grant": grant["id"],
        "state_sha256": autonomy_policy.autonomy_digest(state),
        "tracker_sha256": tracker_fingerprint,
        "github_reads": read_fingerprints,
        **plan_args._sync_plan,
    }
    return {
        "sha256": autonomy_policy.autonomy_digest(plan),
        "actions": plan_args._sync_plan["actions"],
        "output": output.getvalue(),
        "counts": plan_args._sync_plan["counts"],
    }


def cmd_issues_sync_with_grant(args) -> int:
    store = state_store.open_store(args)
    target_value = args.project if args.project is not None else store.project.get("github_project")
    if target_value is None:
        raise SdlcError("A GitHub Project target is required for a standing sync grant.")
    project = github_project.parse_github_project_ref(target_value)
    repository = issue_projection.resolve_sync_repository(args)
    authorization = github_project.github_authorization_fingerprint()
    state, grant = sync_state.validate_github_sync_grant(
        store, args.grant_id, repository, project, authorization
    )
    state_sha256 = autonomy_policy.autonomy_digest(state)
    grant_sha256 = autonomy_policy.autonomy_digest(grant)
    first_plan = capture_github_sync_plan(args, repository, project, state, grant)
    print(first_plan["output"], end="")
    denials = sync_state.evaluate_github_sync_grant(first_plan["actions"], grant, project)
    if denials:
        if not args.dry_run:
            store.log(
                "autonomy-grant-use", grant_id=grant["id"], outcome="review-required",
                plan_sha256=first_plan["sha256"], operation_count=len(first_plan["actions"]),
            )
        raise SdlcError(
            f"GitHub sync grant {grant['id']} cannot apply this plan; per-run review is required: "
            + "; ".join(denials)
        )
    if args.dry_run:
        print(f"Grant {grant['id']} is in scope; dry-run only, no writes applied.")
        return 0

    fresh_repository = issue_projection.resolve_sync_repository(args)
    fresh_target = args.project if args.project is not None else state_store.open_store(args).project.get("github_project")
    if fresh_repository != repository or fresh_target is None or github_project.parse_github_project_ref(fresh_target) != project:
        raise SdlcError("GitHub sync target changed after preview; no grant-based writes were applied.")
    fresh_authorization = github_project.github_authorization_fingerprint()
    fresh_state, fresh_grant = sync_state.validate_github_sync_grant(
        state_store.open_store(args), args.grant_id, fresh_repository, project, fresh_authorization
    )
    if autonomy_policy.autonomy_digest(fresh_state) != state_sha256 or autonomy_policy.autonomy_digest(fresh_grant) != grant_sha256:
        raise SdlcError("GitHub sync grant changed after preview; no grant-based writes were applied.")
    second_plan = capture_github_sync_plan(args, repository, project, fresh_state, fresh_grant)
    if second_plan["sha256"] != first_plan["sha256"]:
        state_store.open_store(args).log(
            "autonomy-grant-use", grant_id=grant["id"], outcome="review-required",
            plan_sha256=first_plan["sha256"], operation_count=len(first_plan["actions"]),
        )
        raise SdlcError("GitHub sync plan changed after preview; per-run review is required.")

    def recheck_grant() -> None:
        current_repository = issue_projection.resolve_sync_repository(args)
        current_store = state_store.open_store(args)
        current_target = args.project if args.project is not None else current_store.project.get("github_project")
        if (
            current_repository != repository
            or current_target is None
            or github_project.parse_github_project_ref(current_target) != project
        ):
            raise SdlcError("GitHub sync target changed during application; stop and review the plan.")
        current_authorization = github_project.github_authorization_fingerprint()
        current_state, current_grant = sync_state.validate_github_sync_grant(
            current_store, args.grant_id, repository, project, current_authorization
        )
        if autonomy_policy.autonomy_digest(current_state) != state_sha256 or autonomy_policy.autonomy_digest(current_grant) != grant_sha256:
            raise SdlcError("GitHub sync grant changed during application; stop and review the plan.")

    apply_args = argparse.Namespace(**vars(args))
    apply_args.repo = repository
    apply_args.project = project
    apply_args.dry_run = False
    apply_args.grant_id = None
    apply_args._expected_sync_actions = first_plan["actions"]
    apply_args._sync_action_index = 0
    apply_args._grant_recheck = recheck_grant
    try:
        result = cmd_issues_sync(apply_args)
        if apply_args._sync_action_index != len(first_plan["actions"]):
            raise SdlcError("GitHub sync plan changed during application; stop and review the result.")
    except SdlcError:
        state_store.open_store(args).log(
            "autonomy-grant-use", grant_id=grant["id"], outcome="failed",
            plan_sha256=first_plan["sha256"], operation_count=apply_args._sync_action_index,
        )
        raise
    state_store.open_store(args).log(
        "autonomy-grant-use", grant_id=grant["id"], outcome="applied",
        plan_sha256=first_plan["sha256"], operation_count=len(first_plan["actions"]),
        counts=apply_args._sync_plan["counts"],
    )
    return result


def _cmd_issues_sync(args) -> int:
    s = state_store.open_store(args)
    try:
        qa_defects_by_task = {} if args.skip_qa else issue_projection.qa_defects_by_bug_task(s)
    except SdlcError as exc:
        raise SdlcError(f"Cannot prepare QA projection: {exc} Use --skip-qa to leave QA details untouched.") from exc
    project_ref = (
        args.project if args.project is not None else s.project.get("github_project")
    )
    if project_ref is not None:
        project_ref = github_project.parse_github_project_ref(project_ref)
        github_project.require_github_project_scope(project_ref)
        print(f"GitHub Project target {project_ref}: authorization scope verified.")
    repo = ["--repo", args.repo] if args.repo else []

    def list_issues() -> list[dict]:
        return json.loads(seams.run_gh([
            "issue", "list", *repo, "--label", issue_projection.ISSUE_LABEL, "--state", "all",
            "--limit", "1000", "--json", "id,number,parent,state,title,body,labels,milestone",
        ]) or "[]")

    listed = list_issues()
    by_number = {i["number"]: i for i in listed}
    by_marker = {}
    for i in listed:
        m = re.search(r"<!-- sdlc:(M\d+|REQ-\d+|T-\d+) -->", i.get("body") or "")
        if m:
            by_marker[m.group(1)] = i
    source_issue_by_task = {}
    imported_tasks = [task for task in s.tasks if task.get("source_issue")]
    if imported_tasks:
        target_repo = args.repo
        if target_repo is None:
            try:
                target_repo = json.loads(
                    seams.run_gh(["repo", "view", "--json", "nameWithOwner"])
                ).get("nameWithOwner")
            except (AttributeError, TypeError, ValueError) as exc:
                raise SdlcError("Cannot determine the current GitHub repository for imported issues.") from exc
        if not isinstance(target_repo, str) or not re.fullmatch(
            r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", target_repo
        ):
            raise SdlcError("GitHub repository must use OWNER/REPO format.")
        for task in imported_tasks:
            identity = task["source_issue"]
            match = issue_projection.GITHUB_ISSUE_IDENTITY.fullmatch(str(identity))
            if not match:
                raise SdlcError(f"{task['id']} has invalid source issue identity {identity!r}.")
            source_repo = f"{match['owner']}/{match['repo']}"
            if source_repo.casefold() != target_repo.casefold():
                continue
            number = int(match["number"])
            source_issue = by_number.get(number)
            if source_issue is None:
                try:
                    source_issue = json.loads(seams.run_gh([
                        "issue", "view", str(number), "--repo", target_repo,
                        "--json", "number,parent,state,title,body,labels,milestone",
                    ]))
                except (TypeError, ValueError) as exc:
                    raise SdlcError(
                        f"GitHub returned invalid metadata for imported source issue {identity}."
                    ) from exc
                if (
                    not isinstance(source_issue, dict)
                    or type(source_issue.get("number")) is not int
                    or source_issue["number"] != number
                ):
                    raise SdlcError(
                        f"GitHub returned mismatched metadata for imported source issue {identity}."
                    )
                source_issue.setdefault("labels", [])
                source_issue.setdefault("milestone", None)
                by_number[number] = source_issue
            source_issue_by_task[task["id"]] = source_issue

    dry = args.dry_run
    counts = {
        "created": 0, "updated": 0, "closed": 0, "reopened": 0,
        "unchanged": 0, "linked": 0, "unlinked": 0, "milestones_created": 0,
        "milestones_updated": 0, "labels_created": 0, "labels_added": 0,
        "labels_removed": 0, "project_fields_created": 0,
        "project_options_added": 0, "project_items_added": 0,
        "project_fields_set": 0, "project_fields_cleared": 0,
    }
    actions = []
    args._sync_actions = actions
    action_outcomes = []
    args._sync_action_outcomes = action_outcomes

    def act(message: str, *, postcondition: dict | None = None) -> int:
        actions.append(message)
        args._sync_actions = actions
        action_outcomes.append(sync_state.sync_action_outcome(message, postcondition))
        action_index = len(action_outcomes) - 1
        expected = getattr(args, "_expected_sync_actions", None)
        if expected is not None:
            index = args._sync_action_index
            if (
                index >= len(expected)
                or sync_state.normalize_sync_action(message) != sync_state.normalize_sync_action(expected[index])
            ):
                action_outcomes[action_index]["outcome"] = "failed"
                raise SdlcError(
                    "GitHub sync plan changed during application; stop and review before continuing."
                )
            try:
                args._grant_recheck()
            except SdlcError:
                action_outcomes[action_index]["outcome"] = "failed"
                raise
            args._sync_action_index = index + 1
        print(("[dry-run] " if dry else "") + message)
        return action_index

    def mark_applied(action_indexes: list[int]) -> None:
        sync_state.mark_sync_actions_applied(action_outcomes, action_indexes)

    parents = issue_projection.issue_parent_map(s)
    github_milestones = []
    if s.milestones:
        endpoint = (
            f"repos/{args.repo}/milestones"
            if args.repo
            else "repos/{owner}/{repo}/milestones"
        )
        github_milestones = json.loads(seams.run_gh([
            "api", f"{endpoint}?state=all&per_page=100", "--paginate",
        ]) or "[]")
        milestones_by_marker = {}
        for github_milestone in github_milestones:
            marker = re.search(
                r"<!-- sdlc:(M\d+) -->", github_milestone.get("description") or ""
            )
            if marker:
                milestones_by_marker[marker.group(1)] = github_milestone

        for milestone in s.milestones:
            milestone_id = milestone["id"]
            desired_title = milestone["title"]
            desired_description = issue_projection._milestone_description(milestone_id)
            desired_due = (
                f"{milestone['due_date']}T00:00:00Z"
                if milestone.get("due_date") else None
            )
            existing = milestones_by_marker.get(milestone_id)
            if not existing:
                due_text = f", due {milestone['due_date']}" if desired_due else ""
                action_index = act(
                    f"create GitHub milestone {milestone_id}: {desired_title}{due_text}",
                    postcondition={
                        "kind": "milestone",
                        "repository": args._sync_repository,
                        "marker": milestone_id,
                        "title_sha256": hashlib.sha256(
                            desired_title.encode("utf-8")
                        ).hexdigest(),
                        "description_sha256": hashlib.sha256(
                            desired_description.encode("utf-8")
                        ).hexdigest(),
                        "due_on": desired_due,
                    },
                )
                counts["milestones_created"] += 1
                if not dry:
                    command = [
                        "api", endpoint, "--method", "POST",
                        "-f", f"title={desired_title}",
                        "-f", f"description={desired_description}",
                    ]
                    if desired_due:
                        command.extend(["-f", f"due_on={desired_due}"])
                    seams.run_gh(command)
                    mark_applied([action_index])
                continue

            changes = (
                existing.get("title") != desired_title
                or (existing.get("description") or "") != desired_description
                or existing.get("due_on") != desired_due
            )
            if changes:
                action_index = act(
                    f"update GitHub milestone {milestone_id}: {desired_title}",
                    postcondition={
                        "kind": "milestone",
                        "repository": args._sync_repository,
                        "marker": milestone_id,
                        "title_sha256": hashlib.sha256(
                            desired_title.encode("utf-8")
                        ).hexdigest(),
                        "description_sha256": hashlib.sha256(
                            desired_description.encode("utf-8")
                        ).hexdigest(),
                        "due_on": desired_due,
                    },
                )
                counts["milestones_updated"] += 1
                if not dry:
                    command = [
                        "api", f"{endpoint}/{existing['number']}", "--method", "PATCH",
                        "-f", f"title={desired_title}",
                        "-f", f"description={desired_description}",
                        "-F", f"due_on={desired_due if desired_due else 'null'}",
                    ]
                    seams.run_gh(command)
                    mark_applied([action_index])

    milestone_by_id = {milestone["id"]: milestone for milestone in s.milestones}

    def milestone_title(milestone_id: str | None) -> str | None:
        milestone = milestone_by_id.get(milestone_id) if milestone_id else None
        return milestone["title"] if milestone else None

    records = []
    records.extend(
        {
            "id": milestone["id"],
            "title": issue_projection.issue_title(milestone["id"], milestone["title"]),
            "body": issue_projection.milestone_issue_body(s, milestone),
            "task": None,
            "tracker_record": milestone,
            "closed": issue_projection.issue_rollup_status(
                issue_projection.milestone_rollup_tasks(s, milestone["id"])
            ) == "Done",
            "labels": [issue_projection.ISSUE_LABEL, issue_projection.issue_type_label("epic")],
            "milestone": None,
        }
        for milestone in s.milestones
    )
    records.extend(
        {
            "id": requirement["id"],
            "title": issue_projection.issue_title(requirement["id"], requirement["title"]),
            "body": issue_projection.requirement_issue_body(s, requirement),
            "task": None,
            "tracker_record": requirement,
            "closed": issue_projection.issue_rollup_status(
                issue_projection.requirement_rollup_tasks(s, requirement["id"])
            ) == "Done",
            "labels": [
                issue_projection.ISSUE_LABEL,
                issue_projection.issue_type_label("feature"),
                issue_projection.issue_priority_label(s, [requirement["id"]]),
            ],
            "milestone": milestone_title(parents.get(requirement["id"])),
        }
        for requirement in s.requirements
        if requirement["status"] != "removed"
    )
    records.extend(
        {
            "id": task["id"],
            "title": issue_projection.issue_title(task["id"], task["title"]),
            "body": issue_projection.issue_body(s, task),
            "task": task,
            "tracker_record": task,
            "closed": task["status"] in issue_projection.ISSUE_CLOSED_STATUSES,
            "labels": [
                issue_projection.ISSUE_LABEL,
                issue_projection.issue_type_label(task["type"], task=True),
                issue_projection.issue_priority_label(s, task["requirements"]),
            ],
            "milestone": milestone_title(task.get("milestone")),
        }
        for task in s.tasks
    )
    for record in records:
        record["labels"] = [label for label in record["labels"] if label]
        task = record["task"]
        if task:
            priority_label = issue_projection.issue_priority_label(s, task["requirements"])
            record["project_values"] = {
                "Status": issue_projection.project_task_status(task["status"]),
                "Type": issue_projection.issue_type_label(task["type"], task=True).split(":", 1)[1],
                "Priority": priority_label.split(":", 1)[1] if priority_label else None,
                "Milestone": task.get("milestone"),
                "Estimate": task.get("estimate") or None,
                "Requirement": ", ".join(task["requirements"]) or None,
            }
            if defect := qa_defects_by_task.get(task["id"]):
                record["qa_defect"] = defect
                record["project_values"].update(issue_projection.project_defect_values(defect))
        elif record["id"] in milestone_by_id:
            record["project_values"] = {
                "Status": issue_projection.issue_rollup_status(
                    issue_projection.milestone_rollup_tasks(s, record["id"])
                ),
                "Type": "epic",
                "Priority": None,
                "Milestone": record["id"],
                "Estimate": None,
                "Requirement": None,
            }
        else:
            requirement = next(
                item for item in s.requirements if item["id"] == record["id"]
            )
            record["project_values"] = {
                "Status": issue_projection.issue_rollup_status(
                    issue_projection.requirement_rollup_tasks(s, record["id"])
                ),
                "Type": "feature",
                "Priority": requirement["priority"],
                "Milestone": parents.get(record["id"]),
                "Estimate": None,
                "Requirement": record["id"],
            }

    required_labels = sorted({label for record in records for label in record["labels"]})
    existing_labels = {
        item["name"] for item in json.loads(seams.run_gh([
            "label", "list", *repo, "--limit", "1000", "--json", "name",
        ]) or "[]")
    }
    label_descriptions = {
        issue_projection.ISSUE_LABEL: ("5319E7", "Tracked by the Agentic SDLC framework"),
    }
    label_descriptions.update(
        (f"type:{issue_type}", ("C5DEF5", f"SDLC issue type: {issue_type}"))
        for issue_type in issue_projection.ISSUE_TYPES
    )
    label_descriptions.update(
        (f"priority:{priority}", ("0E8A16", f"SDLC requirement priority: {priority}"))
        for priority in REQ_PRIORITIES
    )
    for label in required_labels:
        if label in existing_labels:
            continue
        color, description = label_descriptions[label]
        action_index = act(
            f"create label {label}",
            postcondition={
                "kind": "label",
                "repository": args._sync_repository,
                "name_sha256": hashlib.sha256(label.encode("utf-8")).hexdigest(),
            },
        )
        counts["labels_created"] += 1
        if not dry:
            seams.run_gh([
                "label", "create", label, *repo, "--color", color,
                "--description", description,
            ])
            mark_applied([action_index])

    for record in records:
        tracker_record = record["tracker_record"]
        issue = (
            by_number.get(tracker_record.get("issue"))
            or by_marker.get(record["id"])
            or source_issue_by_task.get(record["id"])
        )
        if issue and tracker_record.get("issue") != issue["number"] and not dry:
            tracker_record["issue"] = issue["number"]
        record["issue"] = issue
        record["body"] = issue_projection.project_defect_issue_body(record, issue, act)
        qa_action_index = record.pop("qa_issue_body_action_index", None)
        title, body = record["title"], record["body"]

        if not issue:
            labels_text = ", ".join(record["labels"])
            milestone_text = (
                f", milestone {record['milestone']}" if record["milestone"] else ""
            )
            action_index = act(
                f"create issue for {record['id']}: {title} "
                f"(labels: {labels_text}{milestone_text})",
                postcondition={
                    "kind": "issue-create",
                    "entity_id": record["id"],
                    "title_sha256": hashlib.sha256(title.encode("utf-8")).hexdigest(),
                    "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                    "labels": sorted(record["labels"]),
                    "milestone_title_sha256": (
                        hashlib.sha256(record["milestone"].encode("utf-8")).hexdigest()
                        if record["milestone"] else None
                    ),
                },
            )
            counts["created"] += 1
            if dry:
                if record["closed"]:
                    act(f"close new issue for {record['id']} (complete or cancelled)")
                    counts["closed"] += 1
                continue
            label_args = [arg for label in record["labels"] for arg in ("--label", label)]
            milestone_args = (
                ["--milestone", record["milestone"]] if record["milestone"] else []
            )
            url = seams.run_gh(
                [
                    "issue", "create", *repo, "--title", title, "--body-file", "-",
                    *label_args, *milestone_args,
                ],
                stdin=body,
            )
            number = int(url.strip().rstrip("/").rsplit("/", 1)[-1])
            applied_indexes = [action_index]
            if isinstance(qa_action_index, int):
                applied_indexes.append(qa_action_index)
            mark_applied(applied_indexes)
            tracker_record["issue"] = number
            issue = {
                "number": number, "state": "OPEN", "title": title, "body": body,
                "labels": [{"name": label} for label in record["labels"]],
                "milestone": {"title": record["milestone"]} if record["milestone"] else None,
            }
            record["issue"] = issue

        number = str(issue["number"])
        changed_fields = []
        if issue["title"] != title:
            changed_fields.append("issue:title")
        if issue_projection._norm(issue.get("body")) != issue_projection._norm(body):
            changed_fields.append("issue:body")
        content_changed = bool(changed_fields)
        edit_action_indexes = []
        if content_changed:
            postcondition_fields = {}
            if "issue:title" in changed_fields:
                postcondition_fields["title_sha256"] = hashlib.sha256(
                    title.encode("utf-8")
                ).hexdigest()
            if "issue:body" in changed_fields:
                postcondition_fields["body_sha256"] = hashlib.sha256(
                    body.encode("utf-8")
                ).hexdigest()
            edit_action_indexes.append(act(
                f"update #{number} ({record['id']}): {', '.join(changed_fields)}",
                postcondition={
                    "kind": "issue-fields",
                    "number": int(number),
                    "fields": postcondition_fields,
                },
            ))
            counts["updated"] += 1

        current_labels = issue_projection._label_names(issue)
        desired_labels = set(record["labels"])
        labels_to_add = sorted(desired_labels - current_labels)
        labels_to_remove = sorted(
            label for label in current_labels
            if issue_projection._managed_issue_label(label) and label not in desired_labels
        )
        for label in labels_to_add:
            edit_action_indexes.append(act(
                f"add label {label} to #{number} ({record['id']})",
                postcondition={
                    "kind": "issue-label",
                    "number": int(number),
                    "name_sha256": hashlib.sha256(label.encode("utf-8")).hexdigest(),
                    "present": True,
                },
            ))
            counts["labels_added"] += 1
        for label in labels_to_remove:
            edit_action_indexes.append(act(
                f"remove label {label} from #{number} ({record['id']})",
                postcondition={
                    "kind": "issue-label",
                    "number": int(number),
                    "name_sha256": hashlib.sha256(label.encode("utf-8")).hexdigest(),
                    "present": False,
                },
            ))
            counts["labels_removed"] += 1

        current_milestone = issue.get("milestone")
        current_milestone_title = (
            current_milestone.get("title")
            if isinstance(current_milestone, dict) else None
        )
        milestone_changed = current_milestone_title != record["milestone"]
        if milestone_changed:
            if record["milestone"]:
                edit_action_indexes.append(act(
                    f"assign {record['id']} to GitHub milestone {record['milestone']}",
                    postcondition={
                        "kind": "issue-milestone",
                        "number": int(number),
                        "title_sha256": hashlib.sha256(
                            record["milestone"].encode("utf-8")
                        ).hexdigest(),
                    },
                ))
            else:
                edit_action_indexes.append(act(
                    f"remove milestone from #{number} ({record['id']})",
                    postcondition={
                        "kind": "issue-milestone",
                        "number": int(number),
                        "title_sha256": None,
                    },
                ))

        edit_args = ["issue", "edit", number, *repo]
        if content_changed:
            edit_args.extend(["--title", title, "--body-file", "-"])
        for label in labels_to_add:
            edit_args.extend(["--add-label", label])
        for label in labels_to_remove:
            edit_args.extend(["--remove-label", label])
        if milestone_changed:
            if record["milestone"]:
                edit_args.extend(["--milestone", record["milestone"]])
            else:
                edit_args.append("--remove-milestone")
        if (content_changed or labels_to_add or labels_to_remove or milestone_changed) and not dry:
            seams.run_gh(edit_args, stdin=body if content_changed else None)
            if isinstance(qa_action_index, int):
                edit_action_indexes.append(qa_action_index)
            mark_applied(edit_action_indexes)

        changed = content_changed or bool(labels_to_add or labels_to_remove) or milestone_changed
        is_closed = issue["state"].upper() == "CLOSED"
        if record["closed"] and not is_closed:
            action_index = act(
                f"close #{number} ({record['id']} is complete or cancelled)",
                postcondition={
                    "kind": "issue-state",
                    "number": int(number),
                    "state": "CLOSED",
                },
            )
            counts["closed"] += 1
            changed = True
            if not dry:
                seams.run_gh(["issue", "close", number, *repo,
                        "--comment", f"Closed by `sdlc issues sync`: {record['id']} is closed in the tracker."])
                mark_applied([action_index])
        elif not record["closed"] and is_closed:
            action_index = act(
                f"reopen #{number}: {record['id']} is active in the tracker",
                postcondition={
                    "kind": "issue-state",
                    "number": int(number),
                    "state": "OPEN",
                },
            )
            counts["reopened"] += 1
            changed = True
            if not dry:
                seams.run_gh(["issue", "reopen", number, *repo])
                mark_applied([action_index])
        if not changed:
            counts["unchanged"] += 1

    if not dry and counts["created"]:
        refreshed = list_issues()
        by_marker = {}
        for issue in refreshed:
            marker = re.search(r"<!-- sdlc:(M\d+|REQ-\d+|T-\d+) -->", issue.get("body") or "")
            if marker:
                by_marker[marker.group(1)] = issue
        for record in records:
            record["issue"] = by_marker.get(record["id"], record["issue"])

    record_by_id = {record["id"]: record for record in records}
    for record in records:
        child = record.get("issue")
        desired_parent_id = parents.get(record["id"])
        parent_record = record_by_id.get(desired_parent_id) if desired_parent_id else None
        parent = parent_record.get("issue") if parent_record else None
        actual_parent = child.get("parent") if child else None
        actual_parent_id = actual_parent.get("id") if isinstance(actual_parent, dict) else None

        if desired_parent_id:
            if dry:
                if child and parent and actual_parent_id == parent.get("id"):
                    continue
                child_ref = f"#{child['number']}" if child else record["id"]
                parent_ref = f"#{parent['number']}" if parent else desired_parent_id
                action = "move" if actual_parent_id else "link"
                act(
                    f"{action} {child_ref} under {parent_ref}",
                    postcondition={
                        "kind": "issue-parent",
                        "number": child["number"] if child else None,
                        "parent_id": parent.get("id") if parent else None,
                    },
                )
                counts["linked"] += 1
                continue
            if not child or not parent:
                raise SdlcError(
                    f"Cannot link {record['id']} under {desired_parent_id}: "
                    "the GitHub issue could not be resolved."
                )
            parent_id = parent.get("id")
            child_id = child.get("id")
            if not parent_id or not child_id:
                raise SdlcError(f"GitHub did not return issue IDs for {record['id']} or {desired_parent_id}.")
            if actual_parent_id == parent_id:
                continue
            action = "move" if actual_parent_id else "link"
            action_index = act(
                f"{action} #{child['number']} ({record['id']}) under #{parent['number']} ({desired_parent_id})",
                postcondition={
                    "kind": "issue-parent",
                    "number": child["number"],
                    "parent_id": parent_id,
                },
            )
            query = """
                mutation($parentId: ID!, $subIssueId: ID!, $replaceParent: Boolean!) {
                  addSubIssue(input: {
                    issueId: $parentId,
                    subIssueId: $subIssueId,
                    replaceParent: $replaceParent
                  }) {
                    issue { id }
                    subIssue { id }
                  }
                }
            """
            seams.run_gh([
                "api", "graphql", "-f", f"query={query}",
                "-F", f"parentId={parent_id}", "-F", f"subIssueId={child_id}",
                "-F", f"replaceParent={'true' if actual_parent_id else 'false'}",
            ])
            mark_applied([action_index])
            counts["linked"] += 1
        elif actual_parent_id:
            if dry:
                act(
                    f"remove parent from #{child['number']} ({record['id']})",
                    postcondition={
                        "kind": "issue-parent",
                        "number": child["number"],
                        "parent_id": None,
                    },
                )
                counts["unlinked"] += 1
                continue
            parent_id = actual_parent.get("id")
            child_id = child.get("id")
            if not parent_id or not child_id:
                raise SdlcError(f"GitHub did not return parent/child IDs for {record['id']}.")
            action_index = act(
                f"remove parent from #{child['number']} ({record['id']})",
                postcondition={
                    "kind": "issue-parent",
                    "number": child["number"],
                    "parent_id": None,
                },
            )
            query = """
                mutation($parentId: ID!, $subIssueId: ID!) {
                  removeSubIssue(input: {issueId: $parentId, subIssueId: $subIssueId}) {
                    issue { id }
                    subIssue { id }
                  }
                }
            """
            seams.run_gh([
                "api", "graphql", "-f", f"query={query}",
                "-F", f"parentId={parent_id}", "-F", f"subIssueId={child_id}",
            ])
            mark_applied([action_index])
            counts["unlinked"] += 1

    if project_ref is not None:
        github_project.sync_github_project(project_ref, records, dry, counts, act, mark_applied)

    record_snapshot = []
    for record in records:
        issue = record.get("issue")
        record_snapshot.append({
            "id": record["id"],
            "title": record["title"],
            "body_sha256": hashlib.sha256(record["body"].encode("utf-8")).hexdigest(),
            "labels": record["labels"],
            "milestone": record["milestone"],
            "closed": record["closed"],
            "project_values": record["project_values"],
            "issue": None if issue is None else {
                "id": issue.get("id"),
                "number": issue.get("number"),
                "state": issue.get("state"),
                "title": issue.get("title"),
                "body_sha256": hashlib.sha256((issue.get("body") or "").encode("utf-8")).hexdigest(),
                "labels": sorted(issue_projection._label_names(issue)),
                "milestone": (issue.get("milestone") or {}).get("title"),
                "parent_id": (issue.get("parent") or {}).get("id"),
            },
        })
    args._sync_plan = {
        "actions": actions,
        "records_sha256": autonomy_policy.autonomy_digest({"records": record_snapshot}),
        "counts": dict(counts),
    }

    if not dry:
        s.save_all()
        action_ids = sync_state.sync_action_ids(actions)
        repository = getattr(args, "_sync_repository", args.repo or "")
        project = getattr(args, "_sync_project", project_ref or "")
        sync_sha256 = sync_state.pending_sync_fingerprint(
            repository, project, action_ids, args._sync_plan["records_sha256"],
            getattr(args, "checkpoint", "manual"),
        )
        s.log(
            "issues-sync",
            repo=repository,
            project=project,
            checkpoint=getattr(args, "checkpoint", "manual"),
            action_ids=action_ids,
            records_sha256=args._sync_plan["records_sha256"],
            sync_sha256=sync_sha256,
            **counts,
        )
    print(("Dry run: " if dry else "Synced: ") + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


def cmd_issues_sync(args) -> int:
    if args.grant_id:
        return cmd_issues_sync_with_grant(args)
    s = state_store.open_store(args)
    target_value = args.project if args.project is not None else s.project.get("github_project")
    project = github_project.parse_github_project_ref(target_value) if target_value is not None else ""
    if project:
        github_project.require_github_project_scope(project)
    repository = args.repo or issue_projection.resolve_sync_repository(args)
    args._sync_repository = repository
    args._sync_project = project
    args._sync_actions = []
    try:
        result = _cmd_issues_sync(args)
    except SdlcError:
        if not args.dry_run and args._sync_actions:
            action_ids = sync_state.sync_action_ids(args._sync_actions)
            entry = sync_state.record_pending_sync(
                s,
                repository=repository,
                project=project,
                checkpoint=getattr(args, "checkpoint", None) or "manual",
                decision="failed",
                action_ids=action_ids,
                records_sha256=None,
                action_outcomes=getattr(args, "_sync_action_outcomes", []),
            )
            if entry is not None:
                print(
                    f"Failed sync actions recorded as pending in "
                    f".sdlc/{PENDING_SYNC_FILENAME} ({entry['id']}).",
                    file=sys.stderr,
                )
        raise

    sync_plan = args._sync_plan
    action_ids = sync_state.sync_action_ids(sync_plan["actions"])
    preview_sha256 = sync_state.pending_sync_fingerprint(
        repository, project, action_ids, sync_plan["records_sha256"],
        getattr(args, "checkpoint", "manual"),
    )
    if args.dry_run:
        print(f"Sync preview fingerprint: {preview_sha256}")
        print(f"Sync records fingerprint: {sync_plan['records_sha256']}")
        for action in sorted(set(sync_plan["actions"])):
            action_id = autonomy_policy.autonomy_digest({"action": sync_state.normalize_sync_action(action)})
            print(f"Pending action ID: {action_id} | {sync_state.normalize_sync_action(action)}")
        return result

    return result


def run_sync_checkpoint_preview(s: state_store.Store, checkpoint: str) -> None:
    records = [*s.milestones, *s.requirements, *s.tasks]
    has_issue_mappings = any(
        type(record.get("issue")) is int and record["issue"] > 0
        for record in records
    )
    if not s.project.get("github_project") and not has_issue_mappings:
        return

    args = cli.build_parser().parse_args([
        "--root", str(s.root), "issues", "sync", "--dry-run",
        "--checkpoint", checkpoint,
    ])
    if not args.dry_run or args.checkpoint != checkpoint or args.grant_id is not None:
        raise SdlcError(f"Could not prepare a read-only {checkpoint} sync checkpoint preview.")
    if cmd_issues_sync(args) != 0:
        raise SdlcError(f"The {checkpoint} sync checkpoint preview did not complete successfully.")
