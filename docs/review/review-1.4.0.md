# Release-readiness review - v1.4.0 candidate

Date: 2026-12-08. Scope: CR-009 / REQ-038. Reviewer: AI evidence preparation; human G4 decision
pending.

## Verification tier evidence

| CR | Required tier | Evidence reviewed | Outstanding |
|---|---|---|---|
| CR-009 | T2 targeted walkthrough | 166-test local suite, 9 focused documentation tests, local validation, traceability, zero-change Project sync preview, and the accepted implement/deploy sample walkthroughs in [test-report-CR-009.md](../test/test-report-CR-009.md). Hosted governance CI passed on base commit `916c10f5ddc6649fe7589c306a840b67f3f1d429`. | Hosted governance CI must pass on the final commit containing the v1.4.0 release-review artifacts. |

## Findings and follow-ups

| Severity | Finding | Follow-up |
|---|---|---|
| Medium | Hosted governance CI has not run on the final v1.4.0 review artifacts. | Commit and publish the reviewed candidate, then run governance CI on that exact commit before requesting G4. |
| Medium | The tracker’s existing G4 approval is bound to the v1.3.0 review and test reports. | Obtain a fresh human G4 decision for v1.4.0; do not reuse the v1.3.0 approval. |

## Release checklist

- [x] All listed must requirements are covered in [traceability.md](../pm/traceability.md).
- [x] Local test exit criteria passed; the hosted check on the final review commit remains outstanding.
- [x] No open critical or high defects or findings are recorded.
- [x] README and changelog reflect CR-009 and the v1.4.0 candidate.
- [x] Deployment and rollback plan drafted for the owner-selected GitHub Release draft method.
- [ ] Hosted governance CI passes on the final reviewed v1.4.0 commit.
- [ ] Human G4 decision for v1.4.0 is obtained.

## Recommendation: No-go

Local evidence is complete, but hosted governance CI must run on the final v1.4.0 review commit
before a fresh G4 request. The stored G4 decision is for v1.3.0 only. No deployment request,
deployment approval, tag, draft, or publication is authorized by this review.
