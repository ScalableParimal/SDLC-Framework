# Test plan - Agentic SDLC Framework

## Scope and objectives

Verify the opt-in security workflow, scanner adapters and normalization, report and SBOM
generation, redaction, DAST boundaries, advisory policy, and honest coverage reporting. This
plan also verifies framework documentation currency and the CR-004 tracker-driven GitHub
management sync, including hierarchy, labels, milestones, Project v2 field reconciliation,
failure handling, idempotency, and dry-run purity. GitHub sync uses a simulated `gh` in automated
tests; it does not verify live GitHub API behavior. The plan does not certify the application or
verify live scanner behavior against an external target.

For CR-005/006, verify the notes-to-SRS and proposal workflows by inspection and temporary
installation. Exercise content-bound approvals, change control, and revision history through
CLI tests in isolated fixtures, then check the enhanced CLI against an untouched v1.1.0 project.
For this scope, every active must requirement needs evidence and traceability, and no open
High or Critical defect may remain. Local verification does not imply hosted CI; walkthrough
evidence is selected and recorded according to the approved verification tier for each change.

For CR-007, verify deployment-to-baseline links, deterministic requirement history reports,
snapshot-based approved SRS editions, status-free SRS headers, readable baseline diffs, historical
CR imports, and optional requirement areas through the framework regression and documentation
tests. The release review classifies its assistant-facing workflow changes as T2; see the test
report for the affected-step sample walkthrough. Review generated traceability and user-facing
documentation before G4. Local results do not imply hosted CI or require an automatic full-product
walkthrough.

For CR-008, REQ-036 and REQ-037 are verified with the focused tracker and documentation suites,
`validate`, and a T2 targeted walkthrough because assistant-facing workflows changed. The
walkthrough used isolated design, test, and review samples; it recorded a T2 tier in a sample
change request, stopped before its human decision, and stopped before G4 in the test/review
samples. No real approval was requested or recorded. This change does not alter human gate
approval semantics; fixture decisions remain isolated test data. Hosted governance CI has not
been run in this session and remains a publication prerequisite.

For CR-009, REQ-038 uses T2 because the lifecycle workflows and `AGENTS.md` changed. The local
suite, offline validation and sync-read-only checks are supplemented by implement and deploy
walkthroughs in isolated sample projects; the deploy walkthrough stops at the unapproved synthetic
G4 gate. See [test-report-CR-009.md](test-report-CR-009.md) for commands, results, and limits.
Hosted governance CI remains outstanding until it can run on the final reviewed commit.

For CR-010/011, REQ-039–REQ-043 use T3 because the changes add an optional lifecycle gate and
change when G3 requests and UI work can start. Required evidence includes the full automated
suite, offline UX checks, `validate`, hosted governance CI on the reviewed code commit, and an
intake-to-release walkthrough in an isolated synthetic project. The sample must exercise the
opt-in UX gate, its G2/G3 ordering, gate-off behavior, UI task classification, the selected
Anti-AI-Slop practices, responsive behavior, and owner-led accessibility review. Synthetic
confirmations in tests are never real approvals; the owner reviews the sample prototype and
reports the manual accessibility result separately.

For CR-012, REQ-044 and REQ-045 use T2. Run the framework suite and `validate`, then use
isolated synthetic projects to draft instructions after G2 and stop at the pending G3 request;
exercise verified-command evidence, missing/stale warnings, and `install.py --force` preservation
in a synthetic implementation fixture. Synthetic gate decisions are test data, never human
approvals. See [test-report-CR-012.md](test-report-CR-012.md). Hosted governance CI must pass on
the final reviewed commit; local results do not imply hosted CI.

For CR-013, REQ-046–REQ-048 require T3 because brownfield adoption changes the lifecycle entry
path and G1 artifact set. Run the full suite and `validate`, then exercise a synthetic Stockroom
repository from adoption through release in an isolated test harness. The fixture verifies the
existing-code SHA and source preservation; its simulated gate confirmations are test data, not
human approvals. The real pilot is dry-run only; full adoption is confined to the previously
validated disposable clone. Hosted governance CI must pass on the final reviewed commit and is
not implied by local results. See [test-report-CR-013.md](test-report-CR-013.md).

## Test levels

| Level | Tools | Owner | Runs in |
|---|---|---|---|
| Unit | Python `unittest`; pinned `jsonschema` for format validation | Implementer | Local and governance CI |
| Integration | `unittest` with fake adapters/command runner; vendored SARIF and CycloneDX schemas | Implementer | Local and governance CI |
| End-to-end / acceptance | Synthetic scanner fixtures through the CI runner, normalizers, policy, reports, and SBOM generation | Implementer | Local and governance CI |
| Non-functional (performance, security, accessibility) | Redaction, opt-in, advisory-policy, and DAST-boundary tests; no performance or accessibility benchmark | Implementer | Local and governance CI |

## Environments and test data

- Local verification environments: Windows, Python 3.14.7 and Python 3.12.10.
- Governance CI is configured for Python 3.12.
- Test dependencies: `python -m pip install -r security/requirements.txt -r security/test-requirements.txt`.
- Run the suite with `python -m unittest discover -s sdlc/tools -v`.
- Synthetic inputs are in `security/fixtures/scanner-outputs.json` and contain the
  `SENSITIVE-CANARY` marker to check redaction.
- README drift tests inspect the repository prompt files and use a temporary README to verify
  that a missing command is reported by name.
- Tests use temporary directories and fake command runners. No scanner binaries, production
  data, or external DAST targets are used by the automated suite.

## Entry / exit criteria

Entry criteria:

- G3 is approved and the implementation tasks for this capability are complete.
- Test dependencies are available in the local or CI environment.

Exit criteria (confirmed by the product owner on 2026-12-03):

- All active must-requirement acceptance tests pass.
- 100% of active must requirements are covered in the traceability matrix.
- No open Critical or High defects are recorded in the SDLC tracker.
- README and changelog coverage for user-facing changes is checked as part of implementation
  and release review; the prompt-to-README command mapping is tested automatically.
- No separate numeric line/branch code-coverage gate applies to this initial release; no
  coverage instrumentation or threshold is configured.
- The test report lists all failures and skips and states the limits of fixture-based testing.

## Requirement - test mapping

| REQ | Test cases | Level | Automated? |
|---|---|---|---|
| REQ-001 | `test_req_001_loads_configured_stacks_and_scanners`; `test_req_001_runner_requires_opt_in_and_profile_enablement`; `test_req_001_req_009_req_010_fixture_run_is_advisory_and_redacted` | Unit, integration, end-to-end | Yes |
| REQ-002 | `test_req_002_*` in `test_security_adapters.py`, `test_security_trivy.py`, and `test_security_schemas.py` | Unit, integration | Yes |
| REQ-003 | `test_req_003_*` in `test_security_adapters.py` and `test_security_sast.py` | Unit | Yes |
| REQ-004 | `test_req_004_*` in `test_security_profile.py`, `test_security_dast.py`, and `test_security_ci.py` | Unit, integration | Yes |
| REQ-005 | `test_req_005_*` in `test_security_findings.py`, `test_security_reporting.py`, `test_security_schemas.py`, and `test_security_ci.py` | Unit, integration | Yes |
| REQ-006 | `test_req_006_*` in `test_security_sast.py`, `test_security_trivy.py`, `test_security_gitleaks.py`, `test_security_findings.py`, and `test_security_reporting.py` | Unit, integration | Yes |
| REQ-008 | `test_req_008_*` in `test_security_findings.py`, `test_security_gitleaks.py`, and `test_security_reporting.py`; fixture redaction in `test_security_ci.py` | Unit, integration, end-to-end | Yes |
| REQ-009 | Incomplete and coverage-gap tests in `test_security_findings.py` and `test_security_reporting.py`; end-to-end disclaimer and redaction test in `test_security_ci.py` | Unit, integration, end-to-end | Yes |
| REQ-010 | `test_req_010_*` in `test_security_profile.py`, `test_security_adapters.py`, `test_security_policy.py`, `test_security_ci.py`, and `test_sdlc.py` | Unit, integration | Yes |
| REQ-011 | Review README command table, security-scanning section, and changelog link against the requirement | Documentation review | Manual |
| REQ-012 | `test_req_012_every_prompt_has_readme_row`; `test_req_012_missing_row_is_reported_by_name` in `test_docs.py` | Unit | Yes |
| REQ-013 | Review implement, planning definition-of-done, and release-review workflow instructions against the requirement | Workflow review | Manual |
| REQ-014 | `test_req_014_milestones_track_task_assignments_and_status_counts`; `test_req_014_milestone_input_is_validated`; `test_req_014_validate_rejects_unknown_task_milestone`; backward-compatibility check in `test_req_014_existing_project_without_milestones_file_loads` | Unit | Yes |
| REQ-015 | `test_req_015_sync_creates_and_reconciles_milestone_requirement_and_task_issues`; `test_req_015_parent_status_rollup_and_reopen`; `test_req_015_sync_moves_feature_to_earliest_assigned_milestone`; migration/no-duplicate check in `test_sync_relinks_existing_issue_instead_of_duplicating` | Integration (simulated `gh`) | Yes |
| REQ-016 | `test_req_016_syncs_type_priority_labels_and_github_milestones`; `test_req_016_migrates_legacy_type_label_and_clears_stale_milestone` | Integration (simulated `gh`) | Yes |
| REQ-017 | Project target/scope tests and `test_req_017_syncs_project_items_and_fields_idempotently`; `test_req_017_parent_rollup_uses_tracker_assignments_and_requirement_links`; `test_req_017_parent_rollup_empty_and_cancelled_only_are_todo`; status precedence remains covered by `test_req_015_parent_status_rollup_and_reopen`; incompatible-field and missing-scope failure tests | Integration (simulated `gh`) | Yes; local tracker suite passed; hosted governance CI pending |
| REQ-018 | `test_req_018_project_read_failure_is_reported_without_mutation`; migration/dry-run purity and repeat-sync assertions in `test_sync_relinks_existing_issue_instead_of_duplicating` and `test_req_017_syncs_project_items_and_fields_idempotently`; review README and workflow guidance | Integration, documentation review | Yes |
| REQ-019 | Temporary install and inspection of the completeness checklist, SRS and question templates, and intake G1 artifact paths | Installation and workflow inspection | Partial |
| REQ-020 | `test_req_020_*` in `test_sdlc.py` | CLI integration | Yes |
| REQ-021 | `test_req_021_*` in `test_sdlc.py`; proposal template and workflow inspection | CLI integration and inspection | Partial |
| REQ-022 | `test_req_022_*` in `test_sdlc.py`; inspect planning preconditions | CLI integration and inspection | Partial |
| REQ-023 | `test_req_023_*` in `test_sdlc.py`; Git CRLF preservation smoke check | CLI integration and Git smoke check | Yes |
| REQ-024 | `test_req_024_*` and `test_req_022_req_024_*` in `test_sdlc.py`; inspect the CR workflow | CLI integration and inspection | Partial |
| REQ-025 | `test_req_024_req_025_post_baseline_edits_require_approved_cr_and_record_revisions` | CLI integration | Yes |
| REQ-026 | Tagged v1.1.0 fixture read-only validation; README and workflow inspection; `test_docs.py` and `test_install.py` | Migration, installation, and inspection | Partial |
| REQ-028 | `test_req_028_*`, `test_req_023_req_028_*`, and `test_req_024_req_028_*` in `test_sdlc.py` | CLI integration | Yes |
| REQ-029 | `test_req_029_deployment_records_latest_approved_baseline`; `test_req_029_deployment_warns_for_changes_pending_g1`; `test_req_029_legacy_deployment_without_baseline_is_warning_not_error` in `test_sdlc.py` | CLI integration | Yes |
| REQ-030 | `test_req_030_requirements_history_report_is_complete_deterministic_and_read_only`; `test_req_030_requirements_history_report_handles_project_without_baselines` in `test_sdlc.py` | CLI integration | Yes |
| REQ-031 | `test_req_031_approved_edition_uses_verified_snapshot_and_reports_drift` in `test_sdlc.py` | CLI integration | Yes |
| REQ-032 | `test_req_032_validate_warns_only_for_approval_status_in_srs_header` in `test_sdlc.py`; SRS template and workflow checks in `test_docs.py` | CLI integration and documentation | Yes |
| REQ-033 | `test_req_033_markdown_baseline_diff_includes_register_and_artifact_changes` in `test_sdlc.py` | CLI integration | Yes |
| REQ-034 | `test_req_034_*` in `test_sdlc.py` | CLI integration | Yes |
| REQ-035 | `test_req_035_areas_are_optional_cr_authorized_and_case_insensitive` in `test_sdlc.py`; SRS grouping check in `test_docs.py` | CLI integration and documentation | Yes |
| REQ-036 | `test_req_036_*` in `test_sdlc.py`; `VerificationTierGuidanceTests` in `test_docs.py`; T2 sample workflow walkthrough | CLI integration, documentation, walkthrough | Yes; walkthrough recorded separately |
| REQ-037 | `test_req_037_*` in `test_sdlc.py`: phase outputs, refusal cases, caller isolation, synthetic status/validation, and reproducibility | CLI integration | Yes |
| REQ-038 | `test_req_038_*` in `test_sdlc.py`: Project status, offline unsynced-item warnings, sync-use triggers, and removed-requirement handling; `RequiredProjectSyncGuidanceTests` in `test_docs.py`: lifecycle checkpoints, pending-sync guidance, and readiness counts; `test_req_015_sync_creates_and_reconciles_milestone_requirement_and_task_issues` also verifies mapping persistence and dry-run purity | CLI integration and documentation | Yes |
| REQ-039 | `test_req_039_043_lite_sample_continuous_flow_uses_selected_direction`; `test_req_039_sample_prototype_passes_local_ux_checks`; `test_req_039_starter_journey_links_work_without_a_server` | Integration, documentation, owner walkthrough | Yes; see CR-010/011 report |
| REQ-040 | `test_req_040_*` in `test_sdlc.py`: legacy compatibility, human-only enablement, audited configuration, G2/G3 ordering, and opt-in-only UI task blocking; `test_req_039_043_lite_sample_continuous_flow_uses_selected_direction` | CLI integration and end-to-end | Yes |
| REQ-041 | `test_req_041_*` in `test_sdlc.py`; `test_req_041_ux_check_accepts_fixture_root_without_tracker_state`; `test_req_039_sample_prototype_passes_local_ux_checks` | CLI integration and documentation | Yes; manual accessibility evidence is separate |
| REQ-042 | `test_req_039_043_lite_sample_continuous_flow_uses_selected_direction`; owner review of the sample brief, spec, prototype and validation checklist | End-to-end and owner walkthrough | Yes; see UX validation |
| REQ-043 | `test_req_043_ux_brief_offers_the_owner_the_approved_practice_set`; `test_req_039_043_lite_sample_continuous_flow_uses_selected_direction` | Documentation and end-to-end | Yes |
| REQ-044 | `test_req_044_*` in `test_install.py`; inspect post-G2 workflow and template; synthetic instruction-drafting walkthrough | Installation, documentation, walkthrough | Yes; hosted governance CI run 48260217677 passed on commit `a0ed04833ed5c6833425bad022b3b85dcee61acf` |
| REQ-045 | `test_req_045_*` in `test_sdlc.py`; `validate`; synthetic missing/stale warning walkthrough | CLI integration, walkthrough | Yes; hosted governance CI run 48260217677 passed on commit `a0ed04833ed5c6833425bad022b3b85dcee61acf` |
| REQ-046 | `test_req_046_*` in `test_sdlc.py` and `test_install.py`; `test_req_046_047_048_brownfield_t3_adopt_to_release` | CLI integration, installation, T3 walkthrough | Yes; test-harness decisions only |
| REQ-047 | `test_req_046_047_048_brownfield_t3_adopt_to_release`; inspect the current-state and adoption workflows | CLI integration, documentation, T3 walkthrough | Yes; test-harness decisions only |
| REQ-048 | `test_req_048_*` in `test_sdlc.py` and `test_install.py`; `test_req_046_047_048_brownfield_t3_adopt_to_release` | CLI integration, installation, T3 walkthrough | Yes; test-harness decisions only |
| REQ-049 | `test_req_049_assessment_*`; `test_req_049_req_050_gate_reuse_rejects_tampered_baseline_snapshot`; synthetic change-to-release test | CLI integration and T3 walkthrough | Yes; fixture decisions only |
| REQ-050 | `test_req_050_incremental_brownfield_baseline_requires_and_preserves_revised_srs`; existing post-G1 authorization/revision tests; synthetic change-to-release test | CLI integration and T3 walkthrough | Yes; fixture decisions only |
| REQ-051 | `test_req_051_authorization_is_exact_session_local_and_fresh_for_effects`; runner consent, evidence and timeout tests; synthetic change-to-release test | CLI integration and T3 walkthrough | Yes; fixture decisions only |
| REQ-052 | `test_req_052_registry_*`, runner platform/timeout tests and synthetic change-to-release test | CLI integration and T3 walkthrough | Yes; fixture decisions only |
| REQ-053 | `test_req_053_impact_reports_evidence_and_rejects_escaping_paths_read_only`; `Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough` | CLI integration and T2 walkthrough | Yes; explicit-path candidates are not owner-confirmed impact |
| REQ-054 | `test_req_054_*` in `test_sdlc.py`; `Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough` | CLI integration and T2 walkthrough | Yes; GitHub issue behavior uses a fake CLI, no live source issue is requested |
| REQ-055 | `StateReconcileUnitTest.test_req_055_*`; `StateReconcileWorktreeTest.test_req_055_real_worktrees_merge_independent_records_and_preserve_audit`; `Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough` | CLI integration and T2 walkthrough | Yes; two temporary Git worktrees and synthetic approval history |
| REQ-057 | `test_req_057_rebaseline_retains_effective_baseline_and_pauses_unknown_impact`; `test_req_022_req_024_apply_changes_before_baselining_and_resume_linked_work`; `test_req_057_req_062_neutral_cr_needs_g1_and_preserves_other_task_holds`; CR-018 and CR-025 synthetic walkthroughs | CLI integration and T3 walkthrough | Yes; fixture-only confirmations |
| REQ-058 | `test_req_058_061_new_requirement_defaults_and_legacy_maturity_are_read_only`; `test_req_058_059_g1_requires_agreement_or_deferral_and_exports_questions`; `test_req_058_061_maturity_requires_current_owner_endorsements`; `test_req_058_deferral_metadata_and_reactivation`; CR-018 synthetic walkthrough | CLI integration and T3 walkthrough | Yes |
| REQ-059 | `test_req_059_discussion_records_are_audited_and_legacy_load_is_read_only`; `test_req_059_discussion_rejects_bad_links_and_detects_state_audit_drift`; `test_req_058_059_g1_requires_agreement_or_deferral_and_exports_questions`; CR-018 synthetic walkthrough | CLI integration and T3 walkthrough | Yes |
| REQ-060 | `test_req_060_discussion_round_capture_and_diff_show_requirement_and_decision_changes`; `test_req_060_discussion_round_labels_are_unique_and_artifacts_are_verified`; CR-018 synthetic walkthrough | CLI integration and T3 walkthrough | Yes |
| REQ-061 | `test_req_058_061_material_requirement_edit_requires_new_owner_endorsement`; `test_req_058_061_maturity_requires_current_owner_endorsements`; `test_req_061_owner_changes_after_g1_require_an_approved_cr`; CR-018 synthetic walkthrough | CLI integration and T3 walkthrough | Yes |
| REQ-062 | `test_req_062_triage_dispositions_and_retriage_are_audited`; `test_req_062_audit_rejects_formal_decision_without_triage`; `test_req_062_legacy_proposed_change_requests_remain_readable_without_rewrite`; `test_req_057_req_062_neutral_evidence_validation_and_reports`; `test_req_057_req_062_legacy_baseline_without_classification_remains_valid`; CR-018 and CR-025 synthetic walkthroughs | CLI integration and T3 walkthrough | Yes; fixture-only confirmations |
| REQ-063 | `test_req_063_clarification_requires_human_review_and_preserves_approved_baseline`; `test_req_063_unapproved_change_request_cannot_be_clarified`; `test_req_063_clarification_legacy_load_and_reconcile_are_supported`; CR-018 synthetic walkthrough | CLI integration and T3 walkthrough | Yes; confirmations are test fixtures |
| REQ-064 | `test_req_064_business_baseline_diff_separates_clarification_addenda`; CR-018 synthetic walkthrough | CLI integration and T3 walkthrough | Yes; deterministic output is asserted |

## CR-014 test scope and existing-suite mapping (T3)

CR-014 covers REQ-049–REQ-052. T3 is required because the change affects gate reuse and
approval semantics. Automated tests use temporary tracker roots and synthetic product
fixtures; simulated approvals are test data, not real project decisions. The full T3
change-to-release test covers approved-change impact, G1 re-baselining, existing-suite
discovery, explicitly configured command execution, task evidence and the human G4 boundary.

### Test levels, environment, and data

- Unit and CLI integration: focused `test_sdlc.py` cases exercise impact assessment,
  requirement revision and baseline integrity, registry validation, consent, and runner
  outcomes in disposable tracker roots.
- End-to-end: `test_req_049_050_051_052_synthetic_change_to_release` drives a synthetic
  product through change approval, G1, test registration and execution, task evidence,
  G4 enforcement and validation.
- Non-functional: runner tests check shell-free execution, repository-contained working
  directories, timeouts, redacted result evidence, and refusal to launch Windows batch files.
  Accessibility and performance testing are not applicable to this CLI change.
- Environment: Windows; standard-library `unittest`; Python version is recorded in the
  test report. Fixtures are generated under temporary directories and contain no product
  or customer data.

| Suite and repository path | Mapped REQ IDs | Mapped task IDs | Covered cases / limits | Proposed command and platform |
|---|---|---|---|---|
| `sdlc/tools/test_sdlc.py` | REQ-049–REQ-052 | T-106–T-108, T-110–T-113, T-115 | Impact and snapshot integrity; incremental G1; registry validation; authorization; shell-free runner outcomes; synthetic T3 flow. No live product repository or deployment. | `python -m unittest discover -s sdlc/tools`; Windows |
| `sdlc/tools/test_docs.py` | REQ-049–REQ-052 | T-113–T-115 | Workflow, template, README and instruction guidance. | Included in full unittest discovery; Windows |

Unmapped requirements or tasks: none for CR-014. No real product command was configured or
run in the repository; the runner was exercised only with isolated test commands. The
synthetic product fixture has one test and is not evidence of compatibility with an external
adopted product.

## CR-014 entry and exit criteria

- Entry: approved G1 BL-007, G2, G3, and all implementation tasks complete.
- Exit: all four must requirements have passing mapped tests; the synthetic T3 walkthrough
  passes; no open Critical/High defects remain; `validate` exits 0; docs and changelog are
  current; and hosted governance CI passes on the reviewed commit.
- The existing owner-approved criteria apply: 100% of active must requirements mapped, no
  separate numeric code-coverage threshold, and all failures/skips/unrun evidence reported.
- Local fixture results do not replace hosted CI or human G4 approval.

## CR-015 test scope and existing-suite mapping (T2)

CR-015 covers REQ-053–REQ-055. T2 is required because the additive change, fix, implementation,
and test guidance changed without altering lifecycle approval semantics. Automated tests use
temporary projects and fake GitHub responses; the adopted Stockroom walkthrough uses synthetic
G1 data and two temporary worktrees. It stops before G3 and does not run configured product
commands or make live external writes.

| Suite and repository path | Mapped REQ IDs | Mapped task IDs | Covered cases / limits | Proposed command and platform |
|---|---|---|---|---|
| `sdlc/tools/test_sdlc.py` | REQ-053–REQ-055 | T-116–T-126 | Impact evidence and path boundaries; external-evidence provenance; issue import identity, preview and no-write behavior; reconciliation conflicts, history and audit preservation; adopted-product/two-worktree walkthrough. No live GitHub issue or product command. | `python sdlc/tools/test_sdlc.py`; Windows |
| `sdlc/tools/test_docs.py` | REQ-053–REQ-055 | T-124–T-126 | Prompt/document consistency; inspect the change, fix, implementation and test workflows, README, product instructions and changelog. | `python sdlc/tools/test_docs.py`; Windows |

Unmapped requirements or tasks: none for CR-015. The local walkthrough records external CI metadata
as unverified without fetching logs or artifacts. Hosted governance CI on the final reviewed
commit and a fresh human G4 decision remain outstanding; local results do not imply either.

## CR-016 test scope and existing-suite mapping (T2)

CR-016 clarifies REQ-055 after a focused regression reproduced loss of repeated identical audit
events. T2 is required because the fix changes brownfield tracker reconciliation and audit
preservation. BL-009 is the approved G1 baseline. T-127 and T-128 implement the isolated unit
case and real two-worktree CLI test; both focused reconciliation suites pass. T-130 final
verification passed the full tracker suite (128), documentation suite (14), and adopted-product
walkthrough (1); validation exited 0 with legacy D-001/D-002 warnings, traceability was generated,
and `git diff --check` was clean. Hosted governance CI remains a later G4 prerequisite.

| Suite and repository path | Mapped REQ IDs | Mapped task IDs | Covered cases / limits | Proposed command and platform |
|---|---|---|---|---|
| `sdlc/tools/test_sdlc.py` | REQ-055 | T-127, T-128, T-130 | Preserve repeated identical events within one tail and across two worktrees; retain the shared prefix once; keep conflict and approval-scope guards; validate preview/apply and no partial writes. No live GitHub issue or product command. | `python sdlc/tools/test_sdlc.py StateReconcileUnitTest.test_req_055_preserves_repeated_identical_audit_occurrences`, then `python sdlc/tools/test_sdlc.py`; Windows |
| `sdlc/tools/test_docs.py` | REQ-055 | T-129, T-130 | Check workflow, product-instruction, test-plan, release-note and review consistency with CR-016. | `python sdlc/tools/test_docs.py`; Windows |
| Tracker validation and traceability | REQ-055 | T-130 | Validate tracker/baseline integrity and regenerate requirement/task mapping. | `python sdlc/tools/sdlc.py validate` and `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`; Windows |

No product-specific verification command is configured or required. Hosted governance CI on the
final reviewed commit remains a later G4 prerequisite; its result must match the reviewed
commit's `headSha`.

## CR-017 test scope and existing-suite mapping (T2)

CR-017 adds the offline UX reference register and registration command, expands `ux check`, and
changes the UX workflow and templates. T2 is required because the change edits assistant-facing
workflow and prompt guidance. Tests must not fetch a live reference URL or execute supplied HTML
or scripts; use temporary product roots with local HTML, JSON and image fixtures.

| Suite and repository path | Mapped REQ IDs | Mapped task IDs | Planned cases / limits | Proposed command and platform |
|---|---|---|---|---|
| `sdlc/tools/test_sdlc.py` | REQ-056 | T-132, T-133 | Register valid references; reject malformed type/fidelity, duplicate IDs, missing assets and paths outside `docs/ux/references/<id>/`; verify registration performs no network access and preserves other entries. | `python sdlc/tools/test_sdlc.py`; Windows |
| `sdlc/tools/ux_check.py` with focused tests in `sdlc/tools/test_sdlc.py` | REQ-041, REQ-056 | T-134, T-135 | Strict/adapt missing licence errors; inspiration missing licence warning; missing/out-of-root asset path error; folder over 5 MB warning; external prototype resource errors; missing screen requirement and uncovered UI requirement warnings; valid references pass offline. | `python sdlc/tools/test_sdlc.py`; Windows |
| `sdlc/tools/test_docs.py` | REQ-039, REQ-042, REQ-056 | T-136, T-138 | Check UX workflow, templates, architecture, product instructions and user documentation for the approved reference intake rules and citations. | `python sdlc/tools/test_docs.py`; Windows |
| Synthetic sample-project walkthrough | REQ-039, REQ-041, REQ-042, REQ-056 | T-139 | Exercise an owner-supplied HTML template, a local raw-HTML URL snapshot fixture, and an owner-supplied screenshot; validate requirement coverage and fidelity recording. Never contact an external URL or execute imported content. | Offline walkthrough; Windows |
| Tracker validation and traceability | REQ-039, REQ-041, REQ-042, REQ-044, REQ-045, REQ-056 | T-140 | Validate approved requirement/task links, regenerate the traceability report, and review warnings and G3 evidence. | `python sdlc/tools/sdlc.py validate` and `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`; Windows |

No product-specific verification command or external design-tool dependency is added. Hosted
governance CI passed on candidate commit `d446bba9d2a7676c692992125ed30970a055276f`
([run 49123889187](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49123889187));
any subsequent source change requires a new run on the final reviewed commit before G4.

## CR-018 test scope and existing-suite mapping (T3)

CR-018 adds the Business Analyst requirements-discussion and post-baseline change workflow.
T3 evidence combines the full local tracker and documentation suites with the isolated
multi-round walkthrough, tracker validation, regenerated traceability, and whitespace checks.
The walkthrough uses disposable test roots and test-harness confirmations only; it does not
approve this project's gates, contact GitHub, or execute product commands.

| Suite and repository path | Mapped REQ IDs | Mapped task IDs | Planned cases / limits | Proposed command and platform |
|---|---|---|---|---|
| `sdlc/tools/test_sdlc.py` | REQ-057–REQ-064 | T-145, T-150, T-153, T-154 | Maturity, owner endorsements, linked questions and decisions, rounds, triage, affected/unrelated work, clarification immutability, deterministic business diff, legacy compatibility, and the CR-018 synthetic walkthrough. Fixture decisions are not human approvals. | `python sdlc\tools\test_sdlc.py`; Windows |
| `sdlc/tools/test_docs.py` | REQ-057–REQ-064 | T-152, T-154 | Verify BA workflows, templates, proposal, README, changelog, and product instructions against the approved CR-018 scope. | `python sdlc\tools\test_docs.py`; Windows |
| Tracker validation and traceability | REQ-057–REQ-064 | T-154 | Validate tracker and baseline integrity, regenerate requirement/task mapping, and inspect warnings and current gate status. | `python sdlc\tools\sdlc.py validate` and `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`; Windows |
| Diff whitespace | REQ-057–REQ-064 | T-154 | Check the final worktree diff for whitespace errors. | `git diff --check`; Windows |

Exit criteria for CR-018: all eight active must requirements remain mapped to verified
acceptance evidence; both local suites pass without new failures; tracker validation and
traceability are reviewed; and any warnings, unrun hosted CI, or pending GitHub sync are stated.
No G4 request or approval is part of T-154. Hosted governance CI on the final reviewed commit
remains a separate G4 prerequisite.

## CR-019 handover verification (T2)

[CR-019](../requirements/changes/CR-019.md) adds an installer ownership receipt and guided
local handover without a new lifecycle phase or gate.

| Suite | Requirements / tasks | Coverage |
|---|---|---|
| `sdlc/tools/test_install.py` | REQ-065; T-155, T-156, T-162 | Record actual writes and force upgrades; do not claim identical or skipped files, write on dry run, or remove product guidance. Validate malformed paths and stale or missing ownership. |
| `sdlc/tools/test_sdlc.py` | REQ-065–REQ-067; T-157–T-159, T-161, T-162 | Plan committed content, reject unresolved/LFS cases and stale plans, require confirmation, prevent overwrite, detect framework references, and report when delivery fingerprints fail. Run both installed greenfield and brownfield fixtures through plan, export and verify; assert the source commit and worktree are unchanged. |
| `sdlc/tools/test_docs.py` | REQ-066, REQ-067; T-160, T-162 | Check the framework command table and guidance regressions. |
| Tracker and governance checks | REQ-065–REQ-067; T-162, T-164 | Regenerate traceability, run tracker validation and whitespace checks, and capture hosted governance CI on the final reviewed commit before G4. |

Walkthrough confirmations are synthetic: no real product, remote, deployment, or human
SDLC gate is involved. No product build or test command is implied by inventory verification.

### CR-019 final handover evidence (T-164)

G3 was already approved for BL-012 before implementation. This evidence is for owner
acceptance of the delivered work, not a new G3 request, a G4 release decision, or permission
to share an export.

On 2026-12-14 (Windows), `python -X utf8 -m unittest discover -s sdlc\tools -v`
passed all 285 tests with no failures or skips, including the greenfield and brownfield
walkthroughs. `python -X utf8 sdlc\tools\sdlc.py validate` exited 0 with warnings for
16 pending GitHub mappings and two legacy deployments without baseline links.
`git diff --check` exited 0. See [traceability](../pm/traceability.md) for the requirement
and task mapping.

Hosted governance CI run [49309489758](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49309489758)
passed on candidate SHA `71264f0fa582981f4dfd9fa88982121760bf0caa`. Native Linux/macOS
publication and real client delivery were not run. Before sharing an actual export, follow the
[handover checklist](../../sdlc/workflows/handover.md), including reviewing the inventory
for confidential or restricted material and validating the product from the exported copy.
The owner-approved sync retry on 2026-12-14 recorded the remaining hierarchy link, Project
item and 69 field settings. Its follow-up dry run found nine issue-body updates. After
separate owner authorization, `issues sync` updated those nine issues; a final
`issues sync --dry-run` exited 0 with all change counts at 0 and 270 unchanged.
`validate` exited 0 with only the two pre-existing legacy deployment baseline warnings.

## CR-020 test scope and planned verification (T2)

[CR-020](../requirements/changes/CR-020.md) changes REQ-017 parent delivery calculations.
Automated tests use the simulated GitHub integration; no live issue or Project write is part
of the test plan. T2 applies because the approved G2 process also updated the
assistant-facing `.github/instructions/product.instructions.md`. CR-020 proposed T1 for the
original code/documentation scope; this higher triggered tier is used without reducing the
approved verification level or accepting additional risk.

| Suite and repository path | Mapped REQ IDs | Mapped task IDs | Planned cases / limits | Proposed command and platform |
|---|---|---|---|---|
| `sdlc/tools/test_sdlc.py` | REQ-017; regression constraints REQ-015 and REQ-018 | T-165 | `test_req_017_parent_rollup_uses_tracker_assignments_and_requirement_links` verifies cross-milestone and secondary-link membership, body/Project/status/close-reopen consistency, unchanged hierarchy and idempotency. `test_req_017_parent_rollup_empty_and_cancelled_only_are_todo` verifies empty and cancelled-only sets. Existing `test_req_015_parent_status_rollup_and_reopen` covers precedence. Simulated `gh` only; no live GitHub writes. | `python -X utf8 sdlc\tools\test_sdlc.py`; Windows |
| `sdlc/tools/test_docs.py` | REQ-017 | T-165 | Check the updated architecture, ADR, product instructions, README and CHANGELOG guidance for consistency with CR-020. | `python -X utf8 sdlc\tools\test_docs.py`; Windows |
| Tracker and governance checks | REQ-017; T-165 | T-165 | Regenerate traceability; run tracker validation and whitespace checks; capture hosted governance CI on the final reviewed commit before G4. | `python -X utf8 sdlc\tools\sdlc.py validate` and `git diff --check`; Windows |

The command column lists planned local checks. Observed results for T-165 are:

| Exact command | Result |
|---|---|
| `python -X utf8 sdlc\tools\test_sdlc.py` | Exit 0; 171 tests passed. |
| `python -X utf8 sdlc\tools\test_docs.py` | Exit 0; 17 tests passed. |
| `python -X utf8 sdlc\tools\sdlc.py validate` | Exit 0; warnings only for T-165's missing GitHub issue mapping and legacy deployments D-001/D-002 without baseline links. |
| `git diff --check` | Exit 0. |

Hosted governance CI has not run on this change. Live GitHub integration was not exercised;
the current preview (T-165 complete) proposes 1 issue creation, 94 issue updates, 25 closes,
0 reopens, 1 hierarchy link, 1 Project item addition, and 28 field settings (176 unchanged).
These proposals remain unapplied pending the consolidated end-of-work sync and separate
authorization.

### T2 synthetic workflow walkthrough

`IssuesSyncTest.test_req_017_parent_rollup_uses_tracker_assignments_and_requirement_links`
uses a disposable tracker project and simulated `FakeGh`. It creates two requirements,
milestones, and tasks; represents G1–G3 approvals only as test-fixture data; then runs the
affected sync step and checks cross-milestone and secondary-link roll-ups, Project fields,
issue bodies, close/reopen behavior, preserved parent links, and idempotency. The fixture
stops before G4 and makes no live GitHub calls. These synthetic gate records are not human
approvals for this project.

## CR-021 framework upgrade verification (T2)

[CR-021](../requirements/changes/CR-021.md) changes REQ-068 installer behavior and
assistant-facing product instructions. T2 requires framework regression tests, local tracker
validation, an affected-step walkthrough with a disposable adopter, and hosted governance CI
on the reviewed commit.

| Suite | Tasks | Acceptance coverage for REQ-068 |
|---|---|---|
| `sdlc/tools/test_install.py` | T-166–T-171 | Legacy receipts and release identity; preview purity and stale-plan rejection; exact selections and path checks; atomic apply and receipt failures; verified pruning and marker preservation; offline validator isolation and separate results. |
| `sdlc/tools/test_docs.py` and installer help | T-172 | Documentation regression checks and manual agreement of upgrade instructions with supported CLI options. |
| Local tagged-release adopter walkthrough | T-173 | First adopt the sample using v1.12.1, then review and apply the candidate from a separate checkout. Check release notes, stale-plan refusal, recorded ownership, preserved local edits and lifecycle state, pruning and an idempotent retry. Stop after validation; do not approve a gate or run product verification. |

Local exit criteria: REQ-068 acceptance checks pass, and no open Critical or High defects
are observed in scope. Hosted governance CI is required to complete the T2 evidence for G4.
See the [CR-021 test report](test-report-CR-021.md) for observed results.

## CR-023 deployment supersession verification (T3)

[CR-023](../requirements/changes/CR-023.md) changes whether an existing deployment approval can
be used. T3 requires the framework regressions, local tracker validation, hosted governance at
the reviewed revision, and an isolated intake-to-release walkthrough. Synthetic decisions in
temporary test projects are not approvals of this repository.

| Suite | Tasks | REQ-070 acceptance coverage |
|---|---|---|
| `sdlc/tools/test_sdlc.py` (`test_req_070_*`) | T-181–T-183, T-185 | Named confirmation, eligible transition, no-write refusal, request chronology, preserved approval and baseline, audit integrity, reporting and execution guards. |
| `sdlc/tools/test_sdlc.py` (`test_req_029_*`, `test_req_030_*`, `test_req_055_*`) | T-183, T-185 | Deployment baseline and legacy behavior, history reporting, and event multiplicity regressions. |
| `sdlc/tools/test_docs.py` | T-184–T-185 | The deploy workflow documents a supersession invocation accepted by the CLI parser; other framework guidance still satisfies documentation regressions. |
| `test_req_070_t3_synthetic_intake_to_release_walkthrough` | T-185 | Drive the CLI from intake through G1–G4 and release in a temporary project. Record synthetic outcomes, supersede the unused approval, validate the audit, and check status and reporting. No real approval, release, or GitHub sync. |

Proposed Windows command: `python -X utf8 -m unittest discover -s sdlc\tools -v`, followed by
`python sdlc\tools\sdlc.py validate`. Exit requires passing REQ-070 checks and the T3 walkthrough,
no open Critical or High defects in scope, and hosted governance on the reviewed commit.

## CR-025 requirement-neutral change lifecycle verification (T3)

[CR-025](../requirements/changes/CR-025.md) changes G1 inclusion and the task guard for approved
CRs. T3 requires the tracker and documentation suites, `validate`, an isolated intake-to-release
walkthrough, synthetic REQ-070 invariant evidence, and hosted governance on the reviewed commit.
All simulated decisions and release/deployment state must remain in temporary test fixtures.

| Suite | Tasks | Acceptance coverage |
|---|---|---|
| `sdlc/tools/test_sdlc.py` (`test_req_057_*`, `test_req_062_*`) | T-187–T-188, T-190 | Explicit human classification, unchanged requirement scope, no fabricated revisions, G1 inclusion, task holds, audit/snapshot consistency, report output, and legacy baseline compatibility. |
| `sdlc/tools/test_sdlc.py` (`test_req_057_req_062_req_070_t3_neutral_change_intake_to_release`) | T-190 | Exercise intake through G1–G4 and synthetic release; baseline a neutral CR at G1 and verify the deployment links to that baseline. |
| `sdlc/tools/test_sdlc.py` (`test_req_057_req_062_req_070_neutral_g1_preserves_synthetic_release_state`) | T-190 | With synthetic release notes and a succeeded fixture deployment present, classify and baseline a neutral CR; assert release notes and deployment records/events remain unchanged. |
| `sdlc/tools/test_sdlc.py` (`test_req_070_t3_synthetic_intake_to_release_walkthrough`) | T-190 | Preserve REQ-070's existing synthetic deployment supersession walkthrough; no real release or deployment. |
| `sdlc/tools/test_docs.py` | T-189–T-190 | Check README, changelog, and documentation consistency. |

Proposed Windows commands: `python -X utf8 sdlc\tools\test_sdlc.py`,
`python -X utf8 sdlc\tools\test_docs.py`, `python sdlc\tools\sdlc.py validate`, and
`git diff --check`. Exit requires all local checks and walkthroughs to pass, no open Critical or
High defects in scope, and hosted governance on the exact reviewed commit. Hosted results are
pending until that commit is authorized for publication. See
[test-report-CR-025.md](test-report-CR-025.md) for observed evidence and limits.

## CR-028 APICM pilot verification (T2)

[CR-028](../requirements/changes/CR-028.md) adds APICM and changes assistant-facing workflow
guidance. The approved verification tier is T2. T-207 evaluates the 10-task retrieval and
estimated token-reduction pilot; it does not complete the full T2 evidence. T-209's disabled-path
walkthrough and hosted governance checks are complete; the hosted APICM matrix also passed.
NFR-04 remains unmet as recorded in the test report.

| Suite or case | Tasks | REQ-071 acceptance coverage |
|---|---|---|
| Accepted record validation and index refresh | T-207 | Validate the 20 owner-approved records and refresh the local FTS5 index. |
| Owner-labeled top-10 retrieval pilot | T-207 | Measure recall@10 and critical misses against the approved labels for 10 historical tasks. |
| Conservative context-size comparison | T-207 | Compare task-specific baseline bundles with APICM context plus verification evidence using the approved estimated-token method; report whether NFR-04's 30% target is met. |
| `sdlc/tools/test_docs.py` and manual content review | T-208 | Run the documentation consistency suite; inspect user, developer, operations, and candidate release documentation for opt-in behavior, local data/cache boundaries, limitations, and supported workflows. The suite is not a token-savings test. |
| T2 synthetic disabled-path sample walkthrough | T-209 | Verify opt-in status and the context refusal/no-cache fallback in an implementation-phase sample; no real gate approval. Results and fixture warnings are in the test report. |
| T2 synthetic enabled-path sample walkthrough | T-209 | Enable APICM only in a disposable sample using typed owner confirmation; verify static discovery, explicit path-only fallback when no accepted records exist, and sample validation. Do not treat synthetic gate decisions or path candidates as human approvals or verified product behavior. |
| Hosted governance CI and Windows/Linux APICM matrix | T-196, T-209 | Passed on commit `4fc79f068b5e4cbca7ce9c750a1df8f114f5215d`: [governance run 50293927011](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50293927011) and [APICM matrix run 50293927013](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50293927013). The first governance run exposed snapshot line-ending normalization; the follow-up commit corrected it and passed. |
| Revision-only evidence clean-rebuild regression | T-210 | Verify cited local Git blob against current evidence and confirm changed evidence is invalidated after deleting the local index. |

The pilot's source spans, fingerprints, task labels, rankings, and per-task estimates are recorded
in [apicm-pilot-evidence.json](apicm-pilot-evidence.json). See
[test-report-CR-028.md](test-report-CR-028.md) for observed results and coverage limits. The
current conservative estimate does not meet the NFR-04 target; do not treat the pilot as a
verified token-savings pass.

T-209's local evidence also includes `py -3.12 -m unittest discover -s sdlc\tools -v`
(338 passed), tracker validation, regenerated traceability, and the isolated sample walkthrough
described in the report. The hosted checks passed on the reviewed APICM PR commit; no G4 or
release-readiness claim is made.

### NFR-04 follow-up measurement (M66, REQ-071)

- Tracker milestone: M66, CR-029 deferred NFR-04 verification. No target date, effort, or
  release version is committed; this follow-up is outside the initial APICM release criteria.
  T-211 was retired without verification. Register a replacement linked to T-211 when the
  owner authorizes the local setup and follow-up planning begins.
- Keep the 10 task briefs, reviewer labels (including critical labels), and acceptance
  thresholds fixed. Pin the evaluated repository revision, accepted-record corpus, model,
  tokenizer, and run settings before scoring. Record any stale citations rather than
  removing labels or excluding tasks.
- For each task, compare the existing workflow without APICM to the APICM-assisted workflow.
  Start each run with a fresh session and the same task input, tooling, and evidence standard.
  Count all context actually supplied to the model under the same accounting rules, including
  retrieval output, source and test reads, repeated context, and retries. Where APICM suggests
  a narrower evidence set, verify that it supports the same conclusions; do not omit necessary
  verification or pad the baseline.
- Report per-task input-token totals and percentage reductions, the median reduction, mean
  recall@10, and all critical misses. Exit criteria: at least 30% median reduction, at least
  80% mean recall@10, and zero critical misses. Disclose incomplete runs and context counting
  limitations; if exact counts are unavailable, identify the results as estimates and do not
  claim measured savings.
- Run only in an owner-authorized local setup. Do not upload repository content, add a runtime
  dependency, or change production behavior or the approved requirement as part of this task.
  Initial v1.17.0 readiness requires its own review against BL-022, without this benchmark.

## CR-031 optional tester toolkit verification (T3)

[CR-031](../requirements/changes/CR-031.md) adds on-demand QA evidence and individually selected
strict checks at two request boundaries. T3 covers the request/approval boundary without
changing human gate or deployment authority. Use a temporary project and synthetic or masked
test data. All decisions in the walkthrough are fixtures, not real project approvals.

| Scope | Tasks | Requirement evidence |
|---|---|---|
| QA off, skip and rerun, independent retest, and issue projection using fake GitHub responses | T-221–T-225 | REQ-017, REQ-018, REQ-049, REQ-073 |
| Testability, criterion links, design coverage, targets and data declarations | T-226–T-229 | REQ-020, REQ-074, REQ-075, REQ-076 |
| Build/environment run evidence and authorization, impact-based regression, UAT, exploration | T-230–T-233 | REQ-051, REQ-052, REQ-075 |
| Explicit metric denominators, quarantine, and scoped strict-check boundaries | T-234–T-235 | REQ-073, REQ-076 |
| User guidance, full framework regression, and isolated intake-to-release walkthrough | T-236–T-237 | REQ-036, REQ-069 and the CR-031 requirement links above |

Use the full framework discovery suite, `validate`, and read-only `trace`. Verify disabled,
advisory and selected-strict paths and distinguish evidence refusal from actual failure. Confirm
that a skipped test does not pass, that optional evidence can be supplied later, and that
synthetic decisions cannot be used as approval of the regular project. Hosted governance CI on
the reviewed candidate commit remains required before G4. Observed results and limits are in
[test-report-CR-031.md](test-report-CR-031.md).

## CR-032 APICM maintenance automation verification (T2)

[CR-032](../requirements/changes/CR-032.md) automates reconciliation, citation-only proposal
generation, and owner/delegate batch review without changing accepted knowledge except after
explicit owner/delegate confirmation. Mutating scenarios use temporary repositories and synthetic
records. The real repository refresh and proposal inspection are read-only; do not accept or reject
items from its live queue during testing.

| Suite or case | Tasks | REQ-071 acceptance coverage |
|---|---|---|
| `test_req_071_refresh_supersedes_proposals_when_evidence_recovers` and `test_req_071_refresh_keeps_one_pending_proposal_per_record` | T-238, T-241 | Evidence recovery clears only cache invalidations, supersedes obsolete proposals, and repeated refreshes keep at most one pending proposal per record. |
| `test_req_071_refresh_proposes_citation_only_update_for_resolved_symbol` and `test_req_071_refresh_proposes_fingerprint_for_unverifiable_revision_citation` | T-239, T-241 | Citation proposals preserve claims and accepted records while exposing resolvable metadata updates. |
| Citation batch tests for confirmation binding, per-item record/evidence rechecks, exclusions, reviewer authorization, and partial-write recovery | T-240, T-241 | One exact confirmation binds all proposal and citation metadata; stale or excluded items remain unchanged, and an interrupted accepted write can be resumed. |
| `sdlc/tools/test_sdlc.py` and `sdlc/tools/test_docs.py` | T-241 | Tracker and documentation regression checks for CLI compatibility and updated APICM guidance. |
| T2 repository walkthrough and evidence report | T-243 | Refresh the real local index, inspect only newly created proposals, record the actual current queue and preview outcome, and keep all acceptance decisions human-only. Use synthetic fixtures for any historical queue scenario that is no longer present. |

Run `python -m unittest discover -s sdlc\tools -p test_apicm.py`,
`python -m unittest discover -s sdlc\tools -p test_sdlc.py`, and
`python -m unittest discover -s sdlc\tools -p test_docs.py`, followed by
`python sdlc\tools\sdlc.py validate` and `git diff --check`. Report each suite's actual counts,
failures, skips, and unrun checks in
[test-report-CR-032.md](test-report-CR-032.md). Do not claim the historical 22-obsolete/2-refresh
queue as reproduced unless the current evidence demonstrates those exact counts.

## CR-034 bounded delivery and evidence verification (T3)

[CR-034](../requirements/changes/CR-034.md) requires T3 because the owner-opt-in batch policy
changes the scope of authorization under REQ-072. Use an isolated temporary project and synthetic
decisions only. The walkthrough must exercise a successful batch task through individual review
and documentation evidence, a fail-closed missing-check path, read-only batch/G4/deployment sync
previews, the deterministic G4 evidence packet, and the synthetic release/deployment path. Assert
that the fake GitHub adapter records no writes. Synthetic approvals are test data and never
approve gates or deployments in this project.

| Scope | Tasks | Requirement evidence |
|---|---|---|
| Single-use batch and individual task evidence/review | T-251, T-255 | REQ-049, REQ-072 |
| Pending sync, separate checkpoints, staged verification and gate packet | T-252, T-253, T-255 | REQ-038, REQ-049, REQ-051, REQ-072 |
| Documentation outcomes, timing limits and readiness gaps | T-250, T-254–T-256 | REQ-038, REQ-049, REQ-051, REQ-072 |

Run the focused T3 walkthrough and the full standard-library suite, then `validate` and
regenerate `docs/pm/traceability.md`. Hosted governance CI must be observed on the reviewed
candidate commit; do not dispatch or publish a candidate without separate authorization. The
prospective current-workflow timing baseline was assessed in T-256. Under approved CR-036, the
representative comparison is post-release improvement work, not an initial-release prerequisite.
Q-024 tracks whether CR-033's ten-task cohort is comparable; its missing verification intervals
and recorded overlap must remain visible. Report unavailable hosted CI or timing evidence as gaps,
not passes or measured improvement, and make no savings claim before a comparable pilot is
measured.

## CR-036 targeted release-readiness walkthrough (T2)

| Scope | Task | Requirement evidence |
|---|---|---|
| Demonstrate the revised timing-readiness rule with missing/overlapping timing evidence; preserve the no-claim guard and stop before a real G4 request | T-268 | REQ-049 |

Use a disposable sample project. Confirm that the report exposes missing intervals and overlaps,
that the review records the timing comparison as post-release work without claiming savings or a
target, and that human G4 approval remains required. Run the applicable docs tests and `validate`;
observe hosted governance CI on the reviewed candidate commit. The sample must not create real
approvals or perform GitHub writes.
