# Release notes - v1.15.0

Requirement baseline: BL-016.

## Highlights

Operators can explicitly retire a deployment approval that was never used after a later
deployment for the same version and environment succeeds.

## New features (REQ-070)

- Add human-confirmed `deploy supersede` for an unused approved deployment.
- Require the named decision maker, a non-blank reason, and typed confirmation.
- Verify the later replacement request, matching version and environment, successful result,
  and deployment audit history before changing tracker state.
- Preserve the original approval and baseline, report the replacement, reject superseded
  approvals at execution checks, and validate the decision against the audit log.
- Clarify that supersession is tracker-only; it does not deploy or alter a release, tag, or
  environment.

## Changes

The user guide, developer guide, operations guide, and client handover index now document the
CR-023 behavior. The guides remain drafts and are not client-approved handover documents.

## Fixes (BUG IDs)

No separate BUG IDs are included.

## Known issues

- Validation still warns that legacy deployments D-001 and D-002 have no linked requirement
  baselines. It exits successfully.
- GitHub governance reports Node.js 20 deprecation warnings for the current checkout and
  setup-python actions.
- Product guides still contain `[Input needed]` owner and operations facts; completing them is
  outside this release's scope.

## Upgrade / migration notes

No tracker migration or runtime dependency is required. Existing deployment records need no
schema migration.
