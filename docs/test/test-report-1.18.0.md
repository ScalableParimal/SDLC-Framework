# Test report - v1.18.0 candidate

Date: 2026-12-21 | Baseline: BL-023 | Change: CR-030
Reviewed tag candidate: `7c7e07e10e73008152f2ea43f2e7423fd9eea1d9`
(`sdlc/VERSION` is `1.18.0` in this commit).

## Summary

| Suite or check | Result | Command or evidence |
|---|---|---|
| CR-030 synthetic T3 walkthrough | 1 passed | `python sdlc\tools\test_sdlc.py AutonomyT3WalkthroughTest` |
| Documentation consistency | 21 passed | `python sdlc\tools\test_docs.py` |
| Tracker validation | Exit 0; existing D-001 and D-002 baseline-link warnings | `python sdlc\tools\sdlc.py validate` |
| APICM hosted matrix | All four Ubuntu/Windows and Python 3.10/3.14 jobs passed on the reviewed tag candidate | [GitHub Actions run 50835074082](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50835074082) |
| SDLC governance | Tracker self-test, state validation, and traceability summary passed on the reviewed tag candidate | [GitHub Actions run 50835074668](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50835074668) |

Both hosted runs used `workflow_dispatch` on `release/R1.0-candidate` and report the exact
candidate SHA above (`gh run view <id> --json headSha,event,status,conclusion,jobs`). The
test and review records were finalized after CI and are not the tag target. Raw job logs were
not fetched. GitHub emitted a non-blocking Node.js 20
deprecation annotation for the existing Actions versions.

## CR-030 evidence and limits

- The synthetic intake-to-release walkthrough exercises Assisted, Balanced, and Autonomous
  boundaries, success and fail-closed paths, evidence gaps, and a no-write GitHub sync preview.
  Gate decisions and deployment approval in the fixture are synthetic test data; no real gate or
  deployment action is authorized by the test.
- REQ-052 tests cover unavailable-isolation fallback and fingerprint/effect checks. The actual
  Windows Sandbox runtime boundary was not exercised on this host.
- VS Code documentation tests verify the exact read-only command guidance. Active VS Code
  settings and harness behavior were not inspected or exercised.
- The owner approved a restricted pilot with per-run verification consent, no reusable Sandbox
  grants, and no custom VS Code auto-approval. This is not acceptance of unverified isolation.
- The [CR-030 test report](test-report-CR-030.md) contains the detailed requirement mapping,
  earlier hosted failures, and the snapshot-byte repair evidence.

## Exit criteria

Local focused checks and both hosted workflows pass for the reviewed tag candidate. The
Windows Sandbox and active VS Code boundaries remain unverified and disabled under the restricted
pilot. This report is evidence only; it is not G4 approval or deployment authorization.
