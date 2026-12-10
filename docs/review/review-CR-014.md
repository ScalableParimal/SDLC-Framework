# Release-readiness review — CR-014 Brownfield Phase 2

Date: 2026-12-10. Scope: REQ-049–REQ-052, BL-007 and tasks T-106–T-115.
Reviewer: AI evidence preparation; owner decision pending.

The final candidate is commit `7164936d883092bc810b3c7f8d6db22ad0f24cc5`, pushed to
`release/R1.0-candidate`. The owner selected v1.8.0 for CR-014. v1.7.0 was already published
and is not the CR-014 release.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-014 | T3 | Gate reuse and approval semantics change for brownfield workflows. | [Test report](../test/test-report-CR-014.md): 216 local tests, synthetic T3 flow, validation, traceability, and hosted run 48541624318 passed on the exact final candidate commit. | None; no tier reduction. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | Candidate commit / hosted governance CI | Hosted governance CI initially had not run on the CR-014 implementation candidate. | Run CI on the pushed candidate and verify its `headSha` matches the reviewed implementation commit. | Closed — run 48539098810 succeeded on `16ab10df87bcb00a4d2b54cf363a32537bf497a4`. |
| 2 | Medium | Release metadata and changelog | v1.7.0 is published; CR-014 needs a versioned candidate section and release artifacts. | Owner selected v1.8.0; prepare the matching release notes and deployment/rollback plan. | Closed — v1.8.0 candidate notes and plan drafted. |
| 3 | High | Candidate commit / hosted governance CI | The v1.8.0 release artifacts and final readiness evidence needed verification as a complete candidate. | Commit and push the release bundle, then run governance CI and verify the exact `headSha`. | Closed — run 48541624318 succeeded on `7164936d883092bc810b3c7f8d6db22ad0f24cc5`. |

This readiness pass did not repeat task-level code reviews or constitute a source-level security
certification. No Critical/High code finding was evident from the release evidence. The tracker
CLI does not expose a bug-list command, so the completeness of any external defect backlog was
not independently verified.

## Release checklist

- [x] All CR-014 must requirements have local mapped tests and appear covered in traceability.
- [x] Test exit criteria met; hosted governance CI passed on the exact final candidate.
- [x] No open Critical/High finding was identified in this readiness pass; external defect-backlog coverage is not verifiable here.
- [x] README and v1.8.0 changelog candidate section are present.
- [x] Deployment and rollback plan for the CR-014 release is drafted.
- [x] GitHub Project dry run is clean: 0 created, updated, closed, reopened or linked items; 193 unchanged.

The existing G4 approval predates CR-014 and applies to the earlier v1.7.0 release only. It
cannot be reused. No fresh G4 request or deployment request has been made.

## Recommendation: **Go for a fresh G4 decision**

Local verification, the T3 walkthrough, v1.8.0 release notes and deployment/rollback plan are
complete. Hosted governance CI passed on the exact final candidate commit, and the Project dry
run is clean. The existing G4 approval predates CR-014 and is not reused; only the owner may
approve a fresh G4 decision. This recommendation does not itself request or approve G4 and does
not authorize deployment.
