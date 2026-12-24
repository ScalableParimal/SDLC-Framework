"""Disposable local index for accepted APICM records."""

import ast
import hashlib
import datetime as dt
import json
import os
import re
import sqlite3
import tempfile
import time
from collections import deque
from pathlib import Path, PurePosixPath, PureWindowsPath

import apicm
from handover import HandoverError, git_read

INDEX_VERSION = 4
MAX_INDEXED_SOURCE_BYTES = 16 * 1024 * 1024
MAX_IMPACT_CANDIDATES = 100
MAX_UNRESOLVED_EDGES = 100
PROPOSAL_ID = re.compile(r"^AP-[A-F0-9]{20}$")
PROPOSAL_STATUSES = frozenset(
    {"pending", "accepting", "accepted", "rejected", "deferred", "superseded"}
)
PROPOSAL_TYPES = frozenset({"citation-refresh", "new-record", "repair"})
EMPTY_RECORD_HASH = hashlib.sha256(b"").hexdigest()
REPAIR_SUPERSEDED_REASON = "Superseded by an accepted repair proposal."
# A pending citation refresh also marks an invalidated record, so it can seed a repair.
REPAIR_SOURCE_TYPES = frozenset({None, "citation-refresh"})
QUERY_TOKEN = re.compile(r"[a-z0-9_]+", re.I)
SOURCE_SUFFIXES = frozenset({
    ".c", ".cc", ".cpp", ".cs", ".css", ".go", ".h", ".hpp", ".java", ".js",
    ".jsx", ".kt", ".kts", ".php", ".py", ".rb", ".rs", ".scala", ".sql",
    ".swift", ".ts", ".tsx", ".vue",
})
TEST_PATH_PARTS = frozenset({"test", "tests", "spec", "specs"})


def cache_path(repository: Path) -> Path:
    root = repository.resolve()
    worktree_id = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:20]
    target = root / ".sdlc" / "cache" / "apicm" / worktree_id / "index.sqlite3"
    if not target.resolve().is_relative_to(root):
        raise ValueError("APICM cache path must resolve inside this worktree.")
    return target


def _proposal_directory(repository: Path) -> Path:
    root = repository.resolve()
    directory = cache_path(root).parent / "proposals"
    if directory.is_symlink() or not directory.resolve().is_relative_to(root):
        raise ValueError("APICM proposal path must resolve inside this worktree.")
    return directory


def _is_source_or_test_path(relative: str) -> bool:
    path = PurePosixPath(relative)
    parts = [part.casefold() for part in path.parts]
    name = path.name.casefold()
    if parts and parts[0] in {"docs", "requirements"}:
        return False
    if path.suffix.casefold() in {".md", ".mdx", ".rst", ".txt"}:
        return False
    is_test = (
        any(part in TEST_PATH_PARTS for part in parts[:-1])
        or name.startswith("test_")
        or "_test." in name
        or ".test." in name
        or ".spec." in name
    )
    return is_test or path.suffix.casefold() in SOURCE_SUFFIXES


def _inventory_path_key(relative: str) -> str:
    return os.path.normcase(PurePosixPath(relative).as_posix())


def _inventory_fingerprint(path: Path, repository: Path, relative: str) -> str:
    if path.is_symlink():
        raise ValueError(f"APICM inventory path is a symlink: {relative}.")
    try:
        resolved = path.resolve()
        if not resolved.is_relative_to(repository):
            raise ValueError(f"APICM inventory path resolves outside the worktree: {relative}.")
        if not resolved.is_file():
            raise ValueError(f"APICM inventory path is not a regular file: {relative}.")
        digest = hashlib.sha256()
        with resolved.open("rb") as stream:
            for block in iter(lambda: stream.read(64 * 1024), b""):
                digest.update(block)
    except OSError as exc:
        raise ValueError(f"APICM inventory path could not be read: {relative}.") from exc
    return "sha256:" + digest.hexdigest()


def _requirement_fingerprint(requirement: dict) -> str:
    content = {
        key: requirement.get(key)
        for key in ("id", "title", "type", "priority", "source", "acceptance")
    }
    serialized = json.dumps(content, sort_keys=True, ensure_ascii=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _uncovered_inventory(
    repository: Path,
    excluded_paths: list[str],
    active_requirements: list[dict],
) -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    discovery = apicm.discover(repository, ".", excluded_paths)
    if discovery["truncated"]:
        raise ValueError(
            "APICM uncovered-evidence inventory exceeded the discovery file limit; "
            "no complete snapshot was recorded."
        )
    paths = {}
    for relative in discovery["files"]:
        if not _is_source_or_test_path(relative):
            continue
        paths[relative] = _inventory_fingerprint(
            repository / PurePosixPath(relative), repository, relative
        )
    requirements = {
        requirement["id"]: (
            requirement["title"],
            _requirement_fingerprint(requirement),
        )
        for requirement in active_requirements
    }
    return paths, requirements


def _write_json_atomic(path: Path, value: dict) -> None:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        temporary.replace(path)
    except OSError as exc:
        raise ValueError(f"APICM could not write local review data: {path.name}.") from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass


def _proposal_reason(reason: str) -> str:
    lowered = reason.casefold()
    if "excluded" in lowered:
        return "Cited evidence is excluded by current policy."
    if "relationship target" in lowered:
        return "A recorded relationship target is unresolved."
    if "fingerprint mismatch" in lowered or "evidence changed" in lowered:
        return "Cited evidence changed and no longer matches the accepted record."
    if "missing" in lowered:
        return "Cited evidence is missing."
    if "symlink" in lowered or "outside" in lowered:
        return "Cited evidence cannot be resolved safely inside the worktree."
    return "Cited evidence is stale or no longer indexable."


def _supersede_proposal(path: Path, proposal: dict, reason: str) -> None:
    if proposal["status"] != "pending":
        return
    proposal["status"] = "superseded"
    proposal["superseded_at"] = (
        dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    )
    proposal["superseded_reason"] = reason
    _write_json_atomic(path, proposal)


def _repairs_source(proposal: dict, source: dict) -> bool:
    return (
        proposal.get("type") == "repair"
        and proposal.get("source_proposal_id") == source["id"]
    )


def _citation_refresh_candidate(
    repository: Path,
    record: dict,
    excluded_paths: list[str],
    invalid_reason: str,
) -> tuple[dict, str] | None:
    root = repository.resolve()
    exclusions = apicm._configured_exclusions(excluded_paths)
    evidence = []
    changed = False

    for citation in record["evidence"]:
        relative = citation["path"]
        if apicm._exclusion_reason(relative, exclusions):
            return None

        source = root / PurePosixPath(relative)
        try:
            if source.is_symlink():
                return None
            resolved = source.resolve()
            if not resolved.is_relative_to(root) or not resolved.is_file():
                return None
            if resolved.stat().st_size > MAX_INDEXED_SOURCE_BYTES:
                return None
            content = bytearray()
            with resolved.open("rb") as stream:
                while True:
                    chunk = stream.read(64 * 1024)
                    if not chunk:
                        break
                    if len(content) + len(chunk) > MAX_INDEXED_SOURCE_BYTES:
                        return None
                    content.extend(chunk)
        except (OSError, RuntimeError):
            return None

        content = bytes(content)
        updated = dict(citation)
        old_fingerprint = citation.get("fingerprint")
        anchor = citation.get("anchor")
        if anchor:
            resolution = _resolve_anchor(relative, content, anchor)
            if resolution["status"] != "resolved":
                return None
            digest = _content_fingerprint(resolution["content"])
        else:
            digest = hashlib.sha256(content).hexdigest()
        if old_fingerprint is None:
            if not (
                invalid_reason.endswith(f": {relative}")
                and (
                    "evidence differs from cited Git revision" in invalid_reason
                    or "revision or evidence blob cannot be verified locally" in invalid_reason
                )
            ):
                return None
        elif old_fingerprint.casefold() == f"sha256:{digest}".casefold():
            evidence.append(updated)
            continue

        if anchor:
            updated["line"] = resolution["line_range"][0]
        else:
            try:
                lines = content.decode("utf-8").splitlines()
            except UnicodeDecodeError:
                return None
            symbol = citation.get("symbol")
            line = citation.get("line")
            if symbol:
                symbol_pattern = re.compile(
                    rf"(?<![\w]){re.escape(symbol)}(?![\w])"
                )
                symbol_lines = [
                    line_number
                    for line_number, text in enumerate(lines, start=1)
                    if symbol_pattern.search(text)
                ]
                if len(symbol_lines) != 1:
                    return None
                updated["line"] = symbol_lines[0]
            elif line is None or line > len(lines):
                return None

        updated["fingerprint"] = f"sha256:{digest}"
        updated.pop("revision", None)
        changed = True
        evidence.append(updated)

    if not changed:
        return None

    proposed_record = {**record, "evidence": evidence}
    evidence_hash, invalid_reason = _evidence_snapshot(
        root,
        proposed_record,
        excluded_paths,
        verify_revisions=True,
    )
    if invalid_reason:
        return None
    return proposed_record, evidence_hash


def _create_invalidation_proposals(
    repository: Path,
    invalidations: list[dict],
    loaded: list[tuple[str, dict, str]],
    excluded_paths: list[str],
    valid_record_ids: set[str],
    citation_refreshes: list[dict],
) -> list[str]:
    if not invalidations and not valid_record_ids and not citation_refreshes:
        return []
    root = repository.resolve()
    directory = _proposal_directory(root)
    directory.mkdir(parents=True, exist_ok=True)
    exclusions = apicm._configured_exclusions(excluded_paths)
    records = {record["id"]: (path, record) for path, record, _ in loaded}
    proposals = list_proposals(root)

    for proposal in proposals:
        if proposal["record_id"] in valid_record_ids:
            proposal_path, _ = _read_proposal(root, proposal["id"])
            _supersede_proposal(
                proposal_path,
                proposal,
                "Cited evidence again matches the accepted record.",
            )

    created = []
    citation_record_ids = set()
    for citation_refresh in citation_refreshes:
        source = records.get(citation_refresh["id"])
        if source is None:
            continue
        record_path, record = source
        citation_record_ids.add(record["id"])
        deferred_match = any(
            proposal["record_id"] == record["id"]
            and proposal["status"] == "deferred"
            and proposal.get("type") == "citation-refresh"
            and proposal["record_hash"] == citation_refresh["record_hash"]
            and proposal["evidence_hash"] == citation_refresh["evidence_hash"]
            for proposal in proposals
        )
        if deferred_match:
            continue
        pending = [
            proposal for proposal in proposals
            if proposal["record_id"] == record["id"] and proposal["status"] == "pending"
        ]
        accepting = any(
            proposal["record_id"] == record["id"] and proposal["status"] == "accepting"
            for proposal in proposals
        )
        if accepting:
            for duplicate in pending:
                duplicate_path, _ = _read_proposal(root, duplicate["id"])
                _supersede_proposal(
                    duplicate_path,
                    duplicate,
                    "Another proposal for this record is already being accepted.",
                )
            continue

        matching = [
            proposal for proposal in pending
            if proposal.get("type") == "citation-refresh"
            and proposal["record_hash"] == citation_refresh["record_hash"]
            and proposal["evidence_hash"] == citation_refresh["evidence_hash"]
        ]
        if matching:
            keeper = min(
                matching,
                key=lambda proposal: (proposal.get("created_at", ""), proposal["id"]),
            )
            for duplicate in pending:
                if duplicate["id"] != keeper["id"] and not _repairs_source(duplicate, keeper):
                    duplicate_path, _ = _read_proposal(root, duplicate["id"])
                    _supersede_proposal(
                        duplicate_path,
                        duplicate,
                        "Duplicate proposal for the same accepted record.",
                    )
            continue

        for obsolete in pending:
            obsolete_path, _ = _read_proposal(root, obsolete["id"])
            _supersede_proposal(
                obsolete_path,
                obsolete,
                "Superseded by a proposal for the current citation snapshot.",
            )

        identity = json.dumps(
            [
                "citation-refresh",
                citation_refresh["id"],
                citation_refresh["record_hash"],
                citation_refresh["evidence_hash"],
            ],
            ensure_ascii=True,
            separators=(",", ":"),
        )
        proposal_id = "AP-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20].upper()
        path = directory / f"{proposal_id}.json"
        if path.is_symlink():
            raise ValueError(f"APICM proposal path must not be a symlink: {proposal_id}.")
        if path.exists():
            _, existing = _read_proposal(root, proposal_id)
            if existing.get("record_hash") != citation_refresh["record_hash"]:
                raise ValueError(f"APICM proposal ID collision: {proposal_id}.")
            continue

        proposed_record = citation_refresh["proposed_record"]
        proposal = {
            "format_version": 1,
            "id": proposal_id,
            "type": "citation-refresh",
            "record_id": record["id"],
            "record_path": record_path,
            "record_hash": citation_refresh["record_hash"],
            "evidence_hash": citation_refresh["evidence_hash"],
            "reason": "Citation metadata changed; the accepted claim is unchanged and requires owner review.",
            "evidence_paths": sorted({item["path"] for item in proposed_record["evidence"]}),
            "current": {
                "claim": record["claim"],
                "freshness": record["freshness"],
                "source_revision": record["review"]["source_revision"],
                "evidence": record["evidence"],
            },
            "proposed": {
                "claim": record["claim"],
                "evidence": proposed_record["evidence"],
            },
            "invalidation_diagnostics": citation_refresh.get("diagnostics", []),
            "status": "pending",
            "created_at": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
            "review": None,
        }
        _write_json_atomic(path, proposal)
        created.append(proposal_id)
        proposals.append(proposal)

    for invalidation in invalidations:
        source = records.get(invalidation["id"])
        if source is None:
            continue
        record_path, record = source
        if record["id"] in citation_record_ids:
            continue
        if record["freshness"] != "current":
            continue
        reason = _proposal_reason(invalidation["reason"])
        deferred_match = any(
            proposal["record_id"] == record["id"]
            and proposal["status"] == "deferred"
            and proposal.get("type") != "citation-refresh"
            and proposal["record_hash"] == invalidation["record_hash"]
            and proposal["evidence_hash"] == invalidation["evidence_hash"]
            and proposal["reason"] == reason
            for proposal in proposals
        )
        if deferred_match:
            continue
        pending = [
            proposal for proposal in proposals
            if proposal["record_id"] == record["id"] and proposal["status"] == "pending"
        ]
        accepting = any(
            proposal["record_id"] == record["id"] and proposal["status"] == "accepting"
            for proposal in proposals
        )
        if accepting:
            for duplicate in pending:
                duplicate_path, _ = _read_proposal(root, duplicate["id"])
                _supersede_proposal(
                    duplicate_path,
                    duplicate,
                    "Another proposal for this record is already being accepted.",
                )
            continue
        matching = [
            proposal for proposal in pending
            if proposal["record_hash"] == invalidation["record_hash"]
            and proposal["evidence_hash"] == invalidation["evidence_hash"]
            and proposal["reason"] == reason
        ]
        if matching:
            keeper = min(
                matching,
                key=lambda proposal: (proposal.get("created_at", ""), proposal["id"]),
            )
            for duplicate in pending:
                if duplicate["id"] != keeper["id"] and not _repairs_source(duplicate, keeper):
                    duplicate_path, _ = _read_proposal(root, duplicate["id"])
                    _supersede_proposal(
                        duplicate_path,
                        duplicate,
                        "Duplicate proposal for the same accepted record.",
                    )
            continue

        for obsolete in pending:
            obsolete_path, _ = _read_proposal(root, obsolete["id"])
            _supersede_proposal(
                obsolete_path,
                obsolete,
                "Superseded by a proposal for the current evidence snapshot.",
            )

        created_at = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
        identity = json.dumps(
            [
                invalidation["id"],
                invalidation["record_hash"],
                invalidation["evidence_hash"],
                invalidation["reason"],
            ],
            ensure_ascii=True,
            separators=(",", ":"),
        )
        proposal_id = "AP-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:20].upper()
        path = directory / f"{proposal_id}.json"
        if path.is_symlink():
            raise ValueError(f"APICM proposal path must not be a symlink: {proposal_id}.")
        if path.exists():
            _, existing = _read_proposal(root, proposal_id)
            if existing.get("record_hash") != invalidation["record_hash"]:
                raise ValueError(f"APICM proposal ID collision: {proposal_id}.")
            continue
        evidence_paths = sorted({
            citation["path"]
            for citation in record["evidence"]
            if not apicm._exclusion_reason(citation["path"], exclusions)
        })
        proposal = {
            "format_version": 1,
            "id": proposal_id,
            "record_id": record["id"],
            "record_path": record_path,
            "record_hash": invalidation["record_hash"],
            "evidence_hash": invalidation["evidence_hash"],
            "reason": reason,
            "evidence_paths": evidence_paths,
            "current": {
                "claim": record["claim"],
                "freshness": record["freshness"],
                "source_revision": record["review"]["source_revision"],
            },
            "proposed": {"freshness": "stale"},
            "invalidation_diagnostics": invalidation.get("diagnostics", []),
            "status": "pending",
            "created_at": created_at,
            "review": None,
        }
        _write_json_atomic(path, proposal)
        created.append(proposal_id)
        proposals.append(proposal)
    return created


def _read_proposal(repository: Path, proposal_id: str) -> tuple[Path, dict]:
    if not isinstance(proposal_id, str) or not PROPOSAL_ID.fullmatch(proposal_id):
        raise ValueError("APICM proposal ID must match AP- followed by 20 uppercase hex characters.")
    directory = _proposal_directory(repository)
    path = directory / f"{proposal_id}.json"
    root = repository.resolve()
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
        raise ValueError(f"APICM proposal not found: {proposal_id}.")
    try:
        if path.stat().st_size > 64 * 1024:
            raise ValueError(f"APICM proposal exceeds the 64 KiB limit: {proposal_id}.")
        proposal = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"APICM proposal is not readable valid UTF-8 JSON: {proposal_id}.") from exc
    if (
        not isinstance(proposal, dict)
        or type(proposal.get("format_version")) is not int
        or proposal["format_version"] != 1
        or proposal.get("id") != proposal_id
        or proposal.get("status") not in PROPOSAL_STATUSES
        or not isinstance(proposal.get("record_id"), str)
        or not isinstance(proposal.get("record_path"), str)
        or not isinstance(proposal.get("record_hash"), str)
        or not isinstance(proposal.get("evidence_hash"), str)
        or not isinstance(proposal.get("reason"), str)
        or not isinstance(proposal.get("evidence_paths"), list)
        or not isinstance(proposal.get("current"), dict)
        or not isinstance(proposal.get("proposed"), dict)
        or (
            "invalidation_diagnostics" in proposal
            and not isinstance(proposal["invalidation_diagnostics"], list)
        )
        or (
            proposal.get("review") is not None
            and not isinstance(proposal.get("review"), dict)
        )
        or (
            proposal.get("status") == "superseded"
            and (
                not isinstance(proposal.get("superseded_at"), str)
                or not proposal["superseded_at"].strip()
                or not isinstance(proposal.get("superseded_reason"), str)
                or not proposal["superseded_reason"].strip()
            )
        )
        or (
            proposal.get("status") == "deferred"
            and (
                not isinstance(proposal.get("deferred_at"), str)
                or not proposal["deferred_at"].strip()
                or not isinstance(proposal.get("deferred_by"), str)
                or not proposal["deferred_by"].strip()
                or not isinstance(proposal.get("deferral_reason"), str)
                or not proposal["deferral_reason"].strip()
            )
        )
        or (
            "type" in proposal
            and proposal.get("type") not in PROPOSAL_TYPES
        )
        or (
            proposal.get("type") == "citation-refresh"
            and (
                not isinstance(proposal.get("current", {}).get("claim"), str)
                or proposal.get("current", {}).get("claim")
                != proposal.get("proposed", {}).get("claim")
                or not isinstance(proposal.get("current", {}).get("evidence"), list)
                or not isinstance(proposal.get("proposed", {}).get("evidence"), list)
            )
        )
    ):
        raise ValueError(f"APICM proposal has an invalid structure: {proposal_id}.")
    if proposal.get("type") in {"new-record", "repair"}:
        proposed_record = proposal["proposed"]
        errors = _draft_record_errors(proposed_record, root)
        evidence = proposed_record.get("evidence")
        expected_paths = sorted({
            citation["path"]
            for citation in evidence
            if isinstance(citation, dict) and isinstance(citation.get("path"), str)
        }) if isinstance(evidence, list) else []
        if (
            proposed_record.get("id") != proposal["record_id"]
            or proposed_record.get("freshness") != "current"
            or "review" in proposed_record
            or not re.fullmatch(r"[a-f0-9]{64}", proposal["record_hash"])
            or not re.fullmatch(r"[a-f0-9]{64}", proposal["evidence_hash"])
            or proposal["evidence_paths"] != expected_paths
            or errors
        ):
            details = "\n- ".join(errors)
            suffix = f"\n- {details}" if details else ""
            raise ValueError(
                f"APICM proposal has an invalid {proposal['type']} record{suffix}."
            )
        if proposal["type"] == "new-record":
            expected_path = f"docs/product-knowledge/records/{proposal['record_id']}.json"
            if (
                proposal["record_path"] != expected_path
                or proposal["record_hash"] != EMPTY_RECORD_HASH
                or not isinstance(proposal.get("created_by"), str)
                or not proposal["created_by"].strip()
            ):
                raise ValueError("APICM new-record proposal has invalid path or author metadata.")
        elif (
            not isinstance(proposal.get("source_proposal_id"), str)
            or not PROPOSAL_ID.fullmatch(proposal["source_proposal_id"])
            or not isinstance(proposal.get("created_by"), str)
            or not proposal["created_by"].strip()
            or not proposal["record_path"].startswith("docs/product-knowledge/records/")
            or "\\" in proposal["record_path"]
            or PurePosixPath(proposal["record_path"]).as_posix() != proposal["record_path"]
            or PurePosixPath(proposal["record_path"]).parent
            != PurePosixPath("docs/product-knowledge/records")
        ):
            raise ValueError("APICM repair proposal has invalid source or author metadata.")
        if proposal["status"] in {"accepting", "accepted"}:
            review = proposal.get("review")
            if (
                not isinstance(review, dict)
                or not isinstance(review.get("reviewer"), str)
                or not review["reviewer"].strip()
                or not isinstance(review.get("reviewed_at"), str)
                or not review["reviewed_at"].strip()
                or not re.fullmatch(
                    r"(?:[a-f0-9]{40}|[a-f0-9]{64})",
                    str(review.get("source_revision", "")),
                )
            ):
                raise ValueError("APICM accepted-record proposal has invalid review metadata.")
    return path, proposal


def _draft_record_errors(draft: dict, repository: Path) -> list[str]:
    if not isinstance(draft, dict) or "review" in draft:
        return ["draft must be a record object without accepted-review metadata"]
    candidate = {
        **draft,
        "review": {
            "status": "accepted",
            "reviewer": "draft-validation",
            "accepted_at": "2000-01-01T00:00:00Z",
            "source_revision": "draft-validation",
        },
    }
    return apicm.validate_record(candidate, repository, check_evidence=False)


def list_proposals(repository: Path, status: str | None = None) -> list[dict]:
    if status is not None and status not in PROPOSAL_STATUSES:
        raise ValueError(f"Unsupported APICM proposal status: {status}.")
    directory = _proposal_directory(repository)
    if not directory.exists() and not directory.is_symlink():
        return []
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("APICM proposal directory must be a regular in-worktree directory.")
    proposals = []
    for path in sorted(directory.iterdir(), key=lambda item: item.name.casefold()):
        if path.suffix.casefold() != ".json":
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"APICM proposal must be a regular file: {path.name}.")
        proposal_id = path.stem
        _, proposal = _read_proposal(repository, proposal_id)
        if status is None or proposal["status"] == status:
            proposals.append(proposal)
    return proposals


def proposal_summary(proposals: list[dict]) -> dict:
    by_kind = {}
    for proposal in proposals:
        kind = proposal.get("type") or "invalidation"
        by_kind[kind] = by_kind.get(kind, 0) + 1
    return {"total": len(proposals), "by_kind": dict(sorted(by_kind.items()))}


def show_proposal(repository: Path, proposal_id: str) -> dict:
    return _read_proposal(repository, proposal_id)[1]


def _configured_reviewer(settings: dict, reviewer: str) -> str:
    reviewer = reviewer.strip() if isinstance(reviewer, str) else ""
    owner = settings.get("owner")
    delegates = settings.get("delegates", [])
    if (
        not isinstance(owner, str)
        or not owner.strip()
        or not isinstance(delegates, list)
        or any(not isinstance(name, str) or not name.strip() for name in delegates)
    ):
        raise ValueError("APICM reviewer configuration must include an owner and valid delegates.")
    if not reviewer or reviewer not in {owner, *delegates}:
        raise ValueError("APICM proposal review requires the configured owner or a delegate.")
    return reviewer


def defer_proposal(
    repository: Path,
    proposal_id: str,
    reviewer: str,
    reason: str,
    settings: dict,
) -> dict:
    reviewer = _configured_reviewer(settings, reviewer)
    if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > 2000:
        raise ValueError("APICM proposal deferral requires a rationale of 1 to 2000 characters.")
    path, proposal = _read_proposal(repository, proposal_id)
    if proposal["status"] != "pending":
        raise ValueError(f"Only pending APICM proposals can be deferred; found {proposal['status']}.")
    proposal["status"] = "deferred"
    proposal["deferred_at"] = (
        dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    )
    proposal["deferred_by"] = reviewer
    proposal["deferral_reason"] = reason.strip()
    _write_json_atomic(path, proposal)
    return proposal


def _read_record_draft(repository: Path, relative_path: str) -> dict:
    if not isinstance(relative_path, str) or not relative_path.strip() or "\\" in relative_path:
        raise ValueError("APICM draft path must be a repository-relative JSON file.")
    relative = PurePosixPath(relative_path)
    if (
        relative.is_absolute()
        or PureWindowsPath(relative_path).drive
        or any(part in {"", ".", ".."} for part in relative.parts)
        or relative.as_posix() != relative_path
    ):
        raise ValueError("APICM draft path must be normalized and repository-relative.")
    root = repository.resolve()
    path = root / relative
    if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
        raise ValueError("APICM draft must be a regular in-worktree file.")
    try:
        draft = json.loads(_record_bytes(path).decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError("APICM draft must be valid UTF-8 JSON.") from exc
    if not isinstance(draft, dict):
        raise ValueError("APICM draft must be a JSON object.")
    return draft


def _accepted_records_directory(repository: Path, *, create: bool = False) -> Path:
    root = repository.resolve()
    relative = Path("docs/product-knowledge/records")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("APICM accepted records directory must not contain symlinks.")
    if create:
        current.mkdir(parents=True, exist_ok=True)
    resolved = current.resolve()
    if not resolved.is_relative_to(root) or (resolved.exists() and not resolved.is_dir()):
        raise ValueError("APICM accepted records directory must be an in-worktree directory.")
    return resolved


def _validate_record_draft(
    repository: Path, draft: dict, excluded_paths: list[str]
) -> str:
    errors = _draft_record_errors(draft, repository)
    if errors:
        raise ValueError("APICM draft record is invalid:\n- " + "\n- ".join(errors))
    if draft.get("freshness") != "current":
        raise ValueError("APICM draft record freshness must be current.")
    evidence_hash, invalid_reason = _evidence_snapshot(
        repository,
        draft,
        excluded_paths,
        verify_revisions=True,
    )
    if invalid_reason:
        raise ValueError(f"APICM draft citations are not current: {invalid_reason}")
    return evidence_hash


def _record_proposal_id(kind: str, identity: list[str]) -> str:
    serialized = json.dumps([kind, *identity], ensure_ascii=True, separators=(",", ":"))
    return "AP-" + hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:20].upper()


def _write_record_proposal(repository: Path, proposal: dict) -> dict:
    root = repository.resolve()
    directory = _proposal_directory(root)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{proposal['id']}.json"
    if path.is_symlink():
        raise ValueError(f"APICM proposal path must not be a symlink: {proposal['id']}.")
    if path.exists():
        _, existing = _read_proposal(root, proposal["id"])
        if (
            existing.get("type") != proposal["type"]
            or existing.get("record_hash") != proposal["record_hash"]
            or existing.get("proposed") != proposal["proposed"]
        ):
            raise ValueError(f"APICM proposal ID collision: {proposal['id']}.")
        return existing
    _write_json_atomic(path, proposal)
    return proposal


def create_record_proposal(
    repository: Path,
    draft_path: str,
    reviewer: str,
    settings: dict,
    excluded_paths: list[str] | None = None,
) -> dict:
    root = repository.resolve()
    reviewer = _configured_reviewer(settings, reviewer)
    excluded_paths = excluded_paths or []
    draft = _read_record_draft(root, draft_path)
    evidence_hash = _validate_record_draft(root, draft, excluded_paths)
    records_dir = Path("docs/product-knowledge/records")
    records_directory = _accepted_records_directory(root)
    loaded, _ = _load_records(root, records_dir)
    if any(record["id"] == draft["id"] for _, record, _ in loaded):
        raise ValueError(f"APICM record ID already exists: {draft['id']}.")
    record_path = f"{records_dir.as_posix()}/{draft['id']}.json"
    target_path = records_directory / f"{draft['id']}.json"
    if target_path.is_symlink() or target_path.exists():
        raise ValueError(f"APICM accepted record path already exists: {record_path}.")
    source_revision = _current_source_revision(root)
    draft_hash = hashlib.sha256(
        json.dumps(draft, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    proposal_id = _record_proposal_id("new-record", [draft["id"], draft_hash])
    created_at = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    proposal = {
        "format_version": 1,
        "id": proposal_id,
        "type": "new-record",
        "record_id": draft["id"],
        "record_path": record_path,
        "record_hash": EMPTY_RECORD_HASH,
        "evidence_hash": evidence_hash,
        "reason": "Draft new knowledge record; owner or delegate review is required.",
        "evidence_paths": sorted({citation["path"] for citation in draft["evidence"]}),
        "current": {"source_revision": source_revision},
        "proposed": draft,
        "status": "pending",
        "created_at": created_at,
        "created_by": reviewer,
        "review": None,
    }
    return _write_record_proposal(root, proposal)


def create_repair_proposal(
    repository: Path,
    source_proposal_id: str,
    draft_path: str,
    reviewer: str,
    settings: dict,
    excluded_paths: list[str] | None = None,
) -> dict:
    root = repository.resolve()
    reviewer = _configured_reviewer(settings, reviewer)
    excluded_paths = excluded_paths or []
    _, source_proposal = _read_proposal(root, source_proposal_id)
    if (
        source_proposal["status"] != "pending"
        or source_proposal.get("type") not in REPAIR_SOURCE_TYPES
    ):
        raise ValueError(
            "APICM repair requires a pending invalidation or citation-refresh proposal."
        )
    record_path, record_data, current = _load_proposal_record(root, source_proposal)
    current_hash = hashlib.sha256(record_data).hexdigest()
    if current_hash != source_proposal["record_hash"]:
        raise ValueError("Accepted record changed since invalidation; refresh before creating a repair.")
    _, invalid_reason = _evidence_snapshot(
        root, current, excluded_paths, verify_revisions=True
    )
    if not invalid_reason:
        raise ValueError("Accepted evidence is current; refresh before creating a repair.")

    draft = _read_record_draft(root, draft_path)
    evidence_hash = _validate_record_draft(root, draft, excluded_paths)
    if draft["id"] != current["id"]:
        raise ValueError("APICM repair draft must preserve the accepted record ID.")
    mutable_fields = {"claim", "evidence", "freshness"}
    for field in set(current) | set(draft):
        if field in mutable_fields or field == "review":
            continue
        if current.get(field) != draft.get(field):
            raise ValueError(f"APICM repair draft cannot change record field {field!r}.")
    if draft["claim"] == current["claim"] and draft["evidence"] == current["evidence"]:
        raise ValueError("APICM repair draft must correct the claim or citations.")

    relative_record_path = record_path.relative_to(root).as_posix()
    records_prefix = "docs/product-knowledge/records/"
    if (
        not relative_record_path.startswith(records_prefix)
        or not record_path.is_relative_to(_accepted_records_directory(root))
    ):
        raise ValueError("APICM repair target must be an accepted record under the records directory.")
    draft_hash = hashlib.sha256(
        json.dumps(draft, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    proposal_id = _record_proposal_id(
        "repair",
        [source_proposal_id, current["id"], current_hash, draft_hash],
    )
    created_at = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    proposal = {
        "format_version": 1,
        "id": proposal_id,
        "type": "repair",
        "record_id": current["id"],
        "record_path": relative_record_path,
        "record_hash": current_hash,
        "evidence_hash": evidence_hash,
        "reason": "Draft corrected claim or citations for an invalidated record.",
        "evidence_paths": sorted({citation["path"] for citation in draft["evidence"]}),
        "current": {
            "claim": current["claim"],
            "freshness": current["freshness"],
            "source_revision": current["review"]["source_revision"],
        },
        "proposed": draft,
        "source_proposal_id": source_proposal_id,
        "status": "pending",
        "created_at": created_at,
        "created_by": reviewer,
        "review": None,
    }
    return _write_record_proposal(root, proposal)


def _proposal_record_path(repository: Path, proposal: dict) -> Path:
    relative = proposal["record_path"]
    record_relative = PurePosixPath(relative)
    windows_record_path = PureWindowsPath(relative)
    if (
        not relative
        or "\\" in relative
        or record_relative.is_absolute()
        or not record_relative.parts
        or windows_record_path.drive
        or windows_record_path.is_absolute()
        or record_relative.as_posix() != relative
        or ".." in record_relative.parts
    ):
        raise ValueError("APICM proposal record path must be a normalized repository-relative path.")
    path = repository / record_relative
    if path.is_symlink() or not path.resolve().is_relative_to(repository):
        raise ValueError("APICM record path must resolve to a regular in-worktree file.")
    return path


def _load_proposal_record(repository: Path, proposal: dict) -> tuple[Path, bytes, dict]:
    path = _proposal_record_path(repository, proposal)
    try:
        data = _record_bytes(path)
        record = json.loads(data.decode("utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        raise ValueError(
            f"APICM accepted record is not readable: {proposal['record_id']}."
        ) from exc
    if not isinstance(record, dict) or record.get("id") != proposal["record_id"]:
        raise ValueError("APICM proposal no longer refers to its accepted record.")
    errors = apicm.validate_record(record, repository, check_evidence=False)
    if errors:
        raise ValueError("APICM accepted record is invalid:\n- " + "\n- ".join(errors))
    return path, data, record


def _accept_record_proposal(
    repository: Path,
    proposal_path: Path,
    proposal: dict,
    reviewer: str,
    reviewed_at: str,
    resuming: bool,
    settings: dict,
) -> dict:
    root = repository.resolve()
    previous_review = proposal.get("review") or {}
    source_revision = (
        previous_review.get("source_revision")
        if resuming else _current_source_revision(root)
    )
    if not isinstance(source_revision, str) or not re.fullmatch(
        r"(?:[a-f0-9]{40}|[a-f0-9]{64})", source_revision
    ):
        raise ValueError("APICM proposal acceptance has no valid source revision.")
    proposed = dict(proposal["proposed"])
    accepted_record = {
        **proposed,
        "review": {
            "status": "accepted",
            "reviewer": reviewer,
            "accepted_at": reviewed_at,
            "source_revision": source_revision,
        },
    }
    evidence_hash = _validate_record_draft(
        root, proposed, settings.get("excluded_paths", [])
    )
    if evidence_hash != proposal["evidence_hash"]:
        raise ValueError("APICM draft evidence changed since proposal creation.")
    errors = apicm.validate_record(accepted_record, root, check_evidence=True)
    if errors:
        raise ValueError("APICM proposed record is invalid:\n- " + "\n- ".join(errors))

    record_path = _proposal_record_path(root, proposal)
    already_applied = False
    if proposal["type"] == "new-record":
        if record_path.exists():
            try:
                record_data = _record_bytes(record_path)
                existing = json.loads(record_data.decode("utf-8"))
            except (UnicodeError, json.JSONDecodeError, ValueError) as exc:
                raise ValueError("APICM new-record target is not readable valid JSON.") from exc
            already_applied = bool(
                resuming
                and isinstance(existing, dict)
                and existing == accepted_record
                and existing.get("review", {}).get("reviewer") == reviewer
                and existing.get("review", {}).get("accepted_at") == reviewed_at
                and existing.get("review", {}).get("source_revision") == source_revision
            )
            if not already_applied:
                raise ValueError(
                    f"APICM accepted record path already exists: {proposal['record_path']}."
                )
        else:
            loaded, _ = _load_records(root, Path("docs/product-knowledge/records"))
            if any(record["id"] == proposal["record_id"] for _, record, _ in loaded):
                raise ValueError(f"APICM record ID already exists: {proposal['record_id']}.")
    else:
        record_path, record_data, current = _load_proposal_record(root, proposal)
        already_applied = bool(
            resuming
            and current == accepted_record
            and current.get("review", {}).get("reviewer") == reviewer
            and current.get("review", {}).get("accepted_at") == reviewed_at
            and current.get("review", {}).get("source_revision") == source_revision
        )
        if not already_applied and hashlib.sha256(record_data).hexdigest() != proposal["record_hash"]:
            raise ValueError("Accepted record changed since repair proposal creation.")
        source_id = proposal["source_proposal_id"]
        _, source_proposal = _read_proposal(root, source_id)
        source_is_pending = (
            source_proposal["status"] == "pending"
            and source_proposal.get("type") in REPAIR_SOURCE_TYPES
        )
        source_was_superseded = (
            already_applied
            and source_proposal["status"] == "superseded"
            and source_proposal.get("superseded_reason") == REPAIR_SUPERSEDED_REASON
        )
        if not source_is_pending and not source_was_superseded:
            raise ValueError("Source invalidation proposal is no longer pending.")

    if not resuming:
        proposal["status"] = "accepting"
        proposal["review"] = {
            "reviewer": reviewer,
            "reviewed_at": reviewed_at,
            "source_revision": source_revision,
        }
        _write_json_atomic(proposal_path, proposal)
    if not already_applied:
        if proposal["type"] == "new-record":
            records_directory = _accepted_records_directory(root, create=True)
            if not record_path.is_relative_to(records_directory):
                raise ValueError("APICM new-record target is outside the accepted records directory.")
        _write_json_atomic(record_path, accepted_record)

    refresh_index(
        root,
        Path("docs/product-knowledge/records"),
        settings.get("excluded_paths", []),
        propose_invalidations=False,
    )
    if proposal["type"] == "repair":
        source_path, source_proposal = _read_proposal(root, proposal["source_proposal_id"])
        _supersede_proposal(
            source_path,
            source_proposal,
            REPAIR_SUPERSEDED_REASON,
        )
    proposal["status"] = "accepted"
    proposal["review"] = {
        "reviewer": reviewer,
        "reviewed_at": reviewed_at,
        "source_revision": source_revision,
    }
    _write_json_atomic(proposal_path, proposal)
    return proposal


def review_proposal(
    repository: Path,
    proposal_id: str,
    action: str,
    reviewer: str,
    settings: dict,
    note: str = "",
) -> dict:
    if action not in {"accept", "reject"}:
        raise ValueError("APICM proposal action must be accept or reject.")
    if not isinstance(note, str):
        raise ValueError("APICM proposal review note must be text.")
    reviewer = _configured_reviewer(settings, reviewer)
    if action == "reject" and not note.strip():
        raise ValueError("Provide a non-empty reason when rejecting an APICM proposal.")

    root = repository.resolve()
    proposal_path, proposal = _read_proposal(root, proposal_id)
    if action == "accept" and proposal.get("type") == "citation-refresh":
        raise ValueError(
            "Citation-refresh proposals require the configured owner or delegate batch review."
        )
    if proposal["status"] not in {"pending", "accepting"}:
        raise ValueError(f"APICM proposal {proposal_id} is already {proposal['status']}.")
    if action == "reject" and proposal["status"] != "pending":
        raise ValueError("An APICM proposal acceptance already started and cannot be rejected.")
    reviewed_at = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    if action == "reject":
        proposal["status"] = "rejected"
        proposal["review"] = {
            "reviewer": reviewer,
            "reviewed_at": reviewed_at,
            "source_revision": proposal["current"].get("source_revision"),
            "note": note.strip(),
        }
        _write_json_atomic(proposal_path, proposal)
        return proposal

    resuming = proposal["status"] == "accepting"
    if resuming:
        previous_review = proposal.get("review") or {}
        if previous_review.get("reviewer") != reviewer:
            raise ValueError("Only the named reviewer can resume this APICM proposal acceptance.")
        reviewed_at = previous_review["reviewed_at"]

    if proposal.get("type") in {"new-record", "repair"}:
        return _accept_record_proposal(
            root,
            proposal_path,
            proposal,
            reviewer,
            reviewed_at,
            resuming,
            settings,
        )

    record_path, record_data, record = _load_proposal_record(root, proposal)
    current_hash = hashlib.sha256(record_data).hexdigest()
    already_applied = (
        resuming
        and record.get("freshness") == "stale"
        and isinstance(record.get("review"), dict)
        and record["review"].get("reviewer") == reviewer
        and record["review"].get("accepted_at") == reviewed_at
    )
    if current_hash != proposal["record_hash"] and not already_applied:
        raise ValueError("Accepted record changed since proposal creation; refresh before reviewing it.")
    if not resuming:
        proposal["status"] = "accepting"
        proposal["review"] = {
            "reviewer": reviewer,
            "reviewed_at": reviewed_at,
            "source_revision": proposal["current"].get("source_revision"),
        }
        _write_json_atomic(proposal_path, proposal)
    if not already_applied:
        record["freshness"] = "stale"
        record["review"] = {
            **record["review"],
            "reviewer": reviewer,
            "accepted_at": reviewed_at,
        }
        errors = apicm.validate_record(record, root, check_evidence=False)
        if errors:
            raise ValueError("APICM record cannot be marked stale:\n- " + "\n- ".join(errors))
        _write_json_atomic(record_path, record)

    proposal["status"] = "accepted"
    proposal["review"] = {
        "reviewer": reviewer,
        "reviewed_at": reviewed_at,
        "source_revision": proposal["current"].get("source_revision"),
    }
    _write_json_atomic(proposal_path, proposal)
    return proposal


def _citation_metadata_only(current: list, proposed: list) -> bool:
    if len(current) != len(proposed):
        return False
    allowed = {
        "path", "symbol", "line", "revision", "fingerprint",
        "evidence_type", "anchor",
    }
    changed = False
    for old, new in zip(current, proposed):
        if not isinstance(old, dict) or not isinstance(new, dict):
            return False
        if set(old) - allowed or set(new) - allowed:
            return False
        if old.get("evidence_type") != new.get("evidence_type"):
            return False
        if old != new:
            changed = True
    return changed


def _citation_proposal_candidate(
    repository: Path,
    proposal: dict,
    reviewer: str,
    excluded_paths: list[str],
) -> tuple[dict | None, str | None]:
    if proposal.get("type") != "citation-refresh":
        return None, "Proposal is not a citation-refresh item."
    if proposal.get("status") not in {"pending", "accepting"}:
        return None, f"Proposal status is {proposal.get('status')}."
    review = proposal.get("review") or {}
    if proposal["status"] == "accepting":
        if (
            not isinstance(review, dict)
            or not isinstance(review.get("reviewer"), str)
            or not review["reviewer"].strip()
            or not isinstance(review.get("reviewed_at"), str)
            or not review["reviewed_at"].strip()
            or not isinstance(review.get("source_revision"), str)
            or not re.fullmatch(
                r"(?:[a-f0-9]{40}|[a-f0-9]{64})", review["source_revision"]
            )
            or not isinstance(review.get("batch_id"), str)
            or not re.fullmatch(r"[A-F0-9]{20}", review["batch_id"])
        ):
            return None, "Proposal acceptance state is incomplete or invalid."
        if review["reviewer"] != reviewer:
            return None, "Another reviewer has already started accepting this proposal."

    try:
        record_path, record_data, record = _load_proposal_record(repository, proposal)
    except ValueError as exc:
        return None, str(exc)
    record_hash = hashlib.sha256(record_data).hexdigest()
    proposed_evidence = proposal["proposed"]["evidence"]
    record_review = record.get("review") or {}
    already_applied = (
        proposal["status"] == "accepting"
        and record.get("freshness") == "current"
        and record_review.get("reviewer") == reviewer
        and record_review.get("accepted_at") == review.get("reviewed_at")
        and record_review.get("source_revision") == review.get("source_revision")
        and record.get("evidence") == proposed_evidence
    )
    if not already_applied:
        if record_hash != proposal["record_hash"]:
            return None, "Accepted record changed since the batch preview."
        if (
            record.get("freshness") != "current"
            or record.get("claim") != proposal["current"]["claim"]
            or record.get("claim") != proposal["proposed"]["claim"]
            or record.get("evidence") != proposal["current"]["evidence"]
            or not _citation_metadata_only(record["evidence"], proposed_evidence)
        ):
            return None, "Accepted record or citation proposal no longer matches its preview."

    candidate_record = {**record, "evidence": proposed_evidence}
    errors = apicm.validate_record(candidate_record, repository, check_evidence=True)
    if errors:
        return None, "Proposed citation is no longer valid: " + "; ".join(errors)
    evidence_hash, invalid_reason = _evidence_snapshot(
        repository,
        candidate_record,
        excluded_paths,
        verify_revisions=True,
    )
    if invalid_reason:
        return None, f"Proposed evidence is stale: {invalid_reason}"
    if evidence_hash != proposal["evidence_hash"]:
        return None, "Cited evidence fingerprint changed since the batch preview."
    return {
        "record_path": record_path,
        "record": record,
        "already_applied": already_applied,
    }, None


def _citation_batch_id(reviewer: str, included: list[dict]) -> str:
    binding = {
        "reviewer": reviewer,
        "items": [
            {
                "id": item["id"],
                "type": item["type"],
                "record_id": item["record_id"],
                "record_path": item["record_path"],
                "record_hash": item["record_hash"],
                "evidence_hash": item["evidence_hash"],
                "claim": item["claim"],
                "current_evidence": item["current_evidence"],
                "proposed_evidence": item["proposed_evidence"],
                "status": item["status"],
                "review": item["review"],
            }
            for item in included
        ],
    }
    serialized = json.dumps(binding, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:20].upper()


def prepare_citation_batch(
    repository: Path,
    settings: dict,
    reviewer: str,
    excluded_ids: list[str] | None = None,
    excluded_paths: list[str] | None = None,
) -> dict:
    root = repository.resolve()
    reviewer = _configured_reviewer(settings, reviewer)
    if excluded_ids is None:
        excluded_ids = []
    if excluded_paths is None:
        excluded_paths = settings.get("excluded_paths", [])
    if not isinstance(excluded_ids, list) or any(
        not isinstance(item, str) or not item for item in excluded_ids
    ):
        raise ValueError("Batch exclusions must be proposal IDs.")
    if len(excluded_ids) != len(set(excluded_ids)):
        raise ValueError("A proposal ID cannot be excluded more than once.")

    proposals = list_proposals(root)
    by_id = {proposal["id"]: proposal for proposal in proposals}
    for proposal_id in excluded_ids:
        proposal = by_id.get(proposal_id)
        if (
            proposal is None
            or proposal.get("type") != "citation-refresh"
            or proposal.get("status") not in {"pending", "accepting"}
        ):
            raise ValueError(
                f"Excluded proposal is not a pending citation-refresh item: {proposal_id}."
            )

    included = []
    stale = []
    excluded_set = set(excluded_ids)
    for proposal in proposals:
        if (
            proposal.get("type") != "citation-refresh"
            or proposal.get("status") not in {"pending", "accepting"}
        ):
            continue
        if proposal["id"] in excluded_set:
            continue
        _, stale_reason = _citation_proposal_candidate(
            root, proposal, reviewer, excluded_paths
        )
        if stale_reason:
            stale.append({
                "id": proposal["id"],
                "record_id": proposal["record_id"],
                "reason": stale_reason,
            })
            continue
        included.append({
            "id": proposal["id"],
            "type": proposal["type"],
            "record_id": proposal["record_id"],
            "record_path": proposal["record_path"],
            "record_hash": proposal["record_hash"],
            "evidence_hash": proposal["evidence_hash"],
            "claim": proposal["proposed"]["claim"],
            "current_evidence": proposal["current"]["evidence"],
            "proposed_evidence": proposal["proposed"]["evidence"],
            "status": proposal["status"],
            "review": proposal.get("review"),
        })

    included.sort(key=lambda item: item["id"])
    stale.sort(key=lambda item: item["id"])
    excluded_ids = sorted(excluded_ids)
    return {
        "reviewer": reviewer,
        "batch_id": _citation_batch_id(reviewer, included),
        "included_ids": [item["id"] for item in included],
        "included": included,
        "stale": stale,
        "excluded_ids": excluded_ids,
    }


def _current_source_revision(repository: Path) -> str:
    try:
        revision = git_read(repository, "rev-parse", "HEAD").decode("ascii").strip()
    except (HandoverError, UnicodeError) as exc:
        raise ValueError("Current APICM source revision cannot be determined locally.") from exc
    if not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", revision):
        raise ValueError("Current APICM source revision is not a valid Git commit ID.")
    return revision


def apply_citation_batch(
    repository: Path,
    settings: dict,
    reviewer: str,
    preview: dict,
    excluded_paths: list[str] | None = None,
) -> dict:
    root = repository.resolve()
    reviewer = _configured_reviewer(settings, reviewer)
    if excluded_paths is None:
        excluded_paths = settings.get("excluded_paths", [])
    if (
        not isinstance(preview, dict)
        or preview.get("reviewer") != reviewer
        or not isinstance(preview.get("included"), list)
        or not isinstance(preview.get("included_ids"), list)
        or not isinstance(preview.get("excluded_ids"), list)
        or not isinstance(preview.get("stale"), list)
        or not isinstance(preview.get("batch_id"), str)
    ):
        raise ValueError("APICM citation batch preview is invalid.")
    if any(
        not isinstance(item, dict)
        or any(
            not isinstance(item.get(field), str) or not item[field]
            for field in (
                "id", "type", "record_id", "record_path", "record_hash",
                "evidence_hash", "claim", "status",
            )
        )
        or not isinstance(item.get("current_evidence"), list)
        or not isinstance(item.get("proposed_evidence"), list)
        for item in preview["included"]
    ):
        raise ValueError("APICM citation batch preview item is invalid.")
    expected_ids = [item.get("id") for item in preview["included"]]
    if (
        expected_ids != preview["included_ids"]
        or len(expected_ids) != len(set(expected_ids))
        or any(not isinstance(item, str) or not item for item in expected_ids)
        or preview.get("batch_id") != _citation_batch_id(reviewer, preview["included"])
    ):
        raise ValueError("APICM citation batch preview binding is invalid.")

    accepted = []
    stale = list(preview.get("stale", []))
    for expected in preview["included"]:
        proposal_id = expected["id"]
        proposal_path, proposal = _read_proposal(root, proposal_id)
        if (
            proposal.get("type") != expected.get("type")
            or proposal.get("record_id") != expected.get("record_id")
            or proposal.get("record_path") != expected.get("record_path")
            or proposal.get("record_hash") != expected.get("record_hash")
            or proposal.get("evidence_hash") != expected.get("evidence_hash")
            or proposal.get("status") != expected.get("status")
            or proposal.get("review") != expected.get("review")
            or proposal.get("current", {}).get("claim") != expected.get("claim")
            or proposal.get("proposed", {}).get("claim") != expected.get("claim")
            or proposal.get("current", {}).get("evidence")
            != expected.get("current_evidence")
            or proposal.get("proposed", {}).get("evidence")
            != expected.get("proposed_evidence")
        ):
            stale.append({
                "id": proposal_id,
                "record_id": proposal.get("record_id"),
                "reason": "Proposal changed since the batch preview.",
            })
            continue

        candidate, stale_reason = _citation_proposal_candidate(
            root, proposal, reviewer, excluded_paths
        )
        if stale_reason:
            stale.append({
                "id": proposal_id,
                "record_id": proposal["record_id"],
                "reason": stale_reason,
            })
            continue
        if candidate is None:
            raise ValueError(f"APICM citation candidate is unavailable: {proposal_id}.")

        review = proposal.get("review") or {}
        if candidate["already_applied"]:
            proposal["status"] = "accepted"
            proposal["review"] = {
                "reviewer": reviewer,
                "reviewed_at": review["reviewed_at"],
                "source_revision": review["source_revision"],
                "batch_id": review.get("batch_id", preview["batch_id"]),
            }
            _write_json_atomic(proposal_path, proposal)
            accepted.append({"id": proposal_id, "record_id": proposal["record_id"]})
            continue

        if proposal["status"] == "accepting":
            reviewed_at = review["reviewed_at"]
            source_revision = review["source_revision"]
            batch_id = review.get("batch_id", preview["batch_id"])
        else:
            reviewed_at = dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")
            source_revision = _current_source_revision(root)
            batch_id = preview["batch_id"]
            proposal["status"] = "accepting"
            proposal["review"] = {
                "reviewer": reviewer,
                "reviewed_at": reviewed_at,
                "source_revision": source_revision,
                "batch_id": batch_id,
            }
            _write_json_atomic(proposal_path, proposal)

        candidate, stale_reason = _citation_proposal_candidate(
            root, proposal, reviewer, excluded_paths
        )
        if stale_reason:
            proposal["status"] = "pending"
            proposal["review"] = None
            _write_json_atomic(proposal_path, proposal)
            stale.append({
                "id": proposal_id,
                "record_id": proposal["record_id"],
                "reason": stale_reason,
            })
            continue
        if candidate is None:
            raise ValueError(f"APICM citation candidate is unavailable: {proposal_id}.")

        record = candidate["record"]
        record["evidence"] = proposal["proposed"]["evidence"]
        record["freshness"] = "current"
        record["review"] = {
            "status": "accepted",
            "reviewer": reviewer,
            "accepted_at": reviewed_at,
            "source_revision": source_revision,
        }
        errors = apicm.validate_record(record, root, check_evidence=True)
        if errors:
            proposal["status"] = "pending"
            proposal["review"] = None
            _write_json_atomic(proposal_path, proposal)
            stale.append({
                "id": proposal_id,
                "record_id": proposal["record_id"],
                "reason": "Accepted citation record is invalid: " + "; ".join(errors),
            })
            continue
        if candidate is None:
            raise ValueError(f"APICM citation candidate is unavailable: {proposal_id}.")
        try:
            _write_json_atomic(candidate["record_path"], record)
        except ValueError as exc:
            raise ValueError(
                f"Batch stopped before updating accepted record {proposal_id}; "
                f"its proposal remains accepting and can be retried by {reviewer}."
            ) from exc

        proposal["status"] = "accepted"
        proposal["review"] = {
            "reviewer": reviewer,
            "reviewed_at": reviewed_at,
            "source_revision": source_revision,
            "batch_id": batch_id,
        }
        try:
            _write_json_atomic(proposal_path, proposal)
        except ValueError as exc:
            raise ValueError(
                f"Accepted record for {proposal_id} was written, but proposal finalization "
                f"failed; rerun the batch as {reviewer} to resume."
            ) from exc
        accepted.append({"id": proposal_id, "record_id": proposal["record_id"]})

    stale.sort(key=lambda item: item["id"])
    return {
        "reviewer": reviewer,
        "batch_id": preview["batch_id"],
        "accepted": accepted,
        "stale": stale,
        "excluded_ids": preview["excluded_ids"],
    }


def fts5_available() -> bool:
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute("CREATE VIRTUAL TABLE apicm_probe USING fts5(content)")
        return True
    except sqlite3.OperationalError:
        return False
    finally:
        connection.close()


def _record_search_text(record: dict) -> str:
    fields = [
        record["id"],
        record["category"],
        record["claim"],
        record["certainty"],
        record["freshness"],
        record["verification"],
        " ".join(record["requirement_ids"]),
        " ".join(record["adr_ids"]),
        " ".join(
            f"{item['record_id']} {item['relation']}"
            for item in record["relationships"]
        ),
        " ".join(
            f"{item['path']} {item.get('symbol', '')} "
            f"{(item.get('anchor') or {}).get('locator', '')} "
            f"{item['evidence_type']}"
            for item in record["evidence"]
        ),
    ]
    return " ".join(fields)


def _record_bytes(path: Path) -> bytes:
    try:
        if path.stat().st_size > apicm.MAX_RECORD_BYTES:
            raise ValueError(f"{path.name}: record exceeds the 1 MiB validation limit.")
        return path.read_bytes()
    except OSError as exc:
        raise ValueError(f"{path.name}: record could not be read.") from exc


def _content_fingerprint(content: bytes) -> str:
    if b"\0" not in content:
        content = content.replace(b"\r\n", b"\n")
    return hashlib.sha256(content).hexdigest()


def _resolve_anchor(relative: str, content: bytes, anchor: dict) -> dict:
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return {
            "status": "unsupported",
            "exists": None,
            "resolves_uniquely": None,
            "line_range": None,
        }

    kind = anchor["kind"]
    locator = anchor["locator"]
    if kind == "symbol":
        if Path(relative).suffix.casefold() != ".py":
            return {
                "status": "unsupported",
                "exists": None,
                "resolves_uniquely": None,
                "line_range": None,
            }
        try:
            tree = ast.parse(text, filename=relative)
        except SyntaxError:
            return {
                "status": "unsupported",
                "exists": None,
                "resolves_uniquely": None,
                "line_range": None,
            }
        lines = text.splitlines(keepends=True)
        matches = []

        class SymbolVisitor(ast.NodeVisitor):
            def __init__(self):
                self.scope = []

            def _visit_definition(self, node):
                name = self.scope + [node.name]
                if ".".join(name) == locator:
                    decorators = [
                        decorator.lineno for decorator in node.decorator_list
                    ]
                    start_line = min([node.lineno, *decorators])
                    end_line = getattr(node, "end_lineno", None)
                    if end_line is not None:
                        matches.append((start_line, end_line))
                self.scope.append(node.name)
                self.generic_visit(node)
                self.scope.pop()

            def visit_FunctionDef(self, node):
                self._visit_definition(node)

            def visit_AsyncFunctionDef(self, node):
                self._visit_definition(node)

            def visit_ClassDef(self, node):
                self._visit_definition(node)

        visitor = SymbolVisitor()
        visitor.visit(tree)
        if not matches:
            return {
                "status": "missing",
                "exists": False,
                "resolves_uniquely": False,
                "line_range": None,
            }
        if len(matches) != 1:
            return {
                "status": "ambiguous",
                "exists": True,
                "resolves_uniquely": False,
                "line_range": None,
            }
        start_line, end_line = matches[0]
        selected = "".join(lines[start_line - 1:end_line]).encode("utf-8")
        return {
            "status": "resolved",
            "exists": True,
            "resolves_uniquely": True,
            "line_range": [start_line, end_line],
            "content": selected,
        }

    if kind == "section":
        if Path(relative).suffix.casefold() != ".md":
            return {
                "status": "unsupported",
                "exists": None,
                "resolves_uniquely": None,
                "line_range": None,
            }
        lines = text.splitlines(keepends=True)
        headings = []
        fence_character = None
        fence_length = 0
        for index, line in enumerate(lines):
            fence = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
            if fence_character is not None:
                if (
                    fence
                    and fence.group(1)[0] == fence_character
                    and len(fence.group(1)) >= fence_length
                ):
                    fence_character = None
                    fence_length = 0
                continue
            if fence:
                fence_character = fence.group(1)[0]
                fence_length = len(fence.group(1))
                continue
            heading = re.match(r"^\s{0,3}(#{1,6})[ \t]+(.+?)\s*#*\s*$", line)
            if heading:
                headings.append({
                    "index": index,
                    "level": len(heading.group(1)),
                    "title": heading.group(2).strip(),
                })

        paths = []
        stack = []
        for heading in headings:
            while stack and stack[-1]["level"] >= heading["level"]:
                stack.pop()
            paths.append((" > ".join(
                [item["title"] for item in stack] + [heading["title"]]
            ), heading))
            stack.append(heading)
        matches = [heading for path, heading in paths if path == locator]
        if not matches:
            return {
                "status": "missing",
                "exists": False,
                "resolves_uniquely": False,
                "line_range": None,
            }
        if len(matches) != 1:
            return {
                "status": "ambiguous",
                "exists": True,
                "resolves_uniquely": False,
                "line_range": None,
            }
        heading = matches[0]
        end_index = len(lines)
        for following in headings:
            if (
                following["index"] > heading["index"]
                and following["level"] <= heading["level"]
            ):
                end_index = following["index"]
                break
        start_line = heading["index"] + 1
        end_line = end_index
        selected = "".join(lines[heading["index"]:end_index]).encode("utf-8")
        return {
            "status": "resolved",
            "exists": True,
            "resolves_uniquely": True,
            "line_range": [start_line, end_line],
            "content": selected,
        }

    return {
        "status": "unsupported",
        "exists": None,
        "resolves_uniquely": None,
        "line_range": None,
    }


def _records_directory(repository: Path, records_dir: Path) -> Path:
    root = repository.resolve()
    normalized = records_dir.as_posix().replace("\\", "/")
    relative = PurePosixPath(normalized)
    windows = PureWindowsPath(normalized)
    if (
        records_dir.is_absolute()
        or records_dir.anchor
        or windows.drive
        or windows.root
        or any(part == ".." for part in relative.parts)
    ):
        raise ValueError("APICM records path must be repository-relative without parent traversal.")
    resolved = (root / records_dir).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("APICM records path must resolve inside this worktree.")
    return resolved


def _load_records(
    repository: Path, records_dir: Path
) -> tuple[list[tuple[str, dict, str]], dict[str, list[str]]]:
    root = repository.resolve()
    records_path = _records_directory(root, records_dir)
    if not records_path.exists():
        return [], {}
    if not records_path.is_dir():
        raise ValueError("APICM records path must resolve to an in-worktree directory.")
    files = sorted(
        (path for path in records_path.iterdir() if path.suffix.casefold() == ".json"),
        key=lambda path: path.name.casefold(),
    )
    loaded = []
    errors = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        if path.is_symlink() or not path.is_file():
            errors.append(f"{relative}: record must be a regular file, not a symlink.")
            continue
        try:
            data = _record_bytes(path)
            record = json.loads(data.decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError, ValueError) as exc:
            errors.append(f"{relative}: {exc}")
            continue
        record_errors = apicm.validate_record(record, root, check_evidence=False)
        errors.extend(f"{relative}: {message}" for message in record_errors)
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            loaded.append((relative, record, hashlib.sha256(data).hexdigest()))

    record_ids = set()
    for relative, record, _ in loaded:
        if record["id"] in record_ids:
            errors.append(f"{relative}: duplicate record id {record['id']!r}.")
        record_ids.add(record["id"])
    if errors:
        raise ValueError("Invalid APICM records:\n- " + "\n- ".join(errors))
    missing_relationships = {}
    for _, record, _ in loaded:
        missing = []
        for relationship in record.get("relationships", []):
            if isinstance(relationship, dict) and relationship.get("record_id") not in record_ids:
                missing.append(relationship["record_id"])
        if missing:
            missing_relationships[record["id"]] = sorted(set(missing))
    return loaded, missing_relationships


def _anchor_diagnostic(
    index: int,
    relative: str,
    anchor: dict,
    *,
    status: str,
    exists: bool | None,
    resolves_uniquely: bool | None,
    line_range: list[int] | None = None,
) -> dict:
    return {
        "citation_index": index,
        "path": relative,
        "anchor": dict(anchor),
        "status": status,
        "exists": exists,
        "resolves_uniquely": resolves_uniquely,
        "line_range": line_range,
    }


def _evidence_snapshot(
    repository: Path,
    record: dict,
    excluded_paths: list[str],
    *,
    verify_revisions: bool = True,
    diagnostics: list[dict] | None = None,
) -> tuple[str, str | None]:
    root = repository.resolve()
    exclusions = apicm._configured_exclusions(excluded_paths)
    evidence_fingerprints = []
    for index, citation in enumerate(record["evidence"]):
        relative = citation["path"]
        anchor = citation.get("anchor")
        reason = apicm._exclusion_reason(relative, exclusions)
        if reason:
            if anchor and diagnostics is not None:
                diagnostics.append(_anchor_diagnostic(
                    index,
                    relative,
                    anchor,
                    status="excluded",
                    exists=None,
                    resolves_uniquely=None,
                ))
            return "", f"evidence path is excluded ({reason}): {relative}"
        source = root / PurePosixPath(relative)
        declared = citation.get("fingerprint", "")
        current_content = (
            bytearray()
            if anchor or (verify_revisions and not declared)
            else None
        )
        try:
            if source.is_symlink():
                if anchor and diagnostics is not None:
                    diagnostics.append(_anchor_diagnostic(
                        index,
                        relative,
                        anchor,
                        status="unavailable",
                        exists=None,
                        resolves_uniquely=None,
                    ))
                return "", f"evidence path is a symlink: {relative}"
            resolved = source.resolve()
            if not resolved.is_relative_to(root):
                if anchor and diagnostics is not None:
                    diagnostics.append(_anchor_diagnostic(
                        index,
                        relative,
                        anchor,
                        status="unavailable",
                        exists=None,
                        resolves_uniquely=None,
                    ))
                return "", f"evidence path resolves outside the worktree: {relative}"
            if not resolved.is_file():
                if anchor and diagnostics is not None:
                    diagnostics.append(_anchor_diagnostic(
                        index,
                        relative,
                        anchor,
                        status="missing",
                        exists=False,
                        resolves_uniquely=False,
                    ))
                return "", f"evidence file is missing: {relative}"
            if resolved.stat().st_size > MAX_INDEXED_SOURCE_BYTES:
                if anchor and diagnostics is not None:
                    diagnostics.append(_anchor_diagnostic(
                        index,
                        relative,
                        anchor,
                        status="unsupported",
                        exists=None,
                        resolves_uniquely=None,
                    ))
                return "", f"evidence file exceeds the fingerprint limit: {relative}"
            digest = hashlib.sha256()
            total = 0
            with resolved.open("rb") as stream:
                while True:
                    chunk = stream.read(64 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_INDEXED_SOURCE_BYTES:
                        if anchor and diagnostics is not None:
                            diagnostics.append(_anchor_diagnostic(
                                index,
                                relative,
                                anchor,
                                status="unsupported",
                                exists=None,
                                resolves_uniquely=None,
                            ))
                        return "", f"evidence file exceeds the fingerprint limit: {relative}"
                    digest.update(chunk)
                    if current_content is not None:
                        current_content.extend(chunk)
        except (OSError, RuntimeError):
            if anchor and diagnostics is not None:
                        diagnostics.append(_anchor_diagnostic(
                            index,
                            relative,
                            anchor,
                            status="unavailable",
                            exists=None,
                            resolves_uniquely=None,
                        ))
            return "", f"evidence file cannot be fingerprinted safely: {relative}"
        source_bytes = bytes(current_content) if current_content is not None else None
        resolution = (
            _resolve_anchor(relative, source_bytes, anchor)
            if anchor and source_bytes is not None
            else None
        )
        if anchor and resolution["status"] != "resolved":
            if diagnostics is not None:
                        diagnostics.append(_anchor_diagnostic(
                            index,
                            relative,
                            anchor,
                            status=resolution["status"],
                            exists=resolution["exists"],
                            resolves_uniquely=resolution["resolves_uniquely"],
                            line_range=resolution["line_range"],
                        ))
            return (
                        "",
                        f"anchored evidence {resolution['status']}: "
                        f"{relative}#{anchor['locator']}",
            )
        fingerprint = (
            _content_fingerprint(resolution["content"])
            if resolution is not None
            else digest.hexdigest()
        )
        match = re.fullmatch(r"sha256:([a-fA-F0-9]{64})", declared)
        if declared and not match:
            if anchor and diagnostics is not None:
                        diagnostics.append(_anchor_diagnostic(
                            index,
                            relative,
                            anchor,
                            status="invalid-fingerprint",
                            exists=True,
                            resolves_uniquely=True,
                            line_range=resolution["line_range"],
                        ))
            return "", f"invalid SHA-256 citation fingerprint: {relative}"
        if match and match.group(1).casefold() != fingerprint:
            if anchor and diagnostics is not None:
                        diagnostics.append(_anchor_diagnostic(
                            index,
                            relative,
                            anchor,
                            status="changed",
                            exists=True,
                            resolves_uniquely=True,
                            line_range=resolution["line_range"],
                        ))
            return "", f"citation fingerprint mismatch: {relative}"
        if not match and verify_revisions:
            revision = citation.get("revision", "")
            if not isinstance(revision, str) or not revision.strip() or revision.startswith("-"):
                return "", f"cited Git revision is invalid: {relative}"
            try:
                commit = git_read(
                    root, "rev-parse", "--verify", f"{revision}^{{commit}}"
                ).decode("ascii").strip()
                if not re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", commit):
                    return "", f"cited Git revision could not be resolved: {relative}"
                prefix = os.fsdecode(
                    git_read(root, "rev-parse", "--show-prefix").rstrip(b"\r\n")
                ).replace("\\", "/").strip("/")
                git_path = f"{prefix}/{relative}" if prefix else relative
                blob_spec = f"{commit}:{git_path}"
                blob_size = int(
                    git_read(root, "cat-file", "-s", blob_spec).decode("ascii").strip()
                )
                if blob_size > MAX_INDEXED_SOURCE_BYTES:
                    if anchor and diagnostics is not None:
                        diagnostics.append(_anchor_diagnostic(
                            index,
                            relative,
                            anchor,
                            status="unsupported",
                            exists=None,
                            resolves_uniquely=None,
                        ))
                    return "", f"cited Git evidence exceeds the fingerprint limit: {relative}"
                committed_content = git_read(root, "cat-file", "blob", blob_spec)
            except (HandoverError, UnicodeError, ValueError):
                if anchor and diagnostics is not None:
                    diagnostics.append(_anchor_diagnostic(
                        index,
                        relative,
                        anchor,
                        status="unavailable",
                        exists=None,
                        resolves_uniquely=None,
                    ))
                return "", f"cited Git revision or evidence blob cannot be verified locally: {relative}"
            if source_bytes is None:
                return "", f"current evidence could not be verified against Git: {relative}"
            committed_resolution = (
                _resolve_anchor(relative, committed_content, anchor)
                if anchor
                else None
            )
            if anchor and committed_resolution["status"] != "resolved":
                if diagnostics is not None:
                    diagnostics.append(_anchor_diagnostic(
                        index,
                        relative,
                        anchor,
                        status=committed_resolution["status"],
                        exists=committed_resolution["exists"],
                        resolves_uniquely=committed_resolution["resolves_uniquely"],
                        line_range=resolution["line_range"],
                    ))
                return (
                    "",
                    f"cited Git anchor {committed_resolution['status']}: "
                    f"{relative}#{anchor['locator']}",
                )
            current_fingerprint = (
                _content_fingerprint(resolution["content"])
                if resolution is not None
                else _content_fingerprint(source_bytes)
            )
            committed_fingerprint = (
                _content_fingerprint(committed_resolution["content"])
                if committed_resolution is not None
                else _content_fingerprint(committed_content)
            )
            if committed_fingerprint != current_fingerprint:
                if anchor and diagnostics is not None:
                    diagnostics.append(_anchor_diagnostic(
                        index,
                        relative,
                        anchor,
                        status="changed",
                        exists=True,
                        resolves_uniquely=True,
                        line_range=resolution["line_range"],
                    ))
                return "", f"current evidence differs from cited Git revision: {relative}"
        if anchor:
            if diagnostics is not None:
                diagnostics.append(_anchor_diagnostic(
                    index,
                    relative,
                    anchor,
                    status="current",
                    exists=True,
                    resolves_uniquely=True,
                    line_range=resolution["line_range"],
                ))
            evidence_fingerprints.append((
                relative,
                anchor["kind"],
                anchor["locator"],
                fingerprint,
            ))
        else:
            evidence_fingerprints.append((relative, fingerprint))
    serialized = json.dumps(evidence_fingerprints, ensure_ascii=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest(), None


def _create_schema(connection: sqlite3.Connection, use_fts5: bool) -> None:
    connection.execute(
        "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS records ("
        "id TEXT PRIMARY KEY, path TEXT NOT NULL, record_hash TEXT NOT NULL, "
        "evidence_hash TEXT NOT NULL, search_text TEXT NOT NULL, payload TEXT NOT NULL, "
        "valid INTEGER NOT NULL, invalid_reason TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS evidence_inventory ("
        "path TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)"
    )
    connection.execute(
        "CREATE TABLE IF NOT EXISTS requirement_inventory ("
        "id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)"
    )
    if use_fts5:
        connection.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS records_fts "
            "USING fts5(record_id UNINDEXED, search_text, tokenize='unicode61')"
        )
    else:
        connection.execute("DROP TABLE IF EXISTS records_fts")


def refresh_index(
    repository: Path,
    records_dir: Path,
    excluded_paths: list[str] | None = None,
    *,
    force_fallback: bool = False,
    propose_invalidations: bool = False,
    track_uncovered: bool = False,
    active_requirements: list[dict] | None = None,
) -> dict:
    root = repository.resolve()
    records_path = _records_directory(root, records_dir)
    cache = cache_path(root)
    if not records_path.exists() and not cache.exists():
        raise ValueError(f"APICM records directory does not exist: {records_dir.as_posix()}.")
    loaded, missing_relationships = _load_records(root, records_dir)
    excluded_paths = excluded_paths or []
    try:
        policy = json.dumps(
            {
                "index_version": INDEX_VERSION,
                "record_format": 1,
                "excluded_paths": list(apicm._configured_exclusions(excluded_paths)),
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    except ValueError:
        raise
    policy_hash = hashlib.sha256(policy.encode("utf-8")).hexdigest()
    use_fts5 = not force_fallback and fts5_available()
    mode = "fts5" if use_fts5 else "standard-library"
    current_inventory = {}
    current_requirements = {}
    if track_uncovered:
        if active_requirements is None:
            raise ValueError(
                "APICM uncovered-evidence inventory requires the active requirement set."
            )
        current_inventory, current_requirements = _uncovered_inventory(
            root, excluded_paths, active_requirements
        )
    cache.parent.mkdir(parents=True, exist_ok=True)
    if not cache.resolve().is_relative_to(root):
        raise ValueError("APICM cache path must resolve inside this worktree.")

    updated = unchanged = removed = invalidated = 0
    invalidations = []
    anchor_diagnostics = []
    proposal_candidates = []
    citation_refreshes = []
    valid_record_ids = set()
    connection = sqlite3.connect(cache)
    try:
        _create_schema(connection, use_fts5)
        old_meta = dict(connection.execute("SELECT key, value FROM meta"))
        connection.execute("BEGIN")
        if old_meta.get("root") and old_meta["root"] != str(root):
            raise ValueError("APICM index belongs to a different worktree.")
        row_count = connection.execute("SELECT COUNT(*) FROM records").fetchone()[0]
        if old_meta.get("index_version") != str(INDEX_VERSION):
            connection.execute("DELETE FROM records")
            connection.execute("DELETE FROM evidence_inventory")
            connection.execute("DELETE FROM requirement_inventory")
            connection.execute("DELETE FROM meta")
            if use_fts5:
                connection.execute("DELETE FROM records_fts")
            old_meta = {}
        old_mode = old_meta.get("search_mode")
        mode_changed = old_mode != mode and (old_mode is not None or row_count > 0)
        if mode_changed and use_fts5:
            connection.execute("DELETE FROM records_fts")
        policy_changed = bool(
            old_meta.get("policy_hash") and old_meta["policy_hash"] != policy_hash
        )
        current_ids = {record["id"] for _, record, _ in loaded}
        existing = {
            row[0]: {
                "path": row[1],
                "record_hash": row[2],
                "evidence_hash": row[3],
                "valid": bool(row[4]),
                "invalid_reason": row[5],
            }
            for row in connection.execute(
                "SELECT id, path, record_hash, evidence_hash, valid, invalid_reason FROM records"
            )
        }
        uncovered_candidates = None
        if track_uncovered:
            previous_inventory = dict(
                connection.execute("SELECT path, fingerprint FROM evidence_inventory")
            )
            previous_requirements = dict(
                connection.execute("SELECT id, fingerprint FROM requirement_inventory")
            )
            first_inventory = old_meta.get("inventory_initialized") != "1"
            cited_paths = {
                _inventory_path_key(citation["path"])
                for _, record, _ in loaded
                for citation in record["evidence"]
            }
            covered_requirements = {
                requirement_id
                for _, record, _ in loaded
                for requirement_id in record["requirement_ids"]
            }
            uncovered_paths = []
            for path, fingerprint in sorted(current_inventory.items()):
                previous = previous_inventory.get(path)
                change = (
                    "first-seen" if first_inventory
                    else "added" if previous is None
                    else "changed" if previous != fingerprint
                    else None
                )
                if change and _inventory_path_key(path) not in cited_paths:
                    uncovered_paths.append({"path": path, "change": change})
            uncovered_requirements = []
            for requirement_id, (title, fingerprint) in sorted(current_requirements.items()):
                previous = previous_requirements.get(requirement_id)
                change = (
                    "first-seen" if first_inventory
                    else "added" if previous is None
                    else "changed" if previous != fingerprint
                    else None
                )
                if change and requirement_id not in covered_requirements:
                    uncovered_requirements.append({
                        "id": requirement_id,
                        "title": title,
                        "change": change,
                    })
            uncovered_candidates = {
                "paths": uncovered_paths,
                "requirements": uncovered_requirements,
                "first_inventory": first_inventory,
            }
            connection.execute("DELETE FROM evidence_inventory")
            connection.executemany(
                "INSERT INTO evidence_inventory (path, fingerprint) VALUES (?, ?)",
                sorted(current_inventory.items()),
            )
            connection.execute("DELETE FROM requirement_inventory")
            connection.executemany(
                "INSERT INTO requirement_inventory (id, fingerprint) VALUES (?, ?)",
                sorted(
                    (requirement_id, values[1])
                    for requirement_id, values in current_requirements.items()
                ),
            )
            connection.execute(
                "INSERT INTO meta (key, value) VALUES ('inventory_initialized', '1') "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value"
            )
        for stale_id in sorted(set(existing) - current_ids):
            connection.execute("DELETE FROM records WHERE id = ?", (stale_id,))
            if use_fts5:
                connection.execute("DELETE FROM records_fts WHERE record_id = ?", (stale_id,))
            removed += 1

        for source_path, record, record_hash in loaded:
            previous = existing.get(record["id"])
            verify_revisions = bool(
                not previous or previous["record_hash"] != record_hash
            )
            citation_diagnostics = []
            evidence_hash, invalid_reason = _evidence_snapshot(
                root,
                record,
                excluded_paths,
                verify_revisions=verify_revisions,
                diagnostics=citation_diagnostics,
            )
            if (
                previous
                and previous["record_hash"] == record_hash
                and not invalid_reason
                and (
                    previous["invalid_reason"]
                    or previous["evidence_hash"] != evidence_hash
                )
            ):
                citation_diagnostics = []
                evidence_hash, invalid_reason = _evidence_snapshot(
                    root,
                    record,
                    excluded_paths,
                    verify_revisions=True,
                    diagnostics=citation_diagnostics,
                )
            for diagnostic in citation_diagnostics:
                diagnostic["record_id"] = record["id"]
                anchor_diagnostics.append(diagnostic)
            if record["freshness"] != "current" and not invalid_reason:
                invalid_reason = f"record freshness is {record['freshness']}"
            if record["id"] in missing_relationships:
                targets = ", ".join(missing_relationships[record["id"]])
                invalid_reason = f"relationship target(s) missing: {targets}"
            if not invalid_reason:
                valid_record_ids.add(record["id"])
            valid = invalid_reason is None
            search_text = _record_search_text(record)
            payload = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            is_unchanged = bool(
                previous
                and previous["path"] == source_path
                and previous["record_hash"] == record_hash
                and previous["evidence_hash"] == evidence_hash
                and previous["valid"] == valid
                and previous["invalid_reason"] == (invalid_reason or "")
                and not mode_changed
            )
            if is_unchanged:
                unchanged += 1
                if invalid_reason and propose_invalidations:
                    invalidation = {
                        "id": record["id"],
                        "reason": invalid_reason,
                        "record_hash": record_hash,
                        "evidence_hash": evidence_hash,
                        "diagnostics": citation_diagnostics,
                    }
                    candidate = _citation_refresh_candidate(
                        root, record, excluded_paths, invalid_reason
                    )
                    if candidate:
                        proposed_record, proposed_evidence_hash = candidate
                        citation_refreshes.append({
                            "id": record["id"],
                            "record_hash": record_hash,
                            "evidence_hash": proposed_evidence_hash,
                            "proposed_record": proposed_record,
                            "diagnostics": citation_diagnostics,
                        })
                    else:
                        proposal_candidates.append(invalidation)
                continue
            connection.execute(
                "INSERT INTO records (id, path, record_hash, evidence_hash, search_text, payload, valid, invalid_reason) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET path=excluded.path, record_hash=excluded.record_hash, "
                "evidence_hash=excluded.evidence_hash, search_text=excluded.search_text, "
                "payload=excluded.payload, valid=excluded.valid, invalid_reason=excluded.invalid_reason",
                (
                    record["id"], source_path, record_hash, evidence_hash, search_text,
                    payload, int(valid), invalid_reason or "",
                ),
            )
            if use_fts5:
                connection.execute("DELETE FROM records_fts WHERE record_id = ?", (record["id"],))
                if valid:
                    connection.execute(
                        "INSERT INTO records_fts (record_id, search_text) VALUES (?, ?)",
                        (record["id"], search_text),
                    )
            if invalid_reason:
                invalidated += 1
                invalidation = {
                    "id": record["id"],
                    "reason": invalid_reason,
                    "record_hash": record_hash,
                    "evidence_hash": evidence_hash,
                    "diagnostics": citation_diagnostics,
                }
                invalidations.append(invalidation)
                if propose_invalidations:
                    candidate = _citation_refresh_candidate(
                        root, record, excluded_paths, invalid_reason
                    )
                    if candidate:
                        proposed_record, proposed_evidence_hash = candidate
                        citation_refreshes.append({
                            "id": record["id"],
                            "record_hash": record_hash,
                            "evidence_hash": proposed_evidence_hash,
                            "proposed_record": proposed_record,
                            "diagnostics": citation_diagnostics,
                        })
                    else:
                        proposal_candidates.append(invalidation)
            else:
                updated += 1

        connection.execute(
            "INSERT INTO meta (key, value) VALUES ('root', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (str(root),),
        )
        connection.execute(
            "INSERT INTO meta (key, value) VALUES ('policy_hash', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (policy_hash,),
        )
        connection.execute(
            "INSERT INTO meta (key, value) VALUES ('index_version', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (str(INDEX_VERSION),),
        )
        connection.execute(
            "INSERT INTO meta (key, value) VALUES ('search_mode', ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (mode,),
        )
        connection.commit()
    except sqlite3.DatabaseError as exc:
        connection.rollback()
        raise ValueError(f"APICM local index operation failed: {exc}") from exc
    except ValueError:
        connection.rollback()
        raise
    finally:
        connection.close()
    proposal_ids = (
        _create_invalidation_proposals(
            root,
            proposal_candidates,
            loaded,
            excluded_paths,
            valid_record_ids,
            citation_refreshes,
        )
        if propose_invalidations else []
    )
    result = {
        "cache": cache.relative_to(root).as_posix(),
        "mode": mode,
        "policy_changed": policy_changed,
        "updated": updated,
        "unchanged": unchanged,
        "removed": removed,
        "invalidated": invalidated,
        "invalidations": invalidations,
        "anchor_diagnostics": anchor_diagnostics,
        "proposals_created": len(proposal_ids),
        "proposal_ids": proposal_ids,
    }
    if uncovered_candidates is not None:
        result["uncovered_candidates"] = uncovered_candidates
    return result


def freshness_report(
    repository: Path,
    records_dir: Path,
    excluded_paths: list[str],
    active_requirements: list[dict],
) -> dict:
    root = repository.resolve()
    records_path = _records_directory(root, records_dir)
    cache = cache_path(root)
    loaded = []
    rows = []
    if records_path.exists() or cache.is_file():
        refresh_index(
            root,
            records_dir,
            excluded_paths,
            propose_invalidations=False,
        )
        loaded, _ = _load_records(root, records_dir)
        connection = None
        try:
            connection = sqlite3.connect(cache)
            rows = connection.execute(
                "SELECT id, path, valid, invalid_reason FROM records ORDER BY id"
            ).fetchall()
        except sqlite3.DatabaseError as exc:
            raise ValueError(
                f"APICM freshness report could not read the local index: {exc}"
            ) from exc
        finally:
            if connection is not None:
                connection.close()

    records_by_id = {record["id"]: record for _, record, _ in loaded}
    records = []
    current_count = invalid_count = 0
    for record_id, record_path, valid, invalid_reason in rows:
        record = records_by_id.get(record_id, {})
        evidence_paths = sorted({
            citation["path"] for citation in record.get("evidence", [])
        })
        status = "current" if valid else "invalid"
        if valid:
            current_count += 1
        else:
            invalid_count += 1
        records.append({
            "id": record_id,
            "record_path": record_path,
            "evidence_paths": evidence_paths,
            "status": status,
            "reason": invalid_reason or None,
        })

    pending_by_kind = {}
    for proposal in list_proposals(root):
        if proposal["status"] != "pending":
            continue
        kind = proposal.get("type") or "invalidation"
        pending_by_kind[kind] = pending_by_kind.get(kind, 0) + 1

    covered_requirement_ids = {
        requirement_id
        for _, record, _ in loaded
        for requirement_id in record["requirement_ids"]
    }
    uncovered_requirements = sorted(
        (
            {"id": item["id"], "title": item["title"]}
            for item in active_requirements
            if item["id"] not in covered_requirement_ids
        ),
        key=lambda item: item["id"],
    )
    return {
        "records": records,
        "record_counts": {
            "current": current_count,
            "invalid": invalid_count,
        },
        "pending_proposals": {
            "total": sum(pending_by_kind.values()),
            "by_kind": dict(sorted(pending_by_kind.items())),
        },
        "active_requirements_without_accepted_knowledge": uncovered_requirements,
    }


def search_index(repository: Path, query: str, limit: int = 20) -> dict:
    root = repository.resolve()
    cache = cache_path(root)
    if not cache.is_file():
        raise ValueError("APICM index is unavailable; run `apicm refresh` first.")
    if type(limit) is not int or limit < 1 or limit > 100:
        raise ValueError("APICM search limit must be between 1 and 100.")
    tokens = list(dict.fromkeys(token.casefold() for token in QUERY_TOKEN.findall(query)))
    if not tokens:
        return {
            "mode": "none",
            "matches": [],
            "total_matches": 0,
            "truncated": False,
            "warning": "Task brief has no searchable terms.",
        }
    connection = sqlite3.connect(cache)
    try:
        meta = dict(connection.execute("SELECT key, value FROM meta"))
        if meta.get("index_version") != str(INDEX_VERSION):
            raise ValueError("APICM index version is outdated; run `apicm refresh` first.")
        mode = meta.get("search_mode")
        if meta.get("root") != str(root) or mode not in {"fts5", "standard-library"}:
            raise ValueError("APICM index identity is invalid; refresh the index before searching.")
        if mode == "fts5":
            fts_query = " OR ".join(f'"{token}"*' for token in tokens)
            total_matches = connection.execute(
                "SELECT COUNT(*) FROM records_fts JOIN records "
                "ON records.id = records_fts.record_id "
                "WHERE records_fts MATCH ? AND records.valid = 1",
                (fts_query,),
            ).fetchone()[0]
            rows = connection.execute(
                "SELECT records.payload, records.path, records_fts.record_id, "
                "bm25(records_fts), records.search_text "
                "FROM records_fts JOIN records ON records.id = records_fts.record_id "
                "WHERE records_fts MATCH ? AND records.valid = 1 "
                "ORDER BY bm25(records_fts), records.id LIMIT ?",
                (fts_query, limit),
            ).fetchall()
            matches = [
                {
                    "record": json.loads(payload),
                    "path": path,
                    "matched_terms": sorted(
                        set(tokens).intersection(
                            token.casefold() for token in QUERY_TOKEN.findall(search_text)
                        )
                    ),
                    "score": -float(score),
                }
                for payload, path, _, score, search_text in rows
            ]
        else:
            rows = connection.execute(
                "SELECT payload, path, id, search_text FROM records WHERE valid = 1"
            ).fetchall()
            ranked = []
            for payload, path, record_id, search_text in rows:
                searchable = set(token.casefold() for token in QUERY_TOKEN.findall(search_text))
                matched = sorted(searchable.intersection(tokens))
                if matched:
                    ranked.append((len(matched), record_id, payload, path, matched))
            ranked.sort(key=lambda item: (-item[0], item[1]))
            total_matches = len(ranked)
            matches = [
                {
                    "record": json.loads(payload),
                    "path": path,
                    "matched_terms": matched,
                    "score": score,
                }
                for score, _, payload, path, matched in ranked[:limit]
            ]
    except sqlite3.DatabaseError as exc:
        raise ValueError(f"APICM local index is unreadable: {exc}") from exc
    finally:
        connection.close()
    return {
        "mode": mode,
        "matches": matches,
        "total_matches": total_matches,
        "truncated": total_matches > limit,
        "warning": None if matches else "No accepted, current indexed record matched the task terms.",
    }


def _record_citations(record: dict) -> list[dict]:
    citations = []
    for evidence in record["evidence"]:
        citation = {
            "path": evidence["path"],
            "evidence_type": evidence["evidence_type"],
        }
        for field in ("symbol", "line", "revision", "fingerprint", "anchor"):
            if field in evidence:
                citation[field] = evidence[field]
        citations.append(citation)
    return citations


def _record_summary(record: dict, matched_terms: list[str] | None = None) -> dict:
    review = record["review"]
    summary = {
        "id": record["id"],
        "category": record["category"],
        "claim": record["claim"],
        "certainty": record["certainty"],
        "freshness": record["freshness"],
        "verification": record["verification"],
        "reviewer": review["reviewer"],
        "source_revision": review["source_revision"],
        "requirement_ids": record["requirement_ids"],
        "adr_ids": record["adr_ids"],
        "relationships": record["relationships"],
        "reference_count": len(record["evidence"]),
    }
    if matched_terms is not None:
        summary["match_rationale"] = {"matched_terms": matched_terms}
    return summary


def retrieve_context(
    repository: Path,
    task: str,
    budget: int = apicm.DEFAULT_CONTEXT_BUDGET,
    excluded_paths: list[str] | None = None,
    records_dir: Path = Path("docs/product-knowledge/records"),
) -> dict:
    apicm.validate_context_request(task, budget)
    for attempt in range(2):
        try:
            refresh = refresh_index(repository, records_dir, excluded_paths)
            search = search_index(repository, task)
            break
        except ValueError as exc:
            cause = exc.__cause__
            if attempt or not isinstance(cause, sqlite3.OperationalError):
                raise
            # Python 3.10 does not expose SQLite error codes on exceptions.
            code = getattr(cause, "sqlite_errorcode", None)
            locked = (
                str(cause) == "database is locked"
                if code is None
                else code & 0xFF in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED)
            )
            if not locked:
                raise
            time.sleep(0.1)
    candidates = []
    for match in search["matches"]:
        record = match["record"]
        citations = [
            {"record_id": record["id"], **citation}
            for citation in _record_citations(record)
        ]
        summary = _record_summary(record, match["matched_terms"])
        candidates.append(("record", summary, citations))

    warnings = []
    if search["warning"]:
        warnings.append(search["warning"])
    if refresh["invalidated"]:
        warnings.append(
            f"{refresh['invalidated']} record(s) were invalidated during evidence refresh."
        )
    result = apicm._bounded_context(
        task, budget, "accepted-record-index", candidates, warnings
    )
    omitted_by_search_limit = max(0, search["total_matches"] - len(search["matches"]))
    if omitted_by_search_limit:
        result["omissions"]["records"] += omitted_by_search_limit
        result["truncated"] = True
        result["warnings"].append(
            "Additional ranked records were omitted by the search-result limit."
        )
    result["search_mode"] = search["mode"]
    result["index_refresh"] = {
        "updated": refresh["updated"],
        "unchanged": refresh["unchanged"],
        "removed": refresh["removed"],
        "invalidated": refresh["invalidated"],
        "policy_changed": refresh["policy_changed"],
    }
    return result


def impact_candidates(
    repository: Path,
    task_brief: str,
    excluded_paths: list[str] | None = None,
    records_dir: Path = Path("docs/product-knowledge/records"),
) -> dict:
    apicm.validate_context_request(task_brief, 1)
    root = repository.resolve()
    records_path = _records_directory(root, records_dir)
    cache = cache_path(root)
    exclusions = apicm._configured_exclusions(excluded_paths or [])
    warnings = [
        "Impact results are evidence-linked candidates, not a complete blast-radius analysis."
    ]
    if not records_path.exists() and not cache.exists():
        return {
            "task_brief": task_brief,
            "status": "insufficient",
            "seeds": [],
            "candidates": [],
            "unresolved_edges": [],
            "omissions": {"seeds": 0, "candidates": 0, "unresolved_edges": 0},
            "truncated": False,
            "warnings": warnings + [
                "The accepted-record index is unavailable; no impact conclusion can be made."
            ],
        }

    refresh = refresh_index(root, records_dir, excluded_paths)
    search = search_index(root, task_brief, limit=100)
    loaded, missing_relationships = _load_records(root, records_dir)
    records = {record["id"]: (path, record) for path, record, _ in loaded}
    connection = sqlite3.connect(cache)
    try:
        indexed = {
            row[0]: {"valid": bool(row[1]), "invalid_reason": row[2]}
            for row in connection.execute("SELECT id, valid, invalid_reason FROM records")
        }
    except sqlite3.DatabaseError as exc:
        raise ValueError(f"APICM local index operation failed: {exc}") from exc
    finally:
        connection.close()

    adjacency = {record_id: [] for record_id in indexed if indexed[record_id]["valid"]}
    unresolved_edges = []
    for source_id, (source_path, record) in records.items():
        source_valid = indexed.get(source_id, {}).get("valid", False)
        for relationship in record["relationships"]:
            target_id = relationship["record_id"]
            if target_id not in records:
                reason = "relationship target is missing"
            elif not source_valid:
                reason = indexed.get(source_id, {}).get("invalid_reason") or (
                    "source record is not current or indexable"
                )
            elif not indexed.get(target_id, {}).get("valid", False):
                reason = indexed.get(target_id, {}).get("invalid_reason") or (
                    "relationship target is not current or indexable"
                )
            else:
                edge = {
                    "declared_from": source_id,
                    "declared_to": target_id,
                    "relation": relationship["relation"],
                }
                adjacency[source_id].append({**edge, "to": target_id, "direction": "forward"})
                adjacency[target_id].append({**edge, "to": source_id, "direction": "reverse"})
                continue
            source_citations = [
                citation for citation in _record_citations(record)
                if not apicm._exclusion_reason(citation["path"], exclusions)
            ]
            unresolved_edges.append({
                "source_record_id": source_id,
                "target_record_id": target_id,
                "relation": relationship["relation"],
                "source_path": source_path,
                "source_freshness": record["freshness"],
                "source_citations": source_citations,
                "reason": reason,
            })
    for edges in adjacency.values():
        edges.sort(key=lambda edge: (edge["to"], edge["relation"], edge["direction"]))

    seeds = []
    seed_ids = []
    for match in search["matches"]:
        record = match["record"]
        seed_ids.append(record["id"])
        seeds.append({
            **_record_summary(record, match["matched_terms"]),
            "citations": _record_citations(record),
        })

    queue = deque((seed_id, seed_id, []) for seed_id in seed_ids)
    visited = set(seed_ids)
    candidates = []
    while queue:
        seed_id, current_id, path = queue.popleft()
        for edge in adjacency.get(current_id, []):
            target_id = edge["to"]
            if target_id in visited:
                continue
            visited.add(target_id)
            step = {
                "from_record_id": current_id,
                "to_record_id": target_id,
                "declared_from": edge["declared_from"],
                "declared_to": edge["declared_to"],
                "relation": edge["relation"],
                "direction": edge["direction"],
            }
            relationship_path = path + [step]
            source_record = records[target_id][1]
            candidates.append({
                "seed_record_id": seed_id,
                "depth": len(relationship_path),
                "record": {
                    **_record_summary(source_record),
                    "citations": _record_citations(source_record),
                },
                "relationship_path": relationship_path,
            })
            queue.append((seed_id, target_id, relationship_path))

    unresolved_edges.sort(
        key=lambda edge: (edge["source_record_id"], edge["target_record_id"], edge["relation"])
    )
    candidates.sort(
        key=lambda item: (item["depth"], item["seed_record_id"], item["record"]["id"])
    )
    omissions = {
        "seeds": max(0, search["total_matches"] - len(seeds)),
        "candidates": max(0, len(candidates) - MAX_IMPACT_CANDIDATES),
        "unresolved_edges": max(0, len(unresolved_edges) - MAX_UNRESOLVED_EDGES),
    }
    if omissions["seeds"]:
        warnings.append("Additional matching seed records were omitted by the search-result limit.")
    if omissions["candidates"]:
        warnings.append("Additional relationship candidates were omitted by the output limit.")
    if omissions["unresolved_edges"]:
        warnings.append("Additional unresolved relationship edges were omitted by the output limit.")
    if not seeds:
        status = "insufficient"
        warnings.append(
            "No current accepted seed record matched; this is not evidence of zero impact."
        )
    else:
        status = "candidates"
        if not candidates:
            warnings.append(
                "No linked current records were found; this is not evidence of zero impact."
            )
    if missing_relationships:
        warnings.append("Some accepted records contain unresolved relationship targets.")
    if refresh["invalidated"]:
        warnings.append(
            f"{refresh['invalidated']} record(s) were invalidated during evidence refresh."
        )
    return {
        "task_brief": task_brief,
        "status": status,
        "seeds": seeds[:100],
        "candidates": candidates[:MAX_IMPACT_CANDIDATES],
        "unresolved_edges": unresolved_edges[:MAX_UNRESOLVED_EDGES],
        "omissions": omissions,
        "truncated": any(omissions.values()),
        "warnings": list(dict.fromkeys(warnings)),
    }
