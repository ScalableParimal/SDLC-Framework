"""Sync grants, sync action outcomes and the pending-sync register."""
from __future__ import annotations

import argparse
import hashlib
import json
import re

from . import autonomy_policy, github_project, issue_projection, seams, state_store
from .core import (
    GITHUB_PROJECT_REF, PENDING_SYNC_FILENAME, PENDING_SYNC_VERSION, QA_PROJECT_FIELD_OPTIONS,
    SdlcError,
)


def validate_github_sync_grant(
    s: state_store.Store, grant_id: str, repository: str, project: str, authorization: str
) -> tuple[dict, dict]:
    state = autonomy_policy.load_autonomy(s)
    if state["profile"] == "assisted":
        raise SdlcError("GitHub sync grants require the Balanced or Autonomous profile.")
    grant = next(
        (item for item in state["grants"] if item["id"] == grant_id and item["kind"] == "github-sync"),
        None,
    )
    if grant is None:
        raise SdlcError(f"No GitHub sync grant {grant_id!r} exists.")
    disposition = autonomy_policy.autonomy_grant_status(grant, autonomy_policy.autonomy_utc(seams.now()))
    if disposition != "recorded":
        raise SdlcError(f"GitHub sync grant {grant_id} is {disposition}; per-run review is required.")
    scope = grant["scope"]
    if scope["repository"].casefold() != repository.casefold():
        raise SdlcError("GitHub sync grant repository does not match the requested target.")
    if scope["project"].casefold() != project.casefold():
        raise SdlcError("GitHub sync grant Project does not match the requested target.")
    if scope["authorization"] != authorization:
        raise SdlcError("GitHub identity or authorization scopes changed; the sync grant is stale.")
    return state, grant


def evaluate_github_sync_grant(actions: list[str], grant: dict, project: str) -> list[str]:
    scope = grant["scope"]
    allowed_fields = set(scope["fields"])
    created_issues = set()
    denials = []
    for action in actions:
        match = re.match(r"^create issue for ([A-Za-z0-9][A-Za-z0-9-]*):", action)
        if match:
            issue_id = match.group(1)
            if not scope["create_issues"]:
                denials.append(f"issue creation for {issue_id} is not granted")
            else:
                created_issues.add(issue_id)
            continue

        match = re.fullmatch(
            r"add planned issue ([A-Za-z0-9][A-Za-z0-9-]*) to GitHub Project ([A-Za-z0-9-]+/[1-9]\d*)",
            action,
        )
        if match:
            issue_id, target = match.groups()
            if issue_id not in created_issues or target.casefold() != project.casefold():
                denials.append(f"Project membership change for {issue_id} is outside managed issue creation")
            continue

        match = re.fullmatch(
            r"set planned issue ([A-Za-z0-9][A-Za-z0-9-]*) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)=.*",
            action,
        )
        if match:
            issue_id, field = match.groups()
            if field in QA_PROJECT_FIELD_OPTIONS:
                denials.append(f"QA Project field {field!r} requires per-run review")
            elif issue_id not in created_issues or f"project:{field}" not in allowed_fields:
                denials.append(f"Project field {field!r} for {issue_id} is not granted")
            continue

        match = re.fullmatch(
            r"update #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\): (issue:title|issue:body)(?:, (issue:title|issue:body))*",
            action,
        )
        if match:
            issue_id = match.group(1)
            fields = set(re.findall(r"issue:(?:title|body)", action.split("): ", 1)[1]))
            denied_fields = sorted(field for field in fields if field not in allowed_fields)
            if denied_fields:
                denials.append(f"Issue fields for {issue_id} are not granted: {', '.join(denied_fields)}")
            continue

        match = re.fullmatch(
            r"(?:set #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\)|"
            r"clear #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\)) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)(?:=.*)?",
            action,
        )
        if match:
            issue_id = match.group(1) or match.group(2)
            field = match.group(3)
            if field in QA_PROJECT_FIELD_OPTIONS:
                denials.append(f"QA Project field {field!r} requires per-run review")
            elif f"project:{field}" not in allowed_fields:
                denials.append(f"Project field {field!r} for {issue_id} is not granted")
            continue

        if action.startswith("remove parent from "):
            denials.append(f"unlink requires per-run review: {action}")
        elif action.startswith(("link ", "move ")):
            denials.append(f"parent-link change requires per-run review: {action}")
        else:
            denials.append(f"operation requires per-run review: {action}")
    return list(dict.fromkeys(denials))


def normalize_sync_action(action: str) -> str:
    patterns = (
        (r"^create issue for ([A-Za-z0-9][A-Za-z0-9-]*):", r"create-issue:\1"),
        (
            r"^add planned issue ([A-Za-z0-9][A-Za-z0-9-]*) to GitHub Project (.+)$",
            r"project-item-add:\1:\2",
        ),
        (
            r"^add #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\) to GitHub Project (.+)$",
            r"project-item-add:\1:\2",
        ),
        (
            r"^set planned issue ([A-Za-z0-9][A-Za-z0-9-]*) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)=(.*)$",
            r"project-field-set:\1:\2=\3",
        ),
        (
            r"^set #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)=(.*)$",
            r"project-field-set:\1:\2=\3",
        ),
        (
            r"^clear #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)$",
            r"project-field-clear:\1:\2",
        ),
    )
    for pattern, replacement in patterns:
        normalized, count = re.subn(pattern, replacement, action)
        if count:
            return normalized
    update = re.fullmatch(
        r"update #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\): (issue:title|issue:body)(?:, (issue:title|issue:body))*",
        action,
    )
    if update:
        fields = ",".join(sorted(set(re.findall(r"issue:(?:title|body)", action))))
        return f"issue-update:{update.group(1)}:{fields}"
    return action


def sync_action_ids(actions: list[str]) -> list[str]:
    return sorted({
        autonomy_policy.autonomy_digest({"action": normalize_sync_action(action)})
        for action in actions
    })


def sync_action_outcome(action: str, postcondition: dict | None = None) -> dict:
    normalized = normalize_sync_action(action)
    return {
        "action_id": autonomy_policy.autonomy_digest({"action": normalized}),
        "outcome": "unknown",
        "postcondition": postcondition,
    }


def valid_sync_postcondition(value: object) -> bool:
    if value is None:
        return True
    if not isinstance(value, dict) or not isinstance(value.get("kind"), str):
        return False
    kind = value["kind"]

    def digest(item: object) -> bool:
        return isinstance(item, str) and bool(re.fullmatch(r"[0-9a-f]{64}", item))
    if kind == "issue-fields":
        fields = value.get("fields")
        return (
            set(value) == {"kind", "number", "fields"}
            and type(value.get("number")) is int and value["number"] > 0
            and isinstance(fields, dict) and bool(fields)
            and all(name in ("title_sha256", "body_sha256") and digest(item)
                    for name, item in fields.items())
        )
    if kind == "issue-label":
        return (
            set(value) == {"kind", "number", "name_sha256", "present"}
            and type(value.get("number")) is int and value["number"] > 0
            and digest(value.get("name_sha256"))
            and type(value.get("present")) is bool
        )
    if kind == "issue-milestone":
        return (
            set(value) == {"kind", "number", "title_sha256"}
            and type(value.get("number")) is int and value["number"] > 0
            and (value["title_sha256"] is None or digest(value["title_sha256"]))
        )
    if kind == "issue-state":
        return (
            set(value) == {"kind", "number", "state"}
            and type(value.get("number")) is int and value["number"] > 0
            and value.get("state") in ("OPEN", "CLOSED")
        )
    if kind == "issue-parent":
        return (
            set(value) == {"kind", "number", "parent_id"}
            and (value.get("number") is None or (
                type(value.get("number")) is int and value["number"] > 0
            ))
            and (value.get("parent_id") is None or isinstance(value.get("parent_id"), str))
        )
    if kind == "project-field":
        return (
            set(value) == {
                "kind", "project", "issue_number", "field", "value_type", "value_sha256",
            }
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and type(value.get("issue_number")) is int and value["issue_number"] > 0
            and isinstance(value.get("field"), str) and bool(value["field"])
            and value.get("value_type") in ("SINGLE_SELECT", "TEXT")
            and (value["value_sha256"] is None or digest(value["value_sha256"]))
        )
    if kind == "project-item":
        return (
            set(value) == {"kind", "project", "issue_number"}
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and type(value.get("issue_number")) is int and value["issue_number"] > 0
        )
    if kind == "project-field-schema":
        return (
            set(value) == {"kind", "project", "name", "type", "options"}
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and isinstance(value.get("name"), str) and bool(value["name"])
            and isinstance(value.get("type"), str)
            and isinstance(value.get("options"), list)
            and all(isinstance(item, str) for item in value["options"])
        )
    if kind == "project-field-options":
        return (
            set(value) == {"kind", "project", "name", "options"}
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and isinstance(value.get("name"), str) and bool(value["name"])
            and isinstance(value.get("options"), list)
            and all(isinstance(item, str) for item in value["options"])
        )
    if kind == "milestone":
        return (
            set(value) == {
                "kind", "repository", "marker", "title_sha256",
                "description_sha256", "due_on",
            }
            and isinstance(value.get("repository"), str)
            and bool(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", value["repository"]))
            and isinstance(value.get("marker"), str)
            and bool(re.fullmatch(r"M\d+", value["marker"]))
            and digest(value.get("title_sha256"))
            and digest(value.get("description_sha256"))
            and (value.get("due_on") is None or isinstance(value.get("due_on"), str))
        )
    if kind == "label":
        return (
            set(value) == {"kind", "repository", "name_sha256"}
            and isinstance(value.get("repository"), str)
            and bool(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", value["repository"]))
            and digest(value.get("name_sha256"))
        )
    if kind == "issue-create":
        return (
            set(value) == {
                "kind", "entity_id", "title_sha256", "body_sha256", "labels",
                "milestone_title_sha256",
            }
            and isinstance(value.get("entity_id"), str)
            and bool(re.fullmatch(r"(?:M\d+|REQ-\d+|T-\d+)", value["entity_id"]))
            and digest(value.get("title_sha256"))
            and digest(value.get("body_sha256"))
            and isinstance(value.get("labels"), list)
            and all(isinstance(item, str) for item in value["labels"])
            and (
                value["milestone_title_sha256"] is None
                or digest(value["milestone_title_sha256"])
            )
        )
    return False


def valid_sync_action_outcome(value: object, action_ids: set[str]) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "action_id", "outcome", "postcondition",
    }:
        return False
    action_id = value.get("action_id")
    return (
        isinstance(action_id, str)
        and action_id in action_ids
        and value.get("outcome") in ("applied", "failed", "unknown")
        and valid_sync_postcondition(value.get("postcondition"))
    )


def mark_sync_actions_applied(action_outcomes: list[dict], action_indexes: list[int]) -> None:
    for action_index in action_indexes:
        if not 0 <= action_index < len(action_outcomes):
            continue
        action_outcome = action_outcomes[action_index]
        if action_outcome["outcome"] == "unknown":
            action_outcome["outcome"] = "applied"


def pending_sync_fingerprint(
    repository: str,
    project: str,
    action_ids: list[str],
    records_sha256: str | None,
    checkpoint: str = "manual",
) -> str:
    return autonomy_policy.autonomy_digest({
        "repository": repository.casefold(),
        "project": project.casefold(),
        "checkpoint": checkpoint,
        "action_ids": sorted(set(action_ids)),
        "records_sha256": records_sha256,
    })


def load_pending_sync_state(s: state_store.Store) -> dict:
    path = s.dir / PENDING_SYNC_FILENAME
    if not path.exists():
        return {"version": PENDING_SYNC_VERSION, "entries": []}
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {PENDING_SYNC_FILENAME}: {exc}") from exc
    if (
        not isinstance(state, dict)
        or set(state) != {"version", "entries"}
        or type(state.get("version")) is not int
        or state["version"] != PENDING_SYNC_VERSION
        or not isinstance(state.get("entries"), list)
    ):
        raise SdlcError(
            f"{PENDING_SYNC_FILENAME} must contain version {PENDING_SYNC_VERSION} and an entries list."
        )
    required = {
        "id", "repository", "project", "checkpoint", "decision", "preview_sha256",
        "records_sha256", "action_ids", "resolved_action_ids", "status", "created_at",
        "resolved_at", "last_sync_sha256",
    }
    ids = set()
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    for entry in state["entries"]:
        if not isinstance(entry, dict) or set(entry) != required:
            raise SdlcError(f"{PENDING_SYNC_FILENAME} contains an incomplete entry.")
        if not isinstance(entry["id"], str) or not re.fullmatch(r"PS-\d{3,}", entry["id"]):
            raise SdlcError(f"{PENDING_SYNC_FILENAME} contains an invalid entry ID.")
        if entry["id"] in ids:
            raise SdlcError(f"{PENDING_SYNC_FILENAME} contains duplicate entry ID {entry['id']}.")
        ids.add(entry["id"])
        if (
            not isinstance(entry["repository"], str)
            or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", entry["repository"])
            or not isinstance(entry["project"], str)
            or (entry["project"] and not GITHUB_PROJECT_REF.fullmatch(entry["project"]))
            or not isinstance(entry["checkpoint"], str)
            or not entry["checkpoint"].strip()
            or entry["decision"] not in ("declined", "failed", "unapplied")
            or not isinstance(entry["preview_sha256"], str)
            or not digest_pattern.fullmatch(entry["preview_sha256"])
            or (
                entry["records_sha256"] is not None
                and (
                    not isinstance(entry["records_sha256"], str)
                    or not digest_pattern.fullmatch(entry["records_sha256"])
                )
            )
        ):
            raise SdlcError(f"{entry['id']} contains invalid target or preview metadata.")
        for key in ("action_ids", "resolved_action_ids"):
            values = entry[key]
            if (
                not isinstance(values, list)
                or any(not isinstance(value, str) or not digest_pattern.fullmatch(value) for value in values)
                or len(values) != len(set(values))
            ):
                raise SdlcError(f"{entry['id']} contains invalid {key}.")
            if key == "action_ids" and entry["status"] == "pending" and not values:
                raise SdlcError(f"{entry['id']} has no unresolved action IDs.")
        if set(entry["action_ids"]).intersection(entry["resolved_action_ids"]):
            raise SdlcError(f"{entry['id']} marks actions both pending and resolved.")
        if entry["status"] not in ("pending", "resolved"):
            raise SdlcError(f"{entry['id']} has unknown status {entry['status']!r}.")
        if not isinstance(entry["created_at"], str) or not entry["created_at"].strip():
            raise SdlcError(f"{entry['id']} has no creation timestamp.")
        if entry["status"] == "pending" and (
            not entry["action_ids"] or entry["resolved_at"] is not None
        ):
            raise SdlcError(f"{entry['id']} has inconsistent pending status.")
        if entry["status"] == "resolved" and (
            entry["action_ids"]
            or not entry["resolved_action_ids"]
            or not isinstance(entry["resolved_at"], str)
        ):
            raise SdlcError(f"{entry['id']} has inconsistent resolved status.")
        for key in ("resolved_at", "last_sync_sha256"):
            if entry[key] is not None and not isinstance(entry[key], str):
                raise SdlcError(f"{entry['id']} has invalid {key}.")
        if entry["last_sync_sha256"] is not None and not digest_pattern.fullmatch(entry["last_sync_sha256"]):
            raise SdlcError(f"{entry['id']} has an invalid successful sync fingerprint.")
        expected = pending_sync_fingerprint(
            entry["repository"], entry["project"],
            [*entry["action_ids"], *entry["resolved_action_ids"]],
            entry["records_sha256"],
            entry["checkpoint"],
        )
        if expected != entry["preview_sha256"]:
            raise SdlcError(f"{entry['id']} preview fingerprint does not match its action scope.")
    return state


def save_pending_sync_state(s: state_store.Store, state: dict) -> None:
    s._save(PENDING_SYNC_FILENAME, state)


def record_pending_sync(
    s: state_store.Store,
    *,
    repository: str,
    project: str,
    checkpoint: str,
    decision: str,
    action_ids: list[str],
    records_sha256: str | None,
    preview_sha256: str | None = None,
    action_outcomes: list[dict] | None = None,
) -> dict | None:
    if decision not in ("declined", "failed", "unapplied"):
        raise SdlcError(f"Unknown pending sync decision {decision!r}.")
    action_ids = sorted(set(action_ids))
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    if any(not isinstance(action_id, str) or not digest_pattern.fullmatch(action_id) for action_id in action_ids):
        raise SdlcError("Pending sync action IDs must be lowercase SHA-256 fingerprints.")
    if records_sha256 is not None and not digest_pattern.fullmatch(records_sha256):
        raise SdlcError("Pending sync records fingerprint must be a lowercase SHA-256 value.")
    if not action_ids:
        return None
    expected_fingerprint = pending_sync_fingerprint(
        repository, project, action_ids, records_sha256, checkpoint
    )
    if preview_sha256 is not None and preview_sha256 != expected_fingerprint:
        raise SdlcError("Pending sync preview fingerprint does not match the recorded target and actions.")
    state = load_pending_sync_state(s)
    existing = next(
        (entry for entry in state["entries"] if entry["preview_sha256"] == expected_fingerprint),
        None,
    )
    if existing is not None:
        if (
            existing["repository"].casefold() != repository.casefold()
            or existing["project"].casefold() != project.casefold()
            or existing["checkpoint"] != checkpoint
            or existing["decision"] != decision
        ):
            raise SdlcError("This sync preview is already recorded with different outcome metadata.")
        return existing
    at = seams.now()
    entry = {
        "id": state_store.next_id(state["entries"], "PS"),
        "repository": repository,
        "project": project,
        "checkpoint": checkpoint,
        "decision": decision,
        "preview_sha256": expected_fingerprint,
        "records_sha256": records_sha256,
        "action_ids": action_ids,
        "resolved_action_ids": [],
        "status": "pending",
        "created_at": at,
        "resolved_at": None,
        "last_sync_sha256": None,
    }
    state["entries"].append(entry)
    save_pending_sync_state(s, state)
    outcomes_by_id = {}
    for outcome in action_outcomes or []:
        if not valid_sync_action_outcome(outcome, set(action_ids)):
            raise SdlcError("Pending sync contains invalid action outcome details.")
        action_id = outcome.get("action_id")
        if action_id not in action_ids:
            continue
        existing_outcome = outcomes_by_id.get(action_id)
        if existing_outcome is None:
            outcomes_by_id[action_id] = outcome
        elif existing_outcome != outcome:
            outcomes_by_id[action_id] = {
                "action_id": action_id,
                "outcome": "unknown",
                "postcondition": None,
            }
    s.log(
        "issues-pending-record",
        entry=entry,
        action_outcomes=[outcomes_by_id[action_id] for action_id in sorted(outcomes_by_id)],
    )
    return entry


def pending_sync_verification_fingerprint(
    entry_id: str,
    repository: str,
    project: str,
    action_results: list[dict],
    at: str,
) -> str:
    return autonomy_policy.autonomy_digest({
        "entry_id": entry_id,
        "repository": repository.casefold(),
        "project": project.casefold(),
        "action_results": action_results,
        "at": at,
    })


def verify_pending_sync_postcondition(
    repository: str,
    descriptor: dict | None,
    cache: dict,
) -> tuple[bool, str]:
    if not isinstance(descriptor, dict):
        return False, "No supported postcondition descriptor was recorded."
    kind = descriptor.get("kind")

    def issue(number: int) -> dict:
        issues = cache.setdefault("issues", {})
        if number not in issues:
            response = seams.run_gh([
                "issue", "view", str(number), "--repo", repository,
                "--json", "id,number,state,title,body,labels,milestone,parent",
            ])
            try:
                value = json.loads(response)
            except json.JSONDecodeError as exc:
                raise SdlcError("GitHub returned invalid issue metadata during pending verification.") from exc
            if not isinstance(value, dict) or value.get("number") != number:
                raise SdlcError("GitHub returned mismatched issue metadata during pending verification.")
            issues[number] = value
        return issues[number]

    def project(target: str) -> tuple[dict, list[dict]]:
        projects = cache.setdefault("projects", {})
        if target not in projects:
            item = github_project.load_github_project(target)
            projects[target] = (item, github_project.load_github_project_items(item["id"]))
        return projects[target]

    try:
        if kind == "issue-fields":
            number = descriptor.get("number")
            fields = descriptor.get("fields")
            if type(number) is not int or number < 1 or not isinstance(fields, dict):
                return False, "Issue-field descriptor is incomplete."
            actual = issue(number)
            for name, expected in fields.items():
                if name == "title_sha256":
                    value = actual.get("title")
                elif name == "body_sha256":
                    value = actual.get("body")
                else:
                    return False, "Issue-field descriptor contains an unsupported field."
                if not isinstance(value, str) or hashlib.sha256(value.encode("utf-8")).hexdigest() != expected:
                    return False, "GitHub issue fields do not match the recorded postcondition."
            return True, "Issue fields match the recorded postcondition."

        if kind == "issue-label":
            number = descriptor.get("number")
            label_hash = descriptor.get("name_sha256")
            present = descriptor.get("present")
            if type(number) is not int or number < 1 or not re.fullmatch(r"[0-9a-f]{64}", str(label_hash)):
                return False, "Issue-label descriptor is incomplete."
            if type(present) is not bool:
                return False, "Issue-label descriptor has an invalid presence value."
            labels = issue_projection._label_names(issue(number))
            found = any(
                hashlib.sha256(label.encode("utf-8")).hexdigest() == label_hash
                for label in labels
            )
            if found != present:
                return False, "GitHub issue label state does not match the recorded postcondition."
            return True, "Issue label state matches the recorded postcondition."

        if kind == "issue-milestone":
            number = descriptor.get("number")
            expected = descriptor.get("title_sha256")
            if type(number) is not int or number < 1 or (
                expected is not None and not re.fullmatch(r"[0-9a-f]{64}", str(expected))
            ):
                return False, "Issue-milestone descriptor is incomplete."
            milestone = issue(number).get("milestone")
            actual_hash = (
                hashlib.sha256(milestone["title"].encode("utf-8")).hexdigest()
                if isinstance(milestone, dict) and isinstance(milestone.get("title"), str)
                else None
            )
            if actual_hash != expected:
                return False, "GitHub issue milestone does not match the recorded postcondition."
            return True, "Issue milestone matches the recorded postcondition."

        if kind == "issue-state":
            number = descriptor.get("number")
            expected = descriptor.get("state")
            if type(number) is not int or number < 1 or expected not in ("OPEN", "CLOSED"):
                return False, "Issue-state descriptor is incomplete."
            if str(issue(number).get("state", "")).upper() != expected:
                return False, "GitHub issue state does not match the recorded postcondition."
            return True, "Issue state matches the recorded postcondition."

        if kind == "issue-parent":
            number = descriptor.get("number")
            expected_parent = descriptor.get("parent_id")
            if type(number) is not int or number < 1 or (
                expected_parent is not None and not isinstance(expected_parent, str)
            ):
                return False, "Issue-parent descriptor is incomplete."
            parent = issue(number).get("parent")
            actual_parent = parent.get("id") if isinstance(parent, dict) else None
            if actual_parent != expected_parent:
                return False, "GitHub issue parent does not match the recorded postcondition."
            return True, "Issue parent matches the recorded postcondition."

        if kind == "project-field":
            target = descriptor.get("project")
            number = descriptor.get("issue_number")
            field_name = descriptor.get("field")
            value_type = descriptor.get("value_type")
            expected_hash = descriptor.get("value_sha256")
            if (
                not isinstance(target, str) or not GITHUB_PROJECT_REF.fullmatch(target)
                or type(number) is not int or number < 1
                or not isinstance(field_name, str) or not field_name
                or value_type not in ("SINGLE_SELECT", "TEXT")
                or (
                    expected_hash is not None
                    and not re.fullmatch(r"[0-9a-f]{64}", str(expected_hash))
                )
            ):
                return False, "Project-field descriptor is incomplete."
            project_data, items = project(target)
            issue_id = issue(number).get("id")
            if not isinstance(issue_id, str) or not issue_id:
                return False, "GitHub issue ID is unavailable for Project verification."
            matching_items = [
                item for item in items
                if (item.get("content") or {}).get("id") == issue_id
            ]
            if len(matching_items) != 1:
                return False, "GitHub Project item is missing or ambiguous."
            fields = (project_data.get("fields") or {}).get("nodes") or []
            matching_fields = [
                field for field in fields
                if field.get("name", "").casefold() == field_name.casefold()
            ]
            if len(matching_fields) != 1:
                return False, "GitHub Project field is missing or ambiguous."
            if github_project.project_field_type(matching_fields[0]) != value_type:
                return False, "GitHub Project field type differs from the recorded postcondition."
            value = github_project.project_item_field_values(matching_items[0]).get(field_name)
            if expected_hash is None:
                if value is not None:
                    return False, "GitHub Project field is not cleared."
                return True, "Project field is cleared."
            actual = (
                value.get("name") if value_type == "SINGLE_SELECT"
                else value.get("text") if value else None
            ) if value else None
            if not isinstance(actual, str) or hashlib.sha256(actual.encode("utf-8")).hexdigest() != expected_hash:
                return False, "GitHub Project field does not match the recorded postcondition."
            return True, "Project field matches the recorded postcondition."

        if kind == "project-item":
            target = descriptor.get("project")
            number = descriptor.get("issue_number")
            if (
                not isinstance(target, str) or not GITHUB_PROJECT_REF.fullmatch(target)
                or type(number) is not int or number < 1
            ):
                return False, "Project-item descriptor is incomplete."
            _, items = project(target)
            issue_id = issue(number).get("id")
            if not isinstance(issue_id, str) or not issue_id:
                return False, "GitHub issue ID is unavailable for Project verification."
            matches = [
                item for item in items
                if (item.get("content") or {}).get("id") == issue_id
            ]
            if len(matches) != 1:
                return False, "GitHub Project item is missing or ambiguous."
            return True, "GitHub Project item exists."

        if kind in ("project-field-schema", "project-field-options"):
            target = descriptor.get("project")
            name = descriptor.get("name")
            if (
                not isinstance(target, str) or not GITHUB_PROJECT_REF.fullmatch(target)
                or not isinstance(name, str) or not name
            ):
                return False, "Project-schema descriptor is incomplete."
            project_data, _ = project(target)
            fields = (project_data.get("fields") or {}).get("nodes") or []
            matches = [
                field for field in fields
                if field.get("name", "").casefold() == name.casefold()
            ]
            if len(matches) != 1:
                return False, "GitHub Project field is missing or ambiguous."
            field = matches[0]
            expected_options = descriptor.get("options")
            actual_options = sorted(
                option.get("name")
                for option in field.get("options", [])
                if isinstance(option.get("name"), str)
            )
            if kind == "project-field-schema":
                expected_type = descriptor.get("type")
                if github_project.project_field_type(field) != expected_type:
                    return False, "GitHub Project field type differs from the recorded postcondition."
            if not isinstance(expected_options, list) or not set(expected_options).issubset(actual_options):
                return False, "GitHub Project field options do not match the recorded postcondition."
            return True, "Project field schema matches the recorded postcondition."

        if kind == "milestone":
            milestone_repository = descriptor.get("repository")
            marker = descriptor.get("marker")
            if (
                not isinstance(milestone_repository, str)
                or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", milestone_repository)
                or not isinstance(marker, str) or not re.fullmatch(r"M\d+", marker)
            ):
                return False, "Milestone descriptor is incomplete."
            milestones = cache.setdefault("milestones", {})
            if milestone_repository not in milestones:
                response = seams.run_gh([
                    "api", f"repos/{milestone_repository}/milestones?state=all&per_page=100",
                    "--paginate",
                ])
                try:
                    milestones[milestone_repository] = json.loads(response)
                except json.JSONDecodeError as exc:
                    raise SdlcError("GitHub returned invalid milestone metadata during pending verification.") from exc
            matches = [
                item for item in milestones[milestone_repository]
                if re.search(
                    rf"<!-- sdlc:{re.escape(marker)} -->",
                    item.get("description") or "",
                )
            ]
            if len(matches) != 1:
                return False, "GitHub milestone is missing or ambiguous."
            milestone = matches[0]
            title_hash = hashlib.sha256(milestone["title"].encode("utf-8")).hexdigest()
            description_hash = hashlib.sha256(
                (milestone.get("description") or "").encode("utf-8")
            ).hexdigest()
            if (
                title_hash != descriptor.get("title_sha256")
                or description_hash != descriptor.get("description_sha256")
                or milestone.get("due_on") != descriptor.get("due_on")
            ):
                return False, "GitHub milestone does not match the recorded postcondition."
            return True, "Milestone matches the recorded postcondition."

        if kind == "label":
            name_hash = descriptor.get("name_sha256")
            if not re.fullmatch(r"[0-9a-f]{64}", str(name_hash)):
                return False, "Label descriptor is incomplete."
            labels = cache.setdefault("labels", {})
            if repository not in labels:
                response = seams.run_gh([
                    "label", "list", "--repo", repository, "--limit", "1000", "--json", "name",
                ])
                try:
                    labels[repository] = json.loads(response)
                except json.JSONDecodeError as exc:
                    raise SdlcError("GitHub returned invalid label metadata during pending verification.") from exc
            found = any(
                hashlib.sha256(label.get("name", "").encode("utf-8")).hexdigest() == name_hash
                for label in labels[repository]
                if isinstance(label.get("name"), str)
            )
            if not found:
                return False, "GitHub label is absent."
            return True, "GitHub label exists."

        if kind == "issue-create":
            entity_id = descriptor.get("entity_id")
            if not isinstance(entity_id, str) or not re.fullmatch(r"(?:M\d+|REQ-\d+|T-\d+)", entity_id):
                return False, "Issue-creation descriptor is incomplete."
            issue_lists = cache.setdefault("issue_lists", {})
            if repository not in issue_lists:
                response = seams.run_gh([
                    "issue", "list", "--repo", repository, "--label", issue_projection.ISSUE_LABEL,
                    "--state", "all", "--limit", "1000",
                    "--json", "id,number,state,title,body,labels,milestone,parent",
                ])
                try:
                    issue_lists[repository] = json.loads(response)
                except json.JSONDecodeError as exc:
                    raise SdlcError("GitHub returned invalid issue metadata during pending verification.") from exc
            matches = [
                item for item in issue_lists[repository]
                if re.search(
                    rf"<!-- sdlc:{re.escape(entity_id)} -->",
                    item.get("body") or "",
                )
            ]
            if len(matches) != 1:
                return False, "GitHub issue is missing or ambiguous."
            created = matches[0]
            labels = issue_projection._label_names(created)
            milestone = created.get("milestone")
            milestone_hash = (
                hashlib.sha256(milestone["title"].encode("utf-8")).hexdigest()
                if isinstance(milestone, dict) and isinstance(milestone.get("title"), str)
                else None
            )
            if (
                hashlib.sha256((created.get("title") or "").encode("utf-8")).hexdigest()
                != descriptor.get("title_sha256")
                or hashlib.sha256((created.get("body") or "").encode("utf-8")).hexdigest()
                != descriptor.get("body_sha256")
                or not set(descriptor.get("labels", [])).issubset(labels)
                or milestone_hash != descriptor.get("milestone_title_sha256")
            ):
                return False, "GitHub issue does not match the recorded creation postcondition."
            return True, "Created issue matches the recorded postcondition."
    except SdlcError:
        return False, "Read-only GitHub verification failed; details omitted from the audit."

    return False, "No read-only verifier is available for this action type."


def cmd_issues_pending_verify(args: argparse.Namespace) -> int:
    s = state_store.open_store(args)
    state = load_pending_sync_state(s)
    pending = [entry for entry in state["entries"] if entry["status"] == "pending"]
    if not pending:
        print("No pending GitHub sync actions.")
        return 0
    events = s.history()
    updated = False
    cache = {}
    for entry in pending:
        if entry["project"]:
            github_project.require_github_project_scope(entry["project"])
        creation_events = [
            event for event in events
            if event.get("event") == "issues-pending-record"
            and (event.get("entry") or {}).get("id") == entry["id"]
        ]
        if len(creation_events) != 1:
            raise SdlcError(f"{entry['id']} has no unique pending-sync creation history.")
        action_outcomes = creation_events[0].get("action_outcomes", [])
        original_action_ids = set(entry["action_ids"]).union(entry["resolved_action_ids"])
        if (
            not isinstance(action_outcomes, list)
            or any(
                not valid_sync_action_outcome(outcome, original_action_ids)
                for outcome in action_outcomes
            )
            or len({
                outcome["action_id"] for outcome in action_outcomes
                if isinstance(outcome, dict) and isinstance(outcome.get("action_id"), str)
            }) != len(action_outcomes)
        ):
            raise SdlcError(f"{entry['id']} has invalid per-action outcome history.")
        outcome_by_id = {
            outcome["action_id"]: outcome
            for outcome in action_outcomes
        }
        verified_ids = []
        action_results = []
        for action_id in entry["action_ids"]:
            action_outcome = outcome_by_id.get(action_id)
            descriptor = (
                action_outcome.get("postcondition")
                if action_outcome else None
            )
            if (
                isinstance(descriptor, dict)
                and isinstance(descriptor.get("project"), str)
                and descriptor["project"].casefold() != entry["project"].casefold()
            ):
                verified, reason = False, "Action Project differs from the recorded pending target."
            elif (
                isinstance(descriptor, dict)
                and isinstance(descriptor.get("repository"), str)
                and descriptor["repository"].casefold() != entry["repository"].casefold()
            ):
                verified, reason = False, "Action repository differs from the recorded pending target."
            else:
                verified, reason = verify_pending_sync_postcondition(
                    entry["repository"], descriptor, cache,
                )
            outcome = action_outcome.get("outcome", "unknown") if action_outcome else "unknown"
            result = {
                "action_id": action_id,
                "outcome": outcome,
                "verified": verified,
                "reason": reason,
            }
            action_results.append(result)
            print(
                f"{entry['id']} {action_id}: {outcome}; "
                f"{'verified' if verified else 'pending'} - {reason}"
            )
            if verified:
                verified_ids.append(action_id)

        at = seams.now()
        verification_sha256 = pending_sync_verification_fingerprint(
            entry["id"],
            entry["repository"],
            entry["project"],
            action_results,
            at,
        )
        s.log(
            "issues-pending-verify",
            id=entry["id"],
            repository=entry["repository"],
            project=entry["project"],
            verification_sha256=verification_sha256,
            verified_action_ids=sorted(verified_ids),
            action_results=action_results,
            at=at,
        )
        if not verified_ids:
            continue
        entry["action_ids"] = [
            action_id for action_id in entry["action_ids"]
            if action_id not in verified_ids
        ]
        entry["resolved_action_ids"] = sorted(
            set(entry["resolved_action_ids"]).union(verified_ids)
        )
        if not entry["action_ids"]:
            entry.update(status="resolved", resolved_at=at)
            print(f"Resolved pending sync entry {entry['id']}.")
        s.log(
            "issues-pending-resolve",
            id=entry["id"],
            verification_sha256=verification_sha256,
            covered_action_ids=sorted(verified_ids),
            remaining_action_ids=entry["action_ids"],
            at=at,
        )
        updated = True
    if updated:
        save_pending_sync_state(s, state)
    return 0


def cmd_issues_pending_record(args: argparse.Namespace) -> int:
    repository = args.repo
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", repository):
        raise SdlcError("GitHub repository must use OWNER/REPO format.")
    project = github_project.parse_github_project_ref(args.project) if args.project else ""
    checkpoint = args.checkpoint.strip()
    if not checkpoint:
        raise SdlcError("Provide a non-empty sync checkpoint.")
    action_ids = sorted(set(args.action_id))
    if not action_ids:
        raise SdlcError("Record at least one pending action ID.")
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    if (
        any(not digest_pattern.fullmatch(action_id) for action_id in action_ids)
        or not digest_pattern.fullmatch(args.records_sha256)
        or not digest_pattern.fullmatch(args.preview_sha256)
    ):
        raise SdlcError("Pending preview, records, and action fingerprints must be lowercase SHA-256 values.")
    state = load_pending_sync_state(state_store.open_store(args))
    expected = pending_sync_fingerprint(
        repository, project, action_ids, args.records_sha256, checkpoint
    )
    if expected != args.preview_sha256:
        raise SdlcError("Preview fingerprint does not match repository, Project, action IDs, and records hash.")
    if any(entry["preview_sha256"] == expected for entry in state["entries"]):
        raise SdlcError("This sync preview is already recorded.")
    seams.confirm_human(f"RECORD SYNC {args.decision.upper()} {expected}")
    s = state_store.open_store(args)
    entry = record_pending_sync(
        s,
        repository=repository,
        project=project,
        checkpoint=checkpoint,
        decision=args.decision,
        action_ids=action_ids,
        records_sha256=args.records_sha256,
        preview_sha256=expected,
    )
    print(f"Recorded pending sync {entry['id']} ({entry['decision']}) in .sdlc/{PENDING_SYNC_FILENAME}.")
    return 0


def cmd_issues_pending_list(args: argparse.Namespace) -> int:
    state = load_pending_sync_state(state_store.open_store(args))
    entries = state["entries"]
    if args.status:
        entries = [entry for entry in entries if entry["status"] == args.status]
    print(json.dumps(entries, indent=2))
    return 0
