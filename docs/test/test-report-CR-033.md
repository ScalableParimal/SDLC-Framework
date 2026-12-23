# Test report - CR-033

Date: 2026-12-23
Hosted run revision: `b3c12fd972e378e33727e546460a4e0892b2cf8a`
Environment: Windows, Python 3.12 and Python 3.14.7; hosted Ubuntu, Python 3.12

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
- Earlier hosted run [51271724491](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51271724491)
  failed at **Tracker self-test**; **Validate SDLC state** was skipped. The owner-provided output
  identified
  `test_req_038_072_failed_apply_records_actions_without_resolving_other_targets`: it patched
  `_cmd_issues_sync` but not the preceding GitHub Project scope check, which called `gh auth
  status` and failed because the hosted runner lacked the `project` scope. The test now stubs
  `run_gh` with a scoped response, keeping the real scope check under test without depending on
  runner credentials. Corrected hosted run 51277425229 passed all governance steps.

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
unavailable deployment intervals and missing verification-run evidence, and records a 584-second
overlap between T-266 review-to-completion and implementation intervals during its correction
cycle. This reflects overlapping tracker timestamps, not independently measured work durations.
No improvement claim is made. `python sdlc/tools/sdlc.py verify list` reported no configured named
verification commands, so local test durations were not recorded as task-linked verification
events.

## Hosted CI provenance

Corrected run [51277425229](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51277425229)
ran on commit `b3c12fd972e378e33727e546460a4e0892b2cf8a`. **Tracker self-test**, **Validate SDLC
state**, **APICM freshness advisory**, and **Traceability summary** all succeeded. Its only
annotation was a Node.js 20 deprecation warning for the GitHub actions; it did not fail the job.

Earlier run [51271724491](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51271724491)
ran on `452a9beec25c6c714013bbc17c983f986f888e96`. Its tracker self-test failed because the
partial-sync test made a real GitHub CLI scope check before reaching its synthetic sync failure;
validation was skipped. The test correction stubs the `gh` response and keeps the scope check
path exercised. After correction, the focused test passed on Windows with Python 3.12 and 3.14,
and the full 469-test suite passed on both versions. No raw hosted logs or artifacts were fetched.

The earlier successful governance run
[51036990057](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51036990057) was
on older commit `dad3de7341f836508ce2bc4caa6681f789f56c71` and omitted the APICM freshness
advisory; it does not verify this candidate.

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Evidence / limits |
|---|---|---|---|---|
| APICM suite and anchored movement case | REQ-071 | T-263, T-266 | Passed | Local synthetic tests; hosted governance run passed |
| Tracker suite and lifecycle summary cases | REQ-071 | T-264, T-266 | Passed | Full 469-test suite passed on Windows; hosted tracker self-test passed after correction |
| Documentation consistency suite | REQ-069, REQ-071 | T-265, T-266 | Passed | Includes corrected current baseline/ADR references |
| Hosted governance CI with advisory | REQ-071 | T-266 | Passed | Run 51277425229 on b3c12fd: tracker self-test, validation, APICM advisory, and traceability summary succeeded |

## Exit criteria

**Met for T2 verification.** The local APICM, tracker, documentation, and validation checks
passed, including the corrected full 469-test suite on Python 3.12 and 3.14. Hosted run
51277425229 passed the tracker self-test, state validation, APICM advisory, and traceability
summary. No named verification commands are configured, so task-linked verification timing
remains unavailable and is reported as such in the structured timing section. No deployment,
external mutation, or performance-improvement claim is included.
