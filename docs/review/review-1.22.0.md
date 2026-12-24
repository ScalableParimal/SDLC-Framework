# Release-readiness review - v1.22.0 (2026-12-24)

Type: Release readiness
Reviewer: AI (proposed) + human
Scope: CR-038 milestone M1 (M84, T-270–T-277): modular tracker CLI package (REQ-079, REQ-026; ADR-029). Requirement baseline BL-031.
Candidate commit: `2196dce5d2a5add6cb768f62f1ce0c2b9a82653a` (code and tests); tracker and evidence follow-up `eb69994b1d81efaa5ad66a2d70018292695841ff` on `release/R1.0-candidate`.
Gate state: G1 (BL-031), G2 and G3 are approved for CR-038. The recorded G4 approval covers v1.21.0 only. v1.22.0 needs a fresh human G4 decision.

## Verification tier evidence

| CR | Required tier | Evidence reviewed | Status |
|---|---|---|---|
| CR-038 (M1) | T3 | [v1.22.0 test report](../test/test-report-1.22.0.md): full suite (483 tests on Python 3.14 and 3.12); split harness; synthetic intake-to-release walkthrough (`AutonomyT3WalkthroughTest`); split vs unsplit sample walkthrough across 6 phases; upgrade from v1.21.0 on a synthetic installed project; `validate`; hosted governance CI. | Evidence present for M1. The walkthrough covering each risk class and the GitHub approval mode applies to M85/M86 and is not in this release's scope. |

## Findings

| # | Severity | Location | Finding | Required follow-up | Status |
|---|---|---|---|---|---|
| 1 | Medium | [Pending sync ledger](../../.sdlc/pending_sync.json) | PS-001–PS-005 (71 actions) remain unresolved, as accepted by the owner for v1.21.0. PS-006 (43 actions, from the CR-038 G3 sync) is new. `issues pending verify` reports all 43 as pending: 32 created issues, 10 field updates and 1 state change no longer match their recorded postconditions. These issues have since been updated by later syncs, including the M84 body updates and closures. The fresh G4 dry run reports zero actions, but that does not verify the historical postconditions. | Owner decides whether to accept PS-006 as release risk alongside PS-001–PS-005. Do not resolve ledger entries manually. | Accepted by owner Parimal Shere for v1.22.0 |
| 1a | High | `gate request G4` | Refused: *All tasks must be done or cancelled before G4. Open: T-278 ... T-297.* The G3 plan targets per-milestone releases (M84 = v1.22.0), but the tracker's G4 rule is project-wide, so v1.22.0 cannot be requested while M85-M87 remain open. | Owner decides the release path; do not cancel planned tasks or bypass the rule. | Owner decision (Parimal Shere): hold v1.22.0 as a verified unreleased candidate, continue M85, and request a single G4 when CR-038 is complete |
| 2 | Low | [Gate evidence packet](gate-evidence/G4-57fb9da876328dc2229af32fcb85c95926728cd1da2e04884687a92c04b0ca15.md), Gate artifact hashes | 4 stale hashes: G1 `.sdlc/change_requests.json`, `.sdlc/requirements.json` and `docs/pm/traceability.md`, plus G3 `docs/pm/traceability.md`. `git diff ef21d2f HEAD` shows no change to the requirement or CR files since the BL-031 baseline commit, so their drift happened within the G1 approval and baselining. The traceability drift reflects M84 task progress. The SRS, CR-038, ADRs, architecture and delivery plan hashes are current. | Owner confirms these are lifecycle/progress snapshots, not content changes. | Confirmed by owner Parimal Shere |
| 3 | Low | `sdlc/tools/test_cli_split.py` | The exact help-text golden runs only on Python 3.14, so hosted CI on 3.12 skips it. On 3.12, parser structure and the transcript (argparse error text normalized) are still compared. | Accept, or add a 3.12 help golden captured from the split base in a later change. | Disclosed |
| 4 | Low | `sdlc/tools/sdlc.py` facade | Patching the re-exported names on `sdlc` no longer changes behavior, as intended by ADR-029. This could affect downstream projects whose custom tests patch tracker internals. Plain imports keep working. | Documented in the developer guide and the [release notes](../release/release-notes-1.22.0.md) upgrade section. | Documented |
| 5 | Low | `cr list` | Fails on a cp1252 console because of a `→` character. The defect predates the split; the transcript golden shows identical behavior before and after. | Separate `/sdlc-fix`. | Open, not a regression |
| 6 | Info | APICM | `invalid=20` after the code move. This is informational under ADR-022/ADR-029 and blocks nothing. | Review the citation-refresh proposals in a later APICM pass. | Informational |
| 7 | Process | G4 and deployment | The previous G4 approval covers v1.21.0. No v1.22.0 deployment request exists. | Fresh human G4 decision, then a separate deployment approval. | Expected next human decision |

No critical or high findings.

## Evidence reviewed

- `python sdlc/tools/sdlc.py validate`: exit 0; legacy D-001/D-002 baseline-link warnings remain.
- `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: regenerated. REQ-079 and REQ-026 are covered by done tasks T-270–T-277.
- `python sdlc/tools/sdlc.py docs status`: documentation enabled; no missing task outcomes.
- `python sdlc/tools/sdlc.py gate evidence G4`: packet `G4-57fb9da8…b0ca15.md`, packet SHA-256 `f88e2ea8a4d4041dd0d01cd57e0fdb9688258a18fb29a75f48d5c4495b02569d`. No open questions. No named verification commands are configured, so the packet reports `missing` for release verification outcomes; the test evidence is recorded in the test report instead.
- `python sdlc/tools/sdlc.py issues sync --dry-run` (G4 checkpoint): fingerprint `5f8f57c9d77c979698d25579e6eb23ae2e0b14650c36d64a10ae96dccd297d81`, zero actions, 458 unchanged.
- Hosted governance CI: [run 51413238820](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51413238820), success on `2196dce`. The earlier [run 51411197668](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51411197668) on `b940b43` failed because of the harness portability gap that `2196dce` fixed.
- Documentation: the developer guide, README layout and client handover were updated (T-276, owner-accepted). There is no user-facing command change, so the README command table is unchanged. `CHANGELOG.md` has a 1.22.0 candidate section, and the [release notes](../release/release-notes-1.22.0.md) are drafted.
- Version: `sdlc/VERSION` is `1.22.0`.
- Open tasks: 20 tasks in M85–M87 remain open. They belong to later CR-038 releases (v1.23.0–v1.25.0), as planned in G3, and are outside v1.22.0. All M84 tasks are done.

## Release checklist

- [x] Every must requirement in scope (REQ-079) is covered and verified; REQ-026 is covered.
- [x] Test exit criteria met: full suite passes locally on 3.14 and 3.12, and hosted CI passes.
- [x] No open critical or high findings.
- [x] Docs, changelog, version and release notes are ready.
- [x] The T3 evidence for M1 is recorded in the test report.
- [x] Owner decision on PS-006 sync risk (finding 1) and stale-hash confirmation (finding 2).
- [ ] Fresh human G4 approval recorded.
- [ ] Separate deployment approval recorded.

## Recommendation: Go to request G4

Request G4, subject to the owner decisions on findings 1 and 2. The M1 split preserves CLI behavior according to the golden and walkthrough comparisons. The full suite and hosted governance CI pass, and documentation and version metadata are ready. Do not publish, tag or deploy before the G4 approval and a separate deployment approval are recorded.
