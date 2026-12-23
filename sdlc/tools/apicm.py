"""Local, opt-in product intelligence configuration and repository discovery."""

import ast
import datetime as dt
import json
import math
import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath

MAX_DISCOVERY_FILES = 5000
MAX_CONTEXT_REFERENCES = 20
MAX_SOURCE_FILE_BYTES = 256 * 1024
MAX_SOURCE_BYTES = 4 * 1024 * 1024
MAX_RECORD_BYTES = 1024 * 1024
DEFAULT_CONTEXT_BUDGET = 2000
MAX_CONTEXT_BUDGET = 100000
CONTEXT_TOKEN_ESTIMATOR = (
    "ceil(UTF-8 bytes / 3) over records/references; approximate, not a model tokenizer"
)
DISCOVERY_EXCLUDED_DIRS = frozenset({".git", ".sdlc", ".venv", "__pycache__", "node_modules"})
MANIFEST_TECHNOLOGIES = {
    "cargo.toml": "Rust",
    "dockerfile": "Docker",
    "go.mod": "Go",
    "package.json": "Node.js",
    "pom.xml": "Java",
    "pyproject.toml": "Python",
    "requirements.txt": "Python",
    "setup.cfg": "Python",
}
SENSITIVE_NAME = re.compile(
    r"(^\.env($|\.)|(^|[._-])(secret|secrets|credential|credentials|token|password)([._-]|$)|^id_rsa($|[._-]))",
    re.I,
)
SENSITIVE_SUFFIXES = frozenset({".key", ".pem", ".p12", ".pfx"})
API_DECORATORS = frozenset({"get", "post", "put", "patch", "delete", "route", "websocket"})
RECORD_ID = re.compile(r"^PK-[A-Z0-9][A-Z0-9._-]*$")
TRACE_ID = re.compile(r"^(REQ|ADR)-[0-9]{3}$")
RECORD_CATEGORIES = frozenset({
    "architecture", "module", "business-rule", "api", "database", "integration",
    "dependency", "test", "workflow", "decision",
})
CERTAINTY_STATES = frozenset({"observed", "inferred", "conflicting", "unknown"})
FRESHNESS_STATES = frozenset({"current", "changed", "stale", "invalidated"})
VERIFICATION_STATES = frozenset({"untested", "test-referenced", "verified"})
RELATION_TYPES = frozenset({
    "references", "implements", "depends-on", "calls", "tests", "exposes", "stores", "uses",
})
EVIDENCE_TYPES = frozenset({"source", "test", "manifest", "documentation", "configuration", "ci"})
RECORD_FIELDS = frozenset({
    "format_version", "id", "category", "claim", "certainty", "freshness", "verification",
    "verification_evidence", "relationships", "requirement_ids", "adr_ids", "evidence", "review",
})
RECORD_REQUIRED_FIELDS = frozenset({
    "format_version", "id", "category", "claim", "certainty", "freshness", "verification",
    "relationships", "requirement_ids", "adr_ids", "evidence", "review",
})


def configuration(project: dict) -> dict:
    if "apicm" not in project:
        return {"enabled": False, "excluded_paths": []}
    settings = project["apicm"]
    if not isinstance(settings, dict) or type(settings.get("enabled")) is not bool:
        raise ValueError("Invalid APICM project configuration: expected a boolean enabled setting.")
    excluded_paths = settings.get("excluded_paths", [])
    if (
        not isinstance(excluded_paths, list)
        or any(not isinstance(path, str) or not path.strip() for path in excluded_paths)
    ):
        raise ValueError("Invalid APICM project configuration: excluded_paths must be a list of paths.")
    return {**settings, "excluded_paths": excluded_paths}


def validate_record(
    record: object, repository: Path, *, check_evidence: bool = True
) -> list[str]:
    errors = []
    if not isinstance(record, dict):
        return ["record must be a JSON object"]
    missing = sorted(RECORD_REQUIRED_FIELDS - record.keys())
    extra = sorted(record.keys() - RECORD_FIELDS)
    if missing:
        errors.append("missing fields: " + ", ".join(missing))
    if extra:
        errors.append("unknown fields: " + ", ".join(extra))
    if record.get("format_version") != 1 or type(record.get("format_version")) is not int:
        errors.append("format_version must be integer 1")
    if not isinstance(record.get("id"), str) or not RECORD_ID.fullmatch(record["id"]):
        errors.append("id must match PK-<stable-id>")
    for field, allowed in (
        ("category", RECORD_CATEGORIES),
        ("certainty", CERTAINTY_STATES),
        ("freshness", FRESHNESS_STATES),
        ("verification", VERIFICATION_STATES),
    ):
        value = record.get(field)
        if not isinstance(value, str) or value not in allowed:
            errors.append(f"{field} must be one of {', '.join(sorted(allowed))}")
    claim = record.get("claim")
    if not isinstance(claim, str) or not claim.strip() or len(claim) > 2000:
        errors.append("claim must be a non-empty string of at most 2000 characters")

    for field, prefix in (("requirement_ids", "REQ"), ("adr_ids", "ADR")):
        values = record.get(field)
        if not isinstance(values, list) or any(
            not isinstance(value, str) or not TRACE_ID.fullmatch(value) or not value.startswith(prefix + "-")
            for value in (values if isinstance(values, list) else [])
        ):
            errors.append(f"{field} must be a list of {prefix}-NNN identifiers")
        elif len(values) != len(set(values)):
            errors.append(f"{field} must not contain duplicates")

    relationships = record.get("relationships")
    if not isinstance(relationships, list):
        errors.append("relationships must be a list")
    else:
        for index, relationship in enumerate(relationships):
            if (
                not isinstance(relationship, dict)
                or set(relationship) != {"record_id", "relation"}
                or not isinstance(relationship.get("record_id"), str)
                or not RECORD_ID.fullmatch(relationship.get("record_id", ""))
                or not isinstance(relationship.get("relation"), str)
                or relationship.get("relation") not in RELATION_TYPES
            ):
                errors.append(f"relationships[{index}] must contain a valid record_id and relation")

    evidence = record.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        errors.append("evidence must be a non-empty list")
    else:
        root = repository.resolve()
        for index, citation in enumerate(evidence):
            label = f"evidence[{index}]"
            if not isinstance(citation, dict):
                errors.append(f"{label} must be an object")
                continue
            allowed = {
                "path", "symbol", "line", "revision", "fingerprint",
                "evidence_type", "anchor",
            }
            relative = citation.get("path")
            if set(citation) - allowed:
                errors.append(f"{label} has unknown fields")
            if (
                not isinstance(relative, str)
                or not relative.strip()
                or "\\" in relative
                or Path(relative).is_absolute()
                or PureWindowsPath(relative).drive
                or any(part in ("", ".", "..") for part in PurePosixPath(relative).parts)
            ):
                errors.append(f"{label}.path must be a safe repository-relative path")
            elif check_evidence:
                try:
                    source = (root / PurePosixPath(relative)).resolve()
                    if not source.is_relative_to(root) or not source.is_file():
                        errors.append(f"{label}.path must resolve to an existing in-repository file")
                except (OSError, RuntimeError):
                    errors.append(f"{label}.path cannot be resolved safely")
            if not isinstance(citation.get("evidence_type"), str) or citation.get("evidence_type") not in EVIDENCE_TYPES:
                errors.append(f"{label}.evidence_type is unsupported")
            fingerprint = citation.get("fingerprint")
            if fingerprint is not None and (
                not isinstance(fingerprint, str)
                or not re.fullmatch(r"sha256:[a-fA-F0-9]{64}", fingerprint)
            ):
                errors.append(f"{label}.fingerprint must be a SHA-256 fingerprint")
            if not any(
                isinstance(citation.get(field), str) and citation[field].strip()
                for field in ("revision", "fingerprint")
            ):
                errors.append(f"{label} must include a source revision or fingerprint")
            line = citation.get("line")
            if line is not None and (type(line) is not int or line < 1):
                errors.append(f"{label}.line must be a positive integer")
            symbol = citation.get("symbol")
            if symbol is not None and (not isinstance(symbol, str) or not symbol.strip()):
                errors.append(f"{label}.symbol must be a non-empty string")
            anchor = citation.get("anchor")
            if "anchor" in citation:
                if (
                    not isinstance(anchor, dict)
                    or set(anchor) != {"kind", "locator"}
                    or anchor.get("kind") not in {"symbol", "section"}
                    or not isinstance(anchor.get("locator"), str)
                    or not anchor["locator"].strip()
                ):
                    errors.append(
                        f"{label}.anchor must contain a supported kind and non-empty locator"
                    )
                if symbol is not None:
                    errors.append(
                        f"{label} cannot combine anchor metadata with legacy symbol metadata"
                    )

    verification_evidence = record.get("verification_evidence", [])
    if not isinstance(verification_evidence, list) or any(
        not isinstance(item, str) or not item.strip() for item in verification_evidence
    ):
        errors.append("verification_evidence must be a list of non-empty strings")
    if record.get("verification") == "verified" and not verification_evidence:
        errors.append("verified records require verification_evidence")

    review = record.get("review")
    if not isinstance(review, dict) or set(review) != {
        "status", "reviewer", "accepted_at", "source_revision",
    }:
        errors.append("review must contain status, reviewer, accepted_at, and source_revision")
    else:
        if review.get("status") != "accepted":
            errors.append("published knowledge records must have accepted review status")
        for field in ("reviewer", "source_revision"):
            if not isinstance(review.get(field), str) or not review[field].strip():
                errors.append(f"review.{field} must be a non-empty string")
        accepted_at = review.get("accepted_at")
        if not isinstance(accepted_at, str) or not accepted_at.strip():
            errors.append("review.accepted_at must be an ISO date-time")
        else:
            if not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}T.+(?:Z|[+-]\d{2}:\d{2})", accepted_at
            ):
                errors.append("review.accepted_at must be an ISO date-time with a timezone")
                return errors
            try:
                dt.datetime.fromisoformat(accepted_at.replace("Z", "+00:00"))
            except ValueError:
                errors.append("review.accepted_at must be an ISO date-time")
    return errors


def validate_records(repository: Path, records_dir: Path) -> list[str]:
    root = repository.resolve()
    relative = PurePosixPath(records_dir.as_posix().replace("\\", "/"))
    if (
        records_dir.is_absolute()
        or PureWindowsPath(records_dir.as_posix()).drive
        or any(part == ".." for part in relative.parts)
    ):
        raise ValueError("APICM records path must be repository-relative without parent traversal.")
    directory = (root / records_dir).resolve()
    if not directory.is_relative_to(root) or not directory.is_dir():
        raise ValueError("APICM records path must be an existing in-repository directory.")
    files = sorted(
        (path for path in directory.iterdir() if path.suffix.casefold() == ".json"),
        key=lambda path: path.name.casefold(),
    )
    if not files:
        raise ValueError(f"No APICM record JSON files found in {records_dir.as_posix()}.")
    errors = []
    records = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() or not path.is_file():
            errors.append(f"{relative}: record must be a regular file, not a symlink.")
            continue
        try:
            if path.stat().st_size > MAX_RECORD_BYTES:
                errors.append(f"{relative}: record exceeds the 1 MiB validation limit.")
                continue
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            errors.append(f"{relative}: record is not readable valid UTF-8 JSON.")
            continue
        record_errors = validate_record(record, root)
        errors.extend(f"{relative}: {message}" for message in record_errors)
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            records.append((relative, record, not record_errors))
    ids = {}
    for relative, record, valid in records:
        record_id = record["id"]
        if record_id in ids:
            errors.append(f"{relative}: duplicate record id {record_id!r} also in {ids[record_id]}.")
        else:
            ids[record_id] = relative
    for relative, record, valid in records:
        if not valid:
            continue
        for relationship in record.get("relationships", []):
            target_id = relationship["record_id"]
            if target_id not in ids:
                errors.append(f"{relative}: relationship target {target_id!r} does not exist.")
    return errors


def _relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix() if path != root else "."


def _configured_exclusions(paths: list[str]) -> tuple[str, ...]:
    normalized = []
    for raw in paths:
        value = raw.replace("\\", "/").strip("/")
        path = PurePosixPath(value)
        if (
            not value
            or path.is_absolute()
            or PureWindowsPath(value).drive
            or any(part in ("", ".", "..") for part in path.parts)
        ):
            raise ValueError(f"Invalid APICM excluded path {raw!r}: use a repository-relative path.")
        normalized.append(path.as_posix().casefold())
    return tuple(sorted(set(normalized)))


def _exclusion_reason(relative: str, excluded_paths: tuple[str, ...]) -> str | None:
    parts = PurePosixPath(relative).parts
    for part in parts:
        if part.casefold() in DISCOVERY_EXCLUDED_DIRS:
            return "default-directory"
    folded = relative.casefold()
    if any(folded == item or folded.startswith(item + "/") for item in excluded_paths):
        return "configured"
    if any(
        SENSITIVE_NAME.search(part) or Path(part).suffix.casefold() in SENSITIVE_SUFFIXES
        for part in parts
    ):
        return "sensitive-name"
    return None


def _decorator_name(node: ast.expr) -> str:
    if isinstance(node, ast.Call):
        node = node.func
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    return ""


def _python_evidence(path: str, content: str, signals: dict, unknowns: list[str]) -> None:
    try:
        tree = ast.parse(content, filename=path)
    except SyntaxError:
        unknowns.append(f"{path}: Python syntax could not be parsed.")
        return
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            kind = "class" if isinstance(node, ast.ClassDef) else "function"
            signals["python_symbols"].append(
                {"path": path, "line": node.lineno, "kind": kind, "name": node.name}
            )
            if kind == "function" and any(
                _decorator_name(item) in API_DECORATORS for item in node.decorator_list
            ):
                signals["apis"].append(
                    {"path": path, "line": node.lineno, "kind": "route", "name": node.name}
                )
        elif isinstance(node, ast.Import):
            signals["imports"].extend(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            signals["imports"].append(node.module.split(".", 1)[0])


def _manifest_evidence(path: Path, content: str, signals: dict, unknowns: list[str]) -> None:
    name = path.name.casefold()
    try:
        if name == "package.json":
            data = json.loads(content)
            for key in ("dependencies", "devDependencies", "optionalDependencies"):
                dependencies = data.get(key, {})
                if isinstance(dependencies, dict):
                    signals["dependencies"].extend(dependencies)
        elif name == "requirements.txt":
            for line in content.splitlines():
                candidate = line.strip()
                if (
                    not candidate
                    or candidate.startswith(("#", "-"))
                    or "://" in candidate
                    or candidate.casefold().startswith("git+")
                ):
                    continue
                match = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)", candidate)
                if match:
                    signals["dependencies"].append(match.group(1))
        elif name == "pyproject.toml":
            section = ""
            collecting = False
            for line in content.splitlines():
                section_match = re.match(r"\s*\[([^\]]+)\]\s*$", line)
                if section_match:
                    section = section_match.group(1).strip().casefold()
                    collecting = False
                    continue
                if section == "tool.poetry.dependencies":
                    dependency = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*=", line)
                    if dependency and dependency.group(1).casefold() != "python":
                        signals["dependencies"].append(dependency.group(1))
                elif section in {"project", "project.optional-dependencies"}:
                    if not collecting and re.match(r"\s*dependencies\s*=", line):
                        collecting = True
                    if collecting:
                        signals["dependencies"].extend(
                            re.findall(r"""["']([A-Za-z0-9][A-Za-z0-9._-]*)""", line)
                        )
                        if "]" in line:
                            collecting = False
    except (json.JSONDecodeError, AttributeError):
        unknowns.append(f"{path.as_posix()}: dependency manifest could not be parsed.")


def discover(root: Path, relative_path: str = ".", excluded_paths: list[str] | None = None) -> dict:
    repository = root.resolve()
    requested = PurePosixPath(relative_path.replace("\\", "/"))
    if (
        requested.is_absolute()
        or PureWindowsPath(relative_path).drive
        or any(part == ".." for part in requested.parts)
    ):
        raise ValueError("APICM discovery path must be repository-relative without parent traversal.")
    target = (repository / relative_path).resolve()
    if not target.is_relative_to(repository):
        raise ValueError("APICM discovery path must resolve inside the repository.")
    if not target.is_dir():
        raise ValueError("APICM discovery path must be an existing directory.")
    configured_exclusions = _configured_exclusions(excluded_paths or [])
    files = []
    excluded = set()
    truncated = False
    for current, directories, filenames in os.walk(target, followlinks=False):
        current_path = Path(current)
        retained = []
        for directory in sorted(directories):
            candidate = current_path / directory
            relative = _relative(repository, candidate)
            reason = _exclusion_reason(relative, configured_exclusions)
            if candidate.is_symlink():
                reason = "symlink"
            if reason:
                excluded.add((relative, reason))
            else:
                retained.append(directory)
        directories[:] = retained
        for filename in sorted(filenames):
            candidate = current_path / filename
            relative = _relative(repository, candidate)
            reason = _exclusion_reason(relative, configured_exclusions)
            if candidate.is_symlink():
                reason = "symlink"
            if reason:
                excluded.add((relative, reason))
                continue
            if not candidate.is_file():
                continue
            files.append(relative)
            if len(files) > MAX_DISCOVERY_FILES:
                files.pop()
                truncated = True
                break
        if truncated:
            break
    files.sort()

    signals = {
        "technologies": [],
        "modules": [],
        "dependencies": [],
        "apis": [],
        "schemas": [],
        "integrations": [],
        "tests": [],
        "architecture": [],
        "imports": [],
        "python_symbols": [],
    }
    unknowns = []
    source_bytes = 0
    for relative in files:
        path = repository / PurePosixPath(relative)
        lowered = relative.casefold()
        basename = path.name
        folded_name = basename.casefold()
        if folded_name in MANIFEST_TECHNOLOGIES:
            signals["technologies"].append(MANIFEST_TECHNOLOGIES[folded_name])
        elif folded_name.endswith(".csproj"):
            signals["technologies"].append(".NET")
        elif path.suffix.casefold() == ".py":
            signals["technologies"].append("Python")
        if folded_name in {"dockerfile", "docker-compose.yml", "docker-compose.yaml"}:
            signals["architecture"].append("containerization")
        if ".github/workflows/" in lowered:
            signals["architecture"].append("GitHub Actions workflow")
        if path.name.casefold() == "pyproject.toml":
            signals["architecture"].append("Python project manifest")
        if any(part in {"test", "tests", "spec", "specs"} for part in PurePosixPath(relative).parts):
            signals["tests"].append(relative)
        if any(term in lowered for term in ("migration", "schema", "models")):
            signals["schemas"].append(relative)
        if any(term in lowered for term in ("integration", "client", "adapter")):
            signals["integrations"].append(relative)
        if path.suffix.casefold() == ".py":
            parts = PurePosixPath(relative).parts
            if len(parts) > 1:
                signals["modules"].append("/".join(parts[:-1]))
        if path.suffix.casefold() != ".py" and basename.casefold() not in {
            "package.json", "requirements.txt", "pyproject.toml",
        }:
            continue
        try:
            size = path.stat().st_size
            if size > MAX_SOURCE_FILE_BYTES or source_bytes + size > MAX_SOURCE_BYTES:
                unknowns.append(f"{relative}: content analysis skipped by the size limit.")
                continue
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unknowns.append(f"{relative}: content could not be read as bounded UTF-8 text.")
            continue
        source_bytes += size
        if path.suffix.casefold() == ".py":
            _python_evidence(relative, content, signals, unknowns)
        else:
            _manifest_evidence(path, content, signals, unknowns)

    for key in ("technologies", "modules", "dependencies", "imports", "architecture"):
        signals[key] = sorted(set(signals[key]), key=str.casefold)
    for key in ("apis", "python_symbols"):
        signals[key].sort(key=lambda item: (item["path"], item["line"], item["name"]))
    for key in ("schemas", "integrations", "tests"):
        signals[key] = sorted(set(signals[key]))
    return {
        "root": ".",
        "files": files,
        "file_count": len(files),
        "truncated": truncated,
        "mode": "static-local",
        "signals": signals,
        "excluded": [
            {"path": path, "reason": reason}
            for path, reason in sorted(excluded)
        ],
        "unknowns": sorted(unknowns),
    }


def validate_context_request(task: str, budget: int) -> None:
    if not isinstance(task, str) or not task.strip() or len(task) > 2000:
        raise ValueError("APICM task brief must contain 1 to 2000 characters.")
    if type(budget) is not int or budget < 1 or budget > MAX_CONTEXT_BUDGET:
        raise ValueError(f"APICM context budget must be between 1 and {MAX_CONTEXT_BUDGET}.")


def _context_token_estimate(records: list[dict], references: list[dict]) -> int:
    context = json.dumps(
        {"records": records, "references": references},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return math.ceil(len(context.encode("utf-8")) / 3)


def _bounded_context(
    task: str,
    budget: int,
    mode: str,
    candidates: list[tuple[str, dict, list[dict]]],
    warnings: list[str] | None = None,
) -> dict:
    validate_context_request(task, budget)
    records = []
    references = []
    omitted = {"records": 0, "references": 0}
    estimated_tokens = 0
    for kind, item, citations in candidates:
        if kind == "record":
            records.append(item)
            references.extend(citations)
        else:
            references.append(item)
        candidate_estimate = _context_token_estimate(records, references)
        if candidate_estimate > budget:
            if kind == "record":
                records.pop()
                if citations:
                    del references[-len(citations):]
                omitted["records"] += 1
            else:
                references.pop()
                omitted["references"] += 1
            continue
        estimated_tokens = candidate_estimate

    result_warnings = list(warnings or [])
    if omitted["records"] or omitted["references"]:
        result_warnings.append("Some ranked context was omitted to stay within the requested budget.")
    return {
        "task": task,
        "budget": budget,
        "estimated_tokens": estimated_tokens,
        "token_estimator": CONTEXT_TOKEN_ESTIMATOR,
        "mode": mode,
        "records": records,
        "references": references,
        "truncated": bool(omitted["records"] or omitted["references"]),
        "omissions": omitted,
        "warnings": result_warnings,
    }


def context_for_task(task: str, inventory: dict, budget: int = DEFAULT_CONTEXT_BUDGET) -> dict:
    validate_context_request(task, budget)
    terms = set(re.findall(r"[a-z0-9_]+", task.casefold()))
    ranked = []
    for path in inventory["files"]:
        path_terms = set(re.findall(r"[a-z0-9_]+", path.casefold()))
        matched = sorted(terms & path_terms)
        if matched:
            ranked.append({"path": path, "matched_terms": matched})
    ranked.sort(key=lambda result: (-len(result["matched_terms"]), result["path"]))
    candidates = [
        ("reference", reference, [])
        for reference in ranked[:MAX_CONTEXT_REFERENCES]
    ]
    result = _bounded_context(
        task,
        budget,
        "path-only",
        candidates,
        ["No accepted product-knowledge index was used; results contain path matches only."],
    )
    omitted_by_limit = max(0, len(ranked) - MAX_CONTEXT_REFERENCES)
    if omitted_by_limit:
        result["omissions"]["references"] += omitted_by_limit
        result["truncated"] = True
        result["warnings"].append("Path-reference limit omitted additional matches.")
    result["limit"] = MAX_CONTEXT_REFERENCES
    return result
