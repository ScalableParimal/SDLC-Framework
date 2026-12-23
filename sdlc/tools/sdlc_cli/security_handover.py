"""Security decision and handover command integration."""
from __future__ import annotations

import argparse
from pathlib import Path

from . import seams, state_store
from .core import SdlcError


# -------------------------------------------------------------- security policy

def _project_path(s: state_store.Store, path: str) -> Path:
    value = Path(path)
    return value if value.is_absolute() else s.root / value


def _security_report_context(s: state_store.Store, report_path: str):
    from security_policy import (
        SecurityPolicyError,
        audit_decisions,
        read_decision_state,
        read_sarif_file,
    )

    try:
        report, report_sha256 = read_sarif_file(_project_path(s, report_path))
        decisions = read_decision_state(s.dir / "security-decisions.json")
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    audit_errors = audit_decisions(decisions, s.history())
    if audit_errors:
        raise SdlcError("; ".join(audit_errors))
    return report, report_sha256, decisions


def _load_profile(path: Path):
    from security_profile import ProfileError, load_profile

    try:
        return load_profile(path)
    except (OSError, ProfileError) as exc:
        raise SdlcError(str(exc)) from exc


def _require_enforcement_profile(s: state_store.Store, profile_path: str) -> None:
    profile = _load_profile(_project_path(s, profile_path))
    if not profile.enabled or profile.mode != "enforcement":
        raise SdlcError(
            "Human security decisions require an enabled profile with "
            "security.mode set to enforcement."
        )


def _save_security_decision(s: state_store.Store, decisions: dict, decision: dict) -> None:
    decisions["decisions"].append(decision)
    s._save("security-decisions.json", decisions)
    event = (
        "security-risk-decision"
        if decision["kind"] == "risk-acceptance"
        else "security-incomplete-ack"
    )
    s.log(event, decision=decision)


def cmd_security_decision_record(args) -> int:
    from security_policy import (
        SecurityPolicyError,
        confirmation_phrase,
        new_risk_decision,
    )

    s = state_store.open_store(args)
    _require_enforcement_profile(s, args.profile)
    report, _, decisions = _security_report_context(s, args.report)
    try:
        decision = new_risk_decision(
            report=report,
            decision_id=state_store.next_id(decisions["decisions"], "SD"),
            finding_id=args.finding,
            owner=args.owner,
            rationale=args.rationale,
            mitigation=args.mitigation,
            approver=args.by,
            expires_on=args.expires,
            recorded_at=seams.now(),
        )
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    print(
        f"Risk acceptance: {decision['severity'].title()} finding "
        f"{decision['finding_id']}; owner {decision['owner']}; "
        f"expires {decision['expires_on']}; approver {decision['approver']}."
    )
    seams.confirm_human(confirmation_phrase("risk", decision["finding_id"]))
    _save_security_decision(s, decisions, decision)
    print(f"Recorded {decision['id']} in .sdlc/security-decisions.json and history.jsonl.")
    return 0


def cmd_security_decision_acknowledge_incomplete(args) -> int:
    from security_policy import (
        SecurityPolicyError,
        confirmation_phrase,
        new_incomplete_ack,
    )

    s = state_store.open_store(args)
    _require_enforcement_profile(s, args.profile)
    report, report_sha256, decisions = _security_report_context(s, args.report)
    try:
        decision = new_incomplete_ack(
            report=report,
            decision_id=state_store.next_id(decisions["decisions"], "SD"),
            report_sha256=report_sha256,
            owner=args.owner,
            rationale=args.rationale,
            approver=args.by,
            recorded_at=seams.now(),
        )
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    print(
        f"Acknowledging incomplete run {decision['run_id']!r} for this exact report only. "
        "The scan status remains incomplete."
    )
    seams.confirm_human(confirmation_phrase("incomplete", decision["run_id"]))
    _save_security_decision(s, decisions, decision)
    print(f"Recorded {decision['id']} in .sdlc/security-decisions.json and history.jsonl.")
    return 0


def cmd_security_policy_check(args) -> int:
    from security_policy import SecurityPolicyError, evaluate_policy

    s = state_store.open_store(args)
    profile = _load_profile(_project_path(s, args.profile))
    report, report_sha256, decisions = _security_report_context(s, args.report)
    try:
        result = evaluate_policy(
            enabled=profile.enabled,
            mode=profile.mode,
            report=report,
            decisions=decisions,
            report_sha256=report_sha256,
        )
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    for message in result.messages:
        print(message)
    return result.exit_code


# ------------------------------------------------------------------------ cli

def cmd_handover_plan(args: argparse.Namespace) -> int:
    from handover import HandoverError, plan_blocked, write_preview

    store = state_store.open_store(args)
    try:
        path, plan = write_preview(
            store.root, args.out, args.destination, args.include, args.exclude, args.review_reference,
        )
    except (HandoverError, OSError) as exc:
        raise SdlcError(str(exc)) from exc
    for item in plan["files"]:
        print(f'{item["decision"]:9} {item["path"]!r}: {item["reason"]}')
    print(f"Plan {plan['plan_sha256']} (commit {plan['commit']}) saved to {path}. No export written.")
    if plan["receipt_issue"]:
        print(plan["receipt_issue"])
    if plan["unmatched_patterns"]:
        print(f"Unmatched selection patterns: {plan['unmatched_patterns']!r}")
    for item in plan["dependencies"]:
        print(f'{item["severity"]}: {item["path"]!r} -> {item["reference"]!r} [{item["id"]}]')
    if plan["unmatched_reviews"]:
        print(f"Unmatched reference review IDs: {plan['unmatched_reviews']!r}")
    if plan_blocked(plan):
        print("Resolve the reported entries and generate a new plan before exporting.")
        return 1
    return 0


def cmd_handover_export(args: argparse.Namespace) -> int:
    from handover import HandoverError, export_plan

    def confirm_export(expected: str) -> None:
        print(f"Confirm the reviewed local handover plan at {args.plan}.")
        seams.confirm_human(expected)

    try:
        destination = export_plan(state_store.open_store(args).root, Path(args.plan), confirm_export)
    except (HandoverError, OSError) as exc:
        raise SdlcError(str(exc)) from exc
    print(f"Exported the reviewed product snapshot to {destination}.")
    return 0


def cmd_handover_verify(args: argparse.Namespace) -> int:
    from handover import HandoverError, verify_delivery

    try:
        report, passed = verify_delivery(state_store.open_store(args).root, Path(args.plan), args.report)
    except (HandoverError, OSError) as exc:
        raise SdlcError(str(exc)) from exc
    print(f"Export inventory {'verified' if passed else 'failed verification'}; local report: {report}.")
    return 0 if passed else 1
