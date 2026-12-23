"""Named verification commands, isolated execution and external evidence."""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path, PureWindowsPath
from urllib.parse import parse_qsl, urlsplit

from . import autonomy_policy, seams, state_store, task_batches
from .core import (
    AUTONOMY_FILENAME, EXTERNAL_EVIDENCE_FILENAME, SdlcError, STATE_DIR, VERIFICATION_EFFECTS,
    VERIFICATION_FILENAME, VERIFICATION_INPUT_MAX_BYTES, VERIFICATION_INPUT_MAX_FILES,
    VERIFICATION_PLATFORMS,
)


def verification_registry_path(s: state_store.Store) -> Path:
    path = s.dir / VERIFICATION_FILENAME
    if path.is_symlink() or path.resolve() != path:
        raise SdlcError(f"{VERIFICATION_FILENAME} must not redirect to another path.")
    return path


def verification_cwd(s: state_store.Store, value: object) -> str:
    relative = "." if value == "." else state_store.validate_repo_relative_path(s.root, value, "verification cwd")
    if not (s.root / relative).is_dir():
        raise SdlcError(f"Verification cwd is not a directory: {relative}")
    return relative


def verification_entry(s: state_store.Store, entry: object) -> dict:
    if not isinstance(entry, dict) or set(entry).difference(
        ("name", "kind", "cwd", "timeout_seconds", "platforms", "environment", "effects")
    ):
        raise SdlcError("Each verification command must be an object with supported fields.")
    name = entry.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        raise SdlcError("Verification command names must use lowercase letters, digits, hyphens or underscores.")
    if entry.get("kind") not in ("build", "test", "lint"):
        raise SdlcError(f"{name}: verification kind must be build, test or lint.")
    timeout = entry.get("timeout_seconds")
    if type(timeout) is not int or not 1 <= timeout <= 3600:
        raise SdlcError(f"{name}: timeout must be an integer from 1 to 3600 seconds.")
    platforms = entry.get("platforms")
    if not isinstance(platforms, dict) or not platforms or set(platforms).difference(VERIFICATION_PLATFORMS):
        raise SdlcError(f"{name}: provide argv for one or more of {', '.join(VERIFICATION_PLATFORMS)}.")
    for platform, variant in platforms.items():
        argv = variant.get("argv") if isinstance(variant, dict) and set(variant) == {"argv"} else None
        if (not isinstance(argv, list) or not argv
                or any(not isinstance(arg, str) or "\0" in arg for arg in argv)
                or not argv[0].strip()):
            raise SdlcError(f"{name}: {platform} argv must be a non-empty array of strings with an executable.")
    environment = entry.get("environment")
    if not isinstance(environment, list) or any(
        not isinstance(var, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", var) for var in environment
    ):
        raise SdlcError(f"{name}: environment must be an array of variable names, not values.")
    effects = entry.get("effects", ["unknown"])
    if not isinstance(effects, list) or any(effect not in VERIFICATION_EFFECTS for effect in effects):
        raise SdlcError(f"{name}: effects must be an array drawn from {', '.join(VERIFICATION_EFFECTS)}.")
    return {**entry, "cwd": verification_cwd(s, entry.get("cwd")), "effects": effects}


def load_verification_commands(s: state_store.Store) -> list[dict]:
    path = verification_registry_path(s)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {VERIFICATION_FILENAME}: {exc}") from exc
    if (not isinstance(data, dict) or set(data) != {"version", "commands"}
            or type(data["version"]) is not int or data["version"] != 1
            or not isinstance(data["commands"], list)):
        raise SdlcError(f"{VERIFICATION_FILENAME} must contain version 1 and a commands array.")
    entries = [verification_entry(s, raw) for raw in data["commands"]]
    if len({entry["name"] for entry in entries}) != len(entries):
        raise SdlcError("Verification command names must be unique.")
    return entries


def select_verification_command(s: state_store.Store, name: str) -> dict:
    entry = next((entry for entry in load_verification_commands(s) if entry["name"] == name), None)
    if entry is None:
        raise SdlcError(f"Unknown verification command: {name}")
    platform = "windows" if sys.platform == "win32" else sys.platform
    variant = entry["platforms"].get(platform)
    if variant is None:
        raise SdlcError(f"{name}: no verification command configured for {platform}.")
    config = {
        "repository": str(s.root),
        "name": name,
        "kind": entry["kind"],
        "argv": variant["argv"],
        "platform": platform,
        "cwd": entry["cwd"],
        "resolved_cwd": str((s.root / entry["cwd"]).resolve()),
        "timeout_seconds": entry["timeout_seconds"],
        "environment": entry["environment"],
        "effects": entry["effects"],
    }
    fingerprint = hashlib.sha256(json.dumps(config, sort_keys=True).encode("utf-8")).hexdigest()
    return {**config, "fingerprint": fingerprint}


class VerificationIsolationUnavailable(Exception):
    pass


def _verification_history_snapshot(path: Path) -> bytes:
    retained = []
    ignored_events = {"autonomy-owner-decision", "autonomy-grant-use", "verification-run"}
    try:
        with path.open(encoding="utf-8") as source:
            for line in source:
                event = json.loads(line)
                if not isinstance(event, dict):
                    raise ValueError("history entry is not an object")
                if event.get("event") not in ignored_events:
                    retained.append(json.dumps(event, sort_keys=True, separators=(",", ":")))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot fingerprint verification inputs: invalid tracker history ({exc}).") from exc
    return ("\n".join(retained) + ("\n" if retained else "")).encode("utf-8")


def verification_tree_fingerprint(
    root: Path, repository: bool = False, candidate_inputs: bool = False
) -> str:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise SdlcError("Verification input root is not a directory.")
    digest = hashlib.sha256()
    digest.update(os.path.normcase(str(root)).encode("utf-8"))
    input_count = 0
    total_bytes = 0
    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        relative_directory = current_path.relative_to(root)
        retained_directories = []
        for name in sorted(directories):
            directory_path = current_path / name
            if (
                name == ".git"
                or (candidate_inputs and relative_directory == Path(".") and name == ".sdlc")
                or (repository and relative_directory == Path(".sdlc") and name == "cache")
            ):
                continue
            metadata = directory_path.lstat()
            if (
                stat.S_ISLNK(metadata.st_mode)
                or getattr(metadata, "st_file_attributes", 0) & 0x400
            ):
                raise SdlcError("Verification inputs contain a link or reparse point.")
            if not stat.S_ISDIR(metadata.st_mode):
                raise SdlcError("Verification inputs contain a non-directory path component.")
            input_count += 1
            if input_count > VERIFICATION_INPUT_MAX_FILES:
                raise SdlcError("Verification input inventory exceeds the entry-count limit.")
            retained_directories.append(name)
            digest.update(b"D\0")
            digest.update(directory_path.relative_to(root).as_posix().encode("utf-8"))
            digest.update(b"\0")
        directories[:] = retained_directories

        for name in sorted(filenames):
            path = current_path / name
            relative_path = path.relative_to(root)
            if candidate_inputs and relative_path in (Path(".git"), Path(".sdlc")):
                continue
            if repository and relative_path == Path(".sdlc") / AUTONOMY_FILENAME:
                continue
            metadata = path.lstat()
            if (
                stat.S_ISLNK(metadata.st_mode)
                or getattr(metadata, "st_file_attributes", 0) & 0x400
                or not stat.S_ISREG(metadata.st_mode)
            ):
                raise SdlcError("Verification inputs contain a link, reparse point or special file.")
            input_count += 1
            if input_count > VERIFICATION_INPUT_MAX_FILES:
                raise SdlcError("Verification input inventory exceeds the entry-count limit.")
            relative_text = relative_path.as_posix()
            if repository and relative_path == Path(".sdlc") / "history.jsonl":
                content = _verification_history_snapshot(path)
                total_bytes += len(content)
                if total_bytes > VERIFICATION_INPUT_MAX_BYTES:
                    raise SdlcError("Verification input inventory exceeds the size limit.")
                content_hash = hashlib.sha256(content).digest()
                content_size = len(content)
            else:
                content_digest = hashlib.sha256()
                content_size = 0
                with path.open("rb") as source:
                    while True:
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        content_size += len(chunk)
                        total_bytes += len(chunk)
                        if total_bytes > VERIFICATION_INPUT_MAX_BYTES:
                            raise SdlcError("Verification input inventory exceeds the size limit.")
                        content_digest.update(chunk)
                content_hash = content_digest.digest()
            digest.update(b"F\0")
            digest.update(relative_text.encode("utf-8"))
            digest.update(b"\0")
            digest.update(str(content_size).encode("ascii"))
            digest.update(b"\0")
            digest.update(content_hash)
    return digest.hexdigest()


def verification_candidate_revision(root: Path) -> str | None:
    root = root.resolve(strict=True)
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
            cwd=root, capture_output=True, text=True, timeout=5, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    revision = (result.stdout or "").strip().lower()
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision):
        raise SdlcError("Git returned an invalid candidate revision.")
    return revision


def verification_candidate_binding(s: state_store.Store) -> tuple[str | None, str]:
    return (
        verification_candidate_revision(s.root),
        verification_tree_fingerprint(s.root, repository=True, candidate_inputs=True),
    )


def verification_result_freshness(s: state_store.Store, evidence: dict) -> str:
    result = evidence.get("result")
    if result == "stale-input":
        return "stale"
    if result != "passed":
        return "failed"
    stage = evidence.get("stage", "focused")
    if stage == "focused":
        return "focused"
    if stage != "release":
        return "unsupported"
    revision = evidence.get("candidate_revision")
    input_fingerprint = evidence.get("relevant_input_fingerprint")
    if (
        not isinstance(revision, str)
        or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision)
        or not isinstance(input_fingerprint, str)
        or not re.fullmatch(r"[0-9a-f]{64}", input_fingerprint)
    ):
        return "unsupported"
    try:
        command = select_verification_command(s, evidence.get("name", ""))
    except SdlcError:
        return "stale"
    if command["fingerprint"] != evidence.get("fingerprint"):
        return "stale"
    try:
        candidate_revision, input_fingerprint = verification_candidate_binding(s)
    except (OSError, SdlcError):
        return "unsupported"
    if candidate_revision is None:
        return "unsupported"
    if (
        candidate_revision != revision
        or input_fingerprint != evidence["relevant_input_fingerprint"]
    ):
        return "stale"
    return "current"


def verification_executable(command: dict) -> Path:
    argv = command["argv"]
    executable = argv[0]
    path = Path(executable)
    cwd = Path(command["resolved_cwd"])
    if path.drive or path.parent != Path(".") or executable.startswith((".", "\\")):
        if not path.is_absolute():
            path = cwd / path
        resolved = path.resolve()
    else:
        found = shutil.which(executable, path=os.environ.get("PATH", os.defpath))
        if not found:
            raise SdlcError("Verification executable is not available on the current PATH.")
        resolved = Path(found).resolve()
    if resolved.suffix.lower() not in (".exe", ".com") or not resolved.is_file():
        raise SdlcError("Reusable Windows verification requires an existing native .exe or .com executable.")
    return resolved


def verification_input_fingerprint(s: state_store.Store, command: dict) -> str:
    if sys.platform != "win32" or command["platform"] != "windows":
        raise SdlcError("Reusable verification fingerprints require the Windows Sandbox backend.")
    sandbox_executable = shutil.which("WindowsSandbox.exe")
    if not sandbox_executable:
        raise SdlcError("Windows Sandbox is unavailable; configured commands require per-run consent.")
    executable = verification_executable(command)
    repository_fingerprint = verification_tree_fingerprint(s.root, repository=True)
    root = s.root.resolve(strict=True)
    windows_root = Path(os.environ.get("WINDIR", r"C:\Windows")).resolve()
    runtime_roots = []
    if not executable.is_relative_to(root) and not executable.is_relative_to(windows_root):
        runtime_roots.append(executable.parent)
    if executable == Path(sys.executable).resolve():
        base_prefix = Path(sys.base_prefix).resolve()
        if base_prefix != executable.parent and executable.parent.is_relative_to(base_prefix):
            runtime_roots = [base_prefix] if runtime_roots else []
        elif base_prefix != executable.parent and runtime_roots:
            runtime_roots.append(base_prefix)
    runtime_fingerprints = [
        {
            "root": os.path.normcase(str(root.resolve(strict=True))),
            "fingerprint": verification_tree_fingerprint(root),
        }
        for root in sorted(set(runtime_roots), key=lambda item: os.path.normcase(str(item)))
    ]
    try:
        windows_version = tuple(sys.getwindowsversion()) if sys.platform == "win32" else ()
    except AttributeError:
        windows_version = ()
    payload = {
        "command": command["fingerprint"],
        "repository": repository_fingerprint,
        "executable": os.path.normcase(str(executable)),
        "sandbox": _verification_file_fingerprint(Path(sandbox_executable)),
        "runtime": runtime_fingerprints,
        "windows_version": windows_version,
        "sandbox_policy": 1,
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _verification_file_fingerprint(path: Path) -> str:
    metadata = path.lstat()
    if (
        stat.S_ISLNK(metadata.st_mode)
        or getattr(metadata, "st_file_attributes", 0) & 0x400
        or not stat.S_ISREG(metadata.st_mode)
    ):
        raise SdlcError("Verification executable or sandbox is not a regular file.")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > VERIFICATION_INPUT_MAX_BYTES:
                raise SdlcError("Verification executable exceeds the fingerprint size limit.")
            digest.update(chunk)
    return digest.hexdigest()


def verification_command_for_fingerprint(s: state_store.Store, fingerprint: str) -> dict:
    for entry in load_verification_commands(s):
        try:
            command = select_verification_command(s, entry["name"])
        except SdlcError:
            continue
        if command["fingerprint"] == fingerprint:
            return command
    raise SdlcError(
        "Command fingerprint does not match a configured command on this platform; "
        "run `verify fingerprint <name>` and review the result."
    )


def _verification_copy_ignore(directory: str, names: list[str]) -> list[str]:
    path = Path(directory)
    ignored = {name for name in names if name == ".git"}
    if path.name == ".sdlc":
        ignored.update(name for name in names if name in {"cache", AUTONOMY_FILENAME})
    return sorted(ignored)


def _verification_history_for_sandbox(path: Path) -> None:
    path.write_bytes(_verification_history_snapshot(path))


def windows_sandbox_reason(s: state_store.Store, command: dict) -> str | None:
    if sys.platform != "win32":
        return "Windows Sandbox is only supported on Windows."
    if not shutil.which("WindowsSandbox.exe"):
        return "Windows Sandbox is not installed or is not available on PATH."
    if command["effects"]:
        return "Commands with declared or unknown effects still require per-run authorization."
    if command["environment"]:
        return "Commands that depend on host environment variables cannot reuse a verification grant."
    try:
        executable = verification_executable(command)
        root = s.root.resolve(strict=True)
        if executable.is_relative_to(root):
            return None
        windows_root = Path(os.environ.get("WINDIR", r"C:\Windows")).resolve()
        if executable.is_relative_to(windows_root):
            return None
        program_roots = [
            Path(value).resolve()
            for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
            if (value := os.environ.get(key))
        ]
        if not any(executable.is_relative_to(program_root) for program_root in program_roots):
            return "The executable is outside the repository and protected Windows program directories."
        profile_roots = [
            Path(value).resolve()
            for key in ("USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP")
            if (value := os.environ.get(key))
        ]
        if any(executable.is_relative_to(profile_root) for profile_root in profile_roots):
            return "The executable is within a user or temporary directory."
        if executable == Path(sys.executable).resolve():
            base_prefix = Path(sys.base_prefix).resolve()
            if base_prefix != executable.parent:
                if not executable.parent.is_relative_to(base_prefix):
                    return "The Python runtime is split across directories that cannot be safely mapped."
                if (
                    not any(base_prefix.is_relative_to(program_root) for program_root in program_roots)
                    or any(base_prefix.is_relative_to(profile_root) for profile_root in profile_roots)
                ):
                    return "The Python runtime dependencies are outside protected Windows program directories."
    except (OSError, SdlcError, ValueError):
        return "The executable or repository path cannot be safely resolved."
    return None


def verification_grant_reason(
    s: state_store.Store, grant_id: str, session_id: str, command: dict, input_fingerprint: str
) -> str | None:
    state = autonomy_policy.load_autonomy(s)
    if state["profile"] == "assisted":
        return "The current autonomy profile does not permit verification grant use."
    grant = next((item for item in state["grants"] if item["id"] == grant_id), None)
    if grant is None or grant["kind"] != "verification":
        return "No active verification grant matches the selected ID."
    status = autonomy_policy.autonomy_grant_status(grant, autonomy_policy.autonomy_utc(seams.now()))
    if status != "recorded":
        return f"The verification grant is {status}."
    scope = grant["scope"]
    worktree = hashlib.sha256(os.path.normcase(str(s.root)).encode("utf-8")).hexdigest()
    if scope["session"] != session_id:
        return "The verification grant belongs to a different work session."
    if scope["worktree"] != worktree:
        return "The verification grant belongs to a different repository worktree."
    if scope["command"] != command["fingerprint"]:
        return "The configured verification command changed after the grant was issued."
    if scope["inputs"] != input_fingerprint:
        return "Trusted verification inputs changed after the grant was issued."
    if command["effects"]:
        return "Commands with declared or unknown effects require per-run authorization."
    return None


def _windows_sandbox_executable_mapping(s: state_store.Store, command: dict) -> tuple[str, str | None]:
    executable = verification_executable(command)
    root = s.root.resolve(strict=True)
    if executable.is_relative_to(root):
        guest_root = PureWindowsPath(r"C:\SdlcWork\repo")
        guest_path = guest_root.joinpath(*executable.relative_to(root).parts)
        return str(guest_path), None
    windows_root = Path(os.environ.get("WINDIR", r"C:\Windows")).resolve()
    if executable.is_relative_to(windows_root):
        return str(executable), None
    program_roots = [
        Path(value).resolve()
        for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
        if (value := os.environ.get(key))
    ]
    if not any(executable.is_relative_to(program_root) for program_root in program_roots):
        raise VerificationIsolationUnavailable(
            "The executable runtime cannot be mapped without exposing a user directory."
        )
    runtime_root = executable.parent
    if executable == Path(sys.executable).resolve():
        base_prefix = Path(sys.base_prefix).resolve()
        if base_prefix != executable.parent:
            if not executable.parent.is_relative_to(base_prefix):
                raise VerificationIsolationUnavailable(
                    "The Python runtime is split across directories that cannot be safely mapped."
                )
            program_roots = [
                Path(value).resolve()
                for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
                if (value := os.environ.get(key))
            ]
            profile_roots = [
                Path(value).resolve()
                for key in ("USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP")
                if (value := os.environ.get(key))
            ]
            if (
                not any(base_prefix.is_relative_to(program_root) for program_root in program_roots)
                or any(base_prefix.is_relative_to(profile_root) for profile_root in profile_roots)
            ):
                raise VerificationIsolationUnavailable(
                    "The Python runtime dependencies cannot be mapped without exposing a user directory."
                )
            runtime_root = base_prefix
    return str(executable), str(runtime_root)


def run_windows_sandbox(
    s: state_store.Store, command: dict, grant_id: str, session_id: str, input_fingerprint: str
) -> tuple[str, int | None, int]:
    reason = windows_sandbox_reason(s, command)
    if reason:
        raise VerificationIsolationUnavailable(reason)
    sandbox_executable = shutil.which("WindowsSandbox.exe")
    if not sandbox_executable:
        raise VerificationIsolationUnavailable("Windows Sandbox executable was not found.")
    try:
        current_fingerprint = verification_input_fingerprint(s, command)
    except (OSError, SdlcError) as exc:
        raise VerificationIsolationUnavailable(
            f"Trusted verification inputs cannot be fingerprinted: {exc}"
        ) from exc
    if current_fingerprint != input_fingerprint:
        raise VerificationIsolationUnavailable("Trusted verification inputs changed before staging.")
    guest_executable, runtime_folder = _windows_sandbox_executable_mapping(s, command)
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="sdlc-verify-") as temporary:
        temporary_root = Path(temporary)
        control = temporary_root / "control"
        repo_copy = temporary_root / "repository"
        scratch = temporary_root / "scratch"
        control.mkdir()
        scratch.mkdir()
        try:
            shutil.copytree(s.root, repo_copy, ignore=_verification_copy_ignore)
            history_copy = repo_copy / STATE_DIR / "history.jsonl"
            if history_copy.is_file():
                _verification_history_for_sandbox(history_copy)
        except (OSError, SdlcError) as exc:
            raise VerificationIsolationUnavailable(
                f"Could not stage a safe verification workspace: {exc}"
            ) from exc
        try:
            staged_fingerprint = verification_input_fingerprint(s, command)
        except (OSError, SdlcError) as exc:
            raise VerificationIsolationUnavailable(
                f"Trusted verification inputs changed or became unavailable while staging: {exc}"
            ) from exc
        if staged_fingerprint != input_fingerprint:
            raise VerificationIsolationUnavailable("Trusted verification inputs changed while staging.")
        if select_verification_command(s, command["name"]) != command:
            raise VerificationIsolationUnavailable("Verification configuration changed while staging.")
        grant_reason = verification_grant_reason(
            s, grant_id, session_id, command, input_fingerprint
        )
        if grant_reason:
            raise VerificationIsolationUnavailable(grant_reason)

        guest_root = PureWindowsPath(r"C:\SdlcWork\repo")
        guest_cwd = guest_root.joinpath(*Path(command["cwd"]).parts)
        rewritten_arguments = []
        host_root = str(s.root.resolve())
        for argument in command["argv"][1:]:
            rewritten_arguments.append(
                re.sub(
                    re.escape(host_root), lambda _match: str(guest_root),
                    argument, flags=re.IGNORECASE,
                )
            )
        argument_line = subprocess.list2cmdline(rewritten_arguments)
        nonce = uuid.uuid4().hex
        specification = {
            "executable": guest_executable,
            "arguments": argument_line,
            "cwd": str(guest_cwd),
            "timeout_ms": command["timeout_seconds"] * 1000,
            "nonce": nonce,
        }
        (control / "spec.json").write_text(
            json.dumps(specification, separators=(",", ":")), encoding="utf-8"
        )
        runner_script = r"""
$ErrorActionPreference = 'Stop'
$spec = Get-Content -LiteralPath 'C:\SdlcControl\spec.json' -Raw | ConvertFrom-Json
$process = $null
$exitCode = 125
$timedOut = $false
try {
    Set-Location -LiteralPath $spec.cwd
    $startInfo = New-Object System.Diagnostics.ProcessStartInfo
    $startInfo.FileName = [string]$spec.executable
    $startInfo.Arguments = [string]$spec.arguments
    $startInfo.WorkingDirectory = [string]$spec.cwd
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.EnvironmentVariables['TEMP'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['TMP'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['USERPROFILE'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['HOME'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['PYTHONDONTWRITEBYTECODE'] = '1'
    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $startInfo
    if (-not $process.Start()) { throw 'Could not start configured verification.' }
    $stdoutDrain = $process.StandardOutput.BaseStream.CopyToAsync([System.IO.Stream]::Null)
    $stderrDrain = $process.StandardError.BaseStream.CopyToAsync([System.IO.Stream]::Null)
    if (-not $process.WaitForExit([int]$spec.timeout_ms)) {
        $timedOut = $true
        $process.Kill()
        $process.WaitForExit()
        $exitCode = 124
    } else {
        $process.WaitForExit()
        $stdoutDrain.Wait()
        $stderrDrain.Wait()
        $exitCode = $process.ExitCode
    }
} catch {
    $exitCode = 125
}
$record = @{ nonce = [string]$spec.nonce; exit_code = [int]$exitCode; timed_out = [bool]$timedOut }
$json = ConvertTo-Json -InputObject $record -Compress
[System.IO.File]::WriteAllText('C:\SdlcControl\result.json', $json, [System.Text.Encoding]::UTF8)
Start-Process -FilePath "$env:WINDIR\System32\shutdown.exe" -ArgumentList @('/s', '/t', '0') -WindowStyle Hidden
"""
        (control / "runner.ps1").write_text(runner_script.strip() + "\n", encoding="utf-8")

        configuration = ET.Element("Configuration")
        ET.SubElement(configuration, "Networking").text = "Disable"
        ET.SubElement(configuration, "ClipboardRedirection").text = "Disable"
        ET.SubElement(configuration, "PrinterRedirection").text = "Disable"
        mapped_folders = ET.SubElement(configuration, "MappedFolders")
        control_mapping = ET.SubElement(mapped_folders, "MappedFolder")
        ET.SubElement(control_mapping, "HostFolder").text = str(control)
        ET.SubElement(control_mapping, "SandboxFolder").text = r"C:\SdlcControl"
        ET.SubElement(control_mapping, "ReadOnly").text = "false"
        repository_mapping = ET.SubElement(mapped_folders, "MappedFolder")
        ET.SubElement(repository_mapping, "HostFolder").text = str(repo_copy)
        ET.SubElement(repository_mapping, "SandboxFolder").text = r"C:\SdlcWork\repo"
        ET.SubElement(repository_mapping, "ReadOnly").text = "true"
        scratch_mapping = ET.SubElement(mapped_folders, "MappedFolder")
        ET.SubElement(scratch_mapping, "HostFolder").text = str(scratch)
        ET.SubElement(scratch_mapping, "SandboxFolder").text = r"C:\SdlcScratch"
        ET.SubElement(scratch_mapping, "ReadOnly").text = "false"
        if runtime_folder:
            runtime_mapping = ET.SubElement(mapped_folders, "MappedFolder")
            ET.SubElement(runtime_mapping, "HostFolder").text = runtime_folder
            ET.SubElement(runtime_mapping, "SandboxFolder").text = runtime_folder
            ET.SubElement(runtime_mapping, "ReadOnly").text = "true"
        logon = ET.SubElement(configuration, "LogonCommand")
        ET.SubElement(logon, "Command").text = (
            r"powershell.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass "
            r"-File C:\SdlcControl\runner.ps1"
        )
        config_path = temporary_root / "verification.wsb"
        ET.ElementTree(configuration).write(config_path, encoding="utf-8", xml_declaration=True)

        try:
            process = subprocess.Popen(
                [sandbox_executable, str(config_path)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
            )
        except OSError as exc:
            raise VerificationIsolationUnavailable(
                f"Windows Sandbox could not be started (OS error {exc.errno})."
            ) from exc

        result_path = control / "result.json"
        deadline = time.monotonic() + command["timeout_seconds"] + 90
        while time.monotonic() < deadline and not result_path.is_file():
            if process.poll() is not None:
                break
            time.sleep(0.1)
        if not result_path.is_file():
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            if time.monotonic() >= deadline:
                return "timed-out", None, round((time.monotonic() - started) * 1000)
            raise VerificationIsolationUnavailable("Windows Sandbox exited without a verification result.")
        try:
            result = json.loads(result_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise VerificationIsolationUnavailable("Windows Sandbox returned an invalid result.") from exc
        if (
            not isinstance(result, dict)
            or result.get("nonce") != nonce
            or type(result.get("exit_code")) is not int
            or type(result.get("timed_out")) is not bool
        ):
            raise VerificationIsolationUnavailable("Windows Sandbox returned an unverified result.")
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        try:
            current_fingerprint = verification_input_fingerprint(s, command)
        except (OSError, SdlcError):
            return "stale-input", None, round((time.monotonic() - started) * 1000)
        if current_fingerprint != input_fingerprint:
            return "stale-input", None, round((time.monotonic() - started) * 1000)
        if result["timed_out"]:
            return "timed-out", None, round((time.monotonic() - started) * 1000)
        status = "passed" if result["exit_code"] == 0 else "failed"
        return status, result["exit_code"], round((time.monotonic() - started) * 1000)


def authorize_verification_command(s: state_store.Store, name: str, authorized: set[str]) -> dict:
    command = select_verification_command(s, name)
    fingerprint = command["fingerprint"]
    if fingerprint not in authorized or command["effects"]:
        print(json.dumps(command, indent=2))
        if command["effects"]:
            print("Fresh authorization is required for the displayed effects and scope.")
        seams.confirm_human(f"RUN {name} {fingerprint}")
        if select_verification_command(s, name) != command:
            raise SdlcError("Verification configuration changed during authorization; review it again.")
        authorized.add(fingerprint)
    return command


def record_verification_result(
    s: state_store.Store, command: dict, result: str, exit_code: int | None, duration_ms: int,
    grant: dict | None = None, input_fingerprint: str | None = None,
    task_id: str | None = None, stage: str = "focused",
    candidate_revision: str | None = None,
    relevant_input_fingerprint: str | None = None,
) -> dict:
    evidence = {
        key: command[key] for key in ("name", "fingerprint", "cwd", "platform")
    }
    evidence.update(
        result=result, exit_code=exit_code, duration_ms=duration_ms,
        stage=stage, candidate_revision=candidate_revision,
        relevant_input_fingerprint=relevant_input_fingerprint,
    )
    freshness = verification_result_freshness(s, evidence)
    if stage == "release" and result == "passed" and freshness != "current":
        result = "stale-input"
        evidence["result"] = result
        freshness = "stale"
    evidence["freshness"] = freshness
    if task_id is not None:
        evidence["task_id"] = task_id
    if grant is not None:
        evidence.update(
            grant_id=grant["id"], input_fingerprint=input_fingerprint,
            isolation="windows-sandbox",
        )
    s.log("verification-run", **evidence)
    if grant is not None:
        s.log(
            "autonomy-grant-use", grant_id=grant["id"],
            outcome="applied" if result == "passed" else "failed",
            command_sha256=command["fingerprint"], input_sha256=input_fingerprint,
            runner="windows-sandbox", result=result, exit_code=exit_code,
        )
    if result != "passed" and task_id is not None:
        try:
            batch_state = task_batches.load_batch_state(s)
        except SdlcError:
            raise
        active_batch = next(
            (
                batch for batch in batch_state["batches"]
                if batch["status"] == "running" and batch["active_task_id"] == task_id
            ),
            None,
        )
        if active_batch is not None:
            task_batches.stop_task_batch(
                s,
                batch_state,
                active_batch,
                f"verification {command['name']} for {task_id} returned {result}.",
            )
    print(json.dumps(evidence, indent=2))
    if result == "stale-input":
        if stage == "release":
            print(
                "Release verification became stale because the command or candidate binding "
                "changed; rerun against the current candidate."
            )
        else:
            print(
                "Trusted inputs changed during isolated execution; this result is not verified. "
                "Rerun without --grant for per-run authorization."
            )
    elif stage == "focused" and (
        candidate_revision is None or relevant_input_fingerprint is None
    ):
        print(
            "Focused verification ran without a complete candidate binding and cannot "
            "serve as release regression evidence."
        )
    return evidence


def run_named_verification(
    s: state_store.Store, name: str, grant_id: str | None, session: str | None,
    task_id: str | None = None, stage: str = "focused",
) -> dict:
    if stage not in ("focused", "release"):
        raise SdlcError("Verification stage must be focused or release.")
    if session and not grant_id:
        raise SdlcError("A work-session ID may be supplied only with --grant.")
    if grant_id and not session:
        raise SdlcError("--session is required when using a verification grant.")
    if grant_id and session:
        command = select_verification_command(s, name)
        isolation_reason = windows_sandbox_reason(s, command)
        input_fingerprint = None
        grant = None
        reason = isolation_reason
        if reason is None:
            try:
                input_fingerprint = verification_input_fingerprint(s, command)
            except (OSError, SdlcError) as exc:
                reason = f"Trusted input verification is unavailable: {exc}"
        if reason is None:
            if input_fingerprint is None:
                raise SdlcError("Verification grant use requires a trusted input fingerprint.")
            reason = verification_grant_reason(
                s, grant_id, session, command, input_fingerprint
            )
            if reason is None:
                state = autonomy_policy.load_autonomy(s)
                grant = next(item for item in state["grants"] if item["id"] == grant_id)
                try:
                    candidate_revision, relevant_input_fingerprint = verification_candidate_binding(s)
                except (OSError, SdlcError) as exc:
                    if stage == "release":
                        raise SdlcError(
                            f"Release verification requires readable candidate inputs: {exc}"
                        ) from exc
                    candidate_revision, relevant_input_fingerprint = None, None
                if stage == "release" and candidate_revision is None:
                    raise SdlcError(
                        "Release verification requires a Git candidate revision; "
                        "focused verification remains available."
                    )
                try:
                    result, exit_code, duration_ms = run_windows_sandbox(
                        s, command, grant_id, session, input_fingerprint
                    )
                except VerificationIsolationUnavailable as exc:
                    reason = str(exc)
                else:
                    return record_verification_result(
                        s, command, result, exit_code, duration_ms, grant, input_fingerprint,
                        task_id, stage, candidate_revision, relevant_input_fingerprint,
                    )
        if re.fullmatch(r"AG-\d{3}", grant_id):
            s.log(
                "autonomy-grant-use", grant_id=grant_id, outcome="review-required",
                command_sha256=command["fingerprint"],
                input_sha256=input_fingerprint if input_fingerprint else None,
                reason_code="verification-grant-not-applicable",
            )
        print(f"Verification grant not applied: {reason} Per-run authorization is required.")
        command = authorize_verification_command(s, name, set())
    else:
        command = authorize_verification_command(s, name, set())

    cwd = Path(command["resolved_cwd"])
    if cwd != cwd.resolve() or not cwd.is_relative_to(s.root):
        raise SdlcError("Verification working directory changed after authorization.")
    try:
        candidate_revision, relevant_input_fingerprint = verification_candidate_binding(s)
    except (OSError, SdlcError) as exc:
        if stage == "release":
            raise SdlcError(
                f"Release verification requires readable candidate inputs: {exc}"
            ) from exc
        candidate_revision, relevant_input_fingerprint = None, None
    if stage == "release" and candidate_revision is None:
        raise SdlcError(
            "Release verification requires a Git candidate revision; "
            "focused verification remains available."
        )
    environment = {
        key: os.environ[key] for key in ("PATH", "SYSTEMROOT", *command["environment"])
        if key in os.environ
    }
    argv = command["argv"]
    executable = argv[0]
    if command["platform"] == "windows":
        # Windows can dispatch batch files through a shell even when shell=False.
        path = Path(executable)
        if path.drive or path.parent != Path(".") or executable.startswith((".", "\\")):
            executable = str((cwd / path).resolve())
        else:
            executable = shutil.which(executable, path=environment.get("PATH", os.defpath)) or ""
        if not executable or Path(executable).suffix.lower() not in (".exe", ".com"):
            raise SdlcError("On Windows, verification requires a native executable (.exe or .com), not a batch file.")
    started = time.monotonic()
    exit_code = None
    try:
        completed = subprocess.run(
            argv, executable=executable, cwd=cwd, env=environment, shell=False, check=False,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=command["timeout_seconds"],
        )
        exit_code = completed.returncode
        result = "passed" if exit_code == 0 else "failed"
    except subprocess.TimeoutExpired:
        result = "timed-out"
    except OSError as exc:
        result = "launch-failed"
        print(f"Cannot start verification command (OS error {exc.errno}). Check the executable and cwd.",
              file=sys.stderr)
    return record_verification_result(
        s, command, result, exit_code, round((time.monotonic() - started) * 1000),
        task_id=task_id, stage=stage, candidate_revision=candidate_revision,
        relevant_input_fingerprint=relevant_input_fingerprint,
    )


def cmd_verification_run(args) -> int:
    s = state_store.open_store(args)
    active_batches = [
        batch for batch in task_batches.load_batch_state(s)["batches"]
        if batch["status"] == "running" and batch["active_task_id"] is not None
    ]
    if args.stage == "release" and (active_batches or args.task is not None):
        raise SdlcError(
            "Release-stage verification must run outside an active batch and cannot be "
            "linked to an in-progress task."
        )
    if active_batches and args.task is None:
        raise SdlcError(
            "A verification run during an active batch must identify its task with --task."
        )
    if args.task is not None:
        task = s.find(s.tasks, args.task, "task")
        if task["status"] != "in-progress":
            raise SdlcError(f"Verification can be linked only to an in-progress task; {task['id']} is {task['status']}.")
        if active_batches and all(batch["active_task_id"] != task["id"] for batch in active_batches):
            raise SdlcError(f"{task['id']} is not the active task in the current batch.")
    evidence = run_named_verification(
        s, args.name, args.grant_id, args.session,
        task["id"] if args.task is not None else None,
        args.stage,
    )
    return 0 if evidence["result"] == "passed" else 1


def cmd_verification_registry(args) -> int:
    s = state_store.open_store(args)
    entries = load_verification_commands(s)
    if args.action == "fingerprint":
        command = select_verification_command(s, args.name)
        reason = windows_sandbox_reason(s, command)
        if reason:
            raise SdlcError(
                f"Reusable verification is unavailable: {reason} Continue with per-run consent."
            )
        print(json.dumps({
            "name": command["name"],
            "command_fingerprint": command["fingerprint"],
            "input_fingerprint": verification_input_fingerprint(s, command),
            "runner": "windows-sandbox",
        }, indent=2))
        return 0
    if args.action == "list":
        print(json.dumps({"version": 1, "commands": entries}, indent=2))
        return 0
    if args.action == "add":
        platforms = {}
        for platform, encoded in args.argv:
            if platform in platforms:
                raise SdlcError(f"Duplicate verification platform: {platform}")
            try:
                platforms[platform] = {"argv": json.loads(encoded)}
            except ValueError as exc:
                raise SdlcError(f"{platform} argv must be a JSON array of strings.") from exc
        if any(entry["name"] == args.name for entry in entries):
            raise SdlcError(f"Verification command already exists: {args.name}")
        entries.append(verification_entry(s, {
            "name": args.name, "kind": args.kind, "cwd": args.cwd, "timeout_seconds": args.timeout,
            "platforms": platforms, "environment": args.env,
            "effects": [] if args.no_effects else args.effect or ["unknown"],
        }))
    else:
        entry = next((entry for entry in entries if entry["name"] == args.name), None)
        if entry is None:
            raise SdlcError(f"Unknown verification command: {args.name}")
        entries.remove(entry)
    try:
        # An exclusively created staging file avoids following a pre-existing temporary-file link.
        with tempfile.TemporaryDirectory(dir=s.dir) as staging:
            pending = Path(staging) / VERIFICATION_FILENAME
            pending.write_text(json.dumps({"version": 1, "commands": entries}, indent=2) + "\n", encoding="utf-8")
            pending.replace(verification_registry_path(s))
    except OSError as exc:
        raise SdlcError(f"Cannot update {VERIFICATION_FILENAME}: {exc}") from exc
    print(f"Verification command {args.name}: {args.action} complete.")
    return 0


def external_evidence_registry_path(s: state_store.Store) -> Path:
    path = s.dir / EXTERNAL_EVIDENCE_FILENAME
    if path.is_symlink() or path.resolve() != path:
        raise SdlcError(f"{EXTERNAL_EVIDENCE_FILENAME} must not redirect to another path.")
    return path


def external_evidence_entry(s: state_store.Store, entry: object) -> dict:
    fields = {
        "id", "kind", "source", "url", "source_revision", "run_id", "source_reported_result",
        "provenance_status", "recorded_by", "recorded_at", "crs", "tasks", "deployments",
    }
    if not isinstance(entry, dict) or set(entry) != fields:
        raise SdlcError("Each external evidence entry must contain the supported version 1 fields.")

    def text_field(name: str, *, optional: bool = False, limit: int = 256) -> str | None:
        value = entry[name]
        if optional and value is None:
            return None
        if (not isinstance(value, str) or not value.strip() or len(value) > limit
                or any(ord(char) < 32 for char in value)):
            qualifier = "optional " if optional else ""
            raise SdlcError(f"External evidence {qualifier}{name.replace('_', ' ')} must be non-empty text.")
        return value.strip()

    credential_value = re.compile(
        r"\b(?:bearer\s+\S+|(?:access[_-]?token|refresh[_-]?token|token|password|secret|"
        r"api[_-]?key|client[_-]?secret|authorization)\s*[:=]\s*\S+)",
        re.IGNORECASE,
    )

    entry_id = text_field("id")
    if not re.fullmatch(r"EV-[0-9]{3,}", entry_id):
        raise SdlcError("External evidence IDs must use the EV-001 format.")
    kind = text_field("kind", limit=64)
    source = text_field("source", limit=128)
    url = text_field("url", limit=2048)
    try:
        parsed_url = urlsplit(url)
        hostname = parsed_url.hostname
        parsed_url.port
    except ValueError as exc:
        raise SdlcError("External evidence URL must be a valid HTTPS URL.") from exc
    if (parsed_url.scheme.lower() != "https" or not hostname
            or parsed_url.username is not None or parsed_url.password is not None or parsed_url.fragment):
        raise SdlcError("External evidence URL must use HTTPS and must not contain credentials or fragments.")
    sensitive_query_names = ("token", "secret", "password", "credential", "authorization",
                             "authentication", "apikey", "accesskey", "signature", "jwt")
    query_names = (re.sub(r"[^a-z0-9]", "", key.casefold())
                   for key, _ in parse_qsl(parsed_url.query, keep_blank_values=True))
    if any(name in ("auth", "key", "sig", "code") or any(term in name for term in sensitive_query_names)
           for name in query_names):
        raise SdlcError("External evidence URL must not contain credential-like query parameters.")

    source_revision = text_field("source_revision")
    run_id = text_field("run_id", optional=True)
    source_result = text_field("source_reported_result", optional=True)
    provenance_status = text_field("provenance_status", limit=16)
    if provenance_status not in ("observed", "unverified"):
        raise SdlcError("External evidence provenance status must be observed or unverified.")
    recorded_by = text_field("recorded_by", limit=128)
    recorded_at = text_field("recorded_at", limit=64)
    if any(
        credential_value.search(value)
        for value in (kind, source, source_revision, run_id, source_result, recorded_by)
        if value is not None
    ):
        raise SdlcError("External evidence metadata must not contain credentials.")
    try:
        timestamp = _dt.datetime.fromisoformat(recorded_at.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            raise ValueError
    except ValueError as exc:
        raise SdlcError("External evidence recorded_at must be an ISO 8601 timestamp with a timezone.") from exc

    links = {}
    for field, records, kind_name in (
        ("crs", s.change_requests, "change request"),
        ("tasks", s.tasks, "task"),
        ("deployments", s.project["deployments"], "deployment"),
    ):
        values = entry[field]
        if (not isinstance(values, list) or any(not isinstance(value, str) or not value.strip() for value in values)
                or len({value.casefold() for value in values}) != len(values)):
            raise SdlcError(f"External evidence {field} must be a list of unique IDs.")
        links[field] = [s.find(records, value, kind_name)["id"] for value in values]

    return {
        "id": entry_id,
        "kind": kind,
        "source": source,
        "url": url,
        "source_revision": source_revision,
        "run_id": run_id,
        "source_reported_result": source_result,
        "provenance_status": provenance_status,
        "recorded_by": recorded_by,
        "recorded_at": recorded_at,
        **links,
    }


def load_external_evidence(s: state_store.Store) -> list[dict]:
    path = external_evidence_registry_path(s)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {EXTERNAL_EVIDENCE_FILENAME}: {exc}") from exc
    if (not isinstance(data, dict) or set(data) != {"version", "entries"}
            or type(data["version"]) is not int or data["version"] != 1
            or not isinstance(data["entries"], list)):
        raise SdlcError(f"{EXTERNAL_EVIDENCE_FILENAME} must contain version 1 and an entries array.")
    entries = [external_evidence_entry(s, raw) for raw in data["entries"]]
    if len({entry["id"] for entry in entries}) != len(entries):
        raise SdlcError("External evidence IDs must be unique.")
    return entries


def cmd_external_evidence(args) -> int:
    s = state_store.open_store(args)
    entries = load_external_evidence(s)
    if args.action == "list":
        print(json.dumps({"version": 1, "entries": entries}, indent=2))
        return 0

    record = external_evidence_entry(s, {
        "id": state_store.next_id(entries, "EV"),
        "kind": args.kind,
        "source": args.source,
        "url": args.url,
        "source_revision": args.source_revision,
        "run_id": args.run_id,
        "source_reported_result": args.source_reported_result,
        "provenance_status": args.provenance_status,
        "recorded_by": args.recorded_by,
        "recorded_at": seams.now(),
        "crs": args.cr,
        "tasks": args.task,
        "deployments": args.deployment,
    })
    entries.append(record)
    try:
        with tempfile.TemporaryDirectory(dir=s.dir) as staging:
            pending = Path(staging) / EXTERNAL_EVIDENCE_FILENAME
            pending.write_text(json.dumps({"version": 1, "entries": entries}, indent=2) + "\n", encoding="utf-8")
            pending.replace(external_evidence_registry_path(s))
    except OSError as exc:
        raise SdlcError(f"Cannot update {EXTERNAL_EVIDENCE_FILENAME}: {exc}") from exc
    print(f"Recorded external evidence {record['id']} in .sdlc/{EXTERNAL_EVIDENCE_FILENAME}.")
    return 0
