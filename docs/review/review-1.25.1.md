# Release-readiness review - v1.25.1 (2026-12-24)

Type: Release readiness (patch release)
Reviewer: AI (proposed) + human
Scope:
- [BUG-016](../test/bugs/BUG-016-cli-cp1252-output-crash.md) (T-299, REQ-079): CLI output on
  legacy-encoding consoles.
- [BUG-015](../test/bugs/BUG-015-apicm-retarget-moved-citation.md) (T-298, REQ-071): APICM
  repair of moved citations.
- No new requirements, CRs, ADRs, commands, options or state files. The requirement baseline is
  still BL-031.

Candidate commit on `release/R1.0-candidate`: `6f52ed4ea854dd471a137e957426c0d76eb18f32`
(`sdlc/VERSION` is `1.25.1`). Later commits change only tracker state, traceability and
review/release documents.

Gate state:
- G1 (BL-031), G2 and G3 remain approved. Both fixes are behavior corrections within approved
  requirements, with no requirement, design or plan change, so those gates are reused.
- The recorded G4 approval covers v1.25.0 only. This candidate needs a fresh human G4 decision.

## Verification evidence

See the [v1.25.1 test report](../test/test-report-1.25.1.md).

- The BUG-016 regression test failed before the fix and passes after it.
- Full suites: 553 tests OK on Python 3.14; OK with 1 by-design skip on Python 3.12.
- Hosted CI on `6f52ed4` succeeded:
  - [SDLC governance 51577625658](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51577625658)
  - [APICM CI 51577632034](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51577632034)

## Findings

| # | Severity | Location | Finding | Required follow-up | Status |
|---|---|---|---|---|---|
| 1 | Medium | [Pending sync ledger](../../.sdlc/pending_sync.json) | PS-001 to PS-008 remain pending. PS-001 to PS-006 were accepted by the owner for v1.25.0. **PS-007** (2 actions, 2026-12-24 09:12) and **PS-008** (2 actions, from the first T-299 sync, where GitHub did not return issue IDs) are new. A fresh `issues pending verify` (read-only) verified 1 PS-008 action. The remaining actions stay pending because the creation and field postconditions recorded at the time no longer match the issues, which later confirmed syncs updated. The G4 dry run after the confirmed sync reports zero actions, with 460 unchanged. | Owner accepts PS-007 and PS-008 as release risk for v1.25.1, and reconfirms PS-001 to PS-006. Do not resolve ledger entries by hand. | Accepted by owner Parimal Shere for v1.25.1 |
| 2 | Low | Gate evidence packet, Gate artifact hashes | The same 4 stale snapshot hashes as in v1.25.0: G1 `.sdlc/change_requests.json`, `.sdlc/requirements.json` and `docs/pm/traceability.md`, and G3 `docs/pm/traceability.md`. `git diff ef21d2f HEAD -- .sdlc/requirements.json .sdlc/change_requests.json` is empty, so the requirement and CR files are unchanged since the BL-031 baseline commit. The traceability drift reflects task progress (T-298, T-299). | Owner confirms these are lifecycle or progress snapshots, not content changes. | Confirmed by owner Parimal Shere |
| 3 | Low | APICM | `current=59, invalid=13; pending=13` citation-refresh proposals. The new BUG-016 test class changed the whole-file fingerprint of `test_sdlc.py`, which these records cite. The claims are unchanged. Informational under ADR-022; nothing is blocked. | Owner can accept the batch with `apicm proposal review-batch` at any time. | Informational |
| 4 | Low | Output fidelity | On a legacy console, characters outside its encoding print as `?`. Only the display is affected, not tracker data. Documented in the release notes. | None. | Disclosed |
| 5 | Info | Verification outcomes | No named verification commands are configured, so the packet reports `missing` for release verification. The test evidence is in the test report and hosted CI. | None for this release. | Disclosed |

There are no critical or high findings, and no open questions.

## Evidence reviewed

All checks were run in this session on 2026-12-24.

- `python sdlc/tools/sdlc.py validate`: exit 0. Only the legacy D-001/D-002 warnings remain.
- `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: regenerated. All tasks are done
  or cancelled. REQ-079 is now also covered by T-299, and REQ-071 by T-298.
- `python sdlc/tools/sdlc.py docs status`: documentation is enabled, and no task is missing a
  documentation outcome. T-299 records `CHANGELOG.md`. T-298 updated `README.md` (the
  `apicm proposal repair` description).
- `python sdlc/tools/sdlc.py gate evidence G4`: packet
  `docs/review/gate-evidence/G4-814adc6c…67cc.md`, packet SHA-256
  `b51555710665d47f4a3b4121331cbfd50c15cb7ae9ca8d9f3279214c7e913fee`. It was regenerated after
  the reports were committed, and the fingerprint is unchanged. Local validation passed and there
  are no open questions.
- `python sdlc/tools/sdlc.py issues sync --dry-run` (G4 checkpoint): 6 actions closing T-299
  and REQ-079. Applied after owner confirmation. The follow-up dry run reports zero actions, with
  460 unchanged.
- Documentation: `CHANGELOG.md` section 1.25.1 and the
  [v1.25.1 release notes](../release/release-notes-1.25.1.md) are drafted. README covers the
  BUG-015 repair behavior. BUG-016 changes no documented command or option.
- Version: `sdlc/VERSION` is `1.25.1`.

## Release checklist

- [x] The requirements in scope (REQ-079 and REQ-071) are covered and verified by regression tests.
- [x] Test exit criteria met: full suites pass locally on 3.14 and 3.12, and hosted CI passes on the
      candidate commit.
- [x] No open critical or high findings.
- [x] Docs, changelog, version and release notes are ready.
- [x] Owner decision on the PS-007/PS-008 sync risk and reconfirmation of PS-001 to PS-006
      (finding 1), and the stale-hash confirmation (finding 2).
- [ ] Fresh human G4 approval recorded.
- [ ] Separate deployment approval recorded.

## Recommendation: Go to request G4

Request G4 for v1.25.1. The owner accepted finding 1 and confirmed finding 2.

- Both fixes are small, have regression tests, and change no approved requirement or design.
- The full suites and hosted CI pass on the candidate.
- Documentation, changelog, version and release notes are ready.

Do not publish, tag or deploy before the G4 approval and a separate deployment approval are
recorded.
