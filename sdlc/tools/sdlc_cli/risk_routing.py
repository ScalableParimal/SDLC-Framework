"""Opt-in risk-tiered change routing: settings, human class assignment and routing (REQ-077, ADR-027)."""
from __future__ import annotations

import hashlib
import json
import re

from . import change_review, gates, seams, state_store, tracker_validation
from .core import CR_FILENAME, SdlcError

RISK_VERSION = 1
RISK_CLASSES = ("minor", "standard", "major")
RISK_TRIGGERS = (
    "approval-semantics", "security", "schema-migration", "deployment", "architecture", "unknown-impact",
)
RISK_TIER_FLOOR = {"minor": "T1", "standard": "T2", "major": "T3"}
RISK_GATES = ("G1", "G2", "G3")
RISK_IMPACTS = ("unchanged", "affected", "unknown")
RISK_KINDS = ("cr", "bug")


def risk_routing_enabled(s: state_store.Store) -> bool:
    return s.project.get("risk_routing", {}).get("enabled", False) is True


def risk_subject(s: state_store.Store, kind: str, item_id: str) -> dict:
    if kind == "cr":
        return s.find(s.change_requests, item_id, "change request")
    task = s.find(s.tasks, item_id, "task")
    if task.get("type") != "bug":
        raise SdlcError(f"{task['id']} is a {task.get('type')} task; bug risk applies only to bug tasks.")
    return task


def risk_scope(s: state_store.Store, kind: str, record: dict) -> dict:
    """The reviewed scope a class is bound to; any change makes the class stale."""
    if kind == "cr":
        document = record.get("document")
        try:
            digest = gates.artifact_digest(gates.artifact_bytes(s, document), document)
        except (SdlcError, TypeError):
            digest = None
        return {"requirements": sorted(record.get("requirements") or []), "document_sha256": digest}
    return {
        "requirements": sorted(record.get("requirements") or []),
        "title": record.get("title"),
        "change_requests": sorted(record.get("change_requests") or []),
    }


def risk_fingerprint(scope: dict, gate_impact: dict) -> str:
    payload = json.dumps({"scope": scope, "gate_impact": gate_impact}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def parse_gate_impact(assessments: list[list[str]]) -> dict:
    declared = {}
    for gate_id, impact in assessments:
        gate_id = gate_id.upper()
        if gate_id not in RISK_GATES:
            raise SdlcError("--gate-impact applies only to G1, G2 and G3.")
        if impact not in RISK_IMPACTS:
            raise SdlcError(f"Invalid {gate_id} impact: use unchanged, affected, or unknown.")
        if gate_id in declared:
            raise SdlcError("Provide at most one --gate-impact assessment per gate.")
        declared[gate_id] = impact
    return {gate_id: declared.get(gate_id, "unknown") for gate_id in RISK_GATES}


def risk_state(s: state_store.Store, kind: str, record: dict) -> dict:
    """Effective routing for a CR or bug task. Fails closed: anything uncertain routes as Major."""
    block = record.get("risk") if isinstance(record.get("risk"), dict) else None
    proposals = block.get("proposals", []) if block else []
    assigned = block.get("class") if block else None
    state = {
        "enabled": risk_routing_enabled(s),
        "assigned": assigned,
        "proposed": proposals[-1]["class"] if proposals else None,
        "stale": False,
        "class": "major",
        "route": "sequential",
        "reason": "",
        "affected_gates": [],
    }
    if not state["enabled"]:
        state.update({"class": None, "tier_floor": None,
                      "reason": "Risk routing is disabled; existing routing applies."})
        return state
    if assigned not in RISK_CLASSES:
        state["reason"] = (
            "Only an agent proposal is recorded; a named human must assign a class."
            if proposals else "No human-assigned class; routes as Major."
        )
    else:
        gate_impact = block.get("gate_impact", {})
        if block.get("fingerprint") != risk_fingerprint(risk_scope(s, kind, record), gate_impact):
            state.update(stale=True, reason="Scope or gate impact changed since assignment; a named human must reclassify.")
        elif assigned != "major" and (
            any(gate_impact.get(gate_id) not in ("unchanged", "affected") for gate_id in RISK_GATES)
            or block.get("major_triggers")
        ):
            state["reason"] = "Recorded assessment contains a Major trigger; routes as Major."
        else:
            state["class"] = assigned
            state["affected_gates"] = [g for g in RISK_GATES if gate_impact.get(g) == "affected"]
            if assigned == "major":
                state["reason"] = "Major: request affected gates in G1-to-G2-to-G3 order."
            else:
                state["route"] = "combined"
                state["reason"] = "Combined, hash-bound change review of the affected artifacts."
    state["tier_floor"] = RISK_TIER_FLOOR[state["class"]]
    return state


def describe_risk(state: dict) -> str:
    if not state["enabled"]:
        return "routing off"
    label = state["class"].capitalize()
    if state["stale"]:
        return f"{label} (stale: assigned {state['assigned']}), {state['route']}, floor {state['tier_floor']}"
    if state["assigned"] is None:
        suffix = f"; proposed {state['proposed']}" if state["proposed"] else ""
        return f"{label} (unassigned{suffix}), {state['route']}, floor {state['tier_floor']}"
    return f"{label}, {state['route']}, floor {state['tier_floor']}"


def require_risk_target(s: state_store.Store, kind: str, record: dict) -> None:
    if kind == "cr":
        if record.get("status") != "approved":
            raise SdlcError(f"{record['id']} must be a human-approved change request before risk classification.")
        if issues := tracker_validation.cr_audit_issues(record, s.history()):
            raise SdlcError(issues[0])
    elif record.get("status") in ("done", "cancelled"):
        raise SdlcError(f"{record['id']} is {record['status']}; classify only open bug tasks.")


def save_risk_subject(s: state_store.Store, kind: str) -> None:
    if kind == "cr":
        s._save(CR_FILENAME, s.change_requests)
    else:
        s._save("tasks.json", s.tasks)


def cmd_risk(args) -> int:
    s = state_store.open_store(args)
    kind = args.kind
    if not risk_routing_enabled(s):
        raise SdlcError("Risk routing is disabled. The owner can enable it with `risk-routing enable`.")
    rationale = args.rationale.strip()
    if not rationale:
        raise SdlcError("Provide a non-blank --rationale.")
    record = risk_subject(s, kind, args.id)
    item_id = record["id"]
    require_risk_target(s, kind, record)

    if args.propose:
        proposer = (args.by or "").strip() or "agent"
        block = dict(record.get("risk") or {"version": RISK_VERSION, "class": None})
        proposal = {"class": args.propose, "rationale": rationale, "by": proposer, "at": seams.now()}
        block["proposals"] = [*block.get("proposals", []), proposal]
        record["risk"] = block
        save_risk_subject(s, kind)
        s.log("risk-propose", kind=kind, id=item_id, **proposal)
        print(f"Recorded a non-authoritative {args.propose} proposal for {item_id}; it does not route work.")
        print(f"A named human must assign the class: {kind} risk {item_id} --class <class> --by <name> ...")
        return 0

    by = (args.by or "").strip()
    if not by:
        raise SdlcError("Human class assignment requires a named decision maker (--by).")
    risk_class = args.risk_class
    gate_impact = parse_gate_impact(args.gate_impact)
    triggers = sorted(set(args.trigger))
    if "unknown" in gate_impact.values() and "unknown-impact" not in triggers:
        triggers = sorted({*triggers, "unknown-impact"})
    if risk_class != "major" and triggers:
        raise SdlcError(
            f"Major triggers apply ({', '.join(triggers)}); {item_id} must be assigned major. "
            "Assess every gate as unchanged or affected for a lower class."
        )
    scope = risk_scope(s, kind, record)
    if kind == "cr" and scope["document_sha256"] != record.get("document_hash"):
        raise SdlcError(f"{item_id} document changed after approval. Submit a new change request.")

    print(f"{item_id}: {record['title']}")
    print("Gate impact: " + ", ".join(f"{g}={gate_impact[g]}" for g in RISK_GATES))
    print("Major triggers: " + (", ".join(triggers) if triggers else "none"))
    print(f"Class {risk_class} (verification tier floor {RISK_TIER_FLOOR[risk_class]}); "
          "criteria: sdlc/core/risk-classes.md")
    seams.confirm_human(f"ASSIGN {risk_class.upper()} {item_id}")
    s.load_all()
    current = risk_subject(s, kind, item_id)
    if current != record:
        raise SdlcError(f"{item_id} changed during confirmation. Review it again.")
    at = seams.now()
    decision = {
        "version": RISK_VERSION,
        "class": risk_class,
        "by": by,
        "at": at,
        "rationale": rationale,
        "major_triggers": triggers,
        "gate_impact": gate_impact,
        "fingerprint": risk_fingerprint(scope, gate_impact),
    }
    previous = current.get("risk") or {}
    current["risk"] = {**decision, "proposals": previous.get("proposals", [])}
    save_risk_subject(s, kind)
    s.log("risk-assign", kind=kind, id=item_id, previous_class=previous.get("class"), **decision)
    route = risk_state(s, kind, current)
    print(f"{item_id} assigned {risk_class} by {by}: {describe_risk(route)}.")
    return 0


def risk_routing_records(s: state_store.Store) -> list[tuple[str, dict]]:
    records = [("cr", cr) for cr in s.change_requests if "risk" in cr or cr.get("status") == "approved"]
    records += [
        ("bug", task) for task in s.tasks
        if task.get("type") == "bug" and ("risk" in task or task.get("status") not in ("done", "cancelled"))
    ]
    return records


def cmd_risk_routing(args) -> int:
    s = state_store.open_store(args)
    if args.action == "status":
        setting = s.project.get("risk_routing")
        if not risk_routing_enabled(s):
            print("Risk routing: disabled (existing G1-to-G2-to-G3 change routing applies)")
            return 0
        print(f"Risk routing: enabled by {setting.get('by')} at {setting.get('at')}")
        for kind, record in risk_routing_records(s):
            print(f"  {record['id']}: {describe_risk(risk_state(s, kind, record))}")
        return 0
    enabled = args.action == "enable"
    by = args.by.strip()
    if not by:
        raise SdlcError("Provide the human decision maker's name with --by.")
    if enabled == risk_routing_enabled(s):
        raise SdlcError(f"Risk routing is already {'enabled' if enabled else 'disabled'}.")
    if enabled:
        print("Enabling lets human-assigned Minor and Standard changes use one combined change review.")
        print("G4, deployment approval and G1 baselines are unchanged. Criteria: sdlc/core/risk-classes.md")
        seams.confirm_human("ENABLE RISK ROUTING")
        s.load_all()
        if risk_routing_enabled(s):
            raise SdlcError("Risk routing was enabled during confirmation.")
    state = {"enabled": enabled, "by": by, "at": seams.now()}
    s.project["risk_routing"] = state
    s._save("project.json", s.project)
    s.log(f"risk-routing-{args.action}", **state)
    print(f"Risk routing: {'enabled' if enabled else 'disabled'}")
    return 0


def risk_routing_issues(s: state_store.Store) -> list[str]:
    """Routing state and class assignments must match human audit history."""
    errors = []
    events = s.history()
    setting_events = [e for e in events if e["event"] in ("risk-routing-enable", "risk-routing-disable")]
    setting = s.project.get("risk_routing")
    if setting_events or setting is not None:
        expected = (
            {key: setting_events[-1].get(key) for key in ("enabled", "by", "at")} if setting_events else None
        )
        if setting != expected:
            errors.append("Risk routing setting does not match history.jsonl.")
    for kind, record in [("cr", cr) for cr in s.change_requests] + [("bug", t) for t in s.tasks]:
        block = record.get("risk")
        if block is None:
            continue
        item_id = record["id"]
        if not isinstance(block, dict) or block.get("version") != RISK_VERSION:
            errors.append(f"{item_id} has an invalid risk-class record.")
            continue
        if kind == "bug" and record.get("type") != "bug":
            errors.append(f"{item_id} has a risk class but is not a bug task.")
        proposals = block.get("proposals", [])
        logged = [
            {key: e.get(key) for key in ("class", "rationale", "by", "at")}
            for e in events if e["event"] == "risk-propose" and e.get("id") == item_id and e.get("kind") == kind
        ]
        if proposals != logged:
            errors.append(f"{item_id} risk proposals do not match history.jsonl.")
        if block.get("class") is None:
            continue
        assignments = [
            e for e in events if e["event"] == "risk-assign" and e.get("id") == item_id and e.get("kind") == kind
        ]
        fields = ("version", "class", "by", "at", "rationale", "major_triggers", "gate_impact", "fingerprint")
        if (
            block.get("class") not in RISK_CLASSES
            or not str(block.get("by") or "").strip()
            or not assignments
            or any(assignments[-1].get(key) != block.get(key) for key in fields)
        ):
            errors.append(f"{item_id} risk class has no matching human assignment in history.jsonl.")
    return errors

TIER_ORDER = ("T1", "T2", "T3")


def declared_verification_tier(text: str) -> str | None:
    """First T1/T2/T3 named in the document's 'Verification tier' section, if any."""
    section = re.search(
        r"(?ims)^#{1,6}[ \t]+Verification[ \t]+tier[ \t]*#*[ \t]*$(.*?)(?=^#{1,6}[ \t]|\Z)",
        text.replace("\r\n", "\n"),
    )
    match = re.search(r"\bT([123])\b", section.group(1)) if section else None
    return f"T{match.group(1)}" if match else None


def risk_reporting_active(s: state_store.Store) -> bool:
    """Reports change only once routing is used, so disabled-mode output stays byte-identical."""
    return (
        risk_routing_enabled(s)
        or bool(change_review.load_reviews(s))
        or any(s.gate(gate_id).get("change_review") for gate_id in RISK_GATES)
    )


def risk_routing_warnings(s: state_store.Store) -> list[str]:
    if not risk_routing_enabled(s):
        return []
    warnings = []
    for kind, record in risk_routing_records(s):
        state = risk_state(s, kind, record)
        if state["stale"]:
            warnings.append(
                f"{record['id']} risk class {state['assigned']} is stale and routes as Major; "
                "a named human must reclassify it."
            )
        if kind != "cr" or not isinstance(record.get("document"), str):
            continue
        try:
            declared = declared_verification_tier(gates.artifact_bytes(s, record["document"]).decode("utf-8"))
        except (SdlcError, UnicodeDecodeError):
            continue
        if declared and TIER_ORDER.index(declared) < TIER_ORDER.index(state["tier_floor"]):
            warnings.append(
                f"{record['id']} declares verification tier {declared}, below the {state['tier_floor']} "
                f"floor for its effective {state['class']} class."
            )
    return warnings


def risk_routing_snapshot(s: state_store.Store) -> dict:
    return {
        "enabled": risk_routing_enabled(s),
        "changes": [
            {
                "id": record["id"], "kind": kind, "class": state["class"], "assigned": state["assigned"],
                "stale": state["stale"], "route": state["route"], "tier_floor": state["tier_floor"],
            }
            for kind, record in risk_routing_records(s)
            for state in [risk_state(s, kind, record)]
        ],
        "gate_sources": [
            {"gate": gate_id, "change_review": s.gate(gate_id)["change_review"]}
            for gate_id in RISK_GATES if s.gate(gate_id).get("change_review")
        ],
        "reviews": [
            {
                "id": review.get("id"), "subject": review.get("subject"), "class": review.get("class"),
                "status": review.get("status"), "gates": sorted(review.get("gates") or {}),
                "decided_by": review.get("decided_by"),
            }
            for review in change_review.load_reviews(s)
        ],
    }


def risk_routing_markdown(snapshot: dict, cell=str) -> str:
    lines = [
        "## Risk routing",
        "",
        f"Routing: {'enabled' if snapshot['enabled'] else 'disabled'}",
        "",
        "| Change | Effective class | Assigned | Route | Tier floor |",
        "|---|---|---|---|---|",
    ]
    for item in snapshot["changes"]:
        assigned = item["assigned"] or "unassigned"
        if item["stale"]:
            assigned += " (stale)"
        lines.append(
            f"| {cell(item['id'])} | {cell(item['class'] or '-')} | {cell(assigned)} | "
            f"{cell(item['route'])} | {cell(item['tier_floor'] or '-')} |"
        )
    if not snapshot["changes"]:
        lines.append("| - | - | - | - | - |")
    lines.extend(["", "| Review | Subject | Class | Gates | Status |", "|---|---|---|---|---|"])
    for item in snapshot["reviews"]:
        decided = f" by {item['decided_by']}" if item["decided_by"] else ""
        lines.append(
            f"| {cell(item['id'])} | {cell(item['subject'])} | {cell(item['class'])} | "
            f"{cell(', '.join(item['gates']))} | {cell(item['status'] + decided)} |"
        )
    if not snapshot["reviews"]:
        lines.append("| - | - | - | - | - |")
    sources = ", ".join(f"{item['gate']} via {item['change_review']}" for item in snapshot["gate_sources"])
    lines.extend(["", f"Gate approvals from change reviews: {cell(sources or 'none')}"])
    return "\n".join(lines) + "\n"


def risk_status_lines(s: state_store.Store) -> list[str]:
    if not risk_reporting_active(s):
        return []
    snapshot = risk_routing_snapshot(s)
    setting = s.project.get("risk_routing") or {}
    lines = [f"Risk    : {'enabled by ' + str(setting.get('by')) if snapshot['enabled'] else 'disabled'}"]
    for kind, record in risk_routing_records(s) if snapshot["enabled"] else ():
        lines.append(f"  {record['id']}: {describe_risk(risk_state(s, kind, record))}")
    for item in snapshot["reviews"]:
        if item["status"] == "pending":
            lines.append(f"  {item['id']} pending human review for {item['subject']}: {', '.join(item['gates'])}")
    for item in snapshot["gate_sources"]:
        lines.append(f"  {item['gate']} approved via change review {item['change_review']}")
    return lines
