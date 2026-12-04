# Test report - CR-004 GitHub project management sync

Date: 2026-12-04

Scope: REQ-014 through REQ-018 (milestones, Epic/Feature/Task issue hierarchy, labels and
GitHub Milestones, GitHub Project v2 items/fields, one-way sync, documentation and dry-run safety).

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| SDLC tools unittest suite (Python 3.14.7) | 118 | 118 | 0 | 0 | `python -m unittest discover -s sdlc/tools -v` |
| SDLC tools unittest suite (Python 3.12.10) | 118 | 118 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc/tools -v` |

Additional verification:

- `python sdlc/tools/sdlc.py validate` returned `OK`.
- `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md` regenerated the matrix with
  T-046 complete; all 17 active must requirements are marked covered.
- `git diff --check` was clean.
- `python sdlc/tools/test_docs.py`: 2 passed.
- The GitHub sync scenarios use the in-memory `FakeGh`; dry-run tests assert no simulated
  mutations and unchanged tracker state. Migration, issue hierarchy, Project fields/options,
  idempotency, stale-value reconciliation, and GraphQL error handling are covered.
- A read-only live query verified access to personal Project #5.
- After earlier partial attempts stopped on issue-ID resolution and the reserved `Type` field,
  the authorized retry using `Tracker Type` completed: it created and closed T-046 as issue #67,
  reconciled Project fields/options/items, and linked it under REQ-017. It reported
  `created=1`, `updated=2`, `closed=1`, `linked=1`, `project_fields_created=4`,
  `project_options_added=4`, `project_items_added=17`, and `project_fields_set=280`.
- The post-sync dry run identified 35 existing task bodies that needed dependency issue-number
  references. After explicit authorization, the follow-up sync reported `updated=35` and no
  other changes. The final dry run reports `created=0`, `updated=0`, `closed=0`, `reopened=0`,
  `linked=0`, zero Project changes, and `unchanged=67`. A read-only check confirmed T-002 now
  references T-001 as `(#22)`.

## Failures and skips (all of them)

No failures or skips in either full-suite run.

## Defects

Six integration defects were discovered during live validation:
GitHub CLI scope parsing (BUG-001), personal Project lookup (BUG-002), built-in Milestone field
handling (BUG-003), numeric Estimate field handling (BUG-004), and dry-run closure counting
(BUG-005) have been fixed and accepted (T-041 through T-045). The reserved `Type` field issue
(BUG-006/T-046) is fixed, has passing regression tests, and was accepted; T-046 is done.

## Requirement coverage

The test mappings for REQ-014 through REQ-018 are recorded in [test-plan.md](test-plan.md).
The refreshed [traceability matrix](../pm/traceability.md) marks all 17 active must requirements
covered.
The automated checks exercise the relevant CLI behavior through temporary repositories and a
simulated `gh`. The selected live Project was read and updated successfully. The follow-up
dependency-reference updates were applied, and the final dry run confirms no reconciliation
actions remain.

## Exit criteria - met for local automated and simulated-GitHub scope

- Both complete local test suites passed: 118 passed, 0 failed, 0 skipped on Python 3.14.7 and
  Python 3.12.10.
- All 17 active must requirements are covered in the refreshed traceability matrix.
- Tracker validation and whitespace checks passed.
- Dry-run purity, tracker-authoritative reconciliation, migration without duplicate issues,
  Project field compatibility, and sync idempotency have automated coverage.
- Live issue, hierarchy, Project field/item, and dependency-reference reconciliation was
  verified against Project #5. The final dry run reports 67 unchanged items and no planned
  writes.

These results include live integration evidence, but are not release approval or deployment
authorization.
