import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from subprocess import CompletedProcess

from security_adapters import ScanContext
from security_profile import load_profile
from security_gitleaks import GITLEAKS_VERSION, GitleaksAdapter, verify_gitleaks_version


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "security" / "security-profile.yml"


class SecurityGitleaksTest(unittest.TestCase):
    def _context(self, root, profile=None):
        profile = profile or replace(load_profile(DEFAULT_PROFILE), enabled=True)
        return ScanContext(
            project_root=root,
            output_dir=root / "artifacts",
            profile=profile,
            stacks=("python",),
        )

    def test_req_008_builds_redacted_worktree_and_history_scans(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plan = GitleaksAdapter().build_plan(self._context(root))

        self.assertEqual(len(plan.invocations), 2)
        self.assertEqual(
            tuple(invocation.argv[1] for invocation in plan.invocations),
            ("dir", "git"),
        )
        for invocation in plan.invocations:
            self.assertIn("--redact=100", invocation.argv)
            self.assertIn("--report-format", invocation.argv)
            self.assertIn("sarif", invocation.argv)
            self.assertIn("--no-banner", invocation.argv)
            self.assertIn("--exit-code", invocation.argv)
            self.assertEqual(invocation.argv[-1], str(root))
            self.assertEqual(invocation.output_format, "sarif")
        self.assertTrue(plan.invocations[0].output_file.name.endswith("working-tree.sarif"))
        self.assertTrue(plan.invocations[1].output_file.name.endswith("history.sarif"))

    def test_req_010_refuses_disabled_profile_before_version_check(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            context = self._context(Path(temp_dir), load_profile(DEFAULT_PROFILE))

            with self.assertRaisesRegex(ValueError, "disabled"):
                GitleaksAdapter().prepare(context)

    def test_req_006_verifies_the_pinned_gitleaks_cli_version(self):
        def runner(argv, **kwargs):
            return CompletedProcess(
                argv,
                0,
                stdout=f"gitleaks version {GITLEAKS_VERSION}\n",
                stderr="",
            )

        verify_gitleaks_version(runner=runner)

        def wrong_version(argv, **kwargs):
            return CompletedProcess(argv, 0, stdout="gitleaks version 0.0.0\n", stderr="")

        with self.assertRaisesRegex(RuntimeError, GITLEAKS_VERSION):
            verify_gitleaks_version(runner=wrong_version)


if __name__ == "__main__":
    unittest.main()
