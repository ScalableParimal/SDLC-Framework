# Release-readiness review - APICM v1.17.0 (2026-12-20)

Scope: initial APICM release against BL-022 (CR-028 and CR-029), draft PR #346 and candidate
changes not yet in a release commit. Reviewer: AI (recommendation for human review).

## Verification tier evidence

| CR | Tier | Rationale | Evidence reviewed | Owner risk acceptance |
|---|---|---|---|---|
| CR-028, CR-029 | T2 | Shared assistant workflow changes and revised acceptance/claims | [Current test report](../test/test-report-1.17.0.md), isolated no-SRS APICM sample, prior T2 walkthroughs, approved BL-022 and revised G2/G3, hosted checks on PR head `a266daa` | None recorded; CR-029 is a scope change, not a verification waiver. |

## Findings

| Severity | Finding | Before G4 |
|---|---|---|
| Medium | Self-hosted APICM on the owner-enabled framework repo returned identical accepted-record context in two sequential CLI processes, but one simultaneous process fell back to path-only results with `database is locked`. Refresh also invalidated one citation and generated a local proposal; actual agent-session reuse is not demonstrated. | Review the concurrency degradation and stale-record proposal; do not treat CLI process reuse as actual agent-session evidence. Resolve or explicitly assess these risks before a fresh G4 request. |
| Medium | Draft PR #346 targets `cr-023-deployment-supersession` as selected by the owner. Draft PR #351 now proposes integrating that base into `release/R1.0-candidate`; GitHub compare shows 32 commits ahead, 0 behind, and 147 changed files. Its subjects span safe upgrades, documentation lifecycle, deployment supersession, requirement-neutral CR handling, and v1.13.0-v1.16.0 release evidence. | This is a multi-change integration stack, not an isolated CR-023 patch. PR #351 governance passed, but the stack remains unmerged; complete human review and decide merge before integrating #346. |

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
- [x] Hosted APICM matrix and governance checks passed on PR head `a266daa`: [APICM run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958277), [governance run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958179).
- [x] Draft prerequisite PR #351 is open from `cr-023-deployment-supersession` to `release/R1.0-candidate`; its governance check passed. The 32-commit stack has not been merged.
- [ ] All retained criteria fully verified and the prerequisite base branch integrated.
- [ ] Fresh G4 and separate deployment approval. The currently recorded G4 is unrelated.

## Recommendation: No-go

The approved NFR-04 deferral resolves the historical scope blocker without implying the
benchmark passed. Release artifacts now separate v1.17.0 from the published v1.16.0 record.
Local and hosted checks pass on `a266daa`; the concurrent-index reliability issue, review proposal,
actual agent-session evidence, and prerequisite base-branch integration through draft PR #351
remain unresolved. Do not request G4 or deploy on the basis of this assessment. The
[historical v1.16.0 APICM assessment](review-1.16.0-apicm-followup.md) remains unchanged.
