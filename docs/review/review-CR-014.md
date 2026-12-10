# Release-readiness review — CR-014 Brownfield Phase 2

Date: 2026-12-10. Scope: REQ-049–REQ-052, BL-007 and tasks T-106–T-115.
Reviewer: AI evidence preparation; owner decision pending.

The implementation candidate is commit `16ab10df87bcb00a4d2b54cf363a32537bf497a4`,
pushed to `release/R1.0-candidate`. The owner selected v1.8.0 for CR-014. v1.7.0 was already
published and is not the CR-014 release.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-014 | T3 | Gate reuse and approval semantics change for brownfield workflows. | [Test report](../test/test-report-CR-014.md): 216 local tests, synthetic T3 flow, validation, traceability, and hosted run 48539098810 passed on the exact implementation commit. | None; no tier reduction. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | Candidate commit / hosted governance CI | Hosted governance CI initially had not run on the CR-014 candidate. | Run CI on the pushed candidate and verify its `headSha` matches the reviewed implementation commit. | Closed — run 48539098810 succeeded on `16ab10df87bcb00a4d2b54cf363a32537bf497a4`. |
| 2 | Medium | Release metadata and changelog | v1.7.0 is published; CR-014 needs a versioned candidate section and release artifacts. | Owner selected v1.8.0; prepare the matching release notes and deployment/rollback plan. | Closed — v1.8.0 candidate notes and plan drafted. |
| 3 | High | Candidate commit / hosted governance CI | The v1.8.0 release artifacts and final readiness evidence were drafted after run 48539098810; they are not included in the CI-verified commit. | After owner authorization, commit and push the complete release bundle, then run governance CI and verify the exact `headSha`. | Open |

This readiness pass did not repeat task-level code reviews or constitute a source-level security
certification. No Critical/High code finding was evident from the release evidence. The tracker
CLI does not expose a bug-list command, so the completeness of any external defect backlog was
not independently verified.

## Release checklist

- [x] All CR-014 must requirements have local mapped tests and appear covered in traceability.
- [x] Test exit criteria met for the implementation candidate; the final release bundle still needs hosted CI.
- [ ] No open Critical/High finding; the final-bundle CI evidence blocker remains open.
- [x] README and v1.8.0 changelog candidate section are present.
- [x] Deployment and rollback plan for the CR-014 release is drafted.
- [x] GitHub Project dry run is clean: 0 created, updated, closed, reopened or linked items; 193 unchanged.

The existing G4 approval predates CR-014 and applies to the earlier v1.7.0 release only. It
cannot be reused. No fresh G4 request or deployment request has been made.

## Recommendation: **No-go**

Local verification, the T3 walkthrough, and hosted CI on the implementation commit are complete.
However, the final v1.8.0 release-artifact bundle is not in the CI-verified commit. Release
readiness remains No-go until the owner authorizes publishing that bundle and hosted governance
CI passes on its exact commit. The existing G4 approval predates CR-014 and is not reused. This
review does not request or approve G4 and does not authorize deployment.
