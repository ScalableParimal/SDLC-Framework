# BUG-004: Numeric Project Estimate conflicts with tracker estimates

Severity: medium
Found during 1.1.0 release validation; T-044; REQ-017

## Reproduction and evidence

Run `python sdlc/tools/sdlc.py issues sync --dry-run --repo ScalableParimal/SDLC-Framework --project ScalableParimal/5`.
Project #5 reports `Estimate` of type `NUMBER`; the preview exits 2 because it expects `TEXT`.

## Expected behavior

Preserve the numeric field and sync tracker values such as `3d` into a separate `Tracker Estimate`
text field. Keep the existing mapping on boards where `Estimate` is already text.

## Fix and regression test

`test_req_017_preserves_numeric_project_estimate` failed before the fix and passed afterward.
The test verifies that the dry run plans `Tracker Estimate=3d` and that the simulated sync
leaves the numeric field untouched. `python -m unittest discover -s sdlc/tools` passed all
117 tests. The live dry run exited 0 and planned both tracker text fields; it made no writes.
