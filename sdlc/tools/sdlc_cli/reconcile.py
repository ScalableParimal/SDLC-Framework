"""Tracker state reconciliation across worktrees."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import state_store, tracker_validation, verification_runner
from .core import (
    BATCHES_VERSION, CR_FILENAME, PENDING_SYNC_VERSION, RECONCILE_HISTORY_PATH,
    RECONCILE_STATE_FILES, SdlcError, STATE_DIR,
)

_RECONCILE_MISSING = object()


def _reconcile_same(left: object, right: object) -> bool:
    return (
        left is _RECONCILE_MISSING and right is _RECONCILE_MISSING
    ) or (
        left is not _RECONCILE_MISSING
        and right is not _RECONCILE_MISSING
        and left == right
    )


def _reconcile_merge_value(
    base: object,
    ours: object,
    theirs: object,
    path: str,
    conflicts: list[str],
    *,
    atomic: bool = False,
) -> object:
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    if not atomic and isinstance(ours, dict) and isinstance(theirs, dict):
        base_object = base if isinstance(base, dict) else {}
        keys = dict.fromkeys((*base_object, *ours, *theirs))
        merged = {}
        for key in keys:
            value = _reconcile_merge_value(
                base_object.get(key, _RECONCILE_MISSING),
                ours.get(key, _RECONCILE_MISSING),
                theirs.get(key, _RECONCILE_MISSING),
                f"{path}.{key}",
                conflicts,
            )
            if value is not _RECONCILE_MISSING:
                merged[key] = value
        return merged
    conflicts.append(f"{path} changed differently on both branches.")
    return ours


def _reconcile_record_map(records: object, path: str, key: str) -> dict[str, dict]:
    if not isinstance(records, list):
        raise SdlcError(f"{path} must be an array of records.")
    result = {}
    for record in records:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get(key), str)
            or not record[key].strip()
        ):
            raise SdlcError(f"{path} contains a record without a valid {key}.")
        record_id = record[key]
        if record_id in result:
            raise SdlcError(f"{path} contains duplicate {key} {record_id}.")
        result[record_id] = record
    return result


def _reconcile_merge_records(
    base: object,
    ours: object,
    theirs: object,
    path: str,
    conflicts: list[str],
    *,
    key: str = "id",
    atomic: bool = False,
) -> object:
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    base_records = [] if base is _RECONCILE_MISSING else base
    ours_records = [] if ours is _RECONCILE_MISSING else ours
    theirs_records = [] if theirs is _RECONCILE_MISSING else theirs
    base_by_id = _reconcile_record_map(base_records, path, key)
    ours_by_id = _reconcile_record_map(ours_records, path, key)
    theirs_by_id = _reconcile_record_map(theirs_records, path, key)
    merged_by_id = {}
    all_ids = dict.fromkeys((*base_by_id, *ours_by_id, *theirs_by_id))
    for record_id in all_ids:
        before = base_by_id.get(record_id, _RECONCILE_MISSING)
        left = ours_by_id.get(record_id, _RECONCILE_MISSING)
        right = theirs_by_id.get(record_id, _RECONCILE_MISSING)
        if (
            before is _RECONCILE_MISSING
            and left is not _RECONCILE_MISSING
            and right is not _RECONCILE_MISSING
            and not _reconcile_same(left, right)
        ):
            conflicts.append(
                f"{path}:{record_id} was added differently on both branches (ID collision)."
            )
            continue
        merged = _reconcile_merge_value(
            before, left, right, f"{path}:{record_id}", conflicts, atomic=atomic
        )
        if merged is not _RECONCILE_MISSING:
            merged_by_id[record_id] = merged

    base_order = list(base_by_id)
    ours_order = list(ours_by_id)
    theirs_order = list(theirs_by_id)

    def base_record_order(side_order: list[str]) -> list[str]:
        return [record_id for record_id in side_order if record_id in base_by_id]

    ours_base_order = base_record_order(ours_order)
    theirs_base_order = base_record_order(theirs_order)
    expected_ours_order = [record_id for record_id in base_order if record_id in ours_by_id]
    expected_theirs_order = [record_id for record_id in base_order if record_id in theirs_by_id]
    ours_reordered = ours_base_order != expected_ours_order
    theirs_reordered = theirs_base_order != expected_theirs_order
    if ours_reordered and theirs_reordered and ours_base_order != theirs_base_order:
        conflicts.append(f"{path} record order changed differently on both branches.")
    chosen_order = (
        ours_base_order if ours_reordered
        else theirs_base_order if theirs_reordered
        else base_order
    )
    ordered_ids = [record_id for record_id in chosen_order if record_id in merged_by_id]
    ordered_ids.extend(
        record_id for record_id in base_order
        if record_id in merged_by_id and record_id not in ordered_ids
    )
    ordered_ids.extend(
        record_id for record_id in (*ours_order, *theirs_order)
        if record_id not in base_by_id and record_id in merged_by_id
        and record_id not in ordered_ids
    )
    return [merged_by_id[record_id] for record_id in ordered_ids]


def _reconcile_merge_mapping(
    base: object,
    ours: object,
    theirs: object,
    path: str,
    conflicts: list[str],
    *,
    atomic: bool = False,
) -> object:
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    base_map = {} if base is _RECONCILE_MISSING else base
    ours_map = {} if ours is _RECONCILE_MISSING else ours
    theirs_map = {} if theirs is _RECONCILE_MISSING else theirs
    if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
        conflicts.append(f"{path} is not a supported record mapping.")
        return ours
    merged = {}
    keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
    for record_id in keys:
        before = base_map.get(record_id, _RECONCILE_MISSING)
        left = ours_map.get(record_id, _RECONCILE_MISSING)
        right = theirs_map.get(record_id, _RECONCILE_MISSING)
        if (
            before is _RECONCILE_MISSING
            and left is not _RECONCILE_MISSING
            and right is not _RECONCILE_MISSING
            and not _reconcile_same(left, right)
        ):
            conflicts.append(
                f"{path}:{record_id} was added differently on both branches (ID collision)."
            )
            continue
        value = _reconcile_merge_value(
            before, left, right, f"{path}:{record_id}", conflicts, atomic=atomic
        )
        if value is not _RECONCILE_MISSING:
            merged[record_id] = value
    return merged


def _reconcile_merge_json(
    path: str,
    kind: str,
    base: object,
    ours: object,
    theirs: object,
    conflicts: list[str],
) -> object:
    if kind == "sync":
        states = (base, ours, theirs)
        for state in states:
            if state is _RECONCILE_MISSING:
                continue
            if (
                not isinstance(state, dict)
                or type(state.get("version")) is not int
                or state.get("version") != PENDING_SYNC_VERSION
                or not isinstance(state.get("entries"), list)
            ):
                conflicts.append(
                    f"{path} must contain version {PENDING_SYNC_VERSION} and an entries list."
                )
                return ours
        base_records = [] if base is _RECONCILE_MISSING else base["entries"]
        ours_records = [] if ours is _RECONCILE_MISSING else ours["entries"]
        theirs_records = [] if theirs is _RECONCILE_MISSING else theirs["entries"]
        return {
            "version": PENDING_SYNC_VERSION,
            "entries": _reconcile_merge_records(
                base_records,
                ours_records,
                theirs_records,
                f"{path}.entries",
                conflicts,
                atomic=True,
            ),
        }
    if kind == "batches":
        states = (base, ours, theirs)
        for state in states:
            if state is _RECONCILE_MISSING:
                continue
            if (
                not isinstance(state, dict)
                or type(state.get("version")) is not int
                or state.get("version") != BATCHES_VERSION
                or not isinstance(state.get("batches"), list)
            ):
                conflicts.append(
                    f"{path} must contain version {BATCHES_VERSION} and a batches list."
                )
                return ours
        base_records = [] if base is _RECONCILE_MISSING else base["batches"]
        ours_records = [] if ours is _RECONCILE_MISSING else ours["batches"]
        theirs_records = [] if theirs is _RECONCILE_MISSING else theirs["batches"]
        return {
            "version": BATCHES_VERSION,
            "batches": _reconcile_merge_records(
                base_records,
                ours_records,
                theirs_records,
                f"{path}.batches",
                conflicts,
                atomic=True,
            ),
        }
    if kind == "records":
        return _reconcile_merge_records(
            base, ours, theirs, path, conflicts,
            atomic=path == f"{STATE_DIR}/{CR_FILENAME}",
        )
    if kind == "discussions":
        if _reconcile_same(ours, theirs):
            return ours
        if _reconcile_same(ours, base):
            return theirs
        if _reconcile_same(theirs, base):
            return ours
        states = (base, ours, theirs)
        base_map = {} if base is _RECONCILE_MISSING else base
        ours_map = {} if ours is _RECONCILE_MISSING else ours
        theirs_map = {} if theirs is _RECONCILE_MISSING else theirs
        if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
            conflicts.append(f"{path} is not a supported discussion registry.")
            return ours
        for state in states:
            if state is not _RECONCILE_MISSING and any(
                not isinstance(state.get(field), list)
                for field in ("questions", "decisions")
            ):
                conflicts.append(
                    f"{path} must contain question and decision lists."
                )
                return ours
        merged = {}
        keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
        keys.update(dict.fromkeys(("questions", "decisions")))
        for field in keys:
            before = (
                [] if base is _RECONCILE_MISSING else base_map.get(field, _RECONCILE_MISSING)
            )
            left = (
                [] if ours is _RECONCILE_MISSING else ours_map.get(field, _RECONCILE_MISSING)
            )
            right = (
                [] if theirs is _RECONCILE_MISSING else theirs_map.get(field, _RECONCILE_MISSING)
            )
            if field in ("questions", "decisions"):
                value = _reconcile_merge_records(
                    before, left, right, f"{path}.{field}", conflicts
                )
            else:
                value = _reconcile_merge_value(
                    before, left, right, f"{path}.{field}", conflicts
                )
            if value is not _RECONCILE_MISSING:
                merged[field] = value
        return merged
    if kind == "project":
        if _reconcile_same(ours, theirs):
            return ours
        if _reconcile_same(ours, base):
            return theirs
        if _reconcile_same(theirs, base):
            return ours
        base_map = base if isinstance(base, dict) else {}
        ours_map = ours if isinstance(ours, dict) else {}
        theirs_map = theirs if isinstance(theirs, dict) else {}
        if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
            conflicts.append(f"{path} is not a supported project object.")
            return ours
        merged = {}
        keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
        for field in keys:
            before = base_map.get(field, _RECONCILE_MISSING)
            left = ours_map.get(field, _RECONCILE_MISSING)
            right = theirs_map.get(field, _RECONCILE_MISSING)
            if field == "gates":
                value = _reconcile_merge_mapping(
                    before, left, right, f"{path}.gates", conflicts, atomic=True
                )
            elif field == "deployments":
                value = _reconcile_merge_records(
                    before, left, right, f"{path}.deployments", conflicts, atomic=True
                )
            else:
                value = _reconcile_merge_value(
                    before, left, right, f"{path}.{field}", conflicts
                )
            if value is not _RECONCILE_MISSING:
                merged[field] = value
        return merged

    record_field = {
        "verification": "commands",
        "evidence": "entries",
        "security": "decisions",
    }[kind]
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    base_map = base if isinstance(base, dict) else {}
    ours_map = ours if isinstance(ours, dict) else {}
    theirs_map = theirs if isinstance(theirs, dict) else {}
    if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
        conflicts.append(f"{path} is not a supported versioned registry.")
        return ours
    merged = {}
    keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
    for field in keys:
        before = base_map.get(field, _RECONCILE_MISSING)
        left = ours_map.get(field, _RECONCILE_MISSING)
        right = theirs_map.get(field, _RECONCILE_MISSING)
        if field == record_field:
            value = _reconcile_merge_records(
                before, left, right, f"{path}.{field}", conflicts,
                key="name" if kind == "verification" else "id",
                atomic=kind == "security",
            )
        else:
            value = _reconcile_merge_value(
                before, left, right, f"{path}.{field}", conflicts
            )
        if value is not _RECONCILE_MISSING:
            merged[field] = value
    return merged


def _reconcile_parse_json(raw: object, path: str) -> object:
    if raw is _RECONCILE_MISSING:
        return _RECONCILE_MISSING
    if not isinstance(raw, bytes):
        raise SdlcError(f"{path} state bytes are malformed.")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"{path} contains invalid JSON: {exc}") from exc


def _reconcile_event_scope(event: dict) -> tuple[str, str] | None:
    name = event.get("event")
    if isinstance(name, str) and name.startswith("gate-"):
        return ("gate", str(event.get("gate", "")))
    if name in ("cr-approve", "cr-reject"):
        return ("change-request", str(event.get("id", "")))
    if name in ("deploy-approve", "deploy-supersede"):
        return ("deployment", str(event.get("id", "")))
    if name in ("security-risk-decision", "security-incomplete-ack"):
        decision = event.get("decision")
        if isinstance(decision, dict):
            scope_id = decision.get("finding_id") or decision.get("run_id")
            return ("security", str(scope_id or ""))
    if isinstance(name, str) and name.startswith("ux-"):
        return ("ux", "configuration")
    return None


def _reconcile_parse_history(raw: object, path: str) -> list[dict]:
    if raw is _RECONCILE_MISSING:
        return []
    return [event for event, _ in _reconcile_history_lines(raw, path)]


def _reconcile_history_lines(raw: bytes, path: str) -> list[tuple[dict, bytes]]:
    if not isinstance(raw, bytes):
        raise SdlcError(f"{path} state bytes are malformed.")
    try:
        lines = raw.splitlines(keepends=True)
        events = []
        for line in lines:
            if not line.strip():
                continue
            event = json.loads(line.decode("utf-8"))
            events.append((event, line))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"{path} contains invalid JSONL: {exc}") from exc
    if any(not isinstance(event, dict) for event, _ in events):
        raise SdlcError(f"{path} must contain only JSON objects.")
    return events


def _reconcile_merge_history(
    base_raw: object,
    ours_raw: object,
    theirs_raw: object,
    path: str,
    conflicts: list[str],
) -> bytes:
    base_lines = [] if base_raw is _RECONCILE_MISSING else _reconcile_history_lines(base_raw, path)
    ours_lines = [] if ours_raw is _RECONCILE_MISSING else _reconcile_history_lines(ours_raw, path)
    theirs_lines = [] if theirs_raw is _RECONCILE_MISSING else _reconcile_history_lines(theirs_raw, path)
    base = [event for event, _ in base_lines]
    ours = [event for event, _ in ours_lines]
    theirs = [event for event, _ in theirs_lines]
    if ours[:len(base)] != base or theirs[:len(base)] != base:
        conflicts.append(f"{path} is not append-only from the common history prefix.")
        return b""
    ours_tail, theirs_tail = ours_lines[len(base):], theirs_lines[len(base):]
    ours_scopes = {}
    theirs_scopes = {}
    for lines, scopes in ((ours_tail, ours_scopes), (theirs_tail, theirs_scopes)):
        for event, _ in lines:
            scope = _reconcile_event_scope(event)
            if scope is not None:
                scopes.setdefault(scope, []).append(event)
    for scope in ours_scopes.keys() & theirs_scopes.keys():
        if ours_scopes[scope] != theirs_scopes[scope]:
            conflicts.append(
                f"{path} has different human decision events for {scope[0]} {scope[1]}."
            )

    merged_tail = []
    left_index = right_index = 0
    while left_index < len(ours_tail) or right_index < len(theirs_tail):
        if left_index >= len(ours_tail):
            event, raw_line = theirs_tail[right_index]
            right_index += 1
        elif right_index >= len(theirs_tail):
            event, raw_line = ours_tail[left_index]
            left_index += 1
        elif str(ours_tail[left_index][0].get("at", "")) <= str(theirs_tail[right_index][0].get("at", "")):
            event, raw_line = ours_tail[left_index]
            left_index += 1
        else:
            event, raw_line = theirs_tail[right_index]
            right_index += 1
        merged_tail.append(raw_line if raw_line.endswith((b"\n", b"\r")) else raw_line + b"\n")
    prefix = base_raw if isinstance(base_raw, bytes) else b""
    if prefix and not prefix.endswith((b"\n", b"\r")):
        prefix += b"\n"
    return prefix + b"".join(merged_tail)


def _reconcile_git_output(root: Path, *args: str, allow_failure: bool = False) -> bytes:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=False,
        )
    except OSError as exc:
        raise SdlcError(f"Cannot run Git for state reconciliation: {exc}") from exc
    if proc.returncode != 0 and not allow_failure:
        detail = proc.stderr.decode("utf-8", errors="replace").strip()
        raise SdlcError(f"Git {args[0]} failed during state reconciliation: {detail}")
    return proc.stdout


def _reconcile_tree_files(root: Path, revision: str) -> dict[str, bytes]:
    raw_paths = _reconcile_git_output(
        root, "ls-tree", "-r", "--name-only", "-z", revision, "--", STATE_DIR
    )
    paths = [path.decode("utf-8") for path in raw_paths.split(b"\0") if path]
    result = {}
    for path in paths:
        result[path] = _reconcile_git_output(root, "show", f"{revision}:{path}")
    return result


def _reconcile_git_context(s: state_store.Store) -> tuple[str, str, str]:
    top_level = _reconcile_git_output(
        s.root, "rev-parse", "--show-toplevel"
    ).decode("utf-8").strip()
    if os.path.normcase(str(Path(top_level).resolve())) != os.path.normcase(str(s.root.resolve())):
        raise SdlcError("State reconciliation must run from the Git repository root.")
    git_path = _reconcile_git_output(
        s.root, "rev-parse", "--git-path", "MERGE_HEAD"
    ).decode("utf-8").strip()
    merge_head_path = Path(git_path)
    if not merge_head_path.is_absolute():
        merge_head_path = s.root / merge_head_path
    try:
        merge_heads = [
            line.strip()
            for line in merge_head_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    except FileNotFoundError as exc:
        raise SdlcError("No Git merge is in progress; state reconcile is read-only and merge-only.") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise SdlcError(f"Cannot read Git merge state: {exc}") from exc
    if len(merge_heads) != 1 or not re.fullmatch(r"[0-9a-fA-F]{40,64}", merge_heads[0]):
        raise SdlcError("State reconciliation supports one Git merge head at a time.")
    ours = _reconcile_git_output(s.root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
    theirs = merge_heads[0]
    base = _reconcile_git_output(s.root, "merge-base", ours, theirs).decode("ascii").strip()
    return base, ours, theirs


def _reconcile_semantic_value(path: str, raw: bytes) -> object:
    if path == RECONCILE_HISTORY_PATH:
        return _reconcile_parse_history(raw, path)
    return _reconcile_parse_json(raw, path)


def _reconcile_conflict_worktree_matches(
    s: state_store.Store, path: str, stages: dict[int, bytes], current: bytes
) -> bool:
    if 2 not in stages or 3 not in stages:
        return False
    lines = current.splitlines()
    ours_headers = [line for line in lines if line.startswith(b"<<<<<<< ")]
    theirs_headers = [line for line in lines if line.startswith(b">>>>>>> ")]
    base_headers = [line for line in lines if line.startswith(b"||||||| ")]
    if not ours_headers or not theirs_headers:
        return False
    labels = [
        ours_headers[0][8:],
        base_headers[0][8:] if base_headers else b"BASE",
        theirs_headers[-1][8:],
    ]
    marker_size = len(ours_headers[0]) - len(ours_headers[0].lstrip(b"<"))
    if marker_size < 7 or any(not label or len(label) > 256 for label in labels):
        return False
    style = _reconcile_git_output(
        s.root, "config", "--get", "merge.conflictStyle", allow_failure=True
    ).decode("utf-8", errors="replace").strip() or "merge"
    style_flags = {
        "merge": [],
        "diff3": ["--diff3"],
        "zdiff3": ["--zdiff3"],
    }
    if style not in style_flags:
        return False
    style_order = [style, *(candidate for candidate in style_flags if candidate != style)]
    try:
        with tempfile.TemporaryDirectory(prefix="sdlc-conflict-check-") as temp:
            root = Path(temp)
            ours_path, base_path, theirs_path = (
                root / "ours",
                root / "base",
                root / "theirs",
            )
            ours_path.write_bytes(stages[2])
            base_path.write_bytes(stages.get(1, b""))
            theirs_path.write_bytes(stages[3])
            for candidate_style in style_order:
                try:
                    proc = subprocess.run(
                        [
                            "git", "-C", str(s.root), "merge-file", "-p",
                            *style_flags[candidate_style],
                            f"--marker-size={marker_size}",
                            "-L", labels[0].decode("utf-8", errors="strict"),
                            "-L", labels[1].decode("utf-8", errors="strict"),
                            "-L", labels[2].decode("utf-8", errors="strict"),
                            str(ours_path), str(base_path), str(theirs_path),
                        ],
                        capture_output=True,
                        text=False,
                    )
                except OSError:
                    return False
                if proc.returncode in (0, 1) and (
                    proc.stdout.replace(b"\r\n", b"\n")
                    == current.replace(b"\r\n", b"\n")
                ):
                    return True
    except (OSError, UnicodeDecodeError):
        return False
    return False


def _reconcile_plan(s: state_store.Store) -> tuple[dict[str, bytes | None], list[str], set[str], str, str, str]:
    base_ref, ours_ref, theirs_ref = _reconcile_git_context(s)
    base_files = _reconcile_tree_files(s.root, base_ref)
    ours_files = _reconcile_tree_files(s.root, ours_ref)
    theirs_files = _reconcile_tree_files(s.root, theirs_ref)
    conflicts = []
    known_paths = set(RECONCILE_STATE_FILES) | {RECONCILE_HISTORY_PATH}
    tracked_paths = set(base_files) | set(ours_files) | set(theirs_files)
    for path in known_paths:
        target = s.root / Path(path)
        if target.is_symlink():
            conflicts.append(f"{path} is a symbolic link; refusing to reconcile it.")
        elif target.exists() and path not in tracked_paths:
            conflicts.append(f"{path} exists in the worktree but is not tracked by Git.")
    for path in tracked_paths:
        if path in known_paths:
            continue
        if not (
            base_files.get(path) == ours_files.get(path) == theirs_files.get(path)
        ):
            conflicts.append(f"{path} changed but has no supported reconciliation schema.")

    outputs: dict[str, bytes | None] = {}
    all_paths = set(base_files) | set(ours_files) | set(theirs_files)
    for path in sorted(all_paths & known_paths):
        base_raw = base_files.get(path, _RECONCILE_MISSING)
        ours_raw = ours_files.get(path, _RECONCILE_MISSING)
        theirs_raw = theirs_files.get(path, _RECONCILE_MISSING)
        if path == RECONCILE_HISTORY_PATH:
            outputs[path] = _reconcile_merge_history(
                base_raw, ours_raw, theirs_raw, path, conflicts
            )
            continue
        kind = RECONCILE_STATE_FILES[path]
        merged = _reconcile_merge_json(
            path,
            kind,
            _reconcile_parse_json(base_raw, path),
            _reconcile_parse_json(ours_raw, path),
            _reconcile_parse_json(theirs_raw, path),
            conflicts,
        )
        if merged is _RECONCILE_MISSING:
            outputs[path] = None
        else:
            outputs[path] = (json.dumps(merged, indent=2) + "\n").encode("utf-8")

    for required in (
        f"{STATE_DIR}/project.json",
        f"{STATE_DIR}/requirements.json",
        f"{STATE_DIR}/tasks.json",
        RECONCILE_HISTORY_PATH,
    ):
        if outputs.get(required) is None:
            conflicts.append(f"Required tracker state {required} cannot be deleted.")

    unmerged_output = _reconcile_git_output(
        s.root, "ls-files", "-u", "-z", "--", STATE_DIR
    )
    unmerged_stages: dict[str, dict[int, bytes]] = {}
    for entry in unmerged_output.split(b"\0"):
        if not entry:
            continue
        try:
            metadata, raw_path = entry.split(b"\t", 1)
            stage = int(metadata.split()[-1])
            path = raw_path.decode("utf-8")
        except (IndexError, ValueError, UnicodeDecodeError) as exc:
            raise SdlcError("Git returned an unsupported unmerged tracker path.") from exc
        unmerged_stages.setdefault(path, {})[stage] = _reconcile_git_output(
            s.root, "show", f":{stage}:{path}"
        )
    unmerged_paths = set(unmerged_stages)

    untracked_output = _reconcile_git_output(
        s.root, "ls-files", "--others", "-z", "--", STATE_DIR
    )
    untracked = [path.decode("utf-8") for path in untracked_output.split(b"\0") if path]
    if untracked:
        conflicts.append(
            "Untracked tracker state prevents reconciliation: " + ", ".join(sorted(untracked))
        )
    for path in unmerged_paths:
        if path not in known_paths:
            conflicts.append(f"{path} has an unresolved conflict with no supported schema.")
            continue
        expected_stages = {
            1: base_files.get(path),
            2: ours_files.get(path),
            3: theirs_files.get(path),
        }
        for stage, content in unmerged_stages[path].items():
            if expected_stages.get(stage) != content:
                conflicts.append(
                    f"{path} index stage {stage} differs from its Git merge source."
                )
        target = s.root / Path(path)
        if target.is_symlink():
            conflicts.append(f"{path} is a symbolic link; refusing to replace it.")
            continue
        try:
            current = target.read_bytes()
        except OSError as exc:
            conflicts.append(f"{path} cannot be read from the worktree: {exc}")
            continue
        if not _reconcile_conflict_worktree_matches(
            s, path, unmerged_stages[path], current
        ):
            conflicts.append(
                f"{path} worktree conflict differs from Git's merge output; resolve it through "
                "tracker operations first."
            )

    index_entries = _reconcile_git_output(
        s.root, "ls-files", "--stage", "-z", "--", STATE_DIR
    )
    stage_zero_paths = set()
    for entry in index_entries.split(b"\0"):
        if not entry:
            continue
        try:
            metadata, raw_path = entry.split(b"\t", 1)
            stage = metadata.split()[-1]
            if stage == b"0":
                stage_zero_paths.add(raw_path.decode("utf-8"))
        except (IndexError, UnicodeDecodeError) as exc:
            raise SdlcError("Git returned an unsupported tracker index entry.") from exc
    for path in sorted((set(outputs) & stage_zero_paths) - unmerged_paths):
        target = s.root / Path(path)
        if target.is_symlink():
            conflicts.append(f"{path} is a symbolic link; refusing to reconcile it.")
            continue
        try:
            worktree = target.read_bytes()
            index = _reconcile_git_output(s.root, "show", f":{path}")
            if _reconcile_semantic_value(path, worktree) != _reconcile_semantic_value(path, index):
                conflicts.append(f"{path} has unstaged worktree edits; refusing to overwrite them.")
                continue
            planned = outputs[path]
            if planned is None or _reconcile_semantic_value(path, index) != _reconcile_semantic_value(path, planned):
                conflicts.append(
                    f"{path} differs from the conflict-free merge plan; refusing to overwrite staged state."
                )
        except (OSError, SdlcError, UnicodeDecodeError, ValueError) as exc:
            conflicts.append(f"{path} index/worktree state is invalid: {exc}")
    return outputs, conflicts, unmerged_paths, base_ref, ours_ref, theirs_ref


def _validate_reconcile_candidate(
    s: state_store.Store, outputs: dict[str, bytes | None]
) -> tuple[list[str], list[str]]:
    try:
        with tempfile.TemporaryDirectory(prefix="sdlc-reconcile-") as staging:
            candidate_dir = Path(staging) / STATE_DIR
            shutil.copytree(s.dir, candidate_dir)
            for path, content in outputs.items():
                target = candidate_dir / Path(path).name
                if content is None:
                    target.unlink(missing_ok=True)
                else:
                    target.write_bytes(content)
            candidate = state_store.Store(s.root)
            candidate.dir = candidate_dir
            candidate.load_all()
            errors, warnings = tracker_validation.find_issues(candidate)
            try:
                verification_runner.load_verification_commands(candidate)
            except SdlcError as exc:
                errors.append(str(exc))
            try:
                verification_runner.load_external_evidence(candidate)
            except SdlcError as exc:
                errors.append(str(exc))
            return errors, warnings
    except (OSError, SdlcError, ValueError, KeyError, TypeError) as exc:
        return [f"Cannot validate reconciled tracker state: {exc}"], []


def _apply_reconcile_outputs(
    s: state_store.Store, outputs: dict[str, bytes | None], paths: set[str]
) -> list[str]:
    changed = []
    for path in sorted(paths):
        if path not in outputs:
            continue
        target = s.root / Path(path)
        current = target.read_bytes() if target.exists() else None
        if current != outputs[path]:
            changed.append(path)
    if not changed:
        return []
    if s.dir.is_symlink():
        raise SdlcError("The .sdlc directory is a symbolic link; refusing to write reconciled state.")
    replaced = []
    backups = {}
    try:
        with tempfile.TemporaryDirectory(prefix=".state-reconcile-", dir=s.dir) as staging:
            staging_dir = Path(staging)
            for index, path in enumerate(changed):
                target = s.root / Path(path)
                if target.is_symlink():
                    raise SdlcError(f"{path} is a symbolic link; refusing to replace it.")
                backups[path] = target.read_bytes() if target.exists() else None
                content = outputs[path]
                if content is None:
                    if target.exists():
                        target.unlink()
                else:
                    pending = staging_dir / f"pending-{index}.json"
                    pending.write_bytes(content)
                    os.replace(pending, target)
                replaced.append(path)
    except (OSError, SdlcError) as exc:
        rollback_errors = []
        for index, path in enumerate(reversed(replaced)):
            target = s.root / Path(path)
            original = backups[path]
            try:
                if original is None:
                    if target.exists():
                        target.unlink()
                else:
                    with tempfile.TemporaryDirectory(
                        prefix=".state-reconcile-rollback-", dir=s.dir
                    ) as restore_dir:
                        restore_path = Path(restore_dir) / f"restore-{index}.json"
                        restore_path.write_bytes(original)
                        os.replace(restore_path, target)
            except OSError as rollback_exc:
                rollback_errors.append(f"{path}: {rollback_exc}")
        if rollback_errors:
            raise SdlcError(
                f"Reconciliation write failed ({exc}); rollback also failed for "
                + "; ".join(rollback_errors)
            ) from exc
        raise SdlcError(f"Reconciliation write failed; prior files were restored: {exc}") from exc
    return changed


def cmd_state_reconcile(args) -> int:
    root = Path(args.root).resolve() if args.root else state_store.find_root(Path.cwd().resolve())
    s = state_store.Store(root)
    if not (s.dir / "project.json").is_file():
        raise SdlcError("No SDLC project found. Run `sdlc init` before reconciliation.")
    outputs, conflicts, unmerged_paths, base_ref, ours_ref, theirs_ref = _reconcile_plan(s)
    print(f"Merge base: {base_ref}")
    print(f"Current branch: {ours_ref}")
    print(f"Merging branch: {theirs_ref}")
    for path, content in sorted(outputs.items()):
        if content is None:
            print(f"Plan: delete {path}")
        else:
            print(f"Plan: reconcile {path} ({len(content)} bytes)")
    for conflict in conflicts:
        print(f"CONFLICT: {conflict}")
    if conflicts:
        print("No tracker files were changed.")
        return 1

    errors, warnings = _validate_reconcile_candidate(s, outputs)
    for error in errors:
        print(f"ERROR: {error}")
    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        print("No tracker files were changed.")
        return 1
    if not args.apply:
        print("Preview only; no tracker files or Git index entries were changed.")
        return 0

    changed = _apply_reconcile_outputs(s, outputs, unmerged_paths)
    if not changed:
        print("No unresolved tracker files required changes.")
        return 0
    print("Reconciled " + ", ".join(changed) + ".")
    print("Stage the reviewed results with git add; this command does not stage or commit.")
    return 0
