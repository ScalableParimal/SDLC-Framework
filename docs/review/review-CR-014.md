# Release-readiness review — CR-014 Brownfield Phase 2

Date: 2026-12-10. Scope: REQ-049–REQ-052, BL-007 and tasks T-106–T-115.
Reviewer: AI evidence preparation; owner decision pending.

The candidate changes are uncommitted at `199180493fbaa2a7ea16fb298b48a27f7c95efca`.
The current release version is not confirmed. v1.7.0 was already published and is not the
CR-014 release.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-014 | T3 | Gate reuse and approval semantics change for brownfield workflows. | [Test report](../test/test-report-CR-014.md): 216 local tests, synthetic T3 flow, validation and traceability; hosted CI on the CR-014 candidate is outstanding. | None; no tier reduction. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | Candidate commit / hosted governance CI | No hosted governance run verifies the uncommitted CR-014 changes. The latest successful run, 48493085053, is on the already-published v1.7.0 commit, not this candidate. | After owner authorization, commit and publish the reviewed candidate; verify hosted CI succeeds on that exact commit SHA. | Open |
| 2 | Medium | Release metadata and changelog | v1.7.0 is published; CR-014 remains under Unreleased and no next release version, notes, or deployment/rollback plan has been confirmed. | Owner to confirm a release version (recommended: v1.8.0); then prepare and review the corresponding release notes and plan. | Open |

This readiness pass did not repeat task-level code reviews or constitute a source-level security
certification. No new code finding was evident from the release evidence; the open High finding
above is an evidence blocker. The tracker CLI does not expose a bug-list command, so the
completeness of any external defect backlog was not independently verified.

## Release checklist

- [x] All CR-014 must requirements have local mapped tests and appear covered in traceability.
- [ ] Test exit criteria met: hosted governance CI on the reviewed candidate is outstanding.
- [ ] No open Critical/High defects or findings; the hosted-CI evidence blocker remains open.
- [ ] Docs and CR-014 changelog entries are present; the next release version is not assigned.
- [ ] Deployment and rollback plan for the CR-014 release is not yet prepared.
- [x] GitHub Project dry run is clean: 0 created, updated, closed, reopened or linked items; 193 unchanged.

The existing G4 approval predates CR-014 and applies to the earlier v1.7.0 release only. It
cannot be reused. No fresh G4 request or deployment request has been made.

## Recommendation: **No-go**

Local verification is positive, but the approved T3 evidence is incomplete without hosted CI
on the reviewed CR-014 commit. The release version and release/deployment artifacts also need
owner confirmation and preparation. Recommended next steps: confirm the candidate version
(v1.8.0 is suggested), authorize commit/publish so CI can run on the exact candidate, then
complete a fresh review before asking whether to request G4. This review does not itself
request or approve G4 and does not authorize deployment.
