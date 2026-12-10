# Release notes - v1.7.0 (2026-12-10)

Status: Candidate; deployment approval and publication pending
Requirement baseline: BL-006 is expected; verify the baseline captured on the deployment record

## Highlights

- Safely adopt existing product repositories without moving, reformatting or deleting product
  source files.
- Ground current-state discovery and product instructions in repository evidence, with owner
  review and explicit open questions for unknowns.
- Support configurable documentation and requirements paths, dry-run collision reporting and
  optional GitHub workflow installation.

## New features (REQ IDs)

- **REQ-046:** Add brownfield initialization and an adoption workflow that records the existing
  repository commit in the approved G1 baseline while preserving existing product files.
- **REQ-047:** Generate an evidence-cited current-state report and draft product instructions;
  treat commands as proposed until successfully run and record unobserved facts as open questions.
- **REQ-048:** Safely merge framework instructions using managed markers, configure docs and
  requirements roots, report installer changes in dry-run mode, and optionally exclude GitHub
  workflows.

## Changes

- Add the `adopt` workflow, current-state template, synthetic Stockroom walkthrough and brownfield
  adoption-to-release regression test.
- Update installer, tracker, instructions and user documentation for safe brownfield adoption.
- Preserve the existing G1–G4 and per-environment deployment approval model.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Known issues

- CR-013 is Phase 1 only. Gradual requirements, change-sized gates, existing-test integration,
  configurable verification commands, code impact analysis and non-GitHub backlog/CI integration
  remain future change requests.
- `validate` continues to report legacy baseline-link warnings for D-001 and D-002.
- Hosted governance CI passed in run
  [48490520631](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48490520631)
  on implementation commit `71a9445`. The final v1.7.0 candidate must be checked on its exact
  reviewed commit before the deployment request.
- This is a GitHub Release only; no runtime service deployment is included. A separate deployment
  approval is required, and publication requires explicit owner confirmation after draft review.

## Upgrade / migration notes

- The adoption flow is additive and preserves existing product source and test files.
- Existing greenfield projects keep their current defaults and behavior.
- GitHub-specific files and synchronization remain optional for non-GitHub repositories.
- These candidate notes do not authorize tag creation, draft creation or publication.
