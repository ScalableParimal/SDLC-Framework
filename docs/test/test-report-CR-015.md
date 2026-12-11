# CR-015 test report — Brownfield integrations and parallel delivery

Date: 2026-12-11. Scope: REQ-053–REQ-055, T-125–T-126. Required tier: **T2**. This report records
verification evidence only; it is not G4 approval or deployment authorization.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| CR-015 adopted-project/two-worktree walkthrough | 1 | 1 | 0 | 0 | `python sdlc/tools/test_sdlc.py Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough` |
| Tracker suite | 127 | 127 | 0 | 0 | `python sdlc/tools/test_sdlc.py` |
| Documentation tests | 14 | 14 | 0 | 0 | `python sdlc/tools/test_docs.py` |
| Tracker validation | — | — | 0 | — | `python sdlc/tools/sdlc.py validate`: exit 0; legacy D-001/D-002 warnings |
| Traceability | — | — | 0 | — | `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: wrote report |
| Diff whitespace | — | — | 0 | — | `git diff --check`: clean |

## T2 adopted-project and two-worktree walkthrough

`Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough` uses a
temporary copy of the synthetic Stockroom product. It verifies that:

- adopt mode initializes a brownfield project and leaves existing `src/` and `tests/` files
  byte-identical;
- a synthetic G1 fixture enables local planning, but no G3 request or approval is made;
- `cr impact` includes explicitly supplied source and test paths;
- an external CI reference records its source revision and `unverified` provenance without
  fetching a run, log, or artifact;
- independent task and milestone records from two temporary Git worktrees reconcile through a
  read-only preview and validated apply; and
- the common history prefix, G1 audit decision, both independent records, and original product
  files remain intact after staging, with tracker validation exiting successfully.

Gate confirmation is simulated only inside this isolated test harness. It is not a human
approval. No configured product command, product test suite, live GitHub issue request, or
external write was performed. Issue import preview, idempotency, and no-write behavior are
covered by the tracker suite using a fake GitHub CLI response.

## Failures and skips

The first walkthrough-test attempt exposed an incorrect test assertion about the external
evidence registry envelope; the assertion was corrected. The final focused walkthrough and full
suite passed. No product defect or skipped test remains.

## Requirement coverage

| Requirement | Evidence | Result and limit |
|---|---|---|
| REQ-053 | `test_req_053_impact_reports_evidence_and_rejects_escaping_paths_read_only`; adopted-product walkthrough | Pass; candidate paths are not owner-confirmed impact |
| REQ-054 | `test_req_054_*`; adopted-product walkthrough | Pass; issue import uses a fake GitHub CLI, and no live source issue was accessed |
| REQ-055 | `test_req_055_*`; both real-worktree tests | Pass; independent records and audit history are retained; conflicts fail closed |

## G4 readiness and exit criteria

The local T2 walkthrough, tracker suite, documentation tests, validation, traceability, and
whitespace check passed. T-126 is complete; final traceability now shows REQ-053–REQ-055 covered.
Hosted governance CI on the final reviewed commit was not run. The owner-authorized review-state
and completion-state Project syncs applied, and the final follow-up dry-run reported zero pending
changes. Hosted governance CI on the final reviewed commit remains outstanding. Therefore this
report does not claim release readiness: obtain hosted CI evidence and a fresh human G4 decision
before release. No deployment decision is requested or granted here.
