# CR-004: GitHub project management sync (Epic → Feature → Task)

Requested by: User · Date: 2026-12-04 · Urgency: Medium · Status: Approved (G1–G3, 2026-12-04)

## Description and rationale

A project manager wants to track progress on GitHub (issues and a GitHub Project board) without
reading the repository's tracker files, evidence or traceability matrix.

Today `issues sync` (R1.0) creates one issue per task with the labels `sdlc` and `sdlc:<type>`.
It does not:

- create Epic or Feature issues, or link work as GitHub sub-issues
- apply standard `type:` and `priority:` labels
- create or assign GitHub milestones
- add issues to a GitHub Project board or set board fields such as Status
- record milestones in the tracker (they exist only in `docs/plan/delivery-plan.md`)

It has also only been tested with a simulated `gh` and a read-only dry run.

## Constraints found during analysis

- `ScalableParimal` is a personal account. GitHub's native issue types (Epic, Feature, Task, Bug)
  are only available to organizations, so the hierarchy uses `type:` labels plus sub-issues.
  Native issue types can be added later for organization-owned repos.
- The current `gh` token has the `repo` scope but not `project`. Project board sync needs a
  one-time `gh auth refresh -s project` by the user.
- GitHub allows one parent per sub-issue, so a task with several requirements is linked under its
  first requirement's Feature and lists the others in its body.

## Impact analysis

| Area | Impact |
|---|---|
| Requirements (REQ IDs) | Adds REQ-014 (milestones in the tracker), REQ-015 (Epic/Feature/Task hierarchy), REQ-016 (type and priority labels, GitHub milestones), REQ-017 (Project board sync) and REQ-018 (safe one-way sync, migration of R1.0 issues, docs). REQ-001 to REQ-013 are unchanged. |
| Design / ADRs | Changes the tracker data model (a `milestones` collection and a task `milestone` field) and the issues sync component. Needs an ADR on the hierarchy mapping and source of truth, and a G2 re-approval. |
| Tasks | Adds new change tasks after G2. Done R1.0 tasks are unaffected; their existing issues (none created on a real repo yet) must migrate without duplicates. |
| Tests | Extends the simulated-`gh` tests for issues sync. The full suite (97 tests at R1.0) must still pass. |
| Deployed environments | None. R1.0 is approved for release but not merged, tagged or deployed. |
| Effort / schedule / risk | Medium: mostly `sdlc/tools/sdlc.py`, its tests, README and three workflows. Risks: GitHub API behaviour that a simulated `gh` cannot prove, rate limits on large backlogs, and Project field option IDs. Mitigated by dry run, idempotent re-runs and one approved live run on a test repo. |

## Options

| Option | Pros | Cons |
|---|---|---|
| Better labels only (flat) | Smallest change | No Epic view or board; PM still has to read the tracker |
| Epic = milestone, Feature = requirement, Task = task, with labels, milestones and a Project board | Standard PM view on GitHub; progress roll-up through sub-issues and board fields | Medium effort; needs the `project` scope and a G2 re-approval |
| Two-way sync from the board | PM can move cards to change status | Bypasses evidence rules for "done"; conflict handling; rejected for now |

## Decision (by whom, when)

The user chose on 2026-12-04:

1. Hierarchy: Epic = delivery milestone, Feature = requirement, Task = tracker task.
2. Create and sync a GitHub Project board.
3. The tracker stays the source of truth; sync is one-way (tracker → GitHub).
4. Write the CR now and run it through G1, G2 and G3 before implementation.

G1, G2 and G3 were approved again on 2026-12-04. The project-selection design was also confirmed:
accept `--project OWNER/NUMBER` and support saving an optional default through the tracker CLI.
Implementation proceeds one task at a time. Any write to a real GitHub repo or project needs a
dry run shown first and the user's explicit OK.
