# Release notes - v1.3.0 (2026-12-07)

Status: Published 2026-12-07
Requirement baseline at release: BL-002 (recorded on D-003)

## Highlights

- Adds release-to-baseline traceability and generated requirement history for the Agentic SDLC
  Framework.
- Adds risk-based verification tiers and isolated synthetic sample projects for targeted
  workflow walkthroughs.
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
- **REQ-036:** Define T1/T2/T3 verification tiers and warn when new change requests omit a tier.
- **REQ-037:** Generate phase-specific synthetic sample projects with destination safeguards and
  explicit synthetic approval labelling.

## Changes

- Approved SRS editions, history reports, and baseline comparisons are generated from tracker
  state and verified snapshots.
- Imported historical approvals remain explicitly distinguished from tracker decisions.
- Requirements without an area remain valid and appear under "General" in generated documents.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Known issues

- Hosted governance CI run 47793381588 succeeded on the published tag commit
  `865dca7dbe9cc803b91b5dd499b50eb3828b5fd8`. CR-007 and CR-008 T2 walkthrough evidence is
  recorded in the test report.
- CR-008's T2 targeted walkthrough and focused local tests are recorded in the test report.
  Evidence is selected by the approved tier; a full walkthrough is not a blanket prerequisite.
- Published at https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.3.0. This was a
  GitHub Release only; no runtime service deployment was included.

## Upgrade / migration notes

- No runtime service or database migration is included.
- Existing deployments D-001 and D-002 remain unlinked to a requirement baseline; no historical
  baseline is inferred.
- New deployment requests capture the current approved baseline in the tracker. Verify the
  baseline recorded for the specific deployment before publication.
