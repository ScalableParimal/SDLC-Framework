# Delivery plan — CR-007 through CR-022

# Delivery plan — CR-007 through CR-022

Status: CR-021 G3 was approved on 2026-12-14. CR-022 G3 was approved by ScalableParimal on 2026-12-16; implementation of T-174–T-180 is in progress, with T-174–T-179 done and T-180 in review.
Scope: CR-007 REQ-029–REQ-035, CR-008 REQ-036–REQ-037, CR-009 REQ-038, CR-010/CR-011 REQ-039–REQ-043, CR-012 REQ-044–REQ-045, CR-013 REQ-046–REQ-048, CR-014 REQ-049–REQ-052, CR-015 REQ-053–REQ-055, CR-016 REQ-055, CR-017 REQ-056, CR-018 REQ-057–REQ-064, CR-019 REQ-065–REQ-067, CR-020 REQ-017, CR-021 REQ-068, and CR-022 REQ-069
Source: [CR-007](../requirements/changes/CR-007.md), [CR-008](../requirements/changes/CR-008.md), [CR-009](../requirements/changes/CR-009.md), [CR-010](../requirements/changes/CR-010.md), [CR-011](../requirements/changes/CR-011.md), [CR-012](../requirements/changes/CR-012.md), [CR-013](../requirements/changes/CR-013.md), [CR-014](../requirements/changes/CR-014.md), [CR-015](../requirements/changes/CR-015.md), and [CR-016](../requirements/changes/CR-016.md); CR-012 is based on approved baseline [BL-005](../requirements/baselines/BL-005/manifest.json) and [ADR-009](../adr/ADR-009-product-specific-copilot-instructions.md); CR-014 is based on approved baseline [BL-007](../requirements/baselines/BL-007/manifest.json) and [ADR-011](../adr/ADR-011-brownfield-change-workflows-and-verification.md); CR-016 is based on [BL-009](../requirements/baselines/BL-009/manifest.json) and [ADR-013](../adr/ADR-013-preserve-audit-event-multiplicity.md); CR-021 is based on approved baseline [BL-014](../requirements/baselines/BL-014/manifest.json), [ADR-017](../adr/ADR-017-safe-framework-upgrades.md), and [CR-021](../requirements/changes/CR-021.md); CR-022 is based on approved baseline [BL-015](../requirements/baselines/BL-015/manifest.json), [ADR-018](../adr/ADR-018-product-documentation-lifecycle.md), architecture section 25, and [CR-022](../requirements/changes/CR-022.md)
Schedule: Approval-based; no fixed calendar date

## Plan summary

- 10 tasks, T-061–T-070, registered in the tracker.
- Three milestones, M14–M16, planned as three one-week iterations.
- Provisional effort: 14.5 person-days, excluding approval/review wait time. This is an
  estimate, not a commitment; calendar dates and cost remain unknown.
- Critical path: T-063 → T-066 → T-068 → T-069 → T-070 (approximately 8 person-days).
- CR-007 and CR-008 were approved at G3 and their tasks are complete. Those approvals do not
  authorize implementation of CR-009.

The approved G1 baseline is BL-001. The approved G2 design is recorded in
[ADR-006](../adr/ADR-006-requirement-history-and-approved-editions.md) and
[architecture.md](../design/architecture.md). CR-005/006 implementation is complete; this plan
covers the new CR-007 scope only.

## Milestones

| Milestone | Scope | Target | Exit criteria |
|---|---|---|---|
| M14 — Requirement data and release traceability | REQ-029, REQ-034, REQ-035 | After G3, iteration 1 | Deployment records preserve the approved baseline; optional requirement areas work; imported CRs are explicitly historical and cannot authorize edits. |
| M15 — Generated requirement history and editions | REQ-030, REQ-031, REQ-033 | After M14, iteration 2 | History and SRS editions are deterministic and snapshot-based; Markdown diffs include register and artifact changes. |
| M16 — Validation, documentation, and release readiness | REQ-032, REQ-035, plus REQ-029–REQ-034 verification | After M15, iteration 3 | SRS document-control checks and grouped templates are covered; migration, compatibility, docs, proposal, traceability, and G4 evidence are reviewed. |

## Iterations and effort

Effort is provisional person-days for implementation and verification. Each iteration is one
week; no calendar dates are committed. The three-iteration sequencing is a planning view, not a
claim that every task is strictly sequential.

| Iteration | Milestone | Estimate | Tasks | Exit |
|---|---|---:|---|---|
| 1 | M14 — Requirement data and release traceability | 3.5 days | T-061–T-063 | Deployment baseline capture, optional areas, and safe historical imports are implemented and tested. |
| 2 | M15 — Generated requirement history and editions | 5.5 days | T-064–T-066 | Human-readable diffs, approved editions, and the complete history report are implemented and tested. |
| 3 | M16 — Validation, documentation, and release readiness | 5.5 days | T-067–T-070 | SRS status validation, migration/regression tests, proposal/docs, traceability, and G4 evidence are ready. |

## Team and roles

- Product owner and final approver: ScalableParimal.
- Implementation, test, documentation, and evidence support: AI assistant, only after fresh G3
  approval and one task at a time.
- Human stakeholders review requirement/CR impacts and make all approval decisions.
- Team capacity beyond these roles has not been supplied; no parallel staffing assumption is
  included.

## Definition of done

- Acceptance criteria are verified by focused tests and/or documented inspection, analysis, or
  demonstration evidence.
- Existing projects created with v1.1.0 remain readable and produce no new validation errors.
- Tests, validation, and CI checks are run; results and any skipped checks are recorded.
- User-facing workflow changes update README and CHANGELOG, or record why an update is not
  applicable.
- Requirement edits, gate decisions, and CR decisions use tracker commands; `.sdlc/*.json` is
  never edited by hand.
- Human approvals remain interactive. No assistant approves G1, G2, G3, G4, or a CR.
- No implementation task is started until fresh G3 is approved, and no release/deployment is
  authorized by this plan.
- Each completed task has concrete verification evidence. No unverified outcome is described
  as passing or complete.

## Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-061 — Capture approved baseline ID on deployment requests | change | REQ-029 | 1d | — | M14 |
| T-062 — Add optional requirement areas and area filtering | change | REQ-035 | 1d | — | M14 |
| T-063 — Import legacy CRs as historical records without authority | change | REQ-034 | 1.5d | — | M14 |
| T-064 — Add readable Markdown baseline comparisons | change | REQ-033 | 1.5d | — | M15 |
| T-065 — Generate approved SRS editions from verified snapshots | change | REQ-031 | 2d | T-062 | M15 |
| T-066 — Generate deterministic requirements history report | change | REQ-030 | 2d | T-061, T-062, T-063 | M15 |
| T-067 — Validate SRS document control and area-grouped templates | change | REQ-032, REQ-035 | 1d | T-062 | M16 |
| T-068 — Test CR-007 history, editions, migration and compatibility | test | REQ-029–REQ-035 | 2d | T-061–T-067 | M16 |
| T-069 — Update proposal, documentation, workflows and changelog for CR-007 | doc | REQ-029–REQ-035 | 1.5d | T-061–T-067 | M16 |
| T-070 — Run final validation, traceability and G4 readiness checks | test | REQ-029–REQ-035 | 1d | T-068, T-069 | M16 |

## Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-001 | Historical import could be misread as a tracker-approved change | Low | High | Implementer + product owner | Use a separate `historical` status, hash source documents, preserve external provenance, and require user confirmation before importing CR-001–CR-006. |
| R-002 | A release is linked to the wrong or inferred baseline | Low | High | Implementer | Capture only the latest approved baseline at deployment request; preserve legacy releases as unlinked and test the audit event. |
| R-003 | Generated history or SRS editions drift from their source snapshots | Medium | High | Implementer | Generate deterministically from verified snapshots and tracker history; report drift without silently overwriting output. |
| R-004 | Missing area values make grouped SRS output misleading | Medium | Medium | Product owner | Render missing values as `General`; assign areas to existing REQs only through a separate approved CR. |
| R-005 | Effort, dates, or cost are mistaken for commitments | Medium | Medium | Product owner | Use the approved one-week cadence, mark effort provisional, keep dates approval-based, and retain `[Input needed]` for cost. |

## Dependencies and assumptions

- G1 BL-001 and G2 are approved for CR-007. This plan needs a fresh G3 request and human
  approval; the previous G3 approval is not reused.
- The repository already has a Python test harness, governance CI, and project scaffold; no
  duplicate scaffold, CI pipeline, or walking-skeleton deployment is planned.
- This is a framework/tooling change, not a deployable product service. A cloud walking skeleton
  and deployment milestone are not applicable.
- Existing Python standard-library, JSON, Markdown, Git, and GitHub Actions architecture is
  retained; no new runtime dependency is planned.
- The user selected approval-based scheduling, one-week iterations, and the default definition
  of done. ScalableParimal is the product owner/final approver; no additional team capacity is
  assumed. Cost remains `[Input needed]`; approval and review wait time is excluded.
- IEEE 29148 and lifecycle practices are alignment references, not a claim of certification.
- No historical baseline is inferred for published v1.1.0 or v1.2.0 releases. The next
  potential framework release is v1.3.0, subject to G4 and a separate deployment approval.

## CR-008 G3 plan — risk-based verification (approved and complete)

This addendum extended the previously approved CR-007 plan for the v1.3.0 release candidate.
CR-007 tasks and estimates above remain historical evidence. CR-008 received G3 approval, its
tasks T-072–T-077 are complete, and v1.3.0 has been released. The user selected approval-based
scheduling, three one-week iterations, the existing team roles, and the standard definition of
done. No fixed dates or additional team capacity are assumed.

### Summary and milestones

- Six new tasks, T-072–T-077, across three milestones, M17–M19.
- Provisional effort: 8.5 person-days, excluding approval/review wait time.
- Critical path: T-072 → T-074 → T-075 → T-076 → T-077 (approximately 7.5 person-days).
- CR-008 implementation tasks started only after human G3 approval; they are now complete.
- Release target v1.3.0 was published after G4 and separate deployment approval.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---|---|---:|---|
| M17 — Verification tier policy and validation | REQ-036 | 1 | T-072–T-073 | 2.5 days | Tier policy and assistant workflows/templates agree; `validate` warns for new CRs missing a tier. |
| M18 — Safe synthetic sample project generation | REQ-037 | 2 | T-074–T-075 | 3.5 days | All supported phases generate isolated fixtures; synthetic decisions are clearly labelled in status and validation output. |
| M19 — Regression, documentation, and release readiness | REQ-036–REQ-037 | 3 | T-076–T-077 | 2.5 days | Regression, isolation, reproducibility, documentation and release-evidence checks are recorded. |

### CR-008 backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-072 — Define verification tiers and update workflow/templates | doc | REQ-036 | 1.5d | — | M17 |
| T-073 — Warn when new CRs lack a verification tier | change | REQ-036 | 1d | T-072 | M17 |
| T-074 — Generate isolated sample projects at requested phases | change | REQ-037 | 2d | T-072 | M18 |
| T-075 — Mark synthetic gate state in status and validate | change | REQ-037 | 1.5d | T-074 | M18 |
| T-076 — Test verification tiers and sample-project safeguards | test | REQ-036, REQ-037 | 1.5d | T-073, T-075 | M19 |
| T-077 — Update user docs and release evidence for CR-008 | doc | REQ-036, REQ-037 | 1d | T-076 | M19 |

Existing infrastructure is reused: Python test harness, governance CI, tracker, and repository
scaffold. No duplicate scaffold, CI pipeline, cloud service, or walking-skeleton deployment is
planned.

### CR-008 risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-006 | A change is assigned too low a verification tier | Medium | High | Product owner | Apply objective tier rules; record rationale; require explicit owner risk acceptance for any downgrade. |
| R-007 | Synthetic fixture decisions are mistaken for human approvals | Low | High | Implementer | Mark state synthetic, show that status in `status` and `validate`, and never let fixtures satisfy another project's gates. |
| R-008 | Destination-path checks allow a fixture to overwrite a real project | Low | High | Implementer | Resolve paths before writes; reject non-empty, nested project, and framework-root destinations; test each refusal case. |
| R-009 | A phase fixture is incomplete or non-reproducible | Medium | Medium | Implementer | Test every supported phase, required documents, tracker state, and deterministic output apart from timestamps. |
| R-010 | The estimate or release target is read as a commitment | Medium | Medium | Product owner | Keep effort provisional, dates approval-based, and v1.3.0 subject to G4 and separate deployment approval. |

### CR-008 dependencies and assumptions

- G1 BL-002, G2, and G3 were approved for CR-008. The prior CR-007 G3 approval was not reused.
- Requirements REQ-036 and REQ-037 are baselined. Task evidence must verify each acceptance
  criterion, including the synthetic-approval boundary.
- Tier selection is advisory evidence guidance and does not change G1–G4 or deployment
  approval. Lower-than-required tier selection requires recorded owner risk acceptance.
- The sample generator may only write to a new, empty location outside the framework repository
  and every existing SDLC project. It must not alter the calling project's tracker.
- Update test plans, review reports, release notes, and the v1.3.0 deployment plan to reflect
  tier-specific evidence before G4; do not claim hosted CI or stakeholder walkthrough evidence
  until verified.

## CR-009 G3 plan — required GitHub Project synchronization

This addendum plans the approved REQ-038 scope after G1 baseline BL-003 and G2 approval. The
existing delivery assumptions are retained: approval-based dates, one-week iterations, the
existing product-owner/AI-assistant roles, and the standard definition of done. No new runtime
service, external dependency, fixed date, or additional team capacity is proposed.

### Summary and milestones

- Five tasks, T-078–T-082, across two milestones, M20–M21.
- Provisional effort: 7.5 person-days across two one-week iterations; approval and review wait
  time is excluded.
- Critical path: T-079 → T-080 → T-081 → T-082 (approximately 6 person-days).
- CR-009 implementation began after G3 approval and proceeds one task at a time with evidence.
- Release version and date are not set; a future release requires its own G4 and deployment
  approval.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M20 — Required sync workflows and diagnostics | REQ-038 | 1 | T-078–T-079 | 3.5 days | Lifecycle workflows require a dry-run and explicit confirmation; status and validation expose the configured target and unsynced items without network calls. |
| M21 — Sync regression, documentation, and walkthrough | REQ-038 | 2 | T-080–T-082 | 4 days | Regression and documentation checks pass; targeted T2 walkthrough and final readiness evidence are recorded. |

### CR-009 backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-078 — Require confirmed Project sync checkpoints in lifecycle workflows | doc | REQ-038 | 1.5d | — | M20 |
| T-079 — Report Project target and unsynced tracker items in status and validate | change | REQ-038 | 2d | — | M20 |
| T-080 — Test workflow sync checkpoints and local readiness diagnostics | test | REQ-038 | 1.5d | T-078, T-079 | M21 |
| T-081 — Update user docs, changelog, proposal, and traceability for CR-009 | doc | REQ-038 | 1d | T-078, T-079 | M21 |
| T-082 — Run CR-009 T2 walkthrough and final readiness checks | test | REQ-038 | 1.5d | T-080, T-081 | M21 |

The workflow changes remain one-way from tracker to GitHub. All real GitHub writes continue to
require an `issues sync --dry-run` preview and explicit user confirmation. Validation will use
local tracker state only and will not make network requests. Implementation and verification
must preserve these limits.

### CR-009 risks and mitigations

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-011 | Projects that do not use GitHub receive irrelevant missing-issue warnings | Low | Medium | Implementer | Warn only when a Project target or existing issue mapping shows sync is in use; test the never-synced case. |
| R-012 | A partial GitHub write leaves issues and Project fields inconsistent | Medium | Medium | Implementer | Keep sync idempotent, report failure explicitly, and verify convergence with a subsequent dry-run. |
| R-013 | Workflow changes omit a lifecycle path or readiness checkpoint | Medium | High | Implementer + product owner | Cover the named workflows with documentation tests and walk through the affected implement and deploy paths at T2. |

### CR-009 dependencies and assumptions

- G1 BL-003, G2, and G3 approvals for CR-009 are recorded; implementation follows tasks
  T-078–T-082 and does not authorize release or deployment.
- Project target `ScalableParimal/5` is configured, and the tracker remains authoritative.
- The repo's one-week cadence, roles, and default definition of done are reused; no due dates
  or cost figures are inferred.
- G4 and deployment remain separate human approval steps.

## CR-010 / CR-011 G3 plan — opt-in UX design and prototype

This addendum plans the approved requirements REQ-039–REQ-043 from CR-010 and CR-011,
baselined together in BL-004, and the G2-approved architecture in
[ADR-008](../adr/ADR-008-opt-in-ux-design-and-prototype.md). It requires a fresh G3 approval;
previous G3 approval is not reused.

### Summary and milestones

- Eight tasks, T-083–T-090, across three milestones, M22–M24.
- Provisional effort: 14.5 person-days over three one-week iterations; approval and review
  wait time is excluded. No fixed dates are set.
- Critical paths: T-083 → T-084 → T-088 → T-090, or
  T-085 → T-087 → T-088 → T-090 (approximately 7 person-days).
- Product owner/final approver: ScalableParimal. The AI assistant provides implementation,
  testing, documentation and evidence after fresh G3 approval. Additional team capacity is
  unknown.
- Reuse the existing Python tracker, test harness, governance CI, repository scaffold and
  documentation pipeline. No duplicate scaffold, CI workflow or walking-skeleton deployment
  is needed; this is a framework/tooling change with no runtime service.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M22 — Opt-in UX gate and task classification | REQ-040 | 1 | T-083–T-084 | 3.5 days | Gate is off by default; surfaces/level and human decisions are recorded; G1/G2/G3 timing and UI task classification are enforced; existing projects remain compatible. |
| M23 — UX prototype workflow and validation | REQ-039, REQ-041–REQ-043 | 2 | T-085–T-087 | 5.5 days | Lite/Standard workflow creates traceable design directions, tokens and static responsive prototype; local checker distinguishes errors from warnings; anti-slop and practice templates are present. |
| M24 — UX lifecycle integration and release readiness | REQ-039–REQ-043 | 3 | T-088–T-090 | 5.5 days | Lifecycle guidance and user docs agree with tracker behavior; regression tests pass; T3 walkthrough and release evidence cover both opt-in and gate-off paths. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-083 — Add opt-in UX gate state, surfaces, levels and audited commands | change | REQ-040 | 2d | — | M22 |
| T-084 — Enforce UX timing and explicit UI task classification | change | REQ-040 | 1.5d | T-083 | M22 |
| T-085 — Create UX brief, design directions, tokens and static prototype workflow | change | REQ-039, REQ-042 | 2d | — | M23 |
| T-086 — Implement offline UX token, contrast and style/traceability checker | change | REQ-041 | 2d | T-085 | M23 |
| T-087 — Add anti-slop checklist, practice catalogue and Lite/Standard templates | doc | REQ-042, REQ-043 | 1.5d | T-085 | M23 |
| T-088 — Integrate UX gate and design rules across lifecycle and user docs | doc | REQ-039–REQ-043 | 2d | T-084, T-085, T-087 | M24 |
| T-089 — Test UX gate migration, commands and offline UX validation | test | REQ-040, REQ-041 | 2d | T-083, T-084, T-086 | M24 |
| T-090 — Run CR-010/CR-011 T3 walkthrough and prepare release evidence | test | REQ-039–REQ-043 | 1.5d | T-088, T-089 | M24 |

### Definition of done

- Each acceptance criterion is verified by focused tests or documented inspection/walkthrough.
- Projects without UX enabled retain existing behavior; projects opting in enforce the UX gate
  at the approved timing and apply only owner-selected UI surfaces.
- The default best-practice set, Anti-AI-Slop checklist, frontend stack alignment, responsive
  behavior and WCAG contrast rules are represented in artifacts and tests.
- Existing project data loads without new errors; tests, `validate`, documentation checks and
  hosted CI results are recorded.
- User-facing workflow changes update README, user guide and CHANGELOG, or explain why an
  update is not applicable.
- Every completed task has concrete evidence. No implementation starts before fresh G3 approval.
- G4 and deployment remain separate human decisions and approvals.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-014 | The optional gate accidentally blocks projects that do not opt in | Medium | High | Implementer | Test gate-off behavior and migration of legacy tracker state; verify G3 and UI-task paths in both modes. |
| R-015 | AI-generated directions still look generic or decorative | Medium | High | Product owner + implementer | Require requirement/persona/workflow rationale, established system tokens, Anti-AI-Slop checklist and owner walkthrough; do not treat automated checks as visual-quality proof. |
| R-016 | Automated contrast/token checks create false confidence or miss accessibility needs | Medium | High | Implementer | Limit blocking automation to malformed tokens and measurable contrast; retain responsive, keyboard and screen-reader review evidence. |
| R-017 | Existing open tasks have ambiguous frontend scope when UX is enabled | Medium | Medium | Product owner | Report unmarked tasks and require explicit owner classification; never infer or silently tag them. |
| R-018 | Static prototype is mistaken for runtime or performance evidence | Low | Medium | Product owner | State static-prototype limits; verify implementation and performance separately where selected by the owner. |
| R-019 | Effort or dates are interpreted as commitments | Medium | Medium | Product owner | Keep 14.5 person-days provisional, use approval-based one-week iterations, and set no calendar dates. |

### Dependencies and assumptions

- G1 BL-004 and the revised G2/ADR-008 are approved. This addendum requires a fresh G3
  request and human approval; no prior G3 approval is reused.
- UX is opt-in. When disabled, the UX process and tracker restrictions do not block G3 or
  frontend task starts. When enabled, UI tasks require explicit classification and approved UX.
- The frontend technology for each product is selected in its architecture ADR before UX
  approval is requested; the framework prototype is static HTML/CSS and has no build step.
- Schedule remains approval-based with three one-week iterations, the existing owner/assistant
  roles and the standard definition of done. Costs, calendar dates and additional staffing are
  not supplied.
- Full intake-to-release T3 walkthrough evidence is required because the change adds an
  optional lifecycle gate. Synthetic approvals are test fixtures only, never human decisions.

## CR-012 G3 plan — product-specific Copilot instructions

This addendum plans REQ-044 and REQ-045 from approved CR-012, baselined in BL-005, and the
design in [ADR-009](../adr/ADR-009-product-specific-copilot-instructions.md). The current plan
revision must be reviewed through G3; use the tracker for its approval state.

### Summary and milestones

- Six tasks, T-091–T-096, across three milestones, M25–M27.
- Provisional effort: 9.5 person-days across three one-week iterations, excluding approval and
  review wait time. No fixed dates or cost are assumed.
- Critical path: T-091 → T-093 → T-094 → T-095 → T-096 (approximately 8 person-days).
- Product owner/final approver: ScalableParimal. The AI assistant supports implementation,
  testing, documentation and evidence only after fresh G3 approval. No additional parallel
  staffing is assumed.
- Reuse the existing Python test harness, governance CI, tracker and documentation pipeline.
  This framework/tooling change has no runtime service, so no new scaffold, CI workflow or
  walking-skeleton deployment is planned.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M25 — Grounded product instructions | REQ-044 | 1 | T-091–T-092 | 3 days | A concise template and workflow guidance create product-owned instructions after G2, cite approved sources, preserve unanswered choices as open questions and protect installer ownership boundaries. |
| M26 — Freshness validation and regression | REQ-044–REQ-045 | 2 | T-093–T-094 | 4 days | Missing/stale instruction checks warn only, UX-specific checks apply only when enabled and approved, tests cover timing and installer upgrade preservation. |
| M27 — Documentation and T2 readiness | REQ-044–REQ-045 | 3 | T-095–T-096 | 2.5 days | User documentation and examples are current; a synthetic targeted walkthrough, validation, traceability and final readiness evidence are recorded. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-091 — Create product-specific instruction template with source traceability | doc | REQ-044 | 1.5d | — | M25 |
| T-092 — Integrate instruction generation and maintenance into SDLC workflows | doc | REQ-044 | 1.5d | T-091 | M25 |
| T-093 — Add warning-only missing and stale instruction checks | change | REQ-045 | 2d | T-091 | M26 |
| T-094 — Test instruction warnings and installer upgrade preservation | test | REQ-044, REQ-045 | 2d | T-092, T-093 | M26 |
| T-095 — Update user documentation and CR-012 examples | doc | REQ-044, REQ-045 | 1d | T-092, T-094 | M27 |
| T-096 — Run CR-012 T2 walkthrough and final readiness checks | test | REQ-044, REQ-045 | 1.5d | T-094, T-095 | M27 |

### Definition of done

- Product instructions are generated only after G2 and before G3, with each rule grounded in an
  approved requirement, architecture decision or ADR; unsupported conventions remain questions.
- Verified build, test and lint commands are included only after a successful run. UX instructions
  are required only when UX is enabled and approved, and are scoped to UI source paths.
- Installer tests prove `--force` upgrades do not overwrite or delete project-owned instructions.
- Missing/stale checks name their source, remain warnings, keep `validate`'s exit code unchanged,
  and never block task starts, gates or deployments.
- Existing projects preserve behavior until the applicable G3 state; tests cover missing files,
  stale files, UX-disabled behavior and UX-enabled behavior.
- Focused tests, documentation checks, `validate`, T2 walkthrough and hosted CI evidence are
  recorded. README, user guide and CHANGELOG are updated or justified.
- No implementation task starts before fresh G3 approval. G4 and deployment remain separate
  human decisions.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-020 | Generated instructions invent unsupported conventions or duplicate too much design text | Medium | High | Product owner + implementer | Require a citation for every rule, cap file length, and turn unsupported choices into open questions. |
| R-021 | File timestamps or commit history cause stale-check false positives or misses | Medium | Medium | Implementer | Prefer repository commit times, use modification time only as fallback, name the source, and keep the result warning-only. |
| R-022 | Framework upgrades overwrite or delete product-owned instruction files | Low | High | Implementer | Keep `.github/instructions/` outside the installer manifest and test a forced upgrade with existing product files. |
| R-023 | Frontend instructions apply outside the approved UI scope or are required when UX is off | Medium | High | Product owner + implementer | Generate them only after UX approval, scope `applyTo` to confirmed UI paths, and test the UX-off path. |
| R-024 | Unverified build/test commands are copied into generated guidance | Medium | Medium | Implementer | Keep the commands section empty until a successful command is recorded in task evidence. |

### Dependencies and assumptions

- G1, G2 and G3 approval states for this addendum are recorded by the tracker. Verify the
  current state before starting planned work; approval of a prior plan revision does not
  authorize this revision.
- The existing approval-based schedule, one-week iterations, team roles and standard definition of
  done are reused. Calendar dates, cost and additional capacity are not supplied.
- Product-specific instructions remain separate from framework-owned `.github/copilot-instructions.md`;
  framework installation and upgrades do not manage `.github/instructions/`.
- UX remains optional. A frontend instruction file is generated only when UX is enabled and
  approved; warning-only validation does not make UX or the instruction files a new gate.
- The change edits assistant-facing workflows, so the planned verification tier is T2. Evidence
  includes focused tests, `validate`, hosted CI and a targeted synthetic walkthrough that stops
  before a gate; fixture decisions are not human approvals.

## CR-013 G3 plan — brownfield adoption

This addendum plans REQ-046 to REQ-048 from approved CR-013, baselined in BL-006, and the design
in [ADR-010](../adr/ADR-010-brownfield-adoption.md) and
[architecture.md](../design/architecture.md). Use tracker history for this plan revision's G3
decision.

### Summary and milestones

- Nine tasks, T-097–T-105, across three one-week iterations and milestones M28–M30.
- Provisional effort: 11.5 person-days, excluding approval and review wait time. Schedule is
  approval-based; no fixed dates or cost are assumed.
- Critical path: T-097 → T-099 → T-100 → T-101 → T-102 → T-105 (approximately 7.5 person-days).
- Product owner/final approver: ScalableParimal. The AI assistant supports implementation,
  testing, documentation and evidence only after fresh G3 approval. Additional capacity is
  unknown; estimates are not staffing or date commitments.
- Reuse the existing Python test harness, governance CI, tracker and documentation pipeline.
  This framework/tooling change has no runtime service, so no new scaffold, CI workflow or
  walking-skeleton deployment is planned.
- The approved backlog was reconciled to GitHub Project 5 after a dry run and explicit
  confirmation. A follow-up dry run reported zero pending changes.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M28 — Brownfield adoption and safe installation | REQ-046–REQ-048 | 1 | T-097–T-100 | 5 days | Brownfield state, contained configurable paths, clean-commit baseline capture, safe installer merge, evidence-based discovery and workflow routing are implemented. |
| M29 — Brownfield verification, pilot and readiness | REQ-046–REQ-048 | 2 | T-101, T-102, T-104 | 3.5 days | Tracker and installer regressions pass; the synthetic adoption scenario and user documentation are ready. |
| M30 — Pilot validation and T3 readiness | REQ-046–REQ-048 | 3 | T-103, T-105 | 3 days | Pilot dry-run and disposable-clone adoption are evidenced; the synthetic T3 walkthrough and final G4 readiness evidence are complete. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-097 — Add brownfield tracker mode, configurable paths and G1 commit capture | change | REQ-046, REQ-048 | 1.5d | — | M28 |
| T-098 — Add safe adopt installer with marker merge and dry-run preflight | change | REQ-048 | 1.5d | T-097 | M28 |
| T-099 — Add evidence-based current-state template and adoption workflow | doc | REQ-046, REQ-047 | 1.5d | T-097 | M28 |
| T-100 — Route brownfield projects through status and start workflows | change | REQ-046, REQ-048 | 0.5d | T-097, T-099 | M28 |
| T-101 — Test brownfield state, path containment, baseline capture and installer safety | test | REQ-046–REQ-048 | 1.5d | T-097–T-100 | M29 |
| T-102 — Create synthetic brownfield sample for adoption walkthrough | test | REQ-046–REQ-048 | 1d | T-099, T-101 | M29 |
| T-103 — Validate pilot install dry-run and disposable-clone adoption | test | REQ-046–REQ-048 | 1.5d | T-098, T-099, T-101 | M30 |
| T-104 — Update adoption documentation, examples and changelog | doc | REQ-046–REQ-048 | 1d | T-098–T-100 | M29 |
| T-105 — Complete T3 adoption walkthrough and G4 readiness evidence | test | REQ-046–REQ-048 | 1.5d | T-101–T-104 | M30 |

### Definition of done

- REQ-046–REQ-048 acceptance criteria are verified with focused tests, inspection or recorded
  demonstrations. Existing greenfield projects remain backward compatible.
- Brownfield adoption preserves product source paths and contents. Path escapes are rejected;
  malformed instruction markers fail before any installer writes; dry-run is read-only.
- G1 baseline capture records the exact clean-tree commit SHA. Dirty or non-Git repositories
  fail explicitly without the assistant committing, stashing or discarding user changes.
- Discovery statements cite repository paths, unobserved facts remain open questions, and
  proposed commands are not described as verified until run successfully with evidence.
- The real pilot is limited to `install.py --adopt --dry-run`. Full adoption is performed only
  on a disposable clone; no write or commit to the real pilot is authorized by this plan.
- Focused tracker, installer and documentation tests, `validate`, hosted governance CI and the
  T3 adopt-to-release walkthrough are recorded. Synthetic fixture decisions are labelled and
  never treated as human approvals.
- README, user guide and CHANGELOG describe the feature or document why an update is not needed.
  Each completed task has concrete verification evidence.
- No implementation task starts before fresh G3 approval. G4 and deployment remain separate
  human decisions.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-025 | Configurable paths are applied inconsistently across tracker commands | Medium | High | Implementer | Centralize path resolution; test `trace`, `validate`, reports and requirement commands against custom roots and defaults. |
| R-026 | Installer merge damages product-owned instructions or partially writes on invalid markers | Low | High | Implementer | Preflight every target before writes; fail closed on malformed/duplicate markers; test idempotency and byte-preservation outside markers. |
| R-027 | The existing-code baseline includes uncommitted work or records the wrong commit | Medium | High | Product owner + implementer | Require a clean Git worktree at G1 request, capture one immutable SHA, and bind it to the request and baseline manifest. |
| R-028 | Discovery infers conventions that are not supported by repository evidence | Medium | High | Product owner | Cite every finding, mark unknowns as open questions, and review the current-state report and generated instructions before G1. |
| R-029 | Pilot evidence exposes private product information or changes the real repository | Low | High | Product owner + implementer | Keep pilot identity and source details out of this public repository; run only a dry-run on the real pilot and use a disposable clone for adoption. |

### Dependencies and assumptions

- G1 BL-006 and G2 are approved for CR-013. This plan requires a fresh G3 request and human
  approval; previous G3 approval does not authorize implementation.
- The user selected three one-week iterations, approval-based scheduling, the standard definition
  of done, and the existing team roles. Calendar dates, cost and additional capacity are unknown.
- Phase 1 excludes Azure DevOps integration, right-sized gates, gradual requirements, and
  multi-developer tracker state; those require later change requests.
- The existing Python test harness and governance CI are reused. No new runtime or cloud
  deployment is required.
- Pilot validation follows the CR-013 authorization: real-repository dry-run only, with full
  adoption isolated to a disposable clone. Any future write to the real pilot requires separate
  explicit approval.
- T3 is required because adoption adds a lifecycle entry path and changes the G1 artifact set.
  The walkthrough covers adopt-to-release on a synthetic existing-code sample; synthetic
  decisions cannot approve this project's gates.

## CR-014 G3 plan — brownfield changes and verification

This addendum plans REQ-049 to REQ-052 from approved CR-014, baselined in BL-007, and the G2
design in [ADR-011](../adr/ADR-011-brownfield-change-workflows-and-verification.md) and
[architecture.md](../design/architecture.md), section 19. This plan needs a fresh G3 approval;
the previous G3 approval does not authorize implementation.

### Summary and milestones

- Ten tasks, T-106–T-115, across three one-week iterations and milestones M31–M33.
- Provisional effort: 13.5 person-days, excluding approval and review wait time. Schedule is
  approval-based; no fixed dates or cost are assumed.
- Critical path: T-109 → T-110 → T-111 → T-112 → T-114 → T-115 (approximately 8.5 person-days).
- Product owner/final approver: ScalableParimal. The AI assistant supports implementation,
  testing, documentation and evidence only after fresh G3 approval. Additional capacity is
  unknown; estimates are not staffing or date commitments.
- Reuse the existing Python test harness, governance CI, tracker and documentation pipeline.
  This framework/tooling change adds no runtime service, so no new scaffold, CI workflow or
  walking-skeleton deployment is planned. All tasks are non-UI; the optional UX gate is off.
- The authorized Project sync completed after retrying a partial sync; a follow-up dry run showed
  zero pending changes.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M31 — Change impact and incremental requirements | REQ-049–REQ-050 | 1 | T-106–T-108 | 4 days | Change/fix impact and gate reuse are explicit; incremental requirement changes preserve field-level history and create a fresh G1 baseline; focused regressions pass. |
| M32 — Configured verification and authorization | REQ-051–REQ-052 | 2 | T-109–T-112 | 5 days | CLI-managed command entries validate; user-initiated execution follows the approved authorization, timeout, no-shell and redacted-evidence rules; focused tests pass. |
| M33 — Integration, documentation, and release readiness | REQ-049–REQ-052 | 3 | T-113–T-115 | 4.5 days | Existing test suites map to requirements/tasks; workflows and user documentation are current; CR-014 T3 walkthrough and G4 readiness evidence are complete. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-106 — Implement change impact assessment and affected-gate reuse | change | REQ-049 | 1d | — | M31 |
| T-107 — Enforce incremental requirement edits, revisions, and G1 recapture | change | REQ-050 | 1.5d | T-106 | M31 |
| T-108 — Test change impact, gate reuse, and incremental G1 integrity | test | REQ-049–REQ-050 | 1.5d | T-106, T-107 | M31 |
| T-109 — Add CLI-managed verification command registry and validation | change | REQ-052 | 1d | — | M32 |
| T-110 — Enforce session-bound command and fresh scope authorization | change | REQ-051–REQ-052 | 1.5d | T-109 | M32 |
| T-111 — Run authorized argv commands with bounded timeouts and redacted evidence | change | REQ-051–REQ-052 | 1d | T-109, T-110 | M32 |
| T-112 — Test registry validation, authorization, execution, timeout, and redaction | test | REQ-051–REQ-052 | 1.5d | T-109–T-111 | M32 |
| T-113 — Map existing test suites to requirements and planned tasks | change | REQ-051 | 1d | T-106, T-109 | M33 |
| T-114 — Update change workflows, templates, user docs, and product instructions | doc | REQ-049–REQ-052 | 1.5d | T-106, T-107, T-109–T-111, T-113 | M33 |
| T-115 — Run CR-014 T3 walkthrough and prepare G4 readiness evidence | test | REQ-049–REQ-052 | 2d | T-108, T-112–T-114 | M33 |

### Definition of done

- REQ-049–REQ-052 acceptance criteria are verified with focused tests and evidence mapped to
  the requirements and tasks. Existing product test files are not moved or rewritten.
- Change impact is recorded from affected requirements, design, plan, operational impact and
  risks—not diff size. Gate reuse is allowed only when approved artifacts and relevant risks
  are unchanged; uncertain impact is treated as affected. G4 and deployment remain human decisions.
- Requirement edits are authorized by an approved CR, limited to its scope, recorded as
  field-level revisions, and baselined through a new G1 approval before linked work proceeds.
- Named verification commands are CLI-managed structured argv entries with repository-contained
  working directories and timeouts from 1 to 3600 seconds. Commands are never run automatically
  or through a shell; first-run authorization is session-bound to the command/configuration and
  repository, and side-effectful or unknown commands require fresh scope authorization.
- Verification evidence distinguishes proposed, unrun, skipped, unsupported, failed and
  successful tests. It records concise redacted results without retaining raw output or secret
  environment values by default.
- Focused tests, `python sdlc/tools/sdlc.py validate`, existing governance CI and the T3 walkthrough
  are recorded. README, user guide and CHANGELOG describe the changes or evidence why updates are
  unnecessary; each completed task has concrete verification evidence.
- No implementation task starts before fresh G3 approval. G4 and deployment remain separate
  human decisions.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-030 | Impact analysis incorrectly reuses a gate whose evidence or risk changed | Medium | High | Product owner + implementer | Record affected artifacts and risks; treat uncertain impact as affected; test gate ordering and approval-hash integrity. |
| R-031 | Incremental edits omit history or alter requirements outside the approved CR | Medium | High | Implementer | Enforce CR scope, field-level revisions and immutable G1 snapshots; test both permitted and rejected edits. |
| R-032 | Invalid command configuration causes unsafe execution or escapes the repository | Medium | High | Implementer | Validate argument arrays, platform variants, working-directory containment and timeout bounds; invoke without a shell. |
| R-033 | Authorization becomes stale or too broad for a side-effectful command | Medium | High | Product owner + implementer | Bind authorization to the exact configuration and repository for one session; require fresh scope authorization for write, network, credential or unknown effects. |
| R-034 | Command evidence leaks sensitive output or overstates test coverage | Low | High | Implementer | Redact concise results, omit raw output and secret values by default, map tests to requirements, and report skips/unrun/failures distinctly. |

### Dependencies and assumptions

- G1 BL-007 and G2 are approved for CR-014. A fresh G3 request and human approval are required
  before implementation.
- The owner reviewed and approved the refreshed product-specific instructions and retained the
  prior planning assumptions: three one-week iterations, approval-based scheduling, the standard
  definition of done and the existing team roles. Calendar dates, cost and additional capacity
  remain unknown.
- The existing Python test harness, governance CI and docs pipeline are reused. No new runtime,
  cloud deployment or UI work is proposed.
- The user-authorized GitHub Project sync for M31–M33 and T-106–T-115 completed; the final dry run
  reported zero pending changes.

## CR-015 G3 plan - brownfield impact, integrations, and parallel delivery

This addendum plans REQ-053 through REQ-055 from approved CR-015, baselined in BL-008, and the
G2 design in [ADR-012](../adr/ADR-012-brownfield-impact-integrations-and-parallel-delivery.md)
and [architecture.md](../design/architecture.md), section 20. CR-015 received G1/G2/G3 approvals
and tasks T-116–T-126 are complete. Those decisions do not authorize CR-016 implementation.

### Summary and milestones

- Eleven tasks, T-116–T-126, across three one-week iterations and milestones M34–M36.
- Provisional effort: 19.5 person-days, excluding approval and review wait time. Schedule is
  approval-based; no fixed dates, cost, or additional capacity are assumed.
- Critical path: T-122 → T-123 → T-124 → T-125 → T-126 (approximately 9.5 person-days).
- Product owner/final approver: ScalableParimal. The AI assistant supports implementation,
  testing, documentation, and evidence only after fresh G3 approval.
- Reuse the existing Python test harness, governance CI, tracker, and documentation pipeline.
  This framework/tooling change adds no runtime service, so no new scaffold, CI workflow, or
  walking-skeleton deployment is planned. All tasks are non-UI; the optional UX gate is off.
- The authorized GitHub Project sync for M34–M36 and T-116–T-126 completed, including an
  authorized follow-up updating seven task issue bodies with dependency issue references. The
  final dry run reported zero creates, updates, closes, reopens, or Project-field changes. The
  approved initial preview also reopened #151 (REQ-044) and M25 to reflect T-124's instruction
  maintenance scope.
- The tracker records the CR-015 G3 approval. The refreshed
  [.github/instructions/product.instructions.md](../../.github/instructions/product.instructions.md)
  for CR-016 requires owner review before requesting the new G3.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M34 — Impact analysis and external evidence | REQ-053–REQ-054 | 1 | T-116–T-119 | 6.5 days | Impact reports link candidate code and tests to repository evidence, preserve the owner-confirmed boundary, and remain read-only; CI evidence references preserve source, revision, and observed/unverified provenance. |
| M35 — Issue import and safe tracker reconciliation | REQ-054–REQ-055 | 2 | T-120–T-123 | 8 days | Selected GitHub issues are previewed and imported idempotently without source writes; parallel tracker changes merge only when unambiguous and preserve identifiers, traceability, and audit history. |
| M36 — Integration, documentation, walkthrough, and readiness | REQ-053–REQ-055 | 3 | T-124–T-126 | 5 days | Workflows and user documentation match the approved design; T2 adopted-project and two-worktree walkthroughs, validation, traceability, and G4 readiness evidence are recorded. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-116 — Extend cr impact with evidence-linked code and test candidates | change | REQ-053 | 1.5d | — | M34 |
| T-117 — Test impact evidence, path boundaries, and read-only behavior | test | REQ-053 | 1.5d | T-116 | M34 |
| T-118 — Add CLI-managed external CI evidence references | change | REQ-054 | 2d | — | M34 |
| T-119 — Test evidence provenance, revisions, and unverified states | test | REQ-054 | 1.5d | T-118 | M34 |
| T-120 — Add preview-first GitHub issue import to local work items | change | REQ-054 | 2d | — | M35 |
| T-121 — Test issue import identity, idempotency, and no-write behavior | test | REQ-054 | 1.5d | T-120 | M35 |
| T-122 — Add conflict-safe Git tracker reconciliation | change | REQ-055 | 2d | — | M35 |
| T-123 — Test parallel worktree reconciliation and audit preservation | test | REQ-055 | 2.5d | T-122 | M35 |
| T-124 — Update workflows, product instructions, user docs, and changelog | doc | REQ-044, REQ-053–REQ-055 | 1.5d | T-117, T-119, T-121, T-123 | M36 |
| T-125 — Complete CR-015 T2 adopted-project and two-worktree walkthrough | test | REQ-053–REQ-055 | 2d | T-124 | M36 |
| T-126 — Run final validation, traceability, and G4 readiness checks | test | REQ-053–REQ-055 | 1.5d | T-125 | M36 |

### Definition of done

- REQ-053–REQ-055 acceptance criteria are verified with focused tests, inspection, or recorded
  demonstrations. Existing product test files and source structure are not moved or rewritten.
- Impact output labels code and test matches as candidates, identifies missing evidence and
  unresolved scope, and never runs discovered product commands. Owners confirm actual impact.
- External CI references record source, revision, and observed or unverified provenance; links
  alone do not count as framework-verified test evidence. No automatic log or artifact fetching
  is introduced.
- GitHub issue import is limited to explicitly selected issues, previews local mappings before
  confirmation, preserves `owner/repo#number` separately from managed issue mappings, and does
  not write to source issues. Repeated imports do not create duplicates.
- Tracker reconciliation preserves append-only history, approvals, identifiers, and independent
  work; conflicts stop for human resolution. No record is silently discarded or automatically
  renumbered, and no approval is synthesized.
- Focused tests, `python sdlc/tools/sdlc.py validate`, existing governance CI, and the CR-015 T2
  walkthrough are recorded, with failures, skips, unsupported checks, and unrun commands reported
  distinctly. README, user guide, and CHANGELOG describe user-facing changes or evidence why an
  update is not needed. Each completed task has concrete verification evidence.
- The owner reviews the refreshed product-specific instructions before G3. No implementation
  task starts before fresh G3 approval; G4 and deployment remain separate human decisions.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-035 | Candidate matches are mistaken for confirmed code impact or a complete regression scope | Medium | High | Product owner + implementer | Cite repository evidence, label candidates, report missing evidence, and require owner confirmation of scope. |
| R-036 | External CI links are mistaken for verified results or disclose sensitive evidence | Medium | High | Product owner + implementer | Record provenance and revision only; do not fetch raw logs or store credentials; distinguish linked evidence from framework-verified checks. |
| R-037 | Issue import duplicates local work or modifies the source issue | Low | High | Implementer | Preview selected identities and mappings, require explicit confirmation, preserve source identity, and test idempotency and no-write behavior. |
| R-038 | Parallel tracker reconciliation loses work, audit history, or human decisions | Medium | High | Implementer | Use a conflict-checked merge, preserve append-only history and identifiers, and stop for human resolution of ambiguity. |
| R-039 | A stale G3 approval is treated as authorization for CR-015 | Low | High | Product owner + implementer | Bind a fresh G3 request to the CR-015 delivery plan and traceability; verify reviewed artifacts and wait for human approval before implementation. |

### Dependencies and assumptions

- G1 BL-008 and the CR-015 G2 design are approved. G1 and G2 are reused for this plan; CR-014's
  earlier G3 approval does not cover this changed plan or its risks.
- The user selected three one-week iterations, approval-based scheduling, the standard definition
  of done, and the existing team roles. Calendar dates, cost, and additional capacity remain
  unknown; estimates exclude approval and review wait time.
- CR-015 is baselined in BL-008 and its G1/G2/G3 approvals are complete. CR-016 is baselined in
  BL-009 with G1 and G2 approved; its affected G3 remains pending.
- The existing Python test harness, governance CI, tracker, and documentation pipeline are reused.
  No new runtime, cloud deployment, or UI work is proposed.
- The authorized Project sync, including the follow-up issue-body updates, completed; the final
  dry run reported zero pending changes. No further external sync is planned unless tracker
  state changes.

## CR-016 G3 plan - audit-event preservation and evidence correction

This addendum plans the approved CR-016 clarification to REQ-055, baselined in BL-009, and the
G2 design in [ADR-013](../adr/ADR-013-preserve-audit-event-multiplicity.md) and
[architecture.md](../design/architecture.md), section 21. G1, G2, and fresh G3 approvals for
CR-016 are recorded in the tracker. T-127 through T-130 are complete. Hosted governance CI and
a fresh G4 decision remain separate release prerequisites.

### Summary and milestone

- Four tasks, T-127–T-130, in one approval-based one-week iteration and milestone M37.
- Provisional effort: 4.5 person-days, excluding approval and review wait time. T-127 has a
  one-day planning estimate in this document; the tracker task was created without an estimate.
- Critical path: T-127 → T-128 → T-129 → T-130 (approximately 4.5 person-days).
- No target date, cost, or additional team capacity is assumed. The product owner/final approver
  remains ScalableParimal; work is non-UI and requires no new runtime, cloud service, or CI system.
- The owner reviewed the refreshed product-specific instructions; that review is included in the
  G3 request evidence.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M37 — CR-016 audit integrity and release readiness | REQ-055 | 1 | T-127–T-130 | 4.5 days | Every appended audit occurrence survives reconciliation; unit and real two-worktree tests pass; affected documentation and release evidence are current; validation and traceability are recorded. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-127 — BUG-008 Preserve repeated audit events during reconciliation | bug | REQ-055 | 1d (proposed; not recorded on tracker task) | — | M37 |
| T-128 — Test REQ-055 repeated audit-event preservation across worktrees | test | REQ-055 | 1.5d | T-127 | M37 |
| T-129 — Update CR-016 delivery and release evidence | doc | REQ-055 | 1d | T-128 | M37 |
| T-130 — Run CR-016 verification and prepare readiness evidence | test | REQ-055 | 1d | T-129 | M37 |

### Definition of done

- The common history prefix appears once, and every event occurrence appended by either
  worktree remains present, including identical records. Content equality alone never causes
  deduplication; duplicate-looking records are acceptable.
- The focused regression and a real two-worktree CLI test cover identical records repeated in
  one branch and independently present in both branches. Existing conflict and approval-scope
  safeguards remain intact.
- Test plan, test report, release notes, changelog, and the No-go review reflect current evidence.
  Correct stale CR-015 gate-status text without editing BL-008 or BL-009 snapshots.
- Run the tracker suite, documentation suite, tracker validation, traceability, and whitespace
  checks; report the focused pre-fix failure and all post-fix results distinctly. Hosted
  governance CI must later pass on the final reviewed commit before G4.
- The owner reviews the refreshed product instructions before the G3 request. No implementation
  starts before fresh G3 approval; G4 and deployment remain separate human decisions.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-040 | Identical event content is incorrectly collapsed again | Medium | High | Implementer | Preserve occurrences without content-based deduplication; test same-branch and cross-worktree duplicates. |
| R-041 | Duplicate-looking records are mistaken for accidental corruption | Medium | Medium | Product owner | Document that they represent distinct appended occurrences and are retained intentionally. |
| R-042 | A fix changes approval conflict behavior | Low | High | Implementer | Retain approval-scope conflict checks and run existing conflict regression tests. |
| R-043 | Stale CR-015 status text or protected baseline artifacts are mishandled | Medium | High | Product owner + implementer | Update only approved scope, preserve immutable BL-008/BL-009 snapshots, and review hashes before each gate. |
| R-044 | Release evidence or hosted CI is attributed to the wrong candidate commit | Medium | High | Product owner | Verify hosted `headSha` against the reviewed commit and keep G4/deployment approval separate. |

## CR-017 G3 plan — reference design intake for UX prototypes

This plan covers approved CR-017, baselined in [BL-010](../requirements/baselines/BL-010/manifest.json),
and the approved G2 design in [ADR-008](../adr/ADR-008-opt-in-ux-design-and-prototype.md),
[ADR-014](../adr/ADR-014-reference-design-intake-for-ux-prototypes.md), and
[architecture.md](../design/architecture.md), section 16. G1 and G2 are approved; the previous
G3 approval predates CR-017 and must be requested again after this plan and traceability are
reviewed. Production implementation tasks remain blocked until fresh G3 approval.

### Planning assumptions and summary

- Target release: v1.10.0; approval-based schedule with no committed calendar dates.
- Three one-week iterations/milestones, M38–M40. Calendar dates and effort remain provisional.
- Team: ScalableParimal is product owner/final approver; one framework maintainer/implementer
  with AI assistance; no additional team capacity is assumed.
- Nine tasks, T-132–T-140, with 12.5 provisional person-days of effort, excluding approval and
  review wait time.
- Critical dependency path: T-132 → T-134 → T-138 → T-139 → T-140 (7.5 person-days on the
  dependency graph; the single-maintainer schedule is estimated at approximately three weeks).
- Existing project scaffold, standard-library test harness, CI and release infrastructure are
  already present; this change does not add duplicate setup or a new runtime dependency.
- The live GitHub Project sync is pending owner review. Its preview creates three milestones and
  10 issue/project records (REQ-056 and T-132–T-140), updates 12 existing issues, adds 10
  hierarchy links and sets 73 project fields. It would also reopen five existing issues,
  including completed milestones M23 and M25; no live write was authorized. Review this preview
  before a later sync attempt. The tracker remains authoritative.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M38 — CR-017 reference registry and CLI | REQ-056 | 1 | T-132–T-133 | 3 days | Offline reference index and registration command work; schema, duplicate IDs, required metadata and repository-contained paths are covered by tests. |
| M39 — CR-017 UX validation and workflow | REQ-039, REQ-041, REQ-042, REQ-056 | 2 | T-134–T-136 | 5 days | Offline UX checks enforce reference metadata and prototype resource rules; workflow and templates describe intake, fidelity and owner authorization. |
| M40 — CR-017 integration and readiness | REQ-039, REQ-041, REQ-042, REQ-044, REQ-045, REQ-056 | 3 | T-137–T-140 | 4.5 days | Product instructions are refreshed and owner-reviewed; user documentation and offline walkthrough/tests are complete; verification and traceability evidence is ready for G3. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-132 — Implement offline UX reference registry and `ux reference add` CLI | change | REQ-056 | 2d | — | M38 |
| T-133 — Test REQ-056 registry registration, schema and path safety | test | REQ-056 | 1d | T-132 | M38 |
| T-134 — Extend `ux check` for reference metadata, prototype network use and coverage | change | REQ-041, REQ-056 | 2d | T-132 | M39 |
| T-135 — Test REQ-041/REQ-056 licence, path, size, network and coverage checks | test | REQ-041, REQ-056 | 1.5d | T-134 | M39 |
| T-136 — Update UX workflow and templates for reference intake, strict direction and fidelity | doc | REQ-039, REQ-042, REQ-056 | 1.5d | T-132 | M39 |
| T-137 — Refresh product-specific instructions from approved UX design and record owner review | doc | REQ-044, REQ-045, REQ-056 | 1d | T-136 | M40 |
| T-138 — Document reference workflow and CLI in user-facing docs and changelog | doc | REQ-039, REQ-056 | 1d | T-132, T-134, T-136 | M40 |
| T-139 — Run REQ-056 offline sample walkthrough and end-to-end regression tests | test | REQ-039, REQ-041, REQ-042, REQ-056 | 1.5d | T-133, T-135, T-137, T-138 | M40 |
| T-140 — Complete CR-017 verification, traceability and G3 readiness evidence | test | REQ-039, REQ-041, REQ-042, REQ-056 | 1d | T-139 | M40 |

### Definition of done

- Registration uses the central JSON index and local assets, rejects invalid or unsafe paths,
  and makes no network requests. Stable IDs are unique and are not reused.
- UX checks run offline and cover reference provenance, licence/fidelity, missing paths, the
  5 MB warning, prototype network resources, and requirement/screen coverage without weakening
  existing token, contrast or traceability checks.
- Tests cover valid and invalid registration, strict/adapt licence errors, inspiration warnings,
  network-resource errors, coverage warnings, and valid offline references.
- The workflow, UX templates, product-specific instructions, user documentation and changelog
  are updated. The owner reviews the product-specific instructions before G3 is requested.
- A synthetic local walkthrough exercises owner-supplied template, URL-snapshot fixture and
  screenshot references without fetching a real website or executing imported content.
- Standard definition of done applies: reviewed/merged code, passing local and CI tests,
  acceptance criteria verified, documentation updated, no new lint/security warnings, and
  task evidence recorded. Verification reports warnings and unrun commands distinctly.
- Run the focused and full tracker/documentation tests, tracker validation, traceability
  generation, and whitespace checks. Hosted governance CI on the final reviewed commit and
  G4/deployment approvals remain separate prerequisites.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-045 | A reference is reused without permission or its licence is misunderstood | Medium | High | Product owner | Record source and licence/permission; require owner confirmation for strict/adapt reuse; state that metadata is not legal advice. |
| R-046 | Hostile reference content is executed or treated as instructions | Medium | High | Implementer | Capture only a specifically authorized raw document; do not follow redirects, fetch subresources, execute scripts or obey imported instructions. |
| R-047 | A malformed index or unsafe path escapes the reference folder or drops another record | Medium | High | Implementer | Validate schema and containment, preserve entries, write updates atomically, and test traversal/duplicate-ID cases. |
| R-048 | Reference assets create unexpected repository growth | Medium | Medium | Product owner | Warn above 5 MB per reference folder and recommend Git LFS or recorded external storage; do not impose an unapproved hard limit. |
| R-049 | Sync reopens completed or unrelated GitHub items | Medium | Medium | Product owner | Do not run live sync until the owner reviews the full preview; reconcile M23/M25 state before authorizing any reopens. |

### Traceability and sync status

The approved requirements are REQ-039, REQ-041, REQ-042 and REQ-056; the product-instruction
refresh also supports REQ-044 and REQ-045. The generated traceability report maps these
requirements to T-132–T-140. GitHub synchronization remains pending because the owner declined
the current preview; no GitHub write has been performed for these milestones/tasks. A later sync
requires a fresh preview and explicit owner confirmation.

## CR-018 G3 plan — Business Analyst requirements workspace

This addendum plans [approved CR-018](../requirements/changes/CR-018.md), baselined in
[BL-011](../requirements/baselines/BL-011/manifest.json), and the approved design in
[ADR-015](../adr/ADR-015-business-analyst-requirements-workspace.md) and
[architecture.md](../design/architecture.md), section 22. G1 and G2 are approved. The prior G3
approval predates this plan and does not authorize implementation; a fresh G3 request and human
approval are required first.

### Planning context and summary

- Approval-based schedule with no fixed calendar date. The owner selected four one-week
  iterations grouped into three logical milestones; all eight Must requirements ship together.
- Team: ScalableParimal is BA/product owner and final approver; one framework maintainer is
  assumed for implementation, with reviewer availability as supplied. No additional capacity is
  assumed.
- Fourteen tasks, T-141–T-154, with 18 provisional person-days of effort, excluding approval and
  review wait time.
- Critical dependency path: T-141 → T-146 → T-147 → T-150 → T-151 → T-152 → T-153 → T-154
  (approximately 9.5 person-days). The single-maintainer resource-loaded estimate is 18
  person-days across four iterations.
- The existing standard-library tracker, test harness, governance CI, documentation pipeline and
  project scaffold are reused. No new runtime dependency, cloud service or UI work is proposed.
- The owner must review the refreshed product-specific instructions before G3 is requested.
  Implementation remains blocked until fresh G3 approval.

### Milestones and iterations

| Milestone | Scope | Iterations | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M41 — CR-018 requirement state, ownership and change controls | REQ-057, REQ-058, REQ-061, REQ-062 | 1–2 | T-141–T-145 | 6 days | Legacy records remain readable; maturity, endorsement and triage transitions are explicit; only affected or unresolved work pauses; focused regression tests cover the guards. |
| M42 — CR-018 discussion rounds and clarification records | REQ-058–REQ-060, REQ-063 | 2–3 | T-146–T-150 | 7 days | Linked Q/D records, blocking-question checks, immutable round comparisons and separate clarification addenda are covered by tests. |
| M43 — CR-018 business reporting and integrated readiness | REQ-057–REQ-064 | 4 | T-151–T-154 | 5 days | Business diff uses approved evidence; proposal and user-facing documentation are current; synthetic walkthrough, validation and G3 readiness evidence are recorded. |

| Iteration | Milestone focus | Estimate | Tasks | Exit |
|---|---|---:|---|---|
| 1 | M41 — requirement records and core transitions | 4.5 days | T-141–T-144 | Requirement metadata, maturity, owner endorsements, triage and affected-work handling are implemented. |
| 2 | M41 completion and M42 foundations | 4 days | T-145–T-147 | State/gate regression tests pass; linked question and decision records exist; G1 rejects blocking questions and unagreed in-scope requirements. |
| 3 | M42 — rounds, addenda and coverage | 4.5 days | T-148–T-150 | Immutable round snapshots and clarification addenda are implemented and covered by focused tests. |
| 4 | M43 — reporting and readiness | 5 days | T-151–T-154 | Business-readable diffs, refreshed proposal/docs, T3 walkthrough and final G3 evidence are complete. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-141 — Extend requirement records for maturity, deferral, owners and endorsements | change | REQ-058, REQ-061 | 0.5d | — | M41 |
| T-142 — Implement maturity transitions and owner endorsement validation | change | REQ-058, REQ-061 | 1.5d | T-141 | M41 |
| T-143 — Add BA change-request triage states and disposition handling | change | REQ-062 | 1d | T-141 | M41 |
| T-144 — Retain the effective baseline and pause only affected or unresolved work | change | REQ-057 | 1.5d | T-143 | M41 |
| T-145 — Test REQ-057/058/061/062 legacy state, G1 eligibility and work guards | test | REQ-057, REQ-058, REQ-061, REQ-062 | 1.5d | T-142, T-144 | M41 |
| T-146 — Add CLI-managed question and decision records with stable requirement links | change | REQ-059 | 1.5d | T-141 | M42 |
| T-147 — Enforce blocking-question and maturity checks at G1 | change | REQ-058, REQ-059 | 1d | T-142, T-146 | M42 |
| T-148 — Capture immutable discussion-round bundles and readable comparisons | change | REQ-060 | 1.5d | T-146 | M42 |
| T-149 — Add approved clarification-addendum registry and CLI | change | REQ-063 | 1.5d | T-143 | M42 |
| T-150 — Test Q/D linkage, blocking questions, round snapshots and clarification immutability | test | REQ-059, REQ-060, REQ-063 | 1.5d | T-147, T-148, T-149 | M42 |
| T-151 — Add deterministic stakeholder-readable baseline diff format | change | REQ-064 | 1d | T-150 | M43 |
| T-152 — Update BA workflows, templates, user documentation and changelog | doc | REQ-057–REQ-064 | 1.5d | T-150, T-151 | M43 |
| T-153 — Run CR-018 synthetic multi-round and change-management walkthrough | test | REQ-057–REQ-064 | 1.5d | T-145, T-150, T-151, T-152 | M43 |
| T-154 — Complete CR-018 validation, traceability and G3/G4 readiness evidence | test | REQ-057–REQ-064 | 1d | T-153 | M43 |

### Definition of done

- Every acceptance criterion for REQ-057–REQ-064 is verified by focused tests or documented
  inspection/demonstration evidence; all eight Must requirements are delivered together.
- Legacy tracker state remains readable without rewrite-on-load. Approved G1 snapshots remain
  immutable, draft discussion rounds remain distinct from baselines, and clarification addenda
  never modify approved SRS/register content.
- Tests cover maturity and endorsements, blocking/non-blocking questions, round comparisons,
  triage and disposition rules, affected-work pausing, clarification immutability, deterministic
  business summaries and legacy-state compatibility.
- The business proposal, BA workflow/templates, README or user guide, and CHANGELOG describe the
  approved scope and current plan; the owner reviews product-specific instructions before G3.
- The synthetic T3 walkthrough demonstrates multiple discussion rounds, endorsements, G1,
  post-baseline triage, affected versus unrelated work, clarification addenda, and business diffs.
- Reuse the existing test harness and CI; run relevant tests, tracker validation, traceability
  generation and whitespace checks. Report warnings, failures and unrun checks distinctly.
- Standard definition of done applies: reviewed code, passing local/CI tests, verified criteria,
  updated docs, no new lint/security warnings, and evidence on completed tasks.
- No implementation task starts before fresh G3 approval. G4 and deployment remain separate
  human decisions.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-050 | Legacy requirement/CR records break when new fields and states are introduced | Medium | High | Implementer | Preserve safe defaults without rewriting on load; test representative legacy and malformed fixtures. |
| R-051 | Stakeholder endorsements are mistaken for formal G1 approval | Medium | High | Product owner + implementer | Keep endorsement records separate from gate decisions and test the human-only G1 boundary. |
| R-052 | Work guards either pause unrelated work or allow affected work to proceed | Medium | High | Product owner + implementer | Fail closed on unknown impact, require owner confirmation for unrelated status, and test affected/unaffected cases. |
| R-053 | Discussion or clarification records mutate approved content or escape repository boundaries | Low | High | Implementer | Use distinct IDs and paths, integrity checks, atomic writes and no-write/containment tests. |
| R-054 | Proposal, instructions or GitHub projection drift from the approved CR-018 plan | Medium | Medium | Product owner | Refresh proposal/docs from BL-011 and ADR-015, require owner review, and reconcile GitHub only through preview plus explicit confirmation. |

### Dependencies, traceability and sync

- CR-018 requirements REQ-057–REQ-064 are approved in BL-011; architecture section 22 and
  ADR-015 are G2-approved. This plan does not authorize code changes or deployment.
- The final tracker dry run after the owner-authorized GitHub sync reported zero pending changes.
  Milestones M41–M43 and tasks T-141–T-154 are mapped to REQ-057–REQ-064 in
  [traceability.md](../pm/traceability.md).
- `validate` reports legacy warnings for D-001 and D-002, which have no recorded requirement
  baseline. Proposal coverage for REQ-057–REQ-064 is included in this planning addendum and the
  proposal refresh is part of T-152; no unsupported schedule, cost or impact is inferred.
- The owner reviews this plan and
  [product.instructions.md](../../.github/instructions/product.instructions.md) before the fresh
  G3 request. G3 approval remains human-only.

## CR-019 G3 plan — Export-first client handover

This addendum plans [approved CR-019](../requirements/changes/CR-019.md), baselined in
[BL-012](../requirements/baselines/BL-012/manifest.json), against the proposed handover design
in [architecture.md](../design/architecture.md), section 23, and
[ADR-016](../adr/ADR-016-export-first-client-handover.md). G1 and G2 are approved. The earlier
G3 approval predates this plan and does not authorize implementation; a fresh G3 request and
human approval are required.

### Planning context and summary

- Approval-based schedule with no committed calendar date. The owner selected three one-week
  iterations; estimates are provisional person-days, not calendar or cost commitments.
- Team: one developer; Parimal Shere is product owner and approver. No additional reviewer
  capacity or availability is assumed.
- Ten tasks, T-155–T-164, with 13.5 provisional person-days, excluding approval and review wait
  time.
- Critical dependency path: T-155 → T-156 → T-157 → T-158 → T-159 → T-160 → T-161 → T-162
  → T-164 (approximately 12.5 person-days); T-163 must also finish before the final readiness
  package.
- Reuse the existing Python standard-library framework, test harness, documentation tests and
  governance CI. No new project scaffold, test harness, CI pipeline, walking-skeleton deployment,
  runtime dependency or UI surface is needed: this is a local export feature in the existing
  framework, not a new product deployment.
- The export remains local and non-destructive. The source repository and history are retained;
  no GitHub, client account, remote, CI setting or deployment is changed.
- The approved T2 verification tier requires focused tests, `validate`, hosted governance CI and
  synthetic greenfield/adopted walkthroughs. Product commands remain separately authorized.
- Implementation remains blocked until the fresh G3 request is approved by a human.

### Milestones and iterations

| Milestone | Scope | Iterations | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M44 — CR-019 installation ownership and export planning | REQ-065, REQ-066 | 1 | T-155–T-157 | 5 days | Applied installer actions are recorded and validated; legacy or changed ownership is explicit; committed-tree plans capture owner classifications without changing the source. |
| M45 — CR-019 safe export and verification | REQ-066, REQ-067 | 2 | T-158–T-159 | 3.5 days | Stale plans and unsafe destinations fail closed; only explicitly confirmed plans export to new destinations; output hashes and known/uncertain framework references are reported. |
| M46 — CR-019 integration, documentation and readiness | REQ-065–REQ-067 | 3 | T-160–T-164 | 5 days | User guidance, proposal, reviewed product instructions, client checklist, greenfield/adopted walkthroughs, traceability and G3/G4 readiness evidence are complete. |

| Iteration | Milestone focus | Estimate | Tasks | Exit |
|---|---|---:|---|---|
| 1 | M44 — receipts, ownership validation and plan generation | 5 days | T-155–T-157 | Ownership evidence and reviewable plans handle fresh and legacy installations without guessing. |
| 2 | M45 — safe export and copy verification | 3.5 days | T-158–T-159 | Export checks plan/source freshness, requires confirmation, preserves source, and verifies destination inventory and dependencies. |
| 3 | M46 — documentation, integration and readiness | 5 days | T-160–T-164 | Proposal and owner-reviewed product instructions are current; handover documentation and checklist are complete; both repository modes are walked through; validation and G3 evidence are ready. |

### Backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-155 — Record applied installer changes in a versioned ownership manifest | change | REQ-065 | 1.5d | — | M44 |
| T-156 — Validate receipts and classify legacy or modified ownership | change | REQ-065 | 1.5d | T-155 | M44 |
| T-157 — Generate committed-tree export plans with explicit file classification | change | REQ-066 | 2d | T-156 | M44 |
| T-158 — Revalidate plans and safely stage explicitly confirmed exports | change | REQ-066 | 2d | T-157 | M45 |
| T-159 — Verify export hashes and report excluded-framework dependencies | change | REQ-067 | 1.5d | T-158 | M45 |
| T-160 — Document the handover workflow and client review checklist | doc | REQ-065, REQ-066, REQ-067 | 1d | T-158, T-159 | M46 |
| T-161 — Exercise greenfield and adopted handover flows and edge cases | test | REQ-065, REQ-066, REQ-067 | 1.5d | T-156, T-159, T-160 | M46 |
| T-162 — Complete CR-019 verification, traceability, and readiness evidence | test | REQ-065, REQ-066, REQ-067 | 1d | T-161 | M46 |
| T-163 — Refresh proposal and product instructions from the CR-019 baseline and G2 design | doc | REQ-065, REQ-066, REQ-067 | 1d | T-159 | M46 |
| T-164 — Prepare G3 readiness package and record owner review | test | REQ-065, REQ-066, REQ-067 | 0.5d | T-162, T-163 | M46 |

### Definition of done

- REQ-065–REQ-067 acceptance criteria are verified by focused tests and a synthetic walkthrough
  for both greenfield and adopted repositories. The source working tree and Git history remain
  unchanged by export.
- Installation receipts are versioned, path-contained, content-fingerprinted and contain no
  original file contents. Dry-run behavior and legacy/mismatched receipts are covered.
- Plans identify the committed source revision, selections, transformations, destination and
  hashes. Stale input, unresolved ownership, unsupported content, unsafe paths and existing
  destinations fail closed; the exporter does not fetch, execute, overwrite, publish or mutate
  remote resources.
- The exported inventory and hashes are checked; dependency-reference findings, unrun checks
  and owner responsibilities are reported without claiming static checks guarantee secrecy,
  licensing or operational completeness.
- Update README/user guidance and CHANGELOG for the user-facing workflow; record why no new
  scaffold, CI template or dev deployment is required.
- Reuse the standard-library tests and governance CI. Run focused tests, `validate`, traceability
  and documentation checks; report failures, warnings and unrun checks explicitly.
- Standard definition of done applies: reviewed code, passing relevant tests and CI, verified
  acceptance criteria, updated docs, no new lint/security warnings, and evidence on completed
  tasks. Do not start implementation before fresh G3 approval.
- G4 and deployment approvals remain separate human decisions; no deployment is in scope.

### Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-055 | Receipt/path assumptions misclassify customized or legacy files | Medium | High | Developer + product owner | Treat receipts as evidence, detect hash drift, and require explicit owner classification rather than path-only inference. |
| R-056 | Source changes or a destination race invalidate a reviewed export | Low | High | Developer | Bind the plan to revision and content hashes; recheck immediately before confirmation; stage and publish only to a new destination. |
| R-057 | Framework references or product dependencies remain after export | Medium | High | Developer + product owner | Block known build/CI/operational references; flag uncertain matches; state static-check limits and require owner review. |
| R-058 | Confidential or restricted material is included in a client copy | Medium | High | Product owner | Review the full inclusion inventory, confidentiality checklist and reuse rights before sharing; do not claim automated scans guarantee clearance. |
| R-059 | Submodules, LFS objects or symlinks are omitted or resolved unsafely | Medium | High | Developer | Block by default; require explicit exclusion or offline, owner-reviewed resolution with hashes; never fetch or follow paths outside the source. |

### Dependencies, traceability and sync

- CR-019 is approved and baselined in BL-012. REQ-065–REQ-067 are agreed Must requirements
  with Parimal Shere as owner. ADR-016 and architecture section 23 are G2-approved.
- The proposal and `.github/instructions/product.instructions.md` are refreshed from BL-012 and
  the approved G2 design before G3; the owner reviews the product instructions before request.
- Tasks T-155–T-164 map to REQ-065–REQ-067 in the tracker; the traceability report is generated
  from tracker state.
- GitHub Project preview proposes three milestone issues, three requirement issues, and ten
  task issues, with their Project mappings. Synchronization remains pending because the owner
  previously requested no live sync; no remote changes are authorized by this plan.
- There is no committed calendar date. Iteration lengths and effort are planning assumptions
  confirmed by the owner; they exclude review/approval waits.

## CR-020 G3 plan — GitHub parent delivery roll-ups

[CR-020](../requirements/changes/CR-020.md) is baselined in BL-013, and its G2 design is
approved. Re-request G3 before starting implementation. The change remains one focused task:
T-165 (bug, REQ-017, CR-020), with no dependencies or new delivery milestone.

- Owner-selected estimate: 0.5 developer-day. Schedule in the first available one-week
  iteration after G3 approval; no calendar date is committed. Approval and review waits are
  excluded.
- Implement tracker-based roll-up membership in `sdlc/tools/sdlc.py` without changing the
  GitHub single-parent hierarchy, task-level status, one-way sync, or dry-run behavior.
- Add simulated-GitHub regressions for milestone assignments that differ from issue parents,
  secondary requirement links, empty/cancelled-only and mixed task statuses, consistent issue
  body/Project Status/close-reopen behavior, and an unchanged second sync.
- Update the issue-sync README guidance and CHANGELOG as appropriate. No schema migration,
  new dependency, UI work, deployment, or live GitHub write is planned.
- Planned verification: focused REQ-017 tests in `sdlc/tools/test_sdlc.py`, the existing
  `sdlc/tools/test_docs.py` suite, tracker `validate`, regenerated traceability, and
  `git diff --check`. Observed local results are recorded below.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Roll-up membership still follows GitHub parents or different outputs disagree | Medium | High | Exercise cross-milestone and secondary-link fixtures; assert the same derived result in issue body, Project Status, close/reopen behavior, and repeat-sync output. |

The GitHub Project sync remains pending until the owner's requested consolidated sync at the
end. With T-165 complete, the post-implementation dry run proposes 1 issue creation, 94 issue
updates, 25 closes, 0 reopens, 1 hierarchy link, 1 Project item addition, and 28 field settings
(176 unchanged). These proposals are unapplied; no live write is authorized by this plan.

### T-165 implementation evidence (2026-12-14)

- `python -X utf8 sdlc\tools\test_sdlc.py`: 171 tests passed.
- `python -X utf8 sdlc\tools\test_docs.py`: 17 tests passed.
- `python -X utf8 sdlc\tools\sdlc.py validate`: exit 0; warnings are limited to T-165's
  missing GitHub issue mapping and legacy deployments D-001/D-002 without baseline links.
- `git diff --check`: exit 0.
- Hosted governance CI has not run on this change. Live GitHub synchronization remains
  deferred for the consolidated end-of-work sync.

## CR-021 G3 plan — Safe framework upgrades

[CR-021](../requirements/changes/CR-021.md) and REQ-068 are approved at CR and G1; G1 baseline
[BL-014](../requirements/baselines/BL-014/manifest.json) and G2 decision
[ADR-017](../adr/ADR-017-safe-framework-upgrades.md) are approved. This plan covers the affected
G3 scope only. The older G3 approval does not authorize implementation of CR-021; request a
fresh G3 decision after owner review. Do not begin production implementation before that approval.

### Delivery assumptions and estimate

- Product owner and approver: Parimal Shere; delivery: one developer/assistant.
- Iterations are one week, scheduled only after fresh G3 approval. No calendar date is committed.
- The repository's existing definition of done applies. Approval and review wait time is excluded.
- Provisional effort is 12 person-days across three iterations. This is an estimate, not a
  schedule commitment.
- The `.github/instructions/product.instructions.md` CR-021 guidance was reviewed and accepted
  by the owner for G3 evidence on 2026-12-14.
- No migration runner is planned: the approved design preserves schema-v1 receipts. Add a
  versioned migration only if implementation discovers a concrete schema change that requires it.

### Milestones

| Milestone | Scope | Target | Exit criteria |
|---|---|---|---|
| M47 — Release identity and safe previews | T-166–T-167 | First one-week iteration after fresh G3 | `sdlc/VERSION` and receipt release identity are defined compatibly; dry-run plans represent ownership and conflict choices and produce a stable plan hash. |
| M48 — Safe apply, pruning, and validation | T-168–T-170 | Second one-week iteration | Apply rechecks the approved plan and fingerprints, stages per-file atomic changes, reports partial outcomes, prunes only eligible receipt-owned unchanged files when opted in, and invokes only the trusted offline validator. |
| M49 — Tests, documentation, and T2 readiness | T-171–T-173 | Third one-week iteration | Focused compatibility and failure tests pass; upgrade guidance is documented; a synthetic T2 adopter walkthrough and final evidence review are complete. |

### Task plan and dependencies

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-166 — Add canonical framework version and compatible receipt release metadata | M47 | 1 day | None | `sdlc/VERSION` and receipt release metadata coexist with the current content fingerprint; schema-v1 receipts remain readable. |
| T-167 — Generate ownership-aware previews and hash-bound per-file conflict plans | M47 | 2 days | T-166 | Dry-run classifies target files, defaults to preserving changed/unowned/ambiguous content, exposes explicit per-path replacement, hashes canonical choices, and rejects stale source/target fingerprints. |
| T-168 — Apply reviewed plans with atomic per-file writes and failure reporting | M48 | 1.5 days | T-167 | Apply requires the matching plan hash, rechecks fingerprints, stages and replaces files individually, and reports successes/failures without implying full success after a partial apply. |
| T-169 — Safely prune receipt-owned obsolete framework files | M48 | 1.5 days | T-167 | Pruning is opt-in and limited to receipt-owned unchanged files; modified, unowned, or ambiguous files and product text outside valid managed markers are preserved. |
| T-170 — Report trusted offline validation after a complete upgrade | M48 | 1 day | T-168, T-169 | The trusted framework-source validator is run against the target explicitly; validation outcome is distinct from apply outcome and does not invoke target-local scripts or configured product tests. |
| T-171 — Test receipt compatibility, plan staleness, conflicts, pruning, and partial failures | M49 | 2 days | T-166–T-170 | Focused installer tests cover schema-v1 compatibility, changed files, stale hashes/fingerprints, safe pruning, per-file failures, and explicit validation results. |
| T-172 — Document upgrade previews, conflict resolution, pruning, and validation | M49 | 1.5 days | T-167, T-169, T-170 | README and CHANGELOG explain release identity, safe preview/apply, conflict choices, opt-in pruning, partial outcomes, and validation boundaries. |
| T-173 — Complete REQ-068 T2 adopter walkthrough and final verification evidence | M49 | 1.5 days | T-171, T-172 | A synthetic already-adopted product repo is previewed, safely upgraded, and validated; final REQ-068 evidence and limitations are recorded. |

Critical paths converge at T-170: T-166 → T-167 → T-168 → T-170 and T-166 → T-167 → T-169
→ T-170. Either implementation branch is estimated at 5.5 person-days before the shared
T-171 → T-173 verification work; the end-to-end critical path is 9 person-days. T-172 can
proceed alongside the later implementation and test work after its dependencies are complete.

### Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Product-owned or locally modified files are overwritten or removed | Medium | High | Preserve by default; require explicit path replacement; prune only opt-in, receipt-owned, unchanged files; test boundary cases. |
| Source or target changes between preview and apply | Medium | High | Bind apply to a canonical plan hash and recheck all relevant fingerprints before changing files. |
| An interrupted multi-file upgrade leaves a mixed version | Medium | High | Stage and atomically replace each file, report each result and partial failure explicitly, then run separate offline validation. |
| Validation executes untrusted product-repository commands | Low | High | Invoke only the trusted framework-source validator with an explicit target root; never run target-local scripts or configured tests automatically. |
| A future receipt change silently breaks existing adopters | Medium | Medium | Keep schema-v1 receipts readable and add migration support only alongside a concrete approved schema change. |

### G3 review and proposed verification

G3 evidence set: approved [CR-021](../requirements/changes/CR-021.md), REQ-068 SRS and proposal,
approved [BL-014](../requirements/baselines/BL-014/manifest.json), approved
[ADR-017](../adr/ADR-017-safe-framework-upgrades.md) and architecture section 24, this delivery
plan, generated [traceability report](../pm/traceability.md), and owner-reviewed
[product instructions](../../.github/instructions/product.instructions.md).

Proposed implementation verification: focused REQ-068 cases in `sdlc/tools/test_sdlc.py`,
`python -X utf8 sdlc\tools\test_sdlc.py`, `python -X utf8 sdlc\tools\test_docs.py`,
`python sdlc\tools\sdlc.py validate`, regenerated traceability, and `git diff --check`.
These are planned checks, not observed results. Configured verification commands remain subject
to the repository's explicit authorization policy.

Tracker registration created M47–M49 and T-166–T-173 with REQ-068/CR-021 links and the
dependencies above. GitHub Project synchronization is not authorized: preview with
`python sdlc\tools\sdlc.py issues sync --dry-run` and obtain separate owner confirmation before
any live sync.

### Planning evidence (2026-12-14)

- `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: completed; REQ-068 is linked
  to T-166–T-173 and remains uncovered because implementation and test tasks are still todo.
- `python sdlc\tools\sdlc.py validate`: exit 0. Warnings are missing GitHub issue mappings for
  M47–M49, REQ-068, and T-166–T-173, plus legacy D-001/D-002 records without linked baselines.
- `python sdlc\tools\sdlc.py issues sync --dry-run`: previewed 12 issue creations, 9 hierarchy
  links, 12 Project item additions, and 62 Project field settings; 271 records unchanged. No
  live GitHub writes were made.
- `git diff --check`: exit 0. Tests were not run because no production code changed.

## CR-022 G3 plan — Product documentation lifecycle

[CR-022](../requirements/changes/CR-022.md) and REQ-069 are approved at CR and G1; G1 baseline
[BL-015](../requirements/baselines/BL-015/manifest.json), G2 decision
[ADR-018](../adr/ADR-018-product-documentation-lifecycle.md), and architecture section 25 are
approved. CR-022 G3 was approved by ScalableParimal on 2026-12-16. Implementation proceeds under
the approved plan, one task at a time; the plan does not authorize release or deployment.

### Delivery assumptions and estimate

- Product owner and final approver: Parimal Shere; delivery team: one developer.
- Iterations are one week and start only after fresh G3 approval. No calendar date is committed.
- Provisional effort is 11 person-days across three iterations, excluding approval and review
  wait time. This estimate is not a schedule commitment.
- The repository's standard definition of done applies. The owner reviewed and accepted the
  CR-022 product-specific instructions for G3 evidence.
- Reuse the existing Python CLI, tracker, test harness, repository scaffold, and governance CI;
  no new runtime dependency, service, or deployment is planned.
- The change adds no lifecycle gate. Documentation stays opt-in and disabled by default.

### Milestones and iterations

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---:|---|
| M50 — Documentation configuration and task outcomes | T-174–T-175 | First one-week iteration after fresh G3 | 3.5 days | Documentation is opt-in; enablement preflight inventories every non-cancelled feature/change/bug task, including completed tasks; outcomes are structured and enforced before review/done. |
| M51 — Product document templates and lifecycle workflows | T-176–T-177 | Second one-week iteration | 3.5 days | User, developer, operations, and handover templates are available at approved locations; implementation, fix, and review workflows capture and assess documentation outcomes. |
| M52 — Regression, guidance, and T2 readiness | T-178–T-180 | Third one-week iteration | 4 days | Focused compatibility and enforcement tests, updated README/changelog/guidance, a synthetic T2 walkthrough, and final REQ-069 evidence are complete. |

### Task plan and dependencies

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-174 — Add opt-in documentation configuration and enablement preflight | M50 | 1.5 days | None | Disabled-by-default configuration remains backward compatible; preflight lists missing outcomes and blocks enablement until all required tasks are backfilled. |
| T-175 — Record structured documentation outcomes and enforce task transitions | M50 | 2 days | T-174 | Updated repository-relative paths and a reasoned no-update outcome are mutually exclusive; unsafe paths are rejected; enabled code tasks cannot bypass review/done outcome checks. |
| T-176 — Add user, developer, operations, and handover templates | M51 | 2 days | None | Templates cover the user guide, developer guide, operations guide, and client handover index at the approved document locations. |
| T-177 — Integrate documentation outcomes into implementation, fix, and review workflows | M51 | 1.5 days | T-174, T-175, T-176 | Workflows ask for an applicable document update or a reasoned no-update outcome; review checks sources and human-facing accuracy rather than treating path presence as proof. |
| T-178 — Test documentation opt-in, backfill, enforcement, and compatibility | M52 | 2 days | T-174, T-175, T-176, T-177 | Focused REQ-069 tests cover disabled and legacy behavior, completed-task backfill, path validation, status enforcement, validation, and release readiness. |
| T-179 — Update README, changelog, proposal, and documentation guidance | M52 | 1 day | T-175, T-176, T-177 | User-facing capability and setup guidance are documented; missing product-operational facts remain clearly marked for owner input. |
| T-180 — Complete REQ-069 T2 sample walkthrough and final evidence | M52 | 1 day | T-178, T-179 | A synthetic project exercises opt-in, backfill, a documentation outcome, and enforcement, stopping before any gate approval; evidence and limitations are recorded. |

Critical path: T-174 → T-175 → T-177 → T-178 → T-180 (approximately 8 person-days).
T-176 can start independently; T-179 follows the documentation and workflow work and joins the
final verification milestone.

### Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Historical tasks make opt-in backfill costly or incomplete | Medium | High | Make the complete non-cancelled task inventory visible and refuse enablement until every required outcome, including completed work, is recorded. |
| An outcome record is mistaken for proof that documentation is accurate or complete | Medium | High | Keep semantic quality review human-led; check documents against approved requirements, implementation evidence, and owner-supplied facts. |
| Client documentation contains secrets or invented operational procedures | Low | High | Exclude credentials and secret values; mark unknown procedures as input needed; require owner review of operational and recovery instructions. |
| A documentation path escapes the repository or points outside the approved documentation area | Low | High | Accept only safe repository-relative documentation paths, reject traversal/absolute paths, and test path boundary cases. |
| Additive state changes break existing projects or tasks when the feature is disabled | Low | High | Treat missing legacy configuration as disabled, avoid migration, preserve prior task data, and test legacy-state compatibility. |

### Dependencies and verification proposal

- G1 BL-015 and G2 ADR-018/architecture section 25 are approved; CR-022 requires a fresh G3
  request and human approval before implementation.
- The opt-in capability must not block projects that do not enable it. No tracker migration,
  network behavior, semantic document generator, new gate, or direct runtime deployment is in
  scope.
- The four deliverables use the approved locations: existing
  `docs/business/user-guide.md`, new `docs/technical/developer-guide.md`,
  `docs/operations/operations-guide.md`, and `docs/business/client-handover.md`.
- Proposed verification after implementation: focused REQ-069 cases in
  `sdlc/tools/test_sdlc.py`; `python -X utf8 sdlc\tools\test_sdlc.py`;
  `python -X utf8 sdlc\tools\test_docs.py`; `python sdlc\tools\sdlc.py validate`;
  hosted governance CI on the reviewed commit; and the T2 synthetic-project walkthrough.
  These are planned checks, not observed results. Configured verification commands remain
  subject to their explicit authorization policy.
- G3 evidence set: approved [CR-022](../requirements/changes/CR-022.md), REQ-069 and
  [BL-015](../requirements/baselines/BL-015/manifest.json), approved
  [ADR-018](../adr/ADR-018-product-documentation-lifecycle.md) and architecture section 25,
  this plan, generated [traceability report](../pm/traceability.md), and owner-reviewed
  [product instructions](../../.github/instructions/product.instructions.md).

### Planning evidence (2026-12-15)

- `python sdlc\tools\sdlc.py task list --status todo`: T-174–T-180 are registered as todo and
  linked to REQ-069; task dependencies and estimates are recorded above.
- `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: completed; REQ-069 is linked
  to its seven planned tasks.
- `python sdlc\tools\sdlc.py issues sync --dry-run`: previewed before live sync; the owner
  explicitly authorized the preview. The initial sync partially applied and reported missing
  issue IDs for REQ-069 and T-180; subsequent authorized syncs completed the remaining link and
  Project-field updates. A final dry run reported zero creates, updates, closes, reopens, links,
  or Project-field changes (294 unchanged).
- `python sdlc\tools\sdlc.py validate`: exit 0; the only warnings are legacy D-001 and D-002
  records without linked approved requirement baselines.
- `git diff --check`: exit 0. Tests were not run because no production code changed.

## CR-023 G3 plan — Explicit deployment supersession

[CR-023](../requirements/changes/CR-023.md) and REQ-070 are approved and baselined in
[BL-016](../requirements/baselines/BL-016/manifest.json). G2 is approved with
[ADR-019](../adr/ADR-019-explicit-deployment-supersession.md) and architecture section 26.
This plan requests fresh G3 approval; it does not authorize implementation, release, or
deployment.

### Delivery assumptions and estimate

- Target: next maintenance release, approval-based; no calendar date is committed.
- Product owner and final approver: Parimal Shere. AI assistant support for implementation,
  tests, documentation, and evidence starts only after G3 approval. No additional team capacity
  is assumed.
- Iterations are one week and start after fresh G3 approval. Provisional effort is 10 person-days
  across three iterations, excluding gate and review wait time; it is not a schedule commitment.
- The standard definition of done applies. The existing Python CLI, tracker, test harness,
  documentation, and governance CI are reused; no scaffold, test harness, CI pipeline, or runtime
  dependency is added.
- Product documentation is enabled. Code tasks must record updated document paths or a reasoned
  no-update outcome before review or completion.

### Milestones and iterations

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---:|---|
| M53 — CR-023 core deployment supersession | T-181–T-182 | First one-week iteration after G3 | 4 days | The explicit source transition and command are implemented; eligibility, reporting, executable-work guards, and audit validation follow the approved G2 design. |
| M54 — CR-023 regression tests and documentation | T-183–T-184 | Second one-week iteration | 4 days | Focused REQ-070 tests pass; the proposal, user/developer/operations guidance, deployment/lifecycle workflows, README, and changelog describe the implemented behavior. |
| M55 — CR-023 T3 walkthrough and readiness | T-185 | Third one-week iteration | 2 days | The isolated synthetic intake-to-release walkthrough, final validation, and hosted governance evidence are recorded with synthetic decisions clearly identified. |

### Task plan and dependencies

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-181 — Add explicit deployment supersession command and source transition | M53 | 2 days | None | A named human can supersede only an eligible unused approval with a matching later successful deployment; state and audit record the same decision while preserving request, baseline, and approval details. |
| T-182 — Integrate superseded deployments with status, checks, reports, and audit validation | M53 | 2 days | T-181 | Superseded records are excluded from actionable recommendations, refused by `deploy check`, shown with their replacement, and validated against request order and audit evidence. |
| T-183 — Test REQ-070 eligibility, audit integrity, and legacy compatibility | M54 | 2 days | T-181, T-182 | Focused tests cover valid and invalid transitions, chronology, preservation of approval/baseline data, audit mismatches and multiplicity, reporting/guards, and unchanged legacy records. |
| T-184 — Update REQ-070 proposal, product documentation, and lifecycle guidance | M54 | 2 days | T-182 | User, developer, and operations documentation plus lifecycle/deployment guidance, README, changelog, and proposal reflect verified behavior; task documentation outcomes are recorded. |
| T-185 — Complete REQ-070 T3 walkthrough and readiness evidence | M55 | 2 days | T-183, T-184 | A synthetic project exercises the approved path without real gate approvals or external deployment; focused checks, validation, documentation checks, and hosted governance evidence are recorded. |

Critical path: T-181 → T-182 → either T-183 or T-184 → T-185 (approximately 8 person-days).
T-183 and T-184 can proceed in parallel after T-182. Estimates are provisional.

### Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A still-valid approval is retired or an ineligible replacement is accepted | Low | High | Fail closed on source state, exact version/environment, success, and audit request order; test every rejected condition. |
| Deployment state and its audit event diverge | Medium | High | Validate source, replacement, decision fields, and event linkage; report inconsistencies without repair or event deduplication. |
| A superseded deployment remains actionable or can pass the execution check | Low | High | Cover `status`, deployment reporting, `trace`, and `deploy check` with focused regression tests. |
| Legacy or ambiguous history blocks legitimate reconciliation | Medium | Medium | Keep existing records readable without migration; reject ambiguous ordering without timestamp/list-order fallback and document the reason. |
| Synthetic evidence is mistaken for a real approval or deployment | Low | High | Isolate the walkthrough, label synthetic decisions, stop before real gate approval, and keep supersession tracker-only. |

### Dependencies and verification proposal

- REQ-070 is baselined in BL-016 and G2 is approved. The prior G3 approval is affected and must
  be requested again; no implementation starts before fresh human G3 approval.
- Supersession is a tracker-only operation. The only planned historical reconciliation is
  D-015 → D-016 after implementation and verification; it must not alter the published v1.14.0
  release, tag, or environment.
- Proposed verification after G3: focused REQ-070 coverage in
  `sdlc/tools/test_sdlc.py`; `python -X utf8 sdlc\tools\test_sdlc.py`;
  `python -X utf8 sdlc\tools\test_docs.py`; `python sdlc\tools\sdlc.py validate`;
  hosted governance on the reviewed commit; and the isolated T3 walkthrough. These are planned
  checks, not observed results. Configured verification commands remain subject to their
  authorization policy.
- G3 evidence: approved CR-023, REQ-070 and BL-016; approved ADR-019 and architecture section 26;
  this plan; generated traceability; and owner-reviewed
  [product instructions](../../.github/instructions/product.instructions.md).
- GitHub issue synchronization is deferred until the end of this CR-023 work, per the owner's
  direction. No sync preview or live sync has been run for these planning changes; it remains
  pending.

### Planning evidence (2026-12-16)

- `python sdlc\tools\sdlc.py status` and `gate check G2`: G2 approved; phase is planning.
- `python sdlc\tools\sdlc.py docs status`: documentation enabled; no missing task outcomes.
- Owner confirmed approval-based scheduling, one-week iterations, the named team roles above,
  and the repository's standard definition of done.
- Owner review: Parimal Shere reviewed and approved this plan and the product-specific
  instructions for G3 submission on 2026-12-16. This review is not G3 gate approval.
- `milestone list` and `task list --status todo`: three CR-023 milestones and five linked
  REQ-070 tasks are registered with estimates and dependencies.
- The task documentation outcomes were recorded without claiming future updates:

  ```text
  python sdlc/tools/sdlc.py task update T-181 --docs-not-needed "No separate documentation edits in this implementation task; T-184 will update the user, developer, and operations guides after behavior is implemented."
  python sdlc/tools/sdlc.py task update T-182 --docs-not-needed "No separate documentation edits in this integration task; T-184 will update reporting and deployment guidance after behavior is implemented."
  ```
- `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: completed; REQ-070 maps to
  T-181–T-185.
- `python sdlc\tools\sdlc.py validate`: exit 0. Warnings are limited to missing GitHub issue
  numbers for the new REQ-070 tasks/milestones and legacy D-001/D-002 baseline links. Issue sync
  remains deferred as stated above.

## CR-024 G3 plan — Successor after BL-019

[CR-024](../requirements/changes/CR-024.md) and [CR-026](../requirements/changes/CR-026.md)
are approved, classified requirement-neutral by Parimal Shere, and included in BL-019. G1
approval is recorded in the tracker. `gate check G2` was rechecked after G1 and remains
approved. The [G1 review](../requirements/changes/CR-024-026-g1-review.md) records the
requirement-neutral scope and evidence.
The approved business diff from BL-018 to BL-019 contains no requirement additions, changes,
deferrals, or removals; it records CR-024 and CR-026 and their neutral classifications.

The original T-186 remains cancelled as a deferral under CR-026; it is not reopened. Its
successor is T-191 in M58, linked to CR-024 and REQ-070. This G3 plan covers only the local
v1.15.0 release-note correction and preparation of the matching public body. It does not change
REQ-070 or authorize an edit to the public release.

No v1.15.0 release-note content is changed before G3 approval. After G3 approval, T-191 will
correct the local release notes and prepare the exact proposed public body for review. A public
body update still requires fresh G4 approval, a separate deployment approval for the
`github-release` content update, and separate explicit owner authorization. Preserve D-017's
succeeded outcome, the v1.15.0 tag and assets, and the original approved G4 evidence.

### Delivery assumptions and estimate

- Target: no committed date; schedule after G3 approval, consistent with the owner-selected Low
  urgency.
- Team: Parimal Shere is owner and final approver; Copilot prepares documentation and evidence;
  no additional capacity is assumed.
- Iteration length: one week. T-191 is estimated at one day; this is not a schedule commitment.
- The repository standard definition of done applies. The local notes and proposed public body
  must match; the eventual public edit remains gated by fresh G4, a deployment approval, and
  explicit owner authorization.

### Milestone and task plan

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---:|---|
| M58 — CR-024 v1.15.0 release-note correction - successor | T-191 | After G3 approval; one-week iteration | 1 day | Local notes accurately describe the published release; the proposed public body matches; focused documentation checks and validation are recorded. No public edit occurs in this milestone before its separate release approvals. |

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-191 — Correct v1.15.0 release notes and prepare a reviewed public update | M58 | 1 day | None | Updated local notes remove stale candidate/not-published wording; proposed body is byte-for-byte reviewable against them; focused documentation checks and validation pass; task documentation outcome is recorded. Do not edit the remote body before G4 and separate deployment/owner approval. |

### Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Public notes are edited before the corrected wording is reviewed | Low | High | Keep T-191 limited to local notes and a proposed body; require fresh G4, deployment approval, and separate owner authorization before the remote edit. |
| Local and public release notes diverge | Medium | Medium | Compare the full proposed body with the local release-notes file before the public edit and verify the remote body after it. |
| The correction is mistaken for a new build or tag | Low | High | Keep the v1.15.0 tag, assets, code, and D-017 unchanged; treat this as a release-content update only. |
| Previous G4 evidence is altered | Low | High | Preserve the approved review/test reports; create new review evidence for the corrected content. |
| Legacy baseline warnings are misrepresented as new failures | Low | Low | Record D-001/D-002 warnings separately; do not infer missing baselines. |

### Verification and gate sequence

- G1 is approved as BL-019 and G2 remains approved after recheck. G3 is affected and is
  requested with this plan and refreshed traceability.
- After G3 approval, verify the local correction with `python -X utf8
  sdlc\tools\test_docs.py` and `python sdlc\tools\sdlc.py validate`; review the exact proposed
  public body. These are planned checks, not observed results.
- Request fresh G4 against the corrected content and verification evidence. Then follow the
  deployment workflow for any public release-body update. D-017 remains the completed v1.15.0
  publication record; no remote edit is authorized by this G3 plan.
- GitHub issue synchronization remains deferred until the end of the CR-024 work. The current
  dry run reports 9 creates, 14 updates, 6 closes, 1 reopen, 6 links, and 289 unchanged. It
  includes reopening #306 (REQ-070) and creating the successor milestone/task records. No live
  sync was run.

### CR-026 disposition of T-186

Under approved CR-026, T-186 remains cancelled as deferred, not delivered. CR-024 and CR-026
are now baselined in BL-019. T-191 is the successor for CR-024; it does not include a public
release-body edit. No v1.15.0 release-note correction has been made, and D-017 remains unchanged.

## CR-025 G3 plan — Requirement-neutral change request baselining

BL-018 and the CR-025 G2 design are approved. See [architecture section 27](../design/architecture.md#27-cr-025-requirement-neutral-change-request-baselining)
and [ADR-020](../adr/ADR-020-requirement-neutral-change-request-baselining.md). The owner
confirmed approval-based scheduling, one-week iterations, existing roles (Parimal Shere as
owner and approver; Copilot prepares changes and evidence), and the standard definition of
done. Estimates are provisional; no dates or release version are committed.

M57 covers four tasks over two iterations, approximately six person-days excluding approval
and review waits. The critical path is T-187 → T-188 → T-189 → T-190.

| Iteration | Task | Requirements | Estimate | Exit evidence |
|---|---|---|---:|---|
| 1 | T-187 — Explicit neutral classification and G1 inclusion | REQ-057, REQ-062 | 2d | Named interactive decision, auditable G1 inclusion, no fabricated revisions, existing CR path preserved. |
| 1 | T-188 — Validate and report neutral CR evidence and approval boundaries | REQ-057, REQ-062 | 1d | State, audit, snapshot and task guard agree; mismatches fail closed and legacy records stay readable. |
| 2 | T-189 — Document the requirement-neutral change workflow | REQ-057, REQ-062 | 1d | Workflow and relevant user, developer and operations guidance describe classification, G1 and remaining approvals. |
| 2 | T-190 — Verify neutral CR lifecycle and complete T3 readiness evidence | REQ-057, REQ-062 | 2d | Focused tracker and docs tests, tracker validation, isolated T3 walkthrough and hosted governance on the reviewed commit. Record REQ-070 invariant evidence using synthetic release/deployment state; do not make real release edits or change deployment behavior. |

| Risk | Mitigation |
|---|---|
| A normative CR enters the neutral path | Refuse mixed or partial states; verify revision and scope checks in focused tests. |
| Classification evidence diverges | Cross-check the decision, approved document, audit event and G1 snapshot; test stale and inconsistent evidence. |
| Baselining one CR clears unrelated holds | Test linked and unresolved-impact cases with another pending CR. |
| The release-note correction is mistaken for part of CR-025 | Keep T-186 deferred, verify the release/deployment invariant in isolation, and retain separate approvals for the successor. |
| Legacy records or hosted evidence are misinterpreted | Test legacy reads without migration; bind hosted results to the reviewed revision and label synthetic decisions. |

No work starts before fresh G3 approval. The owner confirmed CR-024 and CR-026 are unrelated
to these bounded implementation tasks; both decisions are recorded on each task. Reassess
before work if task scope changes. The owner also confirmed review of the updated
[product instructions](../../.github/instructions/product.instructions.md).
The standard definition of done includes review, focused tests and CI, documented outcomes,
and requirement-linked evidence. G4 and deployment approvals are separate and human-only.
GitHub Project writes remain deferred pending explicit confirmation; rerun the preview before
G4 and deployment review.

## CR-027 G3 plan — v1.15.0 guide revision labels

CR-027 is approved, classified requirement-neutral by Parimal Shere, and baselined in BL-020.
The [G1 review](../requirements/changes/CR-027-g1-review.md) records that no requirements
changed. `gate check G2` was rechecked after G1 and remains approved; the design-impact assessment
records G2 unchanged. No architecture, implementation, or UX scope is affected.

This plan covers only the release/revision headers in the user, developer, and operations guides.
T-192 does not extend T-191 and does not authorize edits to the public v1.15.0 release body,
deployment records, tag, or assets. Preserve each guide's draft-for-owner-review status, review
date, and all content other than the three candidate labels.

No guide edits start before G3 approval. After approval, T-192 will make the three header-only
changes, run focused documentation checks and tracker validation, and record documentation
outcomes. A fresh G4 review is required after implementation and verification.

- Target: no committed date; schedule after G3 approval, consistent with CR-027's Low urgency.
- Team: Parimal Shere is owner and final approver; Copilot prepares the documentation update and
  evidence; no additional capacity is assumed.
- Iteration length: one week. T-192 is estimated at one day; this is not a schedule commitment.
- The standard definition of done applies. No change to release content, code, deployment outcome,
  tag, or assets is included.

### Milestone and task plan

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---:|---|
| M59 — CR-027 v1.15.0 guide revision labels | T-192 | After G3 approval; one-week iteration | 1 day | Exactly the three guide revision labels are corrected; focused docs checks and validation are recorded; no other guide or release content is changed. |

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-192 — Correct v1.15.0 guide revision labels | M59 | 1 day | None | Update only the three `Release/revision` labels; run `python -X utf8 sdlc\tools\test_docs.py` and `python -X utf8 sdlc\tools\sdlc.py validate`; record updated documentation paths and results; obtain hosted governance evidence on the reviewed commit. Preserve all draft status and release/deployment state. |

### Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The edit is mistaken for guide acceptance or handover | Low | High | Preserve each draft notice, owner/review metadata, and `[Input needed]` content; change only the version label. |
| The correction is mistaken for a public release update | Low | High | Keep T-192 limited to local guide headers; do not edit the public release body, tag, assets, or D-017. |
| Unrelated guide content changes during a metadata edit | Low | Medium | Review the focused diff and reject unrelated edits before G4. |
| Unsynced tracker warnings are mistaken for new validation failures | Low | Low | Report existing unsynced items and legacy D-001/D-002 warnings separately. |

### Verification and sync status

- Proposed T1 verification: focused documentation tests, tracker validation, and hosted
  governance on the reviewed commit. These are planned checks, not observed results.
- Request fresh G4 after T-192 is done and the verification evidence is reviewed. G4 and any
  deployment/public-release action remain separate human decisions.
- The live GitHub sync remains deferred until the end of the CR work. The latest dry run after
  adding M59/T-192 reports 11 creates, 15 updates, 8 closes, 2 reopens, 7 links, and 288
  unchanged. It would reopen #301 (REQ-069) and #306 (REQ-070) after BL-020 made those
  requirements active. No live sync was run.

## BUG-011 G3 plan — current documentation references

BUG-011 records stale baseline and ADR references in the draft client handover and developer
guide. The defect is limited to documentation currency and its regression coverage; it does not
change requirement wording, architecture, application behavior, deployment state, or release
content. G1 and G2 remain unchanged. The earlier G3 approval did not include this newly registered
task, so no implementation or test changes start until a fresh G3 approval covers this plan.

The [bug report](../test/bugs/BUG-011-document-cross-reference-currency.md) links the defect to
REQ-069. T-193 is registered in M60 and is estimated at one day. It will add focused regression
coverage in `sdlc/tools/test_docs.py` for the current approved baseline and latest ADR references,
then update only the corresponding stale references in `docs/business/client-handover.md` and
`docs/technical/developer-guide.md`. Preserve the draft/unaccepted notices and all unrelated
content. Do not edit the public v1.15.0 release body, deployment records, tag, or assets.

### Milestone and task plan

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---:|---|
| M60 — BUG-011 documentation currency | T-193 | After fresh G3 approval; one-week iteration | 1 day | Regression test demonstrates the stale-reference defect and passes after the exact current baseline/ADR references are corrected; focused docs suite and tracker validation recorded; no unrelated or public release changes. |

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-193 — BUG-011: Correct current baseline and ADR references | M60 | 1 day | None | Add REQ-069-tagged regression coverage; update only current baseline and ADR references in the handover and developer guide; run focused docs tests and tracker validation; record documentation outcome and reviewed diff. |

### Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A stale reference remains or the test only checks hard-coded values | Low | Medium | Derive the expected baseline and latest ADR from repository/tracker evidence; verify the test fails against the current stale references before fixing them. |
| A reference correction is mistaken for document acceptance | Low | High | Preserve draft and unaccepted notices and do not infer owner approval. |
| The defect fix is mistaken for a public v1.15.0 release edit | Low | High | Restrict changes to the test and the two local documentation files; review the final diff. |

### Verification and sync status

- Proposed checks after G3 approval: reproduce the failure with the focused regression test, run
  `python -X utf8 sdlc\tools\test_docs.py`, then run
  `python -X utf8 sdlc\tools\sdlc.py validate`. These are planned, not observed results.
- After implementation, update BUG-011 with the root cause, fix, and regression test name; record
  the task's documentation outcome and request a fresh G4 review after completion.
- The required GitHub reconciliation preview after registering M60/T-193 was run. It reports
  13 creates, 15 updates, 10 closes, 1 reopen, 8 links, and 288 unchanged. The live sync is
  deferred until the end as directed; no GitHub write was made.

## CR-028 G3 plan — AI Product Intelligence & Context Management

CR-028 and REQ-071 are included in approved baseline BL-021, and G2 is approved. This section
adds the CR-028 delivery scope to the existing plan; the earlier G3 approval predates this work
and is not authorization to implement it. A fresh G3 approval is required before any task starts.
REQ-071 is the single Must requirement for the 13 approved acceptance criteria. NFR-05 and NFR-06
remain outside the approved scope.

Code review found BUG-012 (T-210): revision-only evidence could be retrieved as current after a
clean index rebuild. T-210 is linked to the existing REQ-071 FR-03/FR-07 and follows ADR-021's
local revision and dirty-file evidence boundary; it does not change requirement wording or the
approved design. G1 and G2 were reused because their reviewed scope and risks were unchanged.
Fresh G3 approval was recorded on 2026-12-18 before T-210 implementation. T-210 is complete
locally and on the tracker; commit `6f852eae848a5571fb7ff1577ac6c8f55ed66204` is on draft PR
#346, with hosted APICM and governance checks passing. Its estimate, capacity, and timing remain
uncommitted.

The approved design extends existing discovery, impact analysis, evidence handling, and shared
workflows rather than creating a separate application. It stores accepted JSON knowledge records
under `docs/product-knowledge/records/`, with a disposable per-worktree SQLite FTS5 index under
`.sdlc/cache/apicm/` and a deterministic standard-library fallback. It does not commit raw source
or the derived index, execute product commands, or add a hosted service, orchestrator, or gate.
APICM stays opt-in; disabled, unavailable, stale, or insufficient retrieval preserves the existing
investigation path. See [architecture section 28](../design/architecture.md#28-cr-028-ai-product-intelligence--context-management),
[ADR-021](../adr/ADR-021-versioned-product-knowledge-and-local-retrieval.md), and
[ADR-022](../adr/ADR-022-opt-in-shared-apicm-workflow-integration.md).

The walking skeleton is a local CLI flow over a temporary fixture repository, not a hosted
development deployment. The owner has reviewed the updated
[product instructions](../../.github/instructions/product.instructions.md) for G3 evidence.

- Target date: none committed; sequence work by dependencies.
- Team and capacity: uncommitted; no staffing or parallel capacity is assumed.
- Iteration length: one week. The six iterations below are provisional dependency-ordered
  timeboxes, not calendar commitments; confirm capacity before scheduling.
- The approved CR-028 task estimates total 23.5 person-days. T-210 is not estimated; the
  additional effort and schedule are uncommitted.
- The default definition of done applies. APICM-specific completion also requires the 10-task
  pilot to meet median context-token reduction of at least 30%, mean recall@10 of at least 80%,
  and zero missing items labelled critical. Use the same model and comparable task inputs for
  baseline and APICM measurements. If exact token counts are unavailable, label estimates and
  do not claim measured token savings.

### Milestones and iterations

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---:|---|
| M61 — APICM foundations and discovery | T-194–T-199 | After fresh G3; provisional iterations 1–2 | 7 days | Opt-in CLI/module, temporary-repository test harness and Windows/Linux Python 3.10+ CI path exist; local fixture discovery produces cited inventory and versioned record evidence without executing product code. |
| M62 — Local indexing and context retrieval | T-200–T-203 | After M61; provisional iterations 3–4 | 7 days | FTS5 and deterministic fallback are explicit; per-worktree isolation, incremental invalidation, bounded ranked context, impact candidates, freshness checks, and owner-reviewed proposals have focused evidence. |
| M63 — Impact, refresh, and workflow integration | T-204–T-206 | After retrieval and proposal foundations; provisional iteration 5 | 5 days | Shared workflow checkpoints use one opt-in interface, preserve existing behavior when disabled or insufficient, and pass security-boundary, incremental-refresh, clean-rebuild, and compatibility tests. |
| M64 — Pilot, documentation, and readiness | T-207–T-209 | After M63; provisional iteration 6 | 4.5 days | The 10-task pilot reports comparable baseline/results and limitations; user, developer, operations, and release documentation is updated; T2 walkthrough and readiness evidence are reviewed. |
| M65 — BUG-012 APICM evidence freshness correction | T-210 | After M64; timing uncommitted | Unestimated | Revision-only evidence is verified against the cited local Git blob; changed or unavailable evidence is not returned as current after a clean rebuild; focused regression and hosted checks are reviewed. |

| Iteration | Dates | Tasks and provisional estimate |
|---|---|---|
| 1 | Unscheduled; one week | T-194, T-195, T-196, T-197 (3.5 days) |
| 2 | Unscheduled; one week | T-198, T-199 (3.5 days) |
| 3 | Unscheduled; one week | T-200, T-202 (3 days) |
| 4 | Unscheduled; one week | T-201, T-203 (4 days) |
| 5 | Unscheduled; one week | T-204, T-205, T-206 (5 days) |
| 6 | Unscheduled; one week | T-207, T-208, T-209 (4.5 days) |
| 7 | Unscheduled; duration uncommitted | T-210 (estimate uncommitted) |

### Task sequence and exit evidence

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-194 — Create APICM module, CLI skeleton, and opt-in configuration | M61 | 1 day | None | Existing-project default remains disabled; setting is CLI-managed; focused tests prove tracker and gate state are not changed by APICM configuration. |
| T-195 — Add APICM temporary-repository unittest harness and first passing case | M61 | 0.5 day | T-194 | Standard-library test harness uses isolated temporary repositories and has a passing fixture case. |
| T-196 — Add Windows/Linux Python 3.10+ unittest CI matrix | M61 | 1 day | T-195 | CI exercises the APICM test suite on both operating systems and Python 3.10+ without replacing governance CI. |
| T-197 — Build local discovery-to-context walking skeleton in a temporary project | M61 | 1 day | T-194, T-195 | Local fixture flow demonstrates discovery through bounded context output; no product commands or hosted service are used. |
| T-198 — Implement read-only inventory, Python AST evidence, and exclusions | M61 | 2 days | T-197 | Fixture inventory cites supported evidence, identifies unknowns/exclusions, and proves path containment and no product execution. |
| T-199 — Define versioned knowledge records, citations, provenance, and validation | M61 | 1.5 days | T-198 | Validated records have stable IDs, relationships, source provenance, and independent certainty/freshness/verification/review states; a fresh checkout can use them without session history. |
| T-200 — Implement local FTS5 index, fallback, isolation, and incremental invalidation | M62 | 2 days | T-199 | Cache is disposable and per-worktree; FTS5 capability and standard-library fallback are explicit; changed/deleted/excluded evidence invalidates correctly. |
| T-201 — Implement budgeted context retrieval with ranked citations and omissions | M62 | 2 days | T-200 | Task-specific results honor the budget and show ranking rationale, provenance, freshness, gaps, and truncation; stale or unusable results fail explicitly. |
| T-202 — Implement relationship-based impact candidates and unresolved-edge reporting | M62 | 1 day | T-199 | Direct/indirect candidate chains include citations; unresolved edges and non-exhaustive scope are explicit, including when no candidates are found. |
| T-203 — Implement freshness validation and owner-reviewed update proposals | M62 | 2 days | T-200, T-202 | Changed, missing, conflicting, or unsupported evidence is reported; reject leaves accepted records unchanged and accept records the named reviewer and source revision. |
| T-204 — Integrate opt-in APICM across shared workflows with existing-flow fallback | M63 | 2 days | T-201, T-203 | Adoption, change/fix, implementation, and test/review use the shared interface at agreed checkpoints; disabled, unavailable, stale, or insufficient APICM preserves the existing path. |
| T-205 — Test APICM security boundaries, exclusions, and untrusted repository content | M63 | 1.5 days | T-198, T-199, T-200, T-203 | Fixtures verify excluded/secret-bearing content is not persisted or returned, outside-root paths are refused, source instructions are treated as data, and no product command or network activity is performed. |
| T-206 — Test incremental refresh, clean-rebuild equivalence, and legacy compatibility | M63 | 1.5 days | T-200, T-203, T-204 | Add/edit/rename/delete and policy changes are covered; delta results match a clean rebuild for the same revision/configuration, with no cross-worktree contamination or disabled-flow regression. |
| T-207 — Evaluate the 10-task retrieval and token-reduction pilot | M64 | 2 days | T-201, T-204, T-205, T-206 | Record comparable baseline and APICM results for all 10 labelled tasks; report median token reduction, mean recall@10, critical misses, measurement method, and limitations without overstating estimates. |
| T-208 — Update APICM user, developer, operations, and release documentation | M64 | 1.5 days | T-204 | Update the product user guide, developer guide, operations guide, and release documentation with opt-in behavior, data/cache boundaries, limitations, and supported workflows; record actual paths. |
| T-209 — Complete T2 walkthrough, traceability, validation, and readiness evidence | M64 | 1 day | T-205, T-206, T-207, T-208 | Complete the synthetic T2 walkthrough without approving real gates; verify traceability, tracker validation, documented outcomes, and readiness evidence; keep G4 separate and human-approved. |
| T-210 — Verify revision-only evidence against local Git on clean rebuilds | M65 | Uncommitted | T-200, T-203 | A matching cited Git blob remains retrievable on a clean index; changed, unresolved, or unavailable revision evidence is invalidated and not presented as current. A focused regression covers the clean-cache path. |

The longest dependency chain is provisionally T-194 → T-195 → T-197 → T-198 → T-199 →
T-200 → T-201 → T-204 → T-206 → T-207 → T-209 (16.5 estimated task-days). This is a
dependency critical path, not a schedule forecast; resource limits and review availability may
extend elapsed time.

T-210 is a post-pilot correctness remediation and is not included in the original CR-028
critical-path estimate. It must pass local and hosted verification before PR #346 is considered
merge-ready.

### Definition of done

- The default definition of done is met: reviewed/merged code, focused tests and CI, acceptance
  evidence, documentation outcomes, no new lint/security warnings, and requirement-linked task
  evidence.
- REQ-071 criteria are verified without promoting reconstructed behavior to the requirement
  register, silently treating inference as observed behavior, or presenting impact candidates as
  exhaustive.
- The Windows/Linux Python 3.10+ matrix covers FTS5 availability and fallback behavior. Incremental
  refresh matches clean rebuilds for the same revision and configuration.
- Context is bounded and citation-backed; stale, unsupported, truncated, or insufficient results
  are explicit. Sensitive/excluded inputs do not leak into records, cache, proposals, logs, or
  responses; product commands and network access are not invoked by APICM.
- Revision-only citations resolve against local Git evidence on a clean index; unavailable or
  mismatched evidence cannot be presented as current. Test this on Windows and Linux.
- The pilot reports measured token reduction and recall only when the method supports those
  claims, applies the approved thresholds and reports every critical miss.
- The owner/delegate review path records acceptance or rejection without changing lifecycle
  approval authority. G4 and any deployment/release decision remain separate human decisions.

### Risks and mitigations

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | Sensitive or untrusted repository content is persisted, returned, or treated as instructions. | Medium | High | Enforce eligibility, exclusions, root containment, redaction, and no-execution boundaries; test secret-bearing, excluded, symlink, and hostile-content fixtures. |
| R2 | Reconstructed rules or impact candidates are mistaken for verified or complete behavior. | Medium | High | Keep observations, inferences, conflicts, verification, freshness, and review states distinct; cite evidence and expose unresolved edges and coverage gaps. |
| R3 | Cache invalidation, FTS5 availability, or worktree isolation produces stale or platform-specific results. | Medium | High | Test FTS5 probe and fallback on Windows/Linux Python 3.10+; bind cache to revision, dirty files, policy, schema, and worktree; compare incremental results with clean rebuilds. |
| R4 | Workflow integration changes legacy behavior or silently supplies empty/stale context. | Low | High | Keep opt-in disabled by default; make fallback explicit; regression-test disabled, unavailable, stale, and insufficient paths across all selected workflows. |
| R5 | The pilot corpus or owner/SME time is unavailable, or retrieval misses the approved quality targets. | Medium | High | Confirm representative repository and 10 labelled tasks before pilot execution; use a comparable baseline; report misses and measurement limits honestly and do not claim unmeasured token savings. |
| R6 | Revision-only evidence is stale or unavailable after a clean cache rebuild. | Medium | High | Verify the cited local Git blob against current evidence, fail closed when it cannot be resolved, and test changed-source clean rebuilds. |

### Dependencies, documentation outcomes, and verification status

- Dependencies are the approved REQ-071/BL-021 scope and G2 design, an owner-provided eligible
  pilot repository and 10 labelled tasks, reviewer availability for knowledge proposals, and
  Windows/Linux Python 3.10+ CI capacity. Dates and staffing remain uncommitted.
- The documentation deliverable is consolidated in T-208. The active code tasks currently have
  task-scoped outcomes stating that no separate documentation deliverable is planned; reassess
  each outcome at review and replace it with actual paths if that task changes documentation.
- Verified planning evidence: `python sdlc/tools/sdlc.py gate check G1` and
  `python sdlc/tools/sdlc.py gate check G2` returned approved;
  `python sdlc/tools/sdlc.py validate` exited 0 with legacy warnings for D-001 and D-002; after
  the owner-confirmed synchronization, `python sdlc/tools/sdlc.py issues sync --dry-run` reported
  0 updates and 337 unchanged. The G1/G2 approval records and BL-021 remain authoritative; the
  APICM FRD and approved design artifacts are not edited by this plan.
- T-210's focused regression, APICM suite, tracker suite, documentation suite, record validation,
  tracker validation, and hosted APICM/governance checks have passed. T2 walkthrough evidence and
  its accepted-index limitation are recorded in the test report. The NFR-04 shortfall remains.
- The traceability matrix was generated with the SDLC CLI and validated before the fresh G3
  request; the human approved G3 on 2026-12-18. T-210 has since completed, and its follow-up
  verification is recorded in the test report. Any further change to this plan or its risks must
  be assessed through the existing change workflow rather than treated as covered by this approval.

## CR-029 G3 replan — NFR-04 deferral

CR-029 is approved and REQ-071 was re-baselined in BL-022. G2 was re-reviewed and approved on
2026-12-19 after the architecture marked NFR-04 as deferred. The earlier CR-028 G3 plan above
remains historical; this addendum supersedes only its NFR-04 initial-release exit criterion.
A fresh G3 approval is required before starting any remaining work under this revised plan.

### Revised initial-release scope

- The initial APICM release retains the 12 REQ-071 Must criteria in BL-022: FR-01 through
  FR-09 and NFR-01 through NFR-03. No token-savings claim is permitted.
- The full NFR-04 benchmark remains in the FRD with its original 30% median reduction,
  80% recall@10, and zero-critical-miss thresholds. T-211 is deferred to M66; the earlier
  byte-based estimate (-47.5%) does not meet the criterion and is not a measured result.
- T-211 is not an initial-release exit criterion. It remains todo and depends on T-207/T-210
  evidence plus an owner-authorized local model/tokenizer setup.
- M66 has no committed date, effort estimate, or target release. Q-008 remains open for its
  target schedule; Q-009 remains open for the APICM release version. Published v1.16.0 is not
  reusable for this candidate.

### Deferred follow-up milestone

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---|---|
| M66 — CR-029 deferred NFR-04 verification | T-211 | Unscheduled; release version TBD | Unestimated | Run the fixed 10-task comparison with an authorized local model/tokenizer; report exact per-task context totals where possible, median reduction, mean recall@10, and critical misses against the retained NFR-04 thresholds. Estimates remain labeled and do not count as measured token savings. |

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-211 — Measure NFR-04 context tokens and retrieval quality on the fixed APICM pilot corpus | M66 | Unestimated | T-207, T-210 | Complete only when the local measurement setup is authorized and results, limitations, and threshold outcomes are recorded. Do not start before this G3 approval. |

### G3 impact and verification

- **G1:** affected and re-baselined as BL-022; the approved snapshot preserves the full CR-029 decision.
- **G2:** affected and freshly approved after updating the architecture mapping; the local/opt-in design and data boundaries remain unchanged.
- **G3:** affected by this addendum, T-211's M66 assignment, and the deferral of NFR-04 from initial release acceptance. This addendum is submitted for fresh human G3 review.
- **G4 and deployment:** still require separate fresh human decisions. Resolve Q-009 and create a version-consistent release plan before G4; do not retarget the published v1.16.0 tag.
- **Verification run for this plan update:** re-run traceability, tracker validation, documentation status/tests, and `git diff --check`; report the existing D-001/D-002 legacy warnings separately. No model benchmark or release command is authorized by this plan.

### Post-G3 owner disposition (CR-029/Q-008 and Q-009)

The 2026-12-19 G3 approval applies to the replan above. The owner subsequently selected
v1.17.0 as the initial APICM release target under BL-022 and authorized retiring T-211
without executing the benchmark. The global G4 precondition blocks on any open task, even
in an unscheduled milestone. The tracker cancellation is administrative; NFR-04 remains
deferred and unverified, not withdrawn or passed.

M66 retains the scope, protocol, dependencies, and thresholds above. It remains unscheduled
with no target release or estimate. Once local model/tokenizer tooling is authorized and
follow-up planning begins, register a replacement in M66 linked to T-211, CR-029 and
REQ-071. Initial acceptance still uses the 12 Must criteria in BL-022; do not claim token
savings. The updated delivery plan and traceability require fresh G3 review before G4.

### BUG-013 G3 amendment — concurrent APICM context retrieval

The owner approved G2 on 2026-12-21 after review of the proposed mitigation and concurrency risk
in [ADR-021](../adr/ADR-021-versioned-product-knowledge-and-local-retrieval.md). G3 is affected:
T-212 was not included in the currently approved delivery plan. This amendment adds T-212 to a
separate unscheduled milestone and is submitted for fresh human G3 review. The previous G3
approval remains historical and does not authorize implementation of T-212.

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---|---|
| M67 — BUG-013 concurrent APICM index retrieval | T-212 | Unscheduled; target release TBD | Unestimated | A single transient SQLite lock is retried once and accepted-record retrieval succeeds; persistent lock/contention remains an explicit path-only fallback. The focused regression, APICM test suite, documentation tests, tracker validation and hosted checks are reviewed. Verify supported behavior on Windows/Linux and Python 3.10+ through available CI. |

| Task | Milestone | Estimate | Dependencies | Exit evidence |
|---|---|---:|---|---|
| T-212 — BUG-013 APICM concurrent context lock fallback | M67 | Unestimated | None | Regression proves one transient lock recovers accepted-record context, while persistent failure remains visibly degraded; run focused and related tests, documentation tests, validation and supported platform checks. Record actual results before review/closure. |

#### Impact and verification

- **G1:** unchanged. T-212 does not revise REQ-071 wording, scope, priority, or acceptance criteria.
- **G2:** affected and approved by the owner on 2026-12-21. ADR-021 records the observed lock risk and bounded-retry proposal; ADR-022 and the shared workflow contract remain unchanged.
- **G3:** affected by this task and M67 assignment; this amendment requests fresh human G3 review. T-212 remains blocked until approval.
- **G4/release:** unchanged and still No-go; this task alone does not clear other release findings or authorize merge, release, or deployment.
- **Risk:** one retry may not resolve sustained contention. Preserve the explicit degraded fallback and warning; do not present path-only results as accepted-record context. Effort, capacity, schedule, and target release remain uncommitted.
- **Verification scope:** focused transient-lock and persistent-failure cases, the APICM suite, documentation tests, `sdlc validate`, and Windows/Linux Python 3.10+ CI evidence. The current local reproduction is evidence of the defect, not passing fix evidence.

## CR-030 G3 replan — risk-based SDLC autonomy

CR-030 is baselined in [BL-023](../requirements/baselines/BL-023/manifest.json), and its
architecture was re-reviewed at G2 on 2026-12-21. The existing G3 approval predates CR-030 and
does not authorize implementation. This section and its linked task records are a proposed
replacement G3 plan; implementation remains blocked until a fresh human G3 approval.

The delivery scope covers REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052 and
REQ-072. Implement CLI-managed autonomy profiles and scoped grants, guarded GitHub sync and
verification reuse, plan-bound task eligibility and test exit criteria, exact workspace-scoped
VS Code command guidance, and the required tests and documentation. No runtime service,
dependency, product scaffold, new CI pipeline, external deployment or general-purpose product
command execution is included. Extend the existing Python test harness and governance CI.

### Delivery assumptions and estimate

- **Schedule:** no committed target date. Three sequential milestones use three unscheduled
  one-week iterations; iteration dates remain unset.
- **Team:** one implementation stream. Parimal Shere is owner/reviewer; framework maintenance
  and AI-assisted implementation/testing support are assumed. No parallel staffing is assumed.
- **Effort:** provisional 11.5 person-days, excluding owner review, gate decisions and CI wait
  time. This is an estimate, not a calendar or release commitment.
- **Definition of done:** the existing project definition applies, plus focused regression tests,
  tracker validation, hosted governance CI, task-level documentation outcomes, complete evidence,
  and a full synthetic intake-to-release T3 walkthrough. Synthetic decisions never satisfy real
  gates. G4 and deployment approvals remain human-only.
- All CR-030 implementation tasks are explicitly ineligible for Autonomous review bypass because
  they change approval semantics and require T3. The eligibility tests use separate synthetic
  low-risk and excluded-task fixtures; the approved G3 plan for this CR contains no task marked
  eligible for unattended completion.
- Dates, effort and capacity remain provisional. No configured/product verification command is
  authorized by this plan; command execution follows the applicable owner authorization policy.

### Milestones and iterations

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---:|---|
| M68 — CR-030 autonomy profile and grant foundation | T-213–T-214; REQ-024, REQ-072 | After fresh G3; unscheduled iteration 1 | 2.5 days | CLI-managed profiles/grants, expiry/revocation and audit integrity are implemented with compatible state handling and focused tests. |
| M69 — CR-030 scoped sync, verification and task execution | T-215–T-217; REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052, REQ-072 | After M68; unscheduled iteration 2 | 4.5 days | Sync grants fail closed on stale/out-of-scope plans; one-session verification reuse is fingerprint-bound and isolated; task eligibility and exit criteria are plan-bound. |
| M70 — CR-030 documentation, integration tests and T3 readiness | T-218–T-220; all CR-030 requirements | After M69; unscheduled iteration 3 | 4.5 days | Workflows and guides match behavior; regression tests pass; the T3 synthetic walkthrough and complete G3/G4 readiness evidence are reviewed. |

| Iteration | Dates | Milestone | Tasks | Estimate |
|---|---|---|---|---:|
| 1 | Unscheduled; one week | M68 | T-213, T-214 | 2.5 days |
| 2 | Unscheduled; one week | M69 | T-215–T-217 | 4.5 days |
| 3 | Unscheduled; one week | M70 | T-218–T-220 | 4.5 days |

### Task sequence and acceptance evidence

| Task | Type | REQ links | Estimate | Dependencies | Milestone | Exit evidence |
|---|---|---|---:|---|---|---|
| T-213 — Add CLI-managed autonomy profiles, grants, expiry, revocation and audit | feature | REQ-024, REQ-072 | 1.5d | — | M68 | Assisted remains the default; only owner actions change profile/grant state; grant metadata is CLI-managed, audited, credential-free and fail-closed when malformed, expired or stale. |
| T-214 — Test autonomy profile/grant lifecycle, audit integrity and legacy-state compatibility | test | REQ-024, REQ-072 | 1d | T-213 | M68 | Focused tests cover default/profile changes, grant scope, expiry/revocation, missing or altered audit evidence, and legacy projects without autonomy state. |
| T-215 — Apply only fresh, in-scope GitHub sync operations under active grants | feature | REQ-017, REQ-018, REQ-038, REQ-072 | 1.5d | T-213, T-214 | M69 | A fresh dry-run is bound to the exact repo/Project and allowed create/update set; stale scope, identity/policy changes, close/reopen, unlink or schema changes perform no grant-based writes and require review. |
| T-216 — Add one-session isolated verification grants with command/input fingerprints | feature | REQ-051, REQ-052, REQ-072 | 1.5d | T-213, T-214 | M69 | Reuse requires matching command and trusted-input fingerprints in a runner denying network/credentials and confining writes; missing isolation/input verification requires per-run consent. |
| T-217 — Gate Autonomous task completion on G3 allowlists, complete evidence and unchanged criteria | feature | REQ-024, REQ-036, REQ-051, REQ-072 | 1.5d | T-215, T-216 | M69 | Only explicitly classified task/type/path scopes qualify; prohibited classes and scope drift fail closed; criteria changes require owner reapproval; failures, skips, unsupported/unrun checks and gaps remain visible. |
| T-218 — Update workflows and user/developer guidance for scoped autonomy and the exact command allowlist | doc | REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052, REQ-072 | 1d | T-217 | M70 | README, CHANGELOG, workflows, product instructions and user/developer guides state the default profile, grant scopes/expiry/revocation, fallbacks, owner-only decisions, exact workspace-local read-only commands and documentation outcomes. |
| T-219 — Add CR-030 regression coverage for grants, invalidation, review routing and preserved gates | test | REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052, REQ-072 | 1.5d | T-215–T-217 | M70 | Focused tests cover allowed and denied sync plans, fingerprint/isolation failure, synthetic low-risk eligibility and ineligible task paths, criteria invalidation, and unchanged human gate/deployment controls. |
| T-220 — Run CR-030 synthetic intake-to-release T3 walkthrough and assemble readiness evidence | test | REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052, REQ-072 | 2d | T-218, T-219 | M70 | Full synthetic walkthrough covers Assisted/Balanced/Autonomous boundaries, success and fail-closed paths, evidence gaps and sync preview; it makes no real approval or GitHub write. Record T3 results and readiness evidence separately. |

The critical path is T-213 → T-214 → T-215/T-216 → T-217 → T-218/T-219 → T-220. With one
implementation stream, the estimated total is 11.5 person-days. This dependency estimate is
not a committed schedule; owner reviews and hosted CI can extend elapsed time.

### Definition of done and risk register

- Human decisions remain separate: no profile or grant approves a CR, requirement change, G1–G4,
  risk acceptance, release review or deployment.
- GitHub sync remains one-way and preview-first. The valid-grant path must refuse unexpected
  operations without partially applying the plan. Real writes require the separately authorized
  sync workflow.
- Verification reuse requires an actual isolation boundary and verified trusted inputs; a
  configuration declaration alone is insufficient. No secret values or raw command output are
  retained.
- Autonomous completion requires plan-bound eligibility, unchanged criteria, complete
  requirement links, documentation outcome, passing required checks and task evidence.
- The test report distinguishes passed, failed, skipped, unsupported, unrun and incomplete
  evidence. The T3 walkthrough is synthetic and cannot satisfy real approval records.
- `trace` must cover every active Must requirement, including each changed Must REQ in CR-030.
  Run tracker validation and hosted governance CI; report pre-existing warnings separately.
- No G4 request, merge, release or deployment is authorized by this G3 plan.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A stale or broad grant authorizes an unintended external write | Medium | High | Bind grant and preview to exact target, owner, policy and permitted operations; fail closed and prohibit partial application. |
| Runner cannot enforce isolation or verify trusted inputs on a platform | Medium | High | Disable grant reuse and require per-run consent; never treat declared effects as proof of isolation. |
| Task is incorrectly classified as low risk | Medium | High | Use owner-reviewed G3 task/type/path allowlists; exclude the approved high-risk categories and route unknown scope to review. |
| Reused test criteria no longer cover the changed scope | Medium | High | Fingerprint scope, REQ set, test mapping and command configuration; require owner reapproval on any change and preserve gap reporting. |
| Single-stream capacity or T3 evidence extends the schedule | Medium | Medium | Keep dates unset, plan sequential one-week iterations, and report actual effort and evidence rather than promising a release date. |

### Dependencies, traceability and synchronization

- G1 BL-023 and the CR-030 G2 architecture are approved. This plan and traceability require
  fresh G3 review; the earlier G3 approval is not reused. Implementation remains blocked until
  the owner approves the new G3 request.
- The owner selected three one-week iterations with no committed dates, one implementation
  stream, Parimal Shere as owner/reviewer, and the existing definition of done plus T3 evidence.
- The autonomy task allowlist is scoped to the approved plan. No CR-030 task itself qualifies for
  Autonomous review bypass; synthetic fixtures verify eligible and excluded cases.
- After registering M68–M70 and T-213–T-220, `issues sync --dry-run` reported 12 creates,
  41 updates, 7 reopens, 9 links, and 69 Project-field assignments. The reopens include the
  seven requirements changed by CR-030. Live sync remains pending at the owner's prior request;
  no GitHub write was made. Reopens and other out-of-grant operations require per-run review.
- The traceability matrix, validation result, focused tests and this plan must be reviewed before
  requesting G3. No implementation or test execution for CR-030 is claimed by this plan.

## CR-031 G3 plan - Opt-in tester and QA toolkit

CR-031 is baselined in [BL-024](../requirements/baselines/BL-024/manifest.json), and its
architecture passed G2 on 2026-12-21. The earlier G3 approval predates CR-031 and does not
authorize this work. This section and its linked tracker tasks propose a fresh G3 plan;
implementation remains blocked until human G3 approval.

The scope covers REQ-017, REQ-018, REQ-020, REQ-036, REQ-049, REQ-051, REQ-052, REQ-069, and
REQ-073-REQ-076. It delivers optional defect and test records, early QA, criterion-level
coverage, authorized test-run evidence, regression, UAT, exploratory testing, metrics,
quarantine, and readiness checks. Automatic QA integration stays disabled by default; explicit
QA commands remain available on demand. Advisory findings and skips do not block normal
progression. Only owner-selected strict checks may refuse configured G4 or deployment-readiness
requests.

### Delivery assumptions and schedule

- **Schedule:** no committed target date. Four sequential one-week iterations are planned, with
  dates unscheduled and dependent on approvals and capacity.
- **Team:** no implementation or tester capacity is assumed. Parimal Shere is the recorded
  requirement owner and review contact; delivery staffing is input needed.
- **Effort:** estimates are intentionally unset pending capacity input. Task scope is decomposed
  into bounded changes and tests; no effort or calendar promise is made.
- **Existing foundations:** reuse the Python CLI, `sdlc/tools/test_sdlc.py`, `.github/workflows/ci.yml`,
  and `.github/workflows/sdlc-governance.yml`. This framework change adds no application scaffold,
  separate test harness, new CI pipeline, walking-skeleton service, or runtime deployment.
- **Product instructions:** Parimal reviewed and approved
  [.github/instructions/product.instructions.md](../../.github/instructions/product.instructions.md)
  for the G3 handoff. Include that file as a G3 request artifact.
- **UX:** the optional UX gate is off and the scoped tasks have no UI surface; no UX gate or UI
  tasks are included.
- **Definition of done:** use the planning workflow default: reviewed code, passing relevant local
  and CI tests, verified acceptance criteria, updated documentation (or a reasoned no-update
  outcome), no new lint/security warnings, and task evidence. Additionally, QA-off compatibility,
  on-demand execution while disabled, distinct skip/fail/unrun states, and a synthetic T3
  walkthrough are required.
- Automated product tests run only through the approved `verify` command path. This plan does
  not authorize running discovered commands.

### Milestones and iterations

| Milestone | Scope | Iteration | Target | Exit criteria |
|---|---|---|---|---|
| M71 - QA configuration and defect lifecycle | T-221-T-225; REQ-017, REQ-018, REQ-049, REQ-073 | 1 | Unscheduled; one week | CLI-managed QA defaults, on-demand/skip behavior, defect lifecycle and optional GitHub projection are implemented with focused compatibility and state tests. |
| M72 - Testability, criteria and case design | T-226-T-229; REQ-020, REQ-074-REQ-076 | 2 | Unscheduled; one week | Stable criterion identifiers, testability review, case mapping, coverage states, NFR targets, environment/data declarations and focused tests are complete. |
| M73 - Test runs, regression and tester sessions | T-230-T-233; REQ-051, REQ-052, REQ-075 | 3 | Unscheduled; one week | Per-build run evidence uses existing authorized verification; regression tiers, optional UAT and exploratory records are tested and documented. |
| M74 - Metrics, readiness, documentation and T3 | T-234-T-237; REQ-017, REQ-020, REQ-036, REQ-049, REQ-051, REQ-069, REQ-073-REQ-076 | 4 | Unscheduled; one week | Metrics and quarantine are honest about missing evidence; owner-selected strict checks stay within scope; documentation, regression, validation and T3 evidence are complete. |

| Iteration | Dates | Milestone | Tasks | Estimate |
|---|---|---|---|---|
| 1 | Unscheduled | M71 | T-221-T-225 | Input needed |
| 2 | Unscheduled | M72 | T-226-T-229 | Input needed |
| 3 | Unscheduled | M73 | T-230-T-233 | Input needed |
| 4 | Unscheduled | M74 | T-234-T-237 | Input needed |

### Task sequence and acceptance evidence

| Task | Type | REQ links | Depends on | Milestone | Planned exit evidence |
|---|---|---|---|---|---|
| T-221 - Add CLI-managed QA settings, on-demand commands and skip records | feature | REQ-073-REQ-076 | - | M71 | Missing QA state defaults to disabled; explicit commands still work; enabling, disabling and skip records are CLI-managed and audited; skip is never pass. |
| T-222 - Implement defect records, lifecycle transitions and root-cause categories | feature | REQ-073 | T-221 | M71 | Defect fields, status history, links and root-cause categories are recorded; legacy bug tasks remain readable. |
| T-223 - Require independent named fix verification and retest outcomes | feature | REQ-049, REQ-073 | T-222 | M71 | Verifier differs from fixer by declared name, result cites a build, and failed retest reopens the defect; self-reported identity limits are visible. |
| T-224 - Project optional defect severity, priority and status fields | feature | REQ-017, REQ-018, REQ-073 | T-222 | M71 | QA-enabled sync previews dedicated defect fields; QA-disabled sync remains unchanged; every external write follows fresh preview and authorization. |
| T-225 - Test QA defaults, skip behavior and defect lifecycle compatibility | test | REQ-017, REQ-049, REQ-073 | T-221-T-224 | M71 | Tests cover disabled-mode behavior, legacy state, all defect transitions, actor separation, skip versus pass and project-field preview. |
| T-226 - Add optional testability review and stable criterion identifiers | feature | REQ-020, REQ-074 | T-221 | M72 | Review is callable on demand and reports vague/unobservable criteria and missing positive, negative or boundary cases; stable AC IDs are not reused. |
| T-227 - Register test cases and report criterion-level coverage | feature | REQ-074, REQ-075 | T-226 | M72 | Cases map to REQ/AC IDs and test levels; coverage reports covered, partial or uncovered from case evidence, never task completion alone. |
| T-228 - Record NFR verification targets, environments and data declarations | feature | REQ-074, REQ-076 | T-221 | M72 | Test plans record target/threshold, tool, environment, build/configuration and synthetic/masked data status; unknowns remain input needed. |
| T-229 - Test testability review, criterion coverage and NFR planning | test | REQ-020, REQ-074-REQ-076 | T-226-T-228 | M72 | Focused tests cover stable IDs, partial/uncovered criteria, non-blocking review, missing NFR inputs and no false coverage. |
| T-230 - Record per-build test runs through authorized verification commands | feature | REQ-051, REQ-052, REQ-075 | T-221, T-227 | M73 | Runs record build, environment, case/suite mapping, result and redacted evidence; named commands use existing `verify` authorization only. |
| T-231 - Plan smoke, sanity and full regression from change impact | feature | REQ-075 | T-226, T-230 | M73 | Regression tier and rationale use impact candidates; unrun suites remain visible and recommendations stay non-blocking by default. |
| T-232 - Record optional UAT sign-off and exploratory test sessions | feature | REQ-075 | T-221 | M73 | UAT scripts and time-boxed exploratory charters/results are optional, independently runnable, and do not replace G4. |
| T-233 - Test run evidence, regression selection, UAT and exploratory records | test | REQ-051, REQ-075 | T-230-T-232 | M73 | Tests distinguish pass/fail/skip/unrun and verify build-scoped evidence, opt-in manual sessions and regression recommendations. |
| T-234 - Calculate scoped QA metrics with explicit unavailable states | feature | REQ-076 | T-222, T-230 | M74 | Defined metrics include source counts and build/release scope; zero/missing denominators and unreliable LOC are unavailable, never inferred. |
| T-235 - Add quarantine tracking and owner-selected readiness checks | feature | REQ-073, REQ-076 | T-223, T-230, T-234 | M74 | Quarantine owner/expiry is visible and never passes; only individually selected G4/deployment checks can refuse requests. |
| T-236 - Update QA workflows, templates and framework documentation | doc | REQ-069, REQ-073-REQ-076 | T-224, T-229, T-233-T-235 | M74 | Workflows, test-plan/report/bug templates, guides, README and changelog explain the optional behavior, evidence limits and strict-check boundaries. |
| T-237 - Run CR-031 regression suite and synthetic T3 walkthrough | test | REQ-017, REQ-020, REQ-036, REQ-049, REQ-051, REQ-073-REQ-076 | T-225, T-229, T-233, T-235, T-236 | M74 | Full synthetic workflow covers QA disabled, advisory, selected strict checks, skip-and-run-later, failure paths and existing behavior; no synthetic decision approves a real gate. |

The dependency critical path is T-221 -> T-227 -> T-230 -> T-234 -> T-235 -> T-236 -> T-237,
with T-223 and T-233 also required before readiness. Elapsed duration is unknown until delivery
capacity and task effort are supplied.

### Definition of done and risk register

- Preserve backward compatibility: no automatic QA behavior while disabled; explicit QA commands
  remain available on demand.
- Advisory mode and skip records never block normal progression or count as passes. Strict mode
  stays off unless a named owner selects specific G4/deployment checks.
- Requirement-level coverage is based on stable criterion-to-case links and recorded outcomes.
  Failures, skips, quarantines and unrun/unsupported tests remain separate.
- Only configured, owner-authorized verification commands may execute. No discovered commands,
  raw outputs, credentials or production personal data are retained.
- Metrics state their formula, source counts, build/release scope and denominator availability.
- Follow the default definition of done and complete the planned T3 synthetic walkthrough.
  G4 and deployment approvals remain human-only.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| QA becomes a blocker when a project has not opted in | Medium | High | Disabled mode has no automatic checks; advisory is default; test disabled-mode compatibility and exact strict-check boundaries. |
| Self-reported verifier names imply stronger identity assurance than exists | Medium | High | Require distinct names, audit the decision, and explicitly disclose that the CLI does not authenticate actors. |
| Metrics are misleading because inputs, LOC or release windows are incomplete | Medium | Medium | Show definitions and source counts; mark unavailable denominators as unavailable and scope every comparison. |
| QA state grows or concurrent updates lose records | Medium | Medium | Use validated atomic CLI writes, audit changes and focused malformed/legacy/concurrency tests; partition only through a reviewed schema change. |
| GitHub sync reopens requirements and writes many linked issues | Medium | High | Preview the complete plan, identify all reopens/links/field writes, require fresh per-run confirmation and leave sync pending if declined. |

### Dependencies, traceability and synchronization

- G1 BL-024 and G2 are approved. This G3 request is new for CR-031; prior G3 approval does
  not authorize implementation. No implementation begins before human G3 approval.
- Product-specific instructions were reviewed and approved by Parimal for this G3 handoff; include
  the reviewed file as a gate artifact. Its `Verified commands` section remains empty.
- Documentation is enabled. Each feature task has a planning-stage documentation outcome pointing
  to this delivery plan; reassess and update the outcome with actual paths or a reasoned
  no-update decision before task review.
- Existing Python tests and CI are reused. Exact product-test execution still requires the
  applicable verification-command authorization.
- The initial sync preview proposed 21 issue creations (4 milestones and 17 tasks), 12 issue
  updates, 8 requirement-issue reopens, 21 links, 4 GitHub milestones, 21 Project items and 109
  Project field assignments; 347 items were unchanged, with no closes or unlinks. The reopens
  were REQ-017 (#20), REQ-018 (#21), REQ-020 (#73), REQ-036 (#118), REQ-049 (#177), REQ-051
  (#179), REQ-052 (#180) and REQ-069 (#301). The owner authorized this preview. The first sync
  partially applied and exited 2 after GitHub failed to return issue IDs for T-235 and REQ-073.
  A fresh dry-run now shows 3 links and 88 Project field assignments remaining; all issue
  creations, updates and reopens have been applied. The remaining links are T-235 (#391) under
  REQ-073 (#369), T-236 (#392) under REQ-069 (#301), and T-237 (#393) under REQ-017 (#20).
  The owner authorized and the residual sync applied all 3 links and 88 Project field
  assignments. A subsequent preview proposed 16 follow-up issue-body updates for T-222 through
  T-237; those were separately authorized and applied. The final dry-run is clean (0 creates,
  updates, closes, reopens, links, unlinks or field changes).
- Traceability must show a task for every active must requirement, including changed REQ-017,
  REQ-049 and REQ-051. Local `validate` exited 0 with only legacy deployment warnings for D-001
  and D-002. The latest observed hosted governance run succeeded on `release/R1.0-candidate` at
  [commit 7c7e07e](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50835074668);
  local HEAD is `603ecea`, so that run does not verify this uncommitted G3 package.

## CR-032 G3 plan — APICM reconciliation and batch review

Status: G1 BL-025 and G2 are approved. The owner reviewed the revised
[product instructions](../../.github/instructions/product.instructions.md) on 2026-12-22; that
review is recorded in the G3 request summary. No implementation is authorized until G3 is
approved.
Scope: REQ-071 FR-06 under [CR-032](../requirements/changes/CR-032.md).

### Summary and milestones

- Six tasks, T-238–T-243, in one milestone, M75.
- Provisional effort: 7 person-days over two one-week iterations, excluding approval and review
  wait time. Dates are approval-based and not a commitment.
- Critical path: T-238 → T-239 → T-240 → T-241 → T-243 (about 6 person-days).
- Reuse the repository's existing Python test harness, CI and project scaffold. No new runtime
  dependency or deployable service is planned.

| Milestone | Scope | Iteration | Tasks | Estimate | Exit criteria |
|---|---|---:|---|---:|---|
| M75 — CR-032 APICM reconciliation and batch review | REQ-071 | 1–2 | T-238–T-243 | 7d | Recovered evidence clears only cache invalidations; no more than one pending proposal remains per record; citation-only proposals are reviewable; owner/delegate batch review rechecks hashes and refuses stale items; focused regression, docs, and T2 walkthrough evidence are complete. |

### Iterations and effort

| Iteration | Milestone | Estimate | Tasks | Exit |
|---|---|---:|---|---|
| 1 | M75 — CR-032 APICM reconciliation and batch review | 3.5d | T-238–T-240 | Refresh reconciliation, per-record deduplication, citation-only proposal generation, and batch-review implementation are complete. |
| 2 | M75 — CR-032 APICM reconciliation and batch review | 3.5d | T-241–T-243 | Focused tests, documentation, T2 workflow walkthrough, and validation evidence are complete. |

### Team and definition of done

- Product owner and final approver: Parimal Shere.
- Implementation, testing and documentation support: AI assistant, only after fresh G3 approval
  and one task at a time. No additional team capacity is assumed.
- Acceptance criteria are verified with focused tests and a T2 walkthrough. Stale, skipped,
  unsupported, or unrun checks remain explicit.
- Existing APICM disabled-mode behavior remains unchanged. Accepted records are not changed by
  refresh; citation-only updates require configured owner/delegate acceptance.
- Relevant guides and workflows are updated, and the task evidence records exact verification
  commands and outcomes. No release or deployment is authorized by this plan.

### CR-032 backlog

| Task | Type | Requirement links | Estimate | Depends on | Milestone |
|---|---|---|---:|---|---|
| T-238 — Reconcile APICM evidence invalidations and deduplicate pending proposals | change | REQ-071 | 1d | — | M75 |
| T-239 — Propose citation-only APICM refreshes with updated evidence references | change | REQ-071 | 1d | T-238 | M75 |
| T-240 — Add owner and delegate batch review with per-item hash rechecks | change | REQ-071 | 1.5d | T-239 | M75 |
| T-241 — Test APICM reconciliation, citation refresh and batch review safeguards | test | REQ-071 | 1.5d | T-240 | M75 |
| T-242 — Update APICM workflows and user, developer and operations guidance | doc | REQ-071 | 1d | T-240 | M75 |
| T-243 — Run CR-032 T2 walkthrough and assemble verification evidence | test | REQ-071 | 1d | T-241, T-242 | M75 |

### CR-032 risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-032-1 | Refresh clears an invalidation although cited evidence is still changed | Medium | High | Implementer | Recompute every relevant citation snapshot; clear only when the accepted evidence matches; test partial and recovered evidence. |
| R-032-2 | Deduplication hides a newer actionable change | Medium | High | Implementer | Keep or replace the canonical pending proposal with the latest evidence; test repeated refreshes and changing evidence hashes. |
| R-032-3 | Evidence changes between batch preview and application | Medium | High | Implementer | Recheck each record and evidence fingerprint immediately before writing; refuse and report stale items without changing their accepted records. |
| R-032-4 | Batch review weakens owner/delegate authority | Low | High | Product owner + implementer | Reuse configured reviewer authorization and typed confirmation; test unauthorized actors and exclusions. |
| R-032-5 | Platform differences break the standard-library fallback or indexing behavior | Medium | Medium | Implementer | Run the focused APICM suite on the required Windows/Linux Python matrix and disclose any unrun checks. |

### CR-032 dependencies and review

- G1 BL-025 is approved and G2 is approved for the CR-032 design. G3 is affected and must be
  freshly requested; previous G3 approval is not reused.
- The product owner must review `.github/instructions/product.instructions.md` before the G3
  request. Include the reviewed file as G3 evidence and record the review in the request summary.
- The GitHub Project remains a one-way projection. The current dry-run proposes 7 creations
  (M75 and T-238–T-243), 20 issue-body updates, reopening REQ-071, 6 task links, and 40 Project
  field updates; 360 items are unchanged. No sync was applied; wait for explicit owner
  confirmation before applying the preview.
- Implementation, tests against the live review queue, and any release activity wait for fresh
  G3 approval; G4 and deployment approvals remain separate.

## CR-034 G3 plan — bounded batch delivery and evidence automation

Status: Draft for G3 review. G1 baseline [BL-026](../requirements/baselines/BL-026/manifest.json)
and the CR-034 G2 design are approved. The earlier G3 and G4 approvals predate this change and
do not authorize CR-034 implementation or release.
Scope: REQ-038, REQ-049, REQ-051 and REQ-072 under
[CR-034](../requirements/changes/CR-034.md), using the approved design in
[architecture section 31](../design/architecture.md#31-cr-034-reduce-sdlc-change-delivery-cycle-time)
and [ADR-025](../adr/ADR-025-batched-sdlc-delivery-and-gate-evidence.md).

### Planning context and summary

- Thirteen tasks, T-244–T-256, across four milestones, M76–M79.
- Schedule: approval-based, no committed target date, and four sequential unscheduled one-week
  iterations.
- Team: Parimal Shere is owner/reviewer; one implementation stream is assumed after fresh G3
  approval; no additional capacity is assumed.
- Effort estimates remain unset until capacity is known. Iteration length is a planning cadence,
  not a release commitment.
- Reuse the existing Python CLI, `sdlc/tools/test_sdlc.py`, and hosted governance CI. No runtime
  dependency, new application scaffold, or deployable service is planned.
- Use the project definition of done plus requirement-mapped focused tests, documentation
  outcomes, `validate`, required hosted governance CI, and a synthetic T3 walkthrough. Synthetic
  events never create real approvals or authorize GitHub writes.
- No CR-034 task is classified for Autonomous completion bypass. The single-use batch
  authorization is separate from autonomy profiles and does not complete tasks or bypass review.

### Milestones and iterations

| Milestone | Scope | Iteration | Tasks | Exit criteria |
|---|---|---:|---|---|
| M76 — CR-034 batch authorization and task guards | REQ-049, REQ-072 | 1 | T-244, T-245, T-251 | Batch plans bind to the approved G3 plan and exact task IDs; dependency and stop-condition guards preserve individual evidence and review. |
| M77 — CR-034 pending Project sync and batch reconciliation | REQ-038, REQ-072 | 2 | T-246, T-247, T-252 | Pending actions are durable and resolve only when a later successful sync covers them; batch previews remain fresh and separately confirmed. |
| M78 — CR-034 verification binding, gate evidence and timing | REQ-049, REQ-051 | 3 | T-248–T-250, T-253 | Verification freshness is candidate-bound; gate packets are deterministic and hash-bound; timing exposes missing and overlapping intervals. |
| M79 — CR-034 regression, documentation and T3 readiness | All CR-034 requirements | 4 | T-254–T-256 | Documentation, T3 synthetic walkthrough and hosted governance CI are evidenced before initial release. The current-workflow baseline and comparative pilot are post-release improvement work; measure a comparable baseline before setting a target, and make no savings claim before comparison. |

| Iteration | Dates | Milestone | Tasks | Estimate |
|---|---|---|---|---|
| 1 | Unscheduled; one week | M76 | T-244, T-245, T-251 | Input needed |
| 2 | Unscheduled; one week | M77 | T-246, T-247, T-252 | Input needed |
| 3 | Unscheduled; one week | M78 | T-248–T-250, T-253 | Input needed |
| 4 | Unscheduled; one week | M79 | T-254–T-256 | Input needed |

### Task sequence and acceptance evidence

| Task | Type | REQ links | Depends on | Milestone | Planned exit evidence |
|---|---|---|---|---|---|
| T-244 — Add CLI-managed single-use batch plans and authorization | change | REQ-072 | — | M76 | Owner opt-in binds one use to the current approved G3 plan fingerprint and exact named task IDs; the finite selection is the limit, with no added numeric cap. |
| T-245 — Enforce batch task scope, dependencies, stop conditions, and evidence | change | REQ-049, REQ-072 | T-244 | M76 | Unmet dependencies, scope drift, missing evidence, and failed checks stop the batch; task transitions, evidence, documentation outcomes, and human reviews remain individual. |
| T-246 — Persist pending Project sync actions and resolve only covered outcomes | change | REQ-038, REQ-072 | — | M77 | Declined, failed, and unapplied actions are CLI-managed and visible; a later successful sync clears only actions it demonstrably covers. |
| T-247 — Group batch sync previews and preserve G4 and deployment checkpoints | change | REQ-038, REQ-072 | T-245, T-246 | M77 | One fresh complete preview is produced at batch completion or stop; application requires per-run confirmation; separate G4 and deployment previews remain. |
| T-248 — Bind staged verification to candidate and relevant-input fingerprints | change | REQ-051 | — | M78 | Focused checks remain available during implementation; release regression is bound to the approved command, candidate revision and relevant inputs, and invalidated results require reruns. |
| T-249 — Generate deterministic hash-bound gate evidence packets | change | REQ-049 | T-246, T-248 | M78 | A read-only deterministic packet includes current tracker, artifact hashes, traceability, validation, verification, open questions and pending sync; generation cannot request or approve a gate. |
| T-250 — Report cycle time from structured events with missing and overlapping intervals | change | REQ-049, REQ-051 | — | M78 | Reports use recorded events only, expose unavailable timestamps and overlaps, and neither invent nor double-count durations. |
| T-251 — Test batch authorization, plan binding, dependencies, and evidence-preserving stops | test | REQ-049, REQ-072 | T-244, T-245 | M76 | Focused tests cover exact task scope, one-use/replay refusal, stale plans, dependencies, stop behavior, and no completion or review bypass. |
| T-252 — Test pending sync lifecycle, coverage resolution, and batch checkpoints | test | REQ-038, REQ-072 | T-246, T-247 | M77 | Tests distinguish declined, failed, and unapplied previews; only later successful coverage resolves pending actions; existing grant scope is unchanged. |
| T-253 — Test verification freshness, gate-packet determinism, and timing edge cases | test | REQ-049, REQ-051 | T-248–T-250 | M78 | Tests cover candidate/input invalidation, deterministic packet hashes, and missing/overlapping timing without false success. |
| T-254 — Update CR-034 workflows, templates, and user and developer guidance | doc | REQ-038, REQ-049, REQ-051, REQ-072 | T-247–T-250 | M79 | Workflows and guides describe opt-in batching, sync confirmation/pending state, staged verification, gate packets, timing limits, and documented outcomes. The product instructions remain grounded in approved design. |
| T-255 — Run CR-034 synthetic T3 walkthrough and assemble readiness evidence | test | REQ-038, REQ-049, REQ-051, REQ-072 | T-251–T-254 | M79 | Synthetic success and fail-closed paths are exercised without real approvals or external writes; required hosted governance CI and all evidence gaps are reported. |
| T-256 — Capture current-workflow baseline for the next comparable 7–10-task CR before live pilot | test | REQ-049, REQ-051 | T-250 | M79 | Prospectively record a comparable current-workflow baseline before a live batch pilot; if no suitable CR or timestamps are available, report the gap and defer targets and savings claims. |

The implementation critical paths are T-244 → T-245 → T-247 → T-252 and T-248 → T-249 →
T-253, followed by T-254 and T-255. T-250 → T-256 captures the timing baseline dependency.
Elapsed duration is unknown until delivery capacity and task estimates are supplied.

### Definition of done and risk register

- Keep batch authorization one-use and bound to the approved plan, exact task IDs, dependency
  order, and policy; it cannot mark tasks done or bypass evidence, review, or documentation.
- Keep GitHub a one-way projection. Previews are fresh, writes require explicit per-run
  confirmation, pending outcomes remain visible, and the G4/deployment checkpoints are separate.
- Bind verification to the exact approved command configuration and current candidate inputs.
  Failures, skips, unsupported/unrun checks, stale evidence, and coverage gaps remain distinct.
- Treat gate packets as generated evidence, not proof of success or approval. Keep them
  deterministic, hash-bound, read-only, and explicit about missing inputs.
- Report timing only from structured records; do not infer missing intervals or claim improvement
  before a measured baseline and comparable pilot exist.
- Complete the default project definition of done, requirement-mapped focused tests, documentation
  outcomes, tracker validation, hosted governance CI, and synthetic T3 walkthrough. G4 and
  deployment approval remain separate human decisions.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A stale or overbroad authorization starts unintended tasks | Medium | High | Bind to exact G3 plan and task IDs; validate dependencies and fingerprints before use; refuse replay and scope drift. |
| Declined or partial sync work is lost or incorrectly cleared | Medium | High | Persist the preview plan and actions; resolve only after a successful sync demonstrably covers them; test partial and stale cases. |
| Stale verification or generated packets appear current | Medium | High | Bind evidence to command/candidate/input hashes; preserve explicit stale, failed, skipped, unsupported, and unrun states. |
| Sparse or overlapping events create false cycle-time claims | Medium | High | Report missing intervals and overlaps; use no imputed or double-counted durations; make improvement targets contingent on comparison. |
| No comparable 7–10-task CR or hosted CI result is available when needed | Medium | Medium | Keep the pilot and targets deferred until baseline data and required CI evidence exist; do not claim savings. |

### Dependencies, traceability and synchronization

- G1 BL-026 and G2 are approved. CR-034 affects G3, so this is a fresh G3 request; the earlier
  G3 approval is not reused. No implementation starts before human G3 approval. The prior G4
  approval does not authorize release of CR-034 changes.
- The owner confirmed no committed target date, one-week iterations, one implementation stream,
  no additional capacity, and estimates left unset until capacity is known. The project default
  definition of done is extended with the CR-034 T3 walkthrough and hosted governance CI.
- The revised [product instructions](../../.github/instructions/product.instructions.md) are
  included for owner review before G3. Record that review in the G3 request summary and include
  the reviewed file as a request artifact.
- The CR-034 tasks are linked to all affected requirements and CR-034. Traceability must show
  mapped tasks for every affected active Must requirement; `validate` must report no missing
  documentation outcomes.
- The confirmed Project sync created the 4 milestones and 13 task issues, updated and reopened
  the 4 affected requirement issues, and linked 12 tasks before the first attempt exited 2
  because GitHub did not return issue IDs for T-256 or REQ-049. A fresh residual preview showed
  one remaining link and 64 Project-field assignments; after separate confirmation, both were
  applied successfully. A follow-up preview proposed 9 task issue-body updates; those were also
  separately confirmed and applied. The final `issues sync --dry-run` is clean (0 creates,
  updates, closes, reopens, links, unlinks, or Project-field changes; 404 unchanged). No sync
  actions remain pending.

## CR-033 fresh G3 plan (working draft)

Status: Draft for owner review; implementation is not authorized before a fresh G3 approval.

### Planning context and summary

- Ten tasks, T-257-T-266, are linked to REQ-071 and CR-033 in milestone M80.
- The scope is the approved CR-033 change to APICM freshness, coverage, proposals, anchored
  citation invalidation, and informational lifecycle visibility. It does not add a service,
  runtime deployment, product dependency, or lifecycle refusal path.
- No target date is committed. Parimal Shere is owner/reviewer; one implementation stream is
  assumed, with no additional capacity. Iterations are one week, but task estimates and calendar
  placement remain input needed; iteration groupings below are provisional sequencing only.
- This is a brownfield change. Reuse the existing Python CLI, standard-library test suites, and
  hosted governance CI; project scaffold, test harness, CI bootstrap, and walking-skeleton tasks
  are not repeated.
- The ten-task plan is within the nominated 7-10-task range for CR-033 as a prospective
  cycle-time candidate. This count is not a measured baseline or a savings claim. Task timing
  remains subject to available structured events and must disclose missing or overlapping
  intervals.
- G2-approved product instructions are updated for CR-033 and await owner review before the
  G3 request: [product.instructions.md](../../.github/instructions/product.instructions.md).

### Milestone and iterations

| Milestone | Scope | Target | Exit criteria |
|---|---|---|---|
| M80 - CR-033 APICM freshness, repair, and lifecycle visibility | REQ-071 (FR-06, FR-07, FR-08) | None committed | Implement the approved acceptance criteria; preserve owner/delegate knowledge review and non-blocking lifecycle behavior; complete T2 evidence, documentation, validation, and hosted CI advisory verification. |

| Iteration | Dates | Milestone | Tasks | Estimate |
|---|---|---|---|---|
| 1 | Unscheduled; one-week cadence | M80 | T-257-T-259 | Input needed |
| 2 | Unscheduled; one-week cadence | M80 | T-260-T-262 | Input needed |
| 3 | Unscheduled; one-week cadence | M80 | T-263-T-265 | Input needed |
| 4 | Unscheduled; one-week cadence | M80 | T-266 | Input needed |

These are dependency-oriented planning groups, not committed delivery dates or estimates.

### Task sequence and acceptance evidence

| Task | Type | REQ links | Depends on | Milestone | Estimate | Planned exit evidence |
|---|---|---|---|---|---|---|
| T-257 - Add stable anchored-citation resolution and content fingerprints | change | REQ-071 | - | M80 | Input needed | A symbol/section locator follows an unchanged anchor when lines move; a change to the anchored content invalidates it and identifies the anchor/range without source text. Unanchored citations retain whole-file behavior. |
| T-258 - Add APICM freshness and coverage report | change | REQ-071 | T-257 | M80 | Input needed | One report shows accepted records as current/invalid with reasons, proposal counts by kind, and active requirements without accepted knowledge; completion exits zero. |
| T-259 - Detect uncovered evidence and manage pending-proposal summaries and deferrals | change | REQ-071 | T-258 | M80 | Input needed | Refresh identifies changed/added eligible paths and changed requirements without accepted citations; pending-only listing includes a summary, and deferral records a named owner and rationale. |
| T-260 - Create validated new-record and repair proposals with owner/delegate acceptance | change | REQ-071 | T-257, T-259 | M80 | Input needed | Draft new-record and corrected-claim/citation repair proposals remain separate from accepted records until owner/delegate acceptance; proposals contain no source excerpts. |
| T-261 - Integrate informational refresh and summaries at review, status, and G4 | change | REQ-071 | T-258, T-259 | M80 | Input needed | Code-task review refreshes or prompts for refresh; `status` and G4 evidence show the same summary. No task transition, gate request, or deployment is refused due to APICM status. |
| T-262 - Run the APICM freshness report as a non-failing hosted CI advisory | chore | REQ-071 | T-258 | M80 | Input needed | Hosted CI invokes the same report as an advisory; report findings do not fail the build and disabled-mode behavior remains unchanged. |
| T-263 - Test anchors, freshness, coverage, and proposal authoring behaviors | test | REQ-071 | T-257, T-258, T-259, T-260 | M80 | Input needed | Requirement-mapped tests cover unrelated-file edits, anchor changes/movement, unanchored fallback, report counts, uncovered candidates, proposal creation/repair, deferral, ownership, and source-text exclusion. |
| T-264 - Test non-blocking task review, status/G4 summaries, and advisory CI | test | REQ-071 | T-261, T-262 | M80 | Input needed | Tests prove the same summary appears at each required checkpoint and never blocks transitions, gates, deployments, or builds. |
| T-265 - Update APICM workflows and user, developer, and operations guides | doc | REQ-071 | T-260, T-261, T-262 | M80 | Input needed | Updated workflow and user/developer/operations documentation describes the new report, proposal and lifecycle behavior, anchored citation semantics, and disabled-mode compatibility; record each documentation outcome. |
| T-266 - Run CR-033 T2 verification and capture structured timing evidence | test | REQ-071 | T-263, T-264, T-265 | M80 | Input needed | Run focused REQ-071 tests, `test_apicm.py`, `test_sdlc.py`, `test_docs.py`, `validate`, a freshness report, anchored-citation churn demonstration, repair-proposal preview for PK-UX-REFERENCES-OFFLINE, and hosted CI including the advisory. Record `cr timing CR-033` only from structured events, expose missing/overlapping intervals, and make no improvement claim. |

The critical paths are T-257 -> T-258 -> T-259 -> T-260 -> T-263 -> T-266 and
T-258 -> T-261/T-262 -> T-264 -> T-266. Estimates remain unset; elapsed duration and iteration
placement are unknown.

### Definition of done and risk register

- Meet the project definition of done: peer review, passing local and hosted checks, verified
  acceptance criteria, updated documentation or recorded no-update rationale, no new lint or
  security warnings, and task evidence.
- Map all CR-033 acceptance criteria to REQ-071 tests and record the T2 results and exact
  verification commands. Report failures, skips, unsupported checks, and unrun checks distinctly.
- Keep anchor invalidation citation-specific, source-free, and whole-file-compatible for
  unanchored citations.
- Keep APICM proposal publication owner/delegate-controlled and lifecycle freshness signals
  informational only.
- Keep the freshness job advisory and non-failing; no new runtime deployment or performance
  claim is included.

| Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|
| Anchor resolution misses a relevant content change or misidentifies a moved anchor | Input needed | High | Parimal Shere | Stable locators, whole-file behavior for unanchored citations, and tests for unrelated edits, movement, content changes, and unresolved anchors. |
| Lifecycle freshness integration accidentally blocks normal progression | Low (proposed) | High | Parimal Shere | Keep all signals informational; test task review, `status`, G4, and deployment behavior. |
| Draft or repair proposals alter accepted knowledge or expose source text | Low (proposed) | High | Parimal Shere | Separate local proposals from accepted records; require owner/delegate acceptance; test no-write and no-source-text properties. |
| Hosted freshness checks change build outcomes | Low (proposed) | Medium | Parimal Shere | Run the same report as a non-failing advisory and test enabled/disabled compatibility. |
| Sparse or overlapping event timestamps create misleading cycle-time claims | Medium (proposed) | Medium | Parimal Shere | Use structured events only, disclose missing/overlapping intervals, and make no savings claim. |

Likelihood ratings marked proposed require owner review; they are not verified measurements.

### Dependencies, traceability, and synchronization

- G1 BL-027 and G2 are approved. CR-033 affects G3, so the prior G3 approval is not reused.
  Do not start implementation before the fresh G3 approval.
- Task estimates remain unset and the one-week cadence is not a schedule commitment. No
  additional team capacity or target date is assumed.
- Review [product.instructions.md](../../.github/instructions/product.instructions.md) before
  the G3 request; include the reviewed file and record the owner's review in the request
  evidence.
- Run `trace --out docs/pm/traceability.md` and `validate`; every task is linked to REQ-071 and
  CR-033, and every affected active Must requirement remains traceable.
- `issues sync --dry-run --checkpoint CR-033-G3` previewed 11 creates, 26 issue-body updates,
  1 reopen, 10 links, and 54 Project-field assignments; 378 items were unchanged. It proposed
  no closes, unlinks, label changes, or Project schema changes. The preview is unapplied, and
  no GitHub writes were made.
- GitHub Project synchronization is deferred until the end of CR-033 at the owner's direction.
  The G3 preview may become stale as tracker state changes; produce a fresh complete preview at
  the agreed end checkpoint and apply only after explicit confirmation.

## BUG-014 G3 amendment — partial GitHub sync reconciliation

Status: Draft for fresh G3 review. G1 baseline [BL-028](../requirements/baselines/BL-028/manifest.json)
and the CR-035 G2 design are approved. The earlier G3 approval predates this defect and does not
authorize implementation of T-267.

Scope: REQ-038 and REQ-072 under [CR-035](../requirements/changes/CR-035.md), addressing
[BUG-014](../test/bugs/BUG-014-pending-sync-actions-remain-unresolved.md) using the approved
partial-sync design in [ADR-025](../adr/ADR-025-batched-sdlc-delivery-and-gate-evidence.md) and
[architecture section 31](../design/architecture.md#31-cr-034-reduce-sdlc-change-delivery-cycle-time).

### Planning context and summary

- One bug task, T-267, in one unscheduled milestone, M81. It is linked to REQ-038, REQ-072,
  CR-034 (origin), and CR-035 (remediation).
- No target date, additional capacity, or task estimate is committed. Reuse the existing
  approval-based schedule, one implementation stream, and one-week planning cadence.
- Reuse the existing Python CLI, `sdlc/tools/test_sdlc.py`, and hosted governance CI; no runtime
  dependency or deployable service is planned.
- Verification is T2 because the approved fix updates assistant-facing product instructions.
  Include focused automated checks, validation, hosted governance CI, and a synthetic walkthrough
  of the affected failure/recovery flow. The walkthrough must perform no GitHub writes and stop
  before any real gate approval.
- G1 BL-028 contains the requirement-neutral classification; no requirement text or acceptance
  criteria changes are planned.

### Milestone and task

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---|---|
| M81 — BUG-014 partial GitHub sync reconciliation | T-267; REQ-038, REQ-072 | Unscheduled; target release TBD | Unestimated | Confirmed applied actions are resolved only after read-only verification of their intended GitHub postconditions; failed, uncertain, and unverifiable actions remain pending with reasons. Focused tests, related tests, docs tests, validation, hosted governance CI, and the synthetic T2 walkthrough are reviewed. |

| Task | Type | REQ links | Depends on | Milestone | Estimate | Planned exit evidence |
|---|---|---|---|---|---|---|
| T-267 — BUG-014 successful sync leaves failed-sync actions unresolved | bug | REQ-038, REQ-072 | — | M81 | Unestimated | Regression covers partial application, verified remote-state recovery, and unknown outcomes; verification performs no writes; action-ID overlap or a clean dry-run alone does not resolve work. Record focused and related tests, docs tests, `validate`, hosted governance CI, and the synthetic T2 walkthrough. |

### Impact, risks, and synchronization

- **G1:** reviewed in BL-028; unchanged by this implementation plan.
- **G2:** approved for the CR-035 design. Update the product-specific instructions only from the
  approved architecture and ADR, and include the reviewed file in the G3 request.
- **G3:** affected because T-267 was not in the prior approved plan. This amendment requests a
  fresh human G3 review; do not start T-267 before approval.
- **G4/release:** unchanged and separate. This task does not authorize merge, release, or deployment.
- **Risk:** incorrect remote-state matching could falsely resolve pending work. Require exact,
  read-only postcondition checks; keep unverifiable actions pending. Legacy PS-001, PS-002, and
  PS-003 remain pending if their intended state cannot be safely reconstructed.
- Run `trace --out docs/pm/traceability.md`, `validate`, and `docs status` before G3. After tracker
  milestone/task changes, show a fresh `issues sync --dry-run`; apply only after explicit
  confirmation. Do not claim PS-001, PS-002, or PS-003 are reconciled unless evidence proves it.
- The approved G3-planning sync created M81's GitHub milestone/issue (#430), assigned T-267 to
  that milestone, and set the approved Project fields. The final dry-run has zero ordinary
  actions; PS-001, PS-002, and PS-003 nevertheless remain pending with 58, 3, and 3 unresolved
  action IDs respectively. This audit gap remains visible and is not represented as a clean
  pending-sync ledger.

## CR-036 G3 amendment — post-release timing comparison

Status: Draft for fresh G3 review after approved G1 baseline BL-029 and G2 re-review.

Scope: REQ-049 under [CR-036](../requirements/changes/CR-036.md). The initial release retains
structured timing, missing-timestamp and overlap reporting, but does not require the representative
7–10-task comparison. No savings claim or improvement target is permitted before the comparable
baseline and comparison conditions in REQ-049 are met.

### Planning decision

- T-250 and T-256 are complete; no new implementation task is added to the initial-release G3
  scope. Adding a post-release pilot task now would make it part of the current task-completion
  gate, contrary to the approved deferral.
- Q-024 remains an open, non-blocking owner question. Resolve it before using the CR-033 cohort as
  a comparator. Its approved G3 plan contains ten tasks, but its timing report has missing
  verification intervals and a recorded overlap; do not assume it is comparable.
- If Q-024 or later evidence rules out CR-033, plan a comparable current-workflow baseline and
  pilot after the initial release, before setting an improvement target or making a savings claim.
- Existing batch, sync, verification, and human-approval behavior is unchanged by CR-036.
- The CR-036 T2 walkthrough is planned as T-268 in M82. It verifies the changed release-review
  guidance with a disposable project and stops before requesting or approving a real G4 gate.

### Gate impact, risks, and synchronization

- **G1:** re-baselined in BL-029; REQ-049 is agreed and CR-036 is included.
- **G2:** affected and re-reviewed under ADR-025 and architecture section 31.
- **G3:** affected by this amendment; this request is for a fresh human G3 review. Do not treat
  the prior G3 approval as covering the revised timing scope.
- **G4 and deployment:** remain separate human decisions; no release or deployment is authorized
  by this planning amendment.
- **Risk:** comparative cycle-time evidence is deferred. Mitigate by preserving structured
  reporting, resolving Q-024 before using CR-033 as a comparator, and making no improvement claim
  before a comparable baseline and pilot are measured.
- **Verification:** T-268 requires the applicable T1 checks, hosted governance CI on the reviewed
  candidate, and the synthetic T2 release-readiness walkthrough.
- Review the updated product-specific instructions and record the owner's review with the G3
  request. Run traceability, validation, and documentation checks before requesting G3.
- **Project sync:** the confirmed M82/T-268 preview partially failed. M82 milestone/issue #431 and
  T-268 issue #432 were created, and REQ-049 issue #177 was reopened. A confirmed recovery sync
  applied the parent link and seven Project-field writes; the fresh dry-run now has zero ordinary
  actions. PS-004 nevertheless remains pending with three actions whose issue-body postconditions
  did not verify (the two issue-creation hashes and the REQ-049 issue-fields hash). Do not treat
  issue IDs or a clean dry-run as resolution; retain PS-004 until a later read-only verification
  confirms the exact postconditions.
- The legacy PS-001, PS-002, and PS-003 records remain pending with 58, 3, and 3 unverified action
  IDs respectively; no live verification established those legacy effects.

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---|---|
| M82 — CR-036 timing deferral readiness verification | T-268; REQ-049 | Before G4; schedule approval-based | Unestimated | Applicable T1 evidence and hosted governance CI are current; the disposable T2 walkthrough reports missing/overlapping timing without a savings claim or target, and stops before any real G4 request. |

| Task | Type | REQ links | Depends on | Milestone | Estimate | Planned exit evidence |
|---|---|---|---|---|---|---|
| T-268 — Run CR-036 T2 release-readiness walkthrough | test | REQ-049; CR-036 | — | M82 | Unestimated | Run applicable docs tests and `validate`, observe hosted governance CI on the reviewed candidate, and demonstrate in a disposable project that missing/overlapping timing remains visible, the comparison is post-release work, no unmeasured claim is made, and human G4 approval is not bypassed. |

## CR-037 G3 amendment — v1.21.0 release-document reconciliation

CR-037 is baselined as requirement-neutral in [BL-030](../requirements/baselines/BL-030/manifest.json).
G2 was re-reviewed and approved against BL-030. The owner selected CR-033 through CR-036 for
v1.21.0; this amendment adds one documentation task to align the local release records before a
fresh G4 review. CR-035 and its approved baseline remain unchanged.

### Scope and safeguards

- T-269 will align the v1.21.0 review, test report, release notes, and delivery plan with the
  selected CR-033–CR-036 scope and the verified tracker/evidence state.
- Keep the review No-go until current gate evidence, Project sync, and release-readiness findings
  are resolved. Do not claim release readiness from the G1/G2 approvals or this G3 plan.
- Preserve CR-033's deferred NFR-04 benchmark, CR-034's deferred timing comparison, and CR-036's
  post-release timing comparison. Q-024 remains open and non-blocking; do not use the CR-033
  cohort as a comparator or claim measured savings.
- Do not edit CR-035, publish a release, change a tag, or deploy. G4 and each deployment require
  separate fresh human decisions.

### Milestone and task

| Milestone | Scope | Target | Estimate | Exit criteria |
|---|---|---|---|---|
| M83 — CR-037 v1.21.0 documentation reconciliation | T-269; REQ-038, REQ-072 | After fresh G3 approval; before G4 | Unestimated | Versioned local review, test report, and release notes reflect CR-033–CR-036 and current evidence; preserve all deferrals and the No-go recommendation until independently cleared. Documentation checks, validation, and task evidence are recorded. No publication or deployment. |

| Task | Type | REQ links | Depends on | Milestone | Estimate | Planned exit evidence |
|---|---|---|---|---|---|---|
| T-269 — Align v1.21.0 release documents with CR-033 through CR-036 | doc | REQ-038, REQ-072; CR-037 | T-268 | M83 | Unestimated | After G3 approval, update the local v1.21.0 review, test report, and release notes to match the owner-selected scope and verified evidence; preserve CR-035, all approved deferrals, open Q-024, and the No-go state until a fresh G4 decision. Run documentation checks and `validate`; record the documentation outcome. Do not publish, tag, or deploy. |

### G3 impact, verification, and Project sync

- **G1:** re-baselined in BL-030; CR-037's classification and register state are included. The
  client handover index now references BL-030.
- **G2:** freshly approved against BL-030; no architecture change is proposed by CR-037.
- **G3:** affected by T-269 and M83. This amendment requests fresh human G3 review; do not start
  T-269 before that approval.
- **Verification before G3:** refresh traceability, run `validate`, documentation status/tests,
  and `git diff --check`; report the legacy D-001/D-002 warnings separately.
- **Project sync:** the owner approved preview fingerprint
  `33c7344e7abff4455397f745855745495215f29ca61f7aa71638ce940838dfe4`. Applying it partially
  failed and created PS-005. Read-only verification confirmed the M83 milestone and reopen
  postconditions for REQ-038 issue #127 and REQ-072 issue #360; a subsequent preview identified
  M83 issue #433 and T-269 issue #434. The owner approved residual preview fingerprint
  `543565fc3754df0c8fdb483a2093f872caaa7bcf2ec9db72b375cb87c5cac6c7`; applying it linked #434
  under #127 and set eight Project fields. The next fresh dry run had zero actions
  (`9d8ab5fc2d4950aca74988d793805ed70693183e663dbbfa751ceb32ac44444c`), but read-only
  verification still reports mismatched issue-creation postconditions for M83/T-269 and issue-body
  postconditions for #127/#360. Those four PS-005 actions remain pending; a zero-action dry run
  does not resolve them. PS-001–PS-004 also remain pending. Do not claim the sync fully succeeded
  or retry writes without a fresh preview and per-run confirmation.
- **G4 and deployment:** remain separate human decisions; no release or deployment is authorized
  by this plan amendment.


## CR-038 G3 plan — risk-tiered routing, GitHub approval evidence, modular CLI and interoperability

Status: Draft for G3 review. G1 baseline [BL-031](../requirements/baselines/BL-031/manifest.json)
and the CR-038 G2 design are approved. The earlier G3 and G4 approvals predate this change and
do not authorize CR-038 implementation or release.
Scope: REQ-077–REQ-081 and the CR-038 additions to REQ-023, REQ-026, REQ-028, REQ-036 and
REQ-049 under [CR-038](../requirements/changes/CR-038.md). The plan uses the approved design in
[architecture section 32](../design/architecture.md#32-cr-038-risk-tiered-routing-github-approval-evidence-modular-cli-and-agent-interoperability)
and ADRs [ADR-027](../adr/ADR-027-risk-tiered-change-routing.md),
[ADR-028](../adr/ADR-028-github-native-approval-evidence.md),
[ADR-029](../adr/ADR-029-modular-tracker-cli.md) and
[ADR-030](../adr/ADR-030-local-mcp-server-and-spec-kit-interoperability.md).

### Planning context and summary

- 28 tasks, T-270–T-297, across four milestones, M84–M87. Each milestone is a separate release:
  - v1.22.0: M1, the modular CLI;
  - v1.23.0: M2, risk routing;
  - v1.24.0: M3, GitHub approval evidence;
  - v1.25.0: M4, MCP and Spec Kit.

  Each release has its own G4 and deployment approval.
- Schedule is approval-based, with no committed target date, in four sequential, unscheduled
  one-week iterations per milestone. Iteration length is a planning cadence, not a release
  commitment.
- Team: Parimal Shere is owner and reviewer. One implementation stream is assumed after G3
  approval. Effort estimates stay unset until capacity is known.
- The plan reuses the existing Python CLI, `unittest` suites and hosted governance CI. It adds no
  runtime dependency, application scaffold or deployable service.
- The definition of done is the project default plus requirement-mapped focused tests,
  documentation outcomes, `validate`, hosted governance CI and a synthetic T3 walkthrough per
  milestone. Synthetic events never create real approvals or GitHub writes.
- No CR-038 task is classified for Autonomous review bypass; every task gets individual review.
  CR-038 changes approval semantics, so no
  `docs/plan/autonomy-eligibility.json` entry is added.
- M4 ships read-only MCP tools plus a minimal autonomy-gated set: task start, transition to
  review, evidence add and documentation outcome. Nothing exposed can complete tasks or approve.

### Milestones and iterations

| Milestone | Scope | Release | Tasks | Exit criteria |
|---|---|---|---|---|
| M84 — CR-038 M1 modular tracker CLI package | REQ-079, REQ-026 | v1.22.0 | T-270–T-277 | Code lives in `sdlc_cli` modules of at most 2,500 lines each. CLI help, output, exit codes and state are unchanged. Test edits are limited to patch targets. Install, upgrade and export work with the new module set. |
| M85 — CR-038 M2 risk-tiered change routing | REQ-077, REQ-036, REQ-049 | v1.23.0 | T-278–T-283 | Opt-in, human-assigned classes; uncertain or stale routes as Major; combined reviews are hash-bound with per-gate entries; tier floor applies; G4 and deployment unchanged. |
| M86 — CR-038 M3 GitHub-native approval evidence | REQ-078, REQ-023, REQ-028 | v1.24.0 | T-284–T-289 | Opt-in mapping; approvals verify PR review, CODEOWNERS authority and artifact digests, or environment approval; fail closed; no GitHub writes or stored tokens. |
| M87 — CR-038 M4 MCP server and Spec Kit interoperability | REQ-080, REQ-081 | v1.25.0 | T-290–T-297 | Standard-library stdio MCP server; read-only and autonomy-gated tools only, with exclusions enforced. Spec Kit v1.5.1 import is preview-first into proposed items; export goes to a new destination. |

| Iteration | Dates | Milestone | Tasks | Estimate |
|---|---|---|---|---|
| 1 | Unscheduled; one week | M84 | T-270–T-277 | Input needed |
| 2 | Unscheduled; one week | M85 | T-278–T-283 | Input needed |
| 3 | Unscheduled; one week | M86 | T-284–T-289 | Input needed |
| 4 | Unscheduled; one week | M87 | T-290–T-297 | Input needed |

### Task sequence and acceptance evidence

| Task | Type | REQ links | Depends on | Milestone | Planned exit evidence |
|---|---|---|---|---|---|
| T-270 — Add CLI split regression harness | test | REQ-079 | — | M84 | Golden help and output captured from the unsplit CLI. Module-size, standard-library-import and patch-target diff checks run and pass on the current code. |
| T-271 — Create `sdlc_cli` package, seams module and `sdlc.py` facade | change | REQ-079 | T-270 | M84 | Seams are called at call time; the facade re-exports test-used names; seam patch targets are retargeted with no assertion changes; full suites pass. |
| T-272 — Move store, requirements, discussion and baseline domains | change | REQ-079 | T-271 | M84 | Mechanical moves only; golden comparisons and full suites pass. |
| T-273 — Move change-request, gate, task, bug, batch and deployment domains | change | REQ-079 | T-272 | M84 | As T-272. |
| T-274 — Move verification, sync, autonomy, QA, documentation, report, validation and parser domains | change | REQ-079 | T-273 | M84 | `sdlc.py` is a thin facade; every module is at most 2,500 lines; no non-standard-library imports. |
| T-275 — Verify install, upgrade from v1.21.0 and export with the new module set | test | REQ-079, REQ-026 | T-274 | M84 | A synthetic v1.21.0 project upgrades; receipts record and prune correctly; `status` and `validate` show no new errors; the export includes the package. |
| T-276 — Update developer guide and framework docs for the package | doc | REQ-079, REQ-026 | T-275 | M84 | Developer guide and README describe the layout, seams and size limit; documentation outcome recorded. |
| T-277 — M1 T3 walkthrough and v1.22.0 readiness | test | REQ-079, REQ-026 | T-275, T-276 | M84 | Synthetic walkthrough, full suites and hosted governance CI evidenced; any gap reported. |
| T-278 — Opt-in risk routing, criteria and human `cr`/`bug risk` | change | REQ-077, REQ-036 | T-277 | M85 | Typed-confirmed assignment; non-authoritative agent proposals; staleness detection; `risk-classes.md`. |
| T-279 — `change-review request/approve/reject` | change | REQ-077, REQ-049 | T-278 | M85 | Digests of only the affected artifacts; refusal on change; per-gate approval entries; G1 baseline when G1 is affected. |
| T-280 — Show class and review source in reports | change | REQ-077, REQ-049 | T-279 | M85 | `status`, `validate`, `trace` and gate packets show class, staleness and review source. |
| T-281 — Risk routing tests | test | REQ-077, REQ-036, REQ-049 | T-280 | M85 | Covers opt-in default, uncertain treated as Major, agent refusal, staleness, hash refusal, tier floor, and unchanged G4 and deployment. |
| T-282 — Update change, fix and lifecycle workflows and guides | doc | REQ-077, REQ-036, REQ-049 | T-281 | M85 | Workflows describe classification and combined review; documentation outcome recorded. |
| T-283 — M2 T3 walkthrough and v1.23.0 readiness | test | REQ-077, REQ-036, REQ-049 | T-281, T-282 | M85 | Minor change through combined review and Major change through sequential gates, both synthetic. |
| T-284 — GitHub approval mode and approver mapping | change | REQ-078, REQ-028 | T-283 | M86 | Typed-confirmed enable and map changes with audit; default mode unchanged. |
| T-285 — Verify PR review, CODEOWNERS and digests for approvals | change | REQ-078, REQ-023 | T-284 | M86 | Read-only `run_gh` checks; each refusal reason is specific; evidence recorded without tokens. |
| T-286 — Verify environment approval for deployments | change | REQ-078 | T-284 | M86 | Approval state, login, environment and run head SHA must all match. |
| T-287 — GitHub approval evidence tests | test | REQ-078, REQ-023, REQ-028 | T-285, T-286 | M86 | Recorded fixtures cover all refusals, CODEOWNERS precedence and last match, digest normalization, disabled mode and the absence of write calls. |
| T-288 — Update review, deploy and approval workflows and guides | doc | REQ-078, REQ-023, REQ-028 | T-287 | M86 | Request, commit, PR, CODEOWNERS review and approve flow documented; documentation outcome recorded. |
| T-289 — M3 T3 walkthrough and v1.24.0 readiness | test | REQ-078, REQ-023, REQ-028 | T-287, T-288 | M86 | Synthetic fixture walkthrough; no real approvals or GitHub writes. |
| T-290 — Stdio MCP server and read-only tools | change | REQ-080 | T-289 | M87 | Protocol revisions 2026-07-28 and 2025-11-25; allowlisted CLI argument arrays; tool errors on failure. |
| T-291 — Autonomy-gated MCP state-changing tools | change | REQ-080 | T-290 | M87 | Task start, transition to review, evidence add and documentation outcome are registered only as the active profile permits; excluded commands are never listed. |
| T-292 — Spec Kit v1.5.1 import preview and confirmed apply | change | REQ-081 | T-289 | M87 | Proposed items with source locators; clarification markers become questions; draft tasks stay in cache; unsupported structure reported. |
| T-293 — Spec Kit export from an approved baseline | change | REQ-081 | T-292 | M87 | Writes to a new destination only; manifest records baseline ID and hashes; no state, source or Git changes. |
| T-294 — MCP tests | test | REQ-080 | T-291 | M87 | Negotiation, schemas, exclusions, autonomy gating, path containment, failure mapping and no network use. |
| T-295 — Spec Kit tests | test | REQ-081 | T-293 | M87 | Synthetic fixtures cover preview, apply, idempotency, refusals and export. |
| T-296 — Document MCP host configuration and Spec Kit use | doc | REQ-080, REQ-081 | T-294, T-295 | M87 | Guides and workflows updated; `.vscode/mcp.json` example kept as documentation only; documentation outcome recorded. |
| T-297 — M4 T3 walkthrough and v1.25.0 readiness | test | REQ-080, REQ-081 | T-294–T-296 | M87 | Synthetic MCP read-only calls and Spec Kit import and export; final CR-038 readiness evidence. |

The critical path is T-270 → T-271 → T-272 → T-273 → T-274 → T-275 → T-277, then T-278 → T-279
→ T-280 → T-281 → T-283, then T-284 → T-285 → T-287 → T-289. In M4, T-290 → T-291 → T-294 and
T-292 → T-293 → T-295 run as two branches before T-296 → T-297. Elapsed duration is unknown
until capacity and estimates are supplied.

### Definition of done and risk register

- M1 moves code mechanically without behavior change. Test diffs may change only patch targets;
  golden help and output, module-size and import checks pass; defects are recorded separately.
- Risk classes stay human-owned; uncertain or stale means Major; combined reviews are hash-bound.
  No class removes G4, deployment approval or G1 baselining.
- GitHub evidence is read-only, fail-closed and token-free. The framework makes no GitHub review,
  CODEOWNERS, protection or environment writes.
- MCP never exposes approvals, typed-confirmation commands, profile, grant or mapping changes,
  or `issues sync`. Spec Kit imports stay proposed and never agreed or baselined.
- Complete the project definition of done, documentation outcomes, `validate`, hosted
  governance CI and the per-milestone synthetic T3 walkthrough. Each release's G4 and deployment
  approval remain separate human decisions.

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| The split changes behavior or breaks tests (M1) | Medium | High | Golden help and output; full suites per move; patch-target-only diff check; mechanical moves in dependency order. |
| Installed projects fail to upgrade to the package layout | Medium | High | Upgrade test from a synthetic v1.21.0 project; receipt-verified pruning; partial-apply reporting (ADR-017). |
| Risk routing lets significant changes skip gates | Low | High | Human-only typed assignment; uncertain or stale treated as Major; criteria document; T3 walkthrough of both routes. |
| GitHub evidence verifies the wrong content or approver | Low | High | Mapped login, review state, CODEOWNERS last match, commit and normalized digests all required; fixtures for each refusal. |
| MCP widens agent authority or accepts injected input | Low | High | Allowlisted argument arrays through the CLI; exclusions enforced by tests; schema and path validation; no network. |

### Dependencies, traceability and synchronization

- G1 BL-031 and G2 are approved. CR-038 affects G3, so this is a fresh G3 request; the earlier G3
  approval is not reused. No implementation starts before human G3 approval, and the prior G4
  approval does not authorize any CR-038 release.
- The owner confirmed:
  - no committed target date, one-week iterations and one implementation stream;
  - estimates left unset;
  - per-milestone releases v1.22.0–v1.25.0;
  - no Autonomous review-bypass eligibility;
  - the minimal autonomy-gated MCP write tools.
- The revised [product instructions](../../.github/instructions/product.instructions.md) were
  reviewed by the owner before G3 and are included as a request artifact.
- All CR-038 tasks link to CR-038 and to their affected requirements; REQ-065–REQ-068 are
  deliberately not linked, so their completed Feature issues stay closed. Traceability must
  show tasks for every active Must requirement (REQ-077, REQ-079).
- Project sync was applied after owner confirmation of each preview (fingerprints `78f9c4cd…`,
  `d85f52a6…` residual Project fields/links, `90c8e9b5…` dependency-link bodies). Epics M84–M87
  are #440–#443 and tasks T-270–T-297 are #444–#471; the final dry-run reports no pending
  changes (`unchanged=458`).
