"""Lifecycle gates, gate artifacts and gate evidence packets."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from . import (
    apicm_cli, autonomy_policy, baseline_records, change_control, deployment_records,
    documentation, github_approvals, qa, reports, requirement_discussion, requirement_register, risk_routing, seams,
    state_store, sync_state, tracker_validation, ux_workflow, verification_runner,
)
from .core import (
    CR_ARTIFACT, CR_FILENAME, DISCUSSION_ARTIFACT, DISCUSSION_FILENAME, GATE_ORDER, GATES,
    REQ_MATURITIES, REQUIREMENTS_ARTIFACT, SdlcError,
)


# ---------------------------------------------------------------------- gates

def artifact_bytes(s: state_store.Store, artifact: str) -> bytes:
    requested = Path(artifact)
    if not requested.is_absolute():
        requested = s.map_project_path(requested)
    relative = s.rel(artifact)
    if requested.as_posix() != relative:
        raise SdlcError(f"Artifact no longer resolves to its reviewed path: {artifact}")
    path = s.root / relative
    if not path.is_file():
        raise SdlcError(f"Artifact must be a regular file: {artifact}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise SdlcError(f"Cannot read artifact {artifact}: {exc}") from exc


def artifact_digest(content: bytes, artifact: str) -> str:
    try:
        normalized = content.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeError as exc:
        raise SdlcError(f"Artifact must be UTF-8: {artifact}") from exc
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def verify_gate_artifacts(s: state_store.Store, gate_id: str, gate: dict) -> dict[str, bytes]:
    artifacts = gate.get("artifacts", [])
    hashes = gate.get("artifact_hashes")
    if not artifacts or not isinstance(hashes, dict) or set(hashes) != set(artifacts):
        raise SdlcError(f"{gate_id} has no complete artifact hashes. Request {gate_id} again.")
    contents = {}
    for artifact in artifacts:
        try:
            content = artifact_bytes(s, artifact)
            digest = artifact_digest(content, artifact)
        except SdlcError as exc:
            raise SdlcError(f"{gate_id}: {exc} Request {gate_id} again.") from exc
        if digest != hashes[artifact]:
            raise SdlcError(f"{gate_id} artifact changed: {artifact}. Request {gate_id} again.")
        contents[artifact] = content
    return contents


def neutral_classification(cr: dict, events: list[dict]) -> dict | None:
    cr_id = cr["id"]
    decisions = [
        event for event in events
        if event.get("event") == "cr-classify" and event.get("id") == cr_id
    ]
    if "classification" not in cr and not decisions:
        return None
    decision = cr.get("classification")
    if (
        cr.get("status") not in ("approved", "baselined")
        or not isinstance(decision, dict)
        or decision.get("kind") != "requirement-neutral"
        or any(
            not isinstance(decision.get(key), str) or not decision[key].strip()
            for key in ("by", "at", "rationale")
        )
        or len(decisions) != 1
        or decisions[0].get("classification") != decision
        or decisions[0].get("requirements") != cr.get("requirements")
        or decisions[0].get("document_hash") != cr.get("document_hash")
    ):
        raise SdlcError(f"{cr_id} has invalid or ambiguous requirement-neutral classification evidence.")
    return decision


def baseline_change_request_issues(
    s: state_store.Store, baseline_id: str, manifest: dict, approval_event: dict, events: list[dict]
) -> list[str]:
    errors = []
    changes = manifest.get("change_requests", [])
    if not isinstance(changes, list) or any(
        not isinstance(change, dict) or not isinstance(change.get("id"), str)
        for change in changes
    ):
        return [f"{baseline_id} has invalid approved change-request links."]
    change_ids = [change["id"] for change in changes]
    if len(set(change_ids)) != len(change_ids):
        errors.append(f"{baseline_id} has duplicate approved change-request links.")
    approved_ids = approval_event.get("baselined_changes")
    if approved_ids is not None and approved_ids != change_ids:
        errors.append(f"{baseline_id} change-request links do not match G1 approval history.")

    artifacts = manifest.get("artifacts", {})
    if not isinstance(artifacts, dict):
        return [*errors, f"{baseline_id} has invalid snapshot artifact metadata."]
    if CR_ARTIFACT not in artifacts:
        if any("classification" in change for change in changes):
            errors.append(f"{baseline_id} classifies a change request without a CR register snapshot.")
        return errors

    cr_path = (
        f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}/files/{CR_ARTIFACT}"
    )
    try:
        snapshot_records = json.loads(artifact_bytes(s, cr_path))
    except (SdlcError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [*errors, f"{baseline_id} has invalid change-request snapshot data: {exc}"]
    if not isinstance(snapshot_records, list) or any(
        not isinstance(record, dict) or not isinstance(record.get("id"), str)
        for record in snapshot_records
    ):
        return [*errors, f"{baseline_id} has an invalid change-request register snapshot."]
    snapshots = {record["id"]: record for record in snapshot_records}
    if len(snapshots) != len(snapshot_records):
        errors.append(f"{baseline_id} has duplicate change requests in its register snapshot.")

    live_crs = {record.get("id"): record for record in s.change_requests}
    for change in changes:
        cr_id = change["id"]
        snapshot = snapshots.get(cr_id)
        if snapshot is None:
            errors.append(f"{baseline_id} is missing the snapshot for linked change request {cr_id}.")
            continue
        if any(change.get(field) != snapshot.get(field) for field in ("decided_by", "decided_at")):
            errors.append(f"{baseline_id} decision details for {cr_id} do not match its CR snapshot.")
        try:
            classification = neutral_classification(snapshot, events)
        except SdlcError as exc:
            errors.append(str(exc))
            continue
        if classification is None:
            if "classification" in change:
                errors.append(f"{baseline_id} has classification details for unclassified {cr_id}.")
        elif change.get("classification") != classification:
            errors.append(f"{baseline_id} classification for {cr_id} does not match its CR snapshot.")
        live_cr = live_crs.get(cr_id)
        if classification is not None and live_cr is not None:
            try:
                live_classification = neutral_classification(live_cr, events)
            except SdlcError as exc:
                errors.append(str(exc))
            else:
                if live_classification != classification:
                    errors.append(f"{cr_id} classification does not match its approved baseline snapshot.")
        if live_cr is not None and live_cr.get("status") == "baselined" and (
            live_cr.get("baseline") != baseline_id
        ):
            errors.append(f"{cr_id} baseline association does not match {baseline_id}.")
    return errors


def require_no_cr_revisions(s: state_store.Store, cr_id: str, events: list[dict]) -> None:
    if any(
        revision.get("cr") == cr_id
        for requirement in s.requirements for revision in requirement.get("history", [])
    ) or any(
        event.get("cr") == cr_id and "revision" in event
        for event in events
    ):
        raise SdlcError(f"{cr_id} has requirement revisions and cannot use the requirement-neutral route.")


def require_unchanged_cr_scope(s: state_store.Store, cr: dict, approved_register: list[dict]) -> None:
    scope = cr.get("requirements")
    if not isinstance(scope, list) or not scope or any(not isinstance(rid, str) for rid in scope):
        raise SdlcError(f"{cr['id']} needs a valid, non-empty requirement scope.")
    approved = {req["id"]: req for req in approved_register}
    live = {req["id"]: req for req in s.requirements}
    fields = ("title", "type", "priority", "acceptance", "deferral_reason", "target_release")
    for rid in scope:
        before, after = approved.get(rid), live.get(rid)
        if (
            before is None or after is None
            or (before["status"] == "removed") != (after["status"] == "removed")
            or any(before.get(field) != after.get(field) for field in fields)
        ):
            raise SdlcError(f"{cr['id']} requirement scope differs from the approved baseline at {rid}.")


def approved_register_for_neutral_cr(s: state_store.Store) -> list[dict]:
    if not (baseline_id := baseline_records.latest_baseline_id(s)):
        raise SdlcError("Requirement-neutral classification requires an existing approved G1 baseline.")
    return baseline_records.load_baseline(s, baseline_id)[1]


def changes_for_baseline(s: state_store.Store) -> list[dict]:
    applied: dict[str, set[str]] = {}
    for requirement in s.requirements:
        for revision in requirement.get("history", []):
            if cr_id := revision.get("cr"):
                applied.setdefault(cr_id, set()).add(requirement["id"])
    events = s.history()
    if issues := tracker_validation.missing_change_records(s, events):
        raise SdlcError(issues[0])
    changes = []
    approved_register = None
    for cr in s.change_requests:
        ids = applied.get(cr["id"])
        if cr["status"] != "approved":
            continue
        classification = neutral_classification(cr, events)
        if not ids and classification is None:
            continue
        if issues := tracker_validation.cr_audit_issues(cr, events):
            raise SdlcError(issues[0])
        if classification is not None:
            require_no_cr_revisions(s, cr["id"], events)
            if approved_register is None:
                approved_register = approved_register_for_neutral_cr(s)
            require_unchanged_cr_scope(s, cr, approved_register)
        else:
            missing = sorted(set(cr["requirements"]) - (ids or set()))
            if missing:
                raise SdlcError(f"{cr['id']} is partially applied; finish changes for {', '.join(missing)} before requesting G1.")
        changes.append(cr)
    return changes


def verify_cr_document(cr: dict, data: bytes) -> None:
    if artifact_digest(data, cr["document"]) != cr.get("document_hash"):
        raise SdlcError(f"{cr['id']} document changed after approval. Submit a new change request.")


def require_g1_scope_controls(s: state_store.Store) -> None:
    if issues := tracker_validation.discussion_state_issues(s):
        raise SdlcError(issues[0])
    unresolved = []
    for requirement in s.requirements:
        if requirement.get("status") == "removed":
            continue
        deferred = all(
            isinstance(requirement.get(field), str) and requirement[field].strip()
            for field in ("deferral_reason", "target_release")
        )
        maturity = requirement_register.effective_requirement_maturity(requirement)
        if maturity not in REQ_MATURITIES:
            unresolved.append(requirement.get("id", "Unknown requirement"))
            continue
        if maturity == "agreed" and "maturity" in requirement:
            owners = requirement_register.requirement_owners(requirement)
            endorsements = requirement_register.requirement_endorsements(requirement)
            latest = {}
            for endorsement in endorsements:
                owner_key = endorsement["owner"].casefold()
                if owner_key in latest:
                    raise SdlcError(
                        f"{requirement['id']} has duplicate current endorsements for {endorsement['owner']}."
                    )
                latest[owner_key] = endorsement["decision"]
            if not owners or any(latest.get(owner.casefold()) != "endorsed" for owner in owners):
                unresolved.append(requirement.get("id", "Unknown requirement"))
                continue
        if maturity != "agreed" and not deferred:
            unresolved.append(requirement.get("id", "Unknown requirement"))
    if unresolved:
        raise SdlcError(
            "G1 requires every in-scope requirement to be agreed or explicitly deferred: "
            + ", ".join(unresolved)
        )
    questions, _ = requirement_discussion.discussion_records(s)
    blocking = [
        question["id"] for question in questions
        if question.get("status") == "open" and question.get("blocking") is True
    ]
    if blocking:
        raise SdlcError(
            "Open blocking questions prevent G1: " + ", ".join(blocking)
        )


def require_ux_for_g3(s: state_store.Store) -> None:
    if "ux" in s.project and not s.approved("UX"):
        raise SdlcError("UX must be approved for the current G1 baseline before G3.")


def capture_existing_code_commit(s: state_store.Store) -> str:
    try:
        repository = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=s.root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SdlcError(f"Cannot identify the Git repository for the brownfield baseline: {exc}") from exc
    if repository.returncode != 0:
        raise SdlcError("Brownfield G1 requires a Git repository with an existing commit.")
    if Path(repository.stdout.strip()).resolve() != s.root.resolve():
        raise SdlcError("Brownfield G1 must be requested from the Git repository root.")
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=s.root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SdlcError(f"Cannot verify the Git worktree for the brownfield baseline: {exc}") from exc
    if status.returncode != 0:
        raise SdlcError("Cannot verify the Git worktree for the brownfield baseline.")
    if status.stdout.strip():
        raise SdlcError("Brownfield G1 requires a clean Git worktree; commit or resolve changes first.")
    try:
        head = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=s.root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SdlcError(f"Cannot capture the Git commit for the brownfield baseline: {exc}") from exc
    commit = head.stdout.strip().lower()
    if head.returncode != 0 or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise SdlcError("Brownfield G1 requires an existing Git commit to record as the baseline.")
    return commit


def g1_request_parts(
    s: state_store.Store, gate: dict, explicit: list[str]
) -> tuple[list[str], dict[str, bytes], dict, list[dict]]:
    """Artifacts, contents, request details and baselined CRs for a G1 (or combined G1) request."""
    if not [r for r in s.requirements if r["status"] != "removed"]:
        raise SdlcError("Register requirements (req add) before requesting G1.")
    details = {}
    if s.project.get("mode") == "brownfield":
        details["existing_code_commit"] = capture_existing_code_commit(s)
    effective_baseline = gate.get("effective_baseline")
    if gate.get("status") == "approved":
        effective_baseline = gate.get("baseline")
    if effective_baseline:
        if baseline_records.latest_baseline_id(s) != effective_baseline:
            raise SdlcError("G1 effective baseline does not match the latest approved snapshot.")
        details["effective_baseline"] = effective_baseline
    changes = changes_for_baseline(s)
    require_g1_scope_controls(s)
    sources = [*explicit, REQUIREMENTS_ARTIFACT, *(cr["document"] for cr in changes)]
    if (s.dir / DISCUSSION_FILENAME).is_file():
        sources.append(DISCUSSION_ARTIFACT)
    artifacts = list(dict.fromkeys(s.rel(a) for a in sources))
    if changes and s.project.get("mode") == "brownfield":
        srs = s.docs_relative("requirements", "srs.md")
        if srs not in artifacts:
            label = "revised " if any("classification" not in cr for cr in changes) else ""
            raise SdlcError(f"Include the {label}SRS with --artifact {srs} before requesting G1.")
    contents = {artifact: artifact_bytes(s, artifact) for artifact in artifacts}
    for cr in changes:
        verify_cr_document(cr, contents[cr["document"]])
    if CR_ARTIFACT not in contents:
        if not (s.root / CR_ARTIFACT).exists():
            s._save(CR_FILENAME, [])
        contents[CR_ARTIFACT] = artifact_bytes(s, CR_ARTIFACT)
        artifacts.append(CR_ARTIFACT)
    return artifacts, contents, details, changes


def g1_approval(
    s: state_store.Store, gate: dict, contents: dict[str, bytes], by: str, decided_at: str
) -> tuple[dict, list[dict]]:
    """Recheck verified G1 contents against live registers and snapshot the new baseline."""
    require_g1_scope_controls(s)
    if s.project.get("mode") == "brownfield" and not re.fullmatch(
        r"(?:[0-9a-f]{40}|[0-9a-f]{64})",
        gate.get("existing_code_commit", ""),
    ):
        raise SdlcError("Brownfield G1 request has no valid existing-code commit SHA. Request G1 again.")
    if REQUIREMENTS_ARTIFACT not in contents or CR_ARTIFACT not in contents:
        raise SdlcError("G1 request does not include the requirements and CR registers. Request G1 again.")
    if json.loads(contents[REQUIREMENTS_ARTIFACT]) != s.requirements:
        raise SdlcError("G1 requirements changed while being read. Request G1 again.")
    if json.loads(contents[CR_ARTIFACT]) != s.change_requests:
        raise SdlcError("G1 change requests changed while being read. Request G1 again.")
    if (s.dir / DISCUSSION_FILENAME).is_file() and DISCUSSION_ARTIFACT not in contents:
        raise SdlcError(
            "Requirement discussions were added after G1 was requested. Request G1 again."
        )
    if DISCUSSION_ARTIFACT in contents and json.loads(contents[DISCUSSION_ARTIFACT]) != s.discussions:
        raise SdlcError("G1 requirement discussions changed while being read. Request G1 again.")
    changes = changes_for_baseline(s)
    for cr in changes:
        if cr["document"] not in contents:
            raise SdlcError(f"G1 request does not include {cr['id']}. Request G1 again.")
        verify_cr_document(cr, contents[cr["document"]])
    return baseline_records.snapshot_baseline(s, gate, contents, by, decided_at, changes), changes


def promote_g1(s: state_store.Store, gate: dict, baseline: dict, changes: list[dict]) -> None:
    """G1 approval promotes reviewed requirements and closes the baselined CRs."""
    for r in s.requirements:
        if r["status"] in ("draft", "change-pending"):
            r["status"] = "baselined"
    s._save("requirements.json", s.requirements)
    if changes:
        for cr in changes:
            cr.update(status="baselined", baseline=baseline["baseline"])
        s._save(CR_FILENAME, s.change_requests)
    gate.pop("effective_baseline", None)


def cmd_gate_request(args) -> int:
    s = state_store.open_store(args)
    gate_id = args.gate.upper()
    gate = s.gate(gate_id)
    earlier_gates = ("G1", "G2") if gate_id == "UX" else GATE_ORDER[:GATE_ORDER.index(gate_id)]
    for earlier in earlier_gates:
        if not s.approved(earlier):
            raise SdlcError(f"{earlier} must be approved before requesting {gate_id}.")
    request_details = {}
    if gate_id == "UX":
        requirement_register.require_requirements_approval(s, "request UX")
        request_details["requirements_baseline"] = s.gate("G1").get("baseline")
    if gate_id == "G3":
        require_ux_for_g3(s)
    if gate_id == "G3" and not s.tasks:
        raise SdlcError("Add planned tasks (task add) before requesting G3.")
    if gate_id == "G4":
        if documentation.documentation_enabled(s) and (missing := documentation.missing_documentation_outcomes(s)):
            raise SdlcError(documentation.documentation_outcome_message(missing))
        open_tasks = [t["id"] for t in s.tasks if t["status"] not in ("done", "cancelled")]
        if open_tasks:
            raise SdlcError("All tasks must be done or cancelled before G4. Open: " + ", ".join(open_tasks))
    if gate_id == "G1":
        artifacts, contents, g1_details, _ = g1_request_parts(s, gate, args.artifact)
        request_details.update(g1_details)
    else:
        artifacts = list(dict.fromkeys(s.rel(a) for a in args.artifact))
    if gate_id == "UX":
        required_ux_artifacts = {s.rel(artifact) for artifact in ux_workflow.UX_REQUIRED_ARTIFACTS}
        if missing := required_ux_artifacts.difference(artifacts):
            raise SdlcError("UX request must include: " + ", ".join(sorted(missing)))
        if not ux_workflow.report_ux_check(s):
            raise SdlcError("UX request blocked by errors reported by `ux check`.")
        prototype = s.project_path("docs/ux/prototype")
        artifacts = list(dict.fromkeys([
            *artifacts,
            *(s.rel(str(path)) for path in sorted(prototype.rglob("*"))
              if path.is_file() and path.suffix.lower() in (".html", ".css")),
        ]))
    if gate_id != "G1":
        contents = {artifact: artifact_bytes(s, artifact) for artifact in artifacts}
    hashes = {artifact: artifact_digest(data, artifact) for artifact, data in contents.items()}
    if gate_id == "G3":
        eligibility_path = autonomy_policy.autonomy_eligibility_path(s)
        if (s.root / eligibility_path).exists() and eligibility_path not in contents:
            raise SdlcError(
                f"Include {eligibility_path} with --artifact when requesting G3; "
                "an unreviewed eligibility file cannot authorize autonomous completion."
            )
        if eligibility_path in contents:
            eligibility = autonomy_policy.validate_autonomy_eligibility(s, contents[eligibility_path])
            request_details["autonomy_binding"] = autonomy_policy.autonomy_g3_binding(s, hashes, eligibility)
    if gate_id == "G4":
        qa.qa_request_checks(s, args, "g4")
    gate.clear()
    gate.update(
        status="pending", summary=args.summary, artifacts=artifacts, artifact_hashes=hashes,
        requested_at=seams.now(), **request_details,
    )
    s._save("project.json", s.project)
    s.log("gate-request", gate=gate_id, artifacts=artifacts, artifact_hashes=hashes,
          summary=args.summary, **request_details)
    print(f"{gate_id} requested. A human must review {', '.join(artifacts)} and run:")
    print(f"  python sdlc/tools/sdlc.py gate approve {gate_id} --by <name>   (or gate reject)")
    return 0


def _decide(args, decision: str) -> int:
    s = state_store.open_store(args)
    gate_id = args.gate.upper()
    by = args.by.strip()
    if not by:
        raise SdlcError(f"{gate_id} requires a non-blank approver name (--by).")
    gate = s.gate(gate_id)
    if gate["status"] != "pending":
        raise SdlcError(f"{gate_id} is '{gate['status']}', not pending. Request it first.")
    evidence = None
    if decision == "approve":
        verify_gate_artifacts(s, gate_id, gate)
        evidence = github_approvals.require_pr_evidence(s, args, by, gate.get("artifact_hashes") or {})
    print(f"{gate_id} {GATES[gate_id][0]}: {gate.get('summary', '')}")
    print("Artifacts: " + ", ".join(gate.get("artifacts", [])))
    if evidence:
        print(f"GitHub evidence: approving review by @{evidence['login']} on PR #{evidence['pull_request']} "
              f"at {evidence['reviewed_commit'][:12]}")
    seams.confirm_human(f"{decision.upper()} {gate_id}")
    s.load_all()
    current_gate = s.gate(gate_id)
    if current_gate != gate:
        raise SdlcError(f"{gate_id} request changed during confirmation. Review the current request again.")
    gate = current_gate
    decided_at = seams.now()
    baseline = {}
    changes = []
    if gate_id == "UX":
        baseline["requirements_baseline"] = gate.get("requirements_baseline")
    if decision == "approve":
        if gate_id == "G3":
            require_ux_for_g3(s)
        if gate_id == "UX" and (
            not s.approved("G1") or not s.approved("G2")
            or gate.get("requirements_baseline") != s.gate("G1").get("baseline")
        ):
            raise SdlcError("UX must be requested again after G1 and G2 are approved for the current baseline.")
        contents = verify_gate_artifacts(s, gate_id, gate)
        if gate_id == "G3":
            autonomy_policy.assert_autonomy_g3_binding(s, gate, contents)
        if gate_id == "G1":
            baseline, changes = g1_approval(s, gate, contents, by, decided_at)
    github = {"github_evidence": evidence} if evidence else {}
    gate.update(
        status="approved" if decision == "approve" else "rejected",
        decided_by=by,
        decided_at=decided_at,
        note=args.note or "",
        **baseline,
        **github,
    )
    if decision == "approve" and gate_id == "G1":
        promote_g1(s, gate, baseline, changes)
    s._save("project.json", s.project)
    s.log(f"gate-{decision}", gate=gate_id, by=by, note=args.note or "", at=decided_at,
          artifact_hashes=gate.get("artifact_hashes"),
          autonomy_binding=gate.get("autonomy_binding"), **baseline, **github)
    print(f"{gate_id} {gate['status']} by {by}.")
    return 0


def cmd_gate_approve(args) -> int:
    return _decide(args, "approve")


def cmd_gate_reject(args) -> int:
    return _decide(args, "reject")


def cmd_gate_check(args) -> int:
    s = state_store.open_store(args)
    gate_id = args.gate.upper()
    status = s.gate(gate_id)["status"]
    if gate_id == "UX" and status == "approved" and not s.approved("UX"):
        status = "stale"
    if gate_id == "G3" and status == "approved":
        gate = s.gate(gate_id)
        path = autonomy_policy.autonomy_eligibility_path(s)
        if (s.root / path).exists() or gate.get("autonomy_binding") is not None:
            try:
                change_control.reuse_gate_evidence(s, "G3", s.history())
            except SdlcError as exc:
                status = "stale"
                print(f"G3 autonomy eligibility: {exc}")
    print(f"{gate_id}: {status}")
    return 0 if status == "approved" else 1


def gate_evidence_tracker_snapshot(s: state_store.Store) -> dict:
    gate_ids = [*GATE_ORDER]
    if "ux" in s.project:
        gate_ids.append("UX")
    return {
        "project": {
            "name": s.project.get("name"),
            "mode": s.project.get("mode"),
            "phase": s.project.get("phase"),
        },
        "requirements": [
            {
                "id": item.get("id"),
                "title": item.get("title"),
                "priority": item.get("priority"),
                "status": item.get("status"),
                "maturity": item.get("maturity"),
            }
            for item in sorted(s.requirements, key=lambda record: record.get("id", ""))
        ],
        "tasks": [
            {
                "id": item.get("id"),
                "title": item.get("title"),
                "type": item.get("type"),
                "status": item.get("status"),
                "requirements": sorted(item.get("requirements", [])),
                "milestone": item.get("milestone"),
            }
            for item in sorted(s.tasks, key=lambda record: record.get("id", ""))
        ],
        "change_requests": [
            {
                "id": item.get("id"),
                "status": item.get("status"),
                "requirements": sorted(item.get("requirements", [])),
            }
            for item in sorted(s.change_requests, key=lambda record: record.get("id", ""))
        ],
        "milestones": [
            {
                "id": item.get("id"),
                "title": item.get("title", item.get("name")),
                "status": item.get("status"),
            }
            for item in sorted(s.milestones, key=lambda record: record.get("id", ""))
        ],
        "gates": [
            {
                "id": gate_id,
                "status": s.gate(gate_id).get("status"),
                "baseline": s.gate(gate_id).get("baseline"),
            }
            for gate_id in gate_ids
        ],
        "deployments": [
            {
                "id": item.get("id"),
                "status": deployment_records.deployment_status_label(item),
                "environment": item.get("env"),
                "version": item.get("version"),
                "baseline": item.get("baseline_id"),
            }
            for item in sorted(
                s.project.get("deployments", []), key=lambda record: record.get("id", "")
            )
        ],
    }


def gate_evidence_artifacts(s: state_store.Store) -> list[dict]:
    records = []
    gate_ids = [*GATE_ORDER]
    if "ux" in s.project:
        gate_ids.append("UX")
    for gate_id in gate_ids:
        gate = s.gate(gate_id)
        paths = gate.get("artifacts", [])
        hashes = gate.get("artifact_hashes", {})
        paths = paths if isinstance(paths, list) else []
        hashes = hashes if isinstance(hashes, dict) else {}
        artifacts = {
            artifact for artifact in paths + list(hashes)
            if isinstance(artifact, str)
        }
        for artifact in sorted(artifacts):
            expected = hashes.get(artifact)
            current = None
            status = "unsupported"
            try:
                path = s.project_path(artifact)
                requirement_discussion.refuse_symlink_components(s.root, path, "Gate evidence artifact")
                content = artifact_bytes(s, artifact)
            except SdlcError:
                try:
                    path = s.project_path(artifact)
                except SdlcError:
                    status = "unsupported"
                else:
                    status = "missing" if not path.exists() else "unsupported"
            else:
                try:
                    current = artifact_digest(content, artifact)
                except SdlcError:
                    status = "unsupported"
                else:
                    if expected is None:
                        status = "missing"
                    elif not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                        status = "unsupported"
                    else:
                        status = "current" if expected == current else "stale"
            records.append({
                "gate": gate_id,
                "gate_status": gate.get("status", "unknown"),
                "path": artifact,
                "expected_sha256": expected,
                "current_sha256": current,
                "status": status,
            })
    return records


def gate_evidence_verification_status(s: state_store.Store, evidence: dict) -> str:
    if evidence.get("result") == "skipped":
        return "skipped"
    if evidence.get("result") == "unsupported":
        return "unsupported"
    return verification_runner.verification_result_freshness(s, evidence)


def gate_evidence_verification(s: state_store.Store) -> list[dict]:
    try:
        commands = verification_runner.load_verification_commands(s)
    except SdlcError as exc:
        return [{
            "name": "verification registry",
            "stage": "release",
            "status": "unsupported",
            "detail": str(exc),
        }]

    events = [
        event for event in s.history()
        if event.get("event") == "verification-run" and isinstance(event.get("name"), str)
    ]
    configured_names = {command["name"] for command in commands}
    event_names = {event["name"] for event in events}
    names = sorted(configured_names | event_names)
    if not names:
        return [{
            "name": "verification commands",
            "stage": "release",
            "status": "missing",
            "detail": "No verification commands are configured.",
        }]

    rows = []
    for name in names:
        command_error = None
        if name in configured_names:
            try:
                verification_runner.select_verification_command(s, name)
            except SdlcError as exc:
                command_error = str(exc)
        matching = [event for event in events if event["name"] == name]
        stages = {"focused", "release"} if name in configured_names else set()
        stages.update(
            event.get("stage", "focused")
            for event in matching
            if isinstance(event.get("stage", "focused"), str)
        )
        for stage in sorted(stages, key=lambda value: (value != "focused", value)):
            stage_events = [
                event for event in matching
                if event.get("stage", "focused") == stage
            ]
            evidence = stage_events[-1] if stage_events else None
            if evidence is not None:
                status = gate_evidence_verification_status(s, evidence)
            elif command_error:
                status = "unsupported"
            else:
                status = "unrun"
            row = {
                "name": name,
                "stage": stage,
                "status": status,
            }
            if command_error and evidence is None:
                row["detail"] = command_error
            if evidence is not None:
                row.update({
                    "result": evidence.get("result"),
                    "exit_code": evidence.get("exit_code"),
                    "duration_ms": evidence.get("duration_ms"),
                    "at": evidence.get("at"),
                })
            rows.append(row)
    return rows


def gate_evidence_open_questions(s: state_store.Store) -> dict:
    try:
        questions, _ = requirement_discussion.discussion_records(s)
    except SdlcError as exc:
        return {"status": "unavailable", "detail": str(exc), "items": []}
    return {
        "status": "available",
        "items": [
            {
                "id": question.get("id"),
                "text": question.get("text"),
                "blocking": question.get("blocking"),
                "requirements": sorted(question.get("requirements", [])),
                "recommended_default": question.get("recommended_default"),
            }
            for question in sorted(questions, key=lambda record: record.get("id", ""))
            if question.get("status") == "open"
        ],
    }


def gate_evidence_pending_sync(s: state_store.Store) -> dict:
    try:
        entries = sync_state.load_pending_sync_state(s)["entries"]
    except SdlcError as exc:
        return {"status": "unavailable", "detail": str(exc), "entries": []}
    snapshot = [
        {
            "id": entry["id"],
            "repository": entry["repository"],
            "project": entry["project"],
            "checkpoint": entry["checkpoint"],
            "decision": entry["decision"],
            "status": entry["status"],
            "action_ids": sorted(entry["action_ids"]),
            "resolved_action_ids": sorted(entry["resolved_action_ids"]),
            "preview_sha256": entry["preview_sha256"],
        }
        for entry in sorted(entries, key=lambda record: record["id"])
    ]
    return {
        "status": "pending" if any(item["status"] == "pending" for item in snapshot) else "clear",
        "entries": snapshot,
    }


def gate_evidence_markdown(payload: dict) -> str:
    fingerprint = payload["input_sha256"]
    gate_id = payload["gate"]
    lines = [
        f"# Gate evidence packet - {gate_id}",
        "",
        f"Input fingerprint: `{fingerprint}`",
        "",
        "This packet is read-only evidence. It does not execute product checks, request or approve "
        "a gate, or authorize deployment.",
        "",
        "## Current tracker",
        "",
        "```json",
        json.dumps(payload["tracker"], ensure_ascii=False, sort_keys=True, indent=2).replace(
            "`", "\\u0060"
        ),
        "```",
        "",
        "## Gate artifact hashes",
        "",
        "| Gate | Gate status | Source path | Recorded SHA-256 | Current SHA-256 | Freshness |",
        "|---|---|---|---|---|---|",
    ]
    artifacts = payload["artifacts"]
    if artifacts:
        for item in artifacts:
            lines.append(
                f"| {baseline_records.markdown_table_cell(item['gate'])} | "
                f"{baseline_records.markdown_table_cell(item['gate_status'])} | "
                f"{baseline_records.markdown_table_cell(item['path'])} | "
                f"{baseline_records.markdown_table_cell(item['expected_sha256']) or '-'} | "
                f"{baseline_records.markdown_table_cell(item['current_sha256']) or '-'} | "
                f"{baseline_records.markdown_table_cell(item['status'])} |"
            )
    else:
        lines.append("| - | - | No gate artifacts recorded | - | - | missing |")

    lines.extend(["", "## Traceability", "", payload["traceability"].rstrip(), ""])
    validation = payload["validation"]
    validation_status = "passed" if validation["exit_code"] == 0 else "failed"
    lines.extend([
        "## Local validation",
        "",
        f"Result: **{validation_status}** (exit code {validation['exit_code']})",
        "",
    ])
    for label in ("errors", "warnings"):
        entries = validation[label]
        lines.append(f"{label.title()}:")
        if entries:
            lines.extend(f"- {baseline_records.markdown_table_cell(entry)}" for entry in entries)
        else:
            lines.append("- None")
        lines.append("")

    lines.extend([
        "## Verification outcomes",
        "",
        "| Command | Stage | Status | Result | Exit code | Duration (ms) | Recorded at | Details |",
        "|---|---|---|---|---:|---:|---|---|",
    ])
    for item in payload["verification"]:
        lines.append(
            f"| {baseline_records.markdown_table_cell(item.get('name'))} | "
            f"{baseline_records.markdown_table_cell(item.get('stage'))} | "
            f"{baseline_records.markdown_table_cell(item.get('status'))} | "
            f"{baseline_records.markdown_table_cell(item.get('result')) or '-'} | "
            f"{baseline_records.markdown_table_cell(item.get('exit_code')) or '-'} | "
            f"{baseline_records.markdown_table_cell(item.get('duration_ms')) or '-'} | "
            f"{baseline_records.markdown_table_cell(item.get('at')) or '-'} | "
            f"{baseline_records.markdown_table_cell(item.get('detail')) or '-'} |"
        )
    if not payload["verification"]:
        lines.append("| - | release | missing | - | - | - | - | - |")
    lines.extend(["", "## Open questions", ""])
    questions = payload["open_questions"]
    if questions["status"] != "available":
        lines.append(f"Unavailable: {baseline_records.markdown_table_cell(questions.get('detail'))}")
    elif questions["items"]:
        lines.extend([
            "| ID | Question | Blocking | Requirements | Recommended default |",
            "|---|---|---|---|---|",
        ])
        for item in questions["items"]:
            lines.append(
                f"| {baseline_records.markdown_table_cell(item.get('id'))} | "
                f"{baseline_records.markdown_table_cell(item.get('text'))} | "
                f"{baseline_records.markdown_table_cell(item.get('blocking'))} | "
                f"{baseline_records.markdown_table_cell(item.get('requirements')) or '-'} | "
                f"{baseline_records.markdown_table_cell(item.get('recommended_default')) or '-'} |"
            )
    else:
        lines.append("No open questions.")
    if "risk_routing" in payload:
        lines.extend([
            "",
            risk_routing.risk_routing_markdown(
                payload["risk_routing"], baseline_records.markdown_table_cell
            ).rstrip(),
            "",
        ])
    if "apicm" in payload:
        lines.extend([
            "## APICM (informational)",
            "",
            apicm_cli.format_apicm_lifecycle_summary(payload["apicm"]),
            "",
        ])
    lines.extend([
        "",
        "## Pending Project sync",
        "",
        f"Status: **{baseline_records.markdown_table_cell(payload['pending_sync']['status'])}**",
        "",
    ])
    if payload["pending_sync"]["status"] == "unavailable":
        lines.append(f"Unavailable: {baseline_records.markdown_table_cell(payload['pending_sync'].get('detail'))}")
    elif payload["pending_sync"]["entries"]:
        lines.extend([
            "| ID | Repository | Project | Checkpoint | Decision | Status | Pending actions |",
            "|---|---|---|---|---|---|---:|",
        ])
        for item in payload["pending_sync"]["entries"]:
            lines.append(
                f"| {baseline_records.markdown_table_cell(item['id'])} | "
                f"{baseline_records.markdown_table_cell(item['repository'])} | "
                f"{baseline_records.markdown_table_cell(item['project']) or '-'} | "
                f"{baseline_records.markdown_table_cell(item['checkpoint'])} | "
                f"{baseline_records.markdown_table_cell(item['decision'])} | "
                f"{baseline_records.markdown_table_cell(item['status'])} | "
                f"{len(item['action_ids'])} |"
            )
    else:
        lines.append("No pending Project sync actions.")
    return "\n".join(lines) + "\n"


def cmd_gate_evidence(args) -> int:
    s = state_store.open_store(args)
    gate_id = args.gate.upper()
    gate = s.gate(gate_id)
    tracker = gate_evidence_tracker_snapshot(s)
    payload = {
        "format_version": 1,
        "gate": gate_id,
        "gate_status": gate.get("status"),
        "tracker": tracker,
        "artifacts": gate_evidence_artifacts(s),
        "traceability": reports.trace_markdown(
            s, include_qa=False, include_generated=False, escape_cells=True
        ),
        "validation": tracker_validation.validation_snapshot(s),
        "verification": gate_evidence_verification(s),
        "open_questions": gate_evidence_open_questions(s),
        "pending_sync": gate_evidence_pending_sync(s),
    }
    if risk_routing.risk_reporting_active(s):
        payload["risk_routing"] = risk_routing.risk_routing_snapshot(s)
    if gate_id == "G4":
        apicm_summary = apicm_cli.apicm_lifecycle_summary(s)
        if apicm_summary is not None:
            payload["apicm"] = apicm_summary
    fingerprint = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    payload["input_sha256"] = fingerprint
    packet = gate_evidence_markdown(payload).encode("utf-8")
    output_dir = s.project_path(args.out or s.docs_relative("review", "gate-evidence"))
    requirement_discussion.refuse_symlink_components(s.root, output_dir, "Gate evidence output directory")
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SdlcError(f"Cannot create gate evidence output directory {output_dir}: {exc}") from exc
    requirement_discussion.refuse_symlink_components(s.root, output_dir, "Gate evidence output directory")
    output_path = output_dir / f"{gate_id}-{fingerprint}.md"
    requirement_discussion.refuse_symlink_components(s.root, output_path, "Gate evidence packet")
    try:
        if output_path.exists():
            if not output_path.is_file() or output_path.read_bytes() != packet:
                raise SdlcError(
                    f"Existing gate evidence packet differs from deterministic output: {output_path}"
                )
        else:
            try:
                with output_path.open("xb") as destination:
                    destination.write(packet)
            except FileExistsError:
                if not output_path.is_file() or output_path.read_bytes() != packet:
                    raise SdlcError(
                        f"Existing gate evidence packet differs from deterministic output: {output_path}"
                    )
    except OSError as exc:
        raise SdlcError(f"Cannot write gate evidence packet {output_path}: {exc}") from exc
    packet_hash = hashlib.sha256(packet).hexdigest()
    print(f"Packet: {output_path.relative_to(s.root).as_posix()}")
    print(f"Input fingerprint: {fingerprint}")
    print(f"Packet SHA-256: {packet_hash}")
    return 0
