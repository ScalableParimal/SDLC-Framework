"""Load security profile configuration; profile settings do not authorize DAST."""

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import yaml

SUPPORTED_STACKS = frozenset({"python", "javascript", "typescript", "dotnet"})


class _UniqueKeyLoader(yaml.SafeLoader):
    pass


def _construct_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in mapping
        except TypeError as exc:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                "found an unhashable key",
                key_node.start_mark,
            ) from exc
        if duplicate:
            raise yaml.constructor.ConstructorError(
                "while constructing a mapping",
                node.start_mark,
                f"found duplicate key {key!r}",
                key_node.start_mark,
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    _construct_mapping,
)


class ProfileError(ValueError):
    """Raised when a security profile is invalid."""


@dataclass(frozen=True)
class DastProfile:
    enabled: bool
    mode: str
    environment: str
    target: str | None


@dataclass(frozen=True)
class ScannerProfile:
    sast: str
    sca_iac_container: str
    secrets: str
    dast: str


@dataclass(frozen=True)
class SecurityProfile:
    enabled: bool
    mode: str
    stacks: str | tuple[str, ...]
    scanners: ScannerProfile
    dast: DastProfile


def _mapping(value: object, path: str, required: set[str]) -> dict:
    if not isinstance(value, dict):
        raise ProfileError(f"{path} must be a mapping")
    if any(not isinstance(key, str) for key in value):
        raise ProfileError(f"{path} keys must be strings")

    missing = required - value.keys()
    unknown = value.keys() - required
    if missing:
        raise ProfileError(f"{path} is missing required key(s): {', '.join(sorted(missing))}")
    if unknown:
        raise ProfileError(f"{path} has unknown key(s): {', '.join(sorted(unknown))}")
    return value


def _text(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProfileError(f"{path} must be a non-empty string")
    return value.strip()


def _boolean(value: object, path: str) -> bool:
    if not isinstance(value, bool):
        raise ProfileError(f"{path} must be a boolean")
    return value


def _target(value: object) -> str | None:
    if value is None:
        return None
    target = _text(value, "security.dast.target")
    parsed = urlsplit(target)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ProfileError("security.dast.target must be an absolute HTTP(S) URL")
    if parsed.username is not None or parsed.password is not None:
        raise ProfileError("security.dast.target must not contain credentials")
    return target


def validate_profile(data: object) -> SecurityProfile:
    """Validate parsed profile data and return an immutable configuration."""
    root = _mapping(data, "profile", {"security"})
    security = _mapping(
        root["security"],
        "security",
        {"enabled", "mode", "stacks", "scanners", "dast"},
    )

    enabled = _boolean(security["enabled"], "security.enabled")
    mode = _text(security["mode"], "security.mode")
    if mode not in {"advisory", "enforcement"}:
        raise ProfileError("security.mode must be 'advisory' or 'enforcement'")

    stacks_value = security["stacks"]
    if stacks_value == "auto":
        stacks: str | tuple[str, ...] = "auto"
    elif isinstance(stacks_value, list) and stacks_value:
        parsed_stacks = tuple(_text(item, "security.stacks[]") for item in stacks_value)
        if len(set(parsed_stacks)) != len(parsed_stacks):
            raise ProfileError("security.stacks must not contain duplicates")
        unsupported = set(parsed_stacks) - SUPPORTED_STACKS
        if unsupported:
            raise ProfileError(f"security.stacks contains unsupported value(s): {', '.join(sorted(unsupported))}")
        stacks = parsed_stacks
    else:
        raise ProfileError("security.stacks must be 'auto' or a non-empty list of supported stacks")

    scanners_data = _mapping(
        security["scanners"],
        "security.scanners",
        {"sast", "sca_iac_container", "secrets", "dast"},
    )
    scanners = ScannerProfile(
        sast=_text(scanners_data["sast"], "security.scanners.sast"),
        sca_iac_container=_text(
            scanners_data["sca_iac_container"],
            "security.scanners.sca_iac_container",
        ),
        secrets=_text(scanners_data["secrets"], "security.scanners.secrets"),
        dast=_text(scanners_data["dast"], "security.scanners.dast"),
    )

    dast_data = _mapping(
        security["dast"],
        "security.dast",
        {"enabled", "mode", "environment", "target"},
    )
    dast_enabled = _boolean(dast_data["enabled"], "security.dast.enabled")
    dast_mode = _text(dast_data["mode"], "security.dast.mode")
    if dast_mode not in {"passive", "active"}:
        raise ProfileError("security.dast.mode must be 'passive' or 'active'")
    environment = _text(dast_data["environment"], "security.dast.environment")
    if environment != "non-production":
        raise ProfileError("security.dast.environment must be 'non-production'")
    target = _target(dast_data["target"])
    if dast_enabled and not enabled:
        raise ProfileError("security.dast.enabled requires security.enabled to be true")
    if dast_enabled and target is None:
        raise ProfileError("security.dast.target is required when DAST is enabled")

    return SecurityProfile(
        enabled=enabled,
        mode=mode,
        stacks=stacks,
        scanners=scanners,
        dast=DastProfile(
            enabled=dast_enabled,
            mode=dast_mode,
            environment=environment,
            target=target,
        ),
    )


def load_profile(path: str | Path) -> SecurityProfile:
    """Read YAML with safe loading, then validate the profile schema."""
    profile_path = Path(path)
    try:
        data = yaml.load(profile_path.read_text(encoding="utf-8"), Loader=_UniqueKeyLoader)
    except yaml.YAMLError as exc:
        raise ProfileError(f"Invalid YAML in security profile: {profile_path}") from exc
    return validate_profile(data)
