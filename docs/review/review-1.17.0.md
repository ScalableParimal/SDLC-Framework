# Release-readiness review - APICM v1.17.0 (2026-12-21)

Scope: initial APICM release against BL-022 (CR-028 and CR-029), reviewed at merged candidate
commit `69b124e8a047ee2b44847ab4bd2bec531aad4d0d` on `release/R1.0-candidate`, including
PRs #351 and #346. Reviewer: AI (recommendation for human decision).

## Verification tier evidence

| CR | Tier | Rationale | Evidence reviewed | Owner risk acceptance |
|---|---|---|---|---|
| CR-028, CR-029 | T2 | Shared assistant workflow changes and revised acceptance/claims | [Current test report](../test/test-report-1.17.0.md), isolated no-SRS APICM sample, prior T2 walkthroughs, approved BL-022 and revised G2/G3, full local suite and hosted checks on the exact candidate | NFR-04 remains deferred under CR-029. The owner accepted actual Copilot-agent session reuse as a known limitation for v1.17.0, to be assessed in the first product-repository pilot. |

## Findings

| Severity | Finding | Before G4 |
|---|---|---|
| Medium (accepted limitation) | Actual Copilot-agent session reuse has not been demonstrated. The owner accepted this as a known limitation for v1.17.0 on 2026-12-21; the first product-repository pilot remains the follow-up. No session-reuse or token-savings claim is made. | No release blocker; preserve the limitation and verify during the pilot. |

## Release checklist

- [x] Tracker has no open tasks: 196 done, 16 cancelled. T-212 is complete. T-211 was cancelled administratively,
  not completed. Q-008 and the approved delivery-plan disposition keep the benchmark in M66
  for a replacement task once a local setup is authorized.
- [x] `validate` exits 0 with the two legacy baseline-link warnings; `docs status` reports
  no missing outcomes; traceability regenerated. `issues sync --dry-run` reports no pending
  changes (343 unchanged).
- [x] Separate v1.17.0 candidate notes and deployment plan now use BL-022; the v1.16.0
  notes and plan were restored to their published BL-018 scope.
- [x] The README and product guides describe the opt-in workflows. Candidate guide markers
  now identify v1.17.0 as unreleased.
- [x] The isolated sample confirms source/test claim classification and process-level context
  persistence; limitations are recorded in the test report.
- [x] BUG-013's focused regression covers one-lock recovery, persistent-lock fallback, and no retry for unrelated SQLite errors. The full suite on the exact candidate passed 341 tests; ten concurrent CLI pairs returned matching nonempty accepted records and citations.
- [x] All five hosted checks passed on exact candidate `69b124e8a047ee2b44847ab4bd2bec531aad4d0d`: [APICM matrix](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50739165166), [governance](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50739165194).
- [x] PR #351 and PR #346 are merged into `release/R1.0-candidate`; the merged candidate is `69b124e8a047ee2b44847ab4bd2bec531aad4d0d`.
- [x] The owner confirmed all six stale-evidence proposals were accepted; `apicm proposal list` returned no pending proposals.
- [x] Actual Copilot-agent session reuse explicitly assessed: on 2026-12-21 the owner (Parimal Shere)
  accepted it as a documented known limitation of v1.17.0, to be demonstrated during the first
  product-repository pilot. It remains unverified and is not claimed as release evidence.
- [ ] Fresh G4 for this exact review and separate deployment approval. The currently recorded G4
  covers v1.15.0 documentation corrections, not this candidate.

## Recommendation: Go (pending fresh G4)

The approved NFR-04 deferral resolves the historical scope blocker without implying the
benchmark passed. Release artifacts separate v1.17.0 from the published v1.16.0 record.
BUG-013 is resolved; the full local suite, hosted checks, tracker validation, and documentation
outcome checks pass on or for the exact merged candidate. The owner-reviewed proposals are
accepted, and the prerequisite integration is complete. Actual agent-session reuse remains an
accepted, disclosed limitation, not verified evidence. Request a fresh G4 only after the owner
agrees with this recommendation; deployment still requires its own separate human approval. The
[historical v1.16.0 APICM assessment](review-1.16.0-apicm-followup.md) remains unchanged.
