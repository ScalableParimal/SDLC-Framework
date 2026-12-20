# Release notes - v1.16.0 (candidate, 2026-12-17)

Requirement baseline: BL-018.

> **Candidate notes; not a published release.** Gate and deployment approval status is
> maintained in the SDLC tracker. Publication requires separate explicit owner authorization.

## Highlights

Approved changes that leave requirement wording, scope, priority, and acceptance behavior
unchanged can now be explicitly classified as requirement-neutral and included in a human-reviewed
G1 baseline without inventing requirement revisions.

## New features (REQ-057, REQ-062)

- Add a human-confirmed `cr classify` route for approved requirement-neutral change requests.
- Bind classification details to audit history and G1 baseline snapshots.
- Validate the classification across the live CR, its audit evidence, and its approved baseline.
- Report the classification and baseline association in CR and requirements reports.
- Keep unclassified legacy CRs pending; do not infer neutrality or migrate existing tracker state.

## Changes (REQ-057, REQ-062, REQ-070)

The change workflow, README, architecture, user guide, developer guide, and operations guide
document classification, G1 closeout, task holds, and separate release/deployment approvals.
Change-request examples identify their IDs as placeholders for active tracker records.
Classification and G1 do not alter release notes, tags, assets, deployment outcomes, or
supersession links.

## Fixes (BUG IDs)

No separate BUG IDs are included.

## Known issues

- Validation still warns that legacy deployments D-001 and D-002 have no linked requirement
  baselines. It exits successfully.
- GitHub governance reports Node.js 20 deprecation warnings for the current checkout and
  setup-python actions.

## Upgrade / migration notes

No tracker migration or runtime dependency is required. Existing baseline manifests and CR
records remain readable without migration.
