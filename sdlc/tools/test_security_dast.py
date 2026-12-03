import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from security_adapters import ScanContext
from security_dast import (
    ZAP_IMAGE,
    DastAuthorizationError,
    ZapAdapter,
    active_dast_confirmation,
    authorize_active_dast,
)
from security_profile import load_profile


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "security" / "security-profile.yml"
TARGET = "https://staging.example.test/app"


def _profile(mode="passive", target=TARGET, environment="non-production"):
    profile = load_profile(DEFAULT_PROFILE)
    return replace(
        profile,
        enabled=True,
        dast=replace(
            profile.dast,
            enabled=True,
            mode=mode,
            environment=environment,
            target=target,
        ),
    )


def _context(root, profile, authorization=None):
    return ScanContext(
        project_root=root,
        output_dir=root / "reports",
        profile=profile,
        stacks=("python",),
        dast_authorization=authorization,
    )


class SecurityDastTest(unittest.TestCase):
    def test_req_004_passive_plan_uses_only_the_explicit_target(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            plan = ZapAdapter().build_plan(_context(root, _profile()))

        self.assertEqual(len(plan.invocations), 1)
        invocation = plan.invocations[0]
        self.assertEqual(invocation.argv[0:2], ("docker", "run"))
        self.assertIn(ZAP_IMAGE, invocation.argv)
        self.assertIn("zap-baseline.py", invocation.argv)
        self.assertIn("https://staging.example.test/app", invocation.argv)
        self.assertEqual(invocation.argv.count(TARGET), 1)
        self.assertIn("-I", invocation.argv)
        self.assertEqual(invocation.output_format, "zap-traditional-json")
        self.assertEqual(invocation.output_file, root / "reports" / "zap-dast.json")
        self.assertEqual(plan.coverage_gaps, ())

    def test_req_004_active_plan_requires_exact_target_confirmation(self):
        profile = _profile(mode="active")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            context = _context(root, profile)
            with self.assertRaisesRegex(DastAuthorizationError, "valid, unused"):
                ZapAdapter().build_plan(context)
            with self.assertRaisesRegex(DastAuthorizationError, "did not match"):
                authorize_active_dast(profile, "ACTIVE DAST WRONG")

            authorization = authorize_active_dast(
                profile,
                active_dast_confirmation(profile),
            )
            authorized_context = _context(root, profile, authorization)
            plan = ZapAdapter().build_plan(authorized_context)
            with self.assertRaisesRegex(DastAuthorizationError, "valid, unused"):
                ZapAdapter().build_plan(authorized_context)

        invocation = plan.invocations[0]
        self.assertIn("zap-full-scan.py", invocation.argv)
        self.assertIn(TARGET, invocation.argv)
        self.assertEqual(invocation.argv.count(TARGET), 1)

    def test_req_004_authorization_is_bound_to_the_exact_target(self):
        profile = _profile(mode="active")
        authorization = authorize_active_dast(
            profile,
            active_dast_confirmation(profile),
        )
        changed_target = "https://other-staging.example.test/app"
        changed_profile = _profile(mode="active", target=changed_target)

        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(DastAuthorizationError, "exact target"):
                ZapAdapter().build_plan(
                    _context(Path(temp_dir), changed_profile, authorization)
                )

    def test_req_004_refuses_disabled_or_production_scope(self):
        disabled = replace(_profile(), enabled=False)
        production = _profile(environment="production")
        credential_target = _profile(target="https://user:pass@staging.example.test")

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for profile in (disabled, production, credential_target):
                with self.subTest(profile=profile):
                    with self.assertRaises(DastAuthorizationError):
                        ZapAdapter().build_plan(_context(root, profile))

    def test_req_004_refuses_missing_or_malformed_targets(self):
        invalid_targets = (
            ("missing", None),
            ("empty", ""),
            ("relative", "staging.example.test/app"),
            ("unsupported scheme", "ftp://staging.example.test/app"),
            ("missing host", "https:///app"),
            ("invalid port", "https://staging.example.test:invalid/app"),
            ("fragment", "https://staging.example.test/app#details"),
            ("whitespace", "https://staging.example.test/app path"),
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            for name, target in invalid_targets:
                    with self.subTest(target=name):
                        profile = _profile(target=target)
                        with self.assertRaises(DastAuthorizationError):
                            ZapAdapter().build_plan(_context(root, profile))

    def test_req_004_refuses_unsafe_docker_mount_path(self):
        profile = _profile()
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            context = ScanContext(
                project_root=root,
                output_dir=root / "reports,private",
                profile=profile,
                stacks=("python",),
            )

            with self.assertRaisesRegex(ValueError, "must not contain commas"):
                ZapAdapter().build_plan(context)


if __name__ == "__main__":
    unittest.main()
