"""Safe OWASP ZAP invocation planning for explicitly configured targets."""

from __future__ import annotations

import hashlib
from urllib.parse import urlsplit

from security_adapters import (
    DastAuthorization,
    ScanContext,
    ScanInvocation,
    ScanPlan,
)
from security_profile import SUPPORTED_STACKS, SecurityProfile

ZAP_VERSION = "2.17.1"
ZAP_IMAGE = f"zaproxy/zap-stable:{ZAP_VERSION}"
ZAP_OUTPUT_NAME = "zap-dast.json"
_CONFIRMATION_PREFIX = "ACTIVE DAST "


class DastAuthorizationError(ValueError):
    """Raised when DAST scope or active-scan confirmation is invalid."""


def _validate_target(profile: SecurityProfile) -> str:
    if not profile.enabled:
        raise DastAuthorizationError("Security testing is disabled in the active profile")
    if profile.scanners.dast != "zap":
        raise DastAuthorizationError("The active profile does not select the ZAP adapter")
    if not profile.dast.enabled:
        raise DastAuthorizationError("DAST is disabled in the active profile")
    if profile.dast.environment != "non-production":
        raise DastAuthorizationError("ZAP is restricted to non-production targets")
    target = profile.dast.target
    if not isinstance(target, str) or not target or target != target.strip():
        raise DastAuthorizationError("An explicit DAST target is required")
    if any(ord(character) < 33 or ord(character) == 127 for character in target):
        raise DastAuthorizationError("The DAST target must not contain whitespace or controls")
    parsed = urlsplit(target)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise DastAuthorizationError("The DAST target must be an absolute HTTP(S) URL")
    if parsed.username is not None or parsed.password is not None:
        raise DastAuthorizationError("The DAST target must not contain credentials")
    if parsed.fragment:
        raise DastAuthorizationError("The DAST target must not contain a fragment")
    try:
        parsed.port
    except ValueError as exc:
        raise DastAuthorizationError("The DAST target contains an invalid port") from exc
    return target


def active_dast_confirmation(profile: SecurityProfile) -> str:
    """Return a target-bound phrase for a CLI to display beside the exact target."""
    if profile.dast.mode != "active":
        raise DastAuthorizationError("Active authorization is only used for active DAST")
    target = _validate_target(profile)
    target_digest = hashlib.sha256(target.encode("utf-8")).hexdigest()[:16].upper()
    return f"{_CONFIRMATION_PREFIX}{target_digest}"


def authorize_active_dast(
    profile: SecurityProfile,
    typed_confirmation: str,
) -> DastAuthorization:
    """Validate a typed CLI response and return a target-bound authorization."""
    expected = active_dast_confirmation(profile)
    if typed_confirmation != expected:
        raise DastAuthorizationError(
            "Active DAST confirmation did not match the configured target challenge"
        )
    target = _validate_target(profile)
    return DastAuthorization(
        target=target,
        confirmation_digest=hashlib.sha256(expected.encode("utf-8")).hexdigest(),
    )


class ZapAdapter:
    name = "zap"
    category = "dast"
    supported_stacks = SUPPORTED_STACKS
    coverage_limitations = {}

    def build_plan(self, context: ScanContext) -> ScanPlan:
        target = _validate_target(context.profile)
        if context.profile.dast.mode == "active":
            authorization = context.dast_authorization
            expected = active_dast_confirmation(context.profile)
            expected_digest = hashlib.sha256(expected.encode("utf-8")).hexdigest()
            if authorization is None or not authorization.consume_for(
                target,
                expected_digest,
            ):
                raise DastAuthorizationError(
                    "Active DAST requires valid, unused typed authorization "
                    "for the exact target"
                )
            script = "zap-full-scan.py"
        elif context.profile.dast.mode == "passive":
            script = "zap-baseline.py"
        else:
            raise DastAuthorizationError("Unsupported ZAP scan mode")

        mount_source = context.output_dir.resolve().as_posix()
        if "," in mount_source:
            raise ValueError("The ZAP output directory must not contain commas")
        output_file = context.output_dir / ZAP_OUTPUT_NAME
        invocation = ScanInvocation(
            argv=(
                "docker",
                "run",
                "--rm",
                "--mount",
                f"type=bind,source={mount_source},target=/zap/wrk",
                "--workdir",
                "/zap/wrk",
                ZAP_IMAGE,
                script,
                "-t",
                target,
                "-J",
                f"/zap/wrk/{ZAP_OUTPUT_NAME}",
                "-I",
            ),
            output_file=output_file,
            output_format="zap-traditional-json",
        )
        return ScanPlan(invocations=(invocation,))
