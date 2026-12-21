# Release-readiness review - APICM v1.17.0 (2026-12-21)

Scope: initial APICM release against BL-022 (CR-028 and CR-029), draft PR #346 at head
`360b69d`, and the prerequisite integration proposal in draft PR #351. Reviewer: AI
(recommendation for human review).

## Verification tier evidence

| CR | Tier | Rationale | Evidence reviewed | Owner risk acceptance |
|---|---|---|---|---|
| CR-028, CR-029 | T2 | Shared assistant workflow changes and revised acceptance/claims | [Current test report](../test/test-report-1.17.0.md), isolated no-SRS APICM sample, prior T2 walkthroughs, approved BL-022 and revised G2/G3, hosted checks on PR head `360b69d` | None recorded; CR-029 is a scope change, not a verification waiver. |

## Findings

| Severity | Finding | Before G4 |
|---|---|---|
| Medium | BUG-013 fixed the observed transient SQLite lock fallback; T-212 is done. However, six stale-evidence proposals remain pending owner/delegate review. Actual Copilot-agent session reuse is not demonstrated; the owner accepted this as a documented known limitation on 2026-12-21. | Review the six proposals without treating acceptance as automatic. |
| Medium | Draft PR #346 targets `cr-023-deployment-supersession` as selected by the owner. Draft PR #351 remains open and proposes integrating that base into `release/R1.0-candidate`; the integration stack includes changes beyond CR-023. | PR #351 is still unmerged. Complete human review and decide integration before merging or otherwise integrating #346. |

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
- [x] BUG-013's focused regression covers one-lock recovery, persistent-lock fallback, and no retry for unrelated SQLite errors. The full local suite passed 341 tests; ten concurrent CLI pairs returned matching nonempty accepted records and citations.
- [x] Hosted APICM matrix and governance checks passed on commit `360b69d`: [APICM run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50736611462), [governance run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50736611459).
- [x] Draft prerequisite PR #351 is open from `cr-023-deployment-supersession` to `release/R1.0-candidate`; its governance check passed. The 32-commit stack has not been merged.
- [ ] Six stale-evidence proposals reviewed by the configured owner/delegate.
- [x] Actual Copilot-agent session reuse explicitly assessed: on 2026-12-21 the owner (Parimal Shere)
  accepted it as a documented known limitation of v1.17.0, to be demonstrated during the first
  product-repository pilot. It remains unverified and is not claimed as release evidence.
- [ ] Prerequisite base branch integrated following human review of draft PR #351.
- [ ] Fresh G4 and separate deployment approval. The currently recorded G4 is unrelated.

## Recommendation: No-go

The approved NFR-04 deferral resolves the historical scope blocker without implying the
benchmark passed. Release artifacts now separate v1.17.0 from the published v1.16.0 record.
BUG-013 is resolved and local plus hosted checks pass on `360b69d`. The owner accepted unverified
actual agent-session reuse as a documented known limitation. Six pending stale-evidence
proposals and the unmerged prerequisite integration through
draft PR #351 remain unresolved. Do not request G4 or deploy on the basis of this assessment. The
[historical v1.16.0 APICM assessment](review-1.16.0-apicm-followup.md) remains unchanged.
