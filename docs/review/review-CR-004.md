# Review - CR-004 GitHub project management sync (2026-12-04)

Type: Implementation and test-evidence review (not G4 release readiness)

Reviewer: AI (evidence summary); human review pending

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | Medium | GitHub Project v2 sync integration | The GraphQL path is covered by a simulated `gh`, but has not been exercised against a live GitHub Project. API schema, account scope, and permissions are therefore not verified in a real target. | If live validation is needed, select a test repository and Project, review `issues sync --dry-run`, then explicitly authorize the write run and record its result. | Open limitation |

## Evidence reviewed

- [CR-004 test report](../test/test-report-CR-004.md): 113 passed, 0 failed, 0 skipped on Python 3.14.7 and Python 3.12.10.
- `python sdlc/tools/sdlc.py validate`: `OK`.
- `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: all 17 active must requirements are marked covered.
- `git diff --check`: clean.
- Simulated-`gh` tests cover milestone/requirement/task issue creation and migration, parent/child hierarchy, status roll-up, labels and GitHub Milestones, Project field creation and option preservation, issue item/value synchronization, idempotency, stale-value correction, error handling, and dry-run purity.
- README and planning/status/implementation guidance describe the one-way tracker-to-GitHub flow and require a reviewed dry run plus explicit confirmation before writes.
- No live GitHub Project was queried or modified.

## Recommendation: No-go for live Project rollout pending live validation

Automated and simulated-GitHub checks pass for the tested scope. The open limitation means this
review does not establish live API compatibility and is not a Go recommendation for live use.
This is an implementation evidence review only; it does not approve G4, a release, or a
deployment. A human must decide whether to run an explicitly approved live test.
