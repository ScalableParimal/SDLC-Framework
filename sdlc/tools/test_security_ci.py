import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import yaml

from security_adapters import ScanInvocation, ScanPlan
from security_ci import preflight_profile, run_security_scan
from security_dast import ZapAdapter
from security_profile import DastProfile, ScannerProfile, SecurityProfile


ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "security-scan.yml"
FIXTURES_PATH = ROOT / "security" / "fixtures" / "scanner-outputs.json"


def enabled_profile(dast_enabled=False, dast_mode="passive", dast_scanner="fake-dast"):
    return SecurityProfile(
        enabled=True,
        mode="advisory",
        stacks=("python",),
        scanners=ScannerProfile(
            sast="fake-sast",
            sca_iac_container="fake-sca",
            secrets="fake-secrets",
            dast=dast_scanner,
        ),
        dast=DastProfile(
            enabled=dast_enabled,
            mode=dast_mode,
            environment="non-production",
            target="https://staging.example.test" if dast_enabled else None,
        ),
    )


class FakeAdapter:
    supported_stacks = frozenset({"python"})
    coverage_limitations = {}

    def __init__(self, name, category, outputs):
        self.name = name
        self.category = category
        self.outputs = outputs
        self.prepared = False

    def prepare(self, context):
        self.prepared = True

    def build_plan(self, context):
        return ScanPlan(
            invocations=tuple(
                ScanInvocation(
                    argv=("fake-scanner", "--output", str(context.output_dir / name)),
                    output_file=context.output_dir / name,
                    output_format=output_format,
                )
                for name, output_format in self.outputs
            )
        )


class FakeCommandRunner:
    def __init__(self, fixtures=None):
        self.commands = []
        self.fixtures = fixtures

    def __call__(self, argv, **kwargs):
        self.commands.append(tuple(argv))
        if argv[:3] == ["git", "rev-parse", "HEAD"]:
            return SimpleNamespace(returncode=0, stdout="a" * 40 + "\n", stderr="")
        if argv[0] == "docker":
            mount = argv[argv.index("--mount") + 1]
            source = next(part.split("=", 1)[1] for part in mount.split(",") if part.startswith("source="))
            output_path = Path(source) / "zap-dast.json"
        else:
            output_path = Path(argv[argv.index("--output") + 1])
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if self.fixtures is not None:
            fixture_names = {
                "semgrep.json": "semgrep",
                "trivy.json": "trivy",
                "filesystem.cdx.json": "cyclonedx",
                "gitleaks.sarif": "gitleaks",
                "zap-dast.json": "zap",
            }
            fixture_name = fixture_names.get(output_path.name)
            if fixture_name is None:
                raise AssertionError(f"Unexpected fixture output: {output_path.name}")
            data = self.fixtures[fixture_name]
        elif output_path.name == "semgrep.json":
            data = {"results": [], "errors": []}
        elif output_path.name == "trivy.json":
            data = {"Results": []}
        elif output_path.name == "filesystem.cdx.json":
            data = {
                "bomFormat": "CycloneDX",
                "specVersion": "1.5",
                "components": [],
            }
        elif output_path.name == "zap-dast.json":
            data = {
                "site": [
                    {
                        "@name": "https://staging.example.test/app?token=SENSITIVE_OUTPUT",
                        "alerts": [
                            {
                                "pluginid": "10021",
                                "riskcode": "3",
                                "alert": "SENSITIVE_OUTPUT",
                                "instances": [
                                    {
                                        "uri": "https://staging.example.test/?token=SENSITIVE_OUTPUT",
                                        "evidence": "SENSITIVE_OUTPUT",
                                    }
                                ],
                            }
                        ],
                    }
                ]
            }
        else:
            data = {
                "version": "2.1.0",
                "runs": [
                    {
                        "tool": {"driver": {"name": "Gitleaks", "rules": []}},
                        "results": [],
                        "invocations": [],
                    }
                ],
            }
        output_path.write_text(json.dumps(data), encoding="utf-8")
        return SimpleNamespace(
            returncode=0,
            stdout="scanner stdout contains SENSITIVE_OUTPUT",
            stderr="scanner stderr contains SENSITIVE_OUTPUT",
        )


def fake_adapters(dast=False):
    adapters = [
        FakeAdapter("fake-sast", "sast", [("semgrep.json", "semgrep-json")]),
        FakeAdapter(
            "fake-sca",
            "sca_iac_container",
            [
                ("trivy.json", "trivy-json"),
                ("filesystem.cdx.json", "cyclonedx-json"),
            ],
        ),
        FakeAdapter("fake-secrets", "secrets", [("gitleaks.sarif", "sarif")]),
    ]
    if dast:
        adapters.append(ZapAdapter())
    return adapters


class SecurityCiTest(unittest.TestCase):
    def test_req_010_preflight_is_disabled_until_profile_is_enabled(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "github-output"
            enabled = preflight_profile(
                SecurityProfile(
                    enabled=False,
                    mode="advisory",
                    stacks="auto",
                    scanners=ScannerProfile("semgrep-ce", "trivy", "gitleaks", "zap"),
                    dast=DastProfile(False, "passive", "non-production", None),
                ),
                output,
            )
            self.assertFalse(enabled)
            self.assertEqual(output.read_text(encoding="utf-8"), "enabled=false\n")

    def test_req_001_runner_requires_opt_in_and_profile_enablement(self):
        runner = FakeCommandRunner()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "pyproject.toml").write_text("", encoding="utf-8")
            output = root / "security-output"

            skipped = run_security_scan(
                enabled_profile(),
                root,
                output,
                opt_in=False,
                command_runner=runner,
                adapters=fake_adapters(),
            )
            disabled = run_security_scan(
                SecurityProfile(
                    enabled=False,
                    mode="advisory",
                    stacks="auto",
                    scanners=ScannerProfile("fake-sast", "fake-sca", "fake-secrets", "fake-dast"),
                    dast=DastProfile(False, "passive", "non-production", None),
                ),
                root,
                output,
                opt_in=True,
                command_runner=runner,
                adapters=fake_adapters(),
            )

        self.assertEqual(skipped.status, "not_run")
        self.assertEqual(disabled.status, "disabled")
        self.assertFalse(any(command[0] == "fake-scanner" for command in runner.commands))

    def test_req_005_runner_retains_only_normalized_reports_and_validated_sbom(self):
        runner = FakeCommandRunner()
        adapters = fake_adapters()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "pyproject.toml").write_text("", encoding="utf-8")
            summary = root / "step-summary.md"
            outcome = run_security_scan(
                enabled_profile(),
                root,
                root / "security-output",
                opt_in=True,
                command_runner=runner,
                adapters=adapters,
                summary_path=summary,
            )
            artifacts = sorted(path.name for path in (root / "security-output").iterdir())
            report_text = (root / "security-output" / "report.md").read_text(encoding="utf-8")
            sarif_text = (root / "security-output" / "report.sarif").read_text(encoding="utf-8")
            summary_text = summary.read_text(encoding="utf-8")

        self.assertEqual(outcome.status, "complete")
        self.assertEqual(outcome.exit_code, 0)
        self.assertEqual(
            artifacts,
            ["filesystem.cdx.json", "report.md", "report.sarif"],
        )
        self.assertNotIn("SENSITIVE_OUTPUT", report_text)
        self.assertNotIn("SENSITIVE_OUTPUT", sarif_text)
        self.assertNotIn("SENSITIVE_OUTPUT", summary_text)
        self.assertIn("findings: 0", summary_text.lower())
        self.assertTrue(all(adapter.prepared for adapter in adapters))

    def test_req_004_ci_runs_passive_dast_only_for_explicit_target_and_redacts_evidence(self):
        runner = FakeCommandRunner()
        profile = enabled_profile(
            dast_enabled=True,
            dast_mode="passive",
            dast_scanner="zap",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "pyproject.toml").write_text("", encoding="utf-8")
            outcome = run_security_scan(
                profile,
                root,
                root / "security-output",
                opt_in=True,
                command_runner=runner,
                adapters=fake_adapters(dast=True),
            )
            artifacts = sorted(
                path.name for path in (root / "security-output").iterdir()
            )
            report_sarif = json.loads(
                (root / "security-output" / "report.sarif").read_text(encoding="utf-8")
            )
            report_markdown = (root / "security-output" / "report.md").read_text(encoding="utf-8")

        dast_command = next(command for command in runner.commands if command[0] == "docker")
        self.assertEqual(dast_command[dast_command.index("-t") + 1], profile.dast.target)
        self.assertIn("zap-baseline.py", dast_command)
        self.assertEqual(outcome.status, "findings")
        self.assertEqual(outcome.finding_count, 1)
        self.assertEqual(
            artifacts,
            ["filesystem.cdx.json", "report.md", "report.sarif"],
        )
        self.assertNotIn("SENSITIVE_OUTPUT", report_markdown)
        self.assertNotIn("SENSITIVE_OUTPUT", json.dumps(report_sarif))
        self.assertIn("https://staging.example.test", report_markdown)

    def test_req_004_ci_never_runs_active_dast_without_typed_authorization(self):
        runner = FakeCommandRunner()
        profile = enabled_profile(
            dast_enabled=True,
            dast_mode="active",
            dast_scanner="zap",
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "pyproject.toml").write_text("", encoding="utf-8")
            outcome = run_security_scan(
                profile,
                root,
                root / "security-output",
                opt_in=True,
                command_runner=runner,
                adapters=[*fake_adapters(), ZapAdapter()],
            )

        self.assertFalse(any(command[0] == "docker" for command in runner.commands))
        self.assertEqual(outcome.status, "incomplete")

    def test_req_004_ci_does_not_run_dast_for_invalid_scope(self):
        valid_profile = enabled_profile(
            dast_enabled=True,
            dast_mode="passive",
            dast_scanner="zap",
        )
        invalid_profiles = (
            ("missing target", replace(valid_profile, dast=replace(valid_profile.dast, target=None))),
            (
                "production environment",
                replace(
                    valid_profile,
                    dast=replace(valid_profile.dast, environment="production"),
                ),
            ),
        )

        for name, profile in invalid_profiles:
            with self.subTest(scope=name), tempfile.TemporaryDirectory() as temp_dir:
                runner = FakeCommandRunner()
                root = Path(temp_dir)
                (root / "pyproject.toml").write_text("", encoding="utf-8")
                outcome = run_security_scan(
                    profile,
                    root,
                    root / "security-output",
                    opt_in=True,
                    command_runner=runner,
                    adapters=fake_adapters(dast=True),
                )

                self.assertFalse(any(command[0] == "docker" for command in runner.commands))
                self.assertEqual(outcome.status, "incomplete")

    def test_req_001_req_009_req_010_fixture_run_is_advisory_and_redacted(self):
        fixtures = json.loads(FIXTURES_PATH.read_text(encoding="utf-8"))
        runner = FakeCommandRunner(fixtures=fixtures)
        profile = enabled_profile(
            dast_enabled=True,
            dast_mode="passive",
            dast_scanner="zap",
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "pyproject.toml").write_text("", encoding="utf-8")
            summary = root / "step-summary.md"
            output = root / "security-output"
            outcome = run_security_scan(
                profile,
                root,
                output,
                opt_in=True,
                command_runner=runner,
                adapters=fake_adapters(dast=True),
                summary_path=summary,
            )
            artifacts = sorted(path.name for path in output.iterdir())
            report_sarif_text = (output / "report.sarif").read_text(encoding="utf-8")
            report_markdown = (output / "report.md").read_text(encoding="utf-8")
            sbom_text = (output / "filesystem.cdx.json").read_text(encoding="utf-8")
            summary_text = summary.read_text(encoding="utf-8")

        report_sarif = json.loads(report_sarif_text)
        run = report_sarif["runs"][0]
        dast_command = next(command for command in runner.commands if command[0] == "docker")

        self.assertEqual(outcome.status, "findings")
        self.assertEqual(outcome.exit_code, 0)
        self.assertEqual(outcome.finding_count, 5)
        self.assertEqual(run["properties"]["scanStatus"], "findings")
        self.assertEqual(
            artifacts,
            ["filesystem.cdx.json", "report.md", "report.sarif"],
        )
        self.assertIn("zap-baseline.py", dast_command)
        self.assertEqual(dast_command[dast_command.index("-t") + 1], profile.dast.target)
        self.assertIn("not proof that the project is secure", report_markdown)
        for output_text in (
            report_sarif_text,
            report_markdown,
            sbom_text,
            summary_text,
        ):
            self.assertNotIn("SENSITIVE-CANARY", output_text)

    def test_req_010_workflow_is_manual_opt_in_and_uploads_only_safe_artifacts(self):
        workflow = yaml.load(WORKFLOW_PATH.read_text(encoding="utf-8"), Loader=yaml.BaseLoader)
        triggers = workflow["on"]
        self.assertEqual(set(triggers), {"workflow_dispatch"})
        self.assertEqual(
            triggers["workflow_dispatch"]["inputs"]["run_security"]["default"],
            "false",
        )
        self.assertEqual(workflow["permissions"]["contents"], "read")
        self.assertIn("${{ inputs.run_security }}", workflow["jobs"]["security"]["if"])

        for step_name in ("Install pinned scanners", "Run security checks"):
            step = next(
                item
                for item in workflow["jobs"]["security"]["steps"]
                if item.get("name") == step_name
            )
            self.assertEqual(step["if"], "steps.profile.outputs.enabled == 'true'")

        upload = next(
            step
            for step in workflow["jobs"]["security"]["steps"]
            if step.get("uses", "").startswith("actions/upload-artifact@")
        )
        self.assertEqual(
            upload["if"],
            "always() && steps.profile.outputs.enabled == 'true'",
        )
        paths = upload["with"]["path"]
        self.assertIn("report.sarif", paths)
        self.assertIn("report.md", paths)
        self.assertIn("*.cdx.json", paths)
        self.assertNotIn("raw", paths.lower())
        self.assertNotIn("retention-days", upload["with"])
        self.assertNotIn("upload-sarif", str(workflow).lower())
