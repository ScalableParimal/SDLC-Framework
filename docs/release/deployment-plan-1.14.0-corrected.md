# Deployment plan - corrected v1.14.0 to github-release

Status: D-016 succeeded; GitHub Release v1.14.0 was published on 2026-12-16.
Deployment ID: D-016 | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-069 | Baseline: BL-015 (verify the baseline recorded by the deployment request)

## Prerequisites

- Fresh G4 for the corrected release evidence was approved by Parimal Shere on 2026-12-16.
  `python sdlc\tools\sdlc.py gate check G4` must exit 0 before requesting deployment.
- D-015 remains approved for the original candidate but was not executed. This plan is for a
  separate deployment request covering the corrected candidate.
- The approved scope is the framework documentation lifecycle and four draft example guides.
  It is not a client handover, licence grant, or support commitment. `[Input needed]` fields remain.
- After separate owner authorization, the annotated `v1.14.0` tag was retargeted to
  `09a7d3f9d3a7c063a5628e96b5d0e4eccc66eccd`, and the GitHub Release was published at
  https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.14.0.
- Hosted governance passed on `bc2d77ec68266c842b86cb641dc24979d9b730ce` in run
  [49760865167](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49760865167).
  Final candidate `09a7d3f9d3a7c063a5628e96b5d0e4eccc66eccd` passed run
  [49768143900](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49768143900).
- Before `deploy request`, run `python sdlc\tools\sdlc.py issues sync --dry-run` and review the
  full preview. Do not run live sync without explicit owner confirmation. The owner requested
  batching issue sync until the end; if the preview has changes, record sync as pending and
  continue without applying it.
- The operator must be authenticated with `gh` and have permission to create repository tags
  and releases. Do not put credentials in this plan or chat.
- No runtime service, database migration, feature flag, endpoint, or maintenance window is
  expected for a GitHub Release.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Completed: `python sdlc\tools\sdlc.py issues sync --dry-run`. | Preview reported zero creates, updates, closes, reopens, or links; 294 unchanged. No live sync was run. | Operator |
| 2 | Completed: `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.14.0 --plan docs/release/deployment-plan-1.14.0-corrected.md`; verified with `deploy list`. | D-016 was requested with baseline BL-015 and this plan. | Operator |
| 3 | Completed: Parimal Shere approved D-016; `python sdlc\tools\sdlc.py deploy check D-016` exited 0. | Human deployment approval was recorded. | Owner |
| 4 | Completed: committed and pushed the approved deployment state and plan. Hosted governance run [49768143900](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49768143900) succeeded on `09a7d3f9d3a7c063a5628e96b5d0e4eccc66eccd`. | Exact candidate SHA passed the hosted workflow. | Operator |
| 5 | Completed: the owner explicitly authorized retargeting the existing tag from `69adeeb925b962e2e20e4b22784658e6e80baa6e` to `09a7d3f9d3a7c063a5628e96b5d0e4eccc66eccd`. | Tag update was authorized before execution. | Owner |
| 6 | Completed: updated the annotated `v1.14.0` tag and GitHub Release target to the CI-verified SHA; verified the tag peel and notes. | Tag and release target matched; draft remained unpublished until step 7. | Operator |
| 7 | Completed after separate owner authorization. `gh release view` verified `tagName=v1.14.0`, `isDraft=false`, target `09a7d3f9d3a7c063a5628e96b5d0e4eccc66eccd`, and notes matching the reviewed file. | GitHub Release v1.14.0 is published. | Operator |
| 8 | Completed: `python sdlc\tools\sdlc.py deploy record D-016 --result succeeded --evidence "GitHub Release published at https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.14.0; v1.14.0 tag peels to 09a7d3f9d3a7c063a5628e96b5d0e4eccc66eccd; hosted governance run 49768143900 succeeded on that SHA."` | D-016 is recorded as succeeded with its verified target. | Operator |

## Smoke tests and health checks

- Before any tag or draft target update, verify the hosted governance run and exact candidate SHA.
- Verify the annotated tag peel and GitHub Release draft metadata after the authorized target update.
- After publication, verify tag name, published state, target commit, URL, and body with the
  `gh release view` command above.
- There is no runtime service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata and the hosted governance
run. Stop if the tag, target SHA, CI run, approval, or notes do not match.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, or draft metadata is missing or mismatched | Stop; do not change the tag or publish. Report the mismatch and wait for owner direction. |
| The tag or published release target/content is incorrect | Stop further actions. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a corrected release through change control. No runtime rollback applies. |

## Communication

No wider announcement is authorized. Confirm the audience and message with the owner before
making any announcement.
