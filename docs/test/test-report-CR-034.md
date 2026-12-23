# Test report — CR-034 bounded SDLC delivery and evidence automation

Date: 2026-12-23

Commit/build: Uncommitted candidate; hosted CI revision unavailable

Environment: Windows; framework test harness and GitHub integration simulated locally

## Summary

| Suite | Stage | Total | Passed | Failed | Skipped | Command |
|---|---|---:|---:|---:|---:|---|
| Synthetic intake-to-release walkthrough | Focused | 1 | 1 | 0 | 0 | `python -X utf8 -m unittest discover -s sdlc\tools -p test_sdlc.py -k AutonomyT3WalkthroughTest` |
| Framework-wide discovery | Full | 449 | 449 | 0 | 0 | `python -X utf8 -m unittest discover -s sdlc\tools -v` |

## Synthetic T3 walkthrough

`AutonomyT3WalkthroughTest.test_req_072_t3_synthetic_intake_to_release_is_isolated_and_fail_closed`
uses a disposable project. It exercises:

- A one-use batch plan for an exact task in the approved synthetic G3 plan. The task starts
  individually, then reaches review and completion only with task evidence and a documentation
  outcome.
- A batch-completion sync preview through an in-memory GitHub adapter. The adapter records no
  mutations.
- Refusal to complete an Autonomous task before its required verification result exists, followed
  by a successful task-linked focused check and eligible completion within the approved path.
- Generation and attachment of a G4 evidence packet, separate G4 and deployment sync previews,
  and synthetic G4/deployment decisions. These decisions are fixtures, not approvals in this
  repository; no deployment is executed.

The full suite also covers batch stale-plan, dependency, scope-drift, failed-check, pending-sync,
verification-freshness, packet-determinism, and timing edge cases. No live GitHub Issues or
Project writes were performed.

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Evidence / limits |
|---|---|---|---|---|
| Batch plan/authorization and task evidence tests | REQ-049, REQ-072 | T-251, T-255 | Pass | Exact G3 task scope, one-use authorization, dependencies, evidence/review boundaries, and fail-closed stops. |
| Pending sync and batch checkpoint tests | REQ-038, REQ-072 | T-252, T-255 | Pass | Declined, failed, unapplied, and partial-coverage outcomes remain pending; simulated previews do not write. |
| Verification, packet, and timing tests | REQ-049, REQ-051 | T-253, T-255 | Pass | Candidate/input freshness, distinct evidence states, packet determinism, missing timestamps, and overlaps. |
| Synthetic intake-to-release walkthrough | REQ-038, REQ-049, REQ-051, REQ-072 | T-255 | Pass locally | Temporary tracker, fake GitHub adapter, synthetic decisions, individual task evidence, and separate checkpoints. |

## Failures and skips

An intermediate full-suite run exposed temporary walkthrough-fixture mistakes and stale
baseline/ADR references in the handover and developer guides. Those were corrected; the final
full-suite rerun passed all 449 tests. No failures or skips remain in the final run.

## Additional checks

- `python sdlc\tools\sdlc.py validate`: exit 0; existing warnings remain for legacy deployments
  D-001 and D-002, which have no linked approved requirement baseline.
- `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: completed.
- `git diff --check`: clean.
- `python sdlc\tools\sdlc.py docs status`: product documentation enabled; no missing outcomes.

## Unrun or unavailable evidence

- Hosted governance CI was not dispatched or queried. This candidate is uncommitted; hosted CI
  must be observed on the reviewed candidate commit. Raw CI logs were not fetched.
- No comparable 7–10-task current-workflow timing baseline or pilot result is available yet.
  [T-256's baseline status](../pm/cycle-time-baseline.md) records why measurement is deferred;
  no savings or improvement target is claimed.
- The walkthrough's verification run is focused implementation feedback. Release-stage binding
  and invalidation are covered by the local framework tests, but no hosted release-candidate
  verification result is claimed here.

## Exit criteria

The local synthetic T3 path and local framework checks passed, with all decisions and sync
operations confined to temporary fixtures. Hosted governance CI and the prospective timing
comparison remain evidence gaps; this report is not G4 approval or deployment authorization.
