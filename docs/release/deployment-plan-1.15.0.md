# Deployment plan - v1.15.0 to github-release

Status: D-017 approved; final release-commit verification, tag, draft release, and publication are pending.
Deployment ID: D-017 | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-070 | Intended baseline: BL-016; confirm the baseline recorded by the deployment
request before execution.

## Prerequisites

- Fresh human G4 for CR-023 / BL-016 was approved by Parimal Shere on 2026-12-16 at
  `2026-12-16T16:57:22+00:00`; `python sdlc\tools\sdlc.py gate check G4` exits 0.
- Review the release notes and confirm `sdlc/VERSION` and the CHANGELOG heading both identify
  v1.15.0.
- Hosted governance run 49817886788 passed on implementation commit
  `df547c72cb0ded198cb197aa4e29ceddd43e4d66`. Before tagging or creating a draft release, verify
  hosted governance on the exact final release commit.
- The post-request `python sdlc\tools\sdlc.py issues sync --dry-run` preview reported zero writes
  and 303 unchanged records. No live sync was run.
- D-017 records BL-016. Verify `gh` authentication and repository
  permissions at execution time; do not copy credentials into this plan or chat.
- No runtime service, database migration, feature flag, endpoint, or maintenance window is
  expected for a GitHub Release.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Completed: fresh G4 for CR-023 / BL-016 was approved; `python sdlc\tools\sdlc.py gate check G4` exited 0. | G4 is approved for CR-023 / BL-016; the earlier G4 was not reused. | Owner |
| 2 | Completed: `python sdlc\tools\sdlc.py issues sync --dry-run`. | 0 planned writes; 303 unchanged. No live sync was run. | Operator |
| 3 | Completed: `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.15.0 --plan docs/release/deployment-plan-1.15.0.md`; verified with `deploy list`. | D-017 is requested with baseline BL-016 and this plan. | Operator |
| 4 | Completed: Parimal Shere approved D-017 at `2026-12-16T17:03:37+00:00`; `python sdlc\tools\sdlc.py deploy check D-017` exited 0. | Human approval is recorded. | Owner |
| 5 | Pending: commit and push the authorized release candidate, verify hosted governance on that exact commit, then create an annotated `v1.15.0` tag and a draft release using the release notes. | Tag and draft target the exact CI-verified commit. | Operator |
| 6 | Publish only after separate, explicit owner authorization; verify with `gh release view v1.15.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url,body`. | The published tag, target, URL, and body match the approved candidate. | Operator |
| 7 | Record the result with `python sdlc\tools\sdlc.py deploy record D-<id> --result succeeded --evidence "<release URL and checks>"`. | The tracker records the verified release outcome. | Operator |

## Smoke tests and health checks

Verify the hosted governance result, annotated tag target, release state, URL, and body. There is
no runtime service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata and the hosted governance
run; stop if the tag, target SHA, approval, CI result, or notes do not match.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag, or draft metadata is missing or mismatched | Stop. Do not create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further actions. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a corrected release through change control. No runtime rollback applies. |

## Communication

No wider announcement is authorized. Confirm the audience and message with the owner before
making any announcement.
