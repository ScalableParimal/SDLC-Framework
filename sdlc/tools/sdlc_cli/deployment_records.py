"""Deployment requests, approvals, supersession and records."""
from __future__ import annotations

import re

from . import baseline_records, github_approvals, qa, seams, state_store
from .core import SdlcError


# ----------------------------------------------------------------- deployment

def cmd_deploy_request(args) -> int:
    s = state_store.open_store(args)
    if not s.approved("G4"):
        raise SdlcError("G4 (release readiness) must be approved before requesting a deployment.")
    baseline_id = baseline_records.latest_baseline_id(s)
    pending_requirements = sorted(
        requirement["id"] for requirement in s.requirements
        if requirement["status"] == "change-pending"
    )
    pending_changes = sorted(
        change["id"] for change in s.change_requests if change["status"] == "approved"
    )
    plan = s.rel(args.plan)
    qa.qa_request_checks(s, args, "deployment")
    revision = github_approvals.candidate_revision(s)
    deps = s.project["deployments"]
    dep = {
        "id": state_store.next_id(deps, "D"),
        "env": args.env,
        "version": args.version,
        "plan": plan,
        "baseline_id": baseline_id,
        "status": "requested",
        "requested_at": seams.now(),
    }
    if revision is not None:
        dep["candidate_revision"] = revision
    deps.append(dep)
    s.save_all()
    s.log("deploy-request", **dep)
    print(f"{dep['id']} requested: {args.version} -> {args.env}. A human must run:")
    print(f"  Requirement baseline: {baseline_id or 'not recorded (legacy project)'}")
    if revision is not None:
        print(f"  Candidate revision: {revision} (GitHub environment approval must be for a run of this commit)")
    if pending_requirements or pending_changes:
        print("[warning] Requirement changes are pending G1 re-baselining: "
              f"requirements={', '.join(pending_requirements) or '-'}; "
              f"change requests={', '.join(pending_changes) or '-'}")
    suffix = " --github-run <run-id>" if revision is not None else ""
    print(f"  python sdlc/tools/sdlc.py deploy approve {dep['id']} --by <name>{suffix}")
    return 0


def cmd_deploy_approve(args) -> int:
    s = state_store.open_store(args)
    dep = s.find(s.project["deployments"], args.id, "deployment")
    by = args.by.strip()
    if not by:
        raise SdlcError(f"{dep['id']} requires a non-blank approver name (--by).")
    if dep["status"] != "requested":
        raise SdlcError(f"{dep['id']} is '{dep['status']}', not requested.")
    print(f"{dep['id']}: version {dep['version']} to {dep['env']} using {dep['plan']}")
    evidence = github_approvals.require_run_evidence(s, args, dep)
    if evidence is not None:
        print(f"GitHub evidence: @{evidence['login']} approved environment {evidence['environment']} "
              f"for run {evidence['run_id']} at {evidence['head_sha'][:12]}")
    seams.confirm_human(f"DEPLOY {dep['id']} TO {dep['env']}")
    at = seams.now()
    dep.update(status="approved", approved_by=by, approved_at=at)
    extra = {}
    if evidence is not None:
        dep["github_evidence"] = evidence
        extra["github_evidence"] = evidence
    s.save_all()
    s.log("deploy-approve", id=dep["id"], by=by, at=at, **extra)
    print(f"{dep['id']} approved by {by}.")
    return 0


def deployment_event(events: list[dict], deploy_id: str, kind: str) -> tuple[int, dict]:
    matches = [
        (i, event) for i, event in enumerate(events)
        if event.get("event") == kind and event.get("id") == deploy_id
    ]
    if len(matches) != 1:
        raise SdlcError(
            f"{deploy_id} needs exactly one {kind} event in history.jsonl; found {len(matches)}."
        )
    return matches[0]


def check_supersession_evidence(
    source: dict, replacement: dict, events: list[dict], *, before: int | None = None,
) -> None:
    source_id, replacement_id = source["id"], replacement["id"]
    if source_id == replacement_id:
        raise SdlcError(f"{source_id} cannot supersede itself.")
    if any(source[key] != replacement[key] for key in ("version", "env")):
        raise SdlcError(f"{replacement_id} must match {source_id}'s version and environment.")
    if replacement["status"] != "succeeded":
        raise SdlcError(f"{replacement_id} has not succeeded.")
    if "finished_at" in source or any(
        event.get("event") == "deploy-record" and event.get("id") == source_id
        for event in events
    ):
        raise SdlcError(f"{source_id} already has a recorded deployment outcome.")

    requests = []
    approvals = []
    for deploy in (source, replacement):
        deploy_id = deploy["id"]
        request_index, request = deployment_event(events, deploy_id, "deploy-request")
        if any(request.get(key) != deploy.get(key)
               for key in ("version", "env", "plan", "baseline_id", "requested_at")):
            raise SdlcError(f"{deploy_id} does not match its deploy-request audit event.")
        approval_index, approval = deployment_event(events, deploy_id, "deploy-approve")
        approved_by = deploy.get("approved_by")
        if (not isinstance(approved_by, str) or not approved_by.strip()
                or approval.get("by") != approved_by or request_index >= approval_index):
            raise SdlcError(f"{deploy_id} does not have a matching deploy approval after its request.")
        requests.append(request_index)
        approvals.append(approval_index)
    if requests[0] >= requests[1]:
        raise SdlcError(f"{replacement_id} must have been requested later than {source_id} in history.jsonl.")

    result_index, result = deployment_event(events, replacement_id, "deploy-record")
    cutoff = len(events) if before is None else before
    if (result.get("result") != "succeeded" or result.get("evidence") != replacement.get("evidence")
            or not approvals[1] < result_index < cutoff or approvals[0] >= cutoff):
        raise SdlcError(f"{replacement_id} has no matching successful result before supersession.")


def supersession_candidates(s: state_store.Store, source_id: str, replacement_id: str) -> tuple[dict, dict]:
    deployments = s.project["deployments"]
    source = s.find(deployments, source_id, "deployment")
    replacement = s.find(deployments, replacement_id, "replacement deployment")
    for candidate in (source, replacement):
        if sum(d["id"].upper() == candidate["id"].upper() for d in deployments) != 1:
            raise SdlcError(f"{candidate['id']} has ambiguous deployment records.")
    if source["status"] != "approved" or "supersession" in source:
        raise SdlcError(f"{source['id']} is '{source['status']}'; only unused approvals can be superseded.")
    try:
        events = s.history()
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read deployment evidence in history.jsonl: {exc}") from exc
    if any(not isinstance(event, dict) for event in events):
        raise SdlcError("Cannot verify deployment evidence: history.jsonl contains a non-object event.")
    if any(event.get("event") == "deploy-supersede" and event.get("id") == source["id"]
           for event in events):
        raise SdlcError(f"{source['id']} already has a deploy-supersede audit event; run validate.")
    check_supersession_evidence(source, replacement, events)
    return source, replacement


def cmd_deploy_supersede(args) -> int:
    by, reason = args.by.strip(), args.reason.strip()
    if not by or not reason:
        raise SdlcError("Supersession requires a non-blank decision maker (--by) and reason (--reason).")
    s = state_store.open_store(args)
    source, replacement = supersession_candidates(s, args.id, args.replacement)
    source_id, replacement_id = source["id"], replacement["id"]
    print(f"Supersede {source_id} with {replacement_id} ({source['version']} -> {source['env']}).")
    print(f"Decision by {by}: {reason}")
    seams.confirm_human(f"SUPERSEDE {source_id} WITH {replacement_id}")

    s = state_store.Store(s.root).load_all()
    current, current_replacement = supersession_candidates(s, source_id, replacement_id)
    if current != source or current_replacement != replacement:
        raise SdlcError("Deployment records changed while awaiting confirmation; review and retry.")
    decision = {"replacement_id": replacement_id, "by": by, "reason": reason, "at": seams.now()}
    current.update(status="superseded", supersession=decision)
    try:
        s._save("project.json", s.project)
    except OSError as exc:
        raise SdlcError(f"Could not save supersession of {source_id}: {exc}") from exc
    try:
        s.log("deploy-supersede", id=source_id, **decision)
    except OSError as exc:
        raise SdlcError(
            f"{source_id} was marked superseded but the audit event could not be written: {exc}"
        ) from exc
    print(f"{source_id} superseded by {replacement_id}. No deployment was executed.")
    return 0


def deployment_status_label(deployment: dict) -> str:
    status = deployment["status"]
    if status != "superseded":
        return status
    decision = deployment.get("supersession")
    replacement_id = decision.get("replacement_id") if isinstance(decision, dict) else None
    if not isinstance(replacement_id, str) or not re.fullmatch(r"D-\d+", replacement_id):
        return "superseded (invalid replacement link; run validate)"
    return f"superseded (replaced by {replacement_id})"


def cmd_deploy_check(args) -> int:
    s = state_store.open_store(args)
    dep = s.find(s.project["deployments"], args.id, "deployment")
    print(f"{dep['id']}: {deployment_status_label(dep)} ({dep['version']} -> {dep['env']})")
    return 0 if dep["status"] == "approved" else 1


def cmd_deploy_record(args) -> int:
    s = state_store.open_store(args)
    dep = s.find(s.project["deployments"], args.id, "deployment")
    if dep["status"] != "approved":
        raise SdlcError(f"{dep['id']} is '{dep['status']}'; only approved deployments can be recorded.")
    dep.update(status=args.result, evidence=args.evidence, finished_at=seams.now())
    s.save_all()
    s.log("deploy-record", id=dep["id"], result=args.result, evidence=args.evidence)
    print(f"{dep['id']} recorded as {args.result}.")
    return 0


def cmd_deploy_list(args) -> int:
    s = state_store.open_store(args)
    for d in s.project["deployments"]:
        baseline = d.get("baseline_id") or "unlinked"
        print(f"{d['id']:<6} {deployment_status_label(d):<12} {d['env']:<12} {d['version']:<10} "
              f"{baseline:<10} {d['plan']}")
    return 0
