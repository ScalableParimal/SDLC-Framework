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

- The GitHub Project dry-run reports 12 creates, 12 closes, and 9 links; live synchronization
  remains pending owner review and authorization.
- Hosted governance CI passed on implementation commit
  `c863bda1f46287d606347325492f7679119934b1`. The final release-candidate commit still needs
  hosted verification before release actions.
- No fresh G4 or deployment approval has been recorded. No tag or release has been created.

## Upgrade / migration notes

No tracker migration or new runtime dependency is required. Existing receipts without release
metadata remain readable and report the installed release as unknown.
