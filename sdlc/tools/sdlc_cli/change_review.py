"""Combined, hash-bound change review for human-classified Minor/Standard changes (REQ-077, ADR-027).

A change review replaces sequential G1-to-G2-to-G3 requests only for the gates a named human
assessed as affected. Approval writes the same gate-request/gate-approve audit pair that a
sequential approval writes, tagged with the review ID, so gate reuse and audits are unchanged.
"""
from __future__ import annotations

import json

from . import autonomy_policy, change_control, gates, github_approvals, risk_routing, seams, state_store
from .core import CHANGE_REVIEW_FILENAME, GATE_ORDER, GATES, SdlcError

REVIEW_STATUSES = ("pending", "approved", "rejected")


def load_reviews(s: state_store.Store) -> list[dict]:
    path = s.dir / CHANGE_REVIEW_FILENAME
    if not path.exists():
        return []
    try:
        reviews = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {CHANGE_REVIEW_FILENAME}: {exc}") from exc
    if not isinstance(reviews, list) or any(not isinstance(item, dict) for item in reviews):
        raise SdlcError(f"{CHANGE_REVIEW_FILENAME} must contain a list of change reviews.")
    return reviews


def review_subject(s: state_store.Store, subject_id: str) -> tuple[str, dict]:
    kind = "cr" if subject_id.upper().startswith("CR-") else "bug"
    return kind, risk_routing.risk_subject(s, kind, subject_id)


def routable_state(s: state_store.Store, kind: str, record: dict) -> dict:
    if not risk_routing.risk_routing_enabled(s):
        raise SdlcError("Risk routing is disabled. Request affected gates with `gate request`.")
    risk_routing.require_risk_target(s, kind, record)
    state = risk_routing.risk_state(s, kind, record)
    if state["route"] != "combined":
        raise SdlcError(
            f"{record['id']} routes as {risk_routing.describe_risk(state)}. {state['reason']} "
            "Request the affected gates in G1-to-G2-to-G3 order."
        )
    if not state["affected_gates"]:
        raise SdlcError(f"{record['id']} has no affected gate; its existing approvals are reused unchanged.")
    if kind == "bug" and "G1" in state["affected_gates"]:
        raise SdlcError(f"{record['id']} affects G1; requirement changes need a change request.")
    return state


def require_review_context(s: state_store.Store, affected: list[str]) -> None:
    if pending := [gate_id for gate_id in GATE_ORDER[:3] if s.gate(gate_id)["status"] == "pending"]:
        raise SdlcError(f"{', '.join(pending)} has a pending gate request; decide it before a change review.")
    events = s.history()
    for gate_id in risk_routing.RISK_GATES:
        if gate_id in affected:
            continue
        try:
            change_control.reuse_gate_evidence(s, gate_id, events)
        except SdlcError as exc:
            raise SdlcError(f"Unchanged {gate_id} cannot be reused ({exc}). Request gates sequentially.") from exc
    if "G3" in affected and (
        (s.root / autonomy_policy.autonomy_eligibility_path(s)).exists() or s.gate("G3").get("autonomy_binding")
    ):
        raise SdlcError("G3 binds autonomy eligibility; request G3 with `gate request G3` instead.")


def parse_review_artifacts(pairs: list[list[str]], affected: list[str]) -> dict[str, list[str]]:
    declared: dict[str, list[str]] = {}
    for gate_id, path in pairs:
        gate_id = gate_id.upper()
        if gate_id not in risk_routing.RISK_GATES:
            raise SdlcError("--artifact applies only to G1, G2 and G3.")
        if gate_id not in affected:
            raise SdlcError(f"{gate_id} is assessed as unchanged; it takes no artifacts in this review.")
        declared.setdefault(gate_id, []).append(path)
    if missing := [gate_id for gate_id in affected if gate_id not in declared]:
        raise SdlcError("Provide at least one --artifact for each affected gate: " + ", ".join(missing))
    return declared


def cmd_change_review_request(args) -> int:
    s = state_store.open_store(args)
    reviews = load_reviews(s)
    if pending := [r["id"] for r in reviews if r.get("status") == "pending"]:
        raise SdlcError(f"{pending[0]} is pending; decide it before requesting another change review.")
    summary = args.summary.strip()
    if not summary:
        raise SdlcError("Provide a non-blank --summary.")
    kind, record = review_subject(s, args.id)
    state = routable_state(s, kind, record)
    affected = state["affected_gates"]
    require_review_context(s, affected)
    declared = parse_review_artifacts(args.artifact, affected)
    review_gates = {}
    for gate_id in affected:
        if gate_id == "G1":
            artifacts, contents, details, _ = gates.g1_request_parts(s, s.gate("G1"), declared["G1"])
        else:
            artifacts = list(dict.fromkeys(s.rel(path) for path in declared[gate_id]))
            contents = {artifact: gates.artifact_bytes(s, artifact) for artifact in artifacts}
            details = {}
        review_gates[gate_id] = {
            "artifacts": artifacts,
            "artifact_hashes": {a: gates.artifact_digest(data, a) for a, data in contents.items()},
            **details,
        }
    review = {
        "id": state_store.next_id(reviews, "RV"),
        "kind": kind,
        "subject": record["id"],
        "class": state["class"],
        "risk_fingerprint": record["risk"]["fingerprint"],
        "summary": summary,
        "gates": review_gates,
        "status": "pending",
        "requested_at": seams.now(),
    }
    reviews.append(review)
    s._save(CHANGE_REVIEW_FILENAME, reviews)
    s.log("change-review-request", **{key: review[key] for key in (
        "id", "kind", "subject", "class", "risk_fingerprint", "summary", "gates")}, at=review["requested_at"])
    unchanged = [g for g in risk_routing.RISK_GATES if g not in affected]
    print(f"{review['id']} requested for {record['id']} ({state['class']}): combined review of "
          f"{', '.join(affected)}; reusing {', '.join(unchanged) or 'none'}.")
    for gate_id, entry in review_gates.items():
        print(f"  {gate_id}: {', '.join(entry['artifacts'])}")
    print("G4 and each deployment still require separate human approval. A human must run:")
    print(f"  python sdlc/tools/sdlc.py change-review approve {review['id']} --by <name>   (or reject)")
    return 0


def find_review(reviews: list[dict], review_id: str) -> dict:
    for review in reviews:
        if review.get("id", "").upper() == review_id.upper():
            return review
    raise SdlcError(f"Unknown change review {review_id}.")


def verify_review(s: state_store.Store, review: dict) -> dict[str, dict[str, bytes]]:
    """Recheck the class, routing context and every reviewed artifact hash before approval."""
    kind, record = review_subject(s, review["subject"])
    state = routable_state(s, kind, record)
    if state["class"] != review["class"] or record["risk"].get("fingerprint") != review["risk_fingerprint"]:
        raise SdlcError(f"{record['id']} class or scope changed since {review['id']}. Request a new change review.")
    if state["affected_gates"] != list(review["gates"]):
        raise SdlcError(f"{record['id']} affected gates changed since {review['id']}. Request a new change review.")
    require_review_context(s, state["affected_gates"])
    contents = {}
    for gate_id, entry in review["gates"].items():
        try:
            contents[gate_id] = gates.verify_gate_artifacts(s, gate_id, entry)
        except SdlcError as exc:
            raise SdlcError(f"{review['id']}: {exc} (request a new change review)") from exc
    return contents


def _decide(args, decision: str) -> int:
    s = state_store.open_store(args)
    by = args.by.strip()
    if not by:
        raise SdlcError("A change review requires a non-blank decision maker name (--by).")
    reviews = load_reviews(s)
    review = find_review(reviews, args.id)
    review_id = review["id"]
    if review.get("status") != "pending":
        raise SdlcError(f"{review_id} is '{review.get('status')}', not pending.")
    evidence = None
    if decision == "approve":
        verify_review(s, review)
        reviewed = {}
        for entry in review["gates"].values():
            reviewed.update(entry.get("artifact_hashes") or {})
        evidence = github_approvals.require_pr_evidence(s, args, by, reviewed)
    print(f"{review_id} for {review['subject']} ({review['class']}): {review['summary']}")
    for gate_id, entry in review["gates"].items():
        print(f"  {gate_id} {GATES[gate_id][0]}: {', '.join(entry['artifacts'])}")
    if evidence:
        print(f"GitHub evidence: approving review by @{evidence['login']} on PR #{evidence['pull_request']} "
              f"at {evidence['reviewed_commit'][:12]}")
    seams.confirm_human(f"{decision.upper()} {review_id}")
    s.load_all()
    reviews = load_reviews(s)
    current = find_review(reviews, review_id)
    if current != review:
        raise SdlcError(f"{review_id} changed during confirmation. Review it again.")
    review = current
    decided_at = seams.now()
    note = args.note or ""
    baselines = {}
    github = {"github_evidence": evidence} if evidence else {}
    if decision == "approve":
        contents = verify_review(s, review)
        for gate_id in GATE_ORDER:
            if gate_id not in review["gates"]:
                continue
            entry = review["gates"][gate_id]
            gate = s.gate(gate_id)
            gate.clear()
            gate.update(status="pending", summary=review["summary"], requested_at=review["requested_at"], **entry)
            baseline, changes = {}, []
            if gate_id == "G1":
                baseline, changes = gates.g1_approval(s, gate, contents[gate_id], by, decided_at)
                baselines = baseline
            gate.update(status="approved", decided_by=by, decided_at=decided_at, note=note,
                        change_review=review_id, **baseline, **github)
            if gate_id == "G1":
                gates.promote_g1(s, gate, baseline, changes)
            s.log("gate-request", gate=gate_id, summary=review["summary"], change_review=review_id, **entry)
            s.log("gate-approve", gate=gate_id, by=by, note=note, at=decided_at,
                  artifact_hashes=entry["artifact_hashes"], autonomy_binding=None,
                  change_review=review_id, **baseline, **github)
        s._save("project.json", s.project)
    review.update(status="approved" if decision == "approve" else "rejected",
                  decided_by=by, decided_at=decided_at, note=note, **baselines, **github)
    s._save(CHANGE_REVIEW_FILENAME, reviews)
    s.log(f"change-review-{decision}", id=review_id, by=by, at=decided_at, note=note,
          gates=list(review["gates"]), **baselines, **github)
    print(f"{review_id} {review['status']} by {by}.")
    if decision == "approve":
        print("G4 and each deployment still require separate human approval.")
    return 0


def cmd_change_review_approve(args) -> int:
    return _decide(args, "approve")


def cmd_change_review_reject(args) -> int:
    return _decide(args, "reject")


def cmd_change_review_list(args) -> int:
    s = state_store.open_store(args)
    reviews = load_reviews(s)
    for review in reviews:
        decided = f" by {review['decided_by']}" if review.get("decided_by") else ""
        print(f"{review['id']} [{review['status']}{decided}] {review['subject']} ({review['class']}): "
              f"{', '.join(review['gates'])} - {review['summary']}")
    if not reviews:
        print("No change reviews.")
    return 0


def change_review_issues(s: state_store.Store) -> list[str]:
    """Each review and every review-sourced gate approval must match the audit history."""
    try:
        reviews = load_reviews(s)
    except SdlcError as exc:
        return [str(exc)]
    events = s.history()
    errors = []
    by_id = {}
    for review in reviews:
        review_id = review.get("id")
        if review.get("status") not in REVIEW_STATUSES or not isinstance(review.get("gates"), dict):
            errors.append(f"{review_id} is not a valid change review.")
            continue
        by_id[review_id] = review
        requests = [e for e in events if e["event"] == "change-review-request" and e.get("id") == review_id]
        keys = ("kind", "subject", "class", "risk_fingerprint", "summary", "gates")
        if len(requests) != 1 or any(requests[0].get(key) != review.get(key) for key in keys) \
                or requests[0].get("at") != review.get("requested_at"):
            errors.append(f"{review_id} does not match its change-review request in history.jsonl.")
        if review["status"] == "pending":
            continue
        decision_event = {"approved": "change-review-approve", "rejected": "change-review-reject"}[review["status"]]
        decisions = [e for e in events if e["event"] == decision_event and e.get("id") == review_id]
        if (
            len(decisions) != 1 or not str(review.get("decided_by") or "").strip()
            or decisions[0].get("by") != review.get("decided_by") or decisions[0].get("at") != review.get("decided_at")
        ):
            errors.append(f"{review_id} is {review['status']} but history.jsonl has no matching human decision.")
    if len([r for r in by_id.values() if r["status"] == "pending"]) > 1:
        errors.append("More than one change review is pending.")
    for event in events:
        if event["event"] not in ("gate-request", "gate-approve") or "change_review" not in event:
            continue
        review = by_id.get(event["change_review"])
        entry = review["gates"].get(event.get("gate")) if review else None
        if (
            review is None or review["status"] != "approved" or entry is None
            or event.get("artifact_hashes") != entry.get("artifact_hashes")
            or (event["event"] == "gate-approve" and (
                event.get("by") != review.get("decided_by") or event.get("at") != review.get("decided_at")))
        ):
            errors.append(
                f"{event.get('gate')} {event['event']} cites change review {event['change_review']} "
                "without a matching approved review."
            )
    return errors
