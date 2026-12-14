# Deployment plan - v1.12.1 to github-release

Status: D-013 succeeded; v1.12.1 is published and verified.
Deployment ID: D-013 | Window: No service downtime; no maintenance window required
Owner: ScalableParimal, Owner

Requirements: REQ-017 | Current approved baseline: BL-013; verify the baseline recorded by the
deployment request before execution.

## Prerequisites

- The owner confirmed `github-release`, v1.12.1, the annotated-tag/GitHub-Release-draft
  method, release owner `ScalableParimal, Owner`, and no required maintenance window.
- CR-020 G4 was approved at `2026-12-14T16:04:19+00:00`; verify with
  `python -X utf8 sdlc\tools\sdlc.py gate check G4`.
- Hosted governance CI run [49331313477](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49331313477)
  passed on exact release candidate commit `2814044a9eeecf692a14ae7e48b7cf82d43ed736`,
  including the approved G4, release phase, and D-013 request. The earlier code-only run
  [49328297416](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49328297416)
  passed on `5f6bc920e56c7d3b99ad09b451db952919cda24f`. Create a tag or GitHub Release draft
  only from the latest approved, CI-tested commit.
- Before applying the consolidated sync, the preview proposed 1 issue creation, 94 updates,
  25 closes, 0 reopens, 1 hierarchy link, 1 Project item addition, and 28 field settings
  (176 unchanged). The owner explicitly authorized applying that preview.
- The first live attempt partially applied changes and stopped because GitHub did not return
  node IDs for T-165 and REQ-017. A retry after issue #271 was queryable completed the parent
  link and remaining Project fields. The final dry run is clean: 0 created, updated, closed,
  reopened, linked, unlinked, Project items added, or fields set; 271 unchanged.
- Read-only verification confirms issue #271 is closed under #20, and its Project item has
  Status=Done, Tracker Type=bug, Priority=must, and Requirement=REQ-017. The release notes
  described sync as pending at publication; reconciliation completed afterward.
- D-013 is succeeded for v1.12.1 to `github-release`; `deploy list` records baseline BL-013,
  `deploy check D-013` exited 0 before execution, and the verified release outcome was recorded.
- Confirm `gh` authentication and repository permissions at execution time. Do not copy
  credentials into the plan or chat.
- No service runtime, database migration, feature flag, or application endpoint is involved.
- Rollback expectation: do not publish if prerequisites fail; if published, stop and wait.
  Do not delete or retarget the release or tag without separate explicit authorization.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Verify G4 with `python -X utf8 sdlc\tools\sdlc.py gate check G4` and review the pre-sync dry-run. | G4 exited 0; the owner reviewed and authorized the proposed Project changes. | Completed |
| 2 | Request deployment with `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.12.1 --plan docs/release/deployment-plan-1.12.1.md`; verify with `python -X utf8 sdlc\tools\sdlc.py deploy list`. | D-013 is requested for `github-release` and records baseline BL-013. | Completed |
| 3 | Commit and publish the reviewed release candidate, then run `.github/workflows/sdlc-governance.yml` via `workflow_dispatch` on its exact branch and SHA. | Completed: run 49331313477 succeeded on `2814044a9eeecf692a14ae7e48b7cf82d43ed736`. | Operator |
| 4 | Obtain human deployment approval and verify with `python -X utf8 sdlc\tools\sdlc.py deploy check D-013`. | Exit 0 before tag or draft creation. | Completed |
| 5 | Create an annotated `v1.12.1` tag on the approved, CI-tested commit; verify the remote tag target. | `git ls-remote --tags` confirmed the annotated tag peels to `2814044a9eeecf692a14ae7e48b7cf82d43ed736`. | Completed |
| 6 | Create a GitHub Release draft from `docs/release/release-notes-1.12.1.md`; verify draft metadata and tag. | [Draft](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/untagged-06548281b61539f46f4e) verified with `isDraft=true`, the expected tag, and matching notes. | Completed |
| 7 | Publish only after a separate explicit owner authorization; verify the release URL and tag target. | Completed after explicit owner authorization. Release is published from the approved, tested commit. | Operator |

Steps 1–7 are complete. `deploy list` records D-013 as succeeded, and the post-deployment
Project sync is reconciled.

## Smoke tests and health checks

Verified `gh release view v1.12.1 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url,body`:
`tagName=v1.12.1`, `isDraft=false`, target `release/R1.0-candidate`, URL
https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.12.1, and body matches
`docs/release/release-notes-1.12.1.md`. `git ls-remote --tags origin` confirmed the annotated
tag peels to CI-tested commit `2814044a9eeecf692a14ae7e48b7cf82d43ed736`. There is no runtime
service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify the release metadata and hosted governance CI
result. Stop if the tag, candidate SHA, CI run, or notes do not match.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, hosted CI, tag, or draft metadata is missing or mismatched | Stop; do not create or publish the release. Report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further release actions. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. No runtime rollback applies; a corrected patch may be proposed through change control. |

## Communication

Published release: https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.12.1.
No wider announcement is authorized; confirm the audience and message before making one.
