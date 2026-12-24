"""Argument parser and command dispatch."""
from __future__ import annotations

import argparse
import sys

from . import (
    apicm_cli, autonomy_policy, baseline_records, change_control, change_review, deployment_records,
    documentation, gates, github_approvals, github_project, github_sync, issue_projection, lifecycle, qa,
    reconcile, record_views, reports, requirement_discussion, requirement_register, risk_routing,
    security_handover, speckit, sync_state, task_batches, task_tracking, tracker_validation, ux_workflow,
    verification_runner,
)
from .core import (
    AUTONOMY_PROFILES, DEFAULT_DOCS_ROOT, DEFAULT_REQUIREMENTS_ROOT, DEPLOY_RESULTS, PHASES,
    QA_CASE_LEVELS, QA_CASE_PRIORITIES, QA_CASE_TYPES, QA_DATA_KINDS, QA_DEFECT_PRIORITIES,
    QA_DEFECT_SEVERITIES, QA_DEFECT_TRANSITIONS, QA_MANUAL_RESULTS, QA_READINESS_BOUNDARIES,
    QA_READINESS_CHECKS, QA_REGRESSION_TIERS, QA_RELEASE_PHASES, QA_RETEST_STATUSES,
    QA_ROOT_CAUSES, QA_SESSION_PREFIX, QA_SESSION_RESULTS, REQ_ENDORSEMENT_DECISIONS,
    REQ_MATURITIES, REQ_PRIORITIES, REQ_STATUSES, REQ_TYPES, REQ_VERIFICATION_METHODS,
    REQUIREMENTS_HISTORY_REPORT, SAMPLE_PHASES, SdlcError, TASK_IMPACT_DECISIONS, TASK_STATUSES,
    TASK_TYPES, VERIFICATION_EFFECTS,
)


def add_github_pr(p) -> None:
    p.add_argument("--github-pr", type=int, metavar="N",
                   help="PR with the approver's CODEOWNERS review (required while GitHub approval evidence is on)")


def add_risk_parser(group, kind: str) -> None:
    subject = "approved change request" if kind == "cr" else "open bug task"
    p = group.add_parser(
        "risk", help=f"Assign (human only) or propose a risk class for an {subject}"
    )
    p.add_argument("id")
    choice = p.add_mutually_exclusive_group(required=True)
    choice.add_argument("--class", dest="risk_class", choices=risk_routing.RISK_CLASSES,
                        help="Human assignment; interactive confirmation required")
    choice.add_argument("--propose", choices=risk_routing.RISK_CLASSES,
                        help="Record a non-authoritative proposal; never routes work")
    p.add_argument("--by", help="Named human (required with --class); proposer label with --propose")
    p.add_argument("--rationale", required=True)
    p.add_argument("--gate-impact", action="append", nargs=2, metavar=("GATE", "IMPACT"), default=[],
                   help="G1, G2 or G3, followed by unchanged, affected or unknown (repeatable; missing is unknown)")
    p.add_argument("--trigger", action="append", choices=risk_routing.RISK_TRIGGERS, default=[],
                   help="Major trigger from sdlc/core/risk-classes.md (repeatable)")
    p.set_defaults(func=risk_routing.cmd_risk, kind=kind)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdlc", description="Agentic SDLC state tracker")
    parser.add_argument("--root", help="Project root (default: search upward for .sdlc/)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="Initialize .sdlc/ state and docs folders")
    p.add_argument("--name", required=True)
    p.add_argument("--requirements", action="append", help="Requirement document path (repeatable)")
    p.add_argument("--adopt", action="store_true", help="Initialize in brownfield adoption mode")
    p.add_argument("--docs-dir", default=DEFAULT_DOCS_ROOT, help="Repository-relative documentation root")
    p.add_argument(
        "--requirements-dir",
        default=DEFAULT_REQUIREMENTS_ROOT,
        help="Repository-relative requirements root",
    )
    p.set_defaults(func=lifecycle.cmd_init)

    sample = sub.add_parser("sample", help="Create reusable synthetic sample projects")
    sample_commands = sample.add_subparsers(dest="action", required=True)
    p = sample_commands.add_parser("create", help="Create an isolated sample project at a lifecycle phase")
    p.add_argument("--dir", required=True, help="Empty destination directory (or a new child of an existing parent)")
    p.add_argument("--phase", choices=tuple(SAMPLE_PHASES), required=True)
    p.set_defaults(func=lifecycle.cmd_sample_create)

    p = sub.add_parser("status", help="Show phase, gates, counts and the next step")
    p.set_defaults(func=lifecycle.cmd_status)

    ux = sub.add_parser("ux", help="Configure the optional UX design gate")
    ux_commands = ux.add_subparsers(dest="action", required=True)
    p = ux_commands.add_parser("check", help="Check UX tokens and prototype offline")
    p.set_defaults(func=ux_workflow.cmd_ux_check)
    reference = ux_commands.add_parser("reference", help="Register or list UX design references offline")
    reference_commands = reference.add_subparsers(dest="reference_action", required=True)
    p = reference_commands.add_parser("add", help="Register a local UX reference asset")
    p.add_argument("--id", required=True, help="Stable reference ID, e.g. REF-001")
    p.add_argument("--type", choices=ux_workflow.UX_REFERENCE_TYPES, required=True)
    p.add_argument(
        "--source", required=True,
        help="Original HTTP(S) URL without credentials/query/fragment, or owner-supplied description",
    )
    p.add_argument("--license", default="", help="Licence or permission statement")
    p.add_argument("--fidelity", choices=ux_workflow.UX_REFERENCE_FIDELITIES, required=True)
    p.add_argument("--req", action="append", default=[], help="Requirement ID informed by this reference")
    p.add_argument("--screen", action="append", default=[], help="Prototype screen informed by this reference")
    p.add_argument("--path", required=True, help="Existing asset path inside the reference folder")
    p.set_defaults(func=ux_workflow.cmd_ux_reference_add)
    p = reference_commands.add_parser("list", help="List registered UX references offline")
    p.set_defaults(func=ux_workflow.cmd_ux_reference_list)
    p = ux_commands.add_parser("enable", help="Enable UX for named UI surfaces (human only)")
    p.add_argument("--surfaces", required=True, help="Comma-separated UI surfaces, e.g. web,mobile")
    p.add_argument("--level", choices=ux_workflow.UX_LEVELS, default="standard")
    p.add_argument("--by", required=True)
    p.set_defaults(func=ux_workflow.cmd_ux_configure)
    p = ux_commands.add_parser("set-level", help="Change the UX level (human only)")
    p.add_argument("--level", choices=ux_workflow.UX_LEVELS, required=True)
    p.add_argument("--by", required=True)
    p.set_defaults(func=ux_workflow.cmd_ux_configure)
    p = ux_commands.add_parser("disable", help="Disable UX (human only)")
    p.add_argument("--by", required=True)
    p.set_defaults(func=ux_workflow.cmd_ux_configure)

    docs = sub.add_parser("docs", help="Configure optional product documentation")
    docs_commands = docs.add_subparsers(dest="action", required=True)
    p = docs_commands.add_parser("status", help="Show documentation status and missing outcomes")
    p.set_defaults(func=documentation.cmd_docs_status)
    p = docs_commands.add_parser("enable", help="Enable documentation (human only)")
    p.add_argument("--by", required=True)
    p.set_defaults(func=documentation.cmd_docs_configure)
    p = docs_commands.add_parser("disable", help="Disable documentation (human only)")
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=documentation.cmd_docs_configure)

    qa_commands = sub.add_parser("qa", help="Use the optional QA toolkit").add_subparsers(
        dest="action", required=True
    )
    p = qa_commands.add_parser("status", help="Show QA integration status and recorded skips")
    p.set_defaults(func=qa.cmd_qa_status)
    for action in ("enable", "disable"):
        p = qa_commands.add_parser(action, help=f"{action.capitalize()} QA integration (human only)")
        p.add_argument("--by", required=True, help="Name of the project owner")
        p.set_defaults(func=qa.cmd_qa_configure)
    p = qa_commands.add_parser("skip", help="Record a QA step as skipped, not passed")
    p.add_argument("step", help="QA step being skipped")
    p.add_argument("--by", required=True, help="Name of the person recording the skip")
    p.add_argument("--reason", help="Concise, redacted reason for skipping")
    p.set_defaults(func=qa.cmd_qa_skip)
    p = qa_commands.add_parser("review", help="Review requirement testability on demand")
    p.add_argument("--req", action="append", help="Requirement ID to review (repeatable; default: all active)")
    p.add_argument("--register", action="store_true", help="Record stable IDs for reviewed criterion text")
    p.add_argument("--by", help="Name of the person registering criterion IDs")
    p.set_defaults(func=qa.cmd_qa_review)
    p = qa_commands.add_parser("coverage", help="Report covered, partial, and uncovered test design")
    p.add_argument("--req", action="append", help="Requirement ID to report (repeatable; default: all active)")
    p.set_defaults(func=qa.cmd_qa_coverage)
    case_commands = qa_commands.add_parser("case", help="Manage QA test case designs").add_subparsers(
        dest="action", required=True
    )
    p = case_commands.add_parser("add", help="Register a test case and its criterion links")
    p.add_argument("--title", required=True)
    p.add_argument("--ac", action="append", required=True, help="Registered criterion ID (repeatable)")
    p.add_argument("--coverage", choices=("full", "partial"), default="partial")
    p.add_argument("--level", required=True, choices=QA_CASE_LEVELS)
    p.add_argument("--type", required=True, choices=QA_CASE_TYPES)
    p.add_argument("--priority", required=True, choices=QA_CASE_PRIORITIES)
    p.add_argument("--precondition", action="append", default=[], help="Case precondition (repeatable)")
    p.add_argument("--step", action="append", required=True, help="Step to execute (repeatable)")
    p.add_argument("--expected", required=True)
    p.add_argument("--verify-command", help="Existing named verification command; does not execute it")
    p.add_argument("--by", required=True, help="Name of the person registering the test case")
    p.set_defaults(func=qa.cmd_qa_case_add)
    p = case_commands.add_parser("list", help="List test case designs without running them")
    p.add_argument("id", nargs="?", help="Optional test case ID")
    p.set_defaults(func=qa.cmd_qa_case_list)
    plan_commands = qa_commands.add_parser("plan", help="Declare verification targets and test data").add_subparsers(
        dest="action", required=True
    )
    for action in ("add", "update"):
        p = plan_commands.add_parser(action, help=f"{action.capitalize()} a QA test plan")
        if action == "add":
            p.add_argument("--req", required=True, help="Requirement being planned")
        else:
            p.add_argument("id", help="Test plan ID, for example QP-001")
        p.add_argument("--method", choices=REQ_VERIFICATION_METHODS)
        p.add_argument("--target", help="Observable target or measurable threshold")
        p.add_argument("--tool", help="Tool name (not a command to execute)")
        p.add_argument("--environment", help="Environment identifier")
        p.add_argument("--build", help="Build identifier")
        p.add_argument("--configuration", help="Configuration identifier, not its contents")
        p.add_argument("--data", choices=QA_DATA_KINDS, help="Data classification, never data contents")
        p.add_argument("--by", required=True, help="Name of the person recording the declaration")
        p.set_defaults(func=qa.cmd_qa_plan_save)
    p = plan_commands.add_parser("list", help="Report test plans and missing inputs")
    p.add_argument("id", nargs="?", help="Optional test plan ID")
    p.set_defaults(func=qa.cmd_qa_plan_list)
    run_commands = qa_commands.add_parser("run", help="Track per-build QA test runs").add_subparsers(
        dest="action", required=True
    )
    for action, handler in (("record", qa.cmd_qa_run_record), ("execute", qa.cmd_qa_run_execute)):
        p = run_commands.add_parser(action, help=f"{action.capitalize()} a QA test run")
        p.add_argument("--case", action="append", default=[], help="Registered case ID (repeatable)")
        p.add_argument("--suite", help="Optional suite identifier")
        p.add_argument("--build", required=True)
        p.add_argument("--environment", required=True)
        p.add_argument("--by", required=True, help="Name of the person recording the run")
        if action == "record":
            p.add_argument("--result", required=True, choices=QA_MANUAL_RESULTS)
            p.add_argument("--evidence", required=True, help="Concise redacted reference")
        else:
            p.add_argument("--verify-command", required=True, help="Existing named verification command")
            p.add_argument("--grant", dest="grant_id", help="Existing scoped verification grant")
            p.add_argument("--session", help="Work-session identifier matching the verification grant")
        p.set_defaults(func=handler)
    p = run_commands.add_parser("list", help="Summarize recorded runs without executing tests")
    p.add_argument("--build", help="Show only runs for this build")
    p.add_argument("--environment", help="Show only runs for this environment")
    p.set_defaults(func=qa.cmd_qa_run_list)

    regression_commands = qa_commands.add_parser("regression", help="Plan advisory regression testing").add_subparsers(
        dest="action", required=True
    )
    p = regression_commands.add_parser("plan", help="Record a tier and suite scope from impact candidates")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--cr", help="Change request ID")
    source.add_argument("--bug", help="Bug task ID")
    p.add_argument("--tier", choices=QA_REGRESSION_TIERS, required=True)
    p.add_argument("--suite", action="append", required=True, help="Suite identifier (repeatable)")
    p.add_argument("--case", action="append", default=[], help="Optional planned case ID (repeatable)")
    p.add_argument("--path", action="append", default=[], help="Repository-relative impact candidate (repeatable)")
    p.add_argument("--build", required=True)
    p.add_argument("--environment", required=True)
    p.add_argument("--rationale", required=True, help="Why this tier and scope were selected")
    p.add_argument("--by", required=True, help="Name of the person recording the plan")
    p.set_defaults(func=qa.cmd_qa_regression_plan)
    p = regression_commands.add_parser("list", help="Show regression plans and their recorded run scope")
    p.add_argument("id", nargs="?", help="Optional regression plan ID")
    p.set_defaults(func=qa.cmd_qa_regression_list)

    p = qa_commands.add_parser("metrics", help="Report scoped QA metrics without running tests")
    p.add_argument("--build", action="append", required=True, help="Build identifier (repeatable for comparison)")
    p.add_argument("--environment", required=True)
    p.add_argument("--from", dest="start", required=True, help="First UTC day included (YYYY-MM-DD)")
    p.add_argument("--until", required=True, help="First UTC day excluded (YYYY-MM-DD)")
    p.add_argument("--release", help="Declared release cohort for leakage and removal efficiency")
    p.add_argument("--plan", help="Regression plan ID for execution progress")
    p.add_argument("--loc", type=int, help="Measured source LOC for a single selected build")
    p.add_argument("--loc-evidence", help="Concise redacted reference for the LOC measurement")
    p.set_defaults(func=qa.cmd_qa_metrics)

    p = qa_commands.add_parser("readiness", help="Review QA readiness on demand without requesting a gate")
    qa.add_qa_readiness_scope(p)
    p.add_argument("--check", choices=QA_READINESS_CHECKS, help="Run only the selected check")
    p.add_argument("--skip", choices=QA_READINESS_CHECKS, help="Audit a skip instead of running this check")
    p.add_argument("--by", help="Name of the person recording the skip")
    p.add_argument("--reason", help="Redacted skip reason")
    p.set_defaults(func=qa.cmd_qa_readiness)
    p = qa_commands.add_parser("strict", help="Change one strict readiness check (human only)")
    p.add_argument("--boundary", choices=QA_READINESS_BOUNDARIES, required=True)
    p.add_argument("--check", choices=QA_READINESS_CHECKS, required=True)
    toggle = p.add_mutually_exclusive_group(required=True)
    toggle.add_argument("--on", action="store_true", dest="on")
    toggle.add_argument("--off", action="store_false", dest="on")
    p.add_argument("--by", required=True, help="Name of the owner deciding the policy")
    p.add_argument("--reason", required=True, help="Concise redacted decision reason")
    p.set_defaults(func=qa.cmd_qa_strict)

    quarantines = qa_commands.add_parser("quarantine", help="Track case quarantines").add_subparsers(
        dest="action", required=True
    )
    for action in ("add", "resolve", "list"):
        p = quarantines.add_parser(action)
        if action in ("add", "resolve"):
            p.add_argument("--by", required=True)
            p.add_argument("--reason", required=True)
        if action == "add":
            p.add_argument("--case", required=True, help="Registered case ID")
            p.add_argument("--owner", required=True, help="Person responsible for reviewing the quarantine")
            p.add_argument("--until", required=True, help="Expiry at midnight UTC on this date (YYYY-MM-DD)")
        elif action == "resolve":
            p.add_argument("id", help="Quarantine ID, for example QN-001")
        p.set_defaults(func=qa.cmd_qa_quarantine)

    deferrals = qa_commands.add_parser("deferral", help="Track build-specific deferred QA defects").add_subparsers(
        dest="action", required=True
    )
    for action in ("propose", "accept", "list"):
        p = deferrals.add_parser(action)
        if action != "list":
            p.add_argument("defect", help="Existing QA defect ID")
            p.add_argument("--build", required=True)
            p.add_argument("--by", required=True)
            p.add_argument("--reason", required=True)
        p.set_defaults(func=qa.cmd_qa_deferral)

    for kind, label in (("uat", "UAT"), ("explore", "exploratory testing")):
        sessions = qa_commands.add_parser(kind, help=f"Track optional {label} sessions").add_subparsers(
            dest="action", required=True
        )
        p = sessions.add_parser("plan", help=f"Plan a manual {label} session")
        p.add_argument("--build", required=True)
        p.add_argument("--environment", required=True)
        p.add_argument("--by", required=True)
        if kind == "uat":
            p.add_argument("--scope", required=True, help="Business scenario")
            p.add_argument("--step", action="append", required=True, help="Sign-off script step (repeatable)")
            p.add_argument("--expected", required=True, help="Expected business outcome")
        else:
            p.add_argument("--charter", required=True, help="Exploratory objective and scope")
            p.add_argument("--minutes", type=int, required=True, help="Planned time box in minutes")
        p.set_defaults(func=qa.cmd_qa_session_plan, session_kind=kind)
        p = sessions.add_parser("record", help=f"Append a manual {label} outcome")
        p.add_argument("id", help=f"Session ID, for example {QA_SESSION_PREFIX[kind]}-001")
        p.add_argument("--result", required=True, choices=QA_SESSION_RESULTS[kind])
        p.add_argument("--by", required=True, help="Name of the person who made the declaration")
        p.add_argument("--note", required=True, help="Concise redacted outcome, findings, or skip reason")
        p.add_argument("--defect", action="append", default=[], help="Linked QA defect ID (repeatable)")
        p.set_defaults(func=qa.cmd_qa_session_record, session_kind=kind)
        p = sessions.add_parser("list", help=f"Show {label} plans and outcomes")
        p.add_argument("id", nargs="?", help="Optional session ID")
        p.set_defaults(func=qa.cmd_qa_session_list, session_kind=kind)

    defect_commands = qa_commands.add_parser("defect", help="Manage QA defect records").add_subparsers(
        dest="action", required=True
    )
    for action, handler in (("add", qa.cmd_qa_defect_add), ("update", qa.cmd_qa_defect_update)):
        creating = action == "add"
        p = defect_commands.add_parser(action, help=f"{action.capitalize()} a QA defect")
        p.add_argument("--title", required=creating)
        p.add_argument("--severity", required=creating, choices=QA_DEFECT_SEVERITIES)
        p.add_argument("--priority", required=creating, choices=QA_DEFECT_PRIORITIES)
        p.add_argument("--root-cause", choices=QA_ROOT_CAUSES)
        p.add_argument("--release", help="Declared release identifier; pair with --release-phase")
        p.add_argument("--release-phase", choices=QA_RELEASE_PHASES, help="Pre/post-release discovery classification")
        p.add_argument("--req", action="append", help="Linked requirement ID (repeat for multiple)")
        p.add_argument("--task", action="append", help="Linked task ID (repeat for multiple)")
        p.add_argument("--test", action="append", help="Linked test task or QA case ID (repeat for multiple)")
        p.add_argument("--by", required=True, help="Name of the person recording the change")
        if creating:
            p.add_argument("--environment", required=True)
            p.add_argument("--found-build", required=True)
        else:
            p.add_argument("id", help="Defect ID, for example DEF-001")
            p.add_argument("--status", choices=tuple(QA_DEFECT_TRANSITIONS.values()))
            p.add_argument("--fixed-build", help="Build containing the fix")
        p.set_defaults(func=handler)
    p = defect_commands.add_parser("list", help="Show defects and their recorded status history")
    p.add_argument("id", nargs="?", help="Optional defect ID")
    p.set_defaults(func=qa.cmd_qa_defect_list)
    p = defect_commands.add_parser("verify", help="Record a retest by a different declared actor")
    p.add_argument("id", help="Defect ID, for example DEF-001")
    p.add_argument("--result", required=True, choices=tuple(QA_RETEST_STATUSES))
    p.add_argument("--build", required=True, help="Build that was retested")
    p.add_argument("--by", required=True, help="Declared tester name; not authenticated")
    p.set_defaults(func=qa.cmd_qa_defect_verify)

    apicm_commands = sub.add_parser("apicm", help="Local product intelligence").add_subparsers(
        dest="action", required=True
    )
    p = apicm_commands.add_parser("status", help="Show whether APICM is enabled")
    p.set_defaults(func=apicm_cli.cmd_apicm_configure)
    p = apicm_commands.add_parser("discover", help="List local repository paths without reading file contents")
    p.add_argument("--path", default=".", help="Repository-relative directory to inventory")
    p.set_defaults(func=apicm_cli.cmd_apicm_discover)
    p = apicm_commands.add_parser("context", help="Retrieve bounded product context for a task brief")
    p.add_argument(
        "--task", required=True,
        help="Task brief used for lexical record and path matching",
    )
    p.add_argument(
        "--budget", type=int, default=None,
        help="Approximate context-token budget (default: 2000)",
    )
    p.add_argument(
        "--path", default=".",
        help="Repository-relative directory for path-only fallback context",
    )
    p.set_defaults(func=apicm_cli.cmd_apicm_context)
    p = apicm_commands.add_parser("validate", help="Validate accepted knowledge records")
    p.add_argument(
        "--path", default="docs/product-knowledge/records",
        help="Repository-relative directory containing accepted record JSON files",
    )
    p.set_defaults(func=apicm_cli.cmd_apicm_validate)
    p = apicm_commands.add_parser("refresh", help="Incrementally refresh the local APICM index")
    p.add_argument(
        "--path", default="docs/product-knowledge/records",
        help="Repository-relative directory containing accepted record JSON files",
    )
    p.add_argument(
        "--force-fallback", action="store_true",
        help="Use deterministic standard-library search instead of FTS5",
    )
    p.set_defaults(func=apicm_cli.cmd_apicm_refresh)
    p = apicm_commands.add_parser(
        "report", help="Report APICM freshness, pending proposals, and requirement coverage"
    )
    p.set_defaults(func=apicm_cli.cmd_apicm_report)
    p = apicm_commands.add_parser(
        "impact", help="Find relationship-linked impact candidates for a tracker task"
    )
    p.add_argument("--task", required=True, help="Tracker task ID, for example T-123")
    p.set_defaults(func=apicm_cli.cmd_apicm_impact)
    proposal = apicm_commands.add_parser(
        "proposal", help="Review local APICM knowledge-update proposals"
    ).add_subparsers(dest="action", required=True)
    p = proposal.add_parser("list", help="List local APICM proposals")
    p.add_argument(
        "--status",
        choices=("accepted", "accepting", "deferred", "pending", "rejected", "superseded"),
        help="Filter proposals by review status",
    )
    p.set_defaults(func=apicm_cli.cmd_apicm_proposal)
    p = proposal.add_parser("show", help="Show a local APICM proposal")
    p.add_argument("id")
    p.set_defaults(func=apicm_cli.cmd_apicm_proposal)
    p = proposal.add_parser(
        "create", help="Create a pending proposal from a repository-relative draft record"
    )
    p.add_argument("--record", required=True, help="Repository-relative JSON draft record path")
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.set_defaults(func=apicm_cli.cmd_apicm_proposal)
    p = proposal.add_parser(
        "repair", help="Propose a repair to a pending invalidation"
    )
    p.add_argument("id", help="Pending invalidation proposal ID")
    p.add_argument("--record", required=True, help="Repository-relative JSON draft record path")
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.set_defaults(func=apicm_cli.cmd_apicm_proposal)
    p = proposal.add_parser(
        "review-batch",
        help="Preview and accept citation-refresh proposals in one owner-confirmed batch",
    )
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Exclude a citation-refresh proposal from this batch",
    )
    p.set_defaults(func=apicm_cli.cmd_apicm_proposal)
    p = proposal.add_parser(
        "defer", help="Defer a pending proposal with an owner/delegate rationale"
    )
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.add_argument("--reason", required=True, help="Why this proposal is deferred")
    p.set_defaults(func=apicm_cli.cmd_apicm_proposal)
    for action in ("accept", "reject"):
        p = proposal.add_parser(action, help="Human only; interactive confirmation required")
        p.add_argument("id")
        p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
        if action == "reject":
            p.add_argument("--note", required=True, help="Reason for rejecting the proposal")
        p.set_defaults(func=apicm_cli.cmd_apicm_proposal)
    p = apicm_commands.add_parser("enable", help="Enable APICM (human only)")
    p.add_argument("--by", required=True, help="Name of the product owner")
    p.add_argument("--delegate", action="append", default=[], help="Name a knowledge-review delegate")
    p.add_argument("--exclude", action="append", default=[], help="Exclude a repository-relative path")
    p.set_defaults(func=apicm_cli.cmd_apicm_configure)
    p = apicm_commands.add_parser("disable", help="Disable APICM (human only)")
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=apicm_cli.cmd_apicm_configure)

    p = sub.add_parser("phase", help="Move to a lifecycle phase (gate-checked)")
    p.add_argument("phase", choices=PHASES)
    p.set_defaults(func=lifecycle.cmd_phase)

    gate = sub.add_parser("gate", help="Human approval gates").add_subparsers(dest="action", required=True)
    p = gate.add_parser("request")
    p.add_argument("gate")
    p.add_argument("--artifact", action="append", required=True, help="Evidence file for review (repeatable)")
    p.add_argument("--summary", required=True)
    qa.add_qa_readiness_scope(p)
    p.add_argument("--skip-qa", action="store_true", help="Skip advisory QA for a G4 request; cannot skip strict checks")
    p.add_argument("--qa-by", help="Name of the person recording the advisory QA skip")
    p.set_defaults(func=gates.cmd_gate_request)
    for name, func in (("approve", gates.cmd_gate_approve), ("reject", gates.cmd_gate_reject)):
        p = gate.add_parser(name, help="Human only; interactive confirmation required")
        p.add_argument("gate")
        p.add_argument("--by", required=True)
        p.add_argument("--note", required=(name == "reject"))
        if name == "approve":
            add_github_pr(p)
        p.set_defaults(func=func)
    p = gate.add_parser("check", help="Exit 0 only if the gate is approved")
    p.add_argument("gate")
    p.set_defaults(func=gates.cmd_gate_check)
    p = gate.add_parser("evidence", help="Generate a deterministic, read-only gate evidence packet")
    p.add_argument("gate")
    p.add_argument("--out", help="Output directory inside the project")
    p.set_defaults(func=gates.cmd_gate_evidence)

    baseline = sub.add_parser("baseline", help="Inspect approved G1 requirement snapshots").add_subparsers(
        dest="action", required=True
    )
    p = baseline.add_parser("list")
    p.set_defaults(func=baseline_records.cmd_baseline_list)
    p = baseline.add_parser("show")
    p.add_argument("id")
    p.set_defaults(func=baseline_records.cmd_baseline_show)
    p = baseline.add_parser("edition", help="Generate an approved SRS edition from a verified baseline")
    p.add_argument("id")
    p.set_defaults(func=baseline_records.cmd_baseline_edition)
    p = baseline.add_parser("diff")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--format", choices=("json", "md", "business"), default="json")
    p.set_defaults(func=baseline_records.cmd_baseline_diff)

    cr = sub.add_parser("cr", help="Track and review requirement changes").add_subparsers(
        dest="action", required=True
    )
    p = cr.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--requester", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--req", action="append", required=True, help="Affected or planned requirement ID (repeatable)")
    p.set_defaults(func=change_control.cmd_cr_add)
    p = cr.add_parser("import", help="Import a pre-registry change request as historical")
    p.add_argument("id")
    p.add_argument("--requester", required=True)
    p.add_argument("--decided-on", required=True)
    p.add_argument("--req", action="append", required=True, help="Affected requirement ID (repeatable)")
    p.add_argument("--commit", help="Optional source Git commit SHA")
    p.set_defaults(func=change_control.cmd_cr_import)
    p = cr.add_parser("list")
    p.set_defaults(func=change_control.cmd_cr_list)
    p = cr.add_parser("show", help="Show one change request record as JSON (read-only)")
    p.add_argument("id")
    p.set_defaults(func=record_views.cmd_cr_show)
    p = cr.add_parser("triage", help="Record BA triage for a submitted or deferred request")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named BA triage owner")
    p.add_argument("--priority", required=True, help="Triage priority label")
    p.add_argument("--urgency", required=True, help="Triage urgency label")
    p.set_defaults(func=change_control.cmd_cr_triage)
    for action in ("defer", "withdraw"):
        p = cr.add_parser(action, help=f"{action.capitalize()} a triaged change request")
        p.add_argument("id")
        p.add_argument("--by", required=True, help="Named disposition owner")
        p.add_argument("--rationale", required=True, help="Why the request is deferred or withdrawn")
        p.set_defaults(func=change_control.cmd_cr_disposition, action=action)
    p = cr.add_parser("impact")
    p.add_argument("id")
    p.add_argument("--path", action="append", default=[], metavar="REPO_PATH",
                   help="Include a repository-relative source or test file (repeatable)")
    p.add_argument("--gate-impact", action="append", nargs=2, metavar=("GATE", "IMPACT"), default=[],
                   help="G1, G2 or G3, followed by unchanged, affected or unknown (repeatable)")
    p.add_argument("--rationale", help="Document the artifact and risk assessment for this approved change")
    p.set_defaults(func=change_control.cmd_cr_impact)
    p = cr.add_parser("timing", help="Report recorded cycle-time intervals without inferring missing durations")
    p.add_argument("id", help="Change request ID")
    p.add_argument("--out", help="Repository-relative Markdown report path")
    p.set_defaults(func=reports.cmd_cr_timing)
    p = cr.add_parser("classify", help="Human only; classify an approved CR as requirement-neutral")
    p.add_argument("id")
    p.add_argument("--classification", choices=["requirement-neutral"], required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--rationale", required=True)
    p.set_defaults(func=change_control.cmd_cr_classify)
    add_risk_parser(cr, "cr")
    for action in ("approve", "reject"):
        p = cr.add_parser(action, help="Human only; interactive confirmation required")
        p.add_argument("id")
        p.add_argument("--by", required=True)
        p.add_argument("--note", required=action == "reject")
        if action == "approve":
            add_github_pr(p)
        p.set_defaults(func=change_control.cmd_cr_decide)

    clarification = sub.add_parser(
        "clarification", help="Record behavior-preserving requirement addenda"
    ).add_subparsers(dest="action", required=True)
    p = clarification.add_parser("add", help="Record an immutable, human-confirmed addendum")
    p.add_argument("--cr", required=True, help="Human-approved clarification-only change request")
    p.add_argument("--req", action="append", required=True, help="Requirement in the complete CR scope")
    p.add_argument("--baseline", required=True, help="Approved baseline containing the requirements")
    p.add_argument("--original-context", required=True, help="Original wording and context")
    p.add_argument("--clarification", required=True, help="Clarifying wording that preserves behavior")
    p.add_argument("--rationale", required=True, help="Why intent, scope and acceptance behavior are unchanged")
    p.add_argument("--by", required=True, help="Named human reviewer")
    p.set_defaults(func=change_control.cmd_clarification_add)
    p = clarification.add_parser("list", help="List integrity-verified clarification addenda")
    p.set_defaults(func=change_control.cmd_clarification_list)

    bug = sub.add_parser("bug", help="Bug-task change routing").add_subparsers(dest="action", required=True)
    add_risk_parser(bug, "bug")

    routing = sub.add_parser(
        "risk-routing", help="Configure opt-in risk-tiered change routing"
    ).add_subparsers(dest="action", required=True)
    for action in ("enable", "disable"):
        p = routing.add_parser(action, help="Human decision; enable needs interactive confirmation")
        p.add_argument("--by", required=True, help="Named human decision maker")
        p.set_defaults(func=risk_routing.cmd_risk_routing)
    p = routing.add_parser("status", help="Show the setting and each change's effective route")
    p.set_defaults(func=risk_routing.cmd_risk_routing)

    review = sub.add_parser(
        "change-review", help="Combined, hash-bound review for human-classified Minor/Standard changes"
    ).add_subparsers(dest="action", required=True)
    p = review.add_parser("request", help="Request one review of the affected gates for a CR or bug task")
    p.add_argument("id", help="CR-nnn or bug task T-nnn")
    p.add_argument("--artifact", action="append", nargs=2, metavar=("GATE", "PATH"), default=[],
                   help="Reviewed artifact for an affected gate (repeatable; one or more per affected gate)")
    p.add_argument("--summary", required=True)
    p.set_defaults(func=change_review.cmd_change_review_request)
    for action in ("approve", "reject"):
        p = review.add_parser(action, help="Human only; requires interactive confirmation")
        p.add_argument("id")
        p.add_argument("--by", required=True, help="Named human reviewer")
        p.add_argument("--note")
        if action == "approve":
            add_github_pr(p)
        p.set_defaults(func=getattr(change_review, f"cmd_change_review_{action}"))
    p = review.add_parser("list", help="List change reviews")
    p.set_defaults(func=change_review.cmd_change_review_list)

    github = sub.add_parser(
        "github-approvals", help="Configure opt-in GitHub-native approval evidence"
    ).add_subparsers(dest="action", required=True)
    p = github.add_parser("enable", help="Human decision; interactive confirmation required")
    p.add_argument("--repo", required=True, help="OWNER/REPO whose PR reviews and runs are verified")
    p.add_argument("--environment", action="append", default=[], metavar="TRACKER_ENV=GITHUB_ENV",
                   help="GitHub environment for a tracker deployment env (repeatable; default: same name)")
    p.add_argument("--by", required=True, help="Named human decision maker")
    p.set_defaults(func=github_approvals.cmd_github_approvals)
    p = github.add_parser("disable", help="Human decision; interactive confirmation required")
    p.add_argument("--by", required=True, help="Named human decision maker")
    p.set_defaults(func=github_approvals.cmd_github_approvals)
    p = github.add_parser("status", help="Show the mode, repository, environments and approver mapping")
    p.set_defaults(func=github_approvals.cmd_github_approvals)

    approvers = sub.add_parser(
        "approvers", help="Map named approvers to GitHub logins"
    ).add_subparsers(dest="action", required=True)
    for action in ("map", "unmap"):
        p = approvers.add_parser(action, help="Human decision; interactive confirmation required")
        p.add_argument("--name", required=True, help="Approver name used with --by")
        p.add_argument("--login", required=action == "map", help="GitHub login")
        p.add_argument("--by", required=True, help="Named human decision maker")
        p.set_defaults(func=github_approvals.cmd_approvers)

    req = sub.add_parser("req", help="Requirements register").add_subparsers(dest="action", required=True)
    p = req.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--id")
    p.add_argument("--type", choices=REQ_TYPES, default="functional")
    p.add_argument("--priority", choices=REQ_PRIORITIES, default="must")
    p.add_argument("--source", help="Where it came from, e.g. requirements/spec.md#login")
    p.add_argument("--area", help="Optional requirement subject area")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.add_argument("--rationale", help="Why this requirement is needed")
    p.add_argument("--verification", choices=REQ_VERIFICATION_METHODS, help="How this requirement will be verified")
    p.add_argument("--acceptance", action="append", help="Acceptance criterion (repeatable)")
    p.set_defaults(func=requirement_register.cmd_req_add)
    p = req.add_parser("update")
    p.add_argument("id")
    p.add_argument("--title")
    p.add_argument("--type", choices=REQ_TYPES)
    p.add_argument("--priority", choices=REQ_PRIORITIES)
    p.add_argument("--source")
    p.add_argument("--area", help="Set the requirement subject area")
    p.add_argument("--rationale", help="Why this requirement is needed")
    p.add_argument("--verification", choices=REQ_VERIFICATION_METHODS, help="How this requirement will be verified")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.add_argument("--status", choices=["removed"])
    acceptance = p.add_mutually_exclusive_group()
    acceptance.add_argument("--acceptance", action="append", help="Append an acceptance criterion (repeatable)")
    acceptance.add_argument("--replace-acceptance", action="append", help="Replace acceptance criteria (repeatable)")
    p.set_defaults(func=requirement_register.cmd_req_update)
    p = req.add_parser("maturity", help="Set requirement maturity and deferral metadata")
    p.add_argument("id")
    p.add_argument("--value", choices=REQ_MATURITIES, required=True)
    p.add_argument("--defer-reason", help="Rationale for deferring the requirement")
    p.add_argument("--target-release", help="Target release for the deferred requirement")
    p.add_argument("--clear-deferral", action="store_true", help="Reactivate a deferred requirement")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.set_defaults(func=requirement_register.cmd_req_maturity)
    p = req.add_parser("owner", help="Assign or remove a requirement owner")
    p.add_argument("id")
    owner_action = p.add_mutually_exclusive_group(required=True)
    owner_action.add_argument("--add", help="Add an owner")
    owner_action.add_argument("--remove", help="Remove an owner")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.set_defaults(func=requirement_register.cmd_req_owner)
    p = req.add_parser("endorse", help="Record an assigned owner's endorsement or change request")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Assigned requirement owner")
    p.add_argument("--decision", choices=REQ_ENDORSEMENT_DECISIONS, required=True)
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.set_defaults(func=requirement_register.cmd_req_endorse)
    p = req.add_parser("list")
    p.add_argument("--status", choices=REQ_STATUSES)
    p.add_argument("--area", help="Filter by subject area (case-insensitive)")
    p.set_defaults(func=requirement_register.cmd_req_list)
    p = req.add_parser("show", help="Show one requirement record as JSON (read-only)")
    p.add_argument("id")
    p.set_defaults(func=record_views.cmd_req_show)
    p = req.add_parser("history")
    p.add_argument("id")
    p.set_defaults(func=requirement_register.cmd_req_history)
    p = req.add_parser("report", help="Generate the requirements history report")
    p.add_argument("--out", default=REQUIREMENTS_HISTORY_REPORT,
                   help=f"Markdown output path relative to the project root (default: {REQUIREMENTS_HISTORY_REPORT})")
    p.set_defaults(func=requirement_register.cmd_req_report)
    rounds = req.add_parser(
        "round", help="Capture immutable requirement discussion rounds and compare them"
    ).add_subparsers(dest="round_action", required=True)
    p = rounds.add_parser("capture", help="Capture the current requirements discussion state")
    p.add_argument("--label", required=True, help="Unique, human-readable discussion-round label")
    p.add_argument("--summary", help="Optional summary of the discussion round")
    p.set_defaults(func=requirement_discussion.cmd_req_round_capture)
    p = rounds.add_parser("diff", help="Compare two integrity-verified discussion rounds")
    p.add_argument("old", help="Earlier round ID, for example RD-001")
    p.add_argument("new", help="Later round ID, for example RD-002")
    p.set_defaults(func=requirement_discussion.cmd_req_round_diff)

    discussion = sub.add_parser(
        "discussion", help="Manage requirement questions and decisions"
    ).add_subparsers(dest="discussion_type", required=True)
    questions = discussion.add_parser("question", help="Manage linked requirement questions").add_subparsers(
        dest="action", required=True
    )
    p = questions.add_parser("add")
    p.add_argument("--text", required=True)
    p.add_argument("--req", action="append", required=True, help="Affected requirement ID (repeatable)")
    p.add_argument("--source", required=True, help="Source of the question, e.g. meeting or workshop")
    p.add_argument("--owner", required=True, help="Named person responsible for resolving the question")
    blocking = p.add_mutually_exclusive_group(required=True)
    blocking.add_argument("--blocking", dest="blocking", action="store_true")
    blocking.add_argument("--non-blocking", dest="blocking", action="store_false")
    p.add_argument("--default", help="Optional recommended answer; not an accepted assumption")
    p.set_defaults(func=requirement_discussion.cmd_discussion_question_add)
    p = questions.add_parser("answer")
    p.add_argument("id")
    p.add_argument("--answer", required=True)
    p.add_argument("--by", required=True, help="Named responder")
    p.set_defaults(func=requirement_discussion.cmd_discussion_question_answer)
    p = questions.add_parser("reopen")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named owner reopening the question")
    p.add_argument("--rationale", required=True)
    p.set_defaults(func=requirement_discussion.cmd_discussion_question_reopen)
    p = questions.add_parser("list")
    p.set_defaults(func=requirement_discussion.cmd_discussion_question_list)
    decisions = discussion.add_parser("decision", help="Manage linked requirement decisions").add_subparsers(
        dest="action", required=True
    )
    p = decisions.add_parser("add")
    p.add_argument("--outcome", required=True)
    p.add_argument("--rationale", required=True)
    p.add_argument("--by", required=True, help="Named decision maker")
    p.add_argument("--req", action="append", default=[], help="Affected requirement ID (repeatable)")
    p.add_argument("--question", action="append", default=[], help="Related question ID (repeatable)")
    p.set_defaults(func=requirement_discussion.cmd_discussion_decision_add)
    p = decisions.add_parser("update")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named decision maker recording the update")
    p.add_argument("--outcome")
    p.add_argument("--rationale")
    p.set_defaults(func=requirement_discussion.cmd_discussion_decision_update)
    p = decisions.add_parser("list")
    p.set_defaults(func=requirement_discussion.cmd_discussion_decision_list)

    milestone = sub.add_parser("milestone", help="Delivery milestone tracking").add_subparsers(
        dest="action", required=True
    )
    p = milestone.add_parser("add", help="Add a delivery milestone")
    p.add_argument("--id", required=True, help="Stable milestone ID, for example M6")
    p.add_argument("--title", required=True)
    p.add_argument("--due", help="Optional due date (YYYY-MM-DD)")
    p.set_defaults(func=task_tracking.cmd_milestone_add)
    p = milestone.add_parser("list", help="List milestones and task counts by status")
    p.set_defaults(func=task_tracking.cmd_milestone_list)

    task = sub.add_parser("task", help="Backlog and task tracking").add_subparsers(dest="action", required=True)
    p = task.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--type", choices=TASK_TYPES, default="feature")
    p.add_argument("--req", action="append", help="Requirement id (repeatable)")
    p.add_argument("--cr", action="append", help="Related change request ID (repeatable)")
    p.add_argument("--depends", action="append", help="Task id this depends on (repeatable)")
    p.add_argument("--milestone", help="Delivery milestone ID")
    p.add_argument("--estimate")
    p.add_argument("--ui", action=argparse.BooleanOptionalAction, help="Classify as UI or non-UI work")
    p.set_defaults(func=task_tracking.cmd_task_add)
    p = task.add_parser("update")
    p.add_argument("id")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.add_argument("--cr", action="append", help="Add a related change request ID (repeatable)")
    p.add_argument("--milestone", help="Assign the task to a delivery milestone")
    p.add_argument("--evidence", action="append", help="Verification evidence, e.g. test command + result")
    p.add_argument(
        "--autonomous", action="store_true",
        help="Complete without review only when the current G3 eligibility checks pass",
    )
    p.add_argument("--note")
    docs_outcome = p.add_mutually_exclusive_group()
    docs_outcome.add_argument("--docs-updated", action="append", metavar="PATH",
                              help="Updated repository-relative documentation file (repeatable)")
    docs_outcome.add_argument("--docs-not-needed", metavar="REASON",
                              help="Reason no documentation update is needed")
    p.add_argument("--ui", action=argparse.BooleanOptionalAction, help="Classify as UI or non-UI work")
    p.set_defaults(func=task_tracking.cmd_task_update)
    p = task.add_parser("impact", help="Record an owner assessment of a task and approved change request")
    p.add_argument("id")
    p.add_argument("--cr", required=True, help="Approved change request ID")
    p.add_argument("--decision", choices=TASK_IMPACT_DECISIONS, required=True)
    p.add_argument("--by", required=True, help="Named owner making the impact assessment")
    p.add_argument("--rationale", required=True, help="Reason for the assessment")
    p.set_defaults(func=task_tracking.cmd_task_impact)
    p = task.add_parser("list")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.set_defaults(func=task_tracking.cmd_task_list)
    p = task.add_parser("show", help="Show one task record as JSON (read-only)")
    p.add_argument("id")
    p.set_defaults(func=record_views.cmd_task_show)
    batch = task.add_parser("batch", help="Plan and authorize one-use task batches")
    batch_actions = batch.add_subparsers(dest="batch_action", required=True)
    p = batch_actions.add_parser("plan", help="Create a batch plan bound to the approved G3 scope")
    p.add_argument("--task", action="append", required=True, help="Approved task ID (repeatable)")
    p.add_argument(
        "--scope", action="append", required=True, metavar="TASK=PATH",
        help="Exact repository-relative file path for a selected task (repeatable per task)",
    )
    p.set_defaults(func=task_batches.cmd_task_batch_plan)
    p = batch_actions.add_parser("authorize", help="Authorize one batch after typed confirmation")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named owner authorizing this batch")
    p.set_defaults(func=task_batches.cmd_task_batch_authorize)
    p = batch_actions.add_parser("run", help="Start or advance one task in an authorized batch")
    p.add_argument("id")
    p.set_defaults(func=task_batches.cmd_task_batch_run)
    p = batch_actions.add_parser("status", help="Show batch progress and exact file scopes")
    p.add_argument("id", nargs="?")
    p.set_defaults(func=task_batches.cmd_task_batch_status)
    p = batch_actions.add_parser("stop", help="Stop an active batch and preserve outstanding work")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=task_batches.cmd_task_batch_stop)

    project = sub.add_parser(
        "project", help="Configure the optional GitHub Project v2 target"
    ).add_subparsers(dest="action", required=True)
    p = project.add_parser("set", help="Save the default GitHub Project target")
    p.add_argument("target", help="OWNER/NUMBER")
    p.set_defaults(func=github_project.cmd_project_set)
    p = project.add_parser("show", help="Show the saved GitHub Project target")
    p.set_defaults(func=github_project.cmd_project_show)
    p = project.add_parser("clear", help="Clear the saved GitHub Project target")
    p.set_defaults(func=github_project.cmd_project_clear)

    dep = sub.add_parser("deploy", help="Deployment approvals").add_subparsers(dest="action", required=True)
    p = dep.add_parser("request")
    p.add_argument("--env", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--plan", required=True, help="Deployment plan document")
    qa.add_qa_readiness_scope(p)
    p.add_argument("--skip-qa", action="store_true", help="Skip advisory QA for this request; cannot skip strict checks")
    p.add_argument("--qa-by", help="Name of the person recording the advisory QA skip")
    p.set_defaults(func=deployment_records.cmd_deploy_request)
    p = dep.add_parser("approve", help="Human only; interactive confirmation required")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p.add_argument("--github-run", type=int, metavar="RUN_ID",
                   help="Workflow run whose GitHub environment approval is the evidence (mode on only)")
    p.set_defaults(func=deployment_records.cmd_deploy_approve)
    p = dep.add_parser("supersede", help="Retire an unused approval; human confirmation required")
    p.add_argument("id")
    p.add_argument("--replacement", required=True, help="Later successful deployment ID")
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=deployment_records.cmd_deploy_supersede)
    p = dep.add_parser("check", help="Exit 0 only if the deployment is approved")
    p.add_argument("id")
    p.set_defaults(func=deployment_records.cmd_deploy_check)
    p = dep.add_parser("record")
    p.add_argument("id")
    p.add_argument("--result", choices=DEPLOY_RESULTS, required=True)
    p.add_argument("--evidence", required=True)
    p.set_defaults(func=deployment_records.cmd_deploy_record)
    p = dep.add_parser("list")
    p.set_defaults(func=deployment_records.cmd_deploy_list)

    issues = sub.add_parser("issues", help="Mirror SDLC work to GitHub (needs gh)").add_subparsers(
        dest="action", required=True
    )
    p = issues.add_parser(
        "import", help="Preview or import an explicitly selected GitHub issue"
    )
    p.add_argument("--repo", required=True, help="OWNER/REPO")
    p.add_argument("--number", required=True, type=int, help="GitHub issue number")
    p.add_argument("--apply", action="store_true", help="Create a local task after confirming its mapping")
    p.add_argument("--type", choices=TASK_TYPES, help="Owner-selected local task type")
    p.add_argument("--req", action="append", help="Owner-selected requirement link (repeatable)")
    p.add_argument("--ui", action=argparse.BooleanOptionalAction, help="Classify as UI or non-UI work")
    p.set_defaults(func=issue_projection.cmd_issues_import)

    p = issues.add_parser(
        "sync", help="Reconcile GitHub issues, labels and milestones from the tracker"
    )
    p.add_argument("--repo", help="OWNER/REPO (default: the current git remote)")
    p.add_argument(
        "--project", help="GitHub Project OWNER/NUMBER (overrides the saved project target)"
    )
    p.add_argument("--dry-run", action="store_true", help="Show what would change without touching GitHub")
    p.add_argument("--checkpoint", default="manual", help="Sync checkpoint label recorded with pending outcomes")
    p.add_argument("--skip-qa", action="store_true", help="Leave QA defect details untouched for this run")
    p.add_argument("--grant", dest="grant_id", metavar="AG-ID", help="Apply a fresh in-scope plan under this GitHub sync grant")
    p.set_defaults(func=github_sync.cmd_issues_sync)
    pending = issues.add_parser(
        "pending", help="Record and inspect unresolved GitHub sync actions"
    ).add_subparsers(dest="pending_action", required=True)
    p = pending.add_parser(
        "record", help="Record a declined or unapplied dry-run preview without applying it"
    )
    p.add_argument("--repo", required=True, help="OWNER/REPO")
    p.add_argument("--project", default="", help="GitHub Project OWNER/NUMBER, if applicable")
    p.add_argument("--checkpoint", required=True, help="Batch, G4, deployment, or other checkpoint")
    p.add_argument("--decision", choices=("declined", "unapplied"), required=True)
    p.add_argument("--preview-sha256", required=True)
    p.add_argument("--records-sha256", required=True)
    p.add_argument("--action-id", action="append", required=True, help="Pending action ID from the dry-run")
    p.set_defaults(func=sync_state.cmd_issues_pending_record)
    p = pending.add_parser("list", help="List pending and resolved sync outcomes")
    p.add_argument("--status", choices=("pending", "resolved"))
    p.set_defaults(func=sync_state.cmd_issues_pending_list)
    p = pending.add_parser(
        "verify",
        help="Read-only verify pending sync postconditions and resolve only confirmed actions",
    )
    p.set_defaults(func=sync_state.cmd_issues_pending_verify)

    state = sub.add_parser("state", help="Manage local tracker state").add_subparsers(
        dest="action", required=True
    )
    p = state.add_parser(
        "reconcile", help="Preview or apply a conflict-safe tracker merge"
    )
    p.add_argument(
        "--apply",
        action="store_true",
        help="Write the validated conflict-free result to the worktree without staging it",
    )
    p.set_defaults(func=reconcile.cmd_state_reconcile)

    p = sub.add_parser("handover", help="Plan a local product handover")
    handover_sub = p.add_subparsers(dest="action", required=True)
    p = handover_sub.add_parser("plan", help="Preview a committed snapshot without exporting")
    p.add_argument("--out", required=True, help="New plan file outside the source repository")
    p.add_argument("--destination", required=True, help="New export directory outside the source repository")
    p.add_argument("--include", action="append", default=[], help="Explicit include path or glob (repeatable)")
    p.add_argument("--exclude", action="append", default=[], help="Explicit exclude path or glob (repeatable)")
    p.add_argument("--review-reference", action="append", default=[],
                   help="Owner-reviewed uncertain dependency ID from a prior preview (repeatable)")
    p.set_defaults(func=security_handover.cmd_handover_plan)
    p = handover_sub.add_parser("export", help="Confirm and write a reviewed product snapshot")
    p.add_argument("--plan", required=True, help="Reviewed external plan file")
    p.set_defaults(func=security_handover.cmd_handover_export)
    p = handover_sub.add_parser("verify", help="Verify an exported product against its plan")
    p.add_argument("--plan", required=True, help="Reviewed external plan file")
    p.add_argument("--report", required=True, help="New report file outside the source and export")
    p.set_defaults(func=security_handover.cmd_handover_verify)

    p = sub.add_parser("trace", help="Requirement -> task -> test traceability matrix")
    p.add_argument("--out", help="Write markdown to this path (relative to project root)")
    p.add_argument("--skip-qa", action="store_true", help="Omit optional QA design coverage for this report")
    p.set_defaults(func=reports.cmd_trace)

    verify = sub.add_parser("verify", help="Manage product verification commands").add_subparsers(
        dest="action", required=True
    )
    p = verify.add_parser("add", help="Register a command without executing it")
    p.add_argument("name")
    p.add_argument("--kind", choices=("build", "test", "lint"), required=True)
    p.add_argument("--argv", nargs=2, metavar=("PLATFORM", "JSON"), action="append", required=True)
    p.add_argument("--cwd", default=".")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--env", action="append", default=[], metavar="NAME")
    effects = p.add_mutually_exclusive_group()
    effects.add_argument("--effect", choices=VERIFICATION_EFFECTS, action="append")
    effects.add_argument("--no-effects", action="store_true", help="Declare no known side effects")
    p.set_defaults(func=verification_runner.cmd_verification_registry)
    verify.add_parser("list").set_defaults(func=verification_runner.cmd_verification_registry)
    p = verify.add_parser(
        "fingerprint", help="Fingerprint a configured command and its trusted inputs for isolated reuse"
    )
    p.add_argument("name")
    p.set_defaults(func=verification_runner.cmd_verification_registry)
    p = verify.add_parser("remove")
    p.add_argument("name")
    p.set_defaults(func=verification_runner.cmd_verification_registry)
    p = verify.add_parser("run", help="Run a configured command with per-run authorization or a valid isolated grant")
    p.add_argument("name")
    p.add_argument("--grant", dest="grant_id", metavar="AG-ID")
    p.add_argument("--session", help="Work-session ID bound to the verification grant")
    p.add_argument("--task", help="Link this result to an in-progress task and active batch")
    p.add_argument(
        "--stage", choices=("focused", "release"), default="focused",
        help="Keep implementation checks focused or bind a release regression to the current candidate",
    )
    p.set_defaults(func=verification_runner.cmd_verification_run)

    autonomy = sub.add_parser("autonomy", help="Manage owner-controlled profiles and scoped grants")
    autonomy_sub = autonomy.add_subparsers(dest="action", required=True)
    autonomy_sub.add_parser("status", help="Show the profile and recorded grants").set_defaults(func=autonomy_policy.cmd_autonomy)
    p = autonomy_sub.add_parser("set-profile")
    p.add_argument("profile", choices=AUTONOMY_PROFILES)
    p.add_argument("--by", required=True)
    p.set_defaults(func=autonomy_policy.cmd_autonomy)
    p = autonomy_sub.add_parser("grant-sync")
    p.add_argument("--repository", required=True, metavar="OWNER/REPO")
    p.add_argument("--project", required=True, metavar="OWNER/NUMBER")
    p.add_argument("--authorization-fingerprint", help="Must match the active GitHub identity and scopes; omit to capture them")
    p.add_argument("--create-issues", action="store_true")
    p.add_argument("--field", action="append", default=[], metavar="ISSUE_OR_PROJECT:FIELD")
    p.add_argument("--by", required=True)
    p.set_defaults(func=autonomy_policy.cmd_autonomy)
    p = autonomy_sub.add_parser("grant-verify")
    p.add_argument("--command-fingerprint", required=True)
    p.add_argument("--input-fingerprint", required=True)
    p.add_argument("--session", required=True, help="Non-secret work-session identifier")
    p.add_argument("--expires-at", required=True, help="UTC cutoff; does not extend the work session")
    p.add_argument("--by", required=True)
    p.set_defaults(func=autonomy_policy.cmd_autonomy)
    p = autonomy_sub.add_parser("revoke")
    p.add_argument("grant_id")
    p.add_argument("--reason", required=True)
    p.add_argument("--by", required=True)
    p.set_defaults(func=autonomy_policy.cmd_autonomy)

    evidence = sub.add_parser("evidence", help="Manage external CI/CD evidence references").add_subparsers(
        dest="action", required=True
    )
    p = evidence.add_parser("add", help="Record an external evidence reference without fetching it")
    p.add_argument("--kind", required=True, help="Evidence kind, e.g. build, test or deployment")
    p.add_argument("--source", required=True, help="Provider or source label")
    p.add_argument("--url", required=True, help="HTTPS link without embedded credentials")
    p.add_argument("--source-revision", required=True, help="Exact source revision associated with the evidence")
    p.add_argument("--provenance-status", choices=("observed", "unverified"), required=True)
    p.add_argument("--recorded-by", required=True, help="Person recording or observing the source evidence")
    p.add_argument("--run-id", help="Optional provider run identifier")
    p.add_argument("--source-result", dest="source_reported_result", help="Optional source-reported result")
    p.add_argument("--cr", action="append", default=[], help="Related change request ID (repeatable)")
    p.add_argument("--task", action="append", default=[], help="Related task ID (repeatable)")
    p.add_argument("--deployment", action="append", default=[], help="Related deployment ID (repeatable)")
    p.set_defaults(func=verification_runner.cmd_external_evidence)
    evidence.add_parser("list", help="List recorded external evidence references").set_defaults(
        func=verification_runner.cmd_external_evidence
    )

    p = sub.add_parser("validate", help="Check state consistency; exit 1 on errors")
    p.set_defaults(func=tracker_validation.cmd_validate)

    speckit_commands = sub.add_parser(
        "speckit", help=f"Import or export Spec Kit v{speckit.SPECKIT_VERSION} feature folders"
    ).add_subparsers(dest="action", required=True)
    p = speckit_commands.add_parser(
        "import", help="Preview (default) or, with --apply, import a feature folder as proposed items"
    )
    p.add_argument("--from", dest="source", required=True, help="Repository-relative feature folder")
    p.add_argument("--apply", action="store_true", help="Write the previewed items after typed confirmation")
    p.add_argument("--by", help="Named owner confirming --apply; also owns created questions")
    p.add_argument("--cr", help="Approved change request covering the new requirement IDs (after first G1)")
    p.set_defaults(func=speckit.cmd_speckit_import)
    p = speckit_commands.add_parser(
        "export", help="Write an approved baseline and the approved G3 plan to a new Spec Kit folder"
    )
    p.add_argument("--baseline", required=True, help="Approved requirement baseline ID, e.g. BL-3")
    p.add_argument("--out", required=True, help="New destination folder (must not exist)")
    p.set_defaults(func=speckit.cmd_speckit_export)

    security = sub.add_parser("security", help="Security policy and human risk decisions")
    security_sub = security.add_subparsers(dest="security_command", required=True)
    decision = security_sub.add_parser("decision", help="Record a human security decision")
    decision_sub = decision.add_subparsers(dest="decision_command", required=True)
    p = decision_sub.add_parser("record", help="Accept a specific High/Critical finding")
    p.add_argument("--profile", required=True, help="Enforcement profile YAML path")
    p.add_argument("--report", required=True, help="SARIF report containing the finding")
    p.add_argument("--finding", required=True, help="Normalized finding fingerprint")
    p.add_argument("--owner", required=True)
    p.add_argument("--rationale", required=True)
    p.add_argument("--mitigation", required=True)
    p.add_argument("--expires", required=True, help="Expiry date (YYYY-MM-DD)")
    p.add_argument("--by", required=True, help="Human approver")
    p.set_defaults(func=security_handover.cmd_security_decision_record)
    p = decision_sub.add_parser(
        "acknowledge-incomplete",
        help="Acknowledge an incomplete scan for one exact report",
    )
    p.add_argument("--profile", required=True, help="Enforcement profile YAML path")
    p.add_argument("--report", required=True, help="Incomplete SARIF report")
    p.add_argument("--owner", required=True)
    p.add_argument("--rationale", required=True)
    p.add_argument("--by", required=True, help="Human approver")
    p.set_defaults(func=security_handover.cmd_security_decision_acknowledge_incomplete)

    policy = security_sub.add_parser("policy", help="Evaluate configured security policy")
    policy_sub = policy.add_subparsers(dest="policy_command", required=True)
    p = policy_sub.add_parser("check", help="Check a SARIF report against the profile")
    p.add_argument("--profile", required=True, help="Security profile YAML path")
    p.add_argument("--report", required=True, help="SARIF report path")
    p.set_defaults(func=security_handover.cmd_security_policy_check)
    return parser


def _tolerate_unencodable_output() -> None:
    # Legacy consoles (for example Windows cp1252) cannot encode all tracker text; replace
    # such characters instead of crashing after state may already have been written.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="replace")


def main(argv: list[str] | None = None) -> int:
    _tolerate_unencodable_output()
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SdlcError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
