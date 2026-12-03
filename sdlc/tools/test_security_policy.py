import datetime as dt
import hashlib
import unittest

from security_policy import (
    SecurityPolicyError,
    audit_decisions,
    evaluate_policy,
    new_incomplete_ack,
    new_risk_decision,
    parse_sarif,
    validate_decision_state,
)


def report(status="findings", run_id="run-001", results=None):
    return parse_sarif(
        {
            "version": "2.1.0",
            "runs": [
                {
                    "properties": {"scanStatus": status, "runId": run_id},
                    "results": results or [],
                }
            ],
        }
    )


def finding(severity="critical", fingerprint="semgrep:" + "a" * 64):
    return {
        "partialFingerprints": {"agenticSdlc/v1": fingerprint},
        "properties": {"severity": severity},
    }


class SecurityPolicyTest(unittest.TestCase):
    def test_req_010_disabled_enforcement_does_not_block_incomplete_reports(self):
        result = evaluate_policy(
            enabled=False,
            mode="enforcement",
            report=report("incomplete", results=[finding()]),
            decisions={"schema_version": 1, "decisions": []},
            report_sha256=None,
            today=dt.date(2026, 1, 1),
        )

        self.assertEqual(result.exit_code, 0)
        self.assertIn("disabled", " ".join(result.messages).lower())
        self.assertNotIn("blocked", " ".join(result.messages).lower())

    def test_req_010_advisory_mode_never_blocks_findings_or_incomplete_scans(self):
        for scan_status in ("findings", "incomplete"):
            result = evaluate_policy(
                enabled=True,
                mode="advisory",
                report=report(scan_status, results=[finding()]),
                decisions={"schema_version": 1, "decisions": []},
                report_sha256=None,
                today=dt.date(2026, 1, 1),
            )
            self.assertEqual(result.exit_code, 0)
            self.assertIn("advisory", " ".join(result.messages).lower())

    def test_req_010_expiring_high_and_critical_decisions_have_separate_limits(self):
        today = dt.date(2026, 1, 1)
        high_id = "semgrep:" + "b" * 64
        high_report = report(results=[finding("high", high_id)])
        with self.assertRaisesRegex(SecurityPolicyError, "90 days"):
            new_risk_decision(
                high_report,
                "SD-001",
                high_id,
                "owner",
                "reason",
                "mitigation",
                "approver",
                "2026-04-02",
                "2026-01-01T12:00:00+00:00",
            )
        with self.assertRaisesRegex(SecurityPolicyError, "30 days"):
            critical_report = report(
                results=[finding("critical", "semgrep:" + "c" * 64)]
            )
            new_risk_decision(
                critical_report,
                "SD-001",
                "semgrep:" + "c" * 64,
                "owner",
                "reason",
                "mitigation",
                "approver",
                "2026-02-01",
                "2026-01-01T12:00:00+00:00",
            )
        decision = new_risk_decision(
            high_report,
            "SD-001",
            high_id,
            "owner",
            "reason",
            "mitigation",
            "approver",
            "2026-04-01",
            "2026-01-01T12:00:00+00:00",
        )
        self.assertEqual(decision["expires_on"], "2026-04-01")
        self.assertEqual(today.isoformat(), "2026-01-01")

    def test_req_010_risk_decisions_require_matching_high_or_critical_findings(self):
        high_id = "semgrep:" + "e" * 64
        low_id = "semgrep:" + "f" * 64
        scan = report(results=[finding("high", high_id), finding("low", low_id)])

        with self.assertRaisesRegex(SecurityPolicyError, "not present"):
            new_risk_decision(
                scan,
                "SD-001",
                "semgrep:" + "0" * 64,
                "owner",
                "reason",
                "mitigation",
                "approver",
                "2026-01-02",
                "2026-01-01T12:00:00+00:00",
            )
        with self.assertRaisesRegex(SecurityPolicyError, "High or Critical"):
            new_risk_decision(
                scan,
                "SD-001",
                low_id,
                "owner",
                "reason",
                "mitigation",
                "approver",
                "2026-01-02",
                "2026-01-01T12:00:00+00:00",
            )

    def test_req_010_enforcement_keeps_accepted_findings_visible(self):
        today = dt.date(2026, 1, 1)
        fingerprint = "semgrep:" + "a" * 64
        scan = report(results=[finding("critical", fingerprint)])
        decision = new_risk_decision(
            scan,
            "SD-001",
            fingerprint,
            "service team",
            "Temporary exception.",
            "Restrict endpoint access.",
            "Pat",
            "2026-01-31",
            "2026-01-01T12:00:00+00:00",
        )
        result = evaluate_policy(
            enabled=True,
            mode="enforcement",
            report=scan,
            decisions={"schema_version": 1, "decisions": [decision]},
            report_sha256=None,
            today=today,
        )
        self.assertEqual(result.exit_code, 0)
        rendered = " ".join(result.messages)
        self.assertIn(fingerprint, rendered)
        self.assertIn("Temporary exception.", rendered)
        self.assertIn("2026-01-31", rendered)

    def test_req_010_expired_risk_decision_does_not_suppress_finding(self):
        fingerprint = "semgrep:" + "d" * 64
        scan = report(results=[finding("critical", fingerprint)])
        decision = new_risk_decision(
            scan,
            "SD-001",
            fingerprint,
            "service team",
            "Temporary exception.",
            "Restrict endpoint access.",
            "Pat",
            "2026-01-31",
            "2026-01-01T12:00:00+00:00",
        )
        result = evaluate_policy(
            enabled=True,
            mode="enforcement",
            report=scan,
            decisions={"schema_version": 1, "decisions": [decision]},
            report_sha256=None,
            today=dt.date(2026, 2, 1),
        )
        self.assertEqual(result.exit_code, 1)
        self.assertIn("no valid, unexpired risk decision", " ".join(result.messages))

    def test_req_010_incomplete_ack_only_matches_same_run_and_report_hash(self):
        scan = report("incomplete")
        digest = hashlib.sha256(b"same report").hexdigest()
        decision = new_incomplete_ack(
            scan,
            "SD-001",
            digest,
            "owner",
            "Scanner outage; continue unrelated work.",
            "Pat",
            "2026-01-01T12:00:00+00:00",
        )
        accepted = evaluate_policy(
            enabled=True,
            mode="enforcement",
            report=scan,
            decisions={"schema_version": 1, "decisions": [decision]},
            report_sha256=digest,
            today=dt.date(2026, 1, 1),
        )
        rejected = evaluate_policy(
            enabled=True,
            mode="enforcement",
            report=scan,
            decisions={"schema_version": 1, "decisions": [decision]},
            report_sha256=hashlib.sha256(b"changed report").hexdigest(),
            today=dt.date(2026, 1, 1),
        )
        self.assertEqual(accepted.exit_code, 0)
        self.assertIn("incomplete", " ".join(accepted.messages).lower())
        self.assertEqual(rejected.exit_code, 1)

    def test_req_010_audit_requires_state_and_history_to_match(self):
        decision = {
            "id": "SD-001",
            "kind": "risk-acceptance",
            "finding_id": "semgrep:" + "a" * 64,
            "severity": "critical",
            "owner": "owner",
            "rationale": "reason",
            "mitigation": "mitigation",
            "approver": "Pat",
            "recorded_at": "2026-01-01T12:00:00+00:00",
            "expires_on": "2026-01-31",
        }
        state = validate_decision_state({"schema_version": 1, "decisions": [decision]})
        matching = [{"event": "security-risk-decision", "decision": decision}]
        self.assertEqual(audit_decisions(state, matching), [])
        self.assertTrue(audit_decisions(state, []))
        edited = dict(decision, rationale="changed")
        self.assertTrue(
            audit_decisions(
                state,
                [{"event": "security-risk-decision", "decision": edited}],
            )
        )
