"""Plan a local handover from a committed Git snapshot."""
from __future__ import annotations

import ctypes
import fnmatch
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

from install import (
    INSTALLATION_MANIFEST, InstallerError, classify_ownership, fingerprint,
    manifest_path_is_safe, parse_installation_manifest,
)


class HandoverError(Exception):
    """A handover input could not be safely used."""


def git_read(root: Path, *args: str) -> bytes:
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0",
               GIT_ALLOW_PROTOCOL="", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    try:
        result = subprocess.run(
            ["git", "--no-pager", *args], cwd=root, env=env, capture_output=True,
            check=False, timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HandoverError(f"Cannot read the committed Git snapshot ({args[0]}): {exc}") from exc
    if result.returncode:
        raise HandoverError(
            f"Git {args[0]} failed (exit {result.returncode}): "
            f"{result.stderr.decode('utf-8', errors='replace').strip()}"
        )
    return result.stdout


def external_new_path(root: Path, value: str, label: str) -> Path:
    requested = Path(value).absolute()
    parent = requested.parent.resolve(strict=True)
    path = parent / requested.name
    if parent != requested.parent or path.is_relative_to(root) or root.is_relative_to(path):
        raise HandoverError(f"{label} must be outside the source repository and have an unlinked parent.")
    if os.path.lexists(path):
        raise HandoverError(f"{label} already exists: {path}")
    return path


def plan_bytes(value: dict[str, Any]) -> bytes:
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8")


def private_path(relative: str) -> bool:
    parts = relative.casefold().split("/")
    return parts[0] == ".sdlc" or ".git" in parts


def committed_tree(root: Path, commit: str) -> dict[str, tuple[str, str]]:
    entries = {}
    for row in git_read(root, "ls-tree", "-r", "-z", commit).split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        try:
            relative = name.decode("utf-8")
        except UnicodeError as exc:
            raise HandoverError("The committed tree contains a path that is not UTF-8.") from exc
        mode, _, oid = meta.decode("ascii").split()
        entries[relative] = (mode, oid)
    return entries


def create_plan(
    root: Path, destination: Path, include: list[str], exclude: list[str],
    reviewed_references: list[str] | None = None, *, commit: str | None = None,
) -> dict[str, Any]:
    git_root = Path(os.fsdecode(git_read(root, "rev-parse", "--show-toplevel").rstrip(b"\r\n"))).resolve()
    if git_root != root:
        raise HandoverError("Handover requires the SDLC project at the Git worktree root.")
    if commit is None:
        commit = current_commit(root)
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", commit):
        raise HandoverError("Invalid source commit identifier.")
    entries = committed_tree(root, commit)
    receipt_bytes = None
    receipt = {}
    receipt_issue = "No committed installation manifest; unrecorded ownership needs classification."
    if INSTALLATION_MANIFEST in entries:
        mode, oid = entries[INSTALLATION_MANIFEST]
        if mode not in ("100644", "100755"):
            receipt_issue = "Committed installation manifest is not a regular file."
        else:
            receipt_bytes = git_read(root, "cat-file", "blob", oid)
            try:
                receipt = parse_installation_manifest(receipt_bytes, INSTALLATION_MANIFEST)["entries"]
                receipt_issue = ""
            except InstallerError as exc:
                receipt_issue = str(exc)

    files = []
    selected_paths: set[str] = set()
    selected_directories: dict[str, str] = {}
    used_patterns: set[str] = set()
    reference_inputs = {}
    for relative, (mode, oid) in entries.items():
        included = [rule for rule in include if fnmatch.fnmatchcase(relative, rule)]
        excluded = [rule for rule in exclude if fnmatch.fnmatchcase(relative, rule)]
        used_patterns.update(included + excluded)
        source_hash = output_hash = None
        if private_path(relative):
            decision, reason = "exclude", "private tracker state or Git metadata"
        elif included and excluded:
            decision, reason = "review", "conflicting include and exclude patterns"
        elif excluded:
            decision, reason = "exclude", f"owner exclusion: {', '.join(excluded)}"
        elif not manifest_path_is_safe(relative):
            decision, reason = "review", "unsafe output path; exclude it or rename it offline"
        elif mode not in ("100644", "100755"):
            decision, reason = "review", "unsupported Git mode; exclude it or resolve it offline and commit"
        else:
            content = git_read(root, "cat-file", "blob", oid)
            source_hash = fingerprint(content)
            if content.startswith((b"version https://git-lfs.github.com/spec/v1\n",
                                   b"version https://git-lfs.github.com/spec/v1\r\n")):
                decision, reason = "review", "Git LFS pointer; exclude it or materialize and commit offline"
            else:
                decision, transformed, reason = classify_ownership(relative, content, receipt.get(relative))
                if decision == "review" and included:
                    decision, reason = "include", f"owner inclusion: {', '.join(included)} ({reason})"
                if decision in ("include", "transform"):
                    alias = relative.casefold()
                    parts = relative.split("/")
                    ancestors = ["/".join(parts[:i]) for i in range(1, len(parts))]
                    if (alias in selected_paths or alias in selected_directories or any(
                        parent.casefold() in selected_paths
                        or selected_directories.get(parent.casefold(), parent) != parent
                        for parent in ancestors
                    )):
                        decision, reason = "review", "case-insensitive output path collision"
                    else:
                        selected_paths.add(alias)
                        selected_directories.update((parent.casefold(), parent) for parent in ancestors)
                        output = transformed if transformed is not None else content
                        output_hash = fingerprint(output)
                        if reference_kind(relative):
                            reference_inputs[relative] = output
        files.append({
            "path": relative, "mode": mode, "oid": oid, "decision": decision, "reason": reason,
            "source_sha256": source_hash, "output_sha256": output_hash,
        })

    findings = dependency_findings(reference_inputs, files, receipt)
    reviewed = sorted(set(reviewed_references or []))
    uncertain = {item["id"] for item in findings if item["severity"] == "review"}
    body = {
        "schema_version": 1, "source": str(root), "commit": commit, "destination": str(destination),
        "receipt_sha256": fingerprint(receipt_bytes) if receipt_bytes is not None else None,
        "receipt_issue": receipt_issue, "include": include, "exclude": exclude, "files": files,
        "unmatched_patterns": sorted(set(include + exclude) - used_patterns),
        "dependencies": findings, "reviewed_references": reviewed,
        "unmatched_reviews": sorted(set(reviewed) - uncertain),
    }
    return {**body, "plan_sha256": fingerprint(plan_bytes(body))}


def write_preview(
    root: Path, plan_path: str, destination_path: str, include: list[str], exclude: list[str],
    reviewed_references: list[str] | None = None,
) -> tuple[Path, dict[str, Any]]:
    path = external_new_path(root, plan_path, "Plan file")
    destination = external_new_path(root, destination_path, "Export destination")
    if path == destination:
        raise HandoverError("Plan file and export destination must be different.")
    plan = create_plan(root, destination, include, exclude, reviewed_references)
    with path.open("xb") as stream:
        stream.write(plan_bytes(plan))
    return path, plan


def current_commit(root: Path) -> str:
    return git_read(root, "rev-parse", "--verify", "HEAD^{commit}").decode("ascii").strip()


def reference_kind(relative: str) -> str:
    name = relative.rsplit("/", 1)[-1].lower()
    lower = relative.lower()
    if (lower.startswith((".github/workflows/", ".gitlab/", ".circleci/", "scripts/"))
            or name in {"makefile", "jenkinsfile", "package.json", "pyproject.toml", "taskfile.yml"}
            or name.startswith(("dockerfile", "compose", "docker-compose", "azure-pipelines", "requirements"))
            or name.endswith((".sh", ".ps1", ".bat", ".cmd", ".csproj"))):
        return "operational"
    if name.endswith((".md", ".rst", ".adoc", ".txt")):
        return "review"
    return ""


def dependency_findings(
    inputs: dict[str, bytes], files: list[dict[str, Any]], receipt: dict[str, Any],
) -> list[dict[str, str]]:
    excluded = {item["path"] for item in files if item["decision"] == "exclude"}
    framework = {
        path for path in excluded
        if path in receipt or path.startswith(("sdlc/", ".sdlc/", "security/"))
        or path in {".github/workflows/sdlc-governance.yml", ".github/workflows/security-scan.yml"}
    }
    findings = []
    for path, content in inputs.items():
        try:
            text = content.decode("utf-8").replace("\\", "/")
        except UnicodeError:
            matches = [("unreadable text", "review")]
        else:
            matches = [
                (target, "block" if reference_kind(path) == "operational" else "review")
                for target in sorted(framework)
                if re.search(r"(?<![\w.-])" + re.escape(target) + r"(?![\w./-])", text)
            ]
            if not matches and re.search(r"(?i)(?:\bsdlc/(?:tools|workflows)/|\.sdlc/|/sdlc-[\w-]+)", text):
                matches = [("possible SDLC reference", "review")]
        for target, severity in matches:
            identifier = fingerprint(plan_bytes({
                "path": path, "target": target, "content_sha256": fingerprint(content),
            }))
            findings.append({"id": identifier, "path": path, "reference": target, "severity": severity})
    return findings


def plan_blocked(plan: dict[str, Any]) -> bool:
    return bool(
        plan["unmatched_patterns"] or plan["unmatched_reviews"]
        or any(item["decision"] == "review" for item in plan["files"])
        or any(item["severity"] == "block" or item["id"] not in plan["reviewed_references"]
               for item in plan["dependencies"])
    )


def load_reviewed_plan(root: Path, path: Path, *, for_export: bool = True) -> dict[str, Any]:
    path = path.absolute()
    if path.resolve(strict=True) != path or path.is_relative_to(root) or not path.is_file():
        raise HandoverError("Use a regular, unlinked plan file outside the source repository.")
    try:
        raw = path.read_bytes()
        reviewed = json.loads(raw)
    except (ValueError, UnicodeError) as exc:
        raise HandoverError(f"Invalid handover plan: {exc}") from exc
    if (not isinstance(reviewed, dict) or type(reviewed.get("schema_version")) is not int
            or reviewed["schema_version"] != 1
            or not isinstance(reviewed.get("destination"), str)
            or not isinstance(reviewed.get("commit"), str)
            or not all(isinstance(reviewed.get(key), list) and all(
                isinstance(rule, str) for rule in reviewed[key]
            ) for key in ("include", "exclude", "reviewed_references"))):
        raise HandoverError("Invalid handover plan schema.")
    if for_export:
        destination = external_new_path(root, reviewed["destination"], "Export destination")
    else:
        destination = Path(reviewed["destination"])
        if (not destination.is_absolute() or destination.resolve(strict=True) != destination
                or not destination.is_dir() or destination.is_relative_to(root)
                or root.is_relative_to(destination)):
            raise HandoverError("Use the existing unlinked export destination outside the source repository.")
    current = create_plan(
        root, destination, reviewed["include"], reviewed["exclude"], reviewed["reviewed_references"],
        commit=None if for_export else reviewed["commit"],
    )
    if raw != plan_bytes(current):
        raise HandoverError("Plan is stale or edited. Generate and review a new plan.")
    if plan_blocked(current):
        raise HandoverError("Plan has unresolved selections or framework dependencies. Generate and review a new plan.")
    if not any(item["output_sha256"] for item in current["files"]):
        raise HandoverError("Plan selects no product files.")
    return current


def publish_new(stage: Path, destination: Path) -> None:
    if os.name == "nt":
        stage.rename(destination)
        return
    libc = ctypes.CDLL(None, use_errno=True)
    source, target = os.fsencode(stage), os.fsencode(destination)
    # A plain POSIX rename can replace an empty destination directory.
    if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
        result = libc.renameat2(-100, source, -100, target, 1)
    elif sys.platform == "darwin" and hasattr(libc, "renamex_np"):
        result = libc.renamex_np(source, target, 4)
    else:
        raise HandoverError("This platform does not provide an atomic no-overwrite directory rename.")
    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))


def verify_inventory(directory: Path, plan: dict[str, Any]) -> None:
    if directory.resolve(strict=True) != directory or not directory.is_dir():
        raise HandoverError("Output directory is missing or linked.")
    expected = {item["path"]: item for item in plan["files"] if item["output_sha256"]}
    expected_dirs = {part for name in expected for part in (
        "/".join(name.split("/")[:i]) for i in range(1, len(name.split("/")))
    )}
    for path in directory.rglob("*"):
        relative = path.relative_to(directory).as_posix()
        if path.is_symlink() or path.resolve() != path:
            raise HandoverError(f"Unexpected linked output entry: {relative!r}")
        if path.is_dir() and relative in expected_dirs:
            continue
        if not path.is_file() or relative not in expected:
            raise HandoverError(f"Unexpected output entry: {relative!r}")
        item = expected.pop(relative)
        if fingerprint(path.read_bytes()) != item["output_sha256"]:
            raise HandoverError(f"Output fingerprint does not match: {relative!r}")
        if os.name != "nt" and bool(path.stat().st_mode & 0o100) != (item["mode"] == "100755"):
            raise HandoverError(f"Output executable mode does not match: {relative!r}")
    if expected:
        raise HandoverError(f"Output is missing {len(expected)} planned file(s).")


def export_plan(root: Path, plan_path: Path, confirm: Callable[[str], None]) -> Path:
    plan = load_reviewed_plan(root, plan_path)
    confirm(f"EXPORT {plan['plan_sha256']}")
    if load_reviewed_plan(root, plan_path) != plan:
        raise HandoverError("Plan changed during confirmation. Review a new plan.")
    destination = Path(plan["destination"])
    tree = committed_tree(root, plan["commit"])
    manifest = {}
    if not plan["receipt_issue"]:
        receipt = git_read(root, "cat-file", "blob", tree[INSTALLATION_MANIFEST][1])
        manifest = parse_installation_manifest(receipt, INSTALLATION_MANIFEST)["entries"]
    stage = Path(tempfile.mkdtemp(prefix=".sdlc-handover-", dir=destination.parent))
    published = False
    try:
        for item in plan["files"]:
            if not item["output_sha256"]:
                continue
            relative = item["path"]
            content = git_read(root, "cat-file", "blob", item["oid"])
            if fingerprint(content) != item["source_sha256"]:
                raise HandoverError(f"Source fingerprint changed: {relative!r}")
            if item["decision"] == "transform":
                decision, transformed, _ = classify_ownership(relative, content, manifest.get(relative))
                if decision != "transform" or transformed is None:
                    raise HandoverError(f"Cannot reproduce planned transformation: {relative!r}")
                content = transformed
            target = stage / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(content)
            if item["mode"] == "100755" and os.name != "nt":
                target.chmod(target.stat().st_mode | 0o111)
        verify_inventory(stage, plan)
        external_new_path(root, str(destination), "Export destination")
        if current_commit(root) != plan["commit"]:
            raise HandoverError("Source revision changed during export. Review a new plan.")
        publish_new(stage, destination)
        published = True
    finally:
        if not published:
            shutil.rmtree(stage)
    return destination


def verify_delivery(root: Path, plan_path: Path, report_path: str) -> tuple[Path, bool]:
    plan = load_reviewed_plan(root, plan_path, for_export=False)
    destination = Path(plan["destination"])
    report = external_new_path(root, report_path, "Verification report")
    if report.is_relative_to(destination):
        raise HandoverError("Keep the verification report outside the client export.")
    error = None
    try:
        verify_inventory(destination, plan)
    except (HandoverError, OSError) as exc:
        error = str(exc)
    result = {
        "schema_version": 1, "commit": plan["commit"], "plan_sha256": plan["plan_sha256"],
        "inventory": {"status": "failed" if error else "passed", "error": error, "files": plan["files"]},
        "dependency_findings": plan["dependencies"],
        "reviewed_references": plan["reviewed_references"],
        "product_checks": "not run; authorize and run separately against the delivered copy",
        "limitations": "Static references do not prove dependency completeness or absence of sensitive content.",
        "owner_checklist": [
            "Review confidential material and secrets before sharing.",
            "Confirm licences, reuse rights and required notices.",
            "Review client CI configuration and external-service ownership separately.",
        ],
    }
    with report.open("xb") as stream:
        stream.write(plan_bytes(result))
    return report, error is None
