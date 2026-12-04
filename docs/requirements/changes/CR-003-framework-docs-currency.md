# CR-003: Keep the framework user guide current

Requested by: User · Date: 2026-12-03 · Urgency: Medium · Status: Approved

## Description and rationale

The framework's user guide is `README.md`. After R1.0 it was out of date:

- 13 prompt files exist in `.github/prompts/`, but the README command table lists 12.
  `/sdlc-security` is missing.
- The README does not mention optional security scanning or link to `CHANGELOG.md`.
- The R1.0 review checked "Docs, changelog and version updated" even though the README had not
  been updated. That manual check missed the gap.

Nothing in the framework keeps its own guide current when features are added or changed.
`/sdlc-docs` writes product business documents, not framework documentation. The user asked for
three fixes: update the README, add an automatic check that CI runs, and add a workflow rule.

## Impact analysis

| Area | Impact |
|---|---|
| Requirements (REQ IDs) | Adds REQ-011 (README covers all workflows, security scanning and the changelog), REQ-012 (automatic README/prompt drift check) and REQ-013 (docs update in the definition of done). REQ-001 to REQ-010 are unchanged. |
| Design / ADRs | No component or ADR change. The check is a unit test in the existing `sdlc/tools` unittest suite that `.github/workflows/sdlc-governance.yml` already runs. The workflow rule changes guidance text in `implement.md` and `review.md`. |
| Tasks | Adds three tasks, one per new requirement. Done R1.0 tasks are unaffected. |
| Tests | Adds `sdlc/tools/test_docs.py`. The full suite (95 tests at R1.0) must still pass. |
| Deployed environments | None. R1.0 has not been released or deployed. |
| Effort / schedule / risk | Small: about 4 files. The risk is that the drift check is too strict or too loose. It checks only that each prompt command appears in the README command table. |

## Options

| Option | Pros | Cons |
|---|---|---|
| Fix the README only | Fastest | The guide can drift again without anyone noticing |
| Fix the README, add a CI drift check and add a workflow rule | Catches missing commands automatically, and makes docs part of "done" | Slightly more work; the workflow rule still relies on review for prose accuracy |
| Defer to after R1.0 | No change to the R1.0 candidate | R1.0 ships with a guide that hides its main feature |

## Decision (by whom, when)

The user chose option 2 on 2026-12-03 and asked for it now: fix the README, add an automatic
check that CI runs, and add a workflow rule to update the README and changelog when a task adds
or changes a user-facing feature. This approves the requirements change only. G1 and G3 must be
approved again before implementation, and R1.0 needs a new test and review pass before release.
