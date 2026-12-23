"""Owner-authorized task batches (CR-034)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

from . import (
    autonomy_policy, change_control, documentation, gates, github_sync, seams, state_store,
    task_tracking,
)
from .core import (
    BATCH_STATUSES, BATCHES_FILENAME, BATCHES_VERSION, CODE_TASK_TYPES, SdlcError, STATE_DIR,
    TASK_SCOPE_FIELDS,
)


def load_batch_state(s: state_store.Store) -> dict:
    path = s.dir / BATCHES_FILENAME
    if not path.exists():
        return {"version": BATCHES_VERSION, "batches": []}
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {BATCHES_FILENAME}: {exc}") from exc
    if (
        not isinstance(state, dict)
        or set(state) != {"version", "batches"}
        or type(state.get("version")) is not int
        or state["version"] != BATCHES_VERSION
        or not isinstance(state.get("batches"), list)
    ):
        raise SdlcError(f"{BATCHES_FILENAME} must contain version {BATCHES_VERSION} and a batches list.")

    required = {
        "id", "task_ids", "dependency_order", "task_fingerprints", "g3_fingerprint",
        "plan_fingerprint", "status", "created_at", "authorized_by", "authorized_at",
        "started_at", "finished_at", "completed_task_ids", "outstanding_task_ids",
        "outcome", "stop_reason", "task_paths", "worktree_baseline", "active_task_id",
    }
    ids = set()
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    for batch in state["batches"]:
        if not isinstance(batch, dict) or not required.issubset(batch):
            raise SdlcError(f"{BATCHES_FILENAME} contains an incomplete batch record.")
        if not isinstance(batch["id"], str) or not re.fullmatch(r"B-\d{3,}", batch["id"]):
            raise SdlcError(f"{BATCHES_FILENAME} contains an invalid batch ID.")
        if batch["id"] in ids:
            raise SdlcError(f"{BATCHES_FILENAME} contains duplicate batch ID {batch['id']}.")
        ids.add(batch["id"])
        task_ids = batch["task_ids"]
        order = batch["dependency_order"]
        if (
            not isinstance(task_ids, list)
            or not task_ids
            or any(not isinstance(task_id, str) or not re.fullmatch(r"T-\d{3,}", task_id) for task_id in task_ids)
            or len(task_ids) != len(set(task_ids))
            or not isinstance(order, list)
            or any(not isinstance(task_id, str) for task_id in order)
            or len(order) != len(task_ids)
            or set(order) != set(task_ids)
        ):
            raise SdlcError(f"{batch['id']} contains invalid task IDs or dependency order.")
        fingerprints = batch["task_fingerprints"]
        if (
            not isinstance(fingerprints, dict)
            or set(fingerprints) != set(task_ids)
            or any(not isinstance(value, str) or not digest_pattern.fullmatch(value) for value in fingerprints.values())
        ):
            raise SdlcError(f"{batch['id']} contains invalid task fingerprints.")
        task_paths = batch["task_paths"]
        if (
            not isinstance(task_paths, dict)
            or set(task_paths) != set(task_ids)
            or any(
                not isinstance(paths, list)
                or not paths
                or any(not isinstance(path, str) or not path.strip() for path in paths)
                or len(paths) != len(set(paths))
                for paths in task_paths.values()
            )
        ):
            raise SdlcError(f"{batch['id']} contains invalid per-task path scopes.")
        baseline = batch["worktree_baseline"]
        if not isinstance(baseline, dict) or any(
            not isinstance(path, str)
            or not path
            or (digest is not None and (
                not isinstance(digest, str) or not digest_pattern.fullmatch(digest)
            ))
            for path, digest in baseline.items()
        ):
            raise SdlcError(f"{batch['id']} contains an invalid worktree baseline.")
        for path in baseline:
            normalized = state_store.validate_repo_relative_path(s.root, path, "batch worktree baseline")
            if (
                normalized != path
                or normalized == ".git"
                or normalized.startswith(".git/")
                or normalized == STATE_DIR
                or normalized.startswith(STATE_DIR + "/")
            ):
                raise SdlcError(f"{batch['id']} contains an unsafe worktree baseline path.")
        if batch["active_task_id"] is not None and batch["active_task_id"] not in task_ids:
            raise SdlcError(f"{batch['id']} references an invalid active task.")
        if any(
            not isinstance(batch[key], str) or not digest_pattern.fullmatch(batch[key])
            for key in ("g3_fingerprint", "plan_fingerprint")
        ):
            raise SdlcError(f"{batch['id']} contains invalid plan fingerprints.")
        if batch["status"] not in BATCH_STATUSES:
            raise SdlcError(f"{batch['id']} has unknown status {batch['status']!r}.")
        if not isinstance(batch["created_at"], str) or not batch["created_at"].strip():
            raise SdlcError(f"{batch['id']} has no creation timestamp.")
        for key in ("authorized_by", "authorized_at", "started_at", "finished_at", "outcome", "stop_reason"):
            if batch[key] is not None and not isinstance(batch[key], str):
                raise SdlcError(f"{batch['id']} has invalid {key}.")
        for key in ("completed_task_ids", "outstanding_task_ids"):
            values = batch[key]
            if (
                not isinstance(values, list)
                or any(not isinstance(task_id, str) or task_id not in task_ids for task_id in values)
                or len(values) != len(set(values))
            ):
                raise SdlcError(f"{batch['id']} has invalid {key}.")
        if set(batch["completed_task_ids"]).intersection(batch["outstanding_task_ids"]):
            raise SdlcError(f"{batch['id']} has tasks marked both completed and outstanding.")
    return state


def task_scope_projection(task: dict) -> dict:
    return {key: task.get(key) for key in TASK_SCOPE_FIELDS}


def batch_task_paths(s: state_store.Store, task_ids: list[str], scope_args: list[str]) -> dict[str, list[str]]:
    paths_by_task: dict[str, list[str]] = {task_id: [] for task_id in task_ids}
    for raw_scope in scope_args:
        task_id, separator, raw_path = raw_scope.partition("=")
        canonical_task_id = next(
            (selected_id for selected_id in paths_by_task
             if selected_id.casefold() == task_id.casefold()),
            None,
        )
        if not separator or canonical_task_id is None:
            raise SdlcError(
                f"Invalid --scope {raw_scope!r}; use TASK-ID=REPOSITORY-RELATIVE-FILE "
                "for a selected task."
            )
        path_text = raw_path.replace("\\", "/")
        if any(character in path_text for character in ("*", "?", "[", "]")):
            raise SdlcError(f"Batch scope must name an exact file path, not a pattern: {raw_path!r}.")
        path = state_store.validate_repo_relative_path(s.root, path_text, "batch task scope")
        if path == ".git" or path.startswith(".git/") or path == STATE_DIR or path.startswith(STATE_DIR + "/"):
            raise SdlcError(f"Batch task scope cannot include tracker or Git internals: {path}.")
        if path in paths_by_task[canonical_task_id]:
            raise SdlcError(f"{canonical_task_id} repeats scoped path {path}.")
        target = s.root / Path(path)
        if target.exists() and not target.is_file():
            raise SdlcError(f"Batch scope must name a file, not a directory: {path}.")
        paths_by_task[canonical_task_id].append(path)
    missing = [task_id for task_id, paths in paths_by_task.items() if not paths]
    if missing:
        raise SdlcError(
            "Provide at least one exact --scope TASK-ID=PATH for every selected task; missing: "
            + ", ".join(missing)
        )
    return paths_by_task


def current_batch_plan(
    s: state_store.Store,
    requested_task_ids: list[str],
    scope_args: list[str] | None = None,
    *,
    existing_task_paths: dict[str, list[str]] | None = None,
    allow_started: bool = False,
) -> dict:
    gate = s.gate("G3")
    if not s.approved("G3"):
        raise SdlcError("G3 must be approved before planning or authorizing a task batch.")
    change_control.reuse_gate_evidence(s, "G3", s.history())
    plan_path = s.docs_relative("plan", "delivery-plan.md")
    if plan_path not in gate["artifact_hashes"]:
        raise SdlcError(
            f"Approved G3 does not include {plan_path}; request G3 again with the delivery plan."
        )
    try:
        plan_bytes = gates.artifact_bytes(s, plan_path)
        if gates.artifact_digest(plan_bytes, plan_path) != gate["artifact_hashes"][plan_path]:
            raise SdlcError(f"Approved G3 delivery plan {plan_path} changed during batch planning.")
        plan_text = plan_bytes.decode("utf-8")
    except UnicodeError as exc:
        raise SdlcError(f"Approved G3 delivery plan {plan_path} must be UTF-8.") from exc

    if not requested_task_ids:
        raise SdlcError("Select at least one approved G3 task for a batch.")
    planned_ids = set(re.findall(
        r"^[ \t]*(?:\||[-*+]|\d+[.)])[ \t]+`?(T-\d{3,})`?(?![\w-])",
        plan_text, re.MULTILINE,
    ))
    tasks = []
    task_ids = []
    for requested_id in requested_task_ids:
        task = s.find(s.tasks, requested_id, "task")
        if task["id"] in task_ids:
            raise SdlcError(f"{task['id']} is selected more than once.")
        if task["status"] != "todo" and not allow_started:
            raise SdlcError(f"{task['id']} must be todo before it can enter a batch plan.")
        if allow_started and task["status"] not in (
            "todo", "in-progress", "review", "done", "cancelled", "blocked",
        ):
            raise SdlcError(f"{task['id']} has unsupported batch status {task['status']!r}.")
        if task["id"] not in planned_ids:
            raise SdlcError(f"{task['id']} is not listed in the approved G3 delivery plan.")
        if task["type"] in CODE_TASK_TYPES and not task.get("requirements"):
            raise SdlcError(f"{task['id']} has no requirement links in the approved task scope.")
        task_ids.append(task["id"])
        tasks.append(task)

    selected = set(task_ids)
    completed = {"done", "cancelled"}
    dependencies = {}
    for task in tasks:
        task_dependencies = task.get("depends_on", [])
        if (
            not isinstance(task_dependencies, list)
            or any(not isinstance(dependency, str) for dependency in task_dependencies)
        ):
            raise SdlcError(f"{task['id']} has invalid dependency links.")
        dependencies[task["id"]] = []
        for dependency_id in task_dependencies:
            dependency = s.find(s.tasks, dependency_id, "task")
            if dependency["status"] not in completed and dependency["id"] not in selected:
                raise SdlcError(
                    f"{task['id']} depends on unfinished task {dependency['id']}; "
                    "include it in the batch or complete it first."
                )
            if dependency["id"] in selected:
                dependencies[task["id"]].append(dependency["id"])

    dependency_order = []
    pending = list(task_ids)
    while pending:
        ready = [
            task_id for task_id in pending
            if all(dependency in dependency_order for dependency in dependencies[task_id])
        ]
        if not ready:
            raise SdlcError("Selected tasks contain a dependency cycle.")
        dependency_order.extend(ready)
        pending = [task_id for task_id in pending if task_id not in ready]

    task_paths = existing_task_paths or batch_task_paths(s, task_ids, scope_args or [])
    if set(task_paths) != set(task_ids):
        raise SdlcError("Batch scope does not exactly match the selected task IDs.")
    task_fingerprints = {
        task["id"]: autonomy_policy.autonomy_digest(task_scope_projection(task))
        for task in tasks
    }
    g3_fingerprint = autonomy_policy.autonomy_digest({
        "artifact_hashes": dict(sorted(gate["artifact_hashes"].items())),
        "requested_at": gate.get("requested_at"),
        "decided_by": gate["decided_by"],
        "decided_at": gate["decided_at"],
    })
    plan_fingerprint = autonomy_policy.autonomy_digest({
        "version": BATCHES_VERSION,
        "g3_fingerprint": g3_fingerprint,
        "task_ids": task_ids,
        "dependency_order": dependency_order,
        "task_fingerprints": task_fingerprints,
        "task_paths": task_paths,
    })
    return {
        "task_ids": task_ids,
        "dependency_order": dependency_order,
        "task_fingerprints": task_fingerprints,
        "task_paths": task_paths,
        "g3_fingerprint": g3_fingerprint,
        "plan_fingerprint": plan_fingerprint,
        "tasks": tasks,
    }


def cmd_task_batch_plan(args: argparse.Namespace) -> int:
    s = state_store.open_store(args)
    state = load_batch_state(s)
    plan = current_batch_plan(s, args.task, args.scope)
    record = {
        "id": state_store.next_id(state["batches"], "B"),
        "task_ids": plan["task_ids"],
        "dependency_order": plan["dependency_order"],
        "task_fingerprints": plan["task_fingerprints"],
        "task_paths": plan["task_paths"],
        "g3_fingerprint": plan["g3_fingerprint"],
        "plan_fingerprint": plan["plan_fingerprint"],
        "status": "planned",
        "created_at": seams.now(),
        "authorized_by": None,
        "authorized_at": None,
        "started_at": None,
        "finished_at": None,
        "completed_task_ids": [],
        "outstanding_task_ids": plan["dependency_order"],
        "outcome": None,
        "stop_reason": None,
        "worktree_baseline": {},
        "active_task_id": None,
    }
    state["batches"].append(record)
    s._save(BATCHES_FILENAME, state)
    s.log(
        "task-batch-plan",
        id=record["id"],
        task_ids=record["task_ids"],
        dependency_order=record["dependency_order"],
        task_paths=record["task_paths"],
        g3_fingerprint=record["g3_fingerprint"],
        plan_fingerprint=record["plan_fingerprint"],
    )
    titles = {task["id"]: task["title"] for task in plan["tasks"]}
    print(json.dumps({
        "id": record["id"],
        "status": record["status"],
        "task_ids": record["task_ids"],
        "dependency_order": record["dependency_order"],
        "task_paths": record["task_paths"],
        "tasks": [{"id": task_id, "title": titles[task_id]} for task_id in record["dependency_order"]],
        "g3_fingerprint": record["g3_fingerprint"],
        "plan_fingerprint": record["plan_fingerprint"],
    }, indent=2))
    return 0


def cmd_task_batch_authorize(args: argparse.Namespace) -> int:
    by = args.by.strip()
    if not by:
        raise SdlcError("Batch authorization requires a non-blank declared owner (--by).")
    s = state_store.open_store(args)
    state = load_batch_state(s)
    batch = s.find(state["batches"], args.id, "batch")
    if batch["status"] != "planned":
        raise SdlcError(f"{batch['id']} is not awaiting authorization.")
    assert_current_batch_plan(s, batch)

    print(f"{batch['id']} task order and exact path scopes:")
    for task_id in batch["dependency_order"]:
        print(f"  {task_id}: {', '.join(batch['task_paths'][task_id])}")
    seams.confirm_human(f"AUTHORIZE BATCH {batch['id']} {batch['plan_fingerprint']}")

    s = state_store.open_store(args)
    state = load_batch_state(s)
    confirmed = s.find(state["batches"], args.id, "batch")
    if confirmed != batch:
        raise SdlcError(f"{batch['id']} changed during confirmation; nothing was authorized.")
    batch = confirmed
    assert_current_batch_plan(s, batch)

    authorized_at = seams.now()
    batch.update(status="authorized", authorized_by=by, authorized_at=authorized_at)
    s._save(BATCHES_FILENAME, state)
    s.log(
        "task-batch-authorize",
        id=batch["id"],
        task_ids=batch["task_ids"],
        by=by,
        authorized_at=authorized_at,
        plan_fingerprint=batch["plan_fingerprint"],
    )
    print(f"Recorded one-use batch authorization {batch['id']} (declared by {by}).")
    return 0


def assert_current_batch_plan(s: state_store.Store, batch: dict) -> None:
    current = current_batch_plan(
        s,
        batch["task_ids"],
        existing_task_paths=batch["task_paths"],
        allow_started=batch["status"] == "running",
    )
    if any(current[key] != batch[key] for key in current if key != "tasks"):
        raise SdlcError(f"{batch['id']} is stale; create a fresh batch plan before authorization.")


def batch_worktree_snapshot(s: state_store.Store) -> dict[str, str | None]:
    try:
        result = subprocess.run(
            ["git", "-C", str(s.root), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
            check=False,
            capture_output=True,
        )
    except OSError as exc:
        raise SdlcError(f"Cannot inspect worktree scope with Git: {exc}") from exc
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise SdlcError(
            "Cannot inspect batch scope; run this command inside a Git worktree."
            + (f" Git reported: {message}" if message else "")
        )

    fields = result.stdout.split(b"\0")
    paths: set[str] = set()
    index = 0
    while index < len(fields):
        record = fields[index]
        index += 1
        if not record:
            continue
        if len(record) < 4 or record[2:3] != b" ":
            raise SdlcError("Git returned an unsupported worktree status record.")
        status = record[:2]
        path = os.fsdecode(record[3:]).replace("\\", "/")
        paths.add(path)
        if b"R" in status or b"C" in status:
            if index >= len(fields) or not fields[index]:
                raise SdlcError("Git returned an incomplete rename/copy status record.")
            paths.add(os.fsdecode(fields[index]).replace("\\", "/"))
            index += 1

    snapshot = {}
    for path in sorted(paths):
        if path == STATE_DIR or path.startswith(STATE_DIR + "/"):
            continue
        target = s.root / Path(path)
        if target.is_symlink():
            try:
                snapshot[path] = hashlib.sha256(os.readlink(target).encode("utf-8")).hexdigest()
            except OSError as exc:
                raise SdlcError(f"Cannot fingerprint changed symlink {path}: {exc}") from exc
        elif not target.exists():
            snapshot[path] = None
        elif target.is_file():
            try:
                digest = hashlib.sha256()
                with target.open("rb") as source:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        digest.update(chunk)
                snapshot[path] = digest.hexdigest()
            except OSError as exc:
                raise SdlcError(f"Cannot fingerprint changed path {path}: {exc}") from exc
        else:
            raise SdlcError(f"Changed path is not a regular file: {path}")
    return snapshot


def batch_scope_drift(s: state_store.Store, batch: dict) -> list[str]:
    current = batch_worktree_snapshot(s)
    baseline = batch["worktree_baseline"]
    changed = {
        path for path in set(baseline) | set(current)
        if baseline.get(path) != current.get(path)
    }
    permitted = {
        path
        for task_id in (*batch["completed_task_ids"], batch["active_task_id"])
        if task_id is not None
        for path in batch["task_paths"][task_id]
    }
    return sorted(changed - permitted)


def save_batch_state(s: state_store.Store, state: dict) -> None:
    s._save(BATCHES_FILENAME, state)


def stop_task_batch(s: state_store.Store, state: dict, batch: dict, reason: str) -> None:
    stopped_at = seams.now()
    batch.update(
        status="stopped",
        finished_at=stopped_at,
        outcome="stopped",
        stop_reason=reason,
        outstanding_task_ids=[
            task_id for task_id in batch["dependency_order"]
            if task_id not in batch["completed_task_ids"]
        ],
    )
    save_batch_state(s, state)
    s.log(
        "task-batch-stop",
        id=batch["id"],
        at=stopped_at,
        reason=reason,
        completed_task_ids=batch["completed_task_ids"],
        outstanding_task_ids=batch["outstanding_task_ids"],
    )
    print(f"{batch['id']} stopped: {reason}")
    github_sync.run_sync_checkpoint_preview(s, "batch")


def batch_status_report(batch: dict) -> dict:
    return {
        key: batch[key] for key in (
            "id", "status", "task_ids", "dependency_order", "task_paths",
            "active_task_id", "completed_task_ids", "outstanding_task_ids",
            "authorized_by", "authorized_at", "started_at", "finished_at",
            "outcome", "stop_reason",
        )
    }


def cmd_task_batch_status(args: argparse.Namespace) -> int:
    s = state_store.open_store(args)
    state = load_batch_state(s)
    if args.id:
        batches = [s.find(state["batches"], args.id, "batch")]
    else:
        batches = state["batches"]
    print(json.dumps([batch_status_report(batch) for batch in batches], indent=2))
    return 0


def cmd_task_batch_stop(args: argparse.Namespace) -> int:
    reason = args.reason.strip()
    if not reason:
        raise SdlcError("Provide a non-empty reason when stopping a batch.")
    s = state_store.open_store(args)
    state = load_batch_state(s)
    batch = s.find(state["batches"], args.id, "batch")
    if batch["status"] not in ("authorized", "running"):
        raise SdlcError(f"{batch['id']} is not an active batch.")
    stop_task_batch(s, state, batch, reason)
    return 0


def cmd_task_batch_run(args: argparse.Namespace) -> int:
    s = state_store.open_store(args)
    state = load_batch_state(s)
    batch = s.find(state["batches"], args.id, "batch")
    if batch["status"] not in ("authorized", "running"):
        raise SdlcError(f"{batch['id']} has no unused authorization to run.")
    try:
        assert_current_batch_plan(s, batch)
        if batch["status"] == "authorized":
            if any(s.find(s.tasks, task_id, "task")["status"] != "todo"
                   for task_id in batch["task_ids"]):
                raise SdlcError("A task changed after authorization; nothing was started.")
            batch["worktree_baseline"] = batch_worktree_snapshot(s)
            batch.update(status="running", started_at=seams.now())

        drift = batch_scope_drift(s, batch)
        if drift:
            stop_task_batch(s, state, batch, "out-of-scope worktree changes: " + ", ".join(drift))
            return 2

        if batch["active_task_id"]:
            active = s.find(s.tasks, batch["active_task_id"], "task")
            if active["status"] == "blocked":
                stop_task_batch(s, state, batch, f"{active['id']} is blocked.")
                return 2
            if active["status"] in ("in-progress", "review"):
                save_batch_state(s, state)
                print(
                    f"{batch['id']} is waiting for {active['id']} to finish its normal "
                    f"task workflow (current status: {active['status']})."
                )
                return 0
            if active["status"] not in ("done", "cancelled"):
                stop_task_batch(s, state, batch, f"{active['id']} left its expected task workflow.")
                return 2
            if active["status"] == "done":
                if not active.get("evidence"):
                    stop_task_batch(s, state, batch, f"{active['id']} has no verification evidence.")
                    return 2
                if (
                    active["type"] in CODE_TASK_TYPES
                    and documentation.documentation_enabled(s)
                    and not documentation.has_documentation_outcome(active)
                ):
                    stop_task_batch(
                        s, state, batch,
                        f"{active['id']} has no required documentation outcome.",
                    )
                    return 2
            batch["completed_task_ids"].append(active["id"])
            batch["outstanding_task_ids"].remove(active["id"])
            batch["active_task_id"] = None
            save_batch_state(s, state)

        next_task_id = next(
            (task_id for task_id in batch["dependency_order"]
             if task_id in batch["outstanding_task_ids"]),
            None,
        )
        if next_task_id is None:
            github_sync.run_sync_checkpoint_preview(s, "batch")
            finished_at = seams.now()
            batch.update(
                status="completed",
                finished_at=finished_at,
                outcome="completed",
                stop_reason=None,
            )
            save_batch_state(s, state)
            s.log(
                "task-batch-complete",
                id=batch["id"],
                at=finished_at,
                completed_task_ids=batch["completed_task_ids"],
            )
            print(f"{batch['id']} completed: {', '.join(batch['completed_task_ids'])}")
            return 0

        task = s.find(s.tasks, next_task_id, "task")
        if task["status"] in ("blocked", "review", "in-progress"):
            stop_task_batch(
                s, state, batch,
                f"{task['id']} has status {task['status']}; batch cannot start it.",
            )
            return 2
        if task["status"] != "todo":
            stop_task_batch(s, state, batch, f"{task['id']} has unexpected status {task['status']}.")
            return 2
        unfinished_dependencies = [
            dependency_id for dependency_id in task.get("depends_on", [])
            if s.find(s.tasks, dependency_id, "task")["status"] not in ("done", "cancelled")
        ]
        if unfinished_dependencies:
            stop_task_batch(
                s, state, batch,
                f"{task['id']} has unmet dependencies: {', '.join(unfinished_dependencies)}.",
            )
            return 2

        batch["active_task_id"] = task["id"]
        save_batch_state(s, state)
        update_args = argparse.Namespace(
            root=str(s.root),
            id=task["id"],
            status="in-progress",
            autonomous=False,
            milestone=None,
            cr=None,
            docs_updated=None,
            docs_not_needed=None,
            ui=None,
            evidence=None,
            note=None,
        )
        try:
            task_tracking.cmd_task_update(update_args)
        except SdlcError as exc:
            batch["active_task_id"] = None
            stop_task_batch(s, state, batch, f"Could not start {task['id']}: {exc}")
            raise
        s = state_store.open_store(args)
        state = load_batch_state(s)
        batch = s.find(state["batches"], args.id, "batch")
        s.log(
            "task-batch-task-start",
            id=batch["id"],
            task_id=task["id"],
            paths=batch["task_paths"][task["id"]],
        )
        print(
            f"{batch['id']} started {task['id']}. Complete its normal implementation, "
            "verification, documentation, and human-review steps, then run this command again."
        )
        return 0
    except SdlcError as exc:
        if batch["status"] in ("authorized", "running"):
            stop_task_batch(s, state, batch, str(exc))
        raise
