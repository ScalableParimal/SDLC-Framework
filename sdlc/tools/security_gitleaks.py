"""Gitleaks adapter with full redaction for source and Git-history scans."""

import re
import subprocess
from pathlib import Path
from typing import Callable

from security_adapters import ScanContext, ScanInvocation, ScanPlan

GITLEAKS_VERSION = "8.30.1"
CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


def verify_gitleaks_version(
    runner: CommandRunner = subprocess.run,
    executable: str = "gitleaks",
) -> None:
    result = runner(
        [executable, "--version"],
        check=True,
        capture_output=True,
        text=True,
    )
    match = re.search(r"\bv?(\d+\.\d+\.\d+)\b", result.stdout)
    if not match or match.group(1) != GITLEAKS_VERSION:
        found = match.group(1) if match else result.stdout.strip()
        raise RuntimeError(
            f"Gitleaks {GITLEAKS_VERSION} is required; found {found}"
        )


class GitleaksAdapter:
    name = "gitleaks"
    category = "secrets"
    supported_stacks = frozenset({"python", "javascript", "typescript", "dotnet"})
    coverage_limitations = {}

    def prepare(self, context: ScanContext) -> None:
        self._validate_profile(context)
        verify_gitleaks_version()

    def build_plan(self, context: ScanContext) -> ScanPlan:
        self._validate_profile(context)
        invocations = []
        for scan_mode, output_name in (
            ("dir", "gitleaks-working-tree.sarif"),
            ("git", "gitleaks-history.sarif"),
        ):
            output_file = context.output_dir / output_name
            invocations.append(
                ScanInvocation(
                    argv=(
                        "gitleaks",
                        scan_mode,
                        "--report-format",
                        "sarif",
                        "--report-path",
                        str(output_file),
                        "--redact=100",
                        "--exit-code",
                        "0",
                        "--no-banner",
                        "--no-color",
                        "--log-level",
                        "error",
                        "--",
                        str(context.project_root),
                    ),
                    output_file=output_file,
                    output_format="sarif",
                )
            )
        return ScanPlan(invocations=tuple(invocations))

    def _validate_profile(self, context: ScanContext) -> None:
        if not context.profile.enabled:
            raise ValueError("Security testing is disabled in the active profile")
        if context.profile.scanners.secrets != self.name:
            raise ValueError("The active profile does not select the Gitleaks adapter")
