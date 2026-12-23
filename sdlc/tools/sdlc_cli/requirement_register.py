"""Requirement register, maturity, ownership, endorsement and history reports."""
from __future__ import annotations

import json
from pathlib import Path

from . import baseline_records, deployment_records, gates, seams, state_store, tracker_validation
from .core import CR_ARTIFACT, REQ_ENDORSEMENT_DECISIONS, SdlcError


# --------------------------------------------------------------- requirements

def authorize_requirement_edit(s: state_store.Store, req_id: str, cr_id: str | None) -> str | None:
    events = s.history()
    if not cr_id:
        if s.approved("G1") or any(e["event"] == "gate-approve" and e.get("gate") == "G1" for e in events):
            raise SdlcError(f"{req_id} requires --cr naming an approved change request after the first G1.")
        return None
    cr = s.find(s.change_requests, cr_id, "change request")
    if cr["status"] != "approved" or tracker_validation.cr_audit_issues(cr, events):
        raise SdlcError(f"{cr['id']} has no valid pending-baseline approval for requirement edits.")
    if gates.neutral_classification(cr, events) is not None:
        raise SdlcError(f"{cr['id']} is requirement-neutral and cannot authorize requirement revisions.")
    if req_id not in cr["requirements"]:
        raise SdlcError(f"{cr['id']} does not cover {req_id}.")
    path = cr["document"]
    gates.verify_cr_document(cr, gates.artifact_bytes(s, path))
    return cr["id"]


def record_requirement_revision(s: state_store.Store, req: dict, old: dict, cr_id: str | None, event: str) -> list[str]:
    fields = {key: {"old": old.get(key), "new": req.get(key)}
              for key in sorted(old.keys() | req.keys())
              if key not in {"id", "created_at", "revision", "history"} and old.get(key) != req.get(key)}
    if not fields:
        raise SdlcError("Nothing to update.")
    revision = req.get("revision", 0 if event == "req-add" else 1) + 1
    entry = {"revision": revision, "cr": cr_id, "at": seams.now(), "changes": fields}
    req["revision"] = revision
    req.setdefault("history", []).append(entry)
    if event == "req-add":
        s.requirements.append(req)
    s._save("requirements.json", s.requirements)
    s.log(event, id=req["id"], **entry)
    return list(fields)


def normalized_requirement_area(value: str | None) -> str | None:
    if value is None:
        return None
    area = value.strip()
    if not area:
        raise SdlcError("Requirement area cannot be blank.")
    return area


def effective_requirement_maturity(requirement: dict) -> str:
    if "maturity" in requirement:
        return requirement["maturity"]
    return "agreed" if requirement.get("status") == "baselined" else "proposed"


def requirement_owners(requirement: dict) -> list[str]:
    owners = requirement.get("owners", [])
    if not isinstance(owners, list) or any(
        not isinstance(owner, str) or not owner.strip() for owner in owners
    ):
        raise SdlcError(f"{requirement['id']} has invalid owner records.")
    normalized = [owner.strip() for owner in owners]
    if len({owner.casefold() for owner in normalized}) != len(normalized):
        raise SdlcError(f"{requirement['id']} has duplicate owners.")
    return normalized


def requirement_endorsements(requirement: dict) -> list[dict]:
    endorsements = requirement.get("endorsements", [])
    if not isinstance(endorsements, list) or any(not isinstance(item, dict) for item in endorsements):
        raise SdlcError(f"{requirement['id']} has invalid endorsement records.")
    owners = {owner.casefold() for owner in requirement_owners(requirement)}
    for endorsement in endorsements:
        owner = endorsement.get("owner")
        decision = endorsement.get("decision")
        recorded_at = endorsement.get("at")
        if (
            not isinstance(owner, str)
            or owner.casefold() not in owners
            or decision not in REQ_ENDORSEMENT_DECISIONS
            or not isinstance(recorded_at, str)
            or not recorded_at.strip()
        ):
            raise SdlcError(f"{requirement['id']} has an invalid owner endorsement.")
    return endorsements


def record_requirement_control_change(
    s: state_store.Store, req: dict, old: dict, cr_id: str | None, event: str
) -> None:
    if cr_id and req["status"] == "baselined":
        req["status"] = "change-pending"
    changed = record_requirement_revision(s, req, old, cr_id, event)
    print(f"Updated {req['id']} ({', '.join(changed)}) -> status {req['status']}")


def cmd_req_maturity(args) -> int:
    s = state_store.open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    if args.clear_deferral and (
        args.defer_reason is not None or args.target_release is not None
    ):
        raise SdlcError("--clear-deferral cannot be combined with deferral values.")
    if (args.defer_reason is None) != (args.target_release is None):
        raise SdlcError("--defer-reason and --target-release must be supplied together.")
    reason = args.defer_reason.strip() if args.defer_reason is not None else None
    target_release = args.target_release.strip() if args.target_release is not None else None
    if args.defer_reason is not None and (not reason or not target_release):
        raise SdlcError("Deferral reason and target release cannot be blank.")

    old = req.copy()
    if args.clear_deferral:
        if not req.get("deferral_reason") and not req.get("target_release"):
            raise SdlcError(f"{req['id']} is not deferred.")
        req["deferral_reason"] = None
        req["target_release"] = None
    elif reason is not None:
        req["deferral_reason"] = reason
        req["target_release"] = target_release

    if args.value == "agreed":
        owners = requirement_owners(req)
        if not owners:
            raise SdlcError(f"{req['id']} needs at least one assigned owner before it can be agreed.")
        endorsements = requirement_endorsements(req)
        latest = {item["owner"].casefold(): item["decision"] for item in endorsements}
        missing = [owner for owner in owners if latest.get(owner.casefold()) != "endorsed"]
        if missing:
            raise SdlcError(
                f"{req['id']} cannot be agreed until every assigned owner endorses it: "
                f"{', '.join(missing)}."
            )
    req["maturity"] = args.value
    record_requirement_control_change(s, req, old, cr_id, "req-maturity")
    return 0


def cmd_req_owner(args) -> int:
    s = state_store.open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    owner = args.add if args.add is not None else args.remove
    owner = owner.strip()
    if not owner:
        raise SdlcError("Owner name cannot be blank.")
    old = req.copy()
    owners = requirement_owners(req)
    matched = next((name for name in owners if name.casefold() == owner.casefold()), None)
    if args.add is not None:
        if matched is not None:
            raise SdlcError(f"{req['id']} already has owner {matched}.")
        owners.append(owner)
    else:
        if matched is None:
            raise SdlcError(f"{req['id']} does not have owner {owner}.")
        owners.remove(matched)
    req["owners"] = owners
    req["endorsements"] = []
    if effective_requirement_maturity(old) == "agreed":
        req["maturity"] = "in-discussion"
    record_requirement_control_change(s, req, old, cr_id, "req-owner")
    return 0


def cmd_req_endorse(args) -> int:
    s = state_store.open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    owner = args.by.strip()
    if not owner:
        raise SdlcError("Owner name cannot be blank.")
    owners = requirement_owners(req)
    assigned = next((name for name in owners if name.casefold() == owner.casefold()), None)
    if assigned is None:
        raise SdlcError(f"{owner} is not an assigned owner of {req['id']}.")

    old = req.copy()
    endorsements = requirement_endorsements(req)
    endorsements = [
        item for item in endorsements if item["owner"].casefold() != assigned.casefold()
    ]
    endorsements.append({"owner": assigned, "decision": args.decision, "at": seams.now()})
    req["endorsements"] = endorsements
    if args.decision == "changes-requested":
        req["maturity"] = "in-discussion"
    record_requirement_control_change(s, req, old, cr_id, "req-endorse")
    return 0


def cmd_req_add(args) -> int:
    s = state_store.open_store(args)
    req_id = args.id.upper() if args.id else state_store.next_id(s.requirements, "REQ")
    if any(r["id"] == req_id for r in s.requirements):
        raise SdlcError(f"{req_id} already exists")
    cr_id = authorize_requirement_edit(s, req_id, args.cr)
    req = {
        "id": req_id,
        "title": args.title,
        "type": args.type,
        "priority": args.priority,
        "status": "change-pending" if cr_id else "draft",
        "maturity": "proposed",
        "owners": [],
        "endorsements": [],
        "deferral_reason": None,
        "target_release": None,
        "source": args.source or "",
        "acceptance": args.acceptance or [],
        "created_at": seams.now(),
    }
    for field in ("rationale", "verification"):
        value = getattr(args, field)
        if value is not None:
            req[field] = value
    area = normalized_requirement_area(args.area)
    if area is not None:
        req["area"] = area
    record_requirement_revision(s, req, {}, cr_id, "req-add")
    print(f"Added {req_id} [{req['status']}] {args.title}")
    if cr_id:
        print(f"Recorded under {cr_id}; re-request G1 (see /sdlc-change).")
    return 0


def cmd_req_update(args) -> int:
    s = state_store.open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    old = req.copy()
    for field in ("title", "priority", "type", "source", "rationale", "verification"):
        value = getattr(args, field)
        if value is not None:
            req[field] = value
    area = normalized_requirement_area(args.area)
    if area is not None:
        req["area"] = area
    if args.acceptance:
        req["acceptance"] = list(req.get("acceptance", [])) + args.acceptance
    elif args.replace_acceptance:
        req["acceptance"] = args.replace_acceptance
    if args.status:
        req["status"] = args.status
    elif cr_id and req != old and req["status"] == "baselined":
        req["status"] = "change-pending"
    if (
        req != old
        and req["status"] != "removed"
        and effective_requirement_maturity(old) == "agreed"
    ):
        req["maturity"] = "in-discussion"
        req["endorsements"] = []
    changed = record_requirement_revision(s, req, old, cr_id, "req-update")
    print(f"Updated {req['id']} ({', '.join(changed)}) -> status {req['status']}")
    return 0


def cmd_req_list(args) -> int:
    s = state_store.open_store(args)
    area = normalized_requirement_area(args.area)
    for r in s.requirements:
        if args.status and r["status"] != args.status:
            continue
        if area is not None and (r.get("area") or "").casefold() != area.casefold():
            continue
        owners = ", ".join(requirement_owners(r)) or "-"
        deferred = (
            f"; deferred to {r.get('target_release') or 'unspecified'}"
            f" (reason: {r.get('deferral_reason')})"
            if r.get("deferral_reason") else ""
        )
        print(
            f"{r['id']:<8} {r['priority']:<6} {r['status']:<14} {r['type']:<14} "
            f"{r['title']} | maturity={effective_requirement_maturity(r)}; owners={owners}{deferred}"
        )
    return 0


def cmd_req_history(args) -> int:
    s = state_store.open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    print(json.dumps({"id": req["id"], "revision": req.get("revision", 1),
                      "history": req.get("history", [])}, indent=2))
    return 0


def report_requirement_groups(
    requirements: list[dict], status_for
) -> list[str]:
    if not requirements:
        return ["_None._", ""]
    groups: dict[str, tuple[str, list[dict]]] = {}
    for requirement in requirements:
        raw_area = requirement.get("area")
        area = raw_area.strip() if isinstance(raw_area, str) and raw_area.strip() else "General"
        key = area.casefold()
        if key not in groups:
            groups[key] = (area, [])
        groups[key][1].append(requirement)

    lines = []
    for _, (area, group) in sorted(groups.items()):
        lines.extend((
            f"#### {baseline_records.markdown_table_cell(area)}",
            "",
            "| ID | Status | Priority | Type | Title | Acceptance criteria |",
            "|---|---|---|---|---|---|",
        ))
        for requirement in sorted(group, key=lambda item: item["id"]):
            values = (
                requirement["id"],
                status_for(requirement),
                requirement.get("priority"),
                requirement.get("type"),
                requirement.get("title"),
                requirement.get("acceptance"),
            )
            lines.append("| " + " | ".join(baseline_records.markdown_table_cell(value) for value in values) + " |")
        lines.append("")
    return lines


def baseline_cr_requirements(
    cr_id: str, previous: dict[str, dict], current: dict[str, dict]
) -> dict[str, list[str]]:
    affected = {
        requirement["id"]: requirement
        for requirement in current.values()
        if any(revision.get("cr") == cr_id for revision in requirement.get("history", []))
    }
    categories = {"added": [], "changed": [], "removed": []}
    for req_id, requirement in sorted(affected.items()):
        old = previous.get(req_id)
        if requirement.get("status") == "removed":
            categories["removed"].append(req_id)
        elif old is None or old.get("status") == "removed":
            categories["added"].append(req_id)
        else:
            categories["changed"].append(req_id)
    return categories


def requirements_history_markdown(s: state_store.Store) -> str:
    lines = [
        f"# Requirements history - {baseline_records.markdown_table_cell(s.project['name'])}",
        "",
        "## Source documents",
        "",
    ]
    sources = s.project.get("requirement_sources", [])
    if sources:
        lines.extend(f"- `{baseline_records.markdown_table_cell(source)}`" for source in sources)
    else:
        lines.append("_No source documents are recorded._")

    baselines = baseline_records.baseline_events(s)
    ordered = sorted(baselines.items(), key=lambda item: baseline_records.baseline_number(item[0]))
    snapshots = []
    audit_events = s.history()
    for baseline_id, event in ordered:
        manifest, register = baseline_records.read_baseline(s, baseline_id, event)
        if issues := gates.baseline_change_request_issues(s, baseline_id, manifest, event, audit_events):
            raise SdlcError(issues[0])
        snapshots.append((baseline_id, manifest, register))

    lines.extend(("", "## Approved baselines", ""))
    if not snapshots:
        lines.append("_No approved requirement baseline is recorded._")
    previous: dict[str, dict] = {}
    for index, (baseline_id, manifest, register) in enumerate(snapshots):
        baseline_requirements_by_id = {requirement["id"]: requirement for requirement in register}
        initial = index == 0
        title = "Initial approved requirement set" if initial else "Approved requirement changes"
        lines.extend((
            f"### {baseline_id} - {title}",
            "",
            f"- Approved by: {baseline_records.markdown_table_cell(manifest['approved_by'])}",
            f"- Approved at: {baseline_records.markdown_table_cell(manifest['approved_at'])}",
            "",
        ))
        if existing_code_commit := manifest.get("existing_code_commit"):
            lines.extend((f"- Existing code commit: `{existing_code_commit}`", ""))
        if initial:
            lines.extend(("#### Initial approved requirement set", ""))
            lines.extend(report_requirement_groups(
                register,
                lambda requirement: "Removed" if requirement.get("status") == "removed" else "Included",
            ))

        snapshot_crs: dict[str, dict] = {}
        if CR_ARTIFACT in manifest.get("artifacts", {}):
            cr_path = (
                f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}/files/{CR_ARTIFACT}"
            )
            snapshot_crs = {
                cr["id"]: cr for cr in json.loads(gates.artifact_bytes(s, cr_path))
            }
        included_crs = manifest.get("change_requests", [])
        if not included_crs:
            lines.extend(("_No tracker-approved change requests were included._", ""))
        for manifest_cr in included_crs:
            cr_id = manifest_cr["id"]
            cr = snapshot_crs.get(cr_id, {})
            lines.extend((
                f"#### {cr_id}: {baseline_records.markdown_table_cell(cr.get('title', 'Change request'))}",
                "",
                f"- Requested by: {baseline_records.markdown_table_cell(cr.get('requester', 'not recorded'))}",
                f"- Approved by: {baseline_records.markdown_table_cell(manifest_cr.get('decided_by', 'not recorded'))}",
                f"- Decision time: {baseline_records.markdown_table_cell(manifest_cr.get('decided_at', 'not recorded'))}",
                f"- Baseline status: baselined in {baseline_id}",
            ))
            if classification := manifest_cr.get("classification"):
                lines.append(
                    f"- Classification: requirement-neutral by "
                    f"{baseline_records.markdown_table_cell(classification.get('by'))} at "
                    f"{baseline_records.markdown_table_cell(classification.get('at'))}; rationale: "
                    f"{baseline_records.markdown_table_cell(classification.get('rationale'))}"
                )
            changes = baseline_cr_requirements(cr_id, previous, baseline_requirements_by_id)
            for category in ("added", "changed", "removed"):
                descriptions = [
                    f"`{req_id}` {baseline_records.markdown_table_cell(baseline_requirements_by_id.get(req_id, previous.get(req_id, {})).get('title', ''))}"
                    for req_id in changes[category]
                ]
                lines.append(f"- Requirements {category}: {', '.join(descriptions) if descriptions else 'none'}")
            lines.append("")

        deployments = [
            deployment for deployment in s.project.get("deployments", [])
            if deployment.get("baseline_id") == baseline_id
        ]
        lines.extend(("#### Deployments", ""))
        if deployments:
            lines.extend(
                f"- {deployment['id']}: {deployment_records.deployment_status_label(deployment)} - {deployment['version']} to "
                f"{deployment['env']}"
                for deployment in sorted(deployments, key=lambda item: item["id"])
            )
        else:
            lines.append("_No deployments recorded this baseline._")
        lines.append("")
        previous = baseline_requirements_by_id

    historical_crs = sorted(
        (cr for cr in s.change_requests if cr.get("status") == "historical"),
        key=lambda cr: (cr.get("decided_on", ""), cr["id"]),
    )
    lines.extend(("## Historical change requests", ""))
    if not historical_crs:
        lines.append("_No imported historical change requests are recorded._")
    else:
        for cr in historical_crs:
            if issues := tracker_validation.cr_audit_issues(cr, audit_events, s):
                raise SdlcError(issues[0])
            requirements = ", ".join(f"`{rid}`" for rid in cr.get("requirements", [])) or "none recorded"
            lines.extend((
                f"### {cr['id']}: {baseline_records.markdown_table_cell(cr['title'])}",
                "",
                "**Approved outside the tracker; not a tracker-approved baseline change.**",
                "",
                f"- Requested by: {baseline_records.markdown_table_cell(cr['requester'])}",
                f"- External decision date: {baseline_records.markdown_table_cell(cr['decided_on'])}",
                f"- Requirements: {requirements}",
                "",
            ))

    unlinked = [
        deployment for deployment in s.project.get("deployments", [])
        if not deployment.get("baseline_id")
    ]
    if unlinked:
        lines.extend(("## Deployments without a recorded baseline", ""))
        lines.extend(
            f"- {deployment['id']}: {deployment_records.deployment_status_label(deployment)} - {deployment['version']} to "
            f"{deployment['env']}"
            for deployment in sorted(unlinked, key=lambda item: item["id"])
        )
        lines.append("")

    lines.extend(("## Current requirement set", ""))
    lines.extend(report_requirement_groups(
        s.requirements, lambda requirement: requirement.get("status", "unknown")
    ))
    return "\n".join(lines).rstrip() + "\n"


def cmd_req_report(args) -> int:
    s = state_store.open_store(args)
    requested = Path(args.out)
    if requested.is_absolute():
        try:
            relative = requested.relative_to(s.root)
        except ValueError as exc:
            raise SdlcError("--out must be inside the project directory.") from exc
    else:
        relative = requested
    if not relative.parts or any(part == ".." for part in relative.parts):
        raise SdlcError("--out must be a project-relative path without parent traversal.")
    target = s.project_path(relative)
    target_relative = target.relative_to(s.root)
    if target.resolve().is_relative_to((s.root / ".sdlc").resolve()):
        raise SdlcError("--out must not target SDLC tracker state under .sdlc.")
    current = s.root
    for part in target_relative.parts:
        current = current / part
        if current.is_symlink():
            raise SdlcError(
                f"Report output path must not contain symlinks: {target_relative.as_posix()}"
            )
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.resolve().is_relative_to(s.root.resolve()):
            raise SdlcError("--out must resolve inside the project directory.")
        target.write_text(requirements_history_markdown(s), encoding="utf-8")
    except OSError as exc:
        raise SdlcError(
            f"Cannot write requirements history report {target_relative.as_posix()}: {exc}"
        ) from exc
    print(f"Wrote {target_relative.as_posix()}")
    return 0


# ---------------------------------------------------------------------- tasks

def retained_g1_baseline(s: state_store.Store) -> str | None:
    gate = s.gate("G1")
    if gate["status"] == "approved":
        return gate.get("baseline")
    if gate["status"] not in ("pending", "rejected"):
        return None
    baseline_id = gate.get("effective_baseline")
    if not baseline_id:
        return None
    if baseline_records.latest_baseline_id(s) != baseline_id:
        raise SdlcError("Retained G1 baseline does not match the latest approved snapshot.")
    latest_request = next(
        (
            event for event in reversed(s.history())
            if event["event"] == "gate-request" and event.get("gate") == "G1"
        ),
        None,
    )
    if latest_request is None or latest_request.get("effective_baseline") != baseline_id:
        raise SdlcError("Retained G1 baseline does not match the pending request history.")
    return baseline_id


def require_requirements_approval(
    s: state_store.Store, action: str, allow_retained_baseline: bool = False
) -> None:
    can_use_retained_baseline = (
        allow_retained_baseline
        and retained_g1_baseline(s)
        and any(cr["status"] == "approved" for cr in s.change_requests)
    )
    if not s.approved("G1") and not can_use_retained_baseline:
        raise SdlcError(f"Cannot {action}: G1 (requirements baseline) must be approved.")
