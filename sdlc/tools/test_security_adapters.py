from dataclasses import replace
import tempfile
import unittest
from pathlib import Path

from security_adapters import (
    ScanPlan,
    StackDetection,
    detect_project_stacks,
    resolve_profile_stacks,
    select_adapters,
    select_profile_adapters,
)
from security_profile import load_profile

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "security" / "security-profile.yml"


class FakeAdapter:
    def __init__(self, name, category, stacks, coverage_limitations=None):
        self.name = name
        self.category = category
        self.supported_stacks = frozenset(stacks)
        self.coverage_limitations = coverage_limitations or {}

    def build_plan(self, context):
        return ScanPlan(invocations=())


class SecurityAdaptersTest(unittest.TestCase):
    def test_req_003_detects_supported_stacks_in_nested_projects(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "api").mkdir()
            (root / "api" / "pyproject.toml").write_text("", encoding="utf-8")
            (root / "web-ts").mkdir()
            (root / "web-ts" / "package.json").write_text('{"dependencies":{"react":"*"}}', encoding="utf-8")
            (root / "web-ts" / "tsconfig.json").write_text("{}", encoding="utf-8")
            (root / "web-ts" / "app.tsx").write_text("", encoding="utf-8")
            (root / "web-js").mkdir()
            (root / "web-js" / "package.json").write_text('{"dependencies":{"jquery":"*"}}', encoding="utf-8")
            (root / "web-js" / "index.js").write_text("", encoding="utf-8")
            (root / "service").mkdir()
            (root / "service" / "service.csproj").write_text("", encoding="utf-8")

            result = detect_project_stacks(root)

        self.assertEqual(result.detected, ("python", "javascript", "typescript", "dotnet"))
        self.assertEqual(result.selected, result.detected)
        self.assertEqual(result.coverage_gaps, ())

    def test_req_003_ignores_generated_and_vendor_directories(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            vendor = root / "node_modules" / "example"
            vendor.mkdir(parents=True)
            (vendor / "package.json").write_text("{}", encoding="utf-8")

            result = detect_project_stacks(root)

        self.assertEqual(result.detected, ())
        self.assertEqual(result.selected, ())
        self.assertTrue(result.coverage_gaps)

    def test_req_002_selects_only_adapters_supporting_detected_stacks(self):
        python_adapter = FakeAdapter("python-sast", "sast", {"python"})
        javascript_adapter = FakeAdapter("js-sast", "sast", {"javascript", "typescript"})

        selected = select_adapters(
            [python_adapter, javascript_adapter],
            ["typescript"],
        )

        self.assertEqual(selected, (javascript_adapter,))

    def test_req_010_disabled_profile_selects_no_adapters(self):
        profile = load_profile(DEFAULT_PROFILE)
        adapters = [FakeAdapter("semgrep-ce", "sast", {"python"})]
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "pyproject.toml").write_text("", encoding="utf-8")
            detection = detect_project_stacks(root)
            selection, selected_adapters = select_profile_adapters(
                adapters,
                profile,
                detection,
            )

        self.assertFalse(selection.selected)
        self.assertFalse(selected_adapters)

    def test_req_002_uses_configured_adapters_and_skips_disabled_dast(self):
        profile = replace(load_profile(DEFAULT_PROFILE), enabled=True)
        detection = StackDetection(
            detected=("python",),
            selected=("python",),
            coverage_gaps=(),
        )
        adapters = [
            FakeAdapter("semgrep-ce", "sast", {"python"}),
            FakeAdapter("trivy", "sca_iac_container", {"python"}),
            FakeAdapter("gitleaks", "secrets", {"python"}),
            FakeAdapter("zap", "dast", {"python"}),
            FakeAdapter("other-sast", "sast", {"python"}),
        ]

        selection, selected = select_profile_adapters(adapters, profile, detection)

        self.assertEqual(
            tuple(adapter.name for adapter in selected),
            ("semgrep-ce", "trivy", "gitleaks"),
        )
        self.assertEqual(selection.coverage_gaps, ())

    def test_req_002_selects_dast_only_when_profile_enables_it(self):
        profile = load_profile(DEFAULT_PROFILE)
        profile = replace(
            profile,
            enabled=True,
            dast=replace(profile.dast, enabled=True, target="https://staging.example.test"),
        )
        detection = StackDetection(
            detected=("python",),
            selected=("python",),
            coverage_gaps=(),
        )
        adapters = [
            FakeAdapter("semgrep-ce", "sast", {"python"}),
            FakeAdapter("trivy", "sca_iac_container", {"python"}),
            FakeAdapter("gitleaks", "secrets", {"python"}),
            FakeAdapter("zap", "dast", {"python"}),
        ]

        _, selected = select_profile_adapters(adapters, profile, detection)

        self.assertIn("zap", tuple(adapter.name for adapter in selected))

    def test_req_002_reports_missing_configured_adapter(self):
        profile = replace(load_profile(DEFAULT_PROFILE), enabled=True)
        detection = StackDetection(
            detected=("python",),
            selected=("python",),
            coverage_gaps=(),
        )

        selection, selected = select_profile_adapters([], profile, detection)

        self.assertFalse(selected)
        self.assertEqual(len(selection.coverage_gaps), 3)

    def test_req_003_profile_limits_selected_stacks_and_reports_gaps(self):
        profile = replace(load_profile(DEFAULT_PROFILE), enabled=True, stacks=("typescript",))
        detection = StackDetection(
            detected=("javascript", "typescript"),
            selected=("javascript", "typescript"),
            coverage_gaps=(),
        )

        selection = resolve_profile_stacks(profile, detection)

        self.assertEqual(selection.selected, ("typescript",))
        self.assertIn("javascript", selection.coverage_gaps[0])


    def test_req_002_rejects_unknown_stacks_and_empty_selection(self):
        adapter = FakeAdapter("python-sast", "sast", {"python"})

        with self.assertRaisesRegex(ValueError, "Unsupported project stack"):
            select_adapters([adapter], ["ruby"])
        self.assertEqual(select_adapters([adapter], []), ())

    def test_req_003_rejects_nonexistent_project_root(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing = Path(temp_dir) / "missing"

            with self.assertRaises(NotADirectoryError):
                detect_project_stacks(missing)


if __name__ == "__main__":
    unittest.main()
