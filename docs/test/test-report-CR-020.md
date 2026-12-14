# CR-020 test report — v1.12.1 REQ-017 GitHub parent delivery roll-ups

Date: 2026-12-14. Evidence captured against the CR-020 candidate diff based on base HEAD `644dec2`, before creating its candidate commit.
Release version: v1.12.1 (candidate, not released). Environment: Windows, Python 3.14.7.
Scope: REQ-017, T-165. Required verification tier: **T2**.
This report records local evidence only; it is not G4 approval or deployment authorization.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| SDLC tracker suite | 171 | 171 | 0 | 0 | `python -X utf8 sdlc\tools\test_sdlc.py` |
| Documentation suite | 17 | 17 | 0 | 0 | `python -X utf8 sdlc\tools\test_docs.py` |
| Tracker validation | — | — | 0 | — | `python -X utf8 sdlc\tools\sdlc.py validate`: exit 0; T-165 missing GitHub mapping and legacy D-001/D-002 baseline warnings |
| Traceability generation | — | — | 0 | — | `python -X utf8 sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: exit 0; REQ-017 and T-165 covered |
| Whitespace check | — | — | 0 | — | `git diff --check`: exit 0 |
| Hosted governance CI | — | — | — | — | Not run; candidate commit is pending |

## Failures and skips

The final tracker and documentation suites had no failures or skips. The new cross-parent
regression failed before the fix because the later milestone omitted its assigned task; it
passed after the tracker-based roll-up change. No suite was skipped.

Hosted governance CI and live GitHub writes are unrun, not skipped test cases.

## Defects

| BUG | Severity | Status |
|---|---|---|
| BUG-010 | Medium | Fix and local regression tests complete; live Project reconciliation remains pending. |

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Redacted evidence / coverage limits |
|---|---|---|---|---|
| `test_req_017_parent_rollup_uses_tracker_assignments_and_requirement_links`; `test_req_017_parent_rollup_empty_and_cancelled_only_are_todo`; `test_req_015_parent_status_rollup_and_reopen` | REQ-017; regression constraints REQ-015 and REQ-018 | T-165 | Pass locally | Simulated GitHub responses verify tracker membership, body/Project/status consistency, hierarchy, close/reopen, empty/cancelled-only handling, and idempotency. No live GitHub mutation. |

Unverified requirements or tasks: hosted governance CI on the reviewed commit; live GitHub
Project convergence after the pending sync.

## T2 synthetic workflow walkthrough

`IssuesSyncTest.test_req_017_parent_rollup_uses_tracker_assignments_and_requirement_links`
uses a disposable tracker project and simulated `FakeGh`. It creates two requirements,
milestones, and tasks; represents G1–G3 approvals only as test-fixture data; then runs the
affected sync step and checks cross-milestone and secondary-link roll-ups, Project fields,
issue bodies, close/reopen behavior, preserved parent links, and idempotency. It stops before
G4 and makes no live GitHub calls. Synthetic gate records are not human approvals for this
project.

## GitHub sync preview

With T-165 complete, `python -X utf8 sdlc\tools\sdlc.py issues sync --dry-run` exited 0 and
proposed 1 issue creation, 94 issue updates, 25 closes, 0 reopens, 1 hierarchy link, 1 Project
item addition, and 28 field settings (176 unchanged). The preview is read-only and remains
unapplied per the owner's request to perform one consolidated sync.

## Exit criteria — not met

Local acceptance tests, documentation checks, validation, traceability, and the T2 synthetic
walkthrough passed. v1.12.1 candidate release notes and a draft deployment/rollback plan exist.
G4 is **No-go** until hosted governance CI passes on the reviewed candidate commit, as required by T2.
The proposed `github-release` target and deployment owner require
confirmation before a deployment request. The existing G4 approval predates CR-020 and does not
cover this change.
