# Release-readiness review — CR-015/CR-016 v1.9.0

Date: 2026-12-11. Scope: REQ-053–REQ-055, BL-009, and tasks T-116–T-130.
Reviewer: AI evidence preparation; owner decision pending.

The candidate commit is `37870805a2aec02a8e1d0d9169d535bf06114038` on
`origin/release/R1.0-candidate`. It has not received final owner code/release review.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-015 | T2 | Brownfield impact, evidence, issue-import, and parallel tracker workflows changed; lifecycle approval semantics did not. | [Test report](../test/test-report-CR-015.md): 127 tracker tests, 14 documentation tests, adopted-project/two-worktree walkthrough, validation, traceability, and clean Project sync. | None; no tier reduction. |
| CR-016 | T2 | Reconciliation audit-event multiplicity changed; preserve records across real worktrees without schema changes. | [v1.9.0 test report](../test/test-report-1.9.0.md): local tracker and focused suites passed; hosted governance attempts 2–3 on the candidate SHA reported a Tracker self-test failure. | None; no tier reduction. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | Candidate commit / hosted governance CI | Hosted attempts 2 and 3 on the candidate SHA reported a Tracker self-test failure; state validation was skipped. Follow-up BUG-009 identified an ambient Git identity dependency in the two merge-conflict tests. The tests now supply a test-only identity and assert an actual conflict; both focused tests and all 235 CI discovery tests pass locally on Windows Python 3.12 with Git identity unset. No raw hosted logs were fetched, so the exact hosted error is not independently confirmed. | Run hosted governance on the final reviewed commit containing the test fix. | Open pending hosted verification |
| 2 | Medium | `docs/release/` | Versioned v1.9.0 changelog, test report, release notes, and deployment/rollback plan are drafted; owner review remains outstanding. | Review the candidate artifacts and confirm the plan before any G4 or deployment request. | Open |
| 3 | Medium | BUG-008 / BUG-009 / REQ-055 | Repeated audit-event loss and the separate merge-test identity dependency were reproduced. The product fix, test-only fix, full local tracker suite, focused reconciliation tests, and adopted-product walkthrough pass. The hosted runner has not been rerun on the fix. | Review the final source and verify the hosted workflow on the final commit. | Verified locally |
| 4 | High | G4 approval state | The recorded G4 approval predates CR-015/CR-016 and does not approve this candidate. | Request a fresh G4 decision only after all release evidence is complete; the owner makes the approval. | Open |

This was a release-evidence review, not an independent source-level security certification or
comprehensive code review. No Critical/High code finding was assessed. The tracker has no
independently verifiable external defect-backlog report.

## Release checklist

- [x] CR-015/CR-016 requirements REQ-053–REQ-055 are covered in the approved baseline and traceability plan.
- [ ] Test exit criteria met, including hosted governance CI on the final reviewed commit.
- [ ] No open Critical/High release-readiness findings.
- [ ] Candidate changelog, test report, and release notes are reviewed and ready.
- [x] Deployment and rollback plan is drafted; owner review is pending.
- [x] GitHub Project dry run is clean: 0 created, updated, closed, reopened, linked, or field changes; 216 unchanged.

The CR-015 tracker suite passed 127 tests before CR-016. Post-fix, the tracker suite passed 128
tests, the exact CI discovery command passed locally under Python 3.12 (235 tests) with Git
identity unset, the two BUG-009 merge-conflict regressions passed in that environment, the
focused reconciliation suites passed 8 tests, the adopted-product walkthrough passed 1 test, and
the documentation suite passed 14 tests. `validate` exits 0 with legacy D-001 and D-002 warnings;
traceability was regenerated and `git diff --check` was clean. GitHub Actions source-reported
attempts 2 and 3 failed at Tracker self-test on the candidate SHA. Local reproduction identified
the test-fixture identity dependency; no raw logs were fetched, and hosted verification on the
fix remains outstanding. EV-001 records attempt 3. The owner-authorized Project sync completed
and its final dry run was clean.

The existing G4 approval predates CR-015/CR-016 and is not reused. No fresh G4 request or deployment
request has been made.

## Recommendation: **No-go**

Do not request G4 or deploy yet. Obtain a successful hosted governance run on the final reviewed
commit containing the BUG-009 test fix. The owner must then make a fresh G4 decision. This
recommendation does not approve a gate or authorize deployment.
