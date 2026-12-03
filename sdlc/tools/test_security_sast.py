import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

from security_adapters import (
    ScanContext,
    StackDetection,
    select_profile_adapters,
)
from security_profile import load_profile
from security_sast import (
    SEMGREP_RULES_COMMIT,
    SEMGREP_VERSION,
    SemgrepAdapter,
    prepare_semgrep_rules,
    semgrep_rules_cache_path,
    verify_semgrep_version,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "security" / "security-profile.yml"


class SecuritySastTest(unittest.TestCase):
    def test_req_006_semgrep_invocation_targets_supported_languages_only(self):
        profile = replace(load_profile(DEFAULT_PROFILE), enabled=True)
        adapter = SemgrepAdapter()

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            context = ScanContext(
                project_root=root,
                output_dir=root / "artifacts",
                profile=profile,
                stacks=("python", "javascript", "typescript", "dotnet"),
            )
            invocation = adapter.build_invocation(context)
            plan = adapter.build_plan(context)

        self.assertEqual(invocation.output_format, "semgrep-json")
        self.assertIn(
            str(semgrep_rules_cache_path() / "python" / "lang" / "security"),
            invocation.argv,
        )
        self.assertIn(
            str(semgrep_rules_cache_path() / "javascript" / "lang" / "security"),
            invocation.argv,
        )
        self.assertIn(
            str(semgrep_rules_cache_path() / "javascript" / "jquery" / "security"),
            invocation.argv,
        )
        self.assertIn(
            str(semgrep_rules_cache_path() / "typescript" / "lang" / "security"),
            invocation.argv,
        )
        self.assertIn(
            str(semgrep_rules_cache_path() / "typescript" / "react" / "security"),
            invocation.argv,
        )
        self.assertNotIn("auto", invocation.argv)
        self.assertIn("*.py", invocation.argv)
        self.assertIn("*.js", invocation.argv)
        self.assertIn("*.jsx", invocation.argv)
        self.assertIn("*.ts", invocation.argv)
        self.assertIn("*.tsx", invocation.argv)
        self.assertNotIn("*.cs", invocation.argv)
        self.assertEqual(invocation.argv[-1], str(root))
        self.assertEqual(plan.invocations, (invocation,))
        self.assertEqual(plan.coverage_gaps, ())

    def test_req_003_reports_dotnet_coverage_gap_for_semgrep(self):
        profile = replace(load_profile(DEFAULT_PROFILE), enabled=True)
        detection = StackDetection(
            detected=("python", "dotnet"),
            selected=("python", "dotnet"),
            coverage_gaps=(),
        )

        selection, adapters = select_profile_adapters(
            [SemgrepAdapter()],
            profile,
            detection,
        )

        self.assertEqual(
            tuple(adapter.name for adapter in adapters),
            ("semgrep-ce",),
        )
        self.assertTrue(
            any(
                "modern .NET SAST is not fully covered" in gap
                for gap in selection.coverage_gaps
            )
        )

    def test_req_010_semgrep_refuses_disabled_profile(self):
        profile = load_profile(DEFAULT_PROFILE)
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            context = ScanContext(
                project_root=root,
                output_dir=root / "artifacts",
                profile=profile,
                stacks=("python",),
            )

            with self.assertRaisesRegex(ValueError, "disabled"):
                SemgrepAdapter().build_invocation(context)
            with patch("security_sast.verify_semgrep_version") as verify_version:
                with self.assertRaisesRegex(ValueError, "disabled"):
                    SemgrepAdapter().prepare(context)
                verify_version.assert_not_called()

    def test_req_006_semgrep_version_must_match_pinned_cli(self):
        def runner(argv, **kwargs):
            return CompletedProcess(argv, 0, stdout=f"{SEMGREP_VERSION}\n", stderr="")

        verify_semgrep_version(runner=runner)

        def wrong_version(argv, **kwargs):
            return CompletedProcess(argv, 0, stdout="0.0.0\n", stderr="")

        with self.assertRaisesRegex(RuntimeError, SEMGREP_VERSION):
            verify_semgrep_version(runner=wrong_version)

    def test_req_006_fetches_only_the_pinned_rules_commit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "rules"
            commands = []

            def runner(argv, **kwargs):
                commands.append(argv)
                if argv[:2] == ["git", "init"]:
                    Path(argv[-1]).mkdir()
                stdout = SEMGREP_RULES_COMMIT if "rev-parse" in argv else ""
                return CompletedProcess(argv, 0, stdout=stdout, stderr="")

            prepared = prepare_semgrep_rules(destination, runner=runner)

        fetch = next(command for command in commands if "fetch" in command)
        self.assertEqual(prepared, destination)
        self.assertEqual(fetch[-1], SEMGREP_RULES_COMMIT)
        self.assertEqual(commands[-1][-1], "HEAD")

    def test_req_006_rejects_a_rules_cache_at_another_commit(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            destination = Path(temp_dir) / "rules"
            destination.mkdir()

            def runner(argv, **kwargs):
                return CompletedProcess(argv, 0, stdout="different-commit\n", stderr="")

            with self.assertRaisesRegex(RuntimeError, SEMGREP_RULES_COMMIT):
                prepare_semgrep_rules(destination, runner=runner)


if __name__ == "__main__":
    unittest.main()
