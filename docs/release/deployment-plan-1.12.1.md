# Deployment plan - v1.12.1 to github-release

Status: D-013 requested; human deployment approval is pending. No tag or release draft exists.
Deployment ID: D-013 | Window: No service downtime; no maintenance window required
Owner: ScalableParimal, Owner

Requirements: REQ-017 | Current approved baseline: BL-013; verify the baseline recorded by the
deployment request before execution.

## Prerequisites

- The owner confirmed `github-release`, v1.12.1, the annotated-tag/GitHub-Release-draft
  method, release owner `ScalableParimal, Owner`, and no required maintenance window.
- CR-020 G4 was approved at `2026-12-14T16:04:19+00:00`; verify with
  `python -X utf8 sdlc\tools\sdlc.py gate check G4`.
- Hosted governance CI run [49328297416](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49328297416)
  passed on code commit `5f6bc920e56c7d3b99ad09b451db952919cda24f`. G4 approval and release
  phase tracker changes occurred after that run. Following the v1.12.0 D-012 process, run
  governance CI on the final release candidate commit and verify its exact SHA before creating
  the tag or GitHub Release draft.
- The fresh GitHub Project dry run proposes 1 issue creation, 94 updates, 25 closes,
  0 reopens, 1 hierarchy link, 1 Project item addition, and 28 field settings (176 unchanged).
  The post-request preview has the same counts. It remains unapplied per the owner's request
  to do a consolidated sync; live sync needs separate explicit authorization.
- D-013 is requested for v1.12.1 to `github-release`; `deploy list` records baseline BL-013.
  Human deployment approval and a successful `deploy check D-013` are still required.
- Confirm `gh` authentication and repository permissions at execution time. Do not copy
  credentials into the plan or chat.
- No service runtime, database migration, feature flag, or application endpoint is involved.
- Rollback expectation: do not publish if prerequisites fail; if published, stop and wait.
  Do not delete or retarget the release or tag without separate explicit authorization.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Verify G4 with `python -X utf8 sdlc\tools\sdlc.py gate check G4` and review the current dry-run summary above. | G4 exits 0; the pending sync is understood and remains unapplied without separate authorization. | Completed |
| 2 | Request deployment with `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.12.1 --plan docs/release/deployment-plan-1.12.1.md`; verify with `python -X utf8 sdlc\tools\sdlc.py deploy list`. | D-013 is requested for `github-release` and records baseline BL-013. | Completed |
| 3 | Commit and publish the reviewed release candidate, then run `.github/workflows/sdlc-governance.yml` via `workflow_dispatch` on its exact branch and SHA. | Hosted governance CI succeeds on the final candidate commit; record the run and SHA here before tag creation. | Operator |
| 4 | Obtain human deployment approval and verify with `python -X utf8 sdlc\tools\sdlc.py deploy check D-xxx`. | Exit 0 before any release operation. | Owner |
| 5 | Create an annotated `v1.12.1` tag on the approved, CI-tested commit; verify the remote tag target. | Tag resolves to the exact approved candidate commit. | Operator |
| 6 | Create a GitHub Release draft from `docs/release/release-notes-1.12.1.md`; verify draft metadata and tag. | Draft references the approved tag and notes; do not publish yet. | Operator |
| 7 | Publish only after a separate explicit owner authorization; verify the release URL and tag target. | Release is published from the approved, tested commit. | Operator |

Steps 1–2 are complete. Remaining steps are proposed; D-013 is pending human approval, and no
tag or release draft has been created.

## Smoke tests and health checks

Verify the GitHub Release tag, draft/published state, URL, and target commit with
`gh release view v1.12.1 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url`.
There is no runtime service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify the release metadata and hosted governance CI
result. Stop if the tag, candidate SHA, CI run, or notes do not match.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, hosted CI, tag, or draft metadata is missing or mismatched | Stop; do not create or publish the release. Report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further release actions. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. No runtime rollback applies; a corrected patch may be proposed through change control. |

## Communication

No announcement is authorized by this draft. Confirm the audience and message before publication.
