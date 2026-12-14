# BUG-010: GitHub parents show Todo despite completed tracker tasks

Severity: medium | Found in: v1.12.0, GitHub Project ScalableParimal/5
Task: T-165 | Requirement: REQ-017 | Change: [CR-020](../../requirements/changes/CR-020.md)

## Steps to reproduce

1. Assign completed tasks for the same requirement to two tracker milestones. Link the
   later task to a second requirement as well.
2. Derive Epic and Feature statuses with the current sync rules. The task is a GitHub
   sub-issue of its first Feature, which sits under the earlier milestone's Epic.

## Expected vs actual

Expected: The later milestone counts the task assigned to it, and the second requirement
counts the task linked to it. Both show `Done` when their applicable tasks are complete.

Actual: Both show `Todo` because the status calculation sees no GitHub descendant tasks.
The tracker task itself remains `done`.

## Evidence

On 2026-12-14, the live Project showed all 164 task cards as `Done` (150) or `Cancelled`
(14). All 19 screenshot rows were confirmed as `Todo`; the full board had 24 such
parent rows (14 milestones and 10 requirements). For M46 (#257), its five completed
tracker tasks T-160 through T-164 appear under REQ-065 (#258) in M44. REQ-003 (#7) has two
cancelled sub-issues, while its completed linked tasks are parented under REQ-002 (#6).
Before defect intake, `issues sync --dry-run` reported zero changes.

A read-only synthetic test run via `python -X utf8 -` used two milestones, two requirements
and two completed tasks. `test_tracker_assignments_count_across_github_parent_boundaries`
exited 1: the later milestone and the secondary requirement both returned `Todo` instead of
`Done`. No repository test file was changed.

## Root cause and gate impact

`issue_parent_map` models GitHub's single-parent hierarchy. `descendant_tasks` uses that map
for delivery status in the Project, the issue body and issue closure. The hierarchy
cannot represent every tracker assignment or requirement link.

The proposed fix changes parent delivery behavior in REQ-017 and the approved roll-up
design in ADR-004. REQ-015 hierarchy and REQ-018 read-only, one-way sync remain regression
constraints. Reconfirm G1, G2 and G3 through CR-020 before implementation; v1.12.0's release
approval does not cover this change.

## Fix and regression test

Implemented in `sdlc/tools/sdlc.py`: Epic roll-ups now use tasks assigned to the tracker
milestone, and active Feature roll-ups use every task linked to the requirement. GitHub's
single-parent hierarchy remains unchanged. The issue body, Project Status and parent
close/reopen behavior use the same tracker-derived task sets.

Regression coverage in `sdlc/tools/test_sdlc.py` verifies cross-milestone assignment,
secondary requirement links, body/Project/status consistency, close/reopen, unchanged
hierarchy, idempotency, empty task sets and cancelled-only task sets. The full local tracker
and documentation test results are recorded in the CR-020 test plan; hosted governance CI
and live GitHub writes remain pending.

The post-intake dry run proposed creating and linking T-165 and reopening M8 (#3) and
REQ-017 (#20) for the new open bug. It did not correct the original 24 rows. The owner
deferred live sync; it remains pending a fresh preview and separate authorization.
