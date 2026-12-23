"""Project root discovery, identifiers and the `.sdlc/` state store."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import seams
from .core import (
    CLARIFICATION_FILENAME, CR_FILENAME, DEFAULT_DOCS_ROOT, DEFAULT_REQUIREMENTS_ROOT,
    DISCUSSION_FILENAME, GATES, SdlcError, STATE_DIR,
)


def find_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / STATE_DIR / "project.json").is_file():
            return candidate
    raise SdlcError(
        'No SDLC project found. Run: python sdlc/tools/sdlc.py init --name "<project name>"'
    )


def next_id(items: list[dict], prefix: str) -> str:
    numbers = [
        int(m.group(1))
        for item in items
        if (m := re.fullmatch(rf"{prefix}-(\d+)", item.get("id", "")))
    ]
    return f"{prefix}-{max(numbers, default=0) + 1:03d}"


def validate_repo_relative_path(root: Path, value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SdlcError(f"Configured {label} must be a non-empty repository-relative path.")
    path = Path(value)
    if path.is_absolute() or path.drive or not path.parts or any(part == ".." for part in path.parts):
        raise SdlcError(f"Configured {label} must be relative and must not contain parent traversal.")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise SdlcError(f"Configured {label} must resolve inside the project.")
    return path.as_posix()


class Store:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.dir = self.root / STATE_DIR

    def _load(self, name: str):
        return json.loads((self.dir / name).read_text(encoding="utf-8"))

    def _save(self, name: str, data) -> None:
        path = self.dir / name
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(path)

    def load_all(self):
        self.project = self._load("project.json")
        if self.project.get("mode") not in (None, "greenfield", "brownfield"):
            raise SdlcError(f"Unknown project mode {self.project.get('mode')!r}.")
        self.configured_root("docs")
        self.configured_root("requirements")
        self.requirements = self._load("requirements.json")
        self.tasks = self._load("tasks.json")
        try:
            self.change_requests = self._load(CR_FILENAME)
        except FileNotFoundError:
            self.change_requests = []
        try:
            self.discussions = self._load(DISCUSSION_FILENAME)
        except FileNotFoundError:
            self.discussions = {"questions": [], "decisions": []}
        try:
            self.clarifications = self._load(CLARIFICATION_FILENAME)
        except FileNotFoundError:
            self.clarifications = []
        except (OSError, ValueError) as exc:
            raise SdlcError(f"Cannot read {CLARIFICATION_FILENAME}: {exc}") from exc
        if not isinstance(self.clarifications, list):
            raise SdlcError(f"{CLARIFICATION_FILENAME} must contain a list of addenda.")
        milestones_path = self.dir / "milestones.json"
        self.milestones = (
            json.loads(milestones_path.read_text(encoding="utf-8"))
            if milestones_path.exists()
            else []
        )
        return self

    def configured_root(self, name: str) -> Path:
        defaults = {
            "docs": DEFAULT_DOCS_ROOT,
            "requirements": DEFAULT_REQUIREMENTS_ROOT,
        }
        if name not in defaults:
            raise SdlcError(f"Unknown configured project path {name!r}.")
        paths = self.project.get("paths", {})
        if not isinstance(paths, dict):
            raise SdlcError("Project paths must be an object.")
        raw = paths.get(name, defaults[name])
        relative = validate_repo_relative_path(self.root, raw, f"{name} path")
        return Path(relative)

    def map_project_path(self, path: Path) -> Path:
        if path.is_absolute():
            return path
        docs_root = self.configured_root("docs")
        requirements_root = self.configured_root("requirements")
        if path_is_within(path, docs_root) or path_is_within(path, requirements_root):
            return path
        if path.parts and path.parts[0] == DEFAULT_DOCS_ROOT:
            return docs_root.joinpath(*path.parts[1:])
        if path.parts and path.parts[0] == DEFAULT_REQUIREMENTS_ROOT:
            return requirements_root.joinpath(*path.parts[1:])
        return path

    def project_path(self, relative: str | Path) -> Path:
        path = self.map_project_path(Path(relative))
        target = path if path.is_absolute() else self.root / path
        if not target.resolve().is_relative_to(self.root.resolve()):
            raise SdlcError(f"Path must resolve inside the project: {relative}")
        return target

    def docs_relative(self, *parts: str) -> str:
        return (self.configured_root("docs").joinpath(*parts)).as_posix()

    def requirements_relative(self, *parts: str) -> str:
        return (self.configured_root("requirements").joinpath(*parts)).as_posix()

    def save_all(self) -> None:
        self._save("project.json", self.project)
        self._save("requirements.json", self.requirements)
        self._save("tasks.json", self.tasks)
        self._save("milestones.json", self.milestones)

    def save_discussions(self) -> None:
        self._save(DISCUSSION_FILENAME, self.discussions)

    def save_clarifications(self) -> None:
        self._save(CLARIFICATION_FILENAME, self.clarifications)

    def log(self, event: str, **details) -> None:
        with (self.dir / "history.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": seams.now(), "event": event, **details}) + "\n")

    def history(self) -> list[dict]:
        path = self.dir / "history.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def rel(self, path_str: str) -> str:
        path = Path(path_str)
        if not path.is_absolute():
            path = self.root / self.map_project_path(path)
        if not path.exists():
            raise SdlcError(f"File not found: {path_str}")
        try:
            return path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            raise SdlcError(f"File must be inside the project: {path_str}")

    def gate(self, gate_id: str) -> dict:
        gate_id = gate_id.upper()
        if gate_id not in GATES:
            raise SdlcError(f"Unknown gate {gate_id}. Valid: {', '.join(GATES)}")
        if gate_id == "UX" and "ux" not in self.project:
            raise SdlcError("The UX gate is off. The owner can enable it with `ux enable`.")
        return self.project["gates"][gate_id]

    def approved(self, gate_id: str) -> bool:
        gate = self.project["gates"].get(gate_id, {})
        return gate.get("status") == "approved" and (
            gate_id != "UX" or gate.get("requirements_baseline") == self.project["gates"]["G1"].get("baseline")
        )

    def find(self, items: list[dict], item_id: str, kind: str) -> dict:
        for item in items:
            if item["id"].upper() == item_id.upper():
                return item
        raise SdlcError(f"Unknown {kind} {item_id}")


def open_store(args) -> Store:
    root = Path(args.root).resolve() if args.root else find_root(Path.cwd().resolve())
    return Store(root).load_all()


def path_is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False
