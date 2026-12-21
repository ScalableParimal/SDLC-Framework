#!/usr/bin/env python3
"""Install (or upgrade) the Agentic SDLC framework into another repository.

    python sdlc/tools/install.py <target-dir> [--requirements spec.md] [--name "Project"] [--git-init]

Framework file changes are recorded in an installation manifest. Existing lifecycle state
and product documents are preserved unless explicitly selected for initialization or copy.
First-time installs skip files that differ unless --force is given. Existing installations
use an ownership-aware upgrade preview instead.
Standard library only.
"""
from __future__ import annotations

import argparse
import filecmp
import hashlib
import json
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from urllib.parse import urlsplit

SOURCE = Path(__file__).resolve().parents[2]
DEFAULT_DOCS_ROOT = "docs"
DEFAULT_REQUIREMENTS_ROOT = "requirements"
MARKER_BEGIN = "<!-- sdlc-framework:begin -->"
MARKER_END = "<!-- sdlc-framework:end -->"
MANAGED_INSTRUCTIONS = {"AGENTS.md", ".github/copilot-instructions.md"}

# Framework-owned files and folders, relative to the repository root.
MANIFEST = [
    "AGENTS.md",
    ".github/copilot-instructions.md",
    ".github/agents/sdlc.agent.md",
    ".github/prompts",
    ".github/workflows/sdlc-governance.yml",
    ".github/workflows/security-scan.yml",
    "security",
    "sdlc",
    "requirements/README.md",
]
GITIGNORE_LINES = [
    "__pycache__/",
    "*.pyc",
    ".sdlc/*.tmp",
    ".env",
    ".env.*",
    "security-output/",
]
SKIP_PARTS = {"__pycache__"}
INSTALLATION_MANIFEST = ".sdlc/installation-manifest.json"
PROJECT_FILE = ".sdlc/project.json"
VERSION_FILE = "sdlc/VERSION"
RELEASE_PATTERN = re.compile(
    r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"
)


class InstallerError(Exception):
    """A safe, actionable installer preflight failure."""


@dataclass
class InstallPlan:
    result: dict[str, list[str]]
    writes: list[tuple[str, Path, Path, bytes | None]]
    requirement_copies: list[tuple[str, str, Path, Path]]
    gitignore_content: bytes | None
    gitignore_status: str
    framework_release: str


@dataclass(frozen=True)
class UpgradeAction:
    path: str
    status: str
    before: str | None
    content: bytes | None = None
    scope: str = "file"
    reason: str = ""

    def hash_data(self) -> tuple:
        return (
            self.path, self.status, self.before, self.scope, self.reason,
            None if self.content is None else fingerprint(self.content),
        )


@dataclass(frozen=True)
class UpgradePlan:
    target: Path
    release: str
    bundle_digest: str
    receipt: dict
    receipt_before: str | None
    actions: tuple[UpgradeAction, ...]
    release_summary: str
    notes: tuple[tuple[str, str], ...]
    digest: str


def fingerprint(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def is_framework_release(value: object) -> bool:
    return isinstance(value, str) and RELEASE_PATTERN.fullmatch(value) is not None


def read_framework_release() -> str:
    path = SOURCE / VERSION_FILE
    try:
        release = path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError) as exc:
        raise InstallerError(f"Cannot read framework release from {path}: {exc}") from exc
    if not is_framework_release(release):
        raise InstallerError(f"Invalid framework release in {path}; expected X.Y.Z with an optional prerelease.")
    return release


def framework_files() -> list[Path]:
    files: list[Path] = []
    for entry in MANIFEST:
        path = SOURCE / entry
        if path.is_dir():
            files.extend(
                p for p in sorted(path.rglob("*"))
                if p.is_file() and not SKIP_PARTS & set(p.parts) and p.suffix != ".pyc"
            )
        elif path.is_file():
            files.append(path)
        else:
            raise SystemExit(f"error: framework file missing from source: {entry}")
    return files


def framework_digest(files: list[tuple[str, bytes]]) -> str:
    return fingerprint(json.dumps([
        (relative, fingerprint(content)) for relative, content in files
    ], separators=(",", ":")).encode("utf-8"))


def validate_relative_path(root: Path, value: str, label: str) -> str:
    if not value.strip():
        raise InstallerError(f"{label} must be a non-empty repository-relative path.")
    relative = Path(value)
    if relative.is_absolute() or relative.drive or not relative.parts or any(
        part == ".." for part in relative.parts
    ):
        raise InstallerError(f"{label} must be relative and must not contain parent traversal.")
    if not (root / relative).resolve().is_relative_to(root.resolve()):
        raise InstallerError(f"{label} must resolve inside the target repository.")
    return relative.as_posix()


def target_path(root: Path, relative: str) -> Path:
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()):
        raise InstallerError(f"Target path resolves outside the repository: {relative}")
    return path


def validate_directory_destination(root: Path, relative: str) -> None:
    path = target_path(root, relative)
    if path.exists() and not path.is_dir():
        raise InstallerError(f"configured path is not a directory: {relative}")
    current = root
    for part in Path(relative).parts:
        current = current / part
        if current.exists() and not current.is_dir():
            raise InstallerError(
                f"configured path has a non-directory parent: {current.relative_to(root).as_posix()}"
            )


def destination_conflict(root: Path, relative: str) -> str | None:
    path = target_path(root, relative)
    if path.is_symlink():
        return "destination is a symbolic link"
    if path.exists() and not path.is_file():
        return "destination is not a regular file"
    parent = root
    for part in Path(relative).parts[:-1]:
        parent = parent / part
        if parent.exists() and not parent.is_dir():
            return f"parent path is not a directory: {parent.relative_to(root).as_posix()}"
    return None


def managed_section_bounds(path: str, current_text: str) -> tuple[int, int, int, int] | None:
    begin_count = current_text.count(MARKER_BEGIN)
    end_count = current_text.count(MARKER_END)
    if begin_count == 0 and end_count == 0:
        return None
    if begin_count != 1 or end_count != 1:
        raise InstallerError(f"{path} has missing or duplicate framework markers.")

    begin = current_text.index(MARKER_BEGIN)
    end = current_text.index(MARKER_END)
    if begin >= end:
        raise InstallerError(f"{path} has reversed framework markers.")
    begin_line_start = current_text.rfind("\n", 0, begin) + 1
    begin_line_end = current_text.find("\n", begin)
    end_line_start = current_text.rfind("\n", 0, end) + 1
    end_line_end = current_text.find("\n", end)
    begin_line = current_text[begin_line_start:begin_line_end if begin_line_end >= 0 else len(current_text)]
    end_line = current_text[end_line_start:end_line_end if end_line_end >= 0 else len(current_text)]
    if begin_line.strip() != MARKER_BEGIN or end_line.strip() != MARKER_END:
        raise InstallerError(f"{path} framework markers must each be on a separate line.")
    return begin_line_start, begin_line_end + 1, end_line_start, (
        end_line_end + 1 if end_line_end >= 0 else len(current_text)
    )


def managed_instruction_content(path: str, existing: bytes, framework: bytes) -> bytes:
    try:
        current_text = existing.decode("utf-8")
        framework_text = framework.decode("utf-8").rstrip("\r\n").replace("\r\n", "\n")
    except UnicodeError as exc:
        raise InstallerError(f"{path} and its framework source must be UTF-8.") from exc
    bounds = managed_section_bounds(path, current_text)
    if bounds is None:
        newline = "\r\n" if "\r\n" in current_text else "\n"
        section = framework_text.replace("\n", newline)
        content = f"{MARKER_BEGIN}{newline}{section}{newline}{MARKER_END}{newline}"
        if existing == framework:
            return content.encode("utf-8")
        separator = "" if not current_text else newline * (1 if current_text.endswith(("\n", "\r")) else 2)
        return existing + separator.encode("utf-8") + content.encode("utf-8")
    start, body_start, end_marker, _ = bounds
    # Line endings follow the product-owned text outside the markers, never the framework source.
    outside = current_text[:start] + current_text[end_marker:]
    newline = "\r\n" if "\r\n" in outside else "\n"
    content = (
        current_text[:body_start]
        + framework_text.replace("\n", newline)
        + newline
        + current_text[end_marker:]
    )
    return content.encode("utf-8")


def merged_gitignore(target: Path) -> tuple[bytes | None, str]:
    path = target / ".gitignore"
    if path.is_symlink():
        raise InstallerError(".gitignore is a symbolic link; refusing to modify it.")
    if path.exists() and not path.is_file():
        raise InstallerError(".gitignore exists but is not a regular file.")
    try:
        text = path.read_bytes().decode("utf-8") if path.exists() else ""
    except (OSError, UnicodeError) as exc:
        raise InstallerError(f"Cannot read .gitignore as UTF-8: {exc}") from exc
    existing = text.splitlines()
    missing = [line for line in GITIGNORE_LINES if line not in existing]
    if not missing:
        return None, "unchanged"
    # Append only; existing bytes and line endings stay untouched.
    newline = "\r\n" if "\r\n" in text else "\n"
    prefix = text if not text or text.endswith(("\n", "\r")) else text + newline
    addition = newline.join(([""] if text else []) + ["# Agentic SDLC framework", *missing]) + newline
    return (prefix + addition).encode("utf-8"), f"added {len(missing)} line(s)"


def plan_install(
    target: Path,
    force: bool = False,
    adopt: bool = False,
    exclude_github_workflows: bool = False,
    requirements: tuple[Path, ...] = (),
    requirements_dir: str = DEFAULT_REQUIREMENTS_ROOT,
) -> InstallPlan:
    framework_release = read_framework_release()
    result = {
        "added": [],
        "updated": [],
        "merged": [],
        "unchanged": [],
        "skipped": [],
        "collisions": [],
        "excluded": [],
    }
    writes: list[tuple[str, Path, Path, bytes | None]] = []
    requirement_copies: list[tuple[str, str, Path, Path]] = []
    planned_destinations: set[str] = set()

    def collision(relative: str, reason: str) -> None:
        result["collisions"].append(f"{relative}: {reason}")
        result["skipped"].append(relative)

    for source in framework_files():
        source_relative = source.relative_to(SOURCE).as_posix()
        if exclude_github_workflows and source_relative.startswith(".github/workflows/"):
            result["excluded"].append(source_relative)
            continue
        source_path = Path(source_relative)
        if source_path.parts[0] == DEFAULT_REQUIREMENTS_ROOT:
            destination_relative = (Path(requirements_dir) / Path(*source_path.parts[1:])).as_posix()
        else:
            destination_relative = source_relative
        if destination_relative in planned_destinations:
            collision(destination_relative, "multiple framework files target the same path")
            continue
        planned_destinations.add(destination_relative)
        conflict = destination_conflict(target, destination_relative)
        if conflict:
            collision(destination_relative, conflict)
            continue

        destination = target_path(target, destination_relative)
        source_is_managed = source_relative in MANAGED_INSTRUCTIONS
        if adopt and source_is_managed and destination.exists():
            try:
                previous = destination.read_bytes()
                framework = source.read_bytes()
            except OSError as exc:
                raise InstallerError(f"Cannot preflight {destination_relative}: {exc}") from exc
            content = managed_instruction_content(destination_relative, previous, framework)
            if content == previous:
                result["unchanged"].append(destination_relative)
            else:
                result["merged"].append(destination_relative)
                writes.append(("write", source, destination, content))
            continue

        if not destination.exists():
            if adopt and source_is_managed:
                try:
                    content = managed_instruction_content(
                        destination_relative, b"", source.read_bytes()
                    )
                except OSError as exc:
                    raise InstallerError(f"Cannot read framework source {source_relative}: {exc}") from exc
                writes.append(("write", source, destination, content))
            else:
                writes.append(("copy", source, destination, None))
            result["added"].append(destination_relative)
        elif filecmp.cmp(source, destination, shallow=False):
            result["unchanged"].append(destination_relative)
        elif force:
            result["updated"].append(destination_relative)
            writes.append(("copy", source, destination, None))
        else:
            collision(destination_relative, "destination differs from the framework file")

    for document in requirements:
        destination_relative = (Path(requirements_dir) / document.name).as_posix()
        if (destination_relative in planned_destinations
                or Path(destination_relative) == Path(INSTALLATION_MANIFEST)):
            requirement_copies.append(("collision", destination_relative, document, target))
            result["collisions"].append(
                f"{destination_relative}: another planned file has the same destination"
            )
            result["skipped"].append(destination_relative)
            continue
        planned_destinations.add(destination_relative)
        conflict = destination_conflict(target, destination_relative)
        if conflict:
            requirement_copies.append(("collision", destination_relative, document, target))
            result["collisions"].append(f"{destination_relative}: {conflict}")
            result["skipped"].append(destination_relative)
            continue
        destination = target_path(target, destination_relative)
        if destination.exists() and not filecmp.cmp(document, destination, shallow=False):
            requirement_copies.append(("collision", destination_relative, document, target))
            result["collisions"].append(
                f"{destination_relative}: an existing file has different contents"
            )
            result["skipped"].append(destination_relative)
        else:
            requirement_copies.append(("copy", destination_relative, document, destination))

    gitignore_content, gitignore_status = merged_gitignore(target)
    return InstallPlan(
        result, writes, requirement_copies, gitignore_content, gitignore_status, framework_release
    )


def manifest_path_is_safe(relative: str) -> bool:
    parts = relative.split("/")
    windows = PureWindowsPath(relative)
    return (
        all(part and part not in {".", ".."} and not part.endswith((".", " "))
            and not any(c in part for c in '\\\x00:<>|"*?') and not PureWindowsPath(part).is_reserved()
            for part in parts)
        and not windows.drive and not windows.root
        and all(part.casefold() != ".git" for part in parts)
        and parts[0].casefold() != ".sdlc"
        and PurePosixPath(relative).as_posix() == relative
    )


def parse_installation_manifest(content: bytes, label: str) -> dict:
    def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key: {key}")
            result[key] = value
        return result

    def digest(value: object, prefix: str = "") -> bool:
        return isinstance(value, str) and re.fullmatch(prefix + r"[0-9a-f]{64}", value) is not None

    try:
        receipt = json.loads(content.decode("utf-8"), object_pairs_hook=unique_keys)
    except (UnicodeError, ValueError) as exc:
        raise InstallerError(f"Invalid installation manifest: {label}: {exc}") from exc
    if (not isinstance(receipt, dict) or type(receipt.get("schema_version")) is not int
            or receipt["schema_version"] != 1 or not isinstance(receipt.get("entries"), dict)):
        raise InstallerError(f"Unsupported or invalid installation manifest: {label}")
    seen = set()
    for relative, entry in receipt["entries"].items():
        if not manifest_path_is_safe(relative) or relative.casefold() in seen:
            raise InstallerError(f"Invalid or ambiguous installation manifest path: {relative!r}")
        seen.add(relative.casefold())
        if (
            not isinstance(entry, dict)
            or entry.get("action") not in ("added", "updated", "merged")
            or entry.get("scope") not in ("file", "managed-section")
            or (entry["scope"] == "managed-section" and relative not in MANAGED_INSTRUCTIONS)
            or type(entry.get("installer_created")) is not bool
            or not digest(entry.get("framework_version"), "sha256:")
            or ("framework_release" in entry and not is_framework_release(entry["framework_release"]))
            or not digest(entry.get("installed_sha256"))
            or "prior_sha256" not in entry
            or (entry["prior_sha256"] is not None and not digest(entry["prior_sha256"]))
        ):
            raise InstallerError(f"Invalid installation manifest entry: {relative!r}")
    return receipt


def read_installation_manifest(path: Path) -> dict:
    if not path.exists():
        return {"schema_version": 1, "entries": {}}
    return parse_installation_manifest(path.read_bytes(), str(path))


def classify_ownership(relative: str, content: bytes, entry: dict | None) -> tuple[str, bytes | None, str]:
    if entry is None:
        return "review", None, "no installer ownership record"
    scope = entry["scope"]
    try:
        current_hash = applied_fingerprint(relative, content, scope)
    except (UnicodeError, InstallerError):
        return "review", None, "managed instruction section is invalid"
    if current_hash != entry["installed_sha256"]:
        return "review", None, "installed content fingerprint does not match"
    if scope == "managed-section":
        text = content.decode("utf-8")
        bounds = managed_section_bounds(relative, text)
        if bounds is not None:
            start, _, _, end = bounds
            outside = (text[:start] + text[end:]).encode("utf-8")
            if outside or not entry["installer_created"]:
                return "transform", outside, "remove only the recorded framework section"
    if entry["installer_created"]:
        return "exclude", None, "unchanged installer-created file"
    return "review", None, "installer changed a pre-existing file"


def write_installation_manifest(path: Path, receipt: dict) -> None:
    atomic_write(path, receipt_content(receipt))


def receipt_content(receipt: dict) -> bytes:
    return (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")


def atomic_write(path: Path, content: bytes, verify: Callable[[], None] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        if verify is not None:
            verify()
        if path.exists():
            temporary.chmod(stat.S_IMODE(path.stat().st_mode) & 0o777)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def applied_fingerprint(relative: str, content: bytes | None, scope: str) -> str | None:
    if content is None:
        return None
    if scope == "managed-section":
        text = content.decode("utf-8")
        bounds = managed_section_bounds(relative, text)
        if bounds is None:
            return None
        start, _, _, end = bounds
        return fingerprint(text[start:end].replace("\r\n", "\n").encode("utf-8"))
    return fingerprint(content)


def upgrade_input(root: Path, relative: str) -> tuple[bytes | None, str]:
    path = root
    parts = relative.split("/")
    for index, part in enumerate(parts):
        path /= part
        if path.is_symlink() or path.resolve() != path:
            return None, f"linked path: {'/'.join(parts[:index + 1])}"
        if not path.exists():
            return None, ""
        if index < len(parts) - 1:
            if not path.is_dir():
                return None, f"non-directory parent: {'/'.join(parts[:index + 1])}"
        elif not path.is_file():
            return None, "destination is not a regular file"
    return path.read_bytes(), ""


def existing_installation(target: Path) -> bool:
    for relative in (INSTALLATION_MANIFEST, VERSION_FILE, "sdlc/tools/sdlc.py"):
        path = target / relative
        if path.exists() or path.is_symlink():
            return True
    for relative in MANAGED_INSTRUCTIONS:
        content, _ = upgrade_input(target, relative)
        if content is not None and MARKER_BEGIN.encode() in content and MARKER_END.encode() in content:
            try:
                if managed_section_bounds(relative, content.decode("utf-8")) is not None:
                    return True
            except (InstallerError, UnicodeError):
                # Broken markers alone do not identify an installed framework.
                continue
    return False


def upgrade_requirements_dir(project: bytes | None, requested: str | None, target: Path) -> str:
    if project is None:
        return validate_relative_path(
            target, requested if requested is not None else DEFAULT_REQUIREMENTS_ROOT, "requirements directory"
        )
    try:
        data = json.loads(project)
    except (UnicodeError, ValueError) as exc:
        raise InstallerError(f"Invalid target project configuration: {exc}") from exc
    paths = data.get("paths", {}) if isinstance(data, dict) else None
    configured = paths.get("requirements", DEFAULT_REQUIREMENTS_ROOT) if isinstance(paths, dict) else None
    if not isinstance(configured, str):
        raise InstallerError("Invalid requirements directory in target project configuration.")
    configured = validate_relative_path(target, configured, "configured requirements directory")
    if requested is not None and validate_relative_path(target, requested, "requirements directory") != configured:
        raise InstallerError("Upgrade cannot change the project's configured requirements directory.")
    return configured


def release_order(release: str) -> tuple:
    version, separator, prerelease = release.partition("-")
    numbers = tuple((len(part), part) for part in version.split("."))
    tags = tuple(
        (0, len(part.lstrip("0")), part.lstrip("0")) if part.isdigit() else (1, 0, part)
        for part in prerelease.split(".")
    )
    return numbers, not separator, tags


def upgrade_release_notes(release: str, entries: dict) -> tuple[str, tuple[tuple[str, str], ...]]:
    recorded = {entry.get("framework_release") for entry in entries.values()}
    installed = next(iter(recorded)) if len(recorded) == 1 else None
    if installed is None:
        known = sorted((value for value in recorded if value is not None), key=release_order)
        summary = "Previous release: unknown"
        if known:
            summary += f" (mixed receipt entries; recorded releases: {', '.join(known)})"
    else:
        summary = f"Previous release: {installed} (from receipt)"
    selected = {release}
    notes_dir = SOURCE / "docs" / "release"
    prefix = "release-notes-"
    if installed is not None:
        for path in notes_dir.glob(f"{prefix}*.md"):
            version = path.stem.removeprefix(prefix)
            if is_framework_release(version) and release_order(installed) < release_order(version) <= release_order(release):
                selected.add(version)
    notes = []
    for version in sorted(selected, key=release_order):
        relative = f"docs/release/{prefix}{version}.md"
        content, blocked = upgrade_input(SOURCE, relative)
        if blocked:
            raise InstallerError(f"Unsafe release notes path {relative}: {blocked}")
        if content is not None:
            notes.append((version, content.decode("utf-8")))
    return summary, tuple(notes)


def plan_upgrade(
    target: Path,
    replacements: tuple[str, ...] = (),
    *,
    adopt: bool = False,
    exclude_github_workflows: bool = False,
    requirements_dir: str | None = None,
    prune_obsolete: bool = False,
) -> UpgradePlan:
    if target.is_relative_to(SOURCE) or not target.is_dir():
        raise InstallerError("Upgrade requires an existing target directory outside the framework source.")
    if any(not manifest_path_is_safe(path) for path in replacements):
        raise InstallerError("--replace requires exact, safe repository-relative paths as shown in the preview.")
    selected = set(replacements)
    if len(selected) != len(replacements):
        raise InstallerError("Duplicate --replace paths; select each conflict only once.")
    release = read_framework_release()
    project_bytes, project_blocked = upgrade_input(target, PROJECT_FILE)
    receipt_bytes, receipt_blocked = upgrade_input(target, INSTALLATION_MANIFEST)
    if project_blocked or receipt_blocked:
        raise InstallerError(f"Unsafe target tracker path: {project_blocked or receipt_blocked}")
    requirements_dir = upgrade_requirements_dir(project_bytes, requirements_dir, target)
    receipt = (
        parse_installation_manifest(receipt_bytes, INSTALLATION_MANIFEST)
        if receipt_bytes is not None else {"schema_version": 1, "entries": {}}
    )
    entries = receipt["entries"]
    action_list: list[UpgradeAction] = []
    bundle: list[tuple[str, bytes]] = []
    destinations: dict[str, str] = {}
    receipt_keys = {path.casefold(): path for path in entries}
    for source in sorted(framework_files()):
        relative = source.relative_to(SOURCE).as_posix()
        framework, blocked = upgrade_input(SOURCE, relative)
        if blocked or framework is None:
            raise InstallerError(f"Unsafe framework source {relative}: {blocked or 'missing file'}")
        bundle.append((relative, framework))
        destination = relative
        if relative.startswith(f"{DEFAULT_REQUIREMENTS_ROOT}/"):
            destination = f"{requirements_dir}/{relative.split('/', 1)[1]}"
        key = destination.casefold()
        if not manifest_path_is_safe(destination) or key in destinations:
            raise InstallerError(f"Invalid or ambiguous upgrade destination: {destination}")
        destinations[key] = destination
        if exclude_github_workflows and relative.startswith(".github/workflows/"):
            action_list.append(UpgradeAction(destination, "excluded", None, reason="GitHub workflows excluded"))
            continue
        prior, blocked = upgrade_input(target, destination)
        before = None if prior is None else fingerprint(prior)
        entry = entries.get(destination)
        if blocked or receipt_keys.get(key, destination) != destination:
            action_list.append(UpgradeAction(
                destination, "conflict", before, reason=blocked or "receipt path differs in case"
            ))
            continue
        scope, desired = "file", framework
        if relative in MANAGED_INSTRUCTIONS:
            try:
                marker_bounds = managed_section_bounds(destination, prior.decode("utf-8")) if prior is not None else None
                if marker_bounds is not None or (
                    adopt and (prior is None or entry is None or entry["scope"] == "managed-section")
                ):
                    scope = "managed-section"
                    desired = managed_instruction_content(destination, prior or b"", framework)
            except (InstallerError, UnicodeError) as exc:
                action_list.append(UpgradeAction(destination, "conflict", before, reason=str(exc)))
                continue
        if prior is None:
            action_list.append(UpgradeAction(destination, "added", before, desired, scope))
        elif prior == desired:
            recorded = entry is not None and (
                entry["installed_sha256"] == applied_fingerprint(destination, prior, entry["scope"])
            )
            reason = "" if recorded else "matches source; current content has no matching receipt fingerprint"
            action_list.append(UpgradeAction(destination, "unchanged", before, reason=reason))
        else:
            owned = entry is not None and (entry["scope"] == "managed-section" or entry["installer_created"])
            matches = (
                owned and entry["installed_sha256"] == applied_fingerprint(destination, prior, entry["scope"])
            )
            status = "merged" if scope == "managed-section" else "updated"
            if matches or destination in selected:
                reason = "explicit replacement of a conflict" if not matches else ""
                if not matches:
                    selected.remove(destination)
                action_list.append(UpgradeAction(destination, status, before, desired, scope, reason))
            else:
                reason = "installed content changed" if owned else "ownership is unverified"
                action_list.append(UpgradeAction(destination, "conflict", before, reason=reason))
    if selected:
        raise InstallerError("--replace paths must be replaceable conflicts: " + ", ".join(sorted(selected)))
    for relative in sorted(entries):
        if relative.casefold() in destinations or relative == ".gitignore" or (
            exclude_github_workflows and relative.startswith(".github/workflows/")
        ):
            continue
        prior, blocked = upgrade_input(target, relative)
        if prior is not None:
            ownership, remaining, reason = classify_ownership(relative, prior, entries[relative])
            before = fingerprint(prior)
            if ownership != "review" and prune_obsolete:
                status = "removed" if ownership == "exclude" else "pruned"
                action_list.append(UpgradeAction(relative, status, before, remaining, reason=reason))
            else:
                if ownership != "review":
                    reason += "; eligible with --prune-obsolete"
                action_list.append(UpgradeAction(relative, "obsolete", before, reason=reason))
            continue
        action_list.append(UpgradeAction(
            relative, "obsolete", None, reason=blocked or "already absent",
        ))
    actions = tuple(sorted(action_list, key=lambda action: action.path))
    bundle_digest = framework_digest(bundle)
    release_summary, notes = upgrade_release_notes(release, entries)
    receipt_before = None if receipt_bytes is None else fingerprint(receipt_bytes)
    data = {
        "target": str(target), "release": release, "bundle": bundle_digest,
        "project": None if project_bytes is None else fingerprint(project_bytes),
        "receipt": receipt_before,
        "actions": [action.hash_data() for action in actions],
        "notes": notes, "adopt": adopt, "exclude_github_workflows": exclude_github_workflows,
        "requirements_dir": requirements_dir, "replace": sorted(replacements), "prune_obsolete": prune_obsolete,
    }
    digest = fingerprint(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8"))
    return UpgradePlan(target, release, bundle_digest, receipt, receipt_before, actions, release_summary, notes, digest)


def print_upgrade_plan(plan: UpgradePlan) -> None:
    print(f"Upgrade source release: {plan.release}")
    print(plan.release_summary)
    print(f"Source bundle: sha256:{plan.bundle_digest}")
    for action in plan.actions:
        print(f"[dry-run] {action.status:<9} {action.path}" + (f": {action.reason}" if action.reason else ""))
    for release, notes in plan.notes:
        print(f"\nRelease notes for {release}:\n{notes.rstrip()}")
    if not any(release == plan.release for release, _ in plan.notes):
        print(f"Release notes for {plan.release}: not available in the framework source.")
    print(f"Plan hash: {plan.digest}")
    print("Dry run: nothing was written.")


def require_plan_hash(plan: UpgradePlan, expected: str) -> None:
    if plan.digest != expected:
        raise InstallerError("Upgrade plan hash does not match; run a fresh --dry-run before applying.")


def recheck_upgrade_input(target: Path, relative: str, expected: str | None) -> bytes | None:
    prior, blocked = upgrade_input(target, relative)
    if blocked:
        raise InstallerError(f"{relative}: {blocked}; run a fresh --dry-run.")
    if (None if prior is None else fingerprint(prior)) != expected:
        raise InstallerError(f"{relative} changed after planning; run a fresh --dry-run.")
    return prior


def apply_upgrade(plan: UpgradePlan) -> None:
    writes = [action for action in plan.actions if action.content is not None or action.status == "removed"]
    entries = dict(plan.receipt["entries"])
    receipt = {**plan.receipt, "entries": entries}
    expected_receipt = plan.receipt_before
    applied: list[str] = []
    for action in writes:
        destination = plan.target / action.path
        replaced = False

        def verify_receipt() -> None:
            recheck_upgrade_input(plan.target, INSTALLATION_MANIFEST, expected_receipt)

        def verify_destination() -> None:
            recheck_upgrade_input(plan.target, action.path, action.before)

        try:
            verify_receipt()
            prior = recheck_upgrade_input(plan.target, action.path, action.before)
            content = action.content
            if action.status == "removed":
                destination.unlink()
            else:
                assert content is not None
                atomic_write(destination, content, verify_destination)
            replaced = True
            if action.status in {"removed", "pruned"}:
                del entries[action.path]
            else:
                prior_hash = applied_fingerprint(action.path, prior, action.scope)
                installed_hash = applied_fingerprint(action.path, content, action.scope)
                original = entries.get(action.path, {})
                created = prior is None or (
                    original.get("installer_created") is True
                    and original.get("scope") == action.scope
                    and original.get("installed_sha256") == prior_hash
                )
                entries[action.path] = {
                    "action": action.status,
                    "scope": action.scope,
                    "framework_version": f"sha256:{plan.bundle_digest}",
                    "framework_release": plan.release,
                    "prior_sha256": prior_hash,
                    "installed_sha256": installed_hash,
                    "installer_created": created,
                }
            serialized = receipt_content(receipt)
            atomic_write(plan.target / INSTALLATION_MANIFEST, serialized, verify_receipt)
            expected_receipt = fingerprint(serialized)
        except (InstallerError, OSError, UnicodeError) as exc:
            remaining = writes[len(applied) + int(replaced):]
            ambiguous = f"\nApplied without a receipt update (review required): {action.path}" if replaced else ""
            raise InstallerError(
                f"Upgrade apply incomplete at {action.path}: {exc}\n"
                f"Applied and recorded: {', '.join(applied) or 'none'}{ambiguous}\n"
                f"Not applied: {', '.join(item.path for item in remaining) or 'none'}\n"
                "No automatic rollback was performed. Run a fresh --dry-run before retrying."
            ) from exc
        applied.append(action.path)
        print(f"Applied {action.status}: {action.path}")
    print(f"Applied and recorded {len(applied)} reviewed file change(s).")
    for action in plan.actions:
        if action.status == "conflict":
            print(f"Preserved conflict: {action.path}: {action.reason}")


def validate_upgrade(target: Path) -> int:
    validator = SOURCE / "sdlc" / "tools" / "sdlc.py"
    print("Post-upgrade validation (trusted framework source):")
    try:
        if not validator.is_file() or validator.resolve() != validator:
            raise InstallerError(f"Trusted validator is missing or linked: {validator}")
        result = subprocess.run(
            [sys.executable, "-E", "-S", "-B", "-X", "utf8", str(validator), "--root", str(target), "validate"],
            cwd=SOURCE, capture_output=True, encoding="utf-8", errors="replace", timeout=60, check=False,
        )
    except (InstallerError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"Post-upgrade validation could not complete: {exc}. Applied changes were not rolled back.",
              file=sys.stderr)
        return 1
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        print(f"Post-upgrade validation failed (exit {result.returncode}). Applied changes were not rolled back.",
              file=sys.stderr)
        return 1
    print("Post-upgrade validation finished (exit 0; see any warnings above).")
    return 0


def apply_plan(target: Path, plan: InstallPlan) -> None:
    if plan.writes or plan.gitignore_content is not None:
        receipt_path = target_path(target, INSTALLATION_MANIFEST)
        conflict = destination_conflict(target, INSTALLATION_MANIFEST)
        if conflict or receipt_path.parent.is_symlink() or receipt_path.parent.resolve() != receipt_path.parent:
            raise InstallerError(f"Unsafe installation manifest destination: {conflict or 'linked state directory'}")
        receipt = read_installation_manifest(receipt_path)
        entries = receipt["entries"]
        keys = {relative.casefold(): relative for relative in entries}
        for _, _, destination, _ in plan.writes:
            relative = destination.relative_to(target).as_posix()
            if not manifest_path_is_safe(relative) or keys.get(relative.casefold(), relative) != relative:
                raise InstallerError(f"Cannot record unsafe or ambiguous installed path: {relative!r}")
            keys[relative.casefold()] = relative
        version = framework_digest([
            (path.relative_to(SOURCE).as_posix(), path.read_bytes())
            for path in sorted(framework_files())
        ])
        changed = False

        def apply(destination: Path, action: str, scope: str, writer: Callable[[], object]) -> None:
            nonlocal changed
            relative = destination.relative_to(target).as_posix()
            prior = destination.read_bytes() if destination.exists() else None
            prior_hash = applied_fingerprint(relative, prior, scope)
            original = entries.get(relative, {})
            created = prior is None or (
                original.get("installer_created") is True
                and original.get("scope") == scope
                and original.get("installed_sha256") == prior_hash
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            writer()
            installed_hash = applied_fingerprint(relative, destination.read_bytes(), scope)
            entries[relative] = {
                "action": action,
                "scope": scope,
                "framework_version": f"sha256:{version}",
                "framework_release": plan.framework_release,
                "prior_sha256": prior_hash,
                "installed_sha256": installed_hash,
                "installer_created": created,
            }
            changed = True

        actions = {path: kind for kind in ("added", "updated", "merged") for path in plan.result[kind]}
        try:
            for operation, source, destination, content in plan.writes:
                relative = destination.relative_to(target).as_posix()
                if operation == "write" and content is not None:
                    apply(destination, actions[relative], "managed-section",
                          lambda: destination.write_bytes(content))
                else:
                    apply(destination, actions[relative], "file",
                          lambda: shutil.copy2(source, destination))
            if (ignore_content := plan.gitignore_content) is not None:
                ignore = target / ".gitignore"
                action = "merged" if ignore.exists() else "added"
                apply(ignore, action, "file", lambda: ignore.write_bytes(ignore_content))
        finally:
            if changed:
                write_installation_manifest(receipt_path, receipt)
    target.mkdir(parents=True, exist_ok=True)
    for action, _, source, destination in plan.requirement_copies:
        if action == "copy":
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)


def install(
    target: Path,
    force: bool = False,
    dry: bool = False,
    adopt: bool = False,
    exclude_github_workflows: bool = False,
    requirements: tuple[Path, ...] = (),
    requirements_dir: str = DEFAULT_REQUIREMENTS_ROOT,
) -> dict[str, list[str]]:
    target = target.resolve()
    if target == SOURCE:
        raise InstallerError("target is the framework source itself.")
    if existing_installation(target):
        raise InstallerError("Target already has a framework installation; use the installer CLI to preview an upgrade.")
    requirements_dir = validate_relative_path(target, requirements_dir, "requirements directory")
    plan = plan_install(
        target, force, adopt, exclude_github_workflows, requirements, requirements_dir
    )
    if not dry:
        apply_plan(target, plan)
    return plan.result


def github_remote(url: str) -> bool:
    if url.lower().startswith(("git@github.com:", "github.com:")):
        return True
    return urlsplit(url).hostname == "github.com"


def hosting_note(target: Path) -> str:
    try:
        remotes = subprocess.run(
            ["git", "remote", "-v"],
            cwd=target,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "Hosting: unknown (could not inspect Git remotes)."
    urls = [parts[1] for line in remotes.stdout.splitlines() if len(parts := line.split()) >= 2]
    if remotes.returncode != 0 or not urls:
        return "Hosting: unknown (no Git remote could be determined)."
    if any(github_remote(url) for url in urls):
        return "Hosting: GitHub remote detected."
    return "Hosting: not GitHub (configured remotes do not use github.com)."


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="install", description=__doc__.splitlines()[0])
    parser.add_argument("target", help="Repository folder to install into (created if missing)")
    parser.add_argument("--force", action="store_true", help="Overwrite differing files on first-time installation only")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change")
    parser.add_argument("--upgrade", action="store_true", help="Preview a legacy installation without discovery metadata")
    parser.add_argument("--replace", action="append", default=[], metavar="PATH",
                        help="Select an exact conflicting path from an upgrade preview (repeatable)")
    parser.add_argument("--apply-plan", metavar="SHA256", help="Require a matching reviewed upgrade plan hash")
    parser.add_argument("--prune-obsolete", action="store_true", help="Remove only reviewed, receipt-verified obsolete files")
    parser.add_argument("--requirements", action="append", default=[],
                        help="Requirement document to copy into the requirements directory (repeatable)")
    parser.add_argument("--name", help="Also initialize the SDLC project with this name")
    parser.add_argument("--git-init", action="store_true", help="Run 'git init -b main' if the target is not a git repo")
    parser.add_argument("--adopt", action="store_true", help="Merge framework instructions into an existing product repo")
    parser.add_argument("--docs-dir", help="Repository-relative documentation root")
    parser.add_argument("--requirements-dir", help="Repository-relative requirements root")
    parser.add_argument(
        "--exclude-github-workflows",
        action="store_true",
        help="In adopt or upgrade mode, omit GitHub Actions workflow files",
    )
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if target == SOURCE:
        print("error: target is the framework source itself", file=sys.stderr)
        return 2
    if target.exists() and not target.is_dir():
        print(f"error: target is not a directory: {target}", file=sys.stderr)
        return 2
    try:
        if args.upgrade or existing_installation(target):
            if args.force:
                raise InstallerError("--force is not available for upgrades; preview conflicts and use --replace PATH.")
            if args.requirements or args.name or args.git_init or args.docs_dir is not None:
                raise InstallerError("Upgrade cannot initialize the project, configure docs, or copy product requirements.")
            if args.dry_run and args.apply_plan is not None:
                raise InstallerError("Use either --dry-run or --apply-plan, not both.")
            if not args.dry_run and args.apply_plan is None:
                raise InstallerError("Existing installation; use --dry-run to review an upgrade plan first.")
            plan = plan_upgrade(
                target, tuple(args.replace), adopt=args.adopt,
                exclude_github_workflows=args.exclude_github_workflows, requirements_dir=args.requirements_dir,
                prune_obsolete=args.prune_obsolete,
            )
            if args.apply_plan is not None:
                require_plan_hash(plan, args.apply_plan)
                apply_upgrade(plan)
                return validate_upgrade(target)
            print_upgrade_plan(plan)
            return 0
        if args.replace or args.apply_plan is not None or args.prune_obsolete:
            raise InstallerError("Upgrade options require an existing installation or --upgrade.")
        if args.exclude_github_workflows and not args.adopt:
            raise InstallerError("--exclude-github-workflows requires --adopt or upgrade mode.")
    except (InstallerError, OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    try:
        docs_dir = validate_relative_path(
            target, args.docs_dir if args.docs_dir is not None else DEFAULT_DOCS_ROOT, "documentation directory"
        )
        requirements_dir = validate_relative_path(
            target, args.requirements_dir if args.requirements_dir is not None else DEFAULT_REQUIREMENTS_ROOT,
            "requirements directory",
        )
    except InstallerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    documents = [Path(requirement).resolve() for requirement in args.requirements]
    for document in documents:
        if not document.is_file():
            print(f"error: requirement document not found: {document}", file=sys.stderr)
            return 2
    if (target / ".sdlc" / "project.json").exists() and args.name:
        print("error: target already has an SDLC project; omit --name", file=sys.stderr)
        return 2
    for directory in (docs_dir, requirements_dir):
        try:
            validate_directory_destination(target, directory)
        except InstallerError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    try:
        plan = plan_install(
            target,
            force=args.force,
            adopt=args.adopt,
            exclude_github_workflows=args.exclude_github_workflows,
            requirements=tuple(documents),
            requirements_dir=requirements_dir,
        )
        if not args.dry_run:
            apply_plan(target, plan)
    except (InstallerError, OSError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    result = plan.result
    prefix = "[dry-run] " if args.dry_run else ""
    for kind in ("added", "updated", "merged", "skipped"):
        for relative in result[kind]:
            note = "  (differs; rerun with --force to overwrite)" if kind == "skipped" else ""
            print(f"{prefix}{kind:<8} {relative}{note}")
    for relative in result["excluded"]:
        print(f"{prefix}excluded {relative} (--exclude-github-workflows)")
    for collision in result["collisions"]:
        if args.adopt:
            print(f"{prefix}collision {collision}")
    for action, destination, _, _ in plan.requirement_copies:
        if action == "collision":
            print(f"{prefix}skipped  {destination}  (path collision)")
        else:
            print(f"{prefix}copied   {destination}")
    print(f"{prefix}.gitignore: {plan.gitignore_status}")
    if args.adopt:
        print(hosting_note(target))
    if args.dry_run:
        print("Dry run: nothing was written.")
        return 0

    if args.git_init and not (target / ".git").exists():
        try:
            initialized = subprocess.run(
                ["git", "init", "-q", "-b", "main"], cwd=target, check=False
            )
        except OSError as exc:
            print(f"error: cannot initialize Git repository: {exc}", file=sys.stderr)
            return 2
        if initialized.returncode != 0:
            print("error: git init failed.", file=sys.stderr)
            return initialized.returncode
        print("git      initialized (branch main)")

    if args.name:
        command = [
            sys.executable, "sdlc/tools/sdlc.py", "init", "--name", args.name,
            "--docs-dir", docs_dir, "--requirements-dir", requirements_dir,
        ]
        if args.adopt:
            command.append("--adopt")
        initialized = subprocess.run(command, cwd=target, check=False)
        if initialized.returncode != 0:
            return initialized.returncode

    counts = ", ".join(
        f"{kind}={len(result[kind])}"
        for kind in ("added", "updated", "merged", "unchanged", "skipped", "collisions")
    )
    print(f"\nInstalled Agentic SDLC framework into {target} ({counts}).")
    print(
        "Next: open the folder in VS Code, put your requirement document in "
        f"{requirements_dir}/ (if not done) and run /sdlc-start in Copilot Chat."
    )
    return 1 if result["skipped"] or result["collisions"] else 0


if __name__ == "__main__":
    sys.exit(main())
