"""Product documentation settings and task documentation outcomes."""
from __future__ import annotations

from pathlib import PureWindowsPath

from . import seams, state_store
from .core import CODE_TASK_TYPES, SdlcError


def documentation_enabled(s: state_store.Store) -> bool:
    return s.project.get("documentation", {}).get("enabled", False) is True


def task_requires_documentation(task: dict) -> bool:
    return task["type"] in CODE_TASK_TYPES and task["status"] != "cancelled"


def has_documentation_outcome(task: dict) -> bool:
    outcome = task.get("documentation_outcome")
    if not isinstance(outcome, dict):
        return False
    if outcome.keys() == {"paths"}:
        paths = outcome["paths"]
        return isinstance(paths, list) and bool(paths) and all(
            isinstance(path, str) and path.strip() for path in paths
        )
    if outcome.keys() == {"reason"}:
        reason = outcome["reason"]
        return isinstance(reason, str) and bool(reason.strip())
    return False


def missing_documentation_outcomes(s: state_store.Store) -> list[str]:
    return [
        task["id"] for task in s.tasks
        if task_requires_documentation(task) and not has_documentation_outcome(task)
    ]


def documentation_outcome_message(missing: list[str]) -> str:
    return (
        "Missing documentation outcomes: " + ", ".join(missing)
        + ". Record one with `task update <id> --docs-updated <path>` or `--docs-not-needed <reason>`."
    )


def documentation_update_path(s: state_store.Store, value: str) -> str:
    windows_path = PureWindowsPath(value)
    if windows_path.drive or windows_path.root:
        raise SdlcError("A documentation path must be repository-relative.")
    relative = state_store.validate_repo_relative_path(s.root, value.replace("\\", "/"), "documentation path")
    target = s.project_path(relative)
    docs_root = s.project_path(s.configured_root("docs"))
    resolved = target.resolve()
    root_document = (
        target.parent == s.root
        and target.name in {"README.md", "CHANGELOG.md"}
        and resolved == target
    )
    if not target.is_file() or not (
        root_document
        or (target.is_relative_to(docs_root) and resolved.is_relative_to(docs_root.resolve()))
    ):
        raise SdlcError(f"Not an existing project documentation file: {relative}.")
    return target.relative_to(s.root).as_posix()


def cmd_docs_status(args) -> int:
    s = state_store.open_store(args)
    print(f"Product documentation: {'enabled' if documentation_enabled(s) else 'disabled'}")
    missing = missing_documentation_outcomes(s)
    print("Tasks missing documentation outcomes: " + (", ".join(missing) if missing else "none"))
    return 0


def cmd_docs_configure(args) -> int:
    s = state_store.open_store(args)
    enabled = args.action == "enable"
    by = args.by.strip()
    if not by:
        raise SdlcError("Provide the human decision maker's name with --by.")
    if enabled == documentation_enabled(s):
        raise SdlcError(f"Product documentation is already {'enabled' if enabled else 'disabled'}.")
    if enabled:
        missing = missing_documentation_outcomes(s)
        if missing:
            raise SdlcError(documentation_outcome_message(missing))
        details = {}
    else:
        reason = args.reason.strip()
        if not reason:
            raise SdlcError("Provide a non-empty reason for disabling documentation with --reason.")
        details = {"reason": reason}
    seams.confirm_human("ENABLE DOCS" if enabled else "DISABLE DOCS")
    state = {"enabled": enabled, "by": by, "at": seams.now(), **details}
    s.project["documentation"] = state
    s._save("project.json", s.project)
    s.log(f"docs-{args.action}", **state)
    print(f"Product documentation: {'enabled' if enabled else 'disabled'}")
    return 0
