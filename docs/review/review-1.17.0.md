# Release-readiness review - APICM v1.17.0 (2026-12-19)

Scope: initial APICM release against BL-022 (CR-028 and CR-029), draft PR #346 plus local
changes not yet in a release commit. Reviewer: AI (recommendation for human review).

## Verification tier evidence

| CR | Tier | Rationale | Evidence reviewed | Owner risk acceptance |
|---|---|---|---|---|
| CR-028, CR-029 | T2 | Shared assistant workflow changes and revised acceptance/claims | [Current test report](../test/test-report-1.17.0.md), isolated no-SRS APICM sample, prior T2 walkthroughs, approved BL-022 and revised G2/G3, hosted check status for the older PR head | None recorded; CR-029 is a scope change, not a verification waiver. |

## Findings

| Severity | Finding | Before G4 |
|---|---|---|
| Medium | FR-02/FR-08 have synthetic evidence only: the assistant classified a source/test fixture and two separate CLI processes retrieved the same accepted records, but the contradictory test was not run and fixture opt-in was mocked. | Keep behavior and conflict status explicitly unverified; review the process-level persistence evidence and any remaining risk before G4. |
| Medium | Draft PR #346 targets `cr-023-deployment-supersession` as selected by the owner. No separate PR for that base branch was found; GitHub compare shows it 32 commits ahead of the default `release/R1.0-candidate` branch. | Confirm integration of the prerequisite branch before merging. |

## Release checklist

- [x] Tracker has no open tasks: 195 done, 16 cancelled. T-211 was cancelled administratively,
  not completed. Q-008 and the approved delivery-plan disposition keep the benchmark in M66
  for a replacement task once a local setup is authorized.
- [x] `validate` exits 0 with the two legacy baseline-link warnings; `docs status` reports
  no missing outcomes; traceability regenerated. `issues sync --dry-run` reports no pending
  changes (341 unchanged); no additional live sync was needed.
- [x] Separate v1.17.0 candidate notes and deployment plan now use BL-022; the v1.16.0
  notes and plan were restored to their published BL-018 scope.
- [x] The README and product guides describe the opt-in workflows. Candidate guide markers
  now identify v1.17.0 as unreleased.
- [x] The isolated sample confirms source/test claim classification and process-level context
  persistence; limitations are recorded in the test report.
- [x] Hosted APICM matrix and governance checks passed on PR head `de8dcbc`: [APICM run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50644438320), [governance run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50644438324).
- [ ] All retained criteria fully verified and the prerequisite base branch integrated.
- [ ] Fresh G4 and separate deployment approval. The currently recorded G4 is unrelated.

## Recommendation: No-go

The approved NFR-04 deferral resolves the historical scope blocker without implying the
benchmark passed. Release artifacts now separate v1.17.0 from the published v1.16.0 record.
Local and hosted checks pass on `de8dcbc`; the synthetic acceptance limits and prerequisite
base-branch integration remain unresolved. Do not request G4 or deploy on the basis of this
assessment. The
[historical v1.16.0 APICM assessment](review-1.16.0-apicm-followup.md) remains unchanged.
