# Delivery plan — Requirement lifecycle governance

Status: Draft — awaiting fresh G3 approval for CR-005/006
Scope: REQ-019–REQ-026 and REQ-028; REQ-020 and REQ-021 are should-priority
Source: [CR-005](../requirements/changes/CR-005-requirement-lifecycle-governance.md), [CR-006](../requirements/changes/CR-006-exact-approval-hash.md)
Schedule: Approval-based; no fixed calendar date

## Plan summary

- 14 tasks, T-047–T-060, registered in the tracker.
- Four milestones, M10–M13, planned as four one-week iterations.
- Provisional total effort: 18.5 person-days. This is an estimate, not a commitment; calendar
  dates and cost remain unknown.
- Critical path: T-047 → T-055 → T-056 → T-057 → T-058 → T-060 (approximately 8.5
  person-days, excluding review and approval wait time).
- Implementation must not start until this CR-005/006 plan receives fresh G3 approval. The
  existing G3 approval belongs to the completed CR-004 plan and is not authorization for this
  work.

The prior CR-004 plan delivered milestones M6–M9 and remains available in repository history.
This plan supersedes it as the active delivery plan; it does not change the completed scope.

## Milestones

| Milestone | Scope | Target | Exit criteria |
|---|---|---|---|
| M10 — Requirement intake and proposal | REQ-019, REQ-020, REQ-021, REQ-026 | After fresh G3, iteration 1 | Existing harness/migration behavior is characterized; SRS completeness and clarification guidance, optional quality metadata, and proposal generation/consistency checks are covered by focused tests. |
| M11 — Approval-bound baselines and G1 guards | REQ-022, REQ-023, REQ-028 | After M10, iteration 2 | Gate artifacts are hashed and checked; approved G1 snapshots/manifests are verifiable; planning and work guards have negative tests. |
| M12 — Controlled changes and revision history | REQ-022, REQ-024, REQ-025, REQ-028 | After M11, iteration 3 | CR impact and human decisions are auditable; edits require approved CRs; requirement revisions retain old/new values; changed requirements block linked work until re-baselined. |
| M13 — Migration, documentation, and release evidence | REQ-019–REQ-026, REQ-028 | After M12, iteration 4 | Legacy v1.1.0 compatibility, governance behavior, documentation, full validation, traceability, and G4 evidence are reviewed. |

## Iterations and effort

Effort is provisional person-days for implementation and verification. Each iteration is one
week; no calendar dates are committed. The four-iteration sequencing is a planning view, not a
claim that every task is strictly sequential.

| Iteration | Milestone | Estimate | Tasks | Exit |
|---|---|---:|---|---|
| 1 | M10 — Requirement intake and proposal | 5 days | T-047–T-051 | Intake, quality-check, and proposal behavior is implemented with acceptance coverage. |
| 2 | M11 — Approval-bound baselines and G1 guards | 4.5 days | T-052–T-054 | Hash, snapshot, and G1 enforcement behavior is implemented and tested. |
| 3 | M12 — Controlled changes and revision history | 5 days | T-055–T-057 | CR decisions, history, and re-baseline guards work together. |
| 4 | M13 — Migration, documentation, and release evidence | 4 days | T-058–T-060 | Compatibility and end-to-end checks pass; docs and G4 evidence are ready. |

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
| T-047 — Verify existing test, CI, and v1.1.0 migration baseline | test | REQ-026 | 0.5d | — | M10 |
| T-048 — Add IEEE 29148 completeness checklist and SRS template | doc | REQ-019 | 1d | T-047 | M10 |
| T-049 — Integrate clarification analysis and SRS generation into intake | change | REQ-019 | 1d | T-048 | M10 |
| T-050 — Add optional rationale, verification, and requirement-quality warnings | change | REQ-020 | 1.5d | T-047 | M10 |
| T-051 — Add proposal template, workflow, and SRS consistency validation | change | REQ-021 | 1d | T-048 | M10 |
| T-052 — Hash gate-request artifacts and verify hashes before approval | change | REQ-023 | 1.5d | T-047 | M11 |
| T-053 — Snapshot approved G1 baselines with manifest, diff, and integrity checks | change | REQ-023, REQ-028 | 2d | T-052 | M11 |
| T-054 — Require approved G1 before planning mutations and code-task progress | change | REQ-022 | 1d | T-047 | M11 |
| T-055 — Add change-request registry, impact analysis, and human decisions | change | REQ-024, REQ-028 | 2d | T-047 | M12 |
| T-056 — Require approved CRs for requirement edits and record field revisions | change | REQ-024, REQ-025 | 2d | T-055 | M12 |
| T-057 — Baseline approved CRs and block work on change-pending requirements | change | REQ-022, REQ-024 | 1d | T-053, T-056 | M12 |
| T-058 — Add migration, approval-integrity, and end-to-end governance tests | test | REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-028 | 2d | T-049, T-050, T-051, T-053–T-057 | M13 |
| T-059 — Update README, workflows, changelog, and proposal documentation | doc | REQ-019, REQ-021, REQ-026 | 1d | T-049, T-051, T-057 | M13 |
| T-060 — Run final validation, regenerate traceability, and prepare G4 evidence | test | REQ-019–REQ-026, REQ-028 | 1d | T-058, T-059 | M13 |

## Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-001 | Legacy v1.1.0 state has no content hashes or baseline records | Medium | High | Implementer | Treat prior approvals as legacy/unbound; test representative legacy fixtures and require no new validation errors. |
| R-002 | A tracker path permits planning or work to bypass G1/CR re-approval | Medium | Critical | Implementer + product owner | Enforce at tracker entry points; add negative tests for task, milestone, and linked-task transitions. |
| R-003 | An artifact changes between gate request and approval, or a snapshot is later altered | Medium | High | Implementer | Normalize line endings for hashing, verify at approval, store manifest/hashes, and test drift and tampering. |
| R-004 | Text-based impact analysis misses an indirectly affected document | Medium | Medium | Product owner | Label matches as candidates, include affected artifacts in review, and require human impact review before CR approval. |
| R-005 | Preliminary effort, schedule, or cost is mistaken for a commitment | Medium | Medium | Product owner | Keep dates and costs `[Input needed]` where unknown; label effort provisional and re-estimate as implementation evidence becomes available. |

## Dependencies and assumptions

- G1 and G2 are approved for CR-005/006. This plan needs a fresh G3 request and human approval;
  the old CR-004 G3 approval is not reused.
- The repository already has a Python test harness, governance CI, and project scaffold. T-047
  verifies and reuses them; no duplicate scaffold or CI pipeline is planned.
- This is a framework/tooling change, not a deployable product service. A cloud walking skeleton
  and deployment milestone are not applicable.
- Existing Python standard-library, JSON, Markdown, Git, and GitHub Actions architecture is
  retained; no new runtime dependency is planned.
- No fixed target date, additional team capacity, rates, or budget were provided. Cost remains
  `[Input needed]`; approval and review wait time is excluded from effort estimates.
- IEEE 29148 and lifecycle practices are alignment references, not a claim of certification.
- GitHub issue/project synchronization remains unchanged and is not in this change scope.
