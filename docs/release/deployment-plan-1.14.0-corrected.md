# Deployment plan - corrected v1.14.0 to github-release

Status: D-016 requested; awaiting human deployment approval. No tag update or publication is authorized.
Deployment ID: D-016 | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-069 | Baseline: BL-015 (verify the baseline recorded by the deployment request)

## Prerequisites

- Fresh G4 for the corrected release evidence was approved by Parimal Shere on 2026-12-16.
  `python sdlc\tools\sdlc.py gate check G4` must exit 0 before requesting deployment.
- D-015 remains approved for the original candidate but was not executed. This plan is for a
  separate deployment request covering the corrected candidate.
- The approved scope is the framework documentation lifecycle and four draft example guides.
  It is not a client handover, licence grant, or support commitment. `[Input needed]` fields remain.
- The existing annotated `v1.14.0` tag points to
  `69adeeb925b962e2e20e4b22784658e6e80baa6e`; the GitHub Release is still a draft targeting that
  commit. The corrected candidate must be committed, pushed, and verified by hosted governance
  before any tag or draft target change.
- Hosted governance passed on `bc2d77ec68266c842b86cb641dc24979d9b730ce` in run
  [49760865167](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49760865167).
  Re-run it on the exact final candidate SHA after approved deployment state is recorded.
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
| 1 | Run `python sdlc\tools\sdlc.py issues sync --dry-run` and review the complete preview. | Preview is recorded; no live sync unless separately confirmed by the owner. | Operator / Owner |
| 2 | Completed: `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.14.0 --plan docs/release/deployment-plan-1.14.0-corrected.md`; verified with `deploy list`. | D-016 is requested and records BL-015 and this plan. | Operator |
| 3 | Review this plan and approve the assigned request using `python sdlc\tools\sdlc.py deploy approve D-<id> --by "Parimal Shere"` in an interactive terminal; then run `deploy check D-<id>`. | Human approval is recorded; check exits 0. No deployment action is performed by approval alone. | Owner |
| 4 | Commit and push the approved deployment state and this plan. Record `git rev-parse HEAD`, then run the SDLC governance workflow on that exact SHA. | Worktree is clean; hosted workflow conclusion is `success` and `headSha` exactly matches. | Operator |
| 5 | Present the exact existing tag SHA and proposed new candidate SHA and obtain separate explicit owner authorization for the tag update. | No tag is changed before authorization for the exact target. | Owner |
| 6 | After authorization, update the annotated `v1.14.0` tag and GitHub Release draft target to the exact CI-verified SHA. Verify tag peel, draft target, and that release notes match `docs/release/release-notes-1.14.0.md`. | Tag and draft point to the verified SHA; draft remains unpublished. Stop on any mismatch. | Operator |
| 7 | Publish only after separate explicit owner authorization. Verify `gh release view v1.14.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url,body`. | `tagName=v1.14.0`, `isDraft=false`, target SHA and body match the approved candidate and notes. | Operator |
| 8 | After successful publication, record the outcome using `python sdlc\tools\sdlc.py deploy record D-<id> --result succeeded --evidence "<release URL and verified tag target>"`. | The deployment is recorded as succeeded with its verified target. | Operator |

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
