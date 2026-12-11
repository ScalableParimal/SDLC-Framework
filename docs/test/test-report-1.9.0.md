# Agentic SDLC Framework test report - v1.9.0 candidate

Date: 2026-12-11. Scope: CR-015/CR-016, REQ-053–REQ-055. This is candidate verification evidence,
not G4 approval or deployment authorization.

Requirement baseline: BL-009 includes CR-016; BL-008 remains the prior CR-015 baseline.
Deployment baseline: unlinked; no deployment record exists.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| CR-015 tracker suite (pre-CR-016) | 127 | 127 | 0 | 0 | `python sdlc/tools/test_sdlc.py` |
| Full tracker suite (post-CR-016) | 128 | 128 | 0 | 0 | `python -X utf8 sdlc/tools/test_sdlc.py` |
| CR-016 reconciliation suites | 8 | 8 | 0 | 0 | `python -X utf8 sdlc/tools/test_sdlc.py StateReconcileUnitTest StateReconcileWorktreeTest` |
| Documentation suite | 14 | 14 | 0 | 0 | `python -X utf8 sdlc/tools/test_docs.py` |
| CR-015 T2 walkthrough (pre-CR-016) | 1 | 1 | 0 | 0 | Adopted Stockroom project and two temporary worktrees; details in [CR-015 test report](test-report-CR-015.md) |
| CR-016 adopted-product/two-worktree walkthrough | 1 | 1 | 0 | 0 | `python -X utf8 sdlc/tools/test_sdlc.py Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough` |
| Tracker validation | — | — | 0 | — | `python -X utf8 sdlc/tools/sdlc.py validate`: exit 0; legacy D-001/D-002 warnings |
| Traceability | — | — | 0 | — | `python -X utf8 sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: generated |
| Project sync | — | — | 0 | — | `issues sync --dry-run`: zero pending changes; 215 unchanged |
| Diff whitespace | — | — | 0 | — | `git diff --check`: clean |

## Requirement coverage

| Requirement | Evidence | Result / limitation |
|---|---|---|
| REQ-053 | Read-only impact evidence/path tests and adopted-product walkthrough | Pass; candidates are not owner-confirmed impact |
| REQ-054 | Metadata-only evidence and fake-GitHub issue import tests; adopted-product walkthrough | Pass; no live source issue was accessed |
| REQ-055 | CR-016 repeated-event unit and real two-worktree tests | Pass for repeated occurrences, common-prefix-once behavior, and existing conflict guards; full tracker-suite rerun remains pending |

See the [CR-015 test report](test-report-CR-015.md) for the detailed walkthrough, assertion
iteration, verification-tier rationale, and limits.

## Failures and skips

The pre-fix BUG-008 regression failed because one identical appended occurrence was omitted; the
failure is recorded in [BUG-008](bugs/BUG-008-reconciliation-audit-multiplicity.md). The
post-fix tracker suite, focused reconciliation suites, and adopted-project walkthrough passed.
This evidence does not establish that the broader product is defect-free.

## Exit criteria

CR-016 full local verification, documentation checks, tracker validation, traceability, and
Project sync have current evidence. Hosted governance CI has not run on a final reviewed commit.
The candidate is not release-ready; obtain hosted CI evidence and a fresh human G4 decision before
release. No deployment decision is requested or granted.
