"""Validate security reports and evaluate advisory or enforcement policy."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class SecurityPolicyError(ValueError):
    """Raised when a security report or decision record is invalid."""


_STATUSES = {"complete", "findings", "incomplete", "disabled", "not_run"}
_SEVERITIES = {"critical", "high", "medium", "low", "unknown"}
_FINGERPRINT = re.compile(r"^[A-Za-z0-9._:-]{1,256}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_DECISION_ID = re.compile(r"^SD-\d{3,}$")
_RISK_FIELDS = {
    "id",
    "kind",
    "finding_id",
    "severity",
    "owner",
    "rationale",
    "mitigation",
    "approver",
    "recorded_at",
    "expires_on",
}
_INCOMPLETE_FIELDS = {
    "id",
    "kind",
    "run_id",
    "report_sha256",
    "owner",
    "rationale",
    "approver",
    "recorded_at",
}
_MAX_AGE_DAYS = {"critical": 30, "high": 90}


@dataclass(frozen=True)
class ReportFinding:
    fingerprint: str
    severity: str


@dataclass(frozen=True)
class SecurityReport:
    run_id: str
    status: str
    findings: tuple[ReportFinding, ...]


@dataclass(frozen=True)
class PolicyEvaluation:
    exit_code: int
    messages: tuple[str, ...]


def _object(value: Any, path: str) -> dict:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise SecurityPolicyError(f"{path} must be an object with string keys")
    return value


def _nonempty(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SecurityPolicyError(f"{path} must be a non-empty string")
    return value.strip()


def _utc_datetime(value: Any, path: str) -> dt.datetime:
    text = _nonempty(value, path)
    try:
        parsed = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SecurityPolicyError(f"{path} must be an ISO 8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise SecurityPolicyError(f"{path} must include a timezone")
    return parsed.astimezone(dt.timezone.utc)


def _date(value: Any, path: str) -> dt.date:
    text = _nonempty(value, path)
    try:
        return dt.date.fromisoformat(text)
    except ValueError as exc:
        raise SecurityPolicyError(f"{path} must be an ISO date (YYYY-MM-DD)") from exc


def _display(value: str) -> str:
    return re.sub(r"[\x00-\x1f\x7f]", " ", value)


def parse_sarif(data: Any) -> SecurityReport:
    """Parse the single-run SARIF shape emitted by the security normalizer."""
    root = _object(data, "SARIF report")
    if root.get("version") != "2.1.0":
        raise SecurityPolicyError("SARIF report version must be 2.1.0")
    runs = root.get("runs")
    if not isinstance(runs, list) or len(runs) != 1:
        raise SecurityPolicyError("SARIF report must contain exactly one run")
    run = _object(runs[0], "SARIF run")
    properties = _object(run.get("properties"), "SARIF run properties")
    status = _nonempty(properties.get("scanStatus"), "SARIF scanStatus")
    if status not in _STATUSES:
        raise SecurityPolicyError(f"Unsupported SARIF scanStatus: {status}")
    run_id = properties.get("runId", "")
    if not isinstance(run_id, str):
        raise SecurityPolicyError("SARIF runId must be a string")
    results = run.get("results")
    if not isinstance(results, list):
        raise SecurityPolicyError("SARIF results must be an array")

    findings = []
    seen_fingerprints = set()
    for index, raw_result in enumerate(results):
        result = _object(raw_result, f"SARIF results[{index}]")
        fingerprints = _object(
            result.get("partialFingerprints"),
            f"SARIF results[{index}].partialFingerprints",
        )
        fingerprint = _nonempty(
            fingerprints.get("agenticSdlc/v1"),
            f"SARIF results[{index}].partialFingerprints.agenticSdlc/v1",
        )
        if not _FINGERPRINT.fullmatch(fingerprint):
            raise SecurityPolicyError(
                f"SARIF results[{index}] has an invalid normalized fingerprint"
            )
        if fingerprint in seen_fingerprints:
            raise SecurityPolicyError(f"SARIF contains duplicate finding {fingerprint}")
        seen_fingerprints.add(fingerprint)
        result_properties = _object(
            result.get("properties"),
            f"SARIF results[{index}].properties",
        )
        severity = _nonempty(
            result_properties.get("severity"),
            f"SARIF results[{index}].properties.severity",
        ).lower()
        if severity not in _SEVERITIES:
            raise SecurityPolicyError(
                f"SARIF results[{index}] has unsupported severity {severity}"
            )
        findings.append(ReportFinding(fingerprint, severity))
    return SecurityReport(run_id.strip(), status, tuple(findings))


def read_sarif_file(path: str | Path) -> tuple[SecurityReport, str]:
    """Read a SARIF file once and return its parsed report and exact content hash."""
    source = Path(path)
    try:
        content = source.read_bytes()
    except OSError as exc:
        raise SecurityPolicyError(f"Cannot read SARIF report {source}: {exc}") from exc
    try:
        data = json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SecurityPolicyError(f"SARIF report is not valid UTF-8 JSON: {source}") from exc
    return parse_sarif(data), hashlib.sha256(content).hexdigest()


def empty_decision_state() -> dict:
    return {"schema_version": 1, "decisions": []}


def read_decision_state(path: str | Path) -> dict:
    """Load the versioned decision state; a missing file means no decisions."""
    source = Path(path)
    if not source.exists():
        return empty_decision_state()
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SecurityPolicyError(f"Cannot read security decision state {source}: {exc}") from exc
    return validate_decision_state(data)


def validate_decision_state(data: Any) -> dict:
    state = _object(data, "security decision state")
    if set(state) != {"schema_version", "decisions"}:
        raise SecurityPolicyError(
            "security decision state must contain only schema_version and decisions"
        )
    if type(state["schema_version"]) is not int or state["schema_version"] != 1:
        raise SecurityPolicyError("Unsupported security decision schema_version")
    decisions = state["decisions"]
    if not isinstance(decisions, list):
        raise SecurityPolicyError("security decision decisions must be an array")
    decision_ids = set()
    normalized = []
    for index, value in enumerate(decisions):
        item = _object(value, f"security decision decisions[{index}]")
        kind = item.get("kind")
        expected = _RISK_FIELDS if kind == "risk-acceptance" else (
            _INCOMPLETE_FIELDS if kind == "incomplete-acknowledgement" else None
        )
        if expected is None:
            raise SecurityPolicyError(f"security decision decisions[{index}] has an invalid kind")
        if set(item) != expected:
            raise SecurityPolicyError(
                f"security decision decisions[{index}] has missing or unknown fields"
            )
        decision_id = _nonempty(item["id"], f"security decision decisions[{index}].id")
        if not _DECISION_ID.fullmatch(decision_id):
            raise SecurityPolicyError(f"Invalid security decision ID: {decision_id}")
        if decision_id in decision_ids:
            raise SecurityPolicyError(f"Duplicate security decision ID: {decision_id}")
        decision_ids.add(decision_id)
        for field in ("owner", "rationale", "approver"):
            _nonempty(item[field], f"security decision {decision_id}.{field}")
        recorded_at = _utc_datetime(
            item["recorded_at"],
            f"security decision {decision_id}.recorded_at",
        )
        if kind == "risk-acceptance":
            fingerprint = _nonempty(item["finding_id"], f"security decision {decision_id}.finding_id")
            if not _FINGERPRINT.fullmatch(fingerprint):
                raise SecurityPolicyError(f"Invalid finding ID in security decision {decision_id}")
            severity = _nonempty(item["severity"], f"security decision {decision_id}.severity")
            if severity not in _MAX_AGE_DAYS:
                raise SecurityPolicyError(
                    f"Security decision {decision_id} must be for High or Critical severity"
                )
            _nonempty(item["mitigation"], f"security decision {decision_id}.mitigation")
            expiry = _date(item["expires_on"], f"security decision {decision_id}.expires_on")
            age = (expiry - recorded_at.date()).days
            if age < 0 or age > _MAX_AGE_DAYS[severity]:
                raise SecurityPolicyError(
                    f"Security decision {decision_id} expiry exceeds the "
                    f"{_MAX_AGE_DAYS[severity]} days allowed for {severity.title()}"
                )
        else:
            _nonempty(item["run_id"], f"security decision {decision_id}.run_id")
            report_hash = _nonempty(
                item["report_sha256"],
                f"security decision {decision_id}.report_sha256",
            )
            if not _SHA256.fullmatch(report_hash):
                raise SecurityPolicyError(
                    f"Security decision {decision_id} has an invalid report SHA-256"
                )
        normalized.append(dict(item))
    return {"schema_version": 1, "decisions": normalized}


def _required_decision_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SecurityPolicyError(f"{field} must be a non-empty string")
    return value.strip()


def new_risk_decision(
    report: SecurityReport,
    decision_id: str,
    finding_id: str,
    owner: str,
    rationale: str,
    mitigation: str,
    approver: str,
    expires_on: str,
    recorded_at: str,
) -> dict:
    finding = next(
        (item for item in report.findings if item.fingerprint == finding_id),
        None,
    )
    if finding is None:
        raise SecurityPolicyError("Finding ID is not present in the supplied SARIF report")
    if finding.severity not in _MAX_AGE_DAYS:
        raise SecurityPolicyError("Risk decisions are allowed only for High or Critical findings")
    recorded = _utc_datetime(recorded_at, "recorded_at")
    expiry = _date(expires_on, "expires")
    age = (expiry - recorded.date()).days
    maximum = _MAX_AGE_DAYS[finding.severity]
    if age < 0 or age > maximum:
        raise SecurityPolicyError(
            f"Expiry must be between today and {_MAX_AGE_DAYS[finding.severity]} days "
            f"from today for {finding.severity.title()} findings"
        )
    decision = {
        "id": _required_decision_text(decision_id, "decision ID"),
        "kind": "risk-acceptance",
        "finding_id": finding.fingerprint,
        "severity": finding.severity,
        "owner": _required_decision_text(owner, "owner"),
        "rationale": _required_decision_text(rationale, "rationale"),
        "mitigation": _required_decision_text(mitigation, "mitigation"),
        "approver": _required_decision_text(approver, "approver"),
        "recorded_at": recorded.isoformat(timespec="seconds"),
        "expires_on": expiry.isoformat(),
    }
    return validate_decision_state(
        {"schema_version": 1, "decisions": [decision]}
    )["decisions"][0]


def new_incomplete_ack(
    report: SecurityReport,
    decision_id: str,
    report_sha256: str,
    owner: str,
    rationale: str,
    approver: str,
    recorded_at: str,
) -> dict:
    if report.status != "incomplete":
        raise SecurityPolicyError(
            "Only an incomplete security report can be acknowledged"
        )
    if not report.run_id:
        raise SecurityPolicyError("Incomplete report must have a runId to be acknowledged")
    if not _SHA256.fullmatch(report_sha256):
        raise SecurityPolicyError("report_sha256 must be a SHA-256 hex digest")
    _utc_datetime(recorded_at, "recorded_at")
    decision = {
        "id": _required_decision_text(decision_id, "decision ID"),
        "kind": "incomplete-acknowledgement",
        "run_id": report.run_id,
        "report_sha256": report_sha256,
        "owner": _required_decision_text(owner, "owner"),
        "rationale": _required_decision_text(rationale, "rationale"),
        "approver": _required_decision_text(approver, "approver"),
        "recorded_at": recorded_at,
    }
    return validate_decision_state(
        {"schema_version": 1, "decisions": [decision]}
    )["decisions"][0]


def _active_risk_decision(
    decisions: list[dict],
    finding: ReportFinding,
    today: dt.date,
) -> dict | None:
    candidates = []
    for decision in decisions:
        if (
            decision["kind"] == "risk-acceptance"
            and decision["finding_id"] == finding.fingerprint
            and decision["severity"] == finding.severity
            and _date(decision["expires_on"], "expires_on") >= today
            and _utc_datetime(decision["recorded_at"], "recorded_at").date() <= today
        ):
            candidates.append(decision)
    return max(
        candidates,
        key=lambda decision: (
            _utc_datetime(decision["recorded_at"], "recorded_at"),
            decision["id"],
        ),
        default=None,
    )


def _active_incomplete_ack(
    decisions: list[dict],
    report: SecurityReport,
    report_sha256: str | None,
    today: dt.date,
) -> dict | None:
    if report_sha256 is None:
        return None
    return max(
        (
            decision
            for decision in decisions
            if decision["kind"] == "incomplete-acknowledgement"
            and decision["run_id"] == report.run_id
            and decision["report_sha256"] == report_sha256
            and _utc_datetime(decision["recorded_at"], "recorded_at").date() <= today
        ),
        key=lambda decision: (
            _utc_datetime(decision["recorded_at"], "recorded_at"),
            decision["id"],
        ),
        default=None,
    )


def evaluate_policy(
    *,
    enabled: bool,
    mode: str,
    report: SecurityReport,
    decisions: Any,
    report_sha256: str | None,
    today: dt.date | None = None,
) -> PolicyEvaluation:
    if not isinstance(enabled, bool):
        raise SecurityPolicyError("security.enabled must be a boolean")
    if mode not in {"advisory", "enforcement"}:
        raise SecurityPolicyError("security.mode must be advisory or enforcement")
    state = validate_decision_state(decisions)
    current_date = today or dt.datetime.now(dt.timezone.utc).date()
    messages = [
        f"Security scan status: {report.status}; findings: {len(report.findings)}."
    ]
    if not enabled:
        messages.append("Security checks are disabled; no enforcement was applied.")
        return PolicyEvaluation(0, tuple(messages))
    if mode == "advisory":
        messages.append("Advisory mode: findings and incomplete scans do not block.")
        return PolicyEvaluation(0, tuple(messages))

    blocked = False
    if report.status in {"disabled", "not_run"}:
        messages.append(
            f"Enforcement blocked: the scan status is {report.status}; no completed scan is available."
        )
        blocked = True
    elif report.status == "incomplete":
        acknowledgement = _active_incomplete_ack(
            state["decisions"],
            report,
            report_sha256,
            current_date,
        )
        if acknowledgement is None:
            messages.append(
                "Enforcement blocked: incomplete coverage needs an acknowledgement "
                "for this exact run and report."
            )
            blocked = True
        else:
            messages.append(
                "Incomplete scan remains incomplete; continuation acknowledged by "
                f"{_display(acknowledgement['approver'])}: "
                f"{_display(acknowledgement['rationale'])}"
            )

    high_risk = [
        finding
        for finding in report.findings
        if finding.severity in _MAX_AGE_DAYS
    ]
    if not high_risk:
        messages.append("No High or Critical findings.")
    for finding in high_risk:
        decision = _active_risk_decision(
            state["decisions"],
            finding,
            current_date,
        )
        if decision is None:
            messages.append(
                f"{finding.severity.title()} finding {_display(finding.fingerprint)}: "
                "no valid, unexpired risk decision; enforcement blocked."
            )
            blocked = True
        else:
            messages.append(
                f"{finding.severity.title()} finding {_display(finding.fingerprint)}: "
                f"accepted until {decision['expires_on']} by {_display(decision['approver'])}; "
                f"owner {_display(decision['owner'])}; "
                f"rationale: {_display(decision['rationale'])}; "
                f"mitigation: {_display(decision['mitigation'])}."
            )
    return PolicyEvaluation(1 if blocked else 0, tuple(messages))


def audit_decisions(state: Any, history_events: list[dict]) -> list[str]:
    """Ensure every decision record exactly matches one human CLI history event."""
    try:
        validated = validate_decision_state(state)
    except SecurityPolicyError as exc:
        return [f"security decision state is invalid: {exc}"]
    decision_events = {}
    errors = []
    for event in history_events:
        if not isinstance(event, dict):
            continue
        event_name = event.get("event")
        if event_name not in {"security-risk-decision", "security-incomplete-ack"}:
            continue
        decision = event.get("decision")
        if not isinstance(decision, dict) or not isinstance(decision.get("id"), str):
            errors.append("security decision history event has no valid decision record.")
            continue
        decision_id = decision["id"]
        if decision_id in decision_events:
            errors.append(f"security decision {decision_id} has duplicate history events.")
        decision_events[decision_id] = (event_name, decision)

    state_by_id = {item["id"]: item for item in validated["decisions"]}
    expected_events = {
        "risk-acceptance": "security-risk-decision",
        "incomplete-acknowledgement": "security-incomplete-ack",
    }
    for decision_id, decision in state_by_id.items():
        logged = decision_events.get(decision_id)
        if logged is None:
            errors.append(
                f"security decision {decision_id} has no matching human decision in history.jsonl."
            )
        elif (
            logged[0] != expected_events[decision["kind"]]
            or logged[1] != decision
        ):
            errors.append(
                f"security decision {decision_id} does not match its history.jsonl event."
            )
    for decision_id in decision_events.keys() - state_by_id.keys():
        errors.append(
            f"security decision history event {decision_id} has no matching state record."
        )
    return errors


def confirmation_phrase(kind: str, identifier: str) -> str:
    """Return a short typed challenge bound to the exact finding or scan run."""
    actions = {"risk": "ACCEPT RISK", "incomplete": "ACKNOWLEDGE INCOMPLETE"}
    if kind not in actions:
        raise SecurityPolicyError(f"Unsupported security decision kind: {kind}")
    if not isinstance(identifier, str) or not identifier:
        raise SecurityPolicyError("Decision confirmation identifier is required")
    token = hashlib.sha256(identifier.encode("utf-8")).hexdigest()[:16].upper()
    return f"{actions[kind]} {token}"
