import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from subprocess import CompletedProcess

from security_adapters import ScanContext
from security_profile import load_profile
from security_trivy import TRIVY_VERSION, TrivyAdapter, verify_trivy_version


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "security" / "security-profile.yml"


class SecurityTrivyTest(unittest.TestCase):
    def _context(self, root, images=()):
        profile = replace(load_profile(DEFAULT_PROFILE), enabled=True)
        return ScanContext(
            project_root=root,
            output_dir=root / "artifacts",
            profile=profile,
            stacks=("python",),
            container_images=images,
        )

    def test_req_002_builds_filesystem_findings_and_cyclonedx_invocations(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plan = TrivyAdapter().build_plan(self._context(root))

        self.assertEqual(len(plan.invocations), 2)
        filesystem, sbom = plan.invocations
        self.assertIn("vuln,misconfig", filesystem.argv)
        self.assertNotIn("secret", filesystem.argv)
        self.assertEqual(filesystem.output_format, "trivy-json")
        self.assertIn("cyclonedx", sbom.argv)
        self.assertEqual(sbom.output_format, "cyclonedx-json")
        self.assertTrue(any("image scans were not run" in gap for gap in plan.coverage_gaps))

    def test_req_002_scans_only_explicit_image_targets(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plan = TrivyAdapter().build_plan(
                self._context(root, ("registry.example/app:1.2.3",))
            )

        image_invocations = plan.invocations[2:]
        self.assertEqual(len(image_invocations), 2)
        self.assertEqual(image_invocations[0].argv[-1], "registry.example/app:1.2.3")
        self.assertIn("--", image_invocations[0].argv)
        self.assertEqual(
            tuple(invocation.output_format for invocation in image_invocations),
            ("trivy-json", "cyclonedx-json"),
        )
        self.assertEqual(plan.coverage_gaps, ())

    def test_req_002_rejects_unsafe_or_duplicate_image_references(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for images in (("-unexpected-option",), ("registry/app tag",), ("app:1", "app:1")):
                with self.subTest(images=images):
                    with self.assertRaises(ValueError):
                        TrivyAdapter().build_plan(self._context(root, images))

    def test_req_010_refuses_disabled_profile_before_version_check(self):
        profile = load_profile(DEFAULT_PROFILE)
        context = ScanContext(
            project_root=ROOT,
            output_dir=ROOT / "artifacts",
            profile=profile,
            stacks=("python",),
        )

        with self.assertRaisesRegex(ValueError, "disabled"):
            TrivyAdapter().prepare(context)

    def test_req_006_verifies_the_pinned_trivy_cli_version(self):
        def runner(argv, **kwargs):
            return CompletedProcess(
                argv,
                0,
                stdout=f"Version: {TRIVY_VERSION}\n",
                stderr="",
            )

        verify_trivy_version(runner=runner)

        def wrong_version(argv, **kwargs):
            return CompletedProcess(argv, 0, stdout="Version: 0.0.0\n", stderr="")

        with self.assertRaisesRegex(RuntimeError, TRIVY_VERSION):
            verify_trivy_version(runner=wrong_version)


if __name__ == "__main__":
    unittest.main()
