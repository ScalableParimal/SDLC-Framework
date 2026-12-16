# Release notes - v1.14.0 (candidate, 2026-12-16)

Requirement baseline: BL-015. Deployment record: not requested.

> **Candidate notes; not a published release.** Release readiness is currently No-go. Do not
> publish or treat these notes as final until the blockers in
> [review-1.14.0.md](../review/review-1.14.0.md) are resolved and a human approves release.

## Highlights

Projects can opt in to recording product-documentation outcomes for code tasks and use the
framework's user, developer, operations, and client-handover guide templates.

## New features (REQ-069)

- Add human-confirmed `docs enable` and `docs disable` configuration commands. Documentation
  tracking remains off by default.
- Add `docs status` to show the current setting and tasks missing a documentation outcome,
  including completed work during enablement preflight.
- Record one or more updated documentation paths or a reasoned no-update outcome on a task.
- When enabled, require outcomes at code-task review and completion, during validation, and
  before requesting release readiness.
- Add templates and workflow guidance for user, developer, operations, and client-handover
  documentation.

## Changes

The four guides drafted for this repository are:

- [User guide](../business/user-guide.md)
- [Developer guide](../technical/developer-guide.md)
- [Operations guide](../operations/operations-guide.md)
- [Client handover index](../business/client-handover.md)

They are included as draft examples only, not as client-ready documentation. Client handover
is outside this release; `[Input needed]` fields identify facts that are not established.

## Fixes (BUG IDs)

No separate BUG IDs are included.

## Known issues

- The guides still need owner-supplied facts such as document owners, support contacts, official
  platform support, licence terms, and recovery targets before they are suitable for client
  handover.
- This repository has enabled documentation tracking after backfilling 87 task outcomes.
  `docs status` reports no missing outcomes. Other projects are still opted out by default.
- A fresh G4 for CR-022 / BL-015 has not been approved. The existing G4 predates this change.

## Verification

- Framework suite: 301 passed, 0 failed, 0 skipped on the local candidate worktree.
- Documentation tests: 17 passed.
- `python sdlc/tools/sdlc.py validate`: exit 0; legacy baseline-link warnings remain for D-001
  and D-002.
- Hosted governance CI passed on the last committed revision, commit
  `314a47982c48426afb75315cb779638fe87e7b48`, in
  [run 49728588386](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49728588386).
  This run predates the local guide drafts and task-outcome backfill; CI must run on the final
  committed candidate.
- GitHub Issues sync dry run: 0 creates, updates, closes, reopens, or links; 294 unchanged.

## Upgrade / migration notes

No runtime dependency or tracker migration is required. Existing projects treat absent
documentation configuration as disabled. Before enabling tracking in an existing project, give
each non-cancelled feature, change, and bug task a documentation outcome, including completed
tasks.
