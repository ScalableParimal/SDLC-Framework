# Delivery plan — CR-007 history and CR-008 risk-based verification

Status: CR-007 G3 approved and complete; CR-008 draft awaiting G3 re-approval
Scope: CR-007 REQ-029–REQ-035 and CR-008 REQ-036–REQ-037
Source: [CR-007](../requirements/changes/CR-007.md) and [CR-008](../requirements/changes/CR-008.md), based on approved baselines [BL-001](../requirements/baselines/BL-001/manifest.json) and [BL-002](../requirements/baselines/BL-002/manifest.json), with [ADR-006](../adr/ADR-006-requirement-history-and-approved-editions.md) and [ADR-007](../adr/ADR-007-risk-based-verification-and-sample-projects.md)
Schedule: Approval-based; no fixed calendar date

## Plan summary

- 10 tasks, T-061–T-070, registered in the tracker.
- Three milestones, M14–M16, planned as three one-week iterations.
- Provisional effort: 14.5 person-days, excluding approval/review wait time. This is an
  estimate, not a commitment; calendar dates and cost remain unknown.
- Critical path: T-063 → T-066 → T-068 → T-069 → T-070 (approximately 8 person-days).
- CR-007 was approved at G3 and its tasks are complete. That approval does not authorize
  implementation of the additional CR-008 scope.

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

## CR-008 G3 plan — risk-based verification

This addendum extends the previously approved CR-007 plan for the selected v1.3.0 release
candidate. CR-007 tasks and estimates above remain historical evidence; the CR-008 work below
requires a fresh G3 approval. The user selected approval-based scheduling, three one-week
iterations, the existing team roles, and the standard definition of done. No fixed dates or
additional team capacity are assumed.

### Summary and milestones

- Six new tasks, T-072–T-077, across three milestones, M17–M19.
- Provisional effort: 8.5 person-days, excluding approval/review wait time.
- Critical path: T-072 → T-074 → T-075 → T-076 → T-077 (approximately 7.5 person-days).
- No CR-008 implementation task may start until this revised plan receives human G3 approval.
- Release target: v1.3.0, as selected by the owner; release remains subject to G4 and a separate
  deployment approval.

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

- G1 BL-002 and G2 are approved for CR-008. This addendum requires a fresh G3 request and
  human approval; the earlier G3 approval covered CR-007 only.
- Requirements REQ-036 and REQ-037 are baselined. Task evidence must verify each acceptance
  criterion, including the synthetic-approval boundary.
- Tier selection is advisory evidence guidance and does not change G1–G4 or deployment
  approval. Lower-than-required tier selection requires recorded owner risk acceptance.
- The sample generator may only write to a new, empty location outside the framework repository
  and every existing SDLC project. It must not alter the calling project's tracker.
- Update test plans, review reports, release notes, and the v1.3.0 deployment plan to reflect
  tier-specific evidence before G4; do not claim hosted CI or stakeholder walkthrough evidence
  until verified.
