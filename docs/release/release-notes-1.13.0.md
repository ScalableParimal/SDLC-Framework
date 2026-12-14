# Release notes - v1.13.0 (2026-12-14)

Requirement baseline: BL-014. Deployment D-014 records this baseline.

## Highlights

Safe, reviewable upgrades let product repositories adopt framework improvements while
preserving locally changed or ambiguously owned content.

## New features (REQ-068)

- Preview existing-install upgrades without writes and bind apply to the reviewed plan hash.
- Record a readable framework release in new receipt entries while retaining existing
  SHA-256 ownership fingerprints; legacy receipts remain readable.
- Select exact conflicting paths for replacement. Optional pruning removes only unchanged,
  receipt-verified obsolete framework files and preserves product text outside managed sections.
- Apply files and receipt updates atomically per file, report partial progress, and separately
  report trusted offline validation without running product verification commands.

## Changes

Follow the [reviewed upgrade workflow](https://github.com/ScalableParimal/SDLC-Framework/blob/v1.13.0/README.md#upgrade-an-installed-framework).
Replace blanket `--force` with a reviewed `--replace` selection for each conflicting path
you want to update.

## Fixes (BUG IDs)

No separate BUG IDs are included.

## Known issues

- Product-specific verification and native Linux/macOS walkthroughs were not run; see the
  [test report](https://github.com/ScalableParimal/SDLC-Framework/blob/v1.13.0/docs/test/test-report-CR-021.md)
  for the T2 scope and evidence.

## Verification

- Framework regression suite: 295 passed; documentation tests: 17 passed.
- Hosted governance CI passed on the release commit
  `2faef42018682c68913e9dad15ffda3e38dd8ed7` in run
  [49367435286](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49367435286).
- GitHub Project sync completed with owner authorization. The final dry-run reported 0 creates,
  updates, closes, reopens, or links; 283 items were unchanged.

## Upgrade / migration notes

No tracker migration or new runtime dependency is required. Existing receipts without release
metadata remain readable and report the installed release as unknown.
