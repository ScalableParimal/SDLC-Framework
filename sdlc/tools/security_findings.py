"""Normalize scanner output without retaining source snippets or raw secrets."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit


class ScanInputError(ValueError):
    """Raised when scanner output or coverage evidence is malformed."""


@dataclass(frozen=True)
class NormalizedFinding:
    tool: str
    rule_id: str
    title: str
    severity: str
    source_severity: str
    fingerprint: str
    location: str | None = None
    line: int | None = None
    cwe: tuple[str, ...] = ()
    cvss: float | None = None
    remediation: str = ""
    component: str | None = None
    installed_version: str | None = None
    fixed_version: str | None = None

    def __post_init__(self) -> None:
        if any(
            not isinstance(value, str) or not value
            for value in (self.tool, self.rule_id, self.title, self.fingerprint)
        ):
            raise ValueError("Finding tool, rule ID, title, and fingerprint are required")
        if not isinstance(self.severity, str) or self.severity not in {
            "critical",
            "high",
            "medium",
            "low",
            "unknown",
        }:
            raise ValueError(f"Unsupported normalized severity: {self.severity}")
        if self.line is not None and (
            isinstance(self.line, bool) or not isinstance(self.line, int) or self.line < 1
        ):
            raise ValueError("Finding line must be a positive integer")
        if self.cvss is not None and (
            isinstance(self.cvss, bool)
            or not isinstance(self.cvss, (int, float))
            or not math.isfinite(float(self.cvss))
            or not 0 <= self.cvss <= 10
        ):
            raise ValueError("Finding CVSS score must be between 0 and 10")


@dataclass(frozen=True)
class NormalizedScan:
    tool: str
    findings: tuple[NormalizedFinding, ...]
    incomplete_reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class CoverageRecord:
    standard: str
    control_id: str
    status: str
    evidence: tuple[str, ...]
    reviewer: str
    rationale: str

    def __post_init__(self) -> None:
        if not isinstance(self.standard, str) or self.standard not in {
            "ASVS-v5-L2",
            "WSTG",
        }:
            raise ValueError(f"Unsupported coverage standard: {self.standard}")
        if not isinstance(self.control_id, str) or not self.control_id:
            raise ValueError("Coverage control ID is required")
        if not isinstance(self.status, str) or self.status not in {
            "verified",
            "failed",
            "not_tested",
            "not_applicable",
        }:
            raise ValueError(f"Unsupported coverage status: {self.status}")
        if any(not isinstance(reference, str) or not reference for reference in self.evidence):
            raise ValueError("Coverage evidence references must be non-empty strings")
        if not isinstance(self.reviewer, str) or not isinstance(self.rationale, str):
            raise ValueError("Coverage reviewer and rationale must be strings")
        if self.status in {"verified", "failed"} and (
            not self.evidence or not self.reviewer or not self.rationale
        ):
            raise ValueError(
                f"{self.status} coverage requires evidence, reviewer, and rationale"
            )
        if self.status == "not_applicable" and (
            not self.reviewer or not self.rationale
        ):
            raise ValueError(
                "not_applicable coverage requires reviewer and rationale"
            )


def _mapping(value: Any, path: str) -> dict[str, Any]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ScanInputError(f"{path} must be an object with string keys")
    return value


def _list(value: Any, path: str) -> list[Any]:
    if not isinstance(value, list):
        raise ScanInputError(f"{path} must be an array")
    return value


def _text(value: Any, path: str, default: str | None = None) -> str:
    if value is None and default is not None:
        return default
    if not isinstance(value, str):
        raise ScanInputError(f"{path} must be a string")
    return value.strip()


def _positive_line(value: Any, path: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ScanInputError(f"{path} must be a positive integer")
    return value


def _severity(value: str, source: str) -> str:
    normalized = value.strip().lower()
    if source == "semgrep":
        return {
            "error": "high",
            "warning": "medium",
            "info": "low",
        }.get(normalized, "unknown")
    if source == "gitleaks-sarif":
        return {
            "error": "high",
            "warning": "medium",
            "note": "low",
        }.get(normalized, "unknown")
    if normalized in {"critical", "high", "medium", "low"}:
        return normalized
    return "unknown"


def _cwe_ids(value: Any, path: str) -> tuple[str, ...]:
    if value is None:
        return ()
    values = [value] if isinstance(value, str) else _list(value, path)
    if any(not isinstance(item, str) for item in values):
        raise ScanInputError(f"{path} values must be strings")
    found = {
        match.upper()
        for item in values
        for match in re.findall(r"CWE-\d+", item, flags=re.IGNORECASE)
    }
    return tuple(sorted(found))


def _cvss_score(value: Any, path: str) -> float | None:
    if value is None:
        return None
    values = _mapping(value, path)
    scores = []
    for vendor, metrics in values.items():
        metrics = _mapping(metrics, f"{path}.{vendor}")
        for key, score in metrics.items():
            if not key.lower().endswith("score"):
                continue
            if isinstance(score, bool) or not isinstance(score, (int, float)):
                continue
            numeric_score = float(score)
            if math.isfinite(numeric_score) and 0 <= numeric_score <= 10:
                scores.append(numeric_score)
    return max(scores) if scores else None


def _fingerprint(tool: str, rule_id: str, *parts: str) -> str:
    material = "\0".join((tool, rule_id, *parts))
    return f"{tool}:{hashlib.sha256(material.encode('utf-8')).hexdigest()}"


def normalize_semgrep_json(data: Any) -> NormalizedScan:
    root = _mapping(data, "Semgrep report")
    results = _list(root.get("results"), "Semgrep results")
    errors = _list(root.get("errors", []), "Semgrep errors")
    findings = []
    for index, raw_result in enumerate(results):
        result = _mapping(raw_result, f"Semgrep results[{index}]")
        rule_id = _text(result.get("check_id"), f"Semgrep results[{index}].check_id")
        if not rule_id:
            raise ScanInputError(f"Semgrep results[{index}].check_id cannot be empty")
        path = _text(result.get("path", ""), f"Semgrep results[{index}].path")
        start = _mapping(result.get("start", {}), f"Semgrep results[{index}].start")
        extra = _mapping(result.get("extra", {}), f"Semgrep results[{index}].extra")
        metadata = _mapping(extra.get("metadata", {}), f"Semgrep results[{index}].metadata")
        source_severity = _text(
            extra.get("severity", "UNKNOWN"),
            f"Semgrep results[{index}].extra.severity",
        )
        title = metadata.get("shortDescription", rule_id)
        if isinstance(title, dict):
            title = title.get("text", rule_id)
        title = _text(title, f"Semgrep results[{index}].title", rule_id)
        title = title or rule_id
        raw_fingerprint = extra.get("fingerprint")
        if raw_fingerprint is not None and not isinstance(raw_fingerprint, str):
            raise ScanInputError(f"Semgrep results[{index}].fingerprint must be a string")
        fingerprint = (
            _fingerprint("semgrep", rule_id, raw_fingerprint)
            if raw_fingerprint
            else _fingerprint(
                "semgrep",
                rule_id,
                path,
                str(start.get("line", "")),
            )
        )
        remediation = metadata.get("remediation", "")
        findings.append(
            NormalizedFinding(
                tool="semgrep",
                rule_id=rule_id,
                title=title,
                severity=_severity(source_severity, "semgrep"),
                source_severity=source_severity,
                fingerprint=fingerprint,
                location=path or None,
                line=_positive_line(
                    start.get("line"),
                    f"Semgrep results[{index}].start.line",
                ),
                cwe=_cwe_ids(metadata.get("cwe"), f"Semgrep results[{index}].metadata.cwe"),
                remediation=_text(
                    remediation,
                    f"Semgrep results[{index}].metadata.remediation",
                    "",
                ),
            )
        )
    incomplete = (
        (f"Semgrep reported {len(errors)} scan error(s).",)
        if errors
        else ()
    )
    return NormalizedScan("semgrep", tuple(findings), incomplete)


def normalize_trivy_json(data: Any) -> NormalizedScan:
    root = _mapping(data, "Trivy report")
    if "Results" not in root:
        raise ScanInputError("Trivy report is missing Results")
    raw_results = root.get("Results")
    if raw_results is None:
        raise ScanInputError("Trivy Results must be an array")
    results = _list(raw_results, "Trivy Results")
    findings = []
    for result_index, raw_result in enumerate(results):
        result = _mapping(raw_result, f"Trivy Results[{result_index}]")
        target = _text(result.get("Target", ""), f"Trivy Results[{result_index}].Target")
        vulnerabilities = result.get("Vulnerabilities", [])
        if vulnerabilities is None:
            vulnerabilities = []
        misconfigurations = result.get("Misconfigurations", [])
        if misconfigurations is None:
            misconfigurations = []
        for item_index, raw_item in enumerate(
            _list(vulnerabilities, f"Trivy Results[{result_index}].Vulnerabilities")
        ):
            item = _mapping(raw_item, f"Trivy vulnerability[{item_index}]")
            vulnerability_id = _text(
                item.get("VulnerabilityID", item.get("PkgName", "unknown")),
                f"Trivy vulnerability[{item_index}].VulnerabilityID",
            )
            if not vulnerability_id:
                raise ScanInputError(
                    f"Trivy vulnerability[{item_index}].VulnerabilityID cannot be empty"
                )
            package = _text(item.get("PkgName", ""), f"Trivy vulnerability[{item_index}].PkgName")
            installed = _text(
                item.get("InstalledVersion", ""),
                f"Trivy vulnerability[{item_index}].InstalledVersion",
            )
            source_severity = _text(
                item.get("Severity", "UNKNOWN"),
                f"Trivy vulnerability[{item_index}].Severity",
            )
            title = _text(
                item.get("Title", vulnerability_id),
                f"Trivy vulnerability[{item_index}].Title",
                vulnerability_id,
            ) or vulnerability_id
            fixed = _text(
                item.get("FixedVersion", ""),
                f"Trivy vulnerability[{item_index}].FixedVersion",
            )
            findings.append(
                NormalizedFinding(
                    tool="trivy",
                    rule_id=vulnerability_id,
                    title=title,
                    severity=_severity(source_severity, "trivy"),
                    source_severity=source_severity,
                    fingerprint=_fingerprint(
                        "trivy",
                        vulnerability_id,
                        target,
                        package,
                        installed,
                    ),
                    location=target or None,
                    cwe=_cwe_ids(
                        item.get("CweIDs"),
                        f"Trivy vulnerability[{item_index}].CweIDs",
                    ),
                    cvss=_cvss_score(
                        item.get("CVSS"),
                        f"Trivy vulnerability[{item_index}].CVSS",
                    ),
                    remediation=f"Upgrade to {fixed}" if fixed else "",
                    component=package or None,
                    installed_version=installed or None,
                    fixed_version=fixed or None,
                )
            )
        for item_index, raw_item in enumerate(
            _list(
                misconfigurations,
                f"Trivy Results[{result_index}].Misconfigurations",
            )
        ):
            item = _mapping(raw_item, f"Trivy misconfiguration[{item_index}]")
            rule_id = _text(item.get("ID", "unknown"), f"Trivy misconfiguration[{item_index}].ID")
            if not rule_id:
                raise ScanInputError(
                    f"Trivy misconfiguration[{item_index}].ID cannot be empty"
                )
            source_severity = _text(
                item.get("Severity", "UNKNOWN"),
                f"Trivy misconfiguration[{item_index}].Severity",
            )
            title = _text(
                item.get("Title", rule_id),
                f"Trivy misconfiguration[{item_index}].Title",
                rule_id,
            ) or rule_id
            remediation = _text(
                item.get("Resolution", ""),
                f"Trivy misconfiguration[{item_index}].Resolution",
                "",
            )
            cause = item.get("CauseMetadata")
            if cause is None:
                cause = {}
            cause = _mapping(cause, f"Trivy misconfiguration[{item_index}].CauseMetadata")
            resource = _text(
                cause.get("Resource", ""),
                f"Trivy misconfiguration[{item_index}].CauseMetadata.Resource",
            )
            findings.append(
                NormalizedFinding(
                    tool="trivy",
                    rule_id=rule_id,
                    title=title,
                    severity=_severity(source_severity, "trivy"),
                    source_severity=source_severity,
                    fingerprint=_fingerprint("trivy", rule_id, target, resource),
                    location=target or None,
                    cwe=_cwe_ids(
                        item.get("CweIDs"),
                        f"Trivy misconfiguration[{item_index}].CweIDs",
                    ),
                    remediation=remediation,
                    component=resource or None,
                )
            )
    return NormalizedScan("trivy", tuple(findings))


def normalize_gitleaks_sarif(data: Any) -> NormalizedScan:
    root = _mapping(data, "Gitleaks SARIF")
    if root.get("version") != "2.1.0":
        raise ScanInputError("Gitleaks SARIF version must be 2.1.0")
    runs = _list(root.get("runs"), "Gitleaks SARIF runs")
    if not runs:
        raise ScanInputError("Gitleaks SARIF must contain at least one run")
    findings = []
    incomplete_reasons = []
    for run_index, raw_run in enumerate(runs):
        run = _mapping(raw_run, f"Gitleaks SARIF runs[{run_index}]")
        tool = _mapping(run.get("tool"), f"Gitleaks SARIF runs[{run_index}].tool")
        driver = _mapping(tool.get("driver"), f"Gitleaks SARIF runs[{run_index}].tool.driver")
        rules = {}
        for raw_rule in _list(driver.get("rules", []), "Gitleaks SARIF rules"):
            rule = _mapping(raw_rule, "Gitleaks SARIF rule")
            rule_id = _text(rule.get("id"), "Gitleaks SARIF rule.id")
            description = rule.get("shortDescription", {})
            if isinstance(description, dict):
                description = description.get("text", rule_id)
            rules[rule_id] = _text(description, "Gitleaks SARIF rule description", rule_id)
        invocations = run.get("invocations", [])
        if not isinstance(invocations, list):
            raise ScanInputError("Gitleaks SARIF invocations must be an array")
        for invocation_index, raw_invocation in enumerate(invocations):
            invocation = _mapping(
                raw_invocation,
                f"Gitleaks SARIF runs[{run_index}].invocations[{invocation_index}]",
            )
            successful = invocation.get("executionSuccessful")
            if successful is not None and not isinstance(successful, bool):
                raise ScanInputError(
                    "Gitleaks SARIF executionSuccessful must be a boolean"
                )
            if successful is False:
                incomplete_reasons.append(
                    "Gitleaks reported an unsuccessful scan invocation."
                )
            notifications = invocation.get("toolExecutionNotifications", [])
            if not isinstance(notifications, list):
                raise ScanInputError(
                    "Gitleaks SARIF toolExecutionNotifications must be an array"
                )
            for notification_index, raw_notification in enumerate(notifications):
                notification = _mapping(
                    raw_notification,
                    "Gitleaks SARIF tool execution notification",
                )
                level = notification.get("level")
                if level is not None and (
                    not isinstance(level, str)
                    or level not in {"none", "note", "warning", "error"}
                ):
                    raise ScanInputError(
                        f"Gitleaks SARIF notification {notification_index} has an invalid level"
                    )
                if level == "error":
                    incomplete_reasons.append(
                        "Gitleaks reported a scan execution error."
                    )
        results = _list(run.get("results"), f"Gitleaks SARIF runs[{run_index}].results")
        for result_index, raw_result in enumerate(results):
            result = _mapping(raw_result, f"Gitleaks SARIF results[{result_index}]")
            rule_id = _text(
                result.get("ruleId"),
                f"Gitleaks SARIF results[{result_index}].ruleId",
            )
            if not rule_id:
                raise ScanInputError(
                    f"Gitleaks SARIF results[{result_index}].ruleId cannot be empty"
                )
            level = _text(
                result.get("level", "none"),
                f"Gitleaks SARIF results[{result_index}].level",
            )
            if level not in {"none", "note", "warning", "error"}:
                raise ScanInputError(
                    f"Gitleaks SARIF results[{result_index}].level is invalid"
                )
            locations = _list(
                result.get("locations", []),
                f"Gitleaks SARIF results[{result_index}].locations",
            )
            location = None
            line = None
            if locations:
                first_location = _mapping(locations[0], "Gitleaks SARIF location")
                physical = _mapping(
                    first_location.get("physicalLocation", {}),
                    "Gitleaks SARIF physicalLocation",
                )
                artifact = _mapping(
                    physical.get("artifactLocation", {}),
                    "Gitleaks SARIF artifactLocation",
                )
                location_value = artifact.get("uri")
                if location_value is not None:
                    location = _text(location_value, "Gitleaks SARIF artifact URI")
                region = _mapping(physical.get("region", {}), "Gitleaks SARIF region")
                line = _positive_line(
                    region.get("startLine"),
                    "Gitleaks SARIF region.startLine",
                )
            partial_fingerprints = _mapping(
                result.get("partialFingerprints", {}),
                "Gitleaks SARIF partialFingerprints",
            )
            source_fingerprint = next(
                (
                    (key, value)
                    for key, value in sorted(partial_fingerprints.items())
                    if isinstance(value, str) and value
                ),
                None,
            )
            fingerprint = (
                _fingerprint("gitleaks", rule_id, *source_fingerprint)
                if source_fingerprint
                else _fingerprint("gitleaks", rule_id, location or "", str(line or ""))
            )
            findings.append(
                NormalizedFinding(
                    tool="gitleaks",
                    rule_id=rule_id,
                    title=rules.get(rule_id, rule_id),
                    severity=_severity(level, "gitleaks-sarif"),
                    source_severity=level,
                    fingerprint=fingerprint,
                    location=location,
                    line=line,
                )
            )
    return NormalizedScan(
        "gitleaks",
        tuple(findings),
        tuple(incomplete_reasons),
    )


def normalize_zap_traditional_json(data: Any) -> NormalizedScan:
    """Keep only alert IDs, risk codes, and target origins from ZAP output."""
    root = _mapping(data, "ZAP report")
    sites = _list(root.get("site"), "ZAP site")
    if not sites:
        raise ScanInputError("ZAP report must contain at least one site")

    findings = []
    severities = {"3": "high", "2": "medium", "1": "low", "0": "low"}
    for site_index, raw_site in enumerate(sites):
        site = _mapping(raw_site, f"ZAP site[{site_index}]")
        site_name = _text(site.get("@name"), f"ZAP site[{site_index}].@name")
        parsed = urlsplit(site_name)
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ScanInputError(f"ZAP site[{site_index}] must have a safe HTTP(S) URL")
        try:
            port = parsed.port
        except ValueError as exc:
            raise ScanInputError(f"ZAP site[{site_index}] has an invalid port") from exc
        host = parsed.hostname
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        origin = f"{parsed.scheme.lower()}://{host}"
        if port is not None:
            origin += f":{port}"

        alerts = _list(site.get("alerts"), f"ZAP site[{site_index}].alerts")
        for alert_index, raw_alert in enumerate(alerts):
            alert = _mapping(
                raw_alert,
                f"ZAP site[{site_index}].alerts[{alert_index}]",
            )
            plugin_id = _text(
                alert.get("pluginid"),
                f"ZAP site[{site_index}].alerts[{alert_index}].pluginid",
            )
            if not plugin_id or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", plugin_id):
                raise ScanInputError(
                    f"ZAP site[{site_index}].alerts[{alert_index}] has an invalid plugin ID"
                )
            raw_risk = alert.get("riskcode")
            if isinstance(raw_risk, bool) or not isinstance(raw_risk, (str, int)):
                raise ScanInputError(
                    f"ZAP site[{site_index}].alerts[{alert_index}].riskcode must be text or an integer"
                )
            risk_code = str(raw_risk).strip()
            findings.append(
                NormalizedFinding(
                    tool="zap",
                    rule_id=plugin_id,
                    title=f"ZAP alert {plugin_id}",
                    severity=severities.get(risk_code, "unknown"),
                    source_severity=f"ZAP risk code {risk_code}",
                    fingerprint=_fingerprint("zap", plugin_id, origin),
                    location=origin,
                )
            )
    return NormalizedScan("zap", tuple(findings))


def combine_findings(scans: Iterable[NormalizedScan]) -> tuple[NormalizedFinding, ...]:
    unique = {}
    for scan in scans:
        for finding in scan.findings:
            identity = (
                finding.tool,
                finding.fingerprint,
                finding.location,
                finding.line,
                finding.component,
            )
            unique.setdefault(identity, finding)
    return tuple(
        sorted(
            unique.values(),
            key=lambda finding: (
                finding.tool,
                finding.rule_id,
                finding.location or "",
                finding.line or 0,
            ),
        )
    )


def validate_cyclonedx(data: Any) -> dict[str, Any]:
    root = _mapping(data, "CycloneDX SBOM")
    if root.get("bomFormat") != "CycloneDX":
        raise ScanInputError("SBOM bomFormat must be 'CycloneDX'")
    if not isinstance(root.get("specVersion"), str) or not root["specVersion"]:
        raise ScanInputError("CycloneDX specVersion must be a non-empty string")
    components = root.get("components", [])
    if not isinstance(components, list):
        raise ScanInputError("CycloneDX components must be an array")
    return root


def load_cyclonedx(path: str | Path) -> dict[str, Any]:
    sbom_path = Path(path)
    try:
        data = json.loads(sbom_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ScanInputError(f"Invalid CycloneDX JSON: {sbom_path}") from exc
    return validate_cyclonedx(data)


def load_coverage_evidence(path: str | Path | None) -> tuple[CoverageRecord, ...]:
    if path is None:
        return ()
    coverage_path = Path(path)
    try:
        data = json.loads(coverage_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ScanInputError(f"Invalid coverage evidence JSON: {coverage_path}") from exc
    root = _mapping(data, "Coverage evidence")
    if set(root) != {"schema_version", "controls"}:
        raise ScanInputError("Coverage evidence must contain only schema_version and controls")
    if (
        isinstance(root["schema_version"], bool)
        or not isinstance(root["schema_version"], int)
        or root["schema_version"] != 1
    ):
        raise ScanInputError("Coverage evidence schema_version must be 1")
    controls = _list(root["controls"], "Coverage evidence controls")
    valid_standards = {"ASVS-v5-L2", "WSTG"}
    valid_statuses = {"verified", "failed", "not_tested", "not_applicable"}
    records = []
    seen = set()
    for index, raw_record in enumerate(controls):
        record = _mapping(raw_record, f"Coverage evidence controls[{index}]")
        expected = {
            "standard",
            "control_id",
            "status",
            "evidence",
            "reviewer",
            "rationale",
        }
        if set(record) != expected:
            raise ScanInputError(
                f"Coverage evidence controls[{index}] must contain exactly "
                f"{', '.join(sorted(expected))}"
            )
        standard = _text(record["standard"], f"Coverage controls[{index}].standard")
        control_id = _text(record["control_id"], f"Coverage controls[{index}].control_id")
        status = _text(record["status"], f"Coverage controls[{index}].status")
        if not standard or not control_id or not status:
            raise ScanInputError(
                f"Coverage evidence controls[{index}] identifiers and status cannot be empty"
            )
        if standard not in valid_standards:
            raise ScanInputError(f"Unsupported coverage standard: {standard}")
        if status not in valid_statuses:
            raise ScanInputError(f"Unsupported coverage status: {status}")
        identity = (standard, control_id)
        if identity in seen:
            raise ScanInputError(f"Duplicate coverage record: {standard} {control_id}")
        seen.add(identity)
        evidence = _list(record["evidence"], f"Coverage controls[{index}].evidence")
        if any(not isinstance(reference, str) or not reference.strip() for reference in evidence):
            raise ScanInputError("Coverage evidence references must be non-empty strings")
        reviewer = _text(record["reviewer"], f"Coverage controls[{index}].reviewer", "")
        rationale = _text(record["rationale"], f"Coverage controls[{index}].rationale", "")
        if status in {"verified", "failed"} and (
            not evidence or not reviewer or not rationale
        ):
            raise ScanInputError(
                f"{status} coverage requires evidence, reviewer, and rationale"
            )
        if status == "not_applicable" and (not reviewer or not rationale):
            raise ScanInputError(
                "not_applicable coverage requires reviewer and rationale"
            )
        records.append(
            CoverageRecord(
                standard=standard,
                control_id=control_id,
                status=status,
                evidence=tuple(reference.strip() for reference in evidence),
                reviewer=reviewer,
                rationale=rationale,
            )
        )
    return tuple(records)
