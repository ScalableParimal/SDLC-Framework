#!/usr/bin/env python3
"""sdlc - persistent lifecycle state for the Agentic SDLC framework.

Tracks phase, human approval gates, requirements, tasks, deployments and an
audit history under `.sdlc/`. Standard library only.

    python sdlc/tools/sdlc.py --help
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

if __name__ == "__main__":
    # Running the CLI must not leave bytecode caches in the user's repository.
    sys.dont_write_bytecode = True
_TOOLS = str(Path(__file__).resolve().parent)
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

# Re-exports keep `import sdlc` working for tests and existing callers (ADR-029).
from sdlc_cli.apicm_cli import (
    active_apicm_requirement_records, active_apicm_requirements, apicm_lifecycle_summary,
    cmd_apicm_configure, cmd_apicm_context, cmd_apicm_discover, cmd_apicm_impact,
    cmd_apicm_proposal, cmd_apicm_refresh, cmd_apicm_report, cmd_apicm_validate,
    format_apicm_lifecycle_summary,
)
from sdlc_cli.autonomy_policy import (
    approved_autonomy_policy, assert_autonomy_g3_binding, autonomy_digest,
    autonomy_eligibility_path, autonomy_event_digest, autonomy_g3_binding,
    autonomy_grant_status, autonomy_scope, autonomy_utc, cmd_autonomy, load_autonomy,
    log_autonomy_decision, replay_autonomy_decisions, validate_autonomy_eligibility,
    validate_autonomy_g3_audit, validate_autonomy_state,
)
from sdlc_cli.baseline_records import (
    approved_baseline_change_requests, approved_edition_content, approved_edition_drift_warning,
    approved_edition_path, baseline_datetime, baseline_diff_markdown, baseline_events,
    baseline_number, baseline_requirements, baseline_revision_history,
    business_baseline_diff_markdown, cmd_baseline_diff, cmd_baseline_edition, cmd_baseline_list,
    cmd_baseline_show, latest_baseline_id, load_baseline, markdown_json_value,
    markdown_table_cell, read_baseline, snapshot_baseline,
)
from sdlc_cli.change_control import (
    assess_change_gates, clarification_confirmation_phrase, clarification_document,
    cmd_clarification_add, cmd_clarification_list, cmd_cr_add, cmd_cr_classify, cmd_cr_decide,
    cmd_cr_disposition, cmd_cr_impact, cmd_cr_import, cmd_cr_list, cmd_cr_triage,
    repository_impact_candidates, reuse_gate_evidence,
)
from sdlc_cli.cli import build_parser, main
from sdlc_cli.core import (
    APPROVED_EDITION_DIR, AUTONOMY_ELIGIBILITY_FILENAME, AUTONOMY_ELIGIBILITY_POLICY_VERSION,
    AUTONOMY_ELIGIBLE_TASK_TYPES, AUTONOMY_FILENAME, AUTONOMY_POLICY_VERSION, AUTONOMY_PROFILES,
    AUTONOMY_PROHIBITED_PATH_PARTS, BASELINE_DIR, BATCH_STATUSES, BATCHES_FILENAME,
    BATCHES_VERSION, CLARIFICATION_ARTIFACT, CLARIFICATION_FILENAME, CODE_TASK_TYPES,
    CR_ARTIFACT, CR_DOCS_DIR, CR_FILENAME, DEFAULT_DOCS_ROOT, DEFAULT_REQUIREMENTS_ROOT,
    DEPLOY_RESULTS, DISCUSSION_ARTIFACT, DISCUSSION_FILENAME, DOC_DIRS,
    EXTERNAL_EVIDENCE_FILENAME, GATE_ORDER, GATES, GITHUB_PROJECT_REF, IMPACT_IGNORED_DIRS,
    IMPACT_SOURCE_SUFFIXES, PENDING_SYNC_FILENAME, PENDING_SYNC_VERSION, PHASE_GATE, PHASES,
    PROJECT_FIELD_OPTIONS, PROJECT_FIELDS, QA_CASE_LEVELS, QA_CASE_PRIORITIES, QA_CASE_TYPES,
    QA_COMMAND_RESULTS, QA_CRITERION_ID, QA_DATA_KINDS, QA_DEFECT_PRIORITIES,
    QA_DEFECT_SEVERITIES, QA_DEFECT_STATUSES, QA_DEFECT_TRANSITIONS, QA_FILENAME,
    QA_ISSUE_BLOCK, QA_LOCK_FILENAME, QA_MANUAL_RESULTS, QA_OBSERVABLE_OUTCOME, QA_PLAN_FIELDS,
    QA_PROJECT_FIELD_OPTIONS, QA_READINESS_BOUNDARIES, QA_READINESS_CHECKS, QA_REGRESSION_TIERS,
    QA_RELEASE_PHASES, QA_RETEST_STATUSES, QA_ROOT_CAUSES, QA_SCENARIO_HINTS, QA_SCOPE_LABEL,
    QA_SESSION_PREFIX, QA_SESSION_RESULTS, QA_VERSION, RECONCILE_HISTORY_PATH,
    RECONCILE_STATE_FILES, REQ_ENDORSEMENT_DECISIONS, REQ_MATURITIES, REQ_PRIORITIES,
    REQ_STATUSES, REQ_TYPES, REQ_VERIFICATION_METHODS, REQUIREMENTS_ARTIFACT,
    REQUIREMENTS_HISTORY_REPORT, SAMPLE_DOCUMENTS, SAMPLE_PHASES, SdlcError, SRS_ARTIFACT,
    STATE_DIR, TASK_IMPACT_DECISIONS, TASK_SCOPE_FIELDS, TASK_STATUSES, TASK_TYPES,
    VAGUE_REQ_TERMS, VERIFICATION_EFFECTS, VERIFICATION_FILENAME,
    VERIFICATION_GRANT_POLICY_VERSION, VERIFICATION_INPUT_MAX_BYTES,
    VERIFICATION_INPUT_MAX_FILES, VERIFICATION_PLATFORMS,
)
from sdlc_cli.deployment_records import (
    check_supersession_evidence, cmd_deploy_approve, cmd_deploy_check, cmd_deploy_list,
    cmd_deploy_record, cmd_deploy_request, cmd_deploy_supersede, deployment_event,
    deployment_status_label, supersession_candidates,
)
from sdlc_cli.documentation import (
    cmd_docs_configure, cmd_docs_status, documentation_enabled, documentation_outcome_message,
    documentation_update_path, has_documentation_outcome, missing_documentation_outcomes,
    task_requires_documentation,
)
from sdlc_cli.gates import (
    approved_register_for_neutral_cr, artifact_bytes, artifact_digest,
    baseline_change_request_issues, capture_existing_code_commit, changes_for_baseline,
    cmd_gate_approve, cmd_gate_check, cmd_gate_evidence, cmd_gate_reject, cmd_gate_request,
    gate_evidence_artifacts, gate_evidence_markdown, gate_evidence_open_questions,
    gate_evidence_pending_sync, gate_evidence_tracker_snapshot, gate_evidence_verification,
    gate_evidence_verification_status, neutral_classification, require_g1_scope_controls,
    require_no_cr_revisions, require_unchanged_cr_scope, require_ux_for_g3, verify_cr_document,
    verify_gate_artifacts,
)
from sdlc_cli.github_project import (
    analyze_project_fields, apply_project_field_operations, cmd_project_clear, cmd_project_set,
    cmd_project_show, github_authorization_fingerprint, github_graphql, load_github_project,
    load_github_project_items, parse_github_project_ref, project_field_type,
    project_item_field_values, PROJECT_ITEMS_QUERY, project_option_id, PROJECT_QUERY,
    require_github_project_scope, sync_github_project,
)
from sdlc_cli.github_sync import (
    capture_github_sync_plan, cmd_issues_sync, cmd_issues_sync_with_grant,
    run_sync_checkpoint_preview,
)
from sdlc_cli.issue_projection import (
    cmd_issues_import, GITHUB_ISSUE_IDENTITY, github_issue_identity, issue_body,
    ISSUE_CLOSED_STATUSES, ISSUE_LABEL, issue_marker, issue_parent_map, issue_priority_label,
    issue_rollup_status, issue_title, issue_type_label, ISSUE_TYPES, milestone_issue_body,
    milestone_rollup_tasks, project_defect_issue_body, project_defect_values,
    project_task_status, qa_defects_by_bug_task, requirement_issue_body,
    requirement_rollup_tasks, resolve_sync_repository,
)
from sdlc_cli.lifecycle import (
    cmd_init, cmd_phase, cmd_sample_create, cmd_status, create_sample_project,
    gate_has_synthetic_decision, next_step, validate_sample_target,
)
from sdlc_cli.qa import (
    add_qa_readiness_scope, cmd_qa_case_add, cmd_qa_case_list, cmd_qa_configure,
    cmd_qa_coverage, cmd_qa_defect_add, cmd_qa_defect_list, cmd_qa_defect_update,
    cmd_qa_defect_verify, cmd_qa_deferral, cmd_qa_metrics, cmd_qa_plan_list, cmd_qa_plan_save,
    cmd_qa_quarantine, cmd_qa_readiness, cmd_qa_regression_list, cmd_qa_regression_plan,
    cmd_qa_review, cmd_qa_run_execute, cmd_qa_run_list, cmd_qa_run_record, cmd_qa_session_list,
    cmd_qa_session_plan, cmd_qa_session_record, cmd_qa_skip, cmd_qa_status, cmd_qa_strict,
    load_qa, print_qa_testability_review, qa_active_criterion_ids, qa_actor_key, qa_append_run,
    qa_cases, qa_coverage_markdown, qa_criteria, qa_defect_metadata, qa_defect_transition,
    qa_defects, qa_deferrals, qa_execution_progress, qa_integration_label, qa_metrics_at,
    qa_metrics_day, qa_must_readiness, qa_nonblank, qa_percentage, qa_plans, qa_quarantines,
    qa_readiness_check, qa_readiness_scope, qa_readiness_summary, qa_record_skip,
    qa_register_criteria, qa_regression_plans, qa_regression_suite_runs, qa_request_checks,
    qa_requirement_criteria, qa_run_scope, qa_runs, qa_scope_label, qa_scoped_requirements,
    qa_sessions, qa_short_text, qa_strict_checks, qa_unavailable_request_settings,
    qa_validate_run_cases, qa_write_lock, read_qa_state, save_qa,
)
from sdlc_cli.reconcile import (
    _reconcile_merge_history, _reconcile_merge_json, _reconcile_merge_records,
    cmd_state_reconcile,
)
from sdlc_cli.reports import (
    cmd_cr_timing, cmd_trace, cycle_time_datetime, cycle_time_duration_interval,
    cycle_time_interval, cycle_time_intervals_markdown, cycle_time_overlaps,
    cycle_time_report_data, cycle_time_report_markdown, trace_markdown,
)
from sdlc_cli.requirement_discussion import (
    cmd_discussion_decision_add, cmd_discussion_decision_list, cmd_discussion_decision_update,
    cmd_discussion_question_add, cmd_discussion_question_answer, cmd_discussion_question_list,
    cmd_discussion_question_reopen, cmd_req_round_capture, cmd_req_round_diff,
    discussion_records, discussion_round_diff_markdown, discussion_round_issues,
    discussion_round_root, load_discussion_round, refuse_symlink_components, round_linked_ids,
    round_manifest_ids, round_requirement_map, round_source_bytes, unique_linked_ids,
)
from sdlc_cli.requirement_register import (
    authorize_requirement_edit, baseline_cr_requirements, cmd_req_add, cmd_req_endorse,
    cmd_req_history, cmd_req_list, cmd_req_maturity, cmd_req_owner, cmd_req_report,
    cmd_req_update, effective_requirement_maturity, normalized_requirement_area,
    record_requirement_control_change, record_requirement_revision, report_requirement_groups,
    require_requirements_approval, requirement_endorsements, requirement_owners,
    requirements_history_markdown, retained_g1_baseline,
)
from sdlc_cli.seams import confirm_human, now, run_gh
from sdlc_cli.security_handover import (
    cmd_handover_export, cmd_handover_plan, cmd_handover_verify,
    cmd_security_decision_acknowledge_incomplete, cmd_security_decision_record,
    cmd_security_policy_check,
)
from sdlc_cli.state_store import (
    find_root, next_id, open_store, path_is_within, Store, validate_repo_relative_path,
)
from sdlc_cli.sync_state import (
    cmd_issues_pending_list, cmd_issues_pending_record, cmd_issues_pending_verify,
    evaluate_github_sync_grant, load_pending_sync_state, mark_sync_actions_applied,
    normalize_sync_action, pending_sync_fingerprint, pending_sync_verification_fingerprint,
    record_pending_sync, save_pending_sync_state, sync_action_ids, sync_action_outcome,
    valid_sync_action_outcome, valid_sync_postcondition, validate_github_sync_grant,
    verify_pending_sync_postcondition,
)
from sdlc_cli.task_batches import (
    assert_current_batch_plan, batch_scope_drift, batch_status_report, batch_task_paths,
    batch_worktree_snapshot, cmd_task_batch_authorize, cmd_task_batch_plan, cmd_task_batch_run,
    cmd_task_batch_status, cmd_task_batch_stop, current_batch_plan, load_batch_state,
    save_batch_state, stop_task_batch, task_scope_projection,
)
from sdlc_cli.task_tracking import (
    autonomy_changed_paths, autonomy_task_completion, autonomy_task_start_snapshot,
    cmd_milestone_add, cmd_milestone_list, cmd_task_add, cmd_task_impact, cmd_task_list,
    cmd_task_update, latest_task_impact,
)
from sdlc_cli.tracker_validation import (
    accepted_adr_sources, audit_issues, clarification_state_issues, cmd_validate,
    cr_audit_issues, discussion_state_issues, file_change_time, find_issues,
    has_verification_tier_section, instruction_freshness_warnings, missing_change_records,
    product_instruction_warnings, proposal_warnings, srs_header_warnings,
    supersession_audit_issues, validation_snapshot, verification_tier_warnings,
)
from sdlc_cli.ux_workflow import (
    cmd_ux_check, cmd_ux_configure, cmd_ux_reference_add, cmd_ux_reference_list,
    load_ux_reference_registry, print_ux_check, report_ux_check, ux_classification_warning,
    UX_LEVELS, UX_REFERENCE_FIDELITIES, UX_REFERENCE_TYPES, UX_REQUIRED_ARTIFACTS, ux_surfaces,
    ux_ui_requirement_ids, ux_unclassified_tasks,
)
from sdlc_cli.verification_runner import (
    authorize_verification_command, cmd_external_evidence, cmd_verification_registry,
    cmd_verification_run, external_evidence_entry, external_evidence_registry_path,
    load_external_evidence, load_verification_commands, record_verification_result,
    run_named_verification, run_windows_sandbox, select_verification_command,
    verification_candidate_binding, verification_candidate_revision,
    verification_command_for_fingerprint, verification_cwd, verification_entry,
    verification_executable, verification_grant_reason, verification_input_fingerprint,
    verification_registry_path, verification_result_freshness, verification_tree_fingerprint,
    VerificationIsolationUnavailable, windows_sandbox_reason,
)


if __name__ == "__main__":
    sys.exit(main())
