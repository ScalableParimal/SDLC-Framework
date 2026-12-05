# Release notes - v1.3.0 (date pending)

Status: Candidate; not released
Requirement baseline: BL-001 is currently latest; confirm the baseline captured in the deployment record

## Highlights

- Adds release-to-baseline traceability and generated requirement history for the Agentic SDLC
  Framework.
- Extends the existing Python tracker and Markdown workflows; no runtime service is introduced.

## New features (REQ IDs)

- **REQ-029:** Record the latest approved requirement baseline on each new deployment request;
  keep legacy deployments explicitly unlinked.
- **REQ-030:** Generate a deterministic requirements history report from tracker records.
- **REQ-031:** Generate standalone approved SRS editions from integrity-verified snapshots.
- **REQ-032:** Keep current approval status out of the working SRS and warn on status wording in
  its header.
- **REQ-033:** Show readable requirement and artifact differences between baselines.
- **REQ-034:** Import older change requests as historical records that do not authorize edits.
- **REQ-035:** Group and filter requirements by optional subject area.

## Changes

- Approved SRS editions, history reports, and baseline comparisons are generated from tracker
  state and verified snapshots.
- Imported historical approvals remain explicitly distinguished from tracker decisions.
- Requirements without an area remain valid and appear under "General" in generated documents.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Known issues

- Hosted governance CI and a live stakeholder walkthrough are required before publication and
  have not yet been completed for this candidate.
- Local automated checks do not replace stakeholder acceptance. This candidate has not been
  published; these notes do not authorize publication or deployment.

## Upgrade / migration notes

- No runtime service or database migration is included.
- Existing deployments D-001 and D-002 remain unlinked to a requirement baseline; no historical
  baseline is inferred.
- New deployment requests capture the current approved baseline in the tracker. Verify the
  baseline recorded for the specific deployment before publication.
