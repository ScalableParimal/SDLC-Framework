# Test report - CR-033

Date: 2026-12-23
Candidate revision: `e567a0f06a0ce33e9f8ea30afc557af4fd6f4a0e` (worktree dirty)
Environment: Windows, Python 3.14.7

## Summary

| Suite | Stage | Total | Passed | Failed | Skipped | Command |
|---|---|---:|---:|---:|---:|---|
| APICM | Focused / T2 | 48 | 48 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_apicm.py` |
| Tracker | Focused / T2 | 254 | 254 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_sdlc.py` |
| Documentation | Focused / T2 | 22 | 22 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_docs.py` |
| Anchored citation movement | Focused / T2 | 1 | 1 | 0 | 0 | `python -m unittest test_apicm.ApicmRepositoryTest.test_req_071_anchored_symbol_ignores_unrelated_edits_and_tracks_line_movement` |
| Tracker validation | State check | – | Exit 0 | 0 | 0 | `python sdlc/tools/sdlc.py validate` |

The first documentation-suite run found four stale client-handover/developer-guide references
(BL-026 and ADR-025). Those references were corrected to BL-027 and ADR-026; the subsequent
22-test documentation run passed.

## Failures and skips

- Resolved during this verification: the initial `test_docs.py` run had four failures in
  `test_req_069_current_baseline_and_adr_references`; the rerun after correcting the references
  passed all 22 tests.
- No skipped tests were reported by the final APICM, tracker, or documentation suite runs.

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

No hosted run exists for candidate commit `e567a0f06a0ce33e9f8ea30afc557af4fd6f4a0e`.
The newest successful governance run inspected was
[51036990057](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51036990057), on
older commit `dad3de7341f836508ce2bc4caa6681f789f56c71`; its job did not include the APICM
freshness advisory step. It does not verify this candidate or the advisory. The local worktree is
dirty, and no commit or push was made.

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Evidence / limits |
|---|---|---|---|---|
| APICM suite and anchored movement case | REQ-071 | T-263, T-266 | Passed | Local synthetic tests; no hosted run for this candidate |
| Tracker suite and lifecycle summary cases | REQ-071 | T-264, T-266 | Passed | Local tests; no task-linked named verification event |
| Documentation consistency suite | REQ-069, REQ-071 | T-265, T-266 | Passed | Includes corrected current baseline/ADR references |
| Hosted governance CI with advisory | REQ-071 | T-266 | Unrun for candidate | No run on current candidate; older successful run omitted the advisory |

## Exit criteria

**Not met.** Local APICM, tracker, documentation, and validation checks passed. Hosted governance
CI including the APICM advisory has not run on this candidate. No named verification commands are
configured, so task-linked verification timing is unavailable. No deployment, external mutation,
or performance-improvement claim is included.
