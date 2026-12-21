# Test report — CR-030 scoped autonomy

Date: 2026-12-21
Commit/build: `7f8a740` (original run), `e8c3bc9` (fixture corrections)
Environment: Windows Python 3.14.7 and 3.12; GitHub sync simulated with an in-memory fake

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| Tracker and integration suite | 222 | 222 | 0 | 0 | `python sdlc\tools\test_sdlc.py` |
| Documentation consistency suite | 21 | 21 | 0 | 0 | `python sdlc\tools\test_docs.py` |
| Focused T3 walkthrough (included in tracker suite) | 1 | 1 | 0 | 0 | `python sdlc\tools\test_sdlc.py AutonomyT3WalkthroughTest` |
| Focused isolation regressions | 3 | 3 | 0 | 0 | `python sdlc\tools\test_sdlc.py SdlcCliTest.test_req_052_windows_sandbox_disables_network_and_mounts_repository_read_only SdlcCliTest.test_req_052_unavailable_isolation_falls_back_to_per_run_consent SdlcCliTest.test_req_052_fingerprint_command_reports_both_scopes_and_fails_closed` |
| Framework-wide discovery (Windows, Python 3.14.7) | 372 | 372 | 0 | 0 | `python -m unittest discover -s sdlc\tools -v` |
| Framework-wide discovery (Windows, Python 3.12) | 372 | 372 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc\tools -v` |

Additional checks:

- `python -m py_compile sdlc\tools\sdlc.py sdlc\tools\test_sdlc.py`: passed.
- `python sdlc\tools\sdlc.py validate`: exit 0; existing warnings remain for legacy deployments D-001 and D-002, which have no linked approved requirement baseline.
- `py -3.12 sdlc\tools\sdlc.py validate`: exit 0; same existing warnings.
- `git diff --check`: clean.

## Synthetic T3 walkthrough

`AutonomyT3WalkthroughTest.test_req_072_t3_synthetic_intake_to_release_is_isolated_and_fail_closed`
creates a temporary project and exercises intake, G1–G4, an eligible task, a GitHub sync preview,
and deployment approval. All gate and deployment decisions are test-fixture data in a temporary
directory; they are not real approvals and cannot satisfy gates in another project.

- Assisted is the initial profile. The fixture then uses a synthetic owner-confirmed Balanced
  profile and scoped sync grant. A grant preview containing an out-of-scope parent-link operation is refused
  for per-run review; a normal dry-run succeeds. Both use an in-memory GitHub stand-in and assert
  zero mutations.
- Autonomous completion is limited to the G3-allowlisted documentation task. Completion without
  a post-start required-check result fails and leaves the task in progress; adding a passing
  recorded result permits completion within the exact path scope.
- G4 and deployment approvals are separately represented with synthetic typed decisions. No
  deployment is executed.
- The documentation suite checks that the VS Code auto-approval guidance contains only the exact
  workspace-scoped local read-only command list.

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Evidence / limits |
|---|---|---|---|---|
| `AutonomyFoundationTest` and `IssuesSyncTest` (`test_req_072_*`) | REQ-017, REQ-018, REQ-038, REQ-072 | T-213–T-215, T-219 | Pass | Allowed sync operations, out-of-scope operations, stale identity/target/policy, changing previews, expiry, and revocation. GitHub operations use `FakeGh`; no live writes. |
| Verification grant and fallback tests (`test_req_052_*`, `test_req_072_*`) | REQ-051, REQ-052, REQ-072 | T-213, T-216, T-219 | Pass | Command/input fingerprint drift and unavailable-isolation fallback require per-run authorization. The actual Windows Sandbox backend was not exercised on this host. |
| `AutonomyEligibilityTest` (`test_req_072_*`) | REQ-024, REQ-036, REQ-051, REQ-072 | T-217, T-219 | Pass | Eligible low-risk task succeeds; prohibited task/path, stale criteria, missing/failed/skipped checks, and scope drift fail closed. |
| T3 synthetic intake-to-release walkthrough | REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052, REQ-072 | T-220 | Pass locally | Assisted/Balanced/Autonomous boundaries, success/fail-closed paths, evidence gap, no-write sync preview, synthetic G1–G4, and deployment approval. |
| Human gate/deployment regression | REQ-024, REQ-072 | T-219 | Pass | Autonomous profile does not bypass interactive G4 or deployment approval. |
| `AutonomyDocumentationTests` | REQ-072 | T-218, T-220 | Pass | Exact command allowlist and workspace-scope guidance are checked in product instructions, README, workflow, and user/developer guides. |

## Failures and skips

- **Hosted failure:** [GitHub Actions run 50806223191](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50806223191),
  source revision `7f8a740f51b803e679d4ddcc254d2f79c779d2a7`, failed in `Tracker self-test`
  on Ubuntu/Python 3.12. The `Validate SDLC state` step was skipped; `Traceability summary`
  succeeded. The owner supplied two failing test names and their assertion summaries:
  - `test_req_052_effectful_command_cannot_receive_reusable_grant`: the fixture simulated an
    available Sandbox executable but not the Windows platform, so the platform check returned
    before the effect check. The fixture now simulates Windows for both fingerprint selection
    and grant issuance.
  - `test_req_052_sandbox_rejects_python_runtime_outside_protected_directories`: the fixture used
    Windows path strings with the host's `pathlib.Path`. On Linux they did not form a parent/child
    path pair. The fixture now uses host-native paths under a temporary simulated Windows tree.
  Raw job logs were not fetched. The hosted failures are source-reported, not a local reproduction.
- Local framework-wide discovery passed on Windows with Python 3.14.7 and Python 3.12 (372
  tests each) before the fixture corrections. After the corrections,
  `py -3.12 -m unittest discover -s sdlc\tools -p test_sdlc.py -k req_052` passed all 13
  selected tests on Windows.
- **Hosted rerun:** [GitHub Actions run 50814247595](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50814247595)
  on `e8c3bc9441003af231182b58449921af69230594` reported `Tracker self-test` successful and
  `Validate SDLC state` failed. This step result is source-reported; raw logs were not fetched.
- A disposable clean checkout of `e8c3bc9` with LF checkout settings reproduced validation
  exit 1 for RD-003, RD-004 and RD-005. For all nine snapshot artifacts, the working-tree
  bytes match their manifest SHA-256 values, while the committed blobs differ only in line
  endings. In the disposable checkout, copying the original bytes and using the existing
  snapshot `.gitattributes` pattern preserved all nine hashes in the Git index.
  `py -3.12 sdlc\tools\sdlc.py validate` then exited 0 with the existing D-001/D-002 warnings.
- The repair was published in commit `8d7dd759484eab235e6465c9c3efc739dad37afc`. Per-round
  `.gitattributes` files protect the RD-003, RD-004 and RD-005 snapshots, and all nine artifact
  blob hashes match their existing manifest SHA-256 values. Before commit,
  `git diff --cached --ignore-space-at-eol --stat` showed only the three attributes files,
  confirming the snapshot diffs were line-ending-only.
- `python sdlc\tools\sdlc.py validate` exited 0 in the working tree with the existing D-001
  and D-002 warnings. An archive of the exact staged index also validated with exit 0 and
  the same warnings.
- Follow-up checks after the repair: `python sdlc\tools\test_sdlc.py AutonomyT3WalkthroughTest`
  passed (1 test), `python sdlc\tools\test_docs.py` passed (21 tests), and
  `python sdlc\tools\sdlc.py validate` exited 0 with the existing D-001/D-002 warnings.
- **Hosted verification:** [GitHub Actions run 50825101518](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50825101518),
  dispatched for `8d7dd759484eab235e6465c9c3efc739dad37afc`, completed successfully.
  `Tracker self-test`, `Validate SDLC state` and `Traceability summary` all succeeded. Raw
  job logs were not fetched. GitHub reported a non-blocking Node.js 20 deprecation annotation.

## Defects

Two cross-platform test fixture issues, described above. No production behavior was changed.

## Unrun or unsupported evidence

- Windows Sandbox is unavailable on this host: `Test-Path "$env:windir\System32\WindowsSandbox.exe"`
  returned false, and `Get-Command WindowsSandbox.exe` found no executable. The live Sandbox
  boundary remains unverified.
- No repository `.vscode/settings.json` or `.code-workspace` file was found. The exact
  workspace-scoped command allowlist is verified by documentation tests, but active VS Code
  settings were not inspected or exercised.

## Verified no-Sandbox behavior (2026-12-21)

In a disposable project with a registered no-effect fixture, the real CLI
`python sdlc\tools\sdlc.py --root <temporary-project> verify fingerprint sandbox-preflight`
exited 2, reported that Windows Sandbox was unavailable, directed the caller to per-run consent,
and emitted no reusable fingerprints. The preflight did not execute the configured command.
`python sdlc\tools\test_sdlc.py SdlcCliTest.test_req_052_unavailable_isolation_falls_back_to_per_run_consent`
passed (1 test); it covers the consent route with a simulated isolation failure. Neither check
verifies a successful isolated run.

## Exit criteria

The T3 walkthrough and hosted tracker/state verification evidence are complete for T-220.
Windows Sandbox runtime isolation and active VS Code settings remain unverified and disabled
under the owner-approved restricted pilot. This report is not G4 approval or deployment
authorization; those decisions remain human-only.
