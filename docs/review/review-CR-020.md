# Release-readiness review — CR-020 / v1.12.1

Date: 2026-12-14. Candidate version: v1.12.1 (not released). Scope: REQ-017, T-165 and candidate commit `5f6bc920e56c7d3b99ad09b451db952919cda24f`, based on `644dec2`. Reviewer: AI evidence preparation; owner decision pending.

## Review scope

The direct review covered the tracker-derived roll-up helpers in `sdlc/tools/sdlc.py`, the
simulated-GitHub regressions, the approved ADR/architecture, and the README, CHANGELOG and
product instructions.

The milestone task set is selected by tracker milestone assignment; the active requirement task
set includes every tracker requirement link. Those sets feed the issue body, Project Status and
parent close/reopen decision. The existing GitHub single-parent hierarchy remains in
`issue_parent_map`. The shared status precedence is unchanged.

No substantive code correctness, security, error-handling, or performance findings were
identified in this scope. The tests cover the cross-milestone and secondary-link cases, empty
and cancelled-only sets, Project fields, close/reopen behavior, hierarchy preservation, and
idempotency.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-020 | T2 | T2 is triggered because `.github/instructions/product.instructions.md` was updated after G2. CR-020 proposed T1 for its original code/documentation scope; no tier reduction is used. | [Test report](../test/test-report-CR-020.md): 171 tracker tests, 17 documentation tests, validation, traceability, dry-run preview, synthetic T2 walkthrough, and successful hosted governance CI run [49328297416](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49328297416) on the exact candidate commit. | None. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| — | — | Reviewed CR-020 scope | No substantive code findings identified. | — | — |

## Release checklist

- [x] CR-020's affected REQ-017 criteria are covered by passing local simulated-GitHub tests and traceability.
- [x] T2 exit criteria met: hosted governance CI passed on the reviewed candidate commit.
- [x] No open critical or high code-review findings identified in the reviewed scope.
- [x] v1.12.1 candidate changelog/release notes and a draft deployment/rollback plan are present; confirm the proposed target and owner before deployment request.
- [x] GitHub sync dry run reviewed and recorded. Its nonzero changes remain unapplied per the owner's request; this outstanding sync alone does not block a G4 request.

The current dry run proposes 1 issue creation, 94 issue updates, 25 closes, 0 reopens, 1
hierarchy link, 1 Project item addition, and 28 field settings (176 unchanged). The existing G4
approval predates CR-020 and is not reused. No fresh G4 request has been made.

## Recommendation: **Go**

The T2 evidence and release-readiness checklist are complete. The outstanding GitHub sync is
recorded and does not by itself block G4. Confirm the proposed release target and owner before
a deployment request. This report recommends **Go** for a fresh G4 request; it does not itself
request or approve G4, authorize a live GitHub sync, or authorize deployment.
