import json
import tempfile
import unittest
from pathlib import Path

from security_findings import (
    ScanInputError,
    NormalizedFinding,
    NormalizedScan,
    combine_findings,
    load_coverage_evidence,
    load_cyclonedx,
    normalize_gitleaks_sarif,
    normalize_semgrep_json,
    normalize_trivy_json,
    normalize_zap_traditional_json,
    validate_cyclonedx,
)


class SecurityFindingsTest(unittest.TestCase):
    def test_req_005_semgrep_normalization_omits_source_snippets(self):
        scan = normalize_semgrep_json(
            {
                "results": [
                    {
                        "check_id": "python.lang.security.audit.eval-detected",
                        "path": "app.py",
                        "start": {"line": 8, "col": 1},
                        "extra": {
                            "severity": "ERROR",
                            "message": "token = 'SENSITIVE-CANARY'",
                            "lines": "token = 'SENSITIVE-CANARY'",
                            "fingerprint": "SENSITIVE-CANARY",
                            "metadata": {
                                "shortDescription": "Unsafe evaluation",
                                "cwe": ["CWE-95: Eval Injection"],
                                "remediation": "Avoid evaluating untrusted input.",
                            },
                        },
                    }
                ],
                "errors": [],
            }
        )

        finding = scan.findings[0]
        self.assertEqual(finding.severity, "high")
        self.assertEqual(finding.source_severity, "ERROR")
        self.assertEqual(finding.cwe, ("CWE-95",))
        self.assertEqual(finding.line, 8)
        self.assertTrue(finding.fingerprint.startswith("semgrep:"))
        self.assertNotIn("SENSITIVE-CANARY", repr(scan))

    def test_req_009_semgrep_errors_mark_the_scan_incomplete(self):
        scan = normalize_semgrep_json(
            {
                "results": [],
                "errors": [{"message": "scanner detail may include sensitive input"}],
            }
        )

        self.assertTrue(scan.incomplete_reasons)
        self.assertNotIn("sensitive input", repr(scan.incomplete_reasons))

    def test_req_009_missing_scanner_results_are_not_treated_as_clean(self):
        with self.assertRaisesRegex(ScanInputError, "missing Results"):
            normalize_trivy_json({})
        with self.assertRaisesRegex(ScanInputError, "must contain at least one run"):
            normalize_gitleaks_sarif({"version": "2.1.0", "runs": []})

    def test_req_005_trivy_normalizes_vulnerabilities_and_misconfigurations(self):
        scan = normalize_trivy_json(
            {
                "Results": [
                    {
                        "Target": "requirements.txt",
                        "Vulnerabilities": [
                            {
                                "VulnerabilityID": "CVE-2025-0001",
                                "PkgName": "example",
                                "InstalledVersion": "1.0",
                                "FixedVersion": "1.1",
                                "Title": "Example vulnerability",
                                "Description": "SENSITIVE-CANARY",
                                "Severity": "CRITICAL",
                                "CweIDs": ["CWE-79"],
                                "CVSS": {"nvd": {"V3Score": 8.8}},
                            }
                        ],
                        "Misconfigurations": [
                            {
                                "ID": "AVD-TEST-0001",
                                "Title": "Unsafe configuration",
                                "Severity": "MEDIUM",
                                "Message": "SENSITIVE-CANARY",
                                "Resolution": "Enable the required protection.",
                                "Code": {"Lines": [{"Content": "SENSITIVE-CANARY"}]},
                                "CauseMetadata": {"Resource": "storage.example"},
                            },
                            {
                                "ID": "AVD-TEST-0001",
                                "Title": "Unsafe configuration",
                                "Severity": "MEDIUM",
                                "Resolution": "Enable the required protection.",
                                "CauseMetadata": {"Resource": "database.example"},
                            }
                        ],
                    }
                ]
            }
        )

        vulnerability, misconfiguration, second_misconfiguration = scan.findings
        self.assertEqual(vulnerability.severity, "critical")
        self.assertEqual(vulnerability.cvss, 8.8)
        self.assertEqual(vulnerability.cwe, ("CWE-79",))
        self.assertEqual(vulnerability.remediation, "Upgrade to 1.1")
        self.assertEqual(vulnerability.component, "example")
        self.assertEqual(vulnerability.installed_version, "1.0")
        self.assertEqual(vulnerability.fixed_version, "1.1")
        self.assertEqual(misconfiguration.severity, "medium")
        self.assertEqual(
            misconfiguration.remediation,
            "Enable the required protection.",
        )
        self.assertNotEqual(misconfiguration.fingerprint, second_misconfiguration.fingerprint)
        self.assertEqual(misconfiguration.component, "storage.example")
        self.assertNotIn("SENSITIVE-CANARY", repr(scan))

    def test_req_005_gitleaks_sarif_ignores_messages_and_secret_snippets(self):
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
                                        "id": "generic-api-key",
                                        "shortDescription": {"text": "Generic API key"},
                                    }
                                ],
                            }
                        },
                        "results": [
                            {
                                "ruleId": "generic-api-key",
                                "level": "error",
                                "message": {"text": "SENSITIVE-CANARY"},
                                "locations": [
                                    {
                                        "physicalLocation": {
                                            "artifactLocation": {"uri": "src/config.py"},
                                            "region": {"startLine": 4},
                                            "contextRegion": {
                                                "snippet": {"text": "SENSITIVE-CANARY"}
                                            },
                                        }
                                    }
                                ],
                                "partialFingerprints": {
                                    "gitleaks/v1": "SENSITIVE-CANARY"
                                },
                                "properties": {"secret": "SENSITIVE-CANARY"},
                            }
                        ],
                    }
                ],
            }
        )

        finding = scan.findings[0]
        self.assertEqual(finding.tool, "gitleaks")
        self.assertEqual(finding.severity, "high")
        self.assertEqual(finding.title, "Generic API key")
        self.assertEqual(finding.location, "src/config.py")
        self.assertTrue(finding.fingerprint.startswith("gitleaks:"))
        self.assertNotIn("SENSITIVE-CANARY", repr(scan))

    def test_req_006_failed_gitleaks_invocation_is_incomplete(self):
        scan = normalize_gitleaks_sarif(
            {
                "version": "2.1.0",
                "runs": [
                    {
                        "tool": {"driver": {"name": "gitleaks", "rules": []}},
                        "invocations": [{"executionSuccessful": False}],
                        "results": [],
                    }
                ],
            }
        )

        self.assertTrue(scan.incomplete_reasons)

    def test_req_005_fingerprint_collisions_do_not_merge_distinct_locations(self):
        first = NormalizedFinding(
            tool="gitleaks",
            rule_id="key",
            title="Key",
            severity="high",
            source_severity="error",
            fingerprint="gitleaks:shared-hash",
            location="first.env",
        )
        second = NormalizedFinding(
            tool="gitleaks",
            rule_id="key",
            title="Key",
            severity="high",
            source_severity="error",
            fingerprint="gitleaks:shared-hash",
            location="second.env",
        )

        combined = combine_findings((NormalizedScan("gitleaks", (first, second)),))

        self.assertEqual(len(combined), 2)

    def test_req_005_validates_cyclonedx_format(self):
        sbom = {
            "bomFormat": "CycloneDX",
            "specVersion": "1.6",
            "components": [{"name": "example", "version": "1.0"}],
        }

        self.assertIs(validate_cyclonedx(sbom), sbom)
        with self.assertRaisesRegex(ScanInputError, "bomFormat"):
            validate_cyclonedx({"bomFormat": "other", "specVersion": "1.6"})
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "sbom.json"
            path.write_text(json.dumps(sbom), encoding="utf-8")
            self.assertEqual(load_cyclonedx(path), sbom)

    def test_req_008_zap_normalization_omits_query_values_and_request_evidence(self):
        scan = normalize_zap_traditional_json(
            {
                "site": [
                    {
                        "@name": "https://staging.example.test/app?token=SENSITIVE-CANARY",
                        "alerts": [
                            {
                                "pluginid": "10021",
                                "riskcode": "3",
                                "alert": "SENSITIVE-CANARY",
                                "instances": [
                                    {
                                        "uri": "https://staging.example.test/?token=SENSITIVE-CANARY",
                                        "evidence": "SENSITIVE-CANARY",
                                        "requestHeader": "SENSITIVE-CANARY",
                                    }
                                ],
                            }
                        ],
                    }
                ]
            }
        )

        finding = scan.findings[0]
        self.assertEqual(finding.severity, "high")
        self.assertEqual(finding.location, "https://staging.example.test")
        self.assertNotIn("SENSITIVE-CANARY", repr(scan))

    def test_req_006_loads_only_explicit_manual_coverage_evidence(self):
        evidence = {
            "schema_version": 1,
            "controls": [
                {
                    "standard": "ASVS-v5-L2",
                    "control_id": "ASVS-CONTROL-EXAMPLE",
                    "status": "verified",
                    "evidence": ["docs/test/authentication-review.md"],
                    "reviewer": "security reviewer",
                    "rationale": "Manual review and test evidence were reviewed.",
                },
                {
                    "standard": "WSTG",
                    "control_id": "WSTG-CONTROL-EXAMPLE",
                    "status": "not_tested",
                    "evidence": [],
                    "reviewer": "",
                    "rationale": "",
                },
            ],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "coverage.json"
            path.write_text(json.dumps(evidence), encoding="utf-8")

            records = load_coverage_evidence(path)

        self.assertEqual(tuple(record.status for record in records), ("verified", "not_tested"))
        self.assertEqual(load_coverage_evidence(None), ())

    def test_req_006_rejects_unsubstantiated_verified_coverage(self):
        evidence = {
            "schema_version": 1,
            "controls": [
                {
                    "standard": "ASVS-v5-L2",
                    "control_id": "ASVS-CONTROL-EXAMPLE",
                    "status": "verified",
                    "evidence": [],
                    "reviewer": "reviewer",
                    "rationale": "A clean scanner result.",
                }
            ],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "coverage.json"
            path.write_text(json.dumps(evidence), encoding="utf-8")

            with self.assertRaisesRegex(ScanInputError, "requires evidence"):
                load_coverage_evidence(path)


if __name__ == "__main__":
    unittest.main()
