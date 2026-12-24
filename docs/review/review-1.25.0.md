# Release-readiness review - v1.25.0 (2026-12-24)

Type: Release readiness (combined; single G4 for CR-038)
Reviewer: AI (proposed) + human
Scope:
- All of [CR-038](../requirements/changes/CR-038.md), milestones M1–M4 (M84–M87, T-270–T-297).
- Requirements REQ-077, REQ-078, REQ-079, REQ-080 and REQ-081, plus the related REQ-023,
  REQ-026, REQ-028, REQ-036, REQ-049 and REQ-072.
- ADR-027 to ADR-030.
- Requirement baseline BL-031.

The candidate includes the held, unpublished v1.22.0, v1.23.0 and v1.24.0 candidates.

Candidate commits on `release/R1.0-candidate`:
- Code and tests last changed in `e2f89ba51a3a` (M87 Linux path fix).
- Tracker and evidence follow-up is `a833994`.

Gate state:
- G1 (BL-031), G2 and G3 are approved for CR-038.
- The recorded G4 approval covers v1.21.0 only. This candidate needs a fresh human G4 decision.

## Verification tier evidence

CR-038 requires tier T3 for each milestone.

| Milestone | Required tier | Evidence reviewed | Status |
|---|---|---|---|
| M1 (v1.22.0) | T3 | [v1.22.0 test report](../test/test-report-1.22.0.md) and [v1.22.0 review](review-1.22.0.md): full suite (483 tests, Python 3.14 and 3.12); split-vs-unsplit harness and walkthrough; upgrade from v1.21.0; [CI 51413238820](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51413238820) on `2196dce`. | Present |
| M2 (v1.23.0) | T3 | [v1.23.0 test report](../test/test-report-1.23.0.md): `RiskRoutingT3WalkthroughTest` (Minor through a combined review, Major through sequential gates; G4 and deployment untouched); risk routing suite (18 tests); full suite (501 tests on 3.14 and 3.12); [CI 51519222590](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51519222590) on `1fe6af4`. | Present |
| M3 (v1.24.0) | T3 | [v1.24.0 test report](../test/test-report-1.24.0.md): `GitHubApprovalT3WalkthroughTest` (G1–G4 and deployment with recorded `gh` evidence, refusals, disable); GitHub approval suite (18 tests); full suite (519 tests on 3.14 and 3.12); [CI 51528867938](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51528867938) on `fbba743`. | Present |
| M4 (v1.25.0) | T3 | [v1.25.0 test report](../test/test-report-1.25.0.md): `McpSpecKitT3WalkthroughTest` (Spec Kit import, MCP read-only stdio session, G1–G3, export); MCP suite (21 tests); Spec Kit suite (11 tests); full suite (551 tests on 3.14 and 3.12); [CI 51543418591](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51543418591) on `e2f89ba`. The earlier [run 51542633883](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51542633883) on `3e41b9b` failed and was fixed (finding 6). | Present |

## Findings

| # | Severity | Location | Finding | Required follow-up | Status |
|---|---|---|---|---|---|
| 1 | Medium | [Pending sync ledger](../../.sdlc/pending_sync.json) | PS-001 to PS-006 (114 actions) remain pending. **PS-001 to PS-005** were accepted by the owner for v1.21.0. **PS-006** was accepted for the v1.22.0 candidate. A fresh `issues pending verify` (read-only) kept every action pending. The issues have since been updated or closed by later confirmed syncs, so they no longer match the postconditions recorded at creation. The G4 dry run reports zero actions (458 unchanged), but that does not verify the historical postconditions. No new ledger entries were added during M85–M87, and each of their syncs was applied after confirmation and followed by a clean dry run. | Owner reconfirms acceptance of PS-001 to PS-006 as release risk for v1.25.0. Do not resolve ledger entries manually. | Accepted by owner Parimal Shere for v1.25.0 |
| 2 | Low | [Gate evidence packet](gate-evidence/G4-c5e40014ec31c42f091a7ff8978e5876db0fbf8d8738dc20d3cf1368b3532988.md), Gate artifact hashes | The same 4 stale hashes as in v1.22.0: G1 `.sdlc/change_requests.json`, `.sdlc/requirements.json` and `docs/pm/traceability.md`, and G3 `docs/pm/traceability.md`. `git diff ef21d2f HEAD -- .sdlc/requirements.json .sdlc/change_requests.json` is empty, so the requirement and CR files are unchanged since the BL-031 baseline commit. The traceability drift reflects task progress through M87. All SRS, CR-038, ADR, architecture, delivery plan and product instruction hashes are current. | Owner confirms these are lifecycle or progress snapshots, not content changes. | Confirmed by owner Parimal Shere |
| 3 | Low | Synthetic-only verification (M86, M87) | GitHub approval evidence, Spec Kit import/export and MCP were verified only with recorded `gh` fixtures, synthetic v1.5.1-shaped folders and the framework's own stdio client. No live PR, CODEOWNERS file, environment approval, real Spec Kit CLI output or third-party MCP host was exercised. All of these features are opt-in or invoked explicitly. | Disclosed in the release notes. Consider a live pilot before enabling GitHub approval evidence in this repository. | Disclosed |
| 4 | Low | `sdlc/tools/test_cli_split.py` | The exact help-text golden runs only on Python 3.14. Hosted CI on 3.12 skips it but still compares parser structure and the transcript. | Accept, or add a 3.12 golden in a later change. | Disclosed |
| 5 | Low | Spec Kit import | Requirements imported from `FR-nnn` lines have no acceptance criteria. `validate` warns until a BA adds them. | Documented in the user guide and release notes. | Disclosed |
| 6 | Low | `sdlc_mcp.py` `contained_path` | On POSIX, the M87 commit accepted Windows-form paths such as `C:/Windows/x.md`, so hosted CI run 51542633883 failed. Fixed in `e2f89ba`, which applies Windows path rules on every platform and adds more test cases. Run 51543418591 passed. | None. | Fixed and verified |
| 7 | Low | `cr list` | Fails on a cp1252 console because of a `→` character. Pre-existing; not a regression. | Separate `/sdlc-fix`. | Open, not a regression |
| 8 | Info | APICM | `current=0, invalid=20; pending=20` citation-refresh proposals after the code move. Informational under ADR-022; nothing is blocked. | Review the proposals in a later APICM pass. | Informational |
| 9 | Info | Verification outcomes | No named verification commands are configured, so the packet reports `missing` for release verification. The test evidence is in the test reports and hosted CI instead. | Optional: configure `verify` commands in a later change. | Disclosed |
| 10 | Process | G4 and deployment | The previous G4 approval covers v1.21.0. No deployment request exists for this candidate. | Fresh human G4 decision, then a separate deployment approval. | Expected next human decision |

No critical or high findings. The v1.22.0 high finding 1a (G4 refused while M85–M87 were open) is
resolved: all 297 tasks are now done (281) or cancelled (16).

## Evidence reviewed

All checks were run in this session on 2026-12-24 against HEAD `a833994`.

- `python sdlc/tools/sdlc.py validate`: exit 0. Only the legacy D-001/D-002 baseline-link
  warnings remain.
- `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: regenerated.
  - REQ-077: implemented by T-278–T-280 and T-282; verified by T-281 and T-283.
  - REQ-078: implemented by T-284–T-286 and T-288; verified by T-287 and T-289.
  - REQ-079: implemented by T-271–T-274 and T-276; verified by T-270, T-275 and T-277.
  - REQ-080: implemented by T-290, T-291 and T-296; verified by T-294 and T-297.
  - REQ-081: implemented by T-292, T-293 and T-296; verified by T-295 and T-297.
  - REQ-023, REQ-026, REQ-028 and REQ-072 are covered by done tasks.
  - All tasks are done.
- `python sdlc/tools/sdlc.py docs status`: documentation is enabled; no task is missing a
  documentation outcome.
- `python sdlc/tools/sdlc.py gate evidence G4`: packet
  `G4-c5e40014…32988.md`, packet SHA-256
  `b6feb362ac7c073a3d6fa50bb77e0cba7f7d9ea82ff2305e1cfa41267b25d76a`. Local validation passed and
  there are no open questions.
- `python sdlc/tools/sdlc.py issues pending verify` (read-only): no action resolved (finding 1).
- `python sdlc/tools/sdlc.py issues sync --dry-run` (G4 checkpoint): zero actions, 458
  unchanged; preview fingerprint
  `a4d01ce9aee3881e4c6b96ac4cc9fcf5a6a1889f21ef655036a29e191f4c3f9f`.
- Hosted governance CI: listed per milestone in the tier table. The latest run on the code
  (`e2f89ba`) succeeded. `a833994` changes only tracker evidence.
- Documentation: the README, workflows and the user, developer and operations guides were
  updated in T-276, T-282, T-288 and T-296, each accepted by the owner. `CHANGELOG.md` has
  sections 1.22.0–1.25.0. The [v1.22.0](../release/release-notes-1.22.0.md) and cumulative
  [v1.25.0](../release/release-notes-1.25.0.md) release notes are drafted.
- Version: `sdlc/VERSION` is `1.25.0`.

## Release checklist

- [x] Every must requirement in scope (REQ-077, REQ-079, REQ-023, REQ-026, REQ-028) is covered and
      verified. The should requirements REQ-078, REQ-080, REQ-081 and REQ-072 are also covered.
- [x] Test exit criteria met: full suites pass locally on 3.14 and 3.12, and hosted CI passes for
      every milestone's final code commit.
- [x] No open critical or high findings.
- [x] Docs, changelog, version and release notes are ready.
- [x] The T3 evidence for M1–M4 is recorded in the test reports.
- [x] Owner decision on the PS-001 to PS-006 sync risk (finding 1) and stale-hash confirmation
      (finding 2).
- [ ] Fresh human G4 approval recorded.
- [ ] Separate deployment approval recorded.

## Recommendation: Go to request G4

Request G4 for v1.25.0. The owner accepted finding 1 and confirmed finding 2.

- The four CR-038 milestones are complete, and each has T3 walkthrough evidence and green
  hosted CI.
- The new capabilities are opt-in or invoked explicitly, and disabled-mode behavior is covered by
  tests.
- Documentation, changelog, version and release notes are ready.

Do not publish, tag or deploy before the G4 approval and a separate deployment approval are
recorded.
