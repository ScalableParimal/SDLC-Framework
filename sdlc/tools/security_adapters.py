"""Shared scanner adapter contract and supported project stack detection."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Literal, Mapping, Protocol

from security_profile import SUPPORTED_STACKS, SecurityProfile

ScannerCategory = Literal["sast", "sca_iac_container", "secrets", "dast"]

IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "vendor",
    "build",
    "dist",
    "coverage",
    "__pycache__",
    "bin",
    "obj",
}

PYTHON_MARKERS = {"pyproject.toml", "setup.cfg", "setup.py", "Pipfile"}
PYTHON_SUFFIXES = {".py"}
JAVASCRIPT_SUFFIXES = {".cjs", ".js", ".jsx", ".mjs"}
TYPESCRIPT_SUFFIXES = {".ts", ".tsx"}
DOTNET_SUFFIXES = {".cs", ".csproj", ".fs", ".fsproj", ".sln", ".slnx", ".vb", ".vbproj"}


def _raise_walk_error(error: OSError) -> None:
    raise error


@dataclass(frozen=True)
class StackDetection:
    detected: tuple[str, ...]
    selected: tuple[str, ...]
    coverage_gaps: tuple[str, ...]


@dataclass
class DastAuthorization:
    target: str = field(repr=False)
    confirmation_digest: str = field(repr=False)
    _consumed: bool = field(default=False, init=False, repr=False)

    def consume_for(self, target: str, confirmation_digest: str) -> bool:
        if (
            self._consumed
            or self.target != target
            or self.confirmation_digest != confirmation_digest
        ):
            return False
        self._consumed = True
        return True


@dataclass(frozen=True)
class ScanContext:
    project_root: Path
    output_dir: Path
    profile: SecurityProfile
    stacks: tuple[str, ...]
    container_images: tuple[str, ...] = ()
    dast_authorization: DastAuthorization | None = None


@dataclass(frozen=True)
class ScanInvocation:
    argv: tuple[str, ...]
    output_file: Path
    output_format: str


@dataclass(frozen=True)
class ScanPlan:
    invocations: tuple[ScanInvocation, ...]
    coverage_gaps: tuple[str, ...] = ()


class ScannerAdapter(Protocol):
    name: str
    category: ScannerCategory
    supported_stacks: frozenset[str]
    coverage_limitations: Mapping[str, str]

    def build_plan(self, context: ScanContext) -> ScanPlan:
        """Return argv-based commands and coverage gaps; execution belongs to the runner."""
        ...


def detect_project_stacks(project_root: str | Path) -> StackDetection:
    root = Path(project_root)
    if not root.is_dir():
        raise NotADirectoryError(f"Project root is not a directory: {root}")

    detected: set[str] = set()
    for _, directories, filenames in os.walk(
        root,
        topdown=True,
        onerror=_raise_walk_error,
        followlinks=False,
    ):
        directories[:] = sorted(
            directory
            for directory in directories
            if directory.lower() not in IGNORED_DIRECTORIES
        )
        names = set(filenames)
        suffixes = {Path(filename).suffix.lower() for filename in filenames}

        if names & PYTHON_MARKERS or PYTHON_SUFFIXES & suffixes or any(
            name.startswith("requirements") and name.endswith(".txt") for name in filenames
        ):
            detected.add("python")
        has_typescript = any(
            name.startswith("tsconfig") and name.endswith(".json") for name in filenames
        ) or bool(suffixes & TYPESCRIPT_SUFFIXES)
        if names & {"package.json"} and not has_typescript:
            detected.add("javascript")
        if has_typescript:
            detected.add("typescript")
        if suffixes & JAVASCRIPT_SUFFIXES:
            detected.add("javascript")
        if suffixes & DOTNET_SUFFIXES:
            detected.add("dotnet")

    ordered = tuple(
        stack
        for stack in ("python", "javascript", "typescript", "dotnet")
        if stack in detected
    )
    gaps = () if ordered else ("No supported project stack markers were detected.",)
    return StackDetection(detected=ordered, selected=ordered, coverage_gaps=gaps)


def resolve_profile_stacks(
    profile: SecurityProfile,
    detection: StackDetection,
) -> StackDetection:
    if not profile.enabled:
        return StackDetection(
            detected=detection.detected,
            selected=(),
            coverage_gaps=detection.coverage_gaps,
        )
    if profile.stacks == "auto":
        return detection

    selected = profile.stacks
    missing = set(selected) - set(detection.detected)
    excluded = set(detection.detected) - set(selected)
    gaps = list(detection.coverage_gaps)
    if missing:
        gaps.append(f"Configured stack(s) not detected: {', '.join(sorted(missing))}.")
    if excluded:
        gaps.append(f"Detected stack(s) excluded by profile: {', '.join(sorted(excluded))}.")
    return StackDetection(
        detected=detection.detected,
        selected=selected,
        coverage_gaps=tuple(gaps),
    )


def select_profile_adapters(
    adapters: Iterable[ScannerAdapter],
    profile: SecurityProfile,
    detection: StackDetection,
) -> tuple[StackDetection, tuple[ScannerAdapter, ...]]:
    selection = resolve_profile_stacks(profile, detection)
    if not profile.enabled or not selection.selected:
        return selection, ()

    configured = {
        "sast": profile.scanners.sast,
        "sca_iac_container": profile.scanners.sca_iac_container,
        "secrets": profile.scanners.secrets,
        "dast": profile.scanners.dast,
    }
    registered = tuple(adapters)
    selected_adapters: list[ScannerAdapter] = []
    gaps = list(selection.coverage_gaps)
    for category, name in configured.items():
        if category == "dast" and not profile.dast.enabled:
            continue
        matching = tuple(
            adapter
            for adapter in registered
            if adapter.category == category and adapter.name == name
        )
        if not matching:
            gaps.append(f"No {category} adapter is registered for '{name}'.")
            continue
        applicable = select_adapters(matching, selection.selected)
        if not applicable:
            unsupported = selection.selected
        else:
            selected_adapters.extend(applicable)
            supported = frozenset().union(
                *(adapter.supported_stacks for adapter in applicable)
            )
            unsupported = tuple(
                stack for stack in selection.selected if stack not in supported
            )
        for stack in unsupported:
            limitation = next(
                (
                    adapter.coverage_limitations[stack]
                    for adapter in matching
                    if stack in adapter.coverage_limitations
                ),
                None,
            )
            gaps.append(
                limitation
                or f"No {category} adapter coverage for selected stack '{stack}'."
            )

    return (
        StackDetection(
            detected=selection.detected,
            selected=selection.selected,
            coverage_gaps=tuple(gaps),
        ),
        tuple(selected_adapters),
    )


def select_adapters(
    adapters: Iterable[ScannerAdapter],
    stacks: Iterable[str],
) -> tuple[ScannerAdapter, ...]:
    selected_stacks = frozenset(stacks)
    unsupported = selected_stacks - SUPPORTED_STACKS
    if unsupported:
        raise ValueError(f"Unsupported project stack(s): {', '.join(sorted(unsupported))}")
    if not selected_stacks:
        return ()
    return tuple(
        adapter for adapter in adapters if adapter.supported_stacks & selected_stacks
    )
