# Test report BUG-014 — T-267 pending sync recovery

Date: 2026-12-23. Commit/build: `26ab3a2` with uncommitted working-tree changes; not
release-bound. Environment: Windows, Python 3.14.7.

## Summary

| Suite | Stage | Total | Passed | Failed | Skipped | Command |
|---|---|---:|---:|---:|---:|---|
| SDLC tracker tests | Full module | 259 | 259 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_sdlc.py` |
| Synthetic partial-sync recovery | Focused repeat; also included above | 1 | 1 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_sdlc.py -k t2_synthetic_failure_and_read_only_recovery` |
| Documentation tests | Full module | 22 | 22 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_docs.py` |

## Failures and skips

An initial documentation-test run failed two assertions because the client handover still
referenced BL-027. The handover now references BL-028, and the final documentation-test run
passed all 22 tests. No failures or skips remain in the final runs.

## Defects

| BUG | Severity | Status |
|---|---|---|
| BUG-014 | Not recorded | Implementation and regression tests verified; T-267 approved and done |

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Redacted evidence / coverage limits |
|---|---|---|---|---|
| `test_req_038_072_action_id_overlap_does_not_replace_postcondition_verification` | REQ-038, REQ-072 | T-267 | Passed | Action-ID overlap alone does not resolve pending work. |
| `test_req_038_072_clean_dry_run_does_not_resolve_unapplied_actions` | REQ-038, REQ-072 | T-267 | Passed | A clean dry-run leaves unapplied actions pending. |
| `test_req_038_072_unconfirmed_postcondition_remains_pending` | REQ-038, REQ-072 | T-267 | Passed | A mismatching remote postcondition remains pending. |
| `test_req_038_072_t2_synthetic_failure_and_read_only_recovery` | REQ-038, REQ-072 | T-267 | Passed | Synthetic partial failure is recovered by read-only verification with no additional GitHub mutations. |

## Verification freshness

| Stage | Command/configuration fingerprint | Candidate revision | Relevant-input fingerprint | Current / stale | Mapped REQ/task IDs |
|---|---|---|---|---|---|
| Tracker tests | Direct local invocation; no named-command fingerprint | `26ab3a2` plus dirty worktree | Not captured; tests ran against the current worktree | Current for this run only; not release-bound | REQ-038, REQ-072 / T-267 |
| Documentation tests | Direct local invocation; no named-command fingerprint | `26ab3a2` plus dirty worktree | Not captured; tests ran against the current worktree | Current for this run only; not release-bound | REQ-069 / T-267 |

`python -m py_compile sdlc\tools\sdlc.py sdlc\tools\test_sdlc.py` and `git diff --check`
completed successfully. `python sdlc/tools/sdlc.py validate` exited 0 with legacy/unlinked
baseline warnings for D-001 and D-002. `python sdlc/tools/sdlc.py docs status` reported no
tasks missing documentation outcomes.

## Unverified requirements or tasks

The hosted governance CI was not run, and no live GitHub postcondition verification was
performed. PS-001, PS-002, and PS-003 remain pending; the synthetic walkthrough does not resolve
those real records. The test run does not establish release readiness or a G4 decision.

## Exit criteria

Local tracker and documentation checks passed, and the owner approved T-267 completion. Hosted
governance CI and live verification of the legacy pending records remain unrun, so no release
readiness claim is made.
