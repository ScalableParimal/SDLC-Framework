# Test report - CR-033

Date: 2026-12-23
Hosted run revision: `452a9beec25c6c714013bbc17c983f986f888e96` (before the test-isolation correction)
Environment: Windows, Python 3.12 and Python 3.14.7

## Summary

| Suite | Stage | Total | Passed | Failed | Skipped | Command |
|---|---|---:|---:|---:|---:|---|
| Full tracker test suite | Local full suite | 469 | 469 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc\tools`; `python -m unittest discover -s sdlc\tools` (Python 3.14.7) |
| APICM | Focused / T2 | 48 | 48 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_apicm.py` |
| Tracker | Focused / T2 | 254 | 254 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_sdlc.py` |
| Documentation | Focused / T2 | 22 | 22 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_docs.py` |
| Anchored citation movement | Focused / T2 | 1 | 1 | 0 | 0 | `python -m unittest test_apicm.ApicmRepositoryTest.test_req_071_anchored_symbol_ignores_unrelated_edits_and_tracks_line_movement` |
| Tracker validation | State check | – | Exit 0 | 0 | 0 | `python sdlc/tools/sdlc.py validate` (local) |

The first documentation-suite run found four stale client-handover/developer-guide references
(BL-026 and ADR-025). Those references were corrected to BL-027 and ADR-026; the subsequent
22-test documentation run passed.

## Failures and skips

- Resolved during this verification: the initial `test_docs.py` run had four failures in
  `test_req_069_current_baseline_and_adr_references`; the rerun after correcting the references
  passed all 22 tests.
- No skipped tests were reported by the final APICM, tracker, or documentation suite runs.
- Hosted governance run [51271724491](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51271724491)
  failed at **Tracker self-test**; **Validate SDLC state** was skipped. The GitHub run metadata
  did not identify a failing test. The owner-provided failure output identified
  `test_req_038_072_failed_apply_records_actions_without_resolving_other_targets`: it patched
  `_cmd_issues_sync` but not the preceding GitHub Project scope check, which called `gh auth
  status` and failed because the hosted runner lacked the `project` scope. The test now stubs
  `run_gh` with a scoped response, keeping the real scope check under test without depending on
  runner credentials. The APICM advisory and traceability summary steps succeeded. The correction
  is locally verified; a hosted rerun is still pending.

## APICM report and proposal preview

- `python sdlc/tools/sdlc.py apicm report` completed successfully: 2 current records, 18 invalid
  records, 19 pending proposals (17 citation-refresh, 1 invalidation, 1 repair), and 55 active
  requirements without accepted knowledge. These are observed counts, not fixed expectations.
- A local repair proposal preview for `PK-UX-REFERENCES-OFFLINE` was created as
  `AP-BDE050BCA6C54C1D2334`, linked to invalidation
  `AP-979B2ABAD87B5913ADED`. It remains pending; no accepted record was changed or proposal
  accepted.
- The temporary repair draft was removed after previewing. The proposal remains in the ignored,
  worktree-local APICM cache.

## Structured timing

`python sdlc/tools/sdlc.py cr timing CR-033` generated
[`cycle-time-CR-033.md`](../pm/cycle-time-CR-033.md). It reports only tracker events, exposes the
unavailable deployment intervals and missing verification-run evidence, shows no overlapping
measured stage intervals, and makes no improvement claim. `python sdlc/tools/sdlc.py verify list`
reported no configured named verification commands, so local test durations were not recorded as
task-linked verification events.

## Hosted CI provenance

Run [51271724491](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51271724491)
ran on commit `452a9beec25c6c714013bbc17c983f986f888e96`. The **Tracker self-test** failed, and
**Validate SDLC state** was skipped; the **APICM freshness advisory** and **Traceability
summary** succeeded. The owner-provided failure output showed that the test's incomplete mock
allowed a real `gh auth status` call to run before its synthetic sync failure. The correction
stubs the authorization response in the test. After that correction, the focused test passed on
Windows with Python 3.12 and 3.14, and the full 469-test suite passed on both versions. These are
local results; the corrected candidate still needs a hosted rerun.

The earlier successful governance run
[51036990057](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51036990057) was
on older commit `dad3de7341f836508ce2bc4caa6681f789f56c71` and omitted the APICM freshness
advisory; it does not verify this candidate.

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Evidence / limits |
|---|---|---|---|---|
| APICM suite and anchored movement case | REQ-071 | T-263, T-266 | Passed locally | Local synthetic tests; hosted tracker self-test failed on the pre-correction revision |
| Tracker suite and lifecycle summary cases | REQ-071 | T-264, T-266 | Passed locally | Full 469-test suite passed on Windows after the test-isolation correction; hosted rerun pending |
| Documentation consistency suite | REQ-069, REQ-071 | T-265, T-266 | Passed | Includes corrected current baseline/ADR references |
| Hosted governance CI with advisory | REQ-071 | T-266 | Failed on pre-correction revision | Run 51271724491 failed at tracker self-test and skipped validation; owner-provided output identifies the auth-scope-dependent test failure; corrected hosted run pending |

## Exit criteria

**Not met yet.** The local APICM, tracker, documentation, and validation checks passed, including
the corrected full 469-test suite on Python 3.12 and 3.14. Hosted run 51271724491 failed on the
pre-correction revision; the corrected candidate has not yet been run in hosted CI. No named
verification commands are configured, so task-linked verification timing is unavailable. No
deployment, external mutation, or performance-improvement claim is included.
