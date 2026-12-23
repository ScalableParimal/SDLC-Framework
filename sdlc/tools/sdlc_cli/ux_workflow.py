"""Opt-in UX workflow configuration, references and checks."""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from . import requirement_register, seams, state_store
from .core import CODE_TASK_TYPES, SdlcError, STATE_DIR

UX_LEVELS = ("lite", "standard")
UX_REFERENCE_TYPES = ("html", "url", "screenshot", "design-export")
UX_REFERENCE_FIDELITIES = ("strict", "adapt", "inspiration")
UX_REQUIRED_ARTIFACTS = {
    "docs/ux/ux-spec.md",
    "docs/ux/design-tokens.json",
    "docs/ux/prototype/index.html",
    "docs/ux/ux-validation.md",
}


def ux_ui_requirement_ids(s: state_store.Store) -> set[str]:
    baselined = {requirement["id"] for requirement in s.requirements
                 if requirement["status"] == "baselined"}
    return {
        requirement_id
        for task in s.tasks if task.get("ui") is True
        for requirement_id in task["requirements"]
        if requirement_id in baselined
    }


def print_ux_check(
    root: Path,
    docs_root: Path | None = None,
    ui_requirement_ids: set[str] | None = None,
) -> bool:
    from ux_check import check_ux

    errors, warnings = check_ux(root, docs_root, ui_requirement_ids)
    for message in errors:
        print(f"ERROR   {message}")
    for message in warnings:
        print(f"WARNING {message}")
    print(f"UX check: {len(errors)} error(s), {len(warnings)} warning(s).")
    return not errors


def report_ux_check(s: state_store.Store) -> bool:
    return print_ux_check(
        s.root, s.project_path("docs"), ux_ui_requirement_ids(s)
    )


def cmd_ux_check(args) -> int:
    root = Path(args.root).resolve() if args.root else state_store.find_root(Path.cwd().resolve())
    project_file = root / STATE_DIR / "project.json"
    if project_file.is_file():
        store = state_store.Store(root).load_all()
        return 0 if print_ux_check(
            root, store.project_path("docs"), ux_ui_requirement_ids(store)
        ) else 1
    return 0 if print_ux_check(root, root / "docs") else 1


def load_ux_reference_registry(s: state_store.Store) -> tuple[Path, dict]:
    path = s.project_path(s.docs_relative("ux", "references.json"))
    if not path.exists():
        return path, {"version": 1, "entries": []}
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"UX reference registry must contain valid JSON: {exc}") from exc
    from ux_check import reference_registry_errors

    registry_errors = reference_registry_errors(registry)
    if registry_errors:
        raise SdlcError(registry_errors[0])
    return path, registry


def cmd_ux_reference_add(args) -> int:
    s = state_store.open_store(args)
    ref_id = args.id.strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", ref_id):
        raise SdlcError(
            "Reference ID must be 1-64 letters, digits, hyphens or underscores "
            "and start with a letter or digit."
        )
    source = args.source.strip()
    if not source:
        raise SdlcError("Provide a non-empty reference source with --source.")
    if args.type == "url":
        try:
            parsed_source = urlsplit(source)
        except ValueError as exc:
            raise SdlcError("URL reference source is malformed.") from exc
        if (
            parsed_source.scheme not in ("http", "https")
            or not parsed_source.hostname
            or parsed_source.username
            or parsed_source.password
            or parsed_source.query
            or parsed_source.fragment
        ):
            raise SdlcError(
                "URL reference sources must be absolute HTTP(S) URLs without credentials, "
                "query strings or fragments."
            )
    requirements = [value.strip() for value in args.req]
    screens = [value.strip() for value in args.screen]
    if any(not value for value in requirements):
        raise SdlcError("Requirement IDs supplied with --req must not be empty.")
    if any(not value for value in screens):
        raise SdlcError("Screen IDs supplied with --screen must not be empty.")

    raw_asset = Path(args.path)
    if raw_asset.is_absolute():
        raise SdlcError("UX reference asset paths must be repository-relative.")
    asset_path = s.project_path(raw_asset)
    if not asset_path.exists():
        raise SdlcError(f"UX reference asset path does not exist: {args.path}")
    reference_dir = s.project_path(s.docs_relative("ux", "references", ref_id))
    if not asset_path.resolve().is_relative_to(reference_dir.resolve()):
        raise SdlcError(
            f"UX reference asset path must be inside docs/ux/references/{ref_id}/."
        )

    registry_path, registry = load_ux_reference_registry(s)
    if any(entry["id"].casefold() == ref_id.casefold() for entry in registry["entries"]):
        raise SdlcError(f"UX reference ID {ref_id} is already registered.")
    entry = {
        "id": ref_id,
        "type": args.type,
        "source": source,
        "license": args.license.strip(),
        "fidelity": args.fidelity,
        "requirements": requirements,
        "screens": screens,
        "captured_at": seams.now(),
        "path": s.rel(str(asset_path)),
    }
    registry["entries"].append(entry)

    temporary_path = None
    try:
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".references-", suffix=".tmp", dir=registry_path.parent
        )
        temporary_path = Path(temporary_name)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(registry, indent=2, ensure_ascii=False) + "\n")
        os.replace(temporary_path, registry_path)
    except OSError as exc:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as cleanup_exc:
                raise SdlcError(
                    f"Cannot write UX reference registry {registry_path}: {exc}; "
                    f"cannot remove temporary file {temporary_path}: {cleanup_exc}"
                ) from cleanup_exc
        raise SdlcError(f"Cannot write UX reference registry {registry_path}: {exc}") from exc
    print(f"Added UX reference {ref_id} to {s.rel(str(registry_path))}.")
    return 0


def cmd_ux_reference_list(args) -> int:
    s = state_store.open_store(args)
    _, registry = load_ux_reference_registry(s)
    if not registry["entries"]:
        print("No UX references registered.")
        return 0
    for entry in registry["entries"]:
        print(
            f"{entry['id']} [{entry.get('type', 'unknown')}] "
            f"{entry.get('fidelity', 'unknown')}: "
            f"{entry.get('source', '')} -> {entry.get('path', '')}"
        )
    return 0


def ux_unclassified_tasks(s: state_store.Store) -> list[str]:
    return [
        task["id"] for task in s.tasks
        if task["type"] in CODE_TASK_TYPES and task["status"] not in ("done", "cancelled")
        and "ui" not in task
    ]


def ux_classification_warning(s: state_store.Store) -> str | None:
    if "ux" in s.project and (unclassified := ux_unclassified_tasks(s)):
        return ("Unclassified UI scope: " + ", ".join(unclassified)
                + ". Classify with `task update <id> --ui` or `--no-ui`.")
    return None


def ux_surfaces(value: str) -> list[str]:
    surfaces = [surface.strip() for surface in value.split(",")]
    if not all(surfaces):
        raise SdlcError("Provide one or more non-empty UI surfaces with --surfaces.")
    if len({surface.casefold() for surface in surfaces}) != len(surfaces):
        raise SdlcError("UI surface names must be unique.")
    return surfaces


def cmd_ux_configure(args) -> int:
    s = state_store.open_store(args)
    current = s.project.get("ux")
    action = args.action
    by = args.by.strip()
    if not by:
        raise SdlcError("Provide the human decision maker's name with --by.")
    if action == "enable":
        requirement_register.require_requirements_approval(s, "enable the UX gate")
        if current is not None:
            raise SdlcError("The UX gate is already enabled. Use `ux set-level` to change its level.")
        desired = {"surfaces": ux_surfaces(args.surfaces), "level": args.level}
    else:
        if current is None:
            raise SdlcError("The UX gate is not enabled.")
        desired = None
        if action == "set-level":
            if s.project["gates"]["UX"]["status"] in ("approved", "pending"):
                raise SdlcError("Cannot change the UX level during or after UX approval.")
            if current["level"] == args.level:
                raise SdlcError(f"The UX level is already {args.level}.")
            desired = {**current, "level": args.level}

    if desired is not None:
        print(f"UX surfaces: {', '.join(desired['surfaces'])}; level: {desired['level']}")
    seams.confirm_human({"enable": "ENABLE UX", "set-level": "CHANGE UX LEVEL", "disable": "DISABLE UX"}[action])
    if desired is None:
        del s.project["ux"]
        del s.project["gates"]["UX"]
    else:
        s.project["ux"] = desired
        if action == "enable":
            s.project["gates"]["UX"] = {"status": "not-requested"}
    s._save("project.json", s.project)
    s.log(f"ux-{action}", by=by, configuration=desired)
    print(f"UX gate: {'disabled' if desired is None else 'enabled (' + desired['level'] + ')'}")
    if action == "enable" and (warning := ux_classification_warning(s)):
        print(f"WARNING {warning}")
    return 0
