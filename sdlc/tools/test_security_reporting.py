import json
import tempfile
import unittest
from pathlib import Path

from security_findings import (
    CoverageRecord,
    NormalizedFinding,
    NormalizedScan,
    normalize_gitleaks_sarif,
)
from security_reporting import (
    ReportMetadata,
    build_markdown_report,
    build_sarif,
    write_security_reports,
)


def _metadata(**updates):
    values = {
        "run_id": "run-123",
        "commit": "abc123",
        "started_at": "2026-12-03T10:00:00Z",
        "completed_at": "2026-12-03T10:01:00Z",
        "scope": ("python",),
        "tool_versions": {"semgrep": "1.188.0", "trivy": "0.76.2"},
    }
    values.update(updates)
    return ReportMetadata(**values)


class SecurityReportingTest(unittest.TestCase):
    def test_req_005_writes_sarif_21_with_normalized_provenance(self):
        finding = NormalizedFinding(
            tool="trivy",
            rule_id="CVE-2025-0001",
            title="Example issue",
            severity="high",
            source_severity="HIGH",
            fingerprint="trivy:stable-fingerprint",
            location="requirements.txt",
            line=3,
            cwe=("CWE-79",),
            cvss=8.1,
            remediation="Upgrade to 2.0.",
            component="example-package",
            installed_version="1.0",
            fixed_version="2.0",
        )
        metadata = _metadata(
            ruleset_versions={"semgrep-rules": "a5ad171"},
            database_versions={"trivy": "updated-2026-12-03"},
        )
        report = build_sarif((NormalizedScan("trivy", (finding,)),), metadata)

        self.assertEqual(report["version"], "2.1.0")
        run = report["runs"][0]
        self.assertEqual(run["tool"]["driver"]["rules"][0]["id"], "trivy:CVE-2025-0001")
        self.assertEqual(run["results"][0]["level"], "error")
        self.assertEqual(run["properties"]["findingCount"], 1)
        self.assertEqual(run["properties"]["severityCounts"]["high"], 1)
        self.assertEqual(
            run["results"][0]["properties"]["sourceSeverity"],
            "HIGH",
        )
        self.assertEqual(
            run["results"][0]["properties"]["installedVersion"],
            "1.0",
        )
        self.assertEqual(
            run["results"][0]["locations"][0]["physicalLocation"]["artifactLocation"]["uri"],
            "requirements.txt",
        )
        self.assertEqual(run["properties"]["toolVersions"]["trivy"], "0.76.2")
        self.assertEqual(
            run["properties"]["rulesetVersions"]["semgrep-rules"],
            "a5ad171",
        )
        self.assertEqual(
            run["properties"]["databaseVersions"]["trivy"],
            "updated-2026-12-03",
        )

    def test_req_009_incomplete_scans_never_become_complete_or_findings(self):
        finding = NormalizedFinding(
            tool="semgrep",
            rule_id="example-rule",
            title="Example",
            severity="high",
            source_severity="ERROR",
            fingerprint="semgrep:fingerprint",
        )
        scan = NormalizedScan(
            "semgrep",
            (finding,),
            ("Semgrep reported 1 scan error(s).",),
        )

        sarif = build_sarif((scan,), _metadata())
        markdown = build_markdown_report((scan,), _metadata())

        self.assertEqual(
            sarif["runs"][0]["properties"]["incompleteReasons"],
            list(scan.incomplete_reasons),
        )
        self.assertFalse(sarif["runs"][0]["invocations"][0]["executionSuccessful"])
        self.assertIn("**Status:** `incomplete`", markdown)

    def test_req_009_coverage_gaps_prevent_a_complete_status(self):
        metadata = _metadata(coverage_gaps=("No .NET SAST provider is configured.",))
        sarif = build_sarif((), metadata)
        markdown = build_markdown_report((), metadata)

        self.assertEqual(sarif["runs"][0]["properties"]["scanStatus"], "incomplete")
        self.assertTrue(sarif["runs"][0]["invocations"][0]["executionSuccessful"])
        self.assertIn("**Status:** `incomplete`", markdown)

    def test_req_006_reports_missing_control_evidence_as_not_tested(self):
        markdown = build_markdown_report((), _metadata())
        sarif = build_sarif((), _metadata())

        self.assertIn("OWASP ASVS v5 Level 2:** not tested", markdown)
        self.assertIn("OWASP Web Security Testing Guide:** not tested", markdown)
        self.assertIn("does not verify ASVS or WSTG controls", markdown)
        self.assertEqual(sarif["runs"][0]["properties"]["coverage"], [])
        self.assertEqual(
            tuple(
                item["status"]
                for item in sarif["runs"][0]["properties"]["coverageStandards"]
            ),
            ("not_tested", "not_tested"),
        )
        self.assertIn("Trivy vulnerability database provenance is not recorded", markdown)

    def test_req_001_disabled_scan_is_not_reported_as_an_execution_failure(self):
        sarif = build_sarif((), _metadata(state="disabled"))
        markdown = build_markdown_report((), _metadata(state="disabled"))

        self.assertEqual(sarif["runs"][0]["properties"]["scanStatus"], "disabled")
        self.assertEqual(sarif["runs"][0]["invocations"], [])
        self.assertIn("**Status:** `disabled`", markdown)

    def test_req_008_markdown_escapes_untrusted_report_fields(self):
        finding = NormalizedFinding(
            tool="gitleaks",
            rule_id="test-rule",
            title="**Danger** [click](https://example.test) <script>",
            severity="unknown",
            source_severity="none",
            fingerprint="gitleaks:fingerprint",
            location="src/|config|.py",
        )

        markdown = build_markdown_report(
            (NormalizedScan("gitleaks", (finding,)),),
            _metadata(),
        )

        self.assertIn(r"\*\*Danger\*\*", markdown)
        self.assertIn(r"\[click\]", markdown)
        self.assertIn(r"\<script\>", markdown)
        self.assertIn(r"src/\|config\|.py", markdown)

    def test_req_008_gitleaks_secret_text_does_not_reach_generated_reports(self):
        scan = normalize_gitleaks_sarif(
            {
                "version": "2.1.0",
                "runs": [
                    {
                        "tool": {
                            "driver": {
                                "name": "gitleaks",
                                "rules": [
                                    {
                                        "id": "test-key",
                                        "shortDescription": {"text": "Test key"},
                                    }
                                ],
                            }
                        },
                        "results": [
                            {
                                "ruleId": "test-key",
                                "level": "error",
                                "message": {"text": "SENSITIVE-CANARY"},
                                "properties": {"secret": "SENSITIVE-CANARY"},
                                "locations": [
                                    {
                                        "physicalLocation": {
                                            "artifactLocation": {"uri": "config.txt"},
                                            "region": {"startLine": 1},
                                            "regionSnippets": [
                                                {"snippet": {"text": "SENSITIVE-CANARY"}}
                                            ],
                                        }
                                    }
                                ],
                            }
                        ],
                    }
                ],
            }
        )
        sarif = build_sarif((scan,), _metadata())
        markdown = build_markdown_report((scan,), _metadata())

        self.assertNotIn("SENSITIVE-CANARY", json.dumps(sarif) + markdown)

    def test_req_006_records_manual_coverage_without_inferring_unlisted_controls(self):
        coverage = (
            CoverageRecord(
                standard="ASVS-v5-L2",
                control_id="control-example",
                status="verified",
                evidence=("docs/review.md",),
                reviewer="reviewer",
                rationale="Reviewed manually.",
            ),
        )

        markdown = build_markdown_report((), _metadata(), coverage)
        sarif = build_sarif((), _metadata(), coverage)

        self.assertIn(
            "1 control(s) explicitly recorded; unlisted controls remain not tested.",
            markdown,
        )
        self.assertIn("control-example", markdown)
        self.assertEqual(
            sarif["runs"][0]["properties"]["coverage"][0]["status"],
            "verified",
        )
        self.assertEqual(
            len(sarif["runs"][0]["properties"]["coverage"]),
            1,
        )
        self.assertEqual(
            tuple(
                item["status"]
                for item in sarif["runs"][0]["properties"]["coverageStandards"]
            ),
            ("evidence_recorded", "not_tested"),
        )

    def test_req_005_writes_both_report_artifacts(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            sarif_path = root / "reports" / "scan.sarif"
            markdown_path = root / "reports" / "scan.md"

            write_security_reports(
                (),
                _metadata(),
                sarif_path,
                markdown_path,
            )

            self.assertEqual(json.loads(sarif_path.read_text(encoding="utf-8"))["version"], "2.1.0")
            self.assertIn("Security scan report", markdown_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
