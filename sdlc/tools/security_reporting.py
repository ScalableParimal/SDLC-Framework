"""Build redacted SARIF and Markdown reports from normalized scan results."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Mapping, Sequence
from urllib.parse import quote

from security_findings import (
    CoverageRecord,
    NormalizedFinding,
    NormalizedScan,
    combine_findings,
)


@dataclass(frozen=True)
class ReportMetadata:
    run_id: str
    commit: str
    started_at: str
    completed_at: str
    scope: tuple[str, ...]
    tool_versions: Mapping[str, str]
    ruleset_versions: Mapping[str, str] = field(default_factory=dict)
    database_versions: Mapping[str, str] = field(default_factory=dict)
    coverage_gaps: tuple[str, ...] = ()
    incomplete_reasons: tuple[str, ...] = ()
    sbom_paths: tuple[str, ...] = ()
    state: str = "complete"

    def __post_init__(self) -> None:
        if self.state not in {"complete", "incomplete", "not_run", "disabled"}:
            raise ValueError(f"Unsupported report state: {self.state}")
        for field_name in ("run_id", "commit", "started_at", "completed_at"):
            if not isinstance(getattr(self, field_name), str):
                raise TypeError(f"{field_name} must be a string")
        if any(not isinstance(item, str) for item in self.scope):
            raise TypeError("scope entries must be strings")
        for field_name in ("tool_versions", "ruleset_versions", "database_versions"):
            values = getattr(self, field_name)
            if any(
                not isinstance(name, str) or not isinstance(version, str)
                for name, version in values.items()
            ):
                raise TypeError(f"{field_name} keys and values must be strings")
        for field_name in (
            "coverage_gaps",
            "incomplete_reasons",
            "sbom_paths",
        ):
            if any(not isinstance(item, str) for item in getattr(self, field_name)):
                raise TypeError(f"{field_name} entries must be strings")


_SEVERITY_RANK = {
    "unknown": 0,
    "low": 1,
    "medium": 2,
    "high": 3,
    "critical": 4,
}
_SARIF_LEVEL = {
    "unknown": "none",
    "low": "note",
    "medium": "warning",
    "high": "error",
    "critical": "error",
}
_STANDARDS = (
    ("ASVS-v5-L2", "OWASP ASVS v5 Level 2"),
    ("WSTG", "OWASP Web Security Testing Guide"),
)
_COVERAGE_STATUS_LABEL = {
    "verified": "verified",
    "failed": "failed",
    "not_tested": "not tested",
    "not_applicable": "not applicable",
}


def report_status(
    findings: Sequence[NormalizedFinding],
    metadata: ReportMetadata,
) -> str:
    if metadata.state in {"disabled", "not_run"}:
        return metadata.state
    if (
        metadata.state == "incomplete"
        or metadata.incomplete_reasons
        or metadata.coverage_gaps
    ):
        return "incomplete"
    return "findings" if findings else "complete"


def _prepare_report(
    scans: Sequence[NormalizedScan],
    metadata: ReportMetadata,
) -> tuple[tuple[NormalizedFinding, ...], ReportMetadata]:
    scan_results = tuple(scans)
    findings = combine_findings(scan_results)
    reasons = tuple(
        dict.fromkeys(
            (
                *metadata.incomplete_reasons,
                *(
                    reason
                    for scan in scan_results
                    for reason in scan.incomplete_reasons
                ),
            )
        )
    )
    if (
        (reasons or metadata.coverage_gaps)
        and metadata.state not in {"disabled", "not_run"}
    ):
        metadata = replace(
            metadata,
            incomplete_reasons=reasons,
            state="incomplete",
        )
    elif reasons != metadata.incomplete_reasons:
        metadata = replace(metadata, incomplete_reasons=reasons)
    return findings, metadata


def _safe_markdown(value: str) -> str:
    escaped = value.replace("\\", "\\\\")
    for character in ("`", "*", "_", "[", "]", "<", ">", "|"):
        escaped = escaped.replace(character, f"\\{character}")
    return re.sub(r"[\r\n]+", " ", escaped)


def _artifact_uri(path: str) -> str:
    normalized = path.replace("\\", "/")
    if normalized.lower().startswith("file://"):
        return quote(normalized, safe="/:%")
    if re.match(r"^[A-Za-z]:/", normalized):
        return "file:///" + quote(normalized, safe="/:")
    if normalized.startswith("/"):
        return "file://" + quote(normalized, safe="/:")
    return quote(normalized, safe="/:._-%")


def _coverage_lines(records: Sequence[CoverageRecord]) -> list[str]:
    lines = []
    for standard, label in _STANDARDS:
        selected = [record for record in records if record.standard == standard]
        if not selected:
            lines.append(f"- **{label}:** not tested (no control-level evidence supplied).")
            continue
        lines.append(
            f"- **{label}:** {len(selected)} control(s) explicitly recorded; "
            "unlisted controls remain not tested."
        )
        for record in selected:
            details = [
                f"status: {_COVERAGE_STATUS_LABEL[record.status]}",
                f"reviewer: {_safe_markdown(record.reviewer) or 'not recorded'}",
            ]
            if record.evidence:
                details.append(
                    "evidence: "
                    + ", ".join(_safe_markdown(item) for item in record.evidence)
                )
            if record.rationale:
                details.append(f"rationale: {_safe_markdown(record.rationale)}")
            lines.append(
                f"  - `{_safe_markdown(record.control_id)}` - " + "; ".join(details)
            )
    return lines


def _rule_key(finding: NormalizedFinding) -> str:
    return f"{finding.tool}:{finding.rule_id}"


def build_sarif(
    scans: Sequence[NormalizedScan],
    metadata: ReportMetadata,
    coverage: Sequence[CoverageRecord] = (),
) -> dict:
    findings, metadata = _prepare_report(scans, metadata)
    status = report_status(findings, metadata)
    rules_by_key = {}
    rule_ranks = {}
    for finding in findings:
        key = _rule_key(finding)
        rule = rules_by_key.get(key)
        if rule is None:
            rules_by_key[key] = {
                "id": key,
                "shortDescription": {"text": finding.title},
                "defaultConfiguration": {
                    "level": _SARIF_LEVEL[finding.severity]
                },
                "properties": {
                    "scanner": finding.tool,
                    "originalRuleId": finding.rule_id,
                },
            }
            rule_ranks[key] = _SEVERITY_RANK[finding.severity]
        elif _SEVERITY_RANK[finding.severity] > rule_ranks[key]:
            rule["defaultConfiguration"]["level"] = _SARIF_LEVEL[finding.severity]
            rule_ranks[key] = _SEVERITY_RANK[finding.severity]

    rules = list(rules_by_key.values())
    rule_indexes = {rule["id"]: index for index, rule in enumerate(rules)}
    severity_counts = {
        severity: sum(finding.severity == severity for finding in findings)
        for severity in ("critical", "high", "medium", "low", "unknown")
    }
    coverage_summaries = []
    for standard, label in _STANDARDS:
        standard_records = [
            record for record in coverage if record.standard == standard
        ]
        recorded = len(standard_records)
        status_value = (
            "evidence_recorded"
            if any(record.status != "not_tested" for record in standard_records)
            else "not_tested"
        )
        coverage_summaries.append(
            {
                "standard": standard,
                "label": label,
                "status": status_value,
                "recordedControlCount": recorded,
                "unlistedControlsStatus": "not_tested",
            }
        )
    results = []
    for finding in findings:
        result = {
            "ruleId": _rule_key(finding),
            "ruleIndex": rule_indexes[_rule_key(finding)],
            "level": _SARIF_LEVEL[finding.severity],
            "message": {"text": finding.title},
            "partialFingerprints": {
                "agenticSdlc/v1": finding.fingerprint,
            },
            "properties": {
                "scanner": finding.tool,
                "severity": finding.severity,
                "sourceSeverity": finding.source_severity,
                "cwe": list(finding.cwe),
                "remediation": finding.remediation,
            },
        }
        for property_name, value in (
            ("component", finding.component),
            ("installedVersion", finding.installed_version),
            ("fixedVersion", finding.fixed_version),
        ):
            if value is not None:
                result["properties"][property_name] = value
        if finding.cvss is not None:
            result["properties"]["cvss"] = finding.cvss
        if finding.location:
            physical_location = {
                "artifactLocation": {"uri": _artifact_uri(finding.location)}
            }
            if finding.line is not None:
                physical_location["region"] = {"startLine": finding.line}
            result["locations"] = [{"physicalLocation": physical_location}]
        results.append(result)

    invocations = []
    if status not in {"disabled", "not_run"}:
        invocations.append(
            {
                "executionSuccessful": not metadata.incomplete_reasons,
                "properties": {
                    "scanStatus": status,
                    "runId": metadata.run_id,
                    "commit": metadata.commit,
                    "startedAt": metadata.started_at,
                    "completedAt": metadata.completed_at,
                },
            }
        )
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "Agentic SDLC Security Normalizer",
                        "rules": rules,
                    }
                },
                "invocations": invocations,
                "results": results,
                "properties": {
                    "scanStatus": status,
                    "scope": list(metadata.scope),
                    "toolVersions": dict(metadata.tool_versions),
                    "rulesetVersions": dict(metadata.ruleset_versions),
                    "databaseVersions": dict(metadata.database_versions),
                    "findingCount": len(findings),
                    "severityCounts": severity_counts,
                    "coverageGaps": list(metadata.coverage_gaps),
                    "incompleteReasons": list(metadata.incomplete_reasons),
                    "sbomPaths": list(metadata.sbom_paths),
                    "coverageStandards": coverage_summaries,
                    "coverage": [
                        {
                            "standard": record.standard,
                            "controlId": record.control_id,
                            "status": record.status,
                            "evidence": list(record.evidence),
                            "reviewer": record.reviewer,
                            "rationale": record.rationale,
                        }
                        for record in coverage
                    ],
                },
            }
        ],
    }


def build_markdown_report(
    scans: Sequence[NormalizedScan],
    metadata: ReportMetadata,
    coverage: Sequence[CoverageRecord] = (),
) -> str:
    findings, metadata = _prepare_report(scans, metadata)
    status = report_status(findings, metadata)
    counts = {
        severity: sum(finding.severity == severity for finding in findings)
        for severity in ("critical", "high", "medium", "low", "unknown")
    }
    lines = [
        f"# Security scan report - {_safe_markdown(metadata.run_id)}",
        "",
        f"**Status:** `{status}`",
        f"**Commit:** `{_safe_markdown(metadata.commit) or 'not recorded'}`",
        f"**Started:** {_safe_markdown(metadata.started_at)}",
        f"**Completed:** {_safe_markdown(metadata.completed_at)}",
        "",
        "> Scanner results are evidence for review, not proof that the project is secure.",
        "> A clean automated scan does not verify ASVS or WSTG controls.",
        "",
        "## Scope",
    ]
    lines.extend(
        [f"- {_safe_markdown(item)}" for item in metadata.scope]
        or ["- No scan scope recorded."]
    )
    lines.extend(["", "## Scanner versions"])
    lines.extend(
        [
            f"- {_safe_markdown(name)}: {_safe_markdown(version)}"
            for name, version in sorted(metadata.tool_versions.items())
        ]
        or ["- No scanner versions recorded."]
    )
    lines.extend(["", "## Ruleset and vulnerability database provenance"])
    lines.extend(
        [
            f"- Ruleset {_safe_markdown(name)}: {_safe_markdown(version)}"
            for name, version in sorted(metadata.ruleset_versions.items())
        ]
        or ["- No ruleset versions recorded."]
    )
    lines.extend(
        [
            f"- Database {_safe_markdown(name)}: {_safe_markdown(version)}"
            for name, version in sorted(metadata.database_versions.items())
        ]
        or ["- No vulnerability database versions recorded."]
    )
    if "trivy" in metadata.tool_versions and "trivy" not in metadata.database_versions:
        lines.append(
            "- Trivy vulnerability database provenance is not recorded; "
            "its database is time-varying."
        )
    lines.extend(
        [
            "",
            "## Summary",
            f"- Findings: {len(findings)} "
            f"(critical {counts['critical']}, high {counts['high']}, "
            f"medium {counts['medium']}, low {counts['low']}, "
            f"unknown {counts['unknown']})",
            f"- Run status: `{status}`",
        ]
    )
    if not findings and status == "complete":
        lines.append("- No findings were reported by these scans; this is not proof of security.")
    if metadata.coverage_gaps:
        lines.extend(["", "## Coverage gaps"])
        lines.extend(f"- {_safe_markdown(gap)}" for gap in metadata.coverage_gaps)
    if metadata.incomplete_reasons:
        lines.extend(["", "## Incomplete scan details"])
        lines.extend(
            f"- {_safe_markdown(reason)}" for reason in metadata.incomplete_reasons
        )
    lines.extend(["", "## ASVS / WSTG evidence coverage"])
    lines.extend(_coverage_lines(coverage))
    lines.extend(["", "## Findings"])
    if not findings:
        lines.append("- None reported.")
    else:
        for finding in findings:
            location = finding.location or "location not provided"
            if finding.line is not None:
                location = f"{location}:{finding.line}"
            lines.extend(
                [
                    f"### [{finding.severity.upper()}] "
                    f"{_safe_markdown(finding.title)}",
                    "",
                    f"- Scanner/rule: `{_safe_markdown(finding.tool)} / "
                    f"{_safe_markdown(finding.rule_id)}`",
                    f"- Fingerprint: `{_safe_markdown(finding.fingerprint)}`",
                    f"- Location: `{_safe_markdown(location)}`",
                    f"- Source severity: `{_safe_markdown(finding.source_severity)}`",
                ]
            )
            if finding.cwe:
                lines.append(f"- CWE: {', '.join(finding.cwe)}")
            if finding.component:
                component = finding.component
                if finding.installed_version:
                    component = f"{component}@{finding.installed_version}"
                lines.append(f"- Component/resource: `{_safe_markdown(component)}`")
            if finding.cvss is not None:
                lines.append(f"- CVSS base score: {finding.cvss:g}")
            if finding.remediation:
                lines.append(f"- Remediation: {_safe_markdown(finding.remediation)}")
            if finding.fixed_version:
                lines.append(f"- Fixed version: `{_safe_markdown(finding.fixed_version)}`")
            lines.append("")
    if metadata.sbom_paths:
        lines.extend(["## CycloneDX SBOM artifacts"])
        lines.extend(f"- `{_safe_markdown(path)}`" for path in metadata.sbom_paths)
    return "\n".join(lines).rstrip() + "\n"


def write_security_reports(
    scans: Sequence[NormalizedScan],
    metadata: ReportMetadata,
    sarif_path: str | Path,
    markdown_path: str | Path,
    coverage: Sequence[CoverageRecord] = (),
) -> None:
    sarif_output = Path(sarif_path)
    markdown_output = Path(markdown_path)
    if sarif_output.resolve() == markdown_output.resolve():
        raise ValueError("SARIF and Markdown report paths must be different")
    sarif_output.parent.mkdir(parents=True, exist_ok=True)
    markdown_output.parent.mkdir(parents=True, exist_ok=True)
    sarif_output.write_text(
        json.dumps(build_sarif(scans, metadata, coverage), indent=2) + "\n",
        encoding="utf-8",
    )
    markdown_output.write_text(
        build_markdown_report(scans, metadata, coverage),
        encoding="utf-8",
    )
