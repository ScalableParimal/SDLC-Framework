"""SAST scanner adapters and their explicit coverage boundaries."""

import subprocess
import tempfile
from pathlib import Path
from typing import Callable

from security_adapters import ScanContext, ScanInvocation, ScanPlan

SEMGREP_VERSION = "1.188.0"
SEMGREP_RULES_REPOSITORY = "https://github.com/semgrep/semgrep-rules.git"
SEMGREP_RULES_COMMIT = "a5ad1714f00c9f7fde980cab0ea1d6dc6d414fd2"
SEMGREP_RULE_PATHS = {
    "python": ("python/lang/security",),
    "javascript": (
        "javascript/lang/security",
        "javascript/jquery/security",
    ),
    "typescript": (
        "typescript/lang/security",
        "typescript/react/security",
    ),
}
SEMGREP_INCLUDE_PATTERNS = {
    "python": ("*.py",),
    "javascript": ("*.js", "*.jsx", "*.cjs", "*.mjs"),
    "typescript": ("*.ts", "*.tsx"),
}
CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


def verify_semgrep_version(
    runner: CommandRunner = subprocess.run,
    executable: str = "semgrep",
) -> None:
    result = runner(
        [executable, "--version"],
        check=True,
        capture_output=True,
        text=True,
    )
    version_output = result.stdout.strip()
    reported_version = version_output.split(maxsplit=1)[0] if version_output else ""
    if reported_version != SEMGREP_VERSION:
        raise RuntimeError(
            f"Semgrep {SEMGREP_VERSION} is required; found {reported_version}"
        )


def semgrep_rules_cache_path() -> Path:
        return (
            Path(tempfile.gettempdir())
            / "agentic-sdlc-framework"
            / "semgrep-rules"
            / SEMGREP_RULES_COMMIT
        )


def prepare_semgrep_rules(
    destination: Path,
    runner: CommandRunner = subprocess.run,
) -> Path:
    if destination.is_symlink():
        raise ValueError(f"Semgrep rules cache must not be a symlink: {destination}")
    if destination.exists():
        result = runner(
            ["git", "-C", str(destination), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
        if result.stdout.strip() != SEMGREP_RULES_COMMIT:
            raise RuntimeError(
                f"Semgrep rules cache is not at pinned commit {SEMGREP_RULES_COMMIT}"
            )
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=".semgrep-rules-",
        dir=destination.parent,
    ) as temporary_directory:
        checkout = Path(temporary_directory) / "checkout"
        commands = (
            ["git", "init", "--quiet", str(checkout)],
            ["git", "-C", str(checkout), "remote", "add", "origin", SEMGREP_RULES_REPOSITORY],
            [
                "git",
                "-C",
                str(checkout),
                "fetch",
                "--quiet",
                "--depth",
                "1",
                "--filter=blob:none",
                "origin",
                SEMGREP_RULES_COMMIT,
            ],
            ["git", "-C", str(checkout), "sparse-checkout", "init", "--cone"],
            [
                "git",
                "-C",
                str(checkout),
                "sparse-checkout",
                "set",
                "python/lang/security",
                "javascript/lang/security",
                "javascript/jquery/security",
                "typescript/lang/security",
                "typescript/react/security",
            ],
            [
                "git",
                "-C",
                str(checkout),
                "checkout",
                "--quiet",
                "--detach",
                SEMGREP_RULES_COMMIT,
            ],
        )
        for command in commands:
            runner(command, check=True, capture_output=True, text=True)

        result = runner(
            ["git", "-C", str(checkout), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
        if result.stdout.strip() != SEMGREP_RULES_COMMIT:
            raise RuntimeError(
                f"Fetched Semgrep rules do not match pinned commit {SEMGREP_RULES_COMMIT}"
            )
        checkout.rename(destination)
    return destination


class SemgrepAdapter:
    name = "semgrep-ce"
    category = "sast"
    supported_stacks = frozenset({"python", "javascript", "typescript"})
    coverage_limitations = {
        "dotnet": (
            "Semgrep CE's community C# analysis is limited; modern .NET SAST "
            "is not fully covered by this adapter."
        )
    }

    def prepare(self, context: ScanContext) -> Path:
        if not context.profile.enabled:
            raise ValueError("Security testing is disabled in the active profile")
        if context.profile.scanners.sast != self.name:
            raise ValueError("The active profile does not select the Semgrep CE adapter")
        if not set(context.stacks) & self.supported_stacks:
            raise ValueError("Semgrep CE has no supported stack in this scan context")
        verify_semgrep_version()
        return prepare_semgrep_rules(semgrep_rules_cache_path())

    def build_invocation(self, context: ScanContext) -> ScanInvocation:
        if not context.profile.enabled:
            raise ValueError("Security testing is disabled in the active profile")
        if context.profile.scanners.sast != self.name:
            raise ValueError("The active profile does not select the Semgrep CE adapter")

        selected_stacks = set(context.stacks)
        supported = selected_stacks & self.supported_stacks
        if not supported:
            raise ValueError("Semgrep CE has no supported stack in this scan context")

        output_file = context.output_dir / "semgrep.json"
        rules_root = semgrep_rules_cache_path()
        argv = [
            "semgrep",
            "scan",
        ]
        for stack, rule_paths in SEMGREP_RULE_PATHS.items():
            if stack in supported:
                for rule_path in rule_paths:
                    argv.extend(("--config", str(rules_root / rule_path)))
        argv.extend(("--json", "--output", str(output_file)))
        for stack, patterns in SEMGREP_INCLUDE_PATTERNS.items():
            if stack in supported:
                for pattern in patterns:
                    argv.extend(("--include", pattern))
        argv.append(str(context.project_root))
        return ScanInvocation(
            argv=tuple(argv),
            output_file=output_file,
            output_format="semgrep-json",
        )

    def build_plan(self, context: ScanContext) -> ScanPlan:
        return ScanPlan(invocations=(self.build_invocation(context),))
