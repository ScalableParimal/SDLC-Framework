# Deployment plan - v1.15.0 to github-release

Status: D-017 succeeded; v1.15.0 is published. The published body still contains candidate/not-published wording; correction requires owner decision.
Deployment ID: D-017 | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-070 | Intended baseline: BL-016; confirm the baseline recorded by the deployment
request before execution.

## Prerequisites

- Fresh human G4 for CR-023 / BL-016 was approved by Parimal Shere on 2026-12-16 at
  `2026-12-16T16:57:22+00:00`; `python sdlc\tools\sdlc.py gate check G4` exits 0.
- Review the release notes and confirm `sdlc/VERSION` and the CHANGELOG heading both identify
  v1.15.0.
- Hosted governance run [49864895132](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49864895132)
  passed on final release commit `7512e59c4e5c4d515a68bc1bb7151b592df07c0e`. The annotated
  `v1.15.0` tag peels to that commit.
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
| 5 | Completed: commit `7512e59c4e5c4d515a68bc1bb7151b592df07c0e` passed hosted governance run 49864895132; annotated tag `v1.15.0` was pushed and verified to peel to that SHA; draft release was created from the approved notes. | Draft is `isDraft=true`, has `tagName=v1.15.0`, and its notes match `docs/release/release-notes-1.15.0.md`. | Operator |
| 6 | Completed with explicit owner authorization: `gh release edit v1.15.0 --repo ScalableParimal/SDLC-Framework --draft=false --verify-tag`; verified with `gh release view v1.15.0 --repo ScalableParimal/SDLC-Framework --json isDraft,tagName,url,name,body`. | Public release `v1.15.0` has `isDraft=false`; URL is https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.15.0. Its body matches the approved candidate notes, including stale wording that says it is not published. | Owner / Operator |
| 7 | Completed: `python sdlc\tools\sdlc.py deploy record D-017 --result succeeded --evidence "Public GitHub release https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.15.0 verified isDraft=false; annotated v1.15.0 tag resolves to 7512e59c4e5c4d515a68bc1bb7151b592df07c0e; hosted governance run 49864895132 conclusion success on the same SHA."` | D-017 is recorded as succeeded. | Operator |

## Smoke tests and health checks

Verified: hosted governance run 49864895132 succeeded on
`7512e59c4e5c4d515a68bc1bb7151b592df07c0e`; annotated tag `v1.15.0` targets that commit; release
`https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.15.0` is public
(`isDraft=false`). There is no runtime service or health endpoint in this deployment. The published
body matches the approved notes but incorrectly retains candidate/not-published wording; do not
edit the public release or approved notes without a separately approved correction.

## Monitoring

No service monitoring window applies. GitHub release metadata and the hosted governance run were
verified. The notes/body wording discrepancy is unresolved and requires an owner decision.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag, or release metadata is missing or mismatched | Stop. Do not create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further publication changes. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a corrected release through change control. No runtime rollback applies. |

## Communication

No wider announcement is authorized. Confirm the audience and message with the owner before
making any announcement.
