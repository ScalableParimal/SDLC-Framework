# BUG-003: Built-in Project Milestone conflicts with tracker milestone IDs

Severity: medium
Found during 1.1.0 release validation; T-043; REQ-017

## Reproduction and evidence

Run `python sdlc/tools/sdlc.py issues sync --dry-run --repo ScalableParimal/SDLC-Framework --project ScalableParimal/5`.
The live preview exited 2 with `GitHub Project field 'Milestone' has type 'MILESTONE'; expected TEXT.`
No GitHub writes occurred.

## Expected behavior

Leave the built-in GitHub `Milestone` field alone and sync tracker IDs such as `M6` into a
separate `Tracker Milestone` text field. Retain the existing `Milestone` text mapping on boards
without an exact built-in `Milestone` field.

## Fix and regression test

The field mapping uses `Tracker Milestone` only when `Milestone` has GitHub's native
`MILESTONE` type. `test_req_017_preserves_builtin_project_milestone` failed before the
fix and passed afterward, covering the preview, simulated apply and repeat sync.
`python -m unittest discover -s sdlc/tools` passed all 116 tests. The live preview passed
the Milestone check, then stopped at `Estimate` (`NUMBER` on the board, `TEXT` in the
sync). No GitHub writes occurred.
