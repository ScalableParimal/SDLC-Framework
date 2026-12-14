# Deployment plan - v1.13.0 to github-release

Status: D-014 approved by the owner; final tag-target CI and release draft are pending.
Deployment ID: D-014 | Window: None required for a GitHub Release | Owner: To be confirmed

Requirements: REQ-068 | Intended baseline: BL-014; confirm the baseline recorded by the
deployment request before execution.

## Prerequisites

- Prepare and review this plan, the [release notes](release-notes-1.13.0.md), and the
  [release-readiness report](../review/review-1.13.0.md).
- Fresh G4 for CR-021 / BL-014 was approved by ScalableParimal at
  `2026-12-14T18:55:16+00:00`; `gate check G4` exits 0. The earlier G4 approval is not reused.
- Hosted governance run [49363067852](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49363067852)
  passed on candidate source commit `9d43d409b7486d01e2b9a85a5dbb048b7f4c26e0`. Before tagging,
  run hosted governance CI on the final committed tag target and stop on failure.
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
| 1 | Review the release-readiness report and verify with `python -X utf8 sdlc\tools\sdlc.py gate check G4`. | Completed: fresh G4 for CR-021 / BL-014 is approved; the previous G4 is not reused. | Owner |
| 2 | Run `python -X utf8 sdlc\tools\sdlc.py issues sync --dry-run`; after owner authorization, apply the reviewed sync and verify with a fresh dry-run. | Completed: both previews were reviewed; approved syncs applied; final dry-run reports 0 changes and 283 unchanged. | Operator / Owner |
| 3 | Request with `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.13.0 --plan docs/release/deployment-plan-1.13.0.md`; verify with `deploy list`. | Completed: D-014 is requested and records BL-014. | Operator |
| 4 | Obtain human deployment approval and verify `python -X utf8 sdlc\tools\sdlc.py deploy check D-014` exits 0. | Completed: D-014 is approved; recheck before release execution. | Owner / Operator |
| 5 | Run hosted governance CI on the final committed tag target. After it passes, create an annotated `v1.13.0` tag on that commit and create a GitHub Release draft from `docs/release/release-notes-1.13.0.md`. | Tag target and draft metadata match the approved, CI-tested commit and notes. | Operator |
| 6 | Publish the GitHub Release only after separate explicit owner authorization; verify the release URL and tag target. | The release is published from the approved, tested commit. | Operator |

D-014 is approved. No tag or release has been created.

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
