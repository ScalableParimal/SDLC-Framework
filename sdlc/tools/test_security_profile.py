import tempfile
import unittest
from pathlib import Path

from security_profile import ProfileError, load_profile, validate_profile


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROFILE = ROOT / "security" / "security-profile.yml"


class SecurityProfileTest(unittest.TestCase):
    def test_req_010_default_profile_is_disabled_and_advisory(self):
        profile = load_profile(DEFAULT_PROFILE)

        self.assertFalse(profile.enabled)
        self.assertEqual(profile.mode, "advisory")
        self.assertFalse(profile.dast.enabled)
        self.assertIsNone(profile.dast.target)

    def test_req_001_loads_configured_stacks_and_scanners(self):
        data = {
            "security": {
                "enabled": True,
                "mode": "advisory",
                "stacks": ["python", "typescript"],
                "scanners": {
                    "sast": "semgrep-ce",
                    "sca_iac_container": "trivy",
                    "secrets": "gitleaks",
                    "dast": "zap",
                },
                "dast": {
                    "enabled": False,
                    "mode": "passive",
                    "environment": "non-production",
                    "target": None,
                },
            }
        }

        profile = validate_profile(data)

        self.assertTrue(profile.enabled)
        self.assertEqual(profile.stacks, ("python", "typescript"))
        self.assertEqual(profile.scanners.sast, "semgrep-ce")

    def test_req_010_rejects_unsupported_policy_mode(self):
        data = load_profile(DEFAULT_PROFILE)
        invalid = {
            "security": {
                "enabled": data.enabled,
                "mode": "automatic",
                "stacks": data.stacks,
                "scanners": {
                    "sast": data.scanners.sast,
                    "sca_iac_container": data.scanners.sca_iac_container,
                    "secrets": data.scanners.secrets,
                    "dast": data.scanners.dast,
                },
                "dast": {
                    "enabled": data.dast.enabled,
                    "mode": data.dast.mode,
                    "environment": data.dast.environment,
                    "target": data.dast.target,
                },
            }
        }

        with self.assertRaisesRegex(ProfileError, "security.mode"):
            validate_profile(invalid)

    def test_req_010_accepts_explicit_enforcement_mode(self):
        data = {
            "security": {
                "enabled": True,
                "mode": "enforcement",
                "stacks": "auto",
                "scanners": {
                    "sast": "semgrep-ce",
                    "sca_iac_container": "trivy",
                    "secrets": "gitleaks",
                    "dast": "zap",
                },
                "dast": {
                    "enabled": False,
                    "mode": "passive",
                    "environment": "non-production",
                    "target": None,
                },
            }
        }

        self.assertEqual(validate_profile(data).mode, "enforcement")

    def test_req_004_requires_enabled_nonproduction_dast_target(self):
        data = {
            "security": {
                "enabled": True,
                "mode": "advisory",
                "stacks": "auto",
                "scanners": {
                    "sast": "semgrep-ce",
                    "sca_iac_container": "trivy",
                    "secrets": "gitleaks",
                    "dast": "zap",
                },
                "dast": {
                    "enabled": True,
                    "mode": "passive",
                    "environment": "non-production",
                    "target": None,
                },
            }
        }

        with self.assertRaisesRegex(ProfileError, "target is required"):
            validate_profile(data)

    def test_req_010_rejects_unknown_profile_fields(self):
        with self.assertRaisesRegex(ProfileError, "unknown key"):
            validate_profile({"security": {}, "unexpected": True})

    def test_invalid_yaml_is_reported(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "security-profile.yml"
            path.write_text("security: [unterminated\n", encoding="utf-8")

            with self.assertRaisesRegex(ProfileError, "Invalid YAML"):
                load_profile(path)

    def test_duplicate_yaml_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "security-profile.yml"
            path.write_text(
                "security:\n  enabled: false\n  enabled: true\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ProfileError, "Invalid YAML"):
                load_profile(path)


if __name__ == "__main__":
    unittest.main()
