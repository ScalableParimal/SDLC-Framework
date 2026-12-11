# BUG-008: Reconciliation drops repeated audit events

Severity: medium | Found in: v1.9.0 candidate, local Windows worktree | Task: T-127 | REQ: REQ-055

## Steps to reproduce

1. Run the focused regression command below. It failed before the fix and now passes.
2. The test builds a valid shared history prefix, appends the same valid event bytes twice to
   one branch's in-memory history, and calls the history merge helper with the other branch at
   the common prefix.
3. Compare the merged bytes with the prefix plus both event occurrences.

The focused test uses in-memory byte streams and does not edit the real
`.sdlc/history.jsonl`. A separate two-worktree CLI reproduction remains part of follow-up
verification.

## Expected vs actual

- Expected: Both append-only occurrences remain in the reconciled history unless a stable event
  identity proves that they are the same occurrence.
- Actual before the fix: Content-based de-duplication could emit only one copy of repeated identical
  records, silently losing an occurrence.

## Evidence (logs, screenshots)

Command:

```text
python sdlc/tools/test_sdlc.py StateReconcileUnitTest.test_req_055_preserves_repeated_identical_audit_occurrences
```

Result: 1 test failed at the assertion that the merged history should equal the base prefix
plus both event occurrences; the actual bytes contain only one appended occurrence.

## Root cause and resolution

`_reconcile_merge_history` previously paired equal events across worktrees and tracked emitted
events in a set keyed by canonical serialized content. Both paths could suppress a distinct
append-only occurrence. The fix emits each tail occurrence, preserving the shared prefix once,
branch append order, timestamp interleaving, and local-before-incoming order on timestamp ties.

## Impact and gate review

REQ-055 and ADR-012's append-only audit-history invariant were affected. CR-016 and its gate
reviews are recorded in the tracker; BL-009 captures the approved REQ-055 clarification.
T-127 and T-128 are complete, T-129 is in progress, and T-130 remains pending. No deployed
v1.9.0 environment exists. See [CR-016](../../requirements/changes/CR-016.md) for the scope
and decision context.

## Fix and regression test

The unit regression verifies two identical events in one branch tail. The real two-worktree
regression verifies that identical task-add events appended by both branches both survive, while
the shared prefix remains once.

Post-fix evidence:

- `python -X utf8 sdlc/tools/test_sdlc.py`: 128 tests passed.
- `python -X utf8 sdlc/tools/test_sdlc.py StateReconcileUnitTest StateReconcileWorktreeTest`:
  8 tests passed.
- `python -X utf8 sdlc/tools/test_sdlc.py Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough`:
  1 test passed.
- `python -X utf8 sdlc/tools/test_docs.py`: 14 tests passed.
- `python -X utf8 sdlc/tools/sdlc.py validate`: exit 0; legacy D-001/D-002 warnings.
- `python -X utf8 sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: generated the report.
- `git diff --check`: clean.

Hosted governance CI on the final reviewed commit and a fresh G4 decision remain outstanding.
This report does not claim release readiness.
