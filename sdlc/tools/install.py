#!/usr/bin/env python3
"""Install (or upgrade) the Agentic SDLC framework into another repository.

    python sdlc/tools/install.py <target-dir> [--requirements spec.md] [--name "Project"] [--git-init]

Framework file changes are recorded in an installation manifest. Existing lifecycle state
and product documents are preserved unless explicitly selected for initialization or copy.
Existing files that differ are skipped unless --force is given.
Standard library only.
"""
from __future__ import annotations

import argparse
import filecmp
import hashlib
import json
import re
import shutil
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


class InstallerError(Exception):
    """A safe, actionable installer preflight failure."""


@dataclass
class InstallPlan:
    result: dict[str, list[str]]
    writes: list[tuple[str, Path, Path, bytes | None]]
    requirement_copies: list[tuple[str, str, Path, Path]]
    gitignore_content: bytes | None
    gitignore_status: str


def fingerprint(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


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
    return InstallPlan(result, writes, requirement_copies, gitignore_content, gitignore_status)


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
    path.parent.mkdir(parents=True, exist_ok=True)
    content = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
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
        version = fingerprint(json.dumps([
            (path.relative_to(SOURCE).as_posix(), fingerprint(path.read_bytes()))
            for path in sorted(framework_files())
        ], separators=(",", ":")).encode("utf-8"))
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
    parser.add_argument("--force", action="store_true", help="Overwrite framework files that differ (upgrade)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change")
    parser.add_argument("--requirements", action="append", default=[],
                        help="Requirement document to copy into the requirements directory (repeatable)")
    parser.add_argument("--name", help="Also initialize the SDLC project with this name")
    parser.add_argument("--git-init", action="store_true", help="Run 'git init -b main' if the target is not a git repo")
    parser.add_argument("--adopt", action="store_true", help="Merge framework instructions into an existing product repo")
    parser.add_argument("--docs-dir", default=DEFAULT_DOCS_ROOT, help="Repository-relative documentation root")
    parser.add_argument("--requirements-dir", default=DEFAULT_REQUIREMENTS_ROOT,
                        help="Repository-relative requirements root")
    parser.add_argument(
        "--exclude-github-workflows",
        action="store_true",
        help="In adopt mode, do not install GitHub Actions workflow files",
    )
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if target == SOURCE:
        print("error: target is the framework source itself", file=sys.stderr)
        return 2
    if target.exists() and not target.is_dir():
        print(f"error: target is not a directory: {target}", file=sys.stderr)
        return 2
    if args.exclude_github_workflows and not args.adopt:
        print("error: --exclude-github-workflows requires --adopt", file=sys.stderr)
        return 2
    try:
        docs_dir = validate_relative_path(target, args.docs_dir, "documentation directory")
        requirements_dir = validate_relative_path(target, args.requirements_dir, "requirements directory")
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
