"""Offline checks for the documented static UX prototype format."""

import json
import re
from html.parser import HTMLParser
from pathlib import Path


HEX = re.compile(r"#[0-9a-fA-F]{6}")
CSS_DECLARATION = re.compile(r"(?:^|[;{])\s*([\w-]+)\s*:\s*([^;{}]+)")
TOKEN_REFERENCE = re.compile(r"var\(\s*--[\w-]+\s*\)")
REQUIREMENT_ID = re.compile(r"\bREQ-(?:[A-Z]+-)?\d+\b")
NEUTRAL = re.compile(
    r"(?:0(?:\.0+)?(?:[a-z]+|%)?|(?:\d+(?:\.\d+)?|\.\d+)%|"
    r"auto|inherit|initial|unset|revert|revert-layer|currentcolor|transparent|none|normal)",
    re.IGNORECASE,
)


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
        self.in_style = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("body", "main", "section", "article"):
            self.screens.append((tag, attrs))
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


def check_ux(root: Path, docs_root: Path | None = None) -> tuple[list[str], list[str]]:
    ux = (docs_root or root / "docs") / "ux"
    try:
        errors = token_errors(json.loads((ux / "design-tokens.json").read_text(encoding="utf-8")))
    except (OSError, ValueError) as exc:
        errors = [f"Cannot read design-tokens.json: {exc}"]
    warnings = []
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
            warnings.extend(css_warnings(text, label))
            continue
        page = PrototypePage()
        page.feed(text)
        page.close()
        screens = [attrs for tag, attrs in page.screens
                   if tag != "body" and (attrs.get("data-req") or attrs.get("data-persona")
                                         or (tag in ("section", "article") and attrs.get("id")))]
        if not screens:
            screens = [attrs for tag, attrs in page.screens if tag == "body"] or [{}]
        for attrs in screens:
            if not REQUIREMENT_ID.search(attrs.get("data-req") or "") or not (
                attrs.get("data-persona") or ""
            ).strip():
                screen = f"#{attrs['id']}" if attrs.get("id") else ""
                warnings.append(f"{label}{screen}: missing requirement/persona traceability.")
        for css in [*page.inline_css, *page.embedded_css]:
            warnings.extend(css_warnings(css, label))
    return errors, warnings
