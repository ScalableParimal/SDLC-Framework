"""Autonomy profiles, grants, eligibility and audit replay."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
from pathlib import PurePosixPath

from . import (
    change_control, core, gates, github_project, requirement_register, seams, state_store,
    task_batches, verification_runner,
)
from .core import (
    AUTONOMY_ELIGIBILITY_FILENAME, AUTONOMY_ELIGIBILITY_POLICY_VERSION,
    AUTONOMY_ELIGIBLE_TASK_TYPES, AUTONOMY_FILENAME, AUTONOMY_PROFILES,
    AUTONOMY_PROHIBITED_PATH_PARTS, SdlcError, VERIFICATION_GRANT_POLICY_VERSION,
)


def autonomy_eligibility_path(s: state_store.Store) -> str:
    return s.docs_relative("plan", AUTONOMY_ELIGIBILITY_FILENAME)


def validate_autonomy_eligibility(
    s: state_store.Store, content: bytes, require_planned: bool = True
) -> dict:
    try:
        policy = json.loads(content.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise SdlcError("Autonomy eligibility artifact must be valid UTF-8 JSON.") from exc
    if (
        not isinstance(policy, dict)
        or set(policy) != {"version", "tasks"}
        or type(policy["version"]) is not int
        or policy["version"] != AUTONOMY_ELIGIBILITY_POLICY_VERSION
        or not isinstance(policy["tasks"], list)
    ):
        raise SdlcError(
            "Autonomy eligibility artifact must contain only version: 1 and a tasks array."
        )

    commands = {entry["name"]: entry for entry in verification_runner.load_verification_commands(s)}
    requirements = {item["id"]: item for item in s.requirements}
    tasks = {item["id"]: item for item in s.tasks}
    seen_task_ids = set()
    for entry in policy["tasks"]:
        if (
            not isinstance(entry, dict)
            or set(entry) != {"id", "type", "requirements", "allowed_paths", "required_checks"}
            or not isinstance(entry.get("id"), str)
            or not isinstance(entry.get("type"), str)
        ):
            raise SdlcError("Each autonomy eligibility task must have the exact version 1 fields.")
        task_id = entry["id"]
        if task_id in seen_task_ids:
            raise SdlcError(f"Autonomy eligibility lists {task_id} more than once.")
        seen_task_ids.add(task_id)
        task = tasks.get(task_id)
        if task is None:
            raise SdlcError(f"Autonomy eligibility references unknown task {task_id}.")
        if (
            entry["type"] not in AUTONOMY_ELIGIBLE_TASK_TYPES
            or task["type"] != entry["type"]
            or (require_planned and task.get("status") not in ("todo", "blocked"))
            or task.get("change_requests")
            or task.get("ui") is True
        ):
            raise SdlcError(
                f"{task_id} is not an eligible low-risk task type or has disallowed scope."
            )
        task_requirements = task.get("requirements", [])
        linked_requirements = entry["requirements"]
        if (
            not isinstance(task_requirements, list)
            or any(not isinstance(req_id, str) for req_id in task_requirements)
            or len(task_requirements) != len(set(task_requirements))
            or not isinstance(linked_requirements, list)
            or not linked_requirements
            or any(not isinstance(req_id, str) for req_id in linked_requirements)
            or len(linked_requirements) != len(set(linked_requirements))
            or set(linked_requirements) != set(task_requirements)
        ):
            raise SdlcError(f"{task_id} eligibility must match all of its requirement links.")
        for req_id in linked_requirements:
            requirement = requirements.get(req_id)
            if (
                requirement is None
                or requirement.get("status") != "baselined"
                or requirement_register.effective_requirement_maturity(requirement) != "agreed"
            ):
                raise SdlcError(
                    f"{task_id} eligibility requires every linked requirement to be agreed and baselined."
                )

        paths = entry["allowed_paths"]
        if (
            not isinstance(paths, list)
            or not paths
            or any(not isinstance(path, str) for path in paths)
            or len(paths) != len(set(paths))
        ):
            raise SdlcError(f"{task_id} eligibility needs unique repository-relative allowed paths.")
        components = set()
        for path in paths:
            pure_path = PurePosixPath(path)
            parts = path.split("/")
            lowered_parts = [part.casefold() for part in parts]
            path_tokens = {
                token for part in lowered_parts for token in re.split(r"[-_.]+", part)
            }
            if (
                not path
                or "\0" in path
                or "\\" in path
                or ":" in path
                or pure_path.is_absolute()
                or pure_path.as_posix() != path
                or any(part in ("", ".", "..") for part in parts)
                or any(char in path for char in "*?[]")
                or parts[0].casefold() in (".sdlc", ".git", ".github")
                or parts[-1].casefold() in {
                    "package.json", "package-lock.json", "npm-shrinkwrap.json",
                    "pnpm-lock.yaml", "yarn.lock", "requirements.txt", "pyproject.toml",
                    "poetry.lock", "pipfile", "pipfile.lock", "cargo.toml", "cargo.lock",
                    "go.mod", "go.sum", "gemfile", "gemfile.lock", "composer.json",
                    "composer.lock", "pom.xml", "build.gradle", "build.gradle.kts",
                    "gradle.lockfile",
                }
                or path_tokens.intersection(AUTONOMY_PROHIBITED_PATH_PARTS)
            ):
                raise SdlcError(f"{task_id} has a prohibited or invalid allowed path: {path!r}.")
            if len(parts) > 1:
                components.add("/".join(parts[:-1]).casefold())
        if len(components) > 1:
            raise SdlcError(f"{task_id} spans multiple path components.")

        checks = entry["required_checks"]
        if (
            not isinstance(checks, list)
            or not checks
            or any(not isinstance(name, str) for name in checks)
            or len(checks) != len(set(checks))
        ):
            raise SdlcError(f"{task_id} eligibility needs unique required verification checks.")
        for name in checks:
            command = commands.get(name)
            if command is None:
                raise SdlcError(f"{task_id} requires unknown verification command {name!r}.")
            if command.get("effects"):
                raise SdlcError(
                    f"{task_id} required check {name!r} has effects and cannot qualify for autonomous completion."
                )
    return policy


def autonomy_g3_binding(
    s: state_store.Store, artifact_hashes: dict[str, str], policy: dict
) -> dict:
    task_scope = [
        task_batches.task_scope_projection(task)
        for task in sorted(s.tasks, key=lambda item: item["id"])
    ]
    snapshot = {
        "version": AUTONOMY_ELIGIBILITY_POLICY_VERSION,
        "artifact_hashes": dict(sorted(artifact_hashes.items())),
        "task_scope": task_scope,
        "requirements": sorted(s.requirements, key=lambda item: item["id"]),
        "verification_commands": verification_runner.load_verification_commands(s),
        "eligibility": policy,
    }
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode("utf-8")).hexdigest()
    return {"version": AUTONOMY_ELIGIBILITY_POLICY_VERSION, "sha256": digest}


def assert_autonomy_g3_binding(
    s: state_store.Store, gate: dict, contents: dict[str, bytes] | None = None
) -> dict | None:
    path = autonomy_eligibility_path(s)
    artifacts = gate.get("artifacts", [])
    hashes = gate.get("artifact_hashes", {})
    included = path in artifacts
    if (s.root / path).exists() and not included:
        raise SdlcError(
            f"G3 does not bind {path}; request G3 again before using Autonomous completion."
        )
    binding = gate.get("autonomy_binding")
    if not included:
        if binding is not None:
            raise SdlcError("G3 has an autonomy binding without its eligibility artifact.")
        return None
    if (
        not isinstance(binding, dict)
        or set(binding) != {"version", "sha256"}
        or type(binding.get("version")) is not int
        or binding["version"] != AUTONOMY_ELIGIBILITY_POLICY_VERSION
        or not isinstance(binding.get("sha256"), str)
        or not re.fullmatch(r"[0-9a-f]{64}", binding["sha256"])
    ):
        raise SdlcError("G3 has no valid autonomy binding; request G3 again.")
    if contents is None:
        contents = gates.verify_gate_artifacts(s, "G3", gate)
    raw_policy = contents.get(path)
    if raw_policy is None:
        raise SdlcError(f"G3 eligibility artifact is missing from its verified content: {path}.")
    policy = validate_autonomy_eligibility(s, raw_policy, require_planned=False)
    current = autonomy_g3_binding(s, hashes, policy)
    if current != binding:
        raise SdlcError(
            "G3 autonomy criteria, task scope, requirements, or verification configuration changed; "
            "request owner reapproval."
        )
    return policy


def approved_autonomy_policy(s: state_store.Store) -> dict | None:
    gate = s.gate("G3")
    if gate.get("status") != "approved":
        raise SdlcError("A current human-approved G3 plan is required for autonomous completion.")
    change_control.reuse_gate_evidence(s, "G3", s.history())
    return assert_autonomy_g3_binding(s, gate)


def validate_autonomy_g3_audit(
    gate: dict, request: dict, decision: dict
) -> None:
    binding = gate.get("autonomy_binding")
    if request.get("autonomy_binding") != binding or decision.get("autonomy_binding") != binding:
        raise SdlcError("G3 autonomy binding does not match the request and approval history.")


def autonomy_digest(state: dict) -> str:
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode("utf-8")).hexdigest()


def autonomy_event_digest(event: dict) -> str:
    return autonomy_digest({key: value for key, value in event.items() if key != "event_sha256"})


def autonomy_utc(value: object) -> _dt.datetime:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|\+00:00)", value):
        raise SdlcError("Autonomy timestamps must use UTC, e.g. 2026-12-21T18:00:00Z.")
    try:
        return _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SdlcError("Invalid autonomy UTC timestamp.") from exc


def autonomy_scope(kind: str, scope: object) -> None:
    def matches(key: str, pattern: str) -> bool:
        value = scope.get(key)
        return isinstance(value, str) and re.fullmatch(pattern, value) is not None

    digest = r"[0-9a-f]{64}"
    if isinstance(scope, dict) and kind == "github-sync":
        fields = scope.get("fields")
        if (
            set(scope) == {"repository", "project", "create_issues", "fields", "authorization"}
            and matches("repository", r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
            and matches("project", r"[A-Za-z0-9-]+/[1-9][0-9]*")
            and matches("authorization", digest)
            and type(scope["create_issues"]) is bool
            and isinstance(fields, list)
            and all(isinstance(field, str) and re.fullmatch(r"issue:(title|body)|project:[A-Za-z0-9][A-Za-z0-9 _.-]*", field)
                    for field in fields)
            and len(fields) == len(set(fields))
            and (scope["create_issues"] or fields)
        ):
            return
    elif isinstance(scope, dict) and kind == "verification":
        if (
            set(scope) == {"command", "inputs", "session", "worktree"}
            and matches("command", digest)
            and matches("inputs", digest)
            and matches("worktree", digest)
            and matches("session", r"[A-Za-z0-9_-]{1,128}")
        ):
            return
    raise SdlcError("Invalid autonomy grant scope. Use exact targets/fields and SHA-256 fingerprints, not credentials.")


def validate_autonomy_state(state: object) -> None:
    if (
        not isinstance(state, dict)
        or state.keys() != {"version", "revision", "owner", "profile", "grants"}
        or type(state["version"]) is not int or state["version"] != 1
        or type(state["revision"]) is not int or state["revision"] < 0
        or (state["revision"] == 0 and state["owner"] is not None)
        or (state["revision"] > 0 and (not isinstance(state["owner"], str) or not state["owner"].strip()))
        or state["profile"] not in AUTONOMY_PROFILES
        or not isinstance(state["grants"], list)
    ):
        raise SdlcError("Invalid or unsupported autonomy state.")
    for i, grant in enumerate(state["grants"], 1):
        if (
            not isinstance(grant, dict)
            or grant.keys() != {"id", "kind", "scope", "issued_at", "expires_at", "revoked", "policy_version"}
            or grant["id"] != f"AG-{i:03d}"
            or type(grant["revoked"]) is not bool
            or type(grant["policy_version"]) is not int or grant["policy_version"] < 1
        ):
            raise SdlcError("Invalid autonomy grant record.")
        autonomy_scope(grant["kind"], grant["scope"])
        issued = autonomy_utc(grant["issued_at"])
        expires = autonomy_utc(grant["expires_at"])
        if issued >= expires or (grant["kind"] == "github-sync" and expires - issued > _dt.timedelta(days=30)):
            raise SdlcError("Invalid autonomy grant lifetime.")


def replay_autonomy_decisions(events: list[dict]) -> dict:
    state = {"version": 1, "revision": 0, "owner": None, "profile": "assisted", "grants": []}
    previous_event_sha256 = "0" * 64
    legacy_fields = {
        "at", "event", "action", "subject", "by", "human_confirmed", "revision",
        "state_sha256", "grant", "reason",
    }
    chained_fields = {
        "at", "event", "action", "subject", "by", "human_confirmed", "revision",
        "previous_event_sha256", "previous_state_sha256", "state_sha256", "grant", "reason",
        "event_sha256",
    }
    for revision, event in enumerate(events, 1):
        legacy = isinstance(event, dict) and event.keys() == legacy_fields
        if (
            not isinstance(event, dict)
            or (not legacy and event.keys() != chained_fields)
            or event.get("event") != "autonomy-owner-decision"
            or event.get("revision") != revision
            or event.get("human_confirmed") is not True
            or not isinstance(event.get("by"), str)
            or not event["by"].strip()
            or (
                not legacy and (
                    event.get("previous_event_sha256") != previous_event_sha256
                    or event.get("previous_state_sha256") != autonomy_digest(state)
                    or event.get("event_sha256") != autonomy_event_digest(event)
                )
            )
        ):
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")
        autonomy_utc(event["at"])
        if state["owner"] is not None and event["by"] != state["owner"]:
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")

        action = event["action"]
        subject = event["subject"]
        grant = event["grant"]
        reason = event["reason"]
        if action == "set-profile":
            if subject not in AUTONOMY_PROFILES or grant is not None or reason is not None:
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            state["owner"] = event["by"]
            state["profile"] = subject
        elif action in {"grant-sync", "grant-verify"}:
            expected_kind = "github-sync" if action == "grant-sync" else "verification"
            if (
                state["owner"] is None or state["profile"] == "assisted"
                or not isinstance(grant, dict) or grant.get("id") != f"AG-{len(state['grants']) + 1:03d}"
                or grant.get("kind") != expected_kind or subject != grant.get("id") or reason is not None
            ):
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            state["grants"].append(grant)
        elif action == "revoke":
            existing = next((item for item in state["grants"] if item["id"] == subject), None)
            if (
                existing is None or existing["revoked"] or not isinstance(grant, dict)
                or not isinstance(reason, str) or not reason.strip() or not reason.isprintable()
            ):
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            revoked = dict(existing)
            revoked["revoked"] = True
            if revoked != grant:
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            state["grants"][state["grants"].index(existing)] = revoked
        else:
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")

        state["revision"] = revision
        validate_autonomy_state(state)
        if event.get("state_sha256") != autonomy_digest(state):
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")
        previous_event_sha256 = autonomy_event_digest(event)
    return state


def load_autonomy(s: state_store.Store) -> dict:
    path = s.dir / AUTONOMY_FILENAME
    try:
        decision_paths = (path, path.with_suffix(".json.tmp"), s.dir / "history.jsonl")
        if s.dir.resolve() != s.dir or any(p.is_symlink() for p in decision_paths):
            raise SdlcError("Autonomy state must not be loaded through a symlink.")
        history = s.history()
        if any(not isinstance(event, dict) for event in history):
            raise SdlcError("Cannot verify autonomy state: invalid tracker history.")
        events = [event for event in history if event.get("event") == "autonomy-owner-decision"]
        try:
            state = s._load(AUTONOMY_FILENAME)
        except FileNotFoundError:
            if events:
                raise SdlcError("Autonomy state is missing but owner decisions exist in tracker history.")
            return {"version": 1, "revision": 0, "owner": None, "profile": "assisted", "grants": []}
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read autonomy state or tracker history: {exc}") from exc
    validate_autonomy_state(state)
    if not events or len(events) != state["revision"] or replay_autonomy_decisions(events) != state:
        raise SdlcError("Autonomy state does not match the recorded owner decisions.")
    return state


def log_autonomy_decision(s: state_store.Store, **details) -> None:
    events = [event for event in s.history() if event.get("event") == "autonomy-owner-decision"]
    details.update({
        "at": seams.now(),
        "event": "autonomy-owner-decision",
        "previous_event_sha256": autonomy_event_digest(events[-1]) if events else "0" * 64,
    })
    details["event_sha256"] = autonomy_event_digest(details)
    with (s.dir / "history.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(details) + "\n")


def autonomy_grant_status(grant: dict, at: _dt.datetime) -> str:
    if grant["revoked"]:
        return "revoked"
    policy_version = (
        VERIFICATION_GRANT_POLICY_VERSION
        if grant["kind"] == "verification"
        else core.AUTONOMY_POLICY_VERSION
    )
    if grant["policy_version"] != policy_version:
        return "stale-policy"
    if at < autonomy_utc(grant["issued_at"]):
        return "not-yet-valid"
    if at >= autonomy_utc(grant["expires_at"]):
        return "expired"
    return "recorded"


def cmd_autonomy(args) -> int:
    s = state_store.open_store(args)
    state = load_autonomy(s)
    at = autonomy_utc(seams.now())
    if args.action == "status":
        print(
            f"Autonomy: {state['profile'].capitalize()} "
            "(sync grants require --grant; verification reuse requires a matching --grant and Windows Sandbox)"
        )
        if state["owner"] is not None:
            print(f"Recorded owner: {json.dumps(state['owner'])}")
        for grant in state["grants"]:
            disposition = autonomy_grant_status(grant, at)
            print(f"{grant['id']} {grant['kind']}: {disposition}, expires {grant['expires_at']}; "
                  f"{json.dumps(grant['scope'], sort_keys=True)}")
        return 0

    before = autonomy_digest(state)
    owner = args.by.strip()
    if not owner or not owner.isprintable():
        raise SdlcError("A printable, non-blank owner name is required.")
    if state["owner"] is not None and owner != state["owner"]:
        raise SdlcError("Only the recorded owner can change autonomy decisions.")
    reason = None
    grant = None
    verification_binding = None
    if args.action == "set-profile":
        subject = args.profile
        state["profile"] = subject
    elif args.action == "revoke":
        subject = args.grant_id
        grant = next((item for item in state["grants"] if item["id"] == subject), None)
        if not grant or grant["revoked"]:
            raise SdlcError("Select an existing, unrevoked autonomy grant.")
        reason = args.reason.strip()
        if not reason or not reason.isprintable():
            raise SdlcError("A printable, non-blank revocation reason is required.")
        grant["revoked"] = True
    else:
        if state["profile"] == "assisted":
            raise SdlcError("Select Balanced or Autonomous before recording an autonomy grant.")
        kind = "github-sync" if args.action == "grant-sync" else "verification"
        if kind == "github-sync":
            scope = {
                "repository": args.repository, "project": args.project,
                "create_issues": args.create_issues, "fields": args.field,
                "authorization": args.authorization_fingerprint or "0" * 64,
            }
            expires = at + _dt.timedelta(days=30)
        else:
            scope = {"command": args.command_fingerprint, "inputs": args.input_fingerprint,
                     "session": args.session,
                     "worktree": hashlib.sha256(os.path.normcase(str(s.root)).encode("utf-8")).hexdigest()}
            expires = autonomy_utc(args.expires_at)
            if expires <= at:
                raise SdlcError("The verification grant expiry must be in the future.")
            command = verification_runner.verification_command_for_fingerprint(s, args.command_fingerprint)
            isolation_reason = verification_runner.windows_sandbox_reason(s, command)
            if isolation_reason:
                raise SdlcError(
                    f"Cannot issue a reusable verification grant: {isolation_reason} "
                    "Continue with per-run consent."
                )
            current_inputs = verification_runner.verification_input_fingerprint(s, command)
            if args.input_fingerprint != current_inputs:
                raise SdlcError(
                    "The supplied trusted-input fingerprint does not match the current repository "
                    "and execution inputs. Run `verify fingerprint <name>` again."
                )
            verification_binding = (command["name"], command["fingerprint"], current_inputs)
        autonomy_scope(kind, scope)
        if kind == "github-sync":
            current_fingerprint = github_project.github_authorization_fingerprint()
            if args.authorization_fingerprint and args.authorization_fingerprint != current_fingerprint:
                raise SdlcError(
                    "The supplied authorization fingerprint does not match the active GitHub identity and scopes."
                )
            scope["authorization"] = current_fingerprint
        subject = f"AG-{len(state['grants']) + 1:03d}"
        policy_version = (
            VERIFICATION_GRANT_POLICY_VERSION
            if kind == "verification"
            else core.AUTONOMY_POLICY_VERSION
        )
        grant = {"id": subject, "kind": kind, "scope": scope, "issued_at": at.isoformat(),
                 "expires_at": expires.isoformat(), "revoked": False,
                 "policy_version": policy_version}
        print("Proposed grant: " + json.dumps(grant, sort_keys=True))
        state["grants"].append(grant)
        if verification_binding is not None:
            print("Verification command bound to this grant:")
            print(json.dumps(command, indent=2))
            print(f"Trusted-input fingerprint: {verification_binding[2]}")

    print(f"Autonomy decision: {args.action} {subject} for {json.dumps(owner)} in {json.dumps(str(s.root))}.")
    seams.confirm_human(f"AUTONOMY {args.action.upper()} {subject}")
    if autonomy_digest(load_autonomy(s)) != before:
        raise SdlcError("Autonomy decisions changed during confirmation; review and retry.")
    if verification_binding is not None:
        command_name, command_fingerprint, input_fingerprint = verification_binding
        current_command = verification_runner.select_verification_command(s, command_name)
        isolation_reason = verification_runner.windows_sandbox_reason(s, current_command)
        if (
            isolation_reason
            or current_command["fingerprint"] != command_fingerprint
            or verification_runner.verification_input_fingerprint(s, current_command) != input_fingerprint
        ):
            raise SdlcError(
                "Verification command, isolation or trusted inputs changed during confirmation; "
                "review and retry."
            )
    if args.action.startswith("grant-") and autonomy_utc(seams.now()) >= expires:
        raise SdlcError("The grant expired during confirmation; nothing was changed.")
    state["owner"] = owner
    state["revision"] += 1
    s._save(AUTONOMY_FILENAME, state)
    log_autonomy_decision(
        s, action=args.action, subject=subject, by=owner, human_confirmed=True,
        revision=state["revision"], previous_state_sha256=before,
        state_sha256=autonomy_digest(state), grant=grant, reason=reason,
    )
    print(f"Recorded {args.action} {subject}.")
    return 0
