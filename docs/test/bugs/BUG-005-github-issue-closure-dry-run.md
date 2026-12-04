# BUG-005: Dry-run undercounts issues that would close after creation

Severity: medium
Found during 1.1.0 release validation; T-045; REQ-018

## Steps to reproduce

Leave a completed or cancelled tracker task without a linked GitHub issue, then run:

```text
python sdlc/tools/sdlc.py issues sync --dry-run --repo OWNER/REPO
```

## Expected vs actual

Expected: the preview reports that it will create the issue and then close it, and includes the
planned close in the `closed` summary count.

Actual: the dry-run branch counts the create and immediately continues. It skips the close logic
that runs after issue creation in a real sync. The live Project #5 preview reported
`created=65, closed=0` although completed/cancelled records were included among the planned
creates. No GitHub writes occurred.

## Evidence

Live preview artifact: `CR-004-Project-5-dry-run.txt`. Reproducing with one cancelled, unlinked
task will isolate the incorrect close action and count.

## Root cause

The dry-run path counted a planned issue creation and continued before reaching the shared
close/reopen reconciliation logic. Live sync continued after creating an issue, so it counted
the subsequent close while dry run omitted it.

## Fix and regression test

The dry-run create branch now reports and counts a close when the tracker record is already
complete or cancelled. `test_req_018_dry_run_counts_close_after_creating_cancelled_issue`
failed before the fix and passed afterward.

Verification:

- `python -m unittest discover -s sdlc/tools -v` on Python 3.14.7: 118 passed, 0 failed.
- `py -3.12 -m unittest discover -s sdlc/tools -v` on Python 3.12.10: 118 passed, 0 failed.
- `python sdlc/tools/test_docs.py`: 2 passed.
- Live read-only dry run before T-045 was marked done: `created=66`, `closed=57`. After marking
  T-045 done, the refreshed preview reported `created=66`, `closed=60`. No GitHub writes occurred.
