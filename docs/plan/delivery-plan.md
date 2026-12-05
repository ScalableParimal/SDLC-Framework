# Delivery plan — Requirement history and approved SRS editions

Status: Draft — awaiting G3 approval for CR-007
Scope: REQ-029–REQ-035; REQ-032, REQ-033, and REQ-035 are should-priority
Source: [CR-007](../requirements/changes/CR-007.md), based on approved baseline [BL-001](../requirements/baselines/BL-001/manifest.json) and [ADR-006](../adr/ADR-006-requirement-history-and-approved-editions.md)
Schedule: Approval-based; no fixed calendar date

## Plan summary

- 10 tasks, T-061–T-070, registered in the tracker.
- Three milestones, M14–M16, planned as three one-week iterations.
- Provisional effort: 14.5 person-days, excluding approval/review wait time. This is an
  estimate, not a commitment; calendar dates and cost remain unknown.
- Critical path: T-063 → T-066 → T-068 → T-069 → T-070 (approximately 8 person-days).
- Implementation must not start until this CR-007 plan receives human G3 approval. The
  previously approved G3 belongs to CR-005/006 and does not authorize this work.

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
