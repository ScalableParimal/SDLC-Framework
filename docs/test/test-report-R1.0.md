# Test report - Agentic SDLC Framework (R1.0 candidate)

Date: 2026-12-04

Candidate commit/build base: `dc65ebc30a935d3b54e28c80cc4e1a24c68ba1e2`; CR-003 changes are in the
working tree and have not been committed.

Environment: Windows, Python 3.14.7 and Python 3.12.10

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| SDLC tools unittest suite (Python 3.14.7) | 97 | 97 | 0 | 0 | `python -m unittest discover -s sdlc/tools -v` |
| SDLC tools unittest suite (Python 3.12.10) | 97 | 97 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc/tools -v` |

Additional verification:

- The prompt-to-README tests passed in both full-suite runs. In a temporary repository copy,
  removing the `/sdlc-security` row caused the actual test to fail and name `/sdlc-security`.
- `python sdlc/tools/sdlc.py validate` returned `OK`.
- `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md` regenerated the traceability
  matrix; all 12 active must requirements are covered.
- `git diff --check` was clean.
- The prior GitHub-hosted governance run (run 47167590203) passed before CR-003. It does not
  include these changes; a hosted run against the updated candidate remains outstanding.

No live scanner binaries or external DAST targets were invoked. The security integration tests
use synthetic scanner fixtures and fake command runners.

## Failures and skips (all of them)

No failures or skips in either full-suite run.

## Defects

No defects were identified during this test run; none were opened.

| BUG | Severity | Status |
|---|---|---|
| None | - | No defects identified |

## Requirement coverage (from traceability.md)

All 12 active must requirements, REQ-001 through REQ-013 excluding removed REQ-007, are marked
covered in [traceability.md](../pm/traceability.md). The test mappings and verification types,
including manual documentation reviews for REQ-011 and REQ-013, are recorded in
[test-plan.md](test-plan.md).

## Exit criteria - met for local automated and documented workflow scope

- Both complete local test suites passed: 97 passed, 0 failed, 0 skipped on Python 3.14.7 and
  Python 3.12.10.
- All 12 active must requirements have coverage in the traceability matrix.
- The missing-prompt negative check confirmed that a missing command is reported by name.
- No open Critical or High defects are recorded in the SDLC tracker.
- No separate numeric line/branch coverage threshold applies to this release; coverage
  instrumentation was not run.
- Hosted governance CI has not yet been rerun with CR-003, so hosted verification of the new
  documentation test is outstanding.

This report documents local automated and workflow-review evidence only. Live scanner execution,
external-target DAST, performance, and accessibility checks were not run. These results are not
a security certification and do not establish that the application is secure.
