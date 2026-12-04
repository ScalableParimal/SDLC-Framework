# Release notes - v1.2.0 (2026-12-04)

Status: Candidate; not released

## Highlights

- Adds a governed requirements lifecycle, from incomplete discussion notes through a reviewed
  SRS, formal approval, proposal generation, and controlled post-approval changes.
- Extends the existing tracker and workflows; no new agent or external requirements service is
  introduced.

## New features (REQ IDs)

- **REQ-019:** Analyze incomplete notes against a completeness checklist, record cited gaps and
  clarification questions, and generate an IEEE 29148-aligned SRS.
- **REQ-020:** Store optional requirement rationale and verification methods, and warn about
  vague wording.
- **REQ-021:** Generate a proposal after G1 and check its requirement references and coverage.
- **REQ-022:** Enforce G1 before planning entries and work transitions.
- **REQ-023:** Bind gate requests to reviewed artifact hashes and retain versioned, verifiable G1
  baseline snapshots.
- **REQ-024:** Register change requests, preview impacts, require human approval before edits,
  and pause affected work until re-baselining.
- **REQ-025:** Retain field-level requirement revision history linked to change requests.
- **REQ-026:** Document the requirements lifecycle and preserve compatibility with existing
  projects.
- **REQ-028:** Record the named human approver and decision time without modifying approved
  artifacts.

## Changes

- The existing Python tracker remains the source of truth for gates, requirement state, change
  requests, audit history, and baselines.
- Requirement proposals and quality checks are advisory where stakeholder judgment is needed;
  estimates and business inputs are not invented.
- Existing approvals without artifact hashes remain readable and are reported as legacy
  warnings.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Known issues

- Hosted governance CI and a live stakeholder intake/proposal walkthrough are not yet verified.
  Complete both before tagging or publishing this candidate.
- Automated and local checks do not replace stakeholder review or authorize release publication.
- The current local candidate is uncommitted; these notes do not indicate that a release exists.

## Upgrade / migration notes

- Before upgrading an existing project, preserve its `.sdlc/` state and review the working-tree
  diff. Run `python sdlc/tools/sdlc.py status` and `python sdlc/tools/sdlc.py validate` after
  updating.
- Existing v1.1.0 tracker state is intended to remain readable. Legacy approvals without hashes
  remain valid with warnings; they are not retroactively bound to artifact content.
- Post-G1 requirement edits now require an approved change request and a subsequent G1
  re-baseline. Review the change-management workflow before editing an approved SRS.
- This candidate has not been published. No publication or runtime deployment is authorized by
  these notes.
