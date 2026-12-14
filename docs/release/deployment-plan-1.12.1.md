# Deployment plan - v1.12.1 to github-release

Status: Draft; no deployment request or approval exists.
Deployment ID: Pending tracker request | Window: No service downtime expected; confirm before request
Owner: Product owner (to be confirmed)

Requirements: REQ-017 | Current approved baseline: BL-013; verify the baseline recorded by the
deployment request before execution.

## Prerequisites

- `github-release` is proposed, following the v1.12.0 D-012 method; confirm the target and
  release owner before creating a deployment request.
- Fresh CR-020 G4 approval is required. The existing G4 approval is for the prior release and
  is not reused.
- The selected version is v1.12.1. Hosted governance CI passed on candidate code commit
  `5f6bc920e56c7d3b99ad09b451db952919cda24f` in run
  [49328297416](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49328297416).
  Confirm the release commit and successful CI evidence before requesting deployment.
- The current GitHub Project dry run is nonzero and remains unapplied by owner instruction.
  Re-run it before any deployment request; obtain separate explicit authorization before a
  live sync.
- Confirm `gh` authentication and repository permissions at execution time. Do not copy
  credentials into the plan or chat.
- No service runtime, database migration, feature flag, or application endpoint is involved.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Verify fresh G4 with `python -X utf8 sdlc\tools\sdlc.py gate check G4`. | Exit 0 for the CR-020 G4 approval. | Owner / operator |
| 2 | Run `python -X utf8 sdlc\tools\sdlc.py issues sync --dry-run` and review all proposed changes. | Current tracker-to-GitHub preview is understood; do not apply without separate explicit authorization. | Owner |
| 3 | After G4, target, owner, and baseline are confirmed, request deployment with `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.12.1 --plan docs/release/deployment-plan-1.12.1.md`. | Tracker assigns the deployment ID and records the applicable baseline; inspect `deploy list`. | Owner |
| 4 | Obtain human approval for the deployment and verify with `python -X utf8 sdlc\tools\sdlc.py deploy check D-xxx`. | Exit 0 before any release operation. | Owner |
| 5 | Create an annotated `v1.12.1` tag on the approved, CI-tested commit; verify the remote tag target. | Tag resolves to the exact approved candidate commit. | Operator |
| 6 | Create a GitHub Release draft from `docs/release/release-notes-1.12.1.md`; verify draft metadata and tag. | Draft references the approved tag and notes; do not publish yet. | Operator |
| 7 | Publish only after a separate explicit owner authorization; verify the release URL and tag target. | Release is published from the approved, tested commit. | Operator |

These are proposed steps only; no commands in this table have been executed.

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
