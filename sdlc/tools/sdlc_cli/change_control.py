"""Change requests, clarification addenda and change impact assessment."""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
from pathlib import Path, PureWindowsPath

from . import (
    autonomy_policy, baseline_records, gates, github_approvals, requirement_discussion, seams, state_store,
    task_tracking, tracker_validation,
)
from .core import (
    CR_ARTIFACT, CR_FILENAME, IMPACT_IGNORED_DIRS, IMPACT_SOURCE_SUFFIXES,
    REQUIREMENTS_ARTIFACT, SdlcError, TASK_STATUSES,
)


# ------------------------------------------------------------- change requests

def cmd_cr_add(args) -> int:
    s = state_store.open_store(args)
    title, requester, reason = args.title.strip(), args.requester.strip(), args.reason.strip()
    if not all((title, requester, reason)):
        raise SdlcError("A change request needs a non-blank title, requester, and reason.")
    requirements = list(dict.fromkeys(rid.upper() for rid in args.req))
    for rid in requirements:
        if not re.fullmatch(r"REQ-[0-9]{3,}", rid):
            raise SdlcError(f"Invalid requirement ID {rid!r}; use REQ-xxx.")
    cr_docs_dir = s.docs_relative("requirements", "changes")
    reserved = [{"id": match[0].upper()} for path in (s.root / cr_docs_dir).glob("*.md")
                if (match := re.match(r"CR-[0-9]+(?=-|\.md$)", path.name, re.IGNORECASE))]
    cr_id = state_store.next_id(s.change_requests + reserved, "CR")
    cr = {
        "id": cr_id, "title": title, "requester": requester, "reason": reason,
        "requirements": requirements, "document": f"{cr_docs_dir}/{cr_id}.md",
        "status": "submitted", "created_at": seams.now(), "verification_tier_required": True,
    }
    s.change_requests.append(cr)
    s._save(CR_FILENAME, s.change_requests)
    s.log("cr-add", **cr)
    print(f"Added {cr_id} [submitted] {title}. Document: {cr['document']}")
    return 0


def cmd_cr_triage(args) -> int:
    s = state_store.open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    by, priority, urgency = args.by.strip(), args.priority.strip(), args.urgency.strip()
    if not by:
        raise SdlcError(f"{cr['id']} requires a non-blank triage owner (--by).")
    if not priority or not urgency:
        raise SdlcError("Triage priority and urgency cannot be blank.")
    if cr["status"] not in ("submitted", "proposed", "deferred"):
        raise SdlcError(
            f"{cr['id']} cannot be triaged from '{cr['status']}'; "
            "only submitted, legacy proposed, or deferred requests can be triaged."
        )
    at = seams.now()
    cr.update(
        status="triaged",
        triage_owner=by,
        triaged_at=at,
        priority=priority,
        urgency=urgency,
    )
    cr.pop("disposition_by", None)
    cr.pop("disposition_at", None)
    cr.pop("disposition_rationale", None)
    s._save(CR_FILENAME, s.change_requests)
    s.log(
        "cr-triage", id=cr["id"], by=by, at=at, priority=priority, urgency=urgency,
        requirements=cr["requirements"],
    )
    print(f"{cr['id']} triaged by {by}.")
    return 0


def cmd_cr_disposition(args) -> int:
    s = state_store.open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    by, rationale = args.by.strip(), args.rationale.strip()
    if not by:
        raise SdlcError(f"{cr['id']} requires a non-blank decision owner (--by).")
    if not rationale:
        raise SdlcError(f"{cr['id']} {args.action} requires a non-blank rationale.")
    if cr["status"] != "triaged":
        disposition = "deferred" if args.action == "defer" else "withdrawn"
        raise SdlcError(f"{cr['id']} must be triaged before it can be {disposition}.")
    at = seams.now()
    cr.update(
        status="deferred" if args.action == "defer" else "withdrawn",
        disposition_by=by,
        disposition_at=at,
        disposition_rationale=rationale,
    )
    s._save(CR_FILENAME, s.change_requests)
    s.log(
        f"cr-{args.action}", id=cr["id"], by=by, at=at, rationale=rationale,
    )
    print(f"{cr['id']} {cr['status']} by {by}.")
    return 0


def cmd_cr_import(args) -> int:
    s = state_store.open_store(args)
    cr_id = args.id.upper()
    if not re.fullmatch(r"CR-[0-9]{3,}", cr_id):
        raise SdlcError(f"Invalid change request ID {args.id!r}; use CR-xxx.")
    if any(cr["id"].upper() == cr_id for cr in s.change_requests) or any(
        event["event"] in ("cr-add", "cr-import") and str(event.get("id", "")).upper() == cr_id
        for event in s.history()
    ):
        raise SdlcError(f"{cr_id} is already registered or imported.")

    requester = args.requester.strip()
    if not requester:
        raise SdlcError(f"{cr_id} requires a non-blank requester.")
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", args.decided_on):
            raise ValueError
        _dt.date.fromisoformat(args.decided_on)
    except ValueError as exc:
        raise SdlcError("--decided-on must be a valid date in YYYY-MM-DD format.") from exc

    requirements = list(dict.fromkeys(rid.upper() for rid in args.req))
    for rid in requirements:
        if not re.fullmatch(r"REQ-[0-9]{3,}", rid):
            raise SdlcError(f"Invalid requirement ID {rid!r}; use REQ-xxx.")
    source_commit = args.commit
    if source_commit and not re.fullmatch(r"[0-9a-fA-F]{7,40}", source_commit):
        raise SdlcError("--commit must be a 7- to 40-character hexadecimal Git commit SHA.")

    document_pattern = re.compile(re.escape(cr_id) + r"(?:-|\.md$)", re.IGNORECASE)
    cr_docs_dir = s.docs_relative("requirements", "changes")
    documents = sorted(
        path for path in (s.root / cr_docs_dir).glob("*.md")
        if path.is_file() and document_pattern.search(path.name)
    )
    if not documents:
        raise SdlcError(f"{cr_id} cannot be imported without a document under {cr_docs_dir}/.")
    if len(documents) > 1:
        raise SdlcError(f"{cr_id} has multiple matching documents under {cr_docs_dir}/.")

    document = documents[0].relative_to(s.root).as_posix()
    content = gates.artifact_bytes(s, document)
    document_hash = gates.artifact_digest(content, document)
    first_heading = re.search(r"(?m)^\s*#\s+(.+?)\s*$", content.decode("utf-8"))
    title = first_heading.group(1).strip() if first_heading else f"{cr_id} historical change"
    provenance = "Approval recorded outside the tracker; imported for historical traceability only."
    cr = {
        "id": cr_id,
        "title": title,
        "requester": requester,
        "reason": "Imported from a historical change request; it grants no tracker approval authority.",
        "requirements": requirements,
        "document": document,
        "document_hash": document_hash,
        "status": "historical",
        "decided_on": args.decided_on,
        "source_commit": source_commit,
    }

    print(
        f"Import {cr_id} as historical: {title}\n"
        f"Requester: {requester}; external decision date: {args.decided_on}\n"
        f"Requirements: {', '.join(requirements)}\n"
        f"Document: {document}; SHA-256: {document_hash}\n"
        f"Source commit: {source_commit or 'not supplied'}\n"
        f"Provenance: {provenance}"
    )
    seams.confirm_human(f"IMPORT HISTORICAL {cr_id}")

    s.load_all()
    if any(existing["id"].upper() == cr_id for existing in s.change_requests) or any(
        event["event"] in ("cr-add", "cr-import") and str(event.get("id", "")).upper() == cr_id
        for event in s.history()
    ):
        raise SdlcError(f"{cr_id} was registered or imported during confirmation. Review the tracker again.")
    if gates.artifact_digest(gates.artifact_bytes(s, document), document) != document_hash:
        raise SdlcError(f"{cr_id} document changed during confirmation. Review it again.")

    s.change_requests.append(cr)
    s._save(CR_FILENAME, s.change_requests)
    s.log(
        "cr-import",
        id=cr_id,
        title=title,
        requester=requester,
        reason=cr["reason"],
        decided_on=args.decided_on,
        requirements=requirements,
        document=document,
        document_hash=document_hash,
        source_commit=source_commit,
        provenance=provenance,
    )
    print(f"Imported {cr_id} [historical]. It does not authorize edits or count toward a baseline.")
    return 0


def cmd_cr_list(args) -> int:
    s = state_store.open_store(args)
    events = s.history()
    for cr in s.change_requests:
        label = "historical - decision outside tracker" if cr["status"] == "historical" else cr["status"]
        print(f"{cr['id']} [{label}] {cr['title']}")
        if cr["status"] not in ("historical",):
            details = [f"scope={', '.join(cr.get('requirements', [])) or 'not recorded'}"]
            if "priority" in cr:
                details.extend((f"priority={cr['priority']}", f"urgency={cr['urgency']}"))
            if cr.get("triage_owner"):
                details.append(f"triaged by={cr['triage_owner']}")
            if cr.get("disposition_rationale"):
                details.append(f"rationale={cr['disposition_rationale']}")
            if classification := gates.neutral_classification(cr, events):
                details.append(
                    f"classification=requirement-neutral by {classification['by']} "
                    f"at {classification['at']}: {classification['rationale']}"
                )
            details.append(f"baseline={cr.get('baseline', 'not baselined')}")
            print("  " + "; ".join(details))
    if not s.change_requests:
        print("No tracked change requests.")
    return 0


def clarification_document(record: dict) -> str:
    return "\n".join((
        f"# Clarification {record['id']}",
        "",
        f"- **Change request:** {record['change_request']}",
        f"- **Approved baseline:** {record['baseline']}",
        f"- **Requirements:** {', '.join(record['requirements'])}",
        f"- **Reviewed by:** {record['reviewed_by']}",
        f"- **Reviewed at:** {record['reviewed_at']}",
        "",
        "## Original wording and context",
        "",
        baseline_records.markdown_json_value(record["original_context"]),
        "",
        "## Clarifying wording",
        "",
        baseline_records.markdown_json_value(record["clarification"]),
        "",
        "## No-behavior-change rationale",
        "",
        baseline_records.markdown_json_value(record["rationale"]),
        "",
        "The reviewer explicitly confirmed that intent, scope, and acceptance behavior are unchanged.",
        "This addendum does not modify the approved SRS, requirement register, or baseline snapshot.",
        "",
    ))


def clarification_confirmation_phrase(
    cr_id: str, requirements: list[str], baseline_id: str
) -> str:
    return f"CONFIRM NO BEHAVIOR CHANGE {cr_id} {' '.join(requirements)} {baseline_id}"


def cmd_clarification_add(args) -> int:
    s = state_store.open_store(args)
    cr_id = args.cr.upper()
    baseline_id = args.baseline.upper()
    cr = s.find(s.change_requests, cr_id, "change request")
    events = s.history()
    if cr.get("status") != "approved" or tracker_validation.cr_audit_issues(cr, events, s):
        raise SdlcError(f"{cr_id} must have a valid human approval before clarification.")
    if gates.neutral_classification(cr, events) is not None:
        raise SdlcError(f"{cr_id} is requirement-neutral and must be baselined through G1.")
    if issues := tracker_validation.clarification_state_issues(s):
        raise SdlcError(issues[0])

    requirements = requirement_discussion.unique_linked_ids(args.req, "requirement")
    by = args.by.strip()
    original_context = args.original_context.strip()
    clarification = args.clarification.strip()
    rationale = args.rationale.strip()
    if not by or not original_context or not clarification or not rationale:
        raise SdlcError(
            "Clarification requires a reviewer, original wording/context, clarifying wording, "
            "and no-behavior-change rationale."
        )
    cr_scope = cr.get("requirements")
    if not isinstance(cr_scope, list) or any(
        not isinstance(req_id, str) for req_id in cr_scope
    ):
        raise SdlcError(f"{cr_id} has invalid requirement scope.")
    if set(requirements) != set(cr_scope):
        raise SdlcError(
            f"{cr_id} clarification must cover its full requirement scope: "
            f"{', '.join(cr_scope)}."
        )
    if any(record.get("change_request") == cr_id for record in s.clarifications):
        raise SdlcError(f"{cr_id} already has a clarification addendum.")

    baseline_manifest, baseline_requirements = baseline_records.load_baseline(s, baseline_id)
    baseline_scope = {
        item.get("id") for item in baseline_requirements
        if isinstance(item, dict) and item.get("status") != "removed"
    }
    if not set(requirements).issubset(baseline_scope):
        raise SdlcError(f"Every clarified requirement must be active in {baseline_id}.")
    if baseline_manifest.get("id") != baseline_id:
        raise SdlcError(f"Verified snapshot does not match {baseline_id}.")

    addendum_id = state_store.next_id(s.clarifications, "CL")
    document = (
        f"{s.docs_relative('requirements', 'clarifications')}/{addendum_id}.md"
    )
    target = s.project_path(document)
    requirement_discussion.refuse_symlink_components(s.root, target, "Clarification document path")
    if target.exists() or target.is_symlink():
        raise SdlcError(f"Clarification document already exists and will not be overwritten: {document}")
    confirmation = clarification_confirmation_phrase(cr_id, requirements, baseline_id)
    reviewed_at = seams.now()
    record = {
        "id": addendum_id,
        "change_request": cr_id,
        "baseline": baseline_id,
        "requirements": requirements,
        "original_context": original_context,
        "clarification": clarification,
        "rationale": rationale,
        "no_behavior_change_confirmed": True,
        "confirmation": confirmation,
        "reviewed_by": by,
        "reviewed_at": reviewed_at,
        "document": document,
    }
    document_bytes = clarification_document(record).encode("utf-8")
    record["document_hash"] = gates.artifact_digest(document_bytes, document)

    print(
        f"Record {addendum_id} for {cr_id} against {baseline_id} "
        f"({', '.join(requirements)}).\n"
        f"Reviewer: {by}; addendum: {document}\n"
        "This confirms no change to intent, scope, or acceptance behavior; "
        "the approved SRS, register, and baseline will remain unchanged."
    )
    seams.confirm_human(confirmation)

    s.load_all()
    current_cr = s.find(s.change_requests, cr_id, "change request")
    if current_cr != cr:
        raise SdlcError(f"{cr_id} changed during clarification review. Review it again.")
    current_manifest, current_register = baseline_records.load_baseline(s, baseline_id)
    if current_manifest != baseline_manifest or current_register != baseline_requirements:
        raise SdlcError(f"{baseline_id} changed during clarification review. Review it again.")
    if any(record.get("change_request") == cr_id for record in s.clarifications):
        raise SdlcError(f"{cr_id} gained a clarification during review. Review the registry again.")
    if state_store.next_id(s.clarifications, "CL") != addendum_id:
        raise SdlcError("Clarification IDs changed during review. Review the registry again.")
    if target.exists() or target.is_symlink():
        raise SdlcError(f"Clarification document appeared during review: {document}")

    document_created = False
    registry_saved = False
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        requirement_discussion.refuse_symlink_components(s.root, target, "Clarification document path")
        with target.open("x", encoding="utf-8", newline="\n") as stream:
            document_created = True
            stream.write(document_bytes.decode("utf-8"))
        s.clarifications.append(record)
        s.save_clarifications()
        registry_saved = True
        current_cr.update(
            status="clarified",
            clarification_id=addendum_id,
            clarification_baseline=baseline_id,
            clarification_by=by,
            clarification_at=reviewed_at,
        )
        s._save(CR_FILENAME, s.change_requests)
        s.log("clarification-add", id=addendum_id, record=record)
        s.log(
            "cr-clarified",
            id=cr_id,
            addendum=addendum_id,
            baseline=baseline_id,
            by=by,
            at=reviewed_at,
        )
    except FileExistsError as exc:
        raise SdlcError(f"Clarification document already exists and will not be overwritten: {document}") from exc
    except OSError as exc:
        if document_created and not registry_saved:
            try:
                target.unlink()
            except OSError as cleanup_exc:
                raise SdlcError(
                    f"Cannot record clarification {addendum_id}: {exc}; "
                    f"the incomplete document also could not be removed: {cleanup_exc}"
                ) from exc
        raise SdlcError(f"Cannot record clarification {addendum_id}: {exc}") from exc
    print(f"Recorded {addendum_id}; {cr_id} is clarified. Approved baseline {baseline_id} is unchanged.")
    return 0


def cmd_clarification_list(args) -> int:
    s = state_store.open_store(args)
    if issues := tracker_validation.clarification_state_issues(s):
        raise SdlcError(issues[0])
    for record in sorted(s.clarifications, key=lambda item: item["id"]):
        print(
            f"{record['id']} [{record['change_request']} / {record['baseline']}] "
            f"{', '.join(record['requirements'])} - {record['document']}"
        )
    if not s.clarifications:
        print("No clarification addenda.")
    return 0


def reuse_gate_evidence(s: state_store.Store, gate_id: str, events: list[dict]) -> None:
    gate = s.gate(gate_id)
    if gate["status"] != "approved" or gate.get("synthetic"):
        raise SdlcError(f"{gate_id} has no current human approval.")
    gate_events = [event for event in events if event.get("gate") == gate_id
                   and event["event"] in ("gate-request", "gate-approve", "gate-reject")]
    hashes = gate.get("artifact_hashes")
    if len(gate_events) < 2 or (
        gate_events[-2]["event"] != "gate-request" or gate_events[-2].get("artifact_hashes") != hashes
        or gate_events[-1]["event"] != "gate-approve" or gate_events[-1].get("synthetic")
        or not gate.get("decided_by") or gate_events[-1].get("by") != gate["decided_by"]
        or gate_events[-1]["at"] != gate.get("decided_at") or gate_events[-1].get("artifact_hashes") != hashes
        or gate_events[-2].get("autonomy_binding") != gate.get("autonomy_binding")
        or gate_events[-1].get("autonomy_binding") != gate.get("autonomy_binding")
    ):
        raise SdlcError(f"{gate_id} approval does not match its request and human decision history.")
    if gate_id == "G3":
        autonomy_policy.validate_autonomy_g3_audit(gate, gate_events[-2], gate_events[-1])
    if gate_id != "G1":
        contents = gates.verify_gate_artifacts(s, gate_id, gate)
        if gate_id == "G3":
            autonomy_policy.assert_autonomy_g3_binding(s, gate, contents)
        return
    baseline = gate.get("baseline")
    event = gate_events[-1]
    if not baseline or baseline != event.get("baseline") or gate.get("manifest_sha256") != event.get("manifest_sha256"):
        raise SdlcError("G1 approval has no matching immutable baseline.")
    manifest, requirements = baseline_records.load_baseline(s, baseline)
    if {path: entry["sha256"] for path, entry in manifest["artifacts"].items()} != hashes:
        raise SdlcError("G1 baseline artifact hashes do not match the approval.")
    # G1 approval promotes reviewed requirements and closes CRs in the live registers.
    approved_requirements = [
        dict(req, status="baselined") if req["status"] in ("draft", "change-pending") else req
        for req in requirements
    ]
    if approved_requirements != s.requirements:
        raise SdlcError("G1 live requirements differ from the approved baseline.")
    for path, digest in hashes.items():
        # The CR log evolves; its reviewed copy was verified above and the CR under review is verified separately.
        if path not in (REQUIREMENTS_ARTIFACT, CR_ARTIFACT) and gates.artifact_digest(gates.artifact_bytes(s, path), path) != digest:
            raise SdlcError(f"G1 artifact changed: {path}.")


def assess_change_gates(s: state_store.Store, cr: dict, assessments: list[list[str]], rationale: str) -> dict:
    if not rationale.strip():
        raise SdlcError("Provide a non-blank --rationale for the impact and risk assessment.")
    declared = dict(assessments)
    if len(declared) != len(assessments):
        raise SdlcError("Provide at most one --gate-impact assessment per gate.")
    gate_ids = ("G1", "G2", "G3")
    if set(declared).difference(gate_ids):
        raise SdlcError("--gate-impact applies only to G1, G2 and G3.")
    for gate_id, impact in declared.items():
        if impact not in ("unchanged", "affected", "unknown"):
            raise SdlcError(f"Invalid {gate_id} impact: use unchanged, affected, or unknown.")
    events = s.history()
    if cr["status"] not in ("approved", "baselined"):
        raise SdlcError("Gate assessment requires a human-approved change request.")
    if issues := tracker_validation.cr_audit_issues(cr, events):
        raise SdlcError(issues[0])
    gates.verify_cr_document(cr, gates.artifact_bytes(s, cr["document"]))

    decisions = {}
    for gate_id in gate_ids:
        impact = declared.get(gate_id, "unknown")
        if impact != "unchanged":
            decisions[gate_id] = {"decision": "request", "reason": f"Impact or relevant risk is {impact}."}
            continue
        try:
            reuse_gate_evidence(s, gate_id, events)
        except SdlcError as exc:
            decisions[gate_id] = {"decision": "request", "reason": str(exc)}
        else:
            decisions[gate_id] = {"decision": "reuse", "reason": "Reviewed evidence and relevant risks unchanged."}
    return {
        "rationale": rationale.strip(),
        "gates": decisions,
        "request_order": [gate for gate, result in decisions.items() if result["decision"] == "request"],
        "release": "G4 and each deployment still require separate human approval.",
    }


def repository_impact_candidates(
    s: state_store.Store, ids: set[str], explicit: list[str], cr_document: str | None = None,
) -> dict:
    refs = re.compile(r"\bREQ-[0-9]+\b", re.IGNORECASE)
    test_refs = re.compile(r"(?<![A-Za-z0-9])req_([0-9]+)(?![A-Za-z0-9])", re.IGNORECASE)
    path_refs = re.compile(
        r"(?<![A-Za-z0-9_.-])((?:[A-Za-z0-9_.-]+[/\\])+[A-Za-z0-9_.-]+\.(?:py|js|ts|cs|java))"
        r"(?![A-Za-z0-9_])",
        re.IGNORECASE,
    )
    docs, tests, adrs, code, unreadable = [], [], [], [], []
    missing_evidence = []
    docs_root = s.project_path("docs")
    requirements_root = s.project_path("requirements")
    baseline_prefix = f"{s.docs_relative('requirements', 'baselines')}/"
    traceability_path = f"{s.docs_relative('pm', 'traceability.md')}"
    source_paths, test_paths = set(), set()

    def relative_name(path: Path) -> str:
        return path.relative_to(s.root).as_posix()

    def is_test_path(path: Path) -> bool:
        relative = path.relative_to(s.root)
        parts = tuple(part.casefold() for part in relative.parts)
        filename = relative.name.casefold()
        return (
            "tests" in parts[:-1] or "test" in parts[:-1]
            or (
                len(parts) >= 3 and parts[:2] == ("sdlc", "tools")
                and filename.startswith("test_") and path.suffix.lower() in IMPACT_SOURCE_SUFFIXES
            )
            or (
                path.suffix.lower() in IMPACT_SOURCE_SUFFIXES
                and (
                    filename.startswith("test_")
                    or filename.endswith(("_test.py", ".test.js", ".test.ts", ".spec.js", ".spec.ts"))
                )
            )
        )

    def normalized_impact_path(value: str) -> str:
        windows_path = PureWindowsPath(value)
        if "\0" in value or windows_path.drive or windows_path.root:
            raise SdlcError("Impact paths must be repository-relative.")
        return state_store.validate_repo_relative_path(s.root, value.replace("\\", "/"), "impact path")

    explicit_paths = {}
    for raw_path in explicit:
        name = normalized_impact_path(raw_path)
        path = s.root / name
        if not path.is_file():
            raise SdlcError(f"Impact path is not a file in the project: {raw_path}")
        if path.suffix.lower() not in IMPACT_SOURCE_SUFFIXES:
            raise SdlcError(f"Impact path must be a supported source or test file: {raw_path}")
        explicit_paths[name] = raw_path

    def on_walk_error(error):
        error_path = Path(error.filename) if error.filename else s.root
        try:
            unreadable.append(relative_name(error_path))
        except ValueError:
            unreadable.append(error_path.name)

    for current, directories, filenames in os.walk(s.root, onerror=on_walk_error):
        directories[:] = [name for name in directories if name.casefold() not in IMPACT_IGNORED_DIRS]
        for filename in filenames:
            path = Path(current) / filename
            is_source = path.suffix.lower() in IMPACT_SOURCE_SUFFIXES
            is_test = is_test_path(path)
            if not is_source and not (path.suffix.lower() == ".md" and is_test):
                continue
            try:
                if not path.resolve().is_relative_to(s.root):
                    continue
            except OSError:
                unreadable.append(relative_name(path))
                continue
            if state_store.path_is_within(path.relative_to(s.root), docs_root.relative_to(s.root)) \
                    or state_store.path_is_within(path.relative_to(s.root), requirements_root.relative_to(s.root)):
                continue
            if is_source:
                source_paths.add(path)
            if is_test:
                test_paths.add(path)

    for name in explicit_paths:
        path = s.root / name
        if path.suffix.lower() in IMPACT_SOURCE_SUFFIXES:
            source_paths.add(path)
        if is_test_path(path):
            test_paths.add(path)

    paths = (
        set(docs_root.rglob("*.md")) | set(requirements_root.rglob("*.md"))
        | source_paths | test_paths
    )
    evidence_by_path = {}

    for path in sorted(paths):
        name = path.relative_to(s.root).as_posix()
        if (name.startswith(baseline_prefix) or name == traceability_path
                or not path.is_file() or path.suffix.lower() not in (".md", *IMPACT_SOURCE_SUFFIXES)
                or not path.resolve().is_relative_to(s.root)):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unreadable.append(name)
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            mentions = {ref.upper() for ref in refs.findall(line)}
            if path in test_paths:
                mentions.update(f"REQ-{number}" for number in test_refs.findall(line))
            for requirement_id in sorted(mentions & ids):
                evidence_by_path.setdefault(name, []).append({
                    "kind": "requirement-reference",
                    "reference": requirement_id,
                    "source": f"{name}:{line_number}",
                })
        if name in explicit_paths:
            evidence_by_path.setdefault(name, []).append({
                "kind": "explicit-path",
                "reference": explicit_paths[name].replace("\\", "/"),
                "source": "--path",
            })
        if evidence_by_path.get(name):
            if path in test_paths:
                tests.append(name)
            elif path in source_paths:
                code.append(name)
            elif name.startswith(f"{s.docs_relative('adr')}/"):
                adrs.append(name)
            else:
                docs.append(name)

    if cr_document is not None:
        document = s.project_path(cr_document)
        cr_document_name = document.relative_to(s.root).as_posix()
        try:
            cr_text = document.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unreadable.append(cr_document_name)
            cr_text = ""
            missing_evidence.append(f"Could not read the change request document: {cr_document_name}")

        for line_number, line in enumerate(cr_text.splitlines(), start=1):
            for match in path_refs.finditer(line):
                referenced_path = match.group(1)
                try:
                    name = normalized_impact_path(referenced_path)
                except SdlcError:
                    missing_evidence.append(
                        f"Change request path at {cr_document_name}:{line_number} is not repository-relative."
                    )
                    continue
                path = s.root / name
                if not path.is_file():
                    missing_evidence.append(
                        f"Change request references a missing repository file at {cr_document_name}:{line_number}."
                    )
                    continue
                if path.suffix.lower() not in IMPACT_SOURCE_SUFFIXES:
                    continue
                source_paths.add(path)
                if is_test_path(path):
                    test_paths.add(path)
                    if name not in tests:
                        tests.append(name)
                elif name not in code:
                    code.append(name)
                evidence_by_path.setdefault(name, []).append({
                    "kind": "change-request-path",
                    "reference": name,
                    "source": f"{cr_document_name}:{line_number}",
                })

    for name, raw_path in explicit_paths.items():
        if name not in evidence_by_path:
            path = s.root / name
            evidence_by_path[name] = [{
                "kind": "explicit-path",
                "reference": raw_path.replace("\\", "/"),
                "source": "--path",
            }]
            if path in test_paths:
                tests.append(name)
            else:
                code.append(name)

    if not code:
        missing_evidence.append("No source-code candidates were found; supply repository-relative paths with --path.")
    if not tests:
        missing_evidence.append("No regression-test candidates were found; supply repository-relative paths with --path.")

    return {
        "candidate_code": sorted(set(code)),
        "candidate_tests": sorted(set(tests)),
        "candidate_adrs": sorted(set(adrs)),
        "candidate_documents": sorted(set(docs)),
        "candidate_evidence": {name: evidence_by_path[name] for name in sorted(evidence_by_path)},
        "missing_evidence": sorted(set(missing_evidence)),
        "unreadable_candidates": sorted(set(unreadable)),
    }


def cmd_cr_impact(args) -> int:
    s = state_store.open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    ids = set(cr["requirements"])
    candidates = repository_impact_candidates(s, ids, args.path, cr["document"])
    known = {r["id"]: r for r in s.requirements}
    report = {
        "change_request": cr["id"],
        "requirements": {rid: known.get(rid, {"status": "not-registered"}) for rid in sorted(ids)},
        "tasks_by_status": {
            status: [
                t["id"] for t in s.tasks
                if t["status"] == status
                and (
                    ids.intersection(t["requirements"])
                    or cr["id"] in t.get("change_requests", [])
                )
            ]
            for status in TASK_STATUSES
        },
        **candidates,
        "owner_confirmed_impact": [
            {"task": task["id"], **assessment}
            for task in s.tasks
            if (assessment := task_tracking.latest_task_impact(task, cr["id"])) is not None
        ],
        "unresolved_scope": ["Candidate matches are not a complete blast-radius claim; owner confirmation is required."],
        "risks": ["Indirect or unreferenced dependencies may not appear in static candidate matches."],
        "deployments_to_review": s.project["deployments"],
    }
    if args.rationale is not None:
        report["gate_assessment"] = assess_change_gates(s, cr, args.gate_impact, args.rationale)
    elif args.gate_impact:
        raise SdlcError("--gate-impact requires --rationale.")
    print(json.dumps(report, indent=2))
    return 0


def cmd_cr_classify(args) -> int:
    s = state_store.open_store(args)
    cr_id = args.id.upper()
    by, rationale = args.by.strip(), args.rationale.strip()
    if not by or not rationale:
        raise SdlcError(f"{cr_id} requires a named decision maker and a non-blank rationale.")

    def eligible_cr() -> dict:
        cr = s.find(s.change_requests, cr_id, "change request")
        events = s.history()
        if cr.get("status") != "approved" or tracker_validation.cr_audit_issues(cr, events):
            raise SdlcError(f"{cr_id} must have a valid human approval before classification.")
        if gates.neutral_classification(cr, events) is not None:
            raise SdlcError(f"{cr_id} already has a requirement-neutral classification.")
        gates.verify_cr_document(cr, gates.artifact_bytes(s, cr["document"]))
        gates.require_no_cr_revisions(s, cr_id, events)
        gates.require_unchanged_cr_scope(s, cr, gates.approved_register_for_neutral_cr(s))
        return cr

    cr = eligible_cr()
    print(f"{cr_id}: {cr['title']}; review {cr['document']} and confirm its requirement scope is unchanged.")
    seams.confirm_human(f"CLASSIFY {cr_id} REQUIREMENT-NEUTRAL")
    s.load_all()
    current = eligible_cr()
    if current != cr:
        raise SdlcError(f"{cr_id} changed during confirmation. Review it again.")
    decision = {"kind": args.classification, "by": by, "at": seams.now(), "rationale": rationale}
    current["classification"] = decision
    s._save(CR_FILENAME, s.change_requests)
    s.log("cr-classify", id=cr_id, at=decision["at"], classification=decision,
          requirements=current["requirements"], document_hash=current["document_hash"])
    print(f"{cr_id} classified as requirement-neutral by {by}; request G1 to baseline it.")
    return 0


def cmd_cr_decide(args) -> int:
    s = state_store.open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    by = args.by.strip()
    if not by:
        raise SdlcError(f"{cr['id']} requires a non-blank approver name (--by).")
    if cr["status"] not in ("triaged", "proposed"):
        raise SdlcError(
            f"{cr['id']} must be triaged before human approval or rejection; "
            "legacy proposed requests remain eligible."
        )
    if args.action == "approve":
        document_hash = gates.artifact_digest(gates.artifact_bytes(s, cr["document"]), cr["document"])
    else:
        document_hash = None
    evidence = (
        github_approvals.require_pr_evidence(s, args, by, {cr["document"]: document_hash})
        if args.action == "approve" else None
    )
    print(f"{cr['id']}: {cr['title']} ({', '.join(cr['requirements'])}); review {cr['document']}.")
    if evidence:
        print(f"GitHub evidence: approving review by @{evidence['login']} on PR #{evidence['pull_request']} "
              f"at {evidence['reviewed_commit'][:12]}")
    seams.confirm_human(f"{args.action.upper()} {cr['id']}")
    s.load_all()
    current = s.find(s.change_requests, cr["id"], "change request")
    if current != cr:
        raise SdlcError(f"{cr['id']} changed during confirmation. Review it again.")
    if document_hash is not None and gates.artifact_digest(
        gates.artifact_bytes(s, current["document"]), current["document"]
    ) != document_hash:
        raise SdlcError(f"{cr['id']} document changed during confirmation. Review it again.")
    at = seams.now()
    github = {"github_evidence": evidence} if evidence else {}
    current.update(status="approved" if args.action == "approve" else "rejected",
                   decided_by=by, decided_at=at, note=args.note or "", document_hash=document_hash, **github)
    s._save(CR_FILENAME, s.change_requests)
    s.log(f"cr-{args.action}", id=cr["id"], by=by, note=current["note"], at=at, document_hash=document_hash,
          **github)
    print(f"{cr['id']} {current['status']} by {by}.")
    return 0
