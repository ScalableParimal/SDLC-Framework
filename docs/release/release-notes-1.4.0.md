# Release notes - v1.4.0 (2026-12-08)

Status: Candidate; fresh G4 review pending; deployment request and approval pending; unpublished
Requirement baseline: BL-003 is the latest approved baseline; verify the baseline captured on the
deployment record

## Highlights

- Makes GitHub Project synchronization a required, confirmed checkpoint in SDLC workflows.
- Reports the configured Project and identifies unmapped tracker items locally.

## New features (REQ IDs)

- **REQ-038:** Require a read-only sync preview after tracker changes, obtain explicit user
  confirmation before GitHub writes, and report pending sync work. Before release readiness or a
  deployment request, list non-zero sync changes as outstanding. `status` shows the saved Project
  target, while offline `validate` warns about unmapped milestones, active requirements, and tasks
  when sync is in use.

## Changes

- Issue numbers are persisted for milestones, active requirements, and tasks when a real sync
  creates or matches their GitHub issues. Dry runs remain read-only.
- The tracker remains authoritative; synchronization is one-way from the tracker to GitHub.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Known issues

- `validate` continues to report legacy baseline-link warnings for D-001 and D-002.
- Hosted governance CI run
  [47992826081](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/47992826081)
  passed on review-package commit `9f1eb420cacfec73aa5c39899208a640b141b943`. If release
  artifacts change, rerun CI on the final reviewed commit before requesting G4.
- This is a GitHub Release only; it includes no runtime service deployment. Publication requires
  a separate explicit confirmation after the approved draft is reviewed.

## Upgrade / migration notes

- No runtime service or database migration is included.
- Preserve `.sdlc/` state and review the working-tree diff before upgrading an existing project.
- Configure the GitHub Project target when applicable. Run `issues sync --dry-run` and review the
  full preview before explicitly authorizing any write.
- This candidate is unpublished. These notes do not authorize a deployment, tag, draft creation,
  or publication.
