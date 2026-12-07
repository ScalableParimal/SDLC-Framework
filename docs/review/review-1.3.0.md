# Release-readiness review - v1.3.0 candidate

Date: 2026-12-07. Scope: CR-007 and CR-008. Reviewer: AI evidence preparation; human G4 decision pending.

## Verification tier evidence

| CR | Required tier | Evidence reviewed | Outstanding |
|---|---|---|---|
| CR-007 | T2 for its assistant-facing workflow changes | Current 160-test local run, CR-007-specific sample walkthrough, and successful hosted governance CI on `89180adb3f096383734abe0635b3a257b18cf7dd`. No human decisions were simulated. | Rerun CI on the final commit containing this post-run evidence update. |
| CR-008 | T2 for its assistant-facing workflow changes | Focused tracker/docs tests, local `validate`, temporary design/test/review samples, and successful hosted governance CI on the same commit. | Rerun CI on the final commit containing this post-run evidence update. |

## Findings and follow-ups

| Severity | Finding | Follow-up |
|---|---|---|
| Low | ADR-006 and ADR-007 headers retain “Proposed (G2 pending)” although the tracker records G2 approval; the approved files are hash-bound. | Per owner direction, preserve these artifacts for this candidate and track any header correction as a separate G2-bound update. |
| Medium | The release evidence documents were updated after hosted CI succeeded on the candidate commit. | Commit the reviewed evidence update and rerun hosted governance CI on that exact final commit. |
| Medium | The v1.3.0 candidate does not yet have a new G4 decision or deployment approval. | Obtain human G4 and separate deployment decisions; neither is granted by this review. |

## Release checklist

- [x] Traceability reflects completion of all CR-008 tasks and current evidence.
- [x] CR-007's earlier 149-test local run and CR-008's focused 74 tracker tests plus 6 documentation tests are recorded separately.
- [x] CR-008 T2 sample walkthrough is recorded; no real approvals were requested.
- [x] README and CHANGELOG cover CR-008 user-facing changes.
- [x] Hosted governance CI passed on the reviewed candidate commit (`89180adb3f096383734abe0635b3a257b18cf7dd`).
- [ ] Hosted governance CI passes again on the final commit containing the updated release evidence.
- [x] CR-007 T2 local affected-workflow walkthrough is recorded; no risk downgrade was used.
- [ ] Human G4 decision and separate deployment approval are obtained.

## Recommendation

**No-go until hosted CI passes on the final release-evidence commit; no deployment or publication is authorized.**

The existing G4 approval covers earlier scope, not the CR-007/CR-008 v1.3.0 candidate. Local
tests, validation, both T2 walkthroughs, traceability, user-facing documentation, and hosted CI
on the candidate commit are recorded. The release evidence was updated after that run, so run CI
on the final evidence commit before requesting G4. The ADR status-header follow-up is explicitly
deferred per owner direction; the tracker remains authoritative for G2 decisions. This review is
not G4 approval and authorizes neither publishing nor deployment.
