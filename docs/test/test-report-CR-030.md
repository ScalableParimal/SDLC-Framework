# Test report — CR-030 scoped autonomy

Date: 2026-12-21
Commit/build: CR-030 source revision; hosted governance CI result pending
Environment: Windows; standard-library framework tests; GitHub sync simulated with an in-memory fake

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| Tracker and integration suite | 222 | 222 | 0 | 0 | `python sdlc\tools\test_sdlc.py` |
| Documentation consistency suite | 21 | 21 | 0 | 0 | `python sdlc\tools\test_docs.py` |
| Focused T3 walkthrough (included in tracker suite) | 1 | 1 | 0 | 0 | `python sdlc\tools\test_sdlc.py AutonomyT3WalkthroughTest` |
| Focused isolation regressions | 3 | 3 | 0 | 0 | `python sdlc\tools\test_sdlc.py SdlcCliTest.test_req_052_windows_sandbox_disables_network_and_mounts_repository_read_only SdlcCliTest.test_req_052_unavailable_isolation_falls_back_to_per_run_consent SdlcCliTest.test_req_052_fingerprint_command_reports_both_scopes_and_fails_closed` |

Additional checks:

- `python -m py_compile sdlc\tools\sdlc.py sdlc\tools\test_sdlc.py`: passed.
- `python sdlc\tools\sdlc.py validate`: exit 0; existing warnings remain for legacy deployments D-001 and D-002, which have no linked approved requirement baseline.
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

None in the final runs.

## Defects

None identified by these runs.

## Unrun or unsupported evidence

- Hosted governance CI is **not run** for the CR-030 source revision. Tracker issue
  synchronization does not publish code or start CI.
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

**Not met for release readiness.** The local automated and synthetic walkthrough evidence passes,
but hosted governance CI on a reviewed commit remains outstanding. Do not treat this report as G4
approval or as authorization to deploy.
