"""Trivy adapter for dependency, IaC, image, and CycloneDX scans."""

import re
import subprocess
from pathlib import Path
from typing import Callable

from security_adapters import ScanContext, ScanInvocation, ScanPlan
from security_profile import SUPPORTED_STACKS

TRIVY_VERSION = "0.76.2"
CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


def verify_trivy_version(
    runner: CommandRunner = subprocess.run,
    executable: str = "trivy",
) -> None:
    result = runner(
        [executable, "--version"],
        check=True,
        capture_output=True,
        text=True,
    )
    match = re.search(
        r"(?mi)^\s*Version:\s*v?(\d+\.\d+\.\d+)\s*$",
        result.stdout,
    )
    if not match or match.group(1) != TRIVY_VERSION:
        found = match.group(1) if match else result.stdout.strip()
        raise RuntimeError(f"Trivy {TRIVY_VERSION} is required; found {found}")


def _validate_image_targets(image_targets: tuple[str, ...]) -> tuple[str, ...]:
    validated = []
    for image in image_targets:
        if (
            not isinstance(image, str)
            or not image
            or image != image.strip()
            or image.startswith("-")
            or any(ord(character) < 33 or ord(character) == 127 for character in image)
        ):
            raise ValueError(f"Invalid explicit container image reference: {image!r}")
        validated.append(image)
    if len(set(validated)) != len(validated):
        raise ValueError("Container image references must not contain duplicates")
    return tuple(validated)


class TrivyAdapter:
    name = "trivy"
    category = "sca_iac_container"
    supported_stacks = SUPPORTED_STACKS
    coverage_limitations = {}

    def prepare(self, context: ScanContext) -> None:
        self._validate_profile(context)
        verify_trivy_version()

    def build_plan(self, context: ScanContext) -> ScanPlan:
        self._validate_profile(context)
        images = _validate_image_targets(context.container_images)
        invocations = [
            ScanInvocation(
                argv=(
                    "trivy",
                    "fs",
                    "--scanners",
                    "vuln,misconfig",
                    "--format",
                    "json",
                    "--output",
                    str(context.output_dir / "trivy-filesystem.json"),
                    str(context.project_root),
                ),
                output_file=context.output_dir / "trivy-filesystem.json",
                output_format="trivy-json",
            ),
            ScanInvocation(
                argv=(
                    "trivy",
                    "fs",
                    "--format",
                    "cyclonedx",
                    "--output",
                    str(context.output_dir / "filesystem.cdx.json"),
                    str(context.project_root),
                ),
                output_file=context.output_dir / "filesystem.cdx.json",
                output_format="cyclonedx-json",
            ),
        ]
        for index, image in enumerate(images, start=1):
            image_results = context.output_dir / f"image-{index:03d}-results.json"
            image_sbom = context.output_dir / f"image-{index:03d}.cdx.json"
            invocations.extend(
                (
                    ScanInvocation(
                        argv=(
                            "trivy",
                            "image",
                            "--scanners",
                            "vuln",
                            "--format",
                            "json",
                            "--output",
                            str(image_results),
                            "--",
                            image,
                        ),
                        output_file=image_results,
                        output_format="trivy-json",
                    ),
                    ScanInvocation(
                        argv=(
                            "trivy",
                            "image",
                            "--scanners",
                            "vuln",
                            "--format",
                            "cyclonedx",
                            "--output",
                            str(image_sbom),
                            "--",
                            image,
                        ),
                        output_file=image_sbom,
                        output_format="cyclonedx-json",
                    ),
                )
            )
        coverage_gaps = (
            ()
            if images
            else (
                "Trivy container image scans were not run because no explicit image "
                "references were supplied.",
            )
        )
        return ScanPlan(
            invocations=tuple(invocations),
            coverage_gaps=coverage_gaps,
        )

    def _validate_profile(self, context: ScanContext) -> None:
        if not context.profile.enabled:
            raise ValueError("Security testing is disabled in the active profile")
        if context.profile.scanners.sca_iac_container != self.name:
            raise ValueError("The active profile does not select the Trivy adapter")
