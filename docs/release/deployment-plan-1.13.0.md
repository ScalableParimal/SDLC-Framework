# Deployment plan - v1.13.0 to github-release

Status: Draft; no deployment request or approval exists.
Deployment ID: Not assigned | Window: None required for a GitHub Release | Owner: To be confirmed

Requirements: REQ-068 | Intended baseline: BL-014; confirm the baseline recorded by the
deployment request before execution.

## Prerequisites

- Prepare and review this plan, the [release notes](release-notes-1.13.0.md), and the
  [release-readiness report](../review/review-1.13.0.md).
- Obtain a fresh human G4 decision covering CR-021 / BL-014. The existing G4 approval predates
  CR-021 and is not sufficient.
- Commit and publish the reviewed candidate only after explicit authorization. Run hosted
  governance CI on that exact candidate commit and stop on failure.
- GitHub Project synchronization was completed after the owner reviewed and authorized the
  preview. The initial sync created and closed 12 issues, added 9 hierarchy links, added 4
  Project items, and set 54 Project fields. A separately authorized follow-up updated 7 task
  issues. The final dry-run reports 0 creates, updates, closes, reopens, or links; 283 items
  are unchanged.
- Confirm the deployment request records BL-014. Verify `gh` authentication and repository
  permissions at execution time; do not copy credentials into the plan or chat.
- No runtime service, database migration, feature flag, application endpoint, or maintenance
  window is expected for a GitHub Release.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the release-readiness report and obtain a fresh human G4 decision for CR-021 / BL-014. | The tracker records a current G4 approval; the older approval is not reused. | Owner |
| 2 | Run `python -X utf8 sdlc\tools\sdlc.py issues sync --dry-run`; after owner authorization, apply the reviewed sync and verify with a fresh dry-run. | Completed: both previews were reviewed; approved syncs applied; final dry-run reports 0 changes and 283 unchanged. | Operator / Owner |
| 3 | After fresh G4, request with `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.13.0 --plan docs/release/deployment-plan-1.13.0.md`; verify with `deploy list`. | A deployment record exists and records the intended approved baseline. | Operator |
| 4 | Obtain human deployment approval and verify `python -X utf8 sdlc\tools\sdlc.py deploy check D-00x` exits 0. | The deployment is authorized; stop if the check fails. | Owner / Operator |
| 5 | Verify hosted governance CI passed on the exact approved candidate commit. Create an annotated `v1.13.0` tag on that commit and create a GitHub Release draft from `docs/release/release-notes-1.13.0.md`. | Tag target and draft metadata match the approved, CI-tested commit and notes. | Operator |
| 6 | Publish the GitHub Release only after separate explicit owner authorization; verify the release URL and tag target. | The release is published from the approved, tested commit. | Operator |

No deployment request, approval, tag, or release has been created by this plan.

## Smoke tests and health checks

For a draft, verify the `tagName`, draft state, target commit, URL, and body with
`gh release view v1.13.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url,body`.
Verify the annotated tag peels to the same candidate commit. There is no runtime service or
health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify the release metadata and hosted governance CI
result. Stop if the tag, candidate SHA, CI run, draft, or notes do not match.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, hosted CI, tag, or draft metadata is missing or mismatched | Stop; do not create or publish the release. Report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further release actions. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. A corrected patch may be proposed through change control. No runtime rollback applies. |

## Communication

No wider announcement is authorized. Confirm the audience and message with the owner before
making any announcement.
