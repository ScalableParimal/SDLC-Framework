import json
import unittest
from pathlib import Path

from jsonschema.validators import validator_for
from referencing import Registry, Resource

from security_findings import (
    NormalizedFinding,
    NormalizedScan,
    normalize_gitleaks_sarif,
    normalize_semgrep_json,
    normalize_trivy_json,
    normalize_zap_traditional_json,
    validate_cyclonedx,
)
from security_reporting import (
    ReportMetadata,
    build_markdown_report,
    build_sarif,
)


ROOT = Path(__file__).resolve().parents[2]
FIXTURES_PATH = ROOT / "security" / "fixtures" / "scanner-outputs.json"
SCHEMAS_PATH = ROOT / "security" / "schemas"
CANARY = "SENSITIVE-CANARY"


def _read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _validator(schema_name):
    schema = _read_json(SCHEMAS_PATH / schema_name)
    validator_type = validator_for(schema)
    validator_type.check_schema(schema)

    registry = Registry()
    for path in SCHEMAS_PATH.glob("*.json"):
        local_schema = _read_json(path)
        schema_id = local_schema.get("$id", local_schema.get("id"))
        if schema_id:
            registry = registry.with_resource(
                schema_id,
                Resource.from_contents(local_schema),
            )
    return validator_type(schema, registry=registry)


class SecuritySchemaTest(unittest.TestCase):
    def test_req_002_scanner_fixtures_normalize_without_sensitive_source_fields(self):
        fixtures = _read_json(FIXTURES_PATH)
        scans = (
            normalize_semgrep_json(fixtures["semgrep"]),
            normalize_trivy_json(fixtures["trivy"]),
            normalize_gitleaks_sarif(fixtures["gitleaks"]),
            normalize_zap_traditional_json(fixtures["zap"]),
        )

        self.assertEqual(
            tuple(scan.tool for scan in scans),
            ("semgrep", "trivy", "gitleaks", "zap"),
        )
        self.assertTrue(all(scan.findings for scan in scans))
        for scan in scans:
            with self.subTest(tool=scan.tool):
                self.assertNotIn(CANARY, repr(scan))

        metadata = ReportMetadata(
            run_id="run-scanner-fixtures",
            commit="b" * 40,
            started_at="2026-12-03T10:00:00Z",
            completed_at="2026-12-03T10:01:00Z",
            scope=("python",),
            tool_versions={
                "semgrep": "1.188.0",
                "trivy": "0.76.2",
                "gitleaks": "8.30.1",
                "zap": "2.17.1",
            },
        )
        sarif = build_sarif(scans, metadata)
        _validator("sarif-schema-2.1.0.json").validate(sarif)
        reports = json.dumps(sarif) + build_markdown_report(
            scans,
            metadata,
        )
        self.assertNotIn(CANARY, reports)

    def test_req_005_cyclonedx_fixture_conforms_to_pinned_schema(self):
        bom = _read_json(FIXTURES_PATH)["cyclonedx"]

        self.assertIs(validate_cyclonedx(bom), bom)
        _validator("bom-1.6.schema.json").validate(bom)

    def test_req_005_generated_sarif_conforms_to_pinned_schema(self):
        finding = NormalizedFinding(
            tool="semgrep",
            rule_id="python.lang.security.audit.eval-detected",
            title="Unsafe evaluation",
            severity="high",
            source_severity="ERROR",
            fingerprint="semgrep:" + "a" * 64,
            location="src/app.py",
            line=8,
            cwe=("CWE-95",),
            remediation="Avoid evaluating untrusted input.",
        )
        metadata = ReportMetadata(
            run_id="run-schema-fixture",
            commit="a" * 40,
            started_at="2026-12-03T10:00:00Z",
            completed_at="2026-12-03T10:01:00Z",
            scope=("python",),
            tool_versions={"semgrep": "1.188.0"},
        )
        report = build_sarif(
            (NormalizedScan("semgrep", (finding,)),),
            metadata,
        )

        _validator("sarif-schema-2.1.0.json").validate(report)
        self.assertNotIn(CANARY, json.dumps(report))


if __name__ == "__main__":
    unittest.main()
