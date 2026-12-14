# Release notes - v1.13.0 (Candidate, not released)

Requirement baseline: BL-014. The deployment request must record and confirm this baseline.
These candidate notes do not establish release readiness or deployment approval.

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

Follow the [reviewed upgrade workflow](../../README.md#upgrade-an-installed-framework).
Replace blanket `--force` with a reviewed `--replace` selection for each conflicting path
you want to update.

## Fixes (BUG IDs)

No separate BUG IDs are included.

## Known issues

- GitHub Project synchronization completed after explicit owner authorization. The final
  dry-run reports 0 creates, updates, closes, reopens, or links; 283 items are unchanged.
- Hosted governance CI passed on candidate commit
  `9d43d409b7486d01e2b9a85a5dbb048b7f4c26e0` in run
  [49363067852](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49363067852).
- G4 is approved for CR-021 / BL-014, and deployment D-014 is approved. Final tag-target
  verification is pending. No tag or release has been created.

## Upgrade / migration notes

No tracker migration or new runtime dependency is required. Existing receipts without release
metadata remain readable and report the installed release as unknown.
