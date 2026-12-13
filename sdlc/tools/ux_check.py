"""Offline checks for the documented static UX prototype format."""

import json
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit


HEX = re.compile(r"#[0-9a-fA-F]{6}")
CSS_DECLARATION = re.compile(r"(?:^|[;{])\s*([\w-]+)\s*:\s*([^;{}]+)")
TOKEN_REFERENCE = re.compile(r"var\(\s*--[\w-]+\s*\)")
REQUIREMENT_ID = re.compile(r"\bREQ-(?:[A-Z]+-)?\d+\b")
REFERENCE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
REFERENCE_TYPES = ("html", "url", "screenshot", "design-export")
REFERENCE_FIDELITIES = ("strict", "adapt", "inspiration")
CSS_URL = re.compile(r"url\(\s*(['\"]?)(.*?)\1\s*\)", re.IGNORECASE)
CSS_IMPORT = re.compile(r"@import\s+(?:url\(\s*)?(['\"]?)([^'\"\s);]+)", re.IGNORECASE)
NEUTRAL = re.compile(
    r"(?:0(?:\.0+)?(?:[a-z]+|%)?|(?:\d+(?:\.\d+)?|\.\d+)%|"
    r"auto|inherit|initial|unset|revert|revert-layer|currentcolor|transparent|none|normal)",
    re.IGNORECASE,
)


def reference_registry_errors(registry: object) -> list[str]:
    if (
        not isinstance(registry, dict)
        or type(registry.get("version")) is not int
        or registry["version"] != 1
        or not isinstance(registry.get("entries"), list)
    ):
        return ["UX reference registry must be a version 1 object with an entries list."]
    errors = []
    ids = []
    for entry in registry["entries"]:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("id"), str)
            or not REFERENCE_ID.fullmatch(entry["id"])
        ):
            errors.append("Every UX reference registry entry must have a valid reference ID.")
            continue
        ids.append(entry["id"].casefold())
    if len(ids) != len(set(ids)):
        errors.append("UX reference registry contains duplicate IDs.")
    if errors:
        return errors
    for entry in registry["entries"]:
        if entry.get("type") not in REFERENCE_TYPES:
            errors.append(f"UX reference {entry['id']} has an invalid type.")
        if not isinstance(entry.get("source"), str) or not entry["source"].strip():
            errors.append(f"UX reference {entry['id']} requires a non-empty source.")
        elif entry["type"] == "url":
            try:
                source = urlsplit(entry["source"])
            except ValueError:
                source = None
            if (
                source is None
                or source.scheme not in ("http", "https")
                or not source.hostname
                or source.username
                or source.password
                or source.query
                or source.fragment
            ):
                errors.append(f"UX reference {entry['id']} has an invalid URL source.")
        if entry.get("fidelity") not in REFERENCE_FIDELITIES:
            errors.append(f"UX reference {entry['id']} has an invalid fidelity.")
        if not isinstance(entry.get("license", ""), str):
            errors.append(f"UX reference {entry['id']} has an invalid licence value.")
        if not isinstance(entry.get("requirements", []), list) or any(
            not isinstance(value, str) or not value.strip()
            for value in entry.get("requirements", [])
        ):
            errors.append(f"UX reference {entry['id']} has invalid requirement links.")
        if not isinstance(entry.get("screens", []), list) or any(
            not isinstance(value, str) or not value.strip()
            for value in entry.get("screens", [])
        ):
            errors.append(f"UX reference {entry['id']} has invalid screen links.")
        captured_at = entry.get("captured_at")
        try:
            if not isinstance(captured_at, str) or not captured_at.strip():
                raise ValueError
            datetime.fromisoformat(captured_at.replace("Z", "+00:00"))
        except ValueError:
            errors.append(f"UX reference {entry['id']} requires a capture date.")
        if not isinstance(entry.get("path"), str) or not entry["path"].strip():
            errors.append(f"UX reference {entry['id']} requires an asset path.")
    return errors


def is_network_url(value: str) -> bool:
    value = value.strip()
    if value.startswith("//"):
        return True
    try:
        return bool(urlsplit(value).netloc)
    except ValueError:
        return False


def css_network_resources(css: str) -> set[str]:
    resources = {
        match.group(2).strip() for match in CSS_URL.finditer(css)
        if is_network_url(match.group(2))
    }
    resources.update(
        match.group(2).strip() for match in CSS_IMPORT.finditer(css)
        if is_network_url(match.group(2))
    )
    return resources


def luminance(color: str) -> float:
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def token_errors(tokens: object) -> list[str]:
    if not isinstance(tokens, dict):
        return ["Design tokens must be a JSON object."]
    errors = []
    for group in ("colors", "fonts", "spacing"):
        entries = tokens.get(group)
        if not isinstance(entries, dict) or not entries or any(
            not key.strip() or not isinstance(value, str) or not value.strip()
            or (group == "colors" and not HEX.fullmatch(value))
            for key, value in entries.items()
        ):
            errors.append(f"Tokens require a non-empty {group} object with valid string values"
                          + (" (#RRGGBB colors)." if group == "colors" else "."))
    target = tokens.get("contrast_target", "AA")
    if target not in ("AA", "AAA"):
        errors.append("contrast_target must be AA or AAA.")
    pairs = tokens.get("contrast")
    if not isinstance(pairs, list) or not pairs:
        errors.append("Tokens require at least one contrast pair.")
    if errors:
        return errors
    colors = tokens["colors"]
    for index, pair in enumerate(pairs, 1):
        if not isinstance(pair, dict) or any(
            not isinstance(pair.get(key), str) or pair[key] not in colors
            for key in ("foreground", "background")
        ) or pair.get("text") not in ("normal", "large"):
            errors.append(f"Contrast pair {index} requires two color token names and text: normal or large.")
            continue
        fg, bg = pair["foreground"], pair["background"]
        low, high = sorted((luminance(colors[fg]), luminance(colors[bg])))
        ratio = (high + 0.05) / (low + 0.05)
        minimum = {"AA": {"normal": 4.5, "large": 3}, "AAA": {"normal": 7, "large": 4.5}}[target][pair["text"]]
        if ratio < minimum:
            errors.append(f"Contrast {fg}/{bg}: {ratio:.3f}:1; WCAG {target} {pair['text']} text requires {minimum}:1.")
    return errors


def css_warnings(css: str, label: str) -> list[str]:
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    warnings = []
    for prop, value in CSS_DECLARATION.findall(css):
        prop = prop.lower()
        if not (
            prop == "color" or prop.endswith("-color") or prop == "background"
            or prop == "font" or prop.startswith("font-") or prop in ("line-height", "letter-spacing")
            or prop.startswith(("margin", "padding")) or prop in ("gap", "row-gap", "column-gap")
        ):
            continue
        remaining = TOKEN_REFERENCE.sub("", re.sub(r"\s*!important\s*$", "", value, flags=re.I))
        if any(not NEUTRAL.fullmatch(part) for part in remaining.split()):
            warnings.append(f"{label}: hard-coded {prop}: {value.strip()}")
    return warnings


class PrototypePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.screens = []
        self.inline_css = []
        self.embedded_css = []
        self.network_resources = []
        self.in_style = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("body", "main", "section", "article"):
            self.screens.append((tag, attrs))
        for attribute in ("src", "href"):
            resource = attrs.get(attribute)
            if resource and is_network_url(resource):
                self.network_resources.append(resource)
        if attrs.get("style"):
            self.inline_css.append(attrs["style"])
        if tag == "style":
            self.in_style = True

    def handle_endtag(self, tag):
        if tag == "style":
            self.in_style = False

    def handle_data(self, data):
        if self.in_style:
            self.embedded_css.append(data)


def check_ux(
    root: Path,
    docs_root: Path | None = None,
    ui_requirement_ids: set[str] | None = None,
) -> tuple[list[str], list[str]]:
    ux = (docs_root or root / "docs") / "ux"
    try:
        errors = token_errors(json.loads((ux / "design-tokens.json").read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        errors = [f"Cannot read design-tokens.json: {exc}"]
    warnings = []
    registry_path = ux / "references.json"
    reference_entries = []
    if registry_path.exists():
        try:
            registry = json.loads(registry_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            errors.append(f"Cannot read UX reference registry: {exc}")
        else:
            registry_errors = reference_registry_errors(registry)
            errors.extend(registry_errors)
            if isinstance(registry, dict) and isinstance(registry.get("entries"), list):
                reference_entries = [entry for entry in registry["entries"] if isinstance(entry, dict)]
            for entry in reference_entries:
                ref_id = entry.get("id")
                if not isinstance(ref_id, str) or not REFERENCE_ID.fullmatch(ref_id):
                    continue
                fidelity = entry.get("fidelity")
                license_value = entry.get("license", "")
                if isinstance(fidelity, str) and isinstance(license_value, str):
                    if fidelity in ("strict", "adapt") and not license_value.strip():
                        errors.append(
                            f"UX reference {ref_id} requires licence or permission information "
                            f"for {fidelity} fidelity."
                        )
                    elif fidelity == "inspiration" and not license_value.strip():
                        warnings.append(
                            f"UX reference {ref_id} has no licence or permission information."
                        )
                asset_value = entry.get("path")
                if not isinstance(asset_value, str) or not asset_value.strip():
                    continue
                asset_path = Path(asset_value)
                reference_dir = ux / "references" / ref_id
                if asset_path.is_absolute():
                    errors.append(f"UX reference {ref_id} asset path must be repository-relative.")
                    continue
                resolved_asset = (root / asset_path).resolve()
                if not resolved_asset.is_relative_to(root.resolve()):
                    errors.append(f"UX reference {ref_id} asset path must be inside the project.")
                elif not resolved_asset.is_relative_to(reference_dir.resolve()):
                    errors.append(
                        f"UX reference {ref_id} asset path must be inside "
                        f"docs/ux/references/{ref_id}/."
                    )
                elif not resolved_asset.is_file():
                    errors.append(f"UX reference {ref_id} asset path does not exist: {asset_value}")

    reference_root = ux / "references"
    if reference_root.is_dir():
        for reference_dir in sorted(reference_root.iterdir()):
            if not reference_dir.is_dir() or reference_dir.is_symlink():
                continue
            try:
                total_size = sum(
                    path.stat().st_size for path in reference_dir.rglob("*")
                    if path.is_file() and path.resolve().is_relative_to(reference_dir.resolve())
                )
            except OSError as exc:
                errors.append(f"Cannot inspect UX reference folder {reference_dir}: {exc}")
                continue
            if total_size > 5_000_000:
                warnings.append(
                    f"{reference_dir.relative_to(root).as_posix()} exceeds 5 MB "
                    f"({total_size} bytes); consider Git LFS or external storage with a recorded link."
                )

    scoped_requirements = set(ui_requirement_ids or ())
    brief_path = ux / "ux-brief.md"
    if brief_path.is_file():
        try:
            brief = brief_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"Cannot read ux-brief.md: {exc}")
        else:
            in_journey_scope = False
            for line in brief.splitlines():
                if line.startswith("#"):
                    in_journey_scope = line.strip().casefold() == "## journey scope"
                    continue
                if in_journey_scope and line.lstrip().startswith("|"):
                    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                    if len(cells) >= 3 and cells[2].casefold() != "approved req ids":
                        scoped_requirements.update(REQUIREMENT_ID.findall(cells[2]))

    covered_requirements = set()
    for path in sorted((ux / "prototype").rglob("*")):
        if not path.is_file() or path.suffix.lower() not in (".html", ".css"):
            continue
        label = path.relative_to(root).as_posix()
        if not path.resolve().is_relative_to(root.resolve()):
            errors.append(f"Prototype file must be inside the project: {label}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            errors.append(f"Cannot read {label}: {exc}")
            continue
        if path.suffix.lower() == ".css":
            for resource in sorted(css_network_resources(text)):
                errors.append(f"Prototype loads network resource {resource!r}: {label}")
            warnings.extend(css_warnings(text, label))
            continue
        page = PrototypePage()
        page.feed(text)
        page.close()
        for resource in page.network_resources:
            errors.append(f"Prototype loads network resource {resource!r}: {label}")
        for css in [*page.inline_css, *page.embedded_css]:
            for resource in sorted(css_network_resources(css)):
                errors.append(f"Prototype loads network resource {resource!r}: {label}")
        screens = [attrs for tag, attrs in page.screens
                   if tag != "body" and (attrs.get("data-req") or attrs.get("data-persona")
                                         or (tag in ("section", "article") and attrs.get("id")))]
        if not screens:
            screens = [attrs for tag, attrs in page.screens if tag == "body"] or [{}]
        for attrs in screens:
            screen_requirements = set(REQUIREMENT_ID.findall(attrs.get("data-req") or ""))
            covered_requirements.update(screen_requirements)
            if not screen_requirements or not (
                attrs.get("data-persona") or ""
            ).strip():
                screen = f"#{attrs['id']}" if attrs.get("id") else ""
                warnings.append(f"{label}{screen}: missing requirement/persona traceability.")
        for css in [*page.inline_css, *page.embedded_css]:
            warnings.extend(css_warnings(css, label))
    for requirement_id in sorted(scoped_requirements - covered_requirements):
        warnings.append(
            f"{requirement_id}: approved UI requirement is not covered by a prototype screen."
        )
    return errors, warnings
