# Agentic SDLC Framework test report - v1.10.0 candidate

Date: 2026-12-13. Scope: CR-017, REQ-039, REQ-041, REQ-042, and REQ-056.

Verification tier: T2 — required because CR-017 changes assistant-facing UX workflow guidance.
Evidence includes the full local suites, tracker validation, traceability generation, and the
offline synthetic reference walkthrough exercised by the tracker suite.

Candidate revision: `d446bba9d2a7676c692992125ed30970a055276f` on
`release/R1.0-candidate`. Local suites ran against the CR-017 source changes in the
pre-commit working-tree overlay based on `a65100221bebdc457ff43518211a86120a840eeb`.
Hosted governance CI then passed on the exact candidate revision. Environment: Windows,
Python 3.14.7 for local tests; GitHub Actions for hosted CI.

## Summary

| Suite / check | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| SDLC tracker suite | 141 | 141 | 0 | 0 | `python -X utf8 sdlc\tools\test_sdlc.py` |
| Documentation suite | 17 | 17 | 0 | 0 | `python -X utf8 sdlc\tools\test_docs.py` |
| Hosted governance CI | 1 job | 1 | 0 | 0 | Run [49123889187](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49123889187), exact `headSha` `d446bba9d2a7676c692992125ed30970a055276f`; Tracker self-test, validation, and traceability passed |
| Tracker validation | — | — | 0 | — | `python -X utf8 sdlc\tools\sdlc.py validate`: exit 0; legacy warnings for D-001 and D-002 |
| Traceability generation | — | — | 0 | — | `python -X utf8 sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: generated |
| GitHub Project sync | — | — | 0 | — | Preview showed zero pending changes; owner-authorized live sync completed with zero changes and 229 unchanged |
| Diff whitespace check | — | — | 0 | — | `git diff --check`: clean after this report was added |

The tracker suite includes offline tests for reference registration and UX checks, plus the
synthetic walkthrough using local HTML, URL-snapshot, and screenshot fixtures. It does not fetch
external references or execute supplied content.

## Failures and skips

No failures or skips. GitHub Actions reported a non-blocking Node.js 20 deprecation
annotation for `actions/checkout@v4` and `actions/setup-python@v5`; the job completed
successfully.

## Defects

No open bug-type tasks were found in the tracker; all nine recorded bug tasks are marked done.
No new defects were identified by these test runs.

| BUG | Severity | Status |
|---|---|---|
| None open | — | — |

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Redacted evidence / coverage limits |
|---|---|---|---|---|
| Tracker suite: registration and offline UX checks | REQ-041, REQ-056 | T-132–T-135 | Pass | Included in the 141 passing tests; uses temporary/local fixtures. |
| Synthetic offline reference walkthrough | REQ-039, REQ-041, REQ-042, REQ-056 | T-139 | Pass | Included in the tracker suite; uses local HTML, URL-snapshot, and screenshot fixtures without live URL access or script execution. |
| Documentation suite | REQ-039, REQ-042, REQ-056 | T-136, T-138 | Pass | 17 tests passed; validates workflow, template, and documentation updates. |
| Tracker validation and traceability | REQ-039, REQ-041, REQ-042, REQ-044, REQ-045, REQ-056 | T-140 | Pass with warnings | Validation exited 0 with legacy D-001/D-002 baseline warnings; traceability report regenerated. |

No unverified CR-017 requirements or tasks were identified by the regenerated traceability
report.

## Unrun and unsupported evidence

- No live reference URL, external design tool, or production target was accessed. This is
  intentional and outside the offline reference workflow.
- Rendered-product visual review and accessibility review are not established by these automated
  tests.
- The owner-authorized live GitHub Project sync after recording EV-004 completed with zero
  changes and 229 unchanged.

## Exit criteria — met for T2 test evidence

The local suites, tracker validation, traceability checks, and hosted governance CI on the exact
candidate revision passed; no open bug-type task was found. The legacy D-001/D-002 warnings
remain. The prior G4 approval predates CR-017 and is not a fresh release-readiness decision.
A fresh human G4 decision remains outstanding.
