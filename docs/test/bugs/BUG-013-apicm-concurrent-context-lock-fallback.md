# BUG-013: APICM context may fall back during concurrent index access

Severity: medium (proposed; owner confirmation pending) | Found in: v1.17.0 candidate, Windows/Python 3.12 | Task: T-212 | REQ: REQ-071 | CR: CR-029

## Steps to reproduce

1. Use an APICM-enabled repository with accepted records and a populated local index.
2. Launch two separate `python sdlc/tools/sdlc.py apicm context --task "<same task brief>"` processes at the same time.
3. Compare their modes, records, references, and warnings.
4. Repeat the same task sequentially as a control.

## Expected vs actual

Expected (proposed): retry a transient SQLite lock once before degrading. If retrieval remains
unavailable, retain the explicitly labelled path-only fallback; do not present it as accepted
record context.

Actual: one simultaneous invocation returned `accepted-record-index`; the other returned
`path-only-fallback` with an explicit warning that the APICM index operation failed because the
database was locked. A subsequent sequential pair returned identical accepted-record results.

## Evidence (logs, screenshots)

Observed on the owner-enabled SDLC Framework repository on Windows/Python 3.12. The two
simultaneous CLI processes used the same task brief. One returned the accepted-record index; the
other reported `Accepted-record retrieval is unavailable: APICM local index operation failed:
database is locked` and used path-only fallback. Two sequential processes immediately afterward
both returned the same six records and seven citations. No raw source excerpts were persisted.

## Root cause

`apicm_index.retrieve_context()` refreshes the shared per-worktree SQLite index on every request.
`refresh_index()` opens a write transaction and wraps SQLite database errors as `ValueError`.
`cmd_apicm_context()` catches that error and returns path-only fallback with exit code 0. There is
no bounded retry for a transient lock before degrading the accepted-record result. The actual
simultaneous probe and the deterministic fault-injection test below reproduce this path.

## Impact and gate review

- Affected requirement: REQ-071 FR-08 shared task-specific context retrieval; consider NFR-05
  graceful degradation as a related design constraint.
- Affected design: ADR-021 local SQLite index and its concurrency risk/mitigation. ADR-022's
  shared workflow and explicit fallback contract remain unchanged.
- Changed code and tests: `sdlc/tools/apicm_index.py` and `sdlc/tools/test_apicm.py`.
  The existing CLI fallback in `sdlc/tools/sdlc.py` is unchanged.
- Environment: local, owner-enabled Windows/Python 3.12 repository; no deployment or runtime
  service impact observed.
- Proposed fix: retry a transient SQLite lock once in the shared retrieval path, then preserve
  the existing explicit path-only fallback if the retry still fails. This stays within the local
  SQLite design and does not change requirement wording. Blast radius is the APICM index retrieval
  module and its regression tests.
- Effort: unestimated. Risk: the retry may not resolve longer contention; persistent failure must
  remain visible as degraded path-only context. Verify on Windows/Linux and Python 3.10+.
- Gate impact: G1 is unchanged because no requirement wording or acceptance criteria change.
  G2 is affected by the newly observed concurrency risk and proposed mitigation in ADR-021. G3 is
  affected because T-212 was absent from the approved delivery plan. The owner approved the
  updated G2 and G3 reviews on 2026-12-21, before implementation.

## Fix and regression test

Accepted-record retrieval now waits briefly and retries once when SQLite reports a transient lock
during refresh or search. If the retry fails, the CLI still warns and returns labelled path-only
fallback. Other errors are not retried.

The pre-fix command `python -m unittest discover -s sdlc/tools -p test_apicm.py -k retries_transient`
failed with `path-only-fallback` instead of `accepted-record-index`. The updated
`test_req_071_context_retries_transient_database_lock` injects SQLite errors at refresh and checks
one-lock recovery, fallback after two locks, and no retry for a disk I/O error.

On 2026-12-21 (Windows/Python 3.14.7), ten simultaneous pairs of
`python -X utf8 sdlc/tools/sdlc.py apicm context --task "deployment supersession approval baseline replacement"`
all returned matching, nonempty accepted records and matching citations. This stress probe
does not establish that each pair encountered a lock; the fault-injection regression covers that
case. `python -m unittest discover -s sdlc/tools` passed all 341 tests on this Windows run.
Hosted Windows/Linux verification for the fix is still pending.
