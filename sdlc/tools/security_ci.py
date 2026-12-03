#!/usr/bin/env python3
"""Run opt-in security scans for CI and retain only normalized outputs."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from security_adapters import (
    ScanContext,
    ScannerAdapter,
    detect_project_stacks,
    select_profile_adapters,
)
from security_dast import ZapAdapter
from security_findings import (
    ScanInputError,
    load_coverage_evidence,
    normalize_gitleaks_sarif,
    normalize_semgrep_json,
    normalize_trivy_json,
    normalize_zap_traditional_json,
    validate_cyclonedx,
)
from security_gitleaks import GITLEAKS_VERSION, GitleaksAdapter
from security_policy import (
    SecurityPolicyError,
    audit_decisions,
    evaluate_policy,
    read_decision_state,
    read_sarif_file,
)
from security_profile import ProfileError, SecurityProfile, load_profile
from security_reporting import ReportMetadata, build_sarif, write_security_reports
from security_sast import (
    SEMGREP_RULES_COMMIT,
    SEMGREP_VERSION,
    SemgrepAdapter,
)
from security_trivy import TRIVY_VERSION, TrivyAdapter

CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


class SecurityCiError(Exception):
    """Raised when CI security setup or report generation cannot proceed."""


@dataclass(frozen=True)
class ScanOutcome:
    exit_code: int
    status: str
    finding_count: int
    severity_counts: dict[str, int]
    output_dir: Path | None


_NORMALIZERS = {
    "semgrep-json": normalize_semgrep_json,
    "trivy-json": normalize_trivy_json,
    "sarif": normalize_gitleaks_sarif,
    "zap-traditional-json": normalize_zap_traditional_json,
}
_TOOL_VERSIONS = {
    "semgrep-ce": SEMGREP_VERSION,
    "trivy": TRIVY_VERSION,
    "gitleaks": GITLEAKS_VERSION,
    "zap": "2.17.1",
}


def preflight_profile(
    profile: SecurityProfile,
    github_output: str | Path | None = None,
    summary_path: str | Path | None = None,
) -> bool:
    """Expose the validated profile opt-in for conditional GitHub Actions steps."""
    enabled = profile.enabled
    if github_output is not None:
        output = Path(github_output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("a", encoding="utf-8") as stream:
            stream.write(f"enabled={str(enabled).lower()}\n")
    if not enabled:
        _record_summary(
            Path(summary_path) if summary_path else None,
            ScanOutcome(0, "disabled", 0, {}, None),
        )
    return enabled


def _default_adapters() -> tuple[ScannerAdapter, ...]:
    return (SemgrepAdapter(), TrivyAdapter(), GitleaksAdapter(), ZapAdapter())


def _output_directory(project_root: Path, output_dir: str | Path) -> Path:
    requested = Path(output_dir)
    resolved = (project_root / requested).resolve() if not requested.is_absolute() else requested.resolve()
    if resolved == project_root:
        raise SecurityCiError("Security output directory must be inside, not equal to, the project root.")
    try:
        resolved.relative_to(project_root)
    except ValueError as exc:
        raise SecurityCiError("Security output directory must be inside the project root.") from exc
    return resolved


def _commit(project_root: Path, runner: CommandRunner) -> str:
    try:
        result = runner(
            ["git", "rev-parse", "HEAD"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SecurityCiError("Could not determine the source commit for the security report.") from exc
    commit = result.stdout.strip()
    if result.returncode != 0 or not commit:
        raise SecurityCiError("Could not determine the source commit for the security report.")
    return commit


def _normalizer(output_format: str):
    try:
        return _NORMALIZERS[output_format]
    except KeyError as exc:
        raise SecurityCiError(f"Unsupported scanner output format: {output_format}") from exc


def _load_raw_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _history_events(project_root: Path) -> list[dict]:
    history_path = project_root / ".sdlc" / "history.jsonl"
    if not history_path.exists():
        return []
    events = []
    try:
        for line in history_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                event = json.loads(line)
                if not isinstance(event, dict):
                    raise SecurityCiError("SDLC decision history contains a non-object event.")
                events.append(event)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SecurityCiError("Could not read the SDLC decision history.") from exc
    return events


def _decisions(project_root: Path) -> dict:
    try:
        state = read_decision_state(project_root / ".sdlc" / "security-decisions.json")
    except SecurityPolicyError as exc:
        raise SecurityCiError("Security decision state is invalid.") from exc
    errors = audit_decisions(state, _history_events(project_root))
    if errors:
        raise SecurityCiError("Security decision state does not match its audit history.")
    return state


def _record_summary(path: Path | None, outcome: ScanOutcome) -> None:
    if path is None:
        return
    counts = outcome.severity_counts
    text = (
        "## Optional security scan\n\n"
        f"- Status: `{outcome.status}`\n"
        f"- Findings: {outcome.finding_count} "
        f"(Critical {counts.get('critical', 0)}, High {counts.get('high', 0)}, "
        f"Medium {counts.get('medium', 0)}, Low {counts.get('low', 0)}, "
        f"Unknown {counts.get('unknown', 0)})\n"
    )
    summary = Path(path)
    with summary.open("a", encoding="utf-8") as stream:
        stream.write(text)


def _write_reports(
    scans: list,
    metadata: ReportMetadata,
    output_dir: Path,
    coverage,
    *,
    exit_code: int,
) -> ScanOutcome:
    output_dir.mkdir(parents=True, exist_ok=True)
    sarif_path = output_dir / "report.sarif"
    markdown_path = output_dir / "report.md"
    write_security_reports(
        scans,
        metadata,
        sarif_path,
        markdown_path,
        coverage,
    )
    sarif = build_sarif(scans, metadata, coverage)
    run_properties = sarif["runs"][0]["properties"]
    return ScanOutcome(
        exit_code=exit_code,
        status=run_properties["scanStatus"],
        finding_count=run_properties["findingCount"],
        severity_counts=run_properties["severityCounts"],
        output_dir=output_dir,
    )


def _parse_invocation(
    adapter: ScannerAdapter,
    invocation,
    output_dir: Path,
    scans: list,
    sbom_paths: list[str],
    incomplete_reasons: list[str],
) -> None:
    if not invocation.output_file.is_file():
        incomplete_reasons.append(
            f"{adapter.name} did not produce its expected {invocation.output_format} output."
        )
        return
    try:
        raw_data = _load_raw_json(invocation.output_file)
        if invocation.output_format == "cyclonedx-json":
            sbom = validate_cyclonedx(raw_data)
            destination = output_dir / invocation.output_file.name
            if destination.exists():
                raise SecurityCiError(
                    f"Multiple SBOM invocations use the same output name: {destination.name}"
                )
            destination.write_text(
                json.dumps(sbom, indent=2) + "\n",
                encoding="utf-8",
            )
            sbom_paths.append(destination.relative_to(output_dir.parent).as_posix())
        else:
            scans.append(_normalizer(invocation.output_format)(raw_data))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ScanInputError, ValueError) as exc:
        incomplete_reasons.append(
            f"{adapter.name} output could not be normalized ({type(exc).__name__})."
        )


def _run_invocation(
    adapter: ScannerAdapter,
    invocation,
    project_root: Path,
    runner: CommandRunner,
    scans: list,
    sbom_paths: list[str],
    incomplete_reasons: list[str],
    artifact_dir: Path,
) -> None:
    try:
        result = runner(
            list(invocation.argv),
            cwd=str(project_root),
            capture_output=True,
            text=True,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        incomplete_reasons.append(
            f"{adapter.name} could not start ({type(exc).__name__})."
        )
        return
    if result.returncode != 0:
        incomplete_reasons.append(
            f"{adapter.name} exited with code {result.returncode}."
        )
        return
    _parse_invocation(
        adapter,
        invocation,
        artifact_dir,
        scans,
        sbom_paths,
        incomplete_reasons,
    )


def run_security_scan(
    profile: SecurityProfile,
    project_root: str | Path,
    output_dir: str | Path,
    *,
    opt_in: bool,
    command_runner: CommandRunner = subprocess.run,
    adapters: Iterable[ScannerAdapter] | None = None,
    container_images: tuple[str, ...] = (),
    coverage_path: str | Path | None = None,
    summary_path: str | Path | None = None,
) -> ScanOutcome:
    """Execute selected scanners, discard raw output, and apply the configured policy."""
    if not isinstance(opt_in, bool):
        raise SecurityCiError("The explicit CI opt-in must be a boolean.")
    if not opt_in:
        outcome = ScanOutcome(0, "not_run", 0, {}, None)
        _record_summary(Path(summary_path) if summary_path else None, outcome)
        return outcome

    root = Path(project_root).resolve()
    if not root.is_dir():
        raise SecurityCiError(f"Project root is not a directory: {root}")
    artifacts = _output_directory(root, output_dir)
    artifacts.mkdir(parents=True, exist_ok=True)
    started_at = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    run_id = f"security-{uuid.uuid4().hex}"

    if not profile.enabled:
        metadata = ReportMetadata(
            run_id=run_id,
            commit="not-recorded",
            started_at=started_at,
            completed_at=dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
            scope=(),
            tool_versions={},
            state="disabled",
        )
        outcome = _write_reports([], metadata, artifacts, (), exit_code=0)
        _record_summary(Path(summary_path) if summary_path else None, outcome)
        return outcome

    commit = _commit(root, command_runner)
    detection = detect_project_stacks(root)
    registry = tuple(adapters) if adapters is not None else _default_adapters()
    selection, selected_adapters = select_profile_adapters(
        registry,
        profile,
        detection,
    )
    scans = []
    sbom_paths = []
    incomplete_reasons = []
    coverage_gaps = list(selection.coverage_gaps)
    tool_versions = {}
    ruleset_versions = {}
    with tempfile.TemporaryDirectory(prefix="agentic-sdlc-security-") as raw_dir:
        raw_output = Path(raw_dir)
        context = ScanContext(
            project_root=root,
            output_dir=raw_output,
            profile=profile,
            stacks=selection.selected,
            container_images=container_images,
        )
        for adapter in selected_adapters:
            if adapter.category == "dast" and profile.dast.mode == "active":
                incomplete_reasons.append(
                    "Active DAST was not run in CI because it requires typed human authorization."
                )
                continue
            try:
                prepare = getattr(adapter, "prepare", None)
                if prepare is not None:
                    prepare(context)
                plan = adapter.build_plan(context)
            except (OSError, RuntimeError, subprocess.SubprocessError, ValueError) as exc:
                incomplete_reasons.append(
                    f"{adapter.name} preparation failed ({type(exc).__name__})."
                )
                continue
            tool_versions[adapter.name] = _TOOL_VERSIONS.get(adapter.name, "unknown")
            coverage_gaps.extend(plan.coverage_gaps)
            if adapter.name == "semgrep-ce":
                ruleset_versions["semgrep-rules"] = SEMGREP_RULES_COMMIT
            for invocation in plan.invocations:
                _run_invocation(
                    adapter,
                    invocation,
                    root,
                    command_runner,
                    scans,
                    sbom_paths,
                    incomplete_reasons,
                    artifacts,
                )

    coverage = load_coverage_evidence(coverage_path) if coverage_path else ()
    state = (
        "incomplete"
        if incomplete_reasons or coverage_gaps
        else "complete"
    )
    metadata = ReportMetadata(
        run_id=run_id,
        commit=commit,
        started_at=started_at,
        completed_at=dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        scope=selection.selected,
        tool_versions=tool_versions,
        ruleset_versions=ruleset_versions,
        coverage_gaps=tuple(dict.fromkeys(coverage_gaps)),
        incomplete_reasons=tuple(dict.fromkeys(incomplete_reasons)),
        sbom_paths=tuple(sbom_paths),
        state=state,
    )
    provisional = build_sarif(scans, metadata, coverage)
    report_path = artifacts / "report.sarif"
    write_security_reports(
        scans,
        metadata,
        report_path,
        artifacts / "report.md",
        coverage,
    )
    report, report_sha256 = read_sarif_file(report_path)
    decisions = _decisions(root)
    policy = evaluate_policy(
        enabled=profile.enabled,
        mode=profile.mode,
        report=report,
        decisions=decisions,
        report_sha256=report_sha256,
    )
    outcome = ScanOutcome(
        exit_code=policy.exit_code,
        status=provisional["runs"][0]["properties"]["scanStatus"],
        finding_count=provisional["runs"][0]["properties"]["findingCount"],
        severity_counts=provisional["runs"][0]["properties"]["severityCounts"],
        output_dir=artifacts,
    )
    _record_summary(Path(summary_path) if summary_path else None, outcome)
    return outcome


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Project root")
    parser.add_argument("--profile", default="security/security-profile.yml")
    parser.add_argument("--output", default="security-output")
    parser.add_argument("--opt-in", action="store_true", help="Explicitly authorize this CI run")
    parser.add_argument("--preflight", action="store_true", help="Validate profile and set GitHub output")
    parser.add_argument("--github-output", help="GITHUB_OUTPUT file for --preflight")
    parser.add_argument("--image", action="append", default=[], help="Explicit container image to scan")
    parser.add_argument("--coverage", help="Manual ASVS/WSTG evidence JSON")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root).resolve()
    profile_path = Path(args.profile)
    if not profile_path.is_absolute():
        profile_path = root / profile_path
    try:
        profile = load_profile(profile_path)
        if args.preflight:
            enabled = preflight_profile(
                profile,
                args.github_output,
                os.environ.get("GITHUB_STEP_SUMMARY"),
            )
            print(f"Security profile enabled: {str(enabled).lower()}")
            return 0
        summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
        outcome = run_security_scan(
            profile,
            root,
            args.output,
            opt_in=args.opt_in,
            container_images=tuple(args.image),
            coverage_path=args.coverage,
            summary_path=summary_path,
        )
    except (
        OSError,
        ProfileError,
        ScanInputError,
        SecurityCiError,
        SecurityPolicyError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(
        f"Security scan status: {outcome.status}; "
        f"findings: {outcome.finding_count}."
    )
    return outcome.exit_code


if __name__ == "__main__":
    sys.exit(main())
