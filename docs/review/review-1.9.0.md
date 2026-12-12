# Release-readiness review — CR-015/CR-016 v1.9.0

Date: 2026-12-11. Scope: REQ-053–REQ-055, BL-009, and tasks T-116–T-131.
Reviewer: AI evidence preparation; owner accepted the candidate artifacts and authorized a fresh G4 request. Gate decision remains pending.

The reviewed source revision is `5c2cad2c932240fa459bb6349d50657eef127d00` on
`origin/release/R1.0-candidate`. Hosted governance run 48976535202 passed on that exact revision
(EV-003). The release-readiness working-tree overlay only updates documentation, traceability, and
observed evidence; it has not been committed or hosted-tested. Owner agreement to the review is
recorded in this session; a fresh G4 decision remains pending.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-015 | T2 | Brownfield impact, evidence, issue-import, and parallel tracker workflows changed; lifecycle approval semantics did not. | [Test report](../test/test-report-CR-015.md): 127 tracker tests, 14 documentation tests, adopted-project/two-worktree walkthrough, validation, traceability, and clean Project sync. | None; no tier reduction. |
| CR-016 | T2 | Reconciliation audit-event multiplicity changed; preserve records across real worktrees without schema changes. | [v1.9.0 test report](../test/test-report-1.9.0.md): local suites and hosted governance run 48822858758 on the BUG-009 fix commit passed. | None; no tier reduction. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | Candidate commit / hosted governance CI | Attempts 2 and 3 failed on the earlier SHA. BUG-009 fixed the ambient Git identity dependency in the two merge-conflict tests. Hosted governance run 48822858758 passed on candidate commit `b42b03f7d4d1a1d11a7bfedc229185351b8ac74a`; Tracker self-test, validation, and traceability succeeded. The exact error in the earlier run was not independently confirmed because raw logs were not fetched. | Retain EV-001 as historical evidence and review EV-002 against the candidate commit. | Verified hosted |
| 2 | Medium | `docs/release/` | The deployment plan still referenced BL-008 and missing hosted CI. Release-readiness review corrected it to BL-009 and linked the observed hosted results; the changelog now includes BUG-009. README covers all three user-facing integrations. | Owner accepted the artifacts and authorized a fresh G4 request. | Resolved |
| 3 | Medium | BUG-008 / BUG-009 / REQ-055 | Repeated audit-event loss and the separate merge-test identity dependency were reproduced. The product fix, test-only fix, full local tracker suite, focused reconciliation tests, adopted-product walkthrough, and hosted governance run on the fix commit pass. | Review the final source and release evidence. | Verified |
| 4 | High | G4 approval state | The recorded G4 approval predates CR-015/CR-016 and does not approve this candidate. No release or deployment relies on it. | Request a fresh G4 review after owner agreement; approval remains human-only. | Addressed in readiness plan; fresh decision pending |

This was a release-evidence review, not an independent source-level security certification or
comprehensive code review. No Critical/High code finding was assessed. The tracker has no
independently verifiable external defect-backlog report.

## Release checklist

- [x] CR-015/CR-016 requirements REQ-053–REQ-055 are covered in the approved baseline and traceability plan.
- [x] Test exit criteria met; hosted governance CI passed on reviewed source revision `5c2cad2`.
- [x] No unresolved Critical/High findings in this release-evidence review; human G4 remains pending.
- [x] README, changelog, test report, and release notes were inspected for the release scope.
- [x] Deployment and rollback plan was inspected and corrected to BL-009; publication remains separately authorized.
- [x] GitHub Project dry run is clean: 0 created, updated, closed, reopened, linked, or field changes; 216 unchanged.

The CR-015 tracker suite passed 127 tests before CR-016. Post-fix, the tracker suite passed 128
tests, the exact CI discovery command passed locally under Python 3.12 (235 tests) with Git
identity unset, the two BUG-009 merge-conflict regressions passed in that environment, the
focused reconciliation suites passed 8 tests, the adopted-product walkthrough passed 1 test, and
the documentation suite passed 14 tests. `validate` exits 0 with legacy D-001 and D-002 warnings;
traceability was regenerated and `git diff --check` was clean. Hosted governance run 48822858758
passed on candidate commit `b42b03f7d4d1a1d11a7bfedc229185351b8ac74a`, with Tracker self-test,
validation, and traceability successful; EV-002 records the observed result. Earlier attempts 2
and 3 failed at Tracker self-test on the prior SHA and EV-001 records attempt 3. No raw logs from
those failures were fetched. The owner-authorized Project sync completed and its final dry run
was clean.

The follow-up readiness check verified hosted run 48976535202 on exact source revision
`5c2cad2c932240fa459bb6349d50657eef127d00` with `gh run watch ... --exit-status` (exit 0) and
`gh run view ... --json headSha,conclusion,url,status` (completed, success, matching SHA).
`validate` exited 0 with only the legacy D-001/D-002 warnings, every task is done or cancelled,
traceability was regenerated, and the Project preview has zero pending changes (216 unchanged).
No product command or external security scan was run for this release-readiness review.

The existing G4 approval predates CR-015/CR-016 and is not reused. The owner accepted the candidate
artifacts and authorized a fresh G4 request; the tracker is authoritative for the request and gate
decision. No deployment request has been made.

## Recommendation: **Go for a fresh G4 review**

The T2 evidence, local verification, exact-source hosted governance, task completion, documentation,
and clean Project sync support the owner-authorized fresh G4 review request. This is not
release approval or deployment authorization. Do not reuse the prior G4 approval. Any eventual
tagged revision must have its own matching hosted evidence; the current documentation/evidence
overlay is not claimed to be hosted-tested.
