# Deployment plan - v1.11.0 to github-release

Status: Succeeded; GitHub Release published.
Deployment ID: D-011 | Window: No service downtime | Owner: Parimal Shere

Requirements: REQ-057–REQ-064 | Requirement baseline: BL-011, verified in deployment
record D-011.

## Prerequisites

- Target is a GitHub Release draft in `ScalableParimal/SDLC-Framework`; this follows the
  previously used `github-release` method. No runtime service, database migration, or feature
  flag is involved.
- The candidate scope is CR-018 and the eight requirements REQ-057–REQ-064, approved at G1
  baseline BL-011. Release notes are in
  [release-notes-1.11.0.md](./release-notes-1.11.0.md).
- Candidate source commit `4afa5b1fdb2db9c6ea0d9cf724b49123f06adbc2` is pushed to
  `release/R1.0-candidate`. Hosted governance run
  [49250340942](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49250340942)
  completed successfully on that exact `headSha`. The run reported a non-blocking Node.js 20
  deprecation notice for `actions/checkout@v4` and `actions/setup-python@v5`.
- Fresh G4 approval was recorded for CR-018 after review of
  [review-1.11.0.md](../review/review-1.11.0.md) and
  [test-report-1.11.0.md](../test/test-report-1.11.0.md).
- This plan and the accompanying review/test evidence are being updated after CI as an
  evidence-only working-tree overlay; no source or tracker changes have been made since the
  hosted-tested candidate commit. If the release source changes, repeat CI for the new exact
  commit and re-review it.
- Deployment D-011 was approved, checked, and recorded as succeeded with BL-011. The annotated
  tag and published release were verified against the candidate commit.
- Confirm `gh` authentication and required repository permissions at execution time. Credentials
  must not be shared in chat.
- The owner confirmed the GitHub Release draft-then-publish method, no service downtime, and
  rollback rule: stop on any mismatch; any published-release withdrawal or tag change requires
  separate explicit authorization.

## Steps

All deployment steps were completed from the repository root. No runtime service was changed.

| # | Step / command | Observed result | Status |
|---|---|---|---|
| 1 | Review release scope, notes, changelog, test report, and traceability for candidate commit `4afa5b1fdb2db9c6ea0d9cf724b49123f06adbc2`. | Candidate pushed on `release/R1.0-candidate`. | Completed |
| 2 | Verify hosted run with `gh run view 49250340942 --repo ScalableParimal/SDLC-Framework --json headSha,status,conclusion,url`. | Success on exact candidate SHA `4afa5b1fdb2db9c6ea0d9cf724b49123f06adbc2`. | Completed |
| 3 | Request and approve fresh G4; verify with `python sdlc\tools\sdlc.py gate check G4`. | G4 approved by Parimal Shere on 2026-12-14 for CR-018. | Completed |
| 4 | Preview Project sync before G4 and deployment requests; after each tracker update, preview with `python sdlc\tools\sdlc.py issues sync --dry-run`. | All previews reported 0 pending changes and 254 unchanged. | Completed |
| 5 | Request deployment with `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.11.0 --plan docs\release\deployment-plan-1.11.0.md`; inspect `deploy list`. | D-011 recorded with baseline BL-011. | Completed |
| 6 | Human-approved D-011; verify with `python sdlc\tools\sdlc.py deploy check D-011`. | D-011 approved; check exited 0. | Completed |
| 7 | Create and push annotated tag `v1.11.0` on candidate SHA `4afa5b1fdb2db9c6ea0d9cf724b49123f06adbc2`. | Remote annotated tag peels to the approved candidate SHA. | Completed |
| 8 | Create draft with `gh release create v1.11.0 --draft --verify-tag --title "v1.11.0" --notes-file docs\release\release-notes-1.11.0.md`; verify with `gh release view v1.11.0 --json tagName,isDraft,targetCommitish,url`. | Draft verified with `tagName=v1.11.0` and `isDraft=true`. | Completed |
| 9 | After separate owner authorization, publish with `gh release edit v1.11.0 --draft=false --verify-tag`; verify release metadata. | Published with `tagName=v1.11.0`, `isDraft=false`, URL https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.11.0. | Completed |

## Smoke tests and health checks

- `gh release view v1.11.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url`
  returned `tagName=v1.11.0`, `isDraft=false`, and the published release URL.
- `git ls-remote --tags origin refs/tags/v1.11.0 refs/tags/v1.11.0^{}` showed the annotated tag
  peels to `4afa5b1fdb2db9c6ea0d9cf724b49123f06adbc2`, matching hosted CI run 49250340942.
- There is no runtime health endpoint; no runtime service was changed.

## Monitoring

Hosted governance CI succeeded and the published release/tag metadata were verified. No service
monitoring window is applicable.

## Rollback

| Trigger | Steps |
|---|---|
| CI, tag, draft metadata, or release notes do not match the reviewed candidate | Stop. Do not publish; report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further release actions. Do not delete, retarget, or withdraw the tag/release without separate explicit owner authorization. No runtime rollback is applicable. |

## Communication

The verified release URL is
https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.11.0. The tag, candidate SHA,
hosted CI run, and deployment record are recorded above. Any wider public announcement requires
owner direction.
