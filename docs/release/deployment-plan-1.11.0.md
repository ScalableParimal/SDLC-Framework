# Deployment plan - v1.11.0 to github-release

Status: Proposed; deployment request, approval, tag, and release are not created.
Deployment ID: Pending tracker request | Window: No service downtime | Owner: Parimal Shere

Requirements: REQ-057–REQ-064 | Requirement baseline: BL-011, verified with
`python sdlc\tools\sdlc.py baseline list`. The deployment record must confirm the baseline
after a deployment request is created; do not infer or manually assign a deployment ID.

## Prerequisites

- Target is a GitHub Release draft in `ScalableParimal/SDLC-Framework`; this follows the
  previously used `github-release` method. No runtime service, database migration, or feature
  flag is involved.
- The candidate scope is CR-018 and the eight requirements REQ-057–REQ-064, approved at G1
  baseline BL-011. Release notes are proposed in
  [release-notes-1.11.0.md](./release-notes-1.11.0.md).
- The current G4 tracker status is approved, but that recorded approval predates BL-011 and
  CR-018. Do not treat it as CR-018 release readiness. Run `/sdlc-review` against the final
  candidate and obtain a fresh human G4 decision before requesting deployment.
- The current worktree contains uncommitted changes. Finalize and review the candidate, commit
  and push it, then require hosted governance CI to pass for that exact commit (`headSha`) before
  proceeding. No candidate commit or CI result is asserted by this plan.
- Confirm `gh` authentication and required repository permissions at execution time. Credentials
  must not be shared in chat.
- The owner confirmed the GitHub Release draft-then-publish method, no service downtime, and
  rollback rule: stop on any mismatch; any published-release withdrawal or tag change requires
  separate explicit authorization.

## Steps

Commands are proposed for execution from the repository root in PowerShell. No deployment
commands have been run.

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the release scope, notes, changelog, test report and traceability. Run `/sdlc-review`; commit and push the final candidate. | Clean, reviewed source revision is available remotely; its exact SHA is recorded. | Owner and maintainers |
| 2 | Run the governance workflow on that exact pushed commit and inspect the run's `headSha`. | Hosted governance CI succeeds on the same SHA intended for the release tag. | Maintainer |
| 3 | Obtain a fresh G4 decision for this candidate. Confirm it through `python sdlc\tools\sdlc.py status` and `python sdlc\tools\sdlc.py gate check G4`. | G4 approval covers CR-018 review artifacts and the final candidate. | Human approver |
| 4 | Run `python sdlc\tools\sdlc.py issues sync --dry-run`; review the full preview. Apply `python sdlc\tools\sdlc.py issues sync` only after a separate explicit confirmation if changes are proposed. | Tracker/GitHub projection is current, or any unapplied changes are recorded as pending. | Owner |
| 5 | Run `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.11.0 --plan docs\release\deployment-plan-1.11.0.md`, then `python sdlc\tools\sdlc.py deploy list`. | A deployment record exists and is linked to BL-011; review any pending-change warnings. | Owner |
| 6 | Ask the human approver to run `python sdlc\tools\sdlc.py deploy approve D-00x --by "<name>"` for the actual ID shown by `deploy list`; then verify `python sdlc\tools\sdlc.py deploy check D-00x`. | Explicit deployment approval is recorded and the deployment check exits 0. | Human approver |
| 7 | After approval, create and push the annotated tag for the verified commit: `git tag -a v1.11.0 <reviewed-commit-sha> -m "Release v1.11.0"` and `git push origin v1.11.0`. | The remote tag resolves to the same commit that passed hosted CI and received review. | Maintainer; separate authorization required for remote writes |
| 8 | Create the draft: `gh release create v1.11.0 --draft --verify-tag --title "v1.11.0" --notes-file docs\release\release-notes-1.11.0.md`. Verify with `gh release view v1.11.0 --json tagName,isDraft,targetCommitish,url`. | GitHub shows a draft for the verified tag and candidate commit. | Maintainer |
| 9 | Publish only after a separate explicit owner authorization: `gh release edit v1.11.0 --draft=false --verify-tag`. Recheck with `gh release view v1.11.0 --json tagName,isDraft,targetCommitish,url`. | Release is published with the expected tag, notes, and reviewed candidate target. | Owner-authorized maintainer |

## Smoke tests and health checks

- There is no runtime health endpoint. Verify the release metadata and tag target against the
  tracker deployment record, BL-011, hosted CI `headSha`, and reviewed notes.
- Confirm `isDraft` is `true` before the separate publish authorization and `false` after
  publication. Record exact observed results with the deployment outcome.

## Monitoring

Governance CI and release metadata are the checks for this artifact-only deployment. No service
monitoring window is applicable.

## Rollback

| Trigger | Steps |
|---|---|
| CI, tag, draft metadata, or release notes do not match the reviewed candidate | Stop. Do not publish; report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further release actions. Do not delete, retarget, or withdraw the tag/release without separate explicit owner authorization. No runtime rollback is applicable. |

## Communication

After publication is verified, provide the owner with the release URL and the verified tag,
commit SHA, CI run, and deployment record. Any wider public announcement requires owner direction.
