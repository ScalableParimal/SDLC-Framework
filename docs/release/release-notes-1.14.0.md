# Release notes - v1.14.0 (candidate, 2026-12-16)

Requirement baseline: BL-015.

> **Candidate notes; not a published release.** See the
> [readiness review](../review/review-1.14.0.md). Gate and deployment approval status is
> maintained in the SDLC tracker. Publication requires separate explicit owner authorization.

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

## Verification

- Framework suite: 301 passed, 0 failed, 0 skipped on the local candidate worktree.
- Documentation tests: 17 passed.
- `python sdlc/tools/sdlc.py validate`: exit 0; legacy baseline-link warnings remain for D-001
  and D-002.
- Hosted governance [run 49755634153](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49755634153)
  passed on the existing tag target `69adeeb925b962e2e20e4b22784658e6e80baa6e`. This predates
  the corrected release evidence; see the subsequent candidate run below. Verify governance
  again if the final tag target differs.
- After the evidence correction, hosted governance [run 49758939277](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49758939277)
  passed on commit `98e260dd1c65008fa927630c1dfd649a7b623c41`. Re-run on the final tag target
  if it differs.
- The evidence-update candidate passed hosted governance [run 49759599739](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49759599739)
  on commit `52384464b918ace0847026d5c75ee6b5f0d555a1`. The final candidate SHA and its
  verification will be recorded with the fresh G4 request.
- GitHub Issues sync dry run: 0 creates, updates, closes, reopens, or links; 294 unchanged.

## Upgrade / migration notes

No runtime dependency or tracker migration is required. Existing projects treat absent
documentation configuration as disabled. Before enabling tracking in an existing project, give
each non-cancelled feature, change, and bug task a documentation outcome, including completed
tasks.
