# Deployment plan - v1.10.0 to github-release

Status: Succeeded; GitHub Release published.
Deployment ID: D-010 | Window: No service downtime | Owner: ScalableParimal

Requirements: REQ-039, REQ-041, REQ-042, REQ-044, REQ-045, REQ-056.
Requirement baseline: BL-010, verified in deployment record D-010.

## Prerequisites

- Target was an unpublished GitHub Release draft in `ScalableParimal/SDLC-Framework`.
  No runtime service, migration, or feature-flag change is involved.
- The v1.9.0 candidate is already published. The incremental v1.10.0 candidate covers CR-017;
  the README, changelog, test report, and release notes were reviewed against that scope.
- Fresh G4 approval is recorded in the tracker. The approved test and review artifacts are
  [test-report-1.10.0.md](../test/test-report-1.10.0.md) and
  [review-1.10.0.md](../review/review-1.10.0.md).
- Candidate source commit `d446bba9d2a7676c692992125ed30970a055276f` was pushed to
  `release/R1.0-candidate`; hosted governance
  [run 49123889187](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49123889187)
  passed on the exact commit.
- The owner confirmed an authenticated `gh` session and required permissions are available.
  Do not request or share credentials.
- Deployment D-010 was approved and recorded as succeeded with BL-010. The published release
  and tag were verified; EV-005 records the observed publication result.

## Steps

All deployment steps completed. The release is published; no runtime service was changed.

| # | Step | Expected result | Who |
|---|---|---|---|
| 1 | Review the candidate and notes; commit and push `d446bba9d2a7676c692992125ed30970a055276f`; run `.github/workflows/sdlc-governance.yml`. | Hosted run 49123889187 completed successfully with the exact `headSha`. | Completed |
| 2 | Run `/sdlc-test` and `/sdlc-review`; record local and hosted results. Preview and, after owner confirmation, apply `issues sync`. | T2 evidence is complete; fresh G4 approval is recorded. Syncs after EV-004 and the G4 request each completed with zero changes and 229 unchanged. | Completed |
| 3 | Preview sync; request D-010 with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.10.0 --plan docs/release/deployment-plan-1.10.0.md`; verify its baseline; obtain owner deployment approval. | D-010 approved for `github-release` v1.10.0 with BL-010. | Completed |
| 4 | Run `deploy check D-010`; create and push annotated tag `v1.10.0` on the verified commit. | Remote annotated tag peels to `d446bba9d2a7676c692992125ed30970a055276f`. | Completed |
| 5 | Create the release with `gh release create ... --draft --verify-tag`; after separate owner authorization, publish using `gh release edit v1.10.0 --draft=false --verify-tag`. | GitHub reports `tagName: v1.10.0`, `isDraft: false`, and target commit `d446bba9d2a7676c692992125ed30970a055276f`. Published release: https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.10.0. | Completed |

## Smoke tests and health checks

- Record the tracker and documentation suite results, including the offline reference
  walkthrough, alongside `validate` and `git diff --check` results.
- Match the approved deployment baseline, hosted CI `headSha`, tagged commit, and draft notes.
  Verify the published release state and notes against the tagged commit. There is no runtime
  health endpoint.

## Monitoring

Governance CI passed before deployment. The published tag and release target were verified;
there is no runtime service to monitor.

## Rollback

| Trigger | Steps |
|---|---|
| Check fails or published metadata/content is incorrect | Stop further release actions. Editing or withdrawing the published release, or deleting/retargeting a tag, requires separate explicit owner authorization. No runtime rollback is applicable. |

## Communication

Share the verified published release link with the owner. Any additional public announcement is
outside this deployment and requires owner direction.
