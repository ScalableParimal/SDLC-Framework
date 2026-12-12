# Agentic SDLC Framework test report - v1.9.0 candidate

Date: 2026-12-11. Scope: CR-015/CR-016, REQ-053–REQ-055. This is candidate verification evidence,
not G4 approval or deployment authorization.

Requirement baseline: BL-009 includes CR-016; BL-008 remains the prior CR-015 baseline.
Deployment baseline: unlinked; no deployment record exists.

Reviewed source revision: `5c2cad2c932240fa459bb6349d50657eef127d00`. Hosted run 48976535202
passed on this exact revision. Subsequent release-readiness edits are documentation, traceability,
and observed-evidence records only; that working-tree overlay is not covered by this hosted run.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| CR-015 tracker suite (pre-CR-016) | 127 | 127 | 0 | 0 | `python sdlc/tools/test_sdlc.py` |
| Full tracker suite (post-CR-016) | 128 | 128 | 0 | 0 | `python -X utf8 sdlc/tools/test_sdlc.py` |
| CI command local reproduction (Windows, Python 3.12, Git identity unset) | 235 | 235 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc/tools -v` |
| BUG-009 focused merge-conflict regressions (Windows, Python 3.12, Git identity unset) | 2 | 2 | 0 | 0 | `py -3.12 -m unittest -v test_sdlc.Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough test_sdlc.StateReconcileWorktreeTest.test_req_055_real_worktrees_merge_independent_records_and_preserve_audit` |
| CR-016 reconciliation suites | 8 | 8 | 0 | 0 | `python -X utf8 sdlc/tools/test_sdlc.py StateReconcileUnitTest StateReconcileWorktreeTest` |
| Documentation suite | 14 | 14 | 0 | 0 | `python -X utf8 sdlc/tools/test_docs.py` |
| CR-015 T2 walkthrough (pre-CR-016) | 1 | 1 | 0 | 0 | Adopted Stockroom project and two temporary worktrees; details in [CR-015 test report](test-report-CR-015.md) |
| CR-016 adopted-product/two-worktree walkthrough | 1 | 1 | 0 | 0 | `python -X utf8 sdlc/tools/test_sdlc.py Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough` |
| Hosted governance attempts 2–3 (source-reported) | 2 | 0 | 2 | 0 | [Run 48810664266](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48810664266) on `37870805a2aec02a8e1d0d9169d535bf06114038`; Tracker self-test failed and validation was skipped; EV-001 records attempt 3 |
| Hosted governance on BUG-009 fix commit | 1 | 1 | 0 | 0 | [Run 48822858758](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48822858758) on `b42b03f7d4d1a1d11a7bfedc229185351b8ac74a`; Tracker self-test, validation, and traceability passed; EV-002 |
| Hosted governance on reviewed source revision | 1 | 1 | 0 | 0 | [Run 48976535202](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48976535202) on `5c2cad2c932240fa459bb6349d50657eef127d00`; `gh run watch 48976535202 --exit-status` exited 0 and `gh run view` confirmed success and matching SHA; EV-003 |
| Tracker validation | — | — | 0 | — | `python -X utf8 sdlc/tools/sdlc.py validate`: exit 0; legacy D-001/D-002 warnings |
| Traceability | — | — | 0 | — | `python -X utf8 sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: generated |
| Project sync | — | — | 0 | — | `issues sync --dry-run`: zero pending changes; 216 unchanged after BUG-009/#216 reconciliation |
| Diff whitespace | — | — | 0 | — | `git diff --check`: clean |

## Requirement coverage

| Requirement | Evidence | Result / limitation |
|---|---|---|
| REQ-053 | Read-only impact evidence/path tests and adopted-product walkthrough | Pass; candidates are not owner-confirmed impact |
| REQ-054 | Metadata-only evidence and fake-GitHub issue import tests; adopted-product walkthrough | Pass; no live source issue was accessed |
| REQ-055 | CR-016 repeated-event unit and real two-worktree tests; full local tracker suite; hosted governance | Pass locally for repeated occurrences, common-prefix-once behavior, and existing conflict guards; BUG-009 tests and hosted governance pass on `b42b03f` |

See the [CR-015 test report](test-report-CR-015.md) for the detailed walkthrough, assertion
iteration, verification-tier rationale, and limits.

## Failures and skips

The pre-fix BUG-008 regression failed because one identical appended occurrence was omitted; the
failure is recorded in [BUG-008](bugs/BUG-008-reconciliation-audit-multiplicity.md). Post-fix
local suites passed. Hosted governance attempts 2 and 3 reported a Tracker self-test failure on
the candidate SHA, with state validation skipped. Follow-up [BUG-009](bugs/BUG-009-git-merge-tests-require-identity.md)
identified and fixed an ambient Git identity dependency in the two merge-conflict tests. Both
focused tests and the full 235-test CI discovery command passed locally under Windows Python 3.12
with Git identity unset. Only structured hosted-run metadata and annotations were inspected; no
raw logs were fetched, so the exact error from the earlier hosted failure is not independently
confirmed. Hosted governance run 48822858758 passed on fix commit
`b42b03f7d4d1a1d11a7bfedc229185351b8ac74a`; EV-002 records the observed result.

## Exit criteria

CR-016 full local verification, documentation checks, tracker validation, traceability, Project
sync, and hosted governance on reviewed source revision `5c2cad2c932240fa459bb6349d50657eef127d00`
have current evidence. The candidate is not G4-approved or released; owner review and a fresh human G4
decision remain outstanding. No deployment decision is requested or granted.
