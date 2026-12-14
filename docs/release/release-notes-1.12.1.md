# Release notes - v1.12.1

Requirement baseline: BL-013 is the current approved baseline; the deployment request must
record and confirm the linked baseline.

## Highlights

Correct GitHub Epic and Feature delivery status when tracker assignments or requirement links
do not match GitHub's single-parent issue hierarchy.

## New features

No new feature is introduced.

## Changes

- Epic status and task listings use all tracker tasks assigned to the milestone.
- Active Feature status and task listings use all tracker tasks linked to the requirement,
  including secondary links.
- The GitHub one-parent issue hierarchy remains unchanged. The same derived status is used in
  the parent issue body, Project Status, and close/reopen behavior.

## Fixes

- Fix BUG-010: completed milestones and requirements no longer remain `Todo` solely because
  their tasks appear under a different GitHub parent (REQ-017).

## Known issues

- The CR-020 GitHub Project synchronization is pending. The current dry run proposes 1 issue
  creation, 94 issue updates, 25 closes, 0 reopens, 1 hierarchy link, 1 Project item addition,
  and 28 field settings (176 unchanged); no live sync has been applied.
- Hosted governance CI passed for candidate commit `5f6bc920e56c7d3b99ad09b451db952919cda24f`
  in run [49328297416](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49328297416).
- No live GitHub write or deployment is authorized by these notes.

## Upgrade / migration notes

No data migration or new runtime dependency is required. The next authorized issue sync will
reconcile parent statuses from tracker assignments while preserving GitHub's existing hierarchy.
