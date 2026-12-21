# Deployment plan - v1.17.0 to github-release

Status: Released successfully to github-release.
Deployment ID: D-020 (succeeded) | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-071 | Intended baseline: BL-022; confirm the baseline recorded by the
deployment request before execution.

## Prerequisites

- G4 was approved on 2026-12-21. D-020 was separately approved before release publication.
- Candidate metadata, CHANGELOG, release notes, guides, and `sdlc/VERSION` identify v1.17.0.
- Release tag `v1.17.0` points to tested code commit
  `16198ab3c59333a687c3974322aee1028833d178`. Release evidence was updated in PR #354 and the
  versioned notes were aligned in PR #355; the latter did not move the tag or change code.
- The public release is https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.17.0.
  The published body matches the release notes merged by PR #355.
- APICM CI run 50746513245 and SDLC governance run 50746517431 both passed on the exact tag
  target. No runtime service or endpoint applies to this GitHub Release.
- The owner accepted all six stale-evidence proposals. Actual Copilot-agent session reuse remains
  unverified and is a disclosed v1.17.0 limitation to be assessed during the first
  product-repository pilot. No agent-session reuse or token-savings claim is made. NFR-04 remains
  deferred under CR-029.
- The synthetic FR-02/FR-08 contradiction is isolated test evidence, not a resolution of product
  intent. BUG-013's transient SQLite-lock fallback was fixed and verified.
- The pre-deployment and post-record `issues sync --dry-run` previews each reported 343 unchanged
  and zero pending changes. No live sync was run.
- Verify `gh` authentication and repository permissions at execution time. Do not copy
  credentials into this plan or chat.
- No runtime service, database migration, feature flag, endpoint, or maintenance window is
  expected for a GitHub Release.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Complete release-readiness review and merge the evidence in PR #354. | Review and test reports record verification and the accepted limitation. | Complete |
| 2 | Obtain fresh G4 for final candidate `16198ab3c59333a687c3974322aee1028833d178`. | Human G4 approval is recorded against the reviewed artifacts. | Complete |
| 3 | `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.17.0 --plan docs/release/deployment-plan-1.17.0.md`. | D-020 requested with BL-022. | Complete |
| 4 | Owner approved D-020 after reviewing the deployment plan. | Human deployment approval recorded. | Complete |
| 5 | `python sdlc\tools\sdlc.py deploy check D-020`; verify APICM CI run 50746513245 and SDLC governance run 50746517431 on the pinned target. | Check exited 0; both exact-SHA runs passed. | Complete |
| 6 | Create annotated tag `v1.17.0` and draft GitHub Release using the release notes. | Tag targets the approved, CI-verified code commit. | Complete |
| 7 | Owner explicitly authorized publication; publish and verify tag, target commit, URL, and body. | Public release metadata matches the approved candidate and merged release notes. | Complete |
| 8 | `python sdlc\tools\sdlc.py deploy record D-020 --result succeeded --evidence "<release URL and verified checks>"`. | D-020 recorded succeeded. | Complete |

## Smoke tests and health checks

Verified: hosted APICM CI and governance passed on `16198ab3c59333a687c3974322aee1028833d178`;
the annotated tag points to that commit, the release is public, and its body matches the merged
release notes. There is no runtime service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. GitHub release metadata, target SHA, approvals, CI, and
notes were verified after publication.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag, or release metadata is missing or mismatched | Stop. Do not create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further publication changes. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a correction through change control. No runtime rollback applies. |

## Communication

No wider announcement is authorized. Confirm the audience and message with the owner before
making any announcement.
