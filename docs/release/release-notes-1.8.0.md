# Release notes - v1.8.0 (2026-12-10)

Status: Candidate; fresh G4 and deployment approval pending
Requirement baseline: BL-007

## Highlights

- Right-size brownfield change and fix workflows using affected requirements, design, impact
  and risk rather than diff size.
- Preserve unaffected approvals while reopening affected gates in G1-to-G2-to-G3 order.
- Update only changed requirements and capture a fresh, immutable G1 baseline when approved.
- Map existing product tests and configure platform-specific verification commands with
  explicit owner authorization and bounded execution.

## New features (REQ IDs)

- **REQ-049:** Assess change impact and recommend gate reuse without changing approvals;
  preserve separate human G4 and deployment decisions.
- **REQ-050:** Evolve brownfield requirements incrementally with CR-linked revision history
  and a fresh G1 snapshot.
- **REQ-051:** Map existing product test suites and results to requirements and tasks, retaining
  honest status for failed, skipped, unsupported and unrun tests.
- **REQ-052:** Validate named, platform-specific build, test and lint command entries; execute
  only after explicit authorization and record redacted results.

## Changes

- Add read-only `cr impact` reporting and evidence-based recommendations for affected gates.
- Require the revised SRS for incremental brownfield G1 requests.
- Add the CLI-managed verification registry and shell-free runner with timeouts and
  configuration-bound authorization.
- Update change, fix, test and review workflows, templates, instructions and user documentation.
- Add CR-014 regressions and a synthetic change-to-release T3 walkthrough.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Verification and known issues

- Local framework suite: 216 tests passed; documentation suite: 14 passed; synthetic T3
  walkthrough: 1 passed.
- Hosted governance CI [run 48539098810](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48539098810)
  passed on implementation commit `16ab10df87bcb00a4d2b54cf363a32537bf497a4`.
- `validate` exits 0 with the existing D-001/D-002 legacy baseline-link warnings.
- No Linux/macOS or real external product command was run for this candidate.
- This is a GitHub Release only; no runtime service deployment is included.

## Upgrade / migration notes

- Existing greenfield projects retain current behavior.
- Brownfield change workflows and configured verification are additive; product test files are
  not relocated.
- This candidate does not authorize a G4 decision, deployment request, tag creation or
  publication. Publication requires a separate explicit owner confirmation.
