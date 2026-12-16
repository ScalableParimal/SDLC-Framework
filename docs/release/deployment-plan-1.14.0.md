# Deployment plan - v1.14.0 to github-release

Status: Draft; deployment approval not requested.
Deployment ID: Assigned by the tracker when requested | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-069 | Baseline: BL-015 (confirm the baseline recorded by the deployment request)

## Prerequisites

- The owner approved fresh G4 for CR-022 / BL-015 on 2026-12-16. `gate check G4` must still exit 0.
- The approved release scope is the framework documentation lifecycle plus four draft example
  guides. This is not a client handover, licence grant, or support commitment. The guides retain
  `[Input needed]` fields where owner facts are not established.
- Commit the approved release materials and this plan. Record the exact candidate SHA.
- Hosted SDLC governance CI must pass on that exact candidate SHA before any tag or release
  draft is created. If the SHA changes, run CI again on the final target.
- The latest `issues sync --dry-run` preview reports 0 creates, updates, closes, reopens, or
  links; 294 items are unchanged. Refresh the preview before the deployment request. Do not run
  a live sync unless a fresh preview reports changes and the owner explicitly authorizes it.
- The operator must be authenticated with `gh` and have permission to create repository tags
  and releases. Do not put credentials in this plan or chat.
- No runtime service, database migration, feature flag, endpoint, or maintenance window is
  expected for a GitHub Release.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Commit and push the reviewed v1.14.0 release materials and this plan; record `git rev-parse HEAD`. | Clean candidate commit on `cr-021-safe-framework-upgrades`; no tag or release yet. | Operator |
| 2 | Run the SDLC governance workflow on the candidate SHA and inspect the completed run. | Workflow conclusion is `success`, and `headSha` exactly matches the candidate. | Operator |
| 3 | Run `python sdlc\tools\sdlc.py issues sync --dry-run`; review the full preview. | No outstanding changes, or any changes are disclosed and separately authorized before live sync. | Operator / Owner |
| 4 | Request with `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.14.0 --plan docs/release/deployment-plan-1.14.0.md`; verify with `deploy list`. | Tracker creates a pending request and records the approved requirement baseline. | Operator |
| 5 | Review this plan and approve with `python sdlc\tools\sdlc.py deploy approve D-<id> --by "Parimal Shere"` in an interactive terminal. Then run `python sdlc\tools\sdlc.py deploy check D-<id>`. | Human approval is recorded and the check exits 0 before execution. | Owner |
| 6 | Create an annotated `v1.14.0` tag on the CI-verified SHA and create a GitHub Release draft using `docs/release/release-notes-1.14.0.md`. | Tag and draft both point to the verified SHA; draft notes match the reviewed file. Do not publish yet. | Operator |
| 7 | Publish the GitHub Release only after separate explicit owner authorization. Verify `gh release view v1.14.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url,body`. | `tagName=v1.14.0`, `isDraft=false`, target SHA and body match the approved candidate and notes. | Operator |
| 8 | Record the outcome with `python sdlc\tools\sdlc.py deploy record D-<id> --result succeeded --evidence "<release URL and verified tag target>"`. | `deploy list` records the successful deployment and baseline. | Operator |

## Smoke tests and health checks

- Before publication, inspect the GitHub Release draft and verify its tag target and notes.
- After publication, verify tag name, published state, target commit, URL, and body with the
  `gh release view` command above.
- There is no runtime service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata and the hosted governance
run. Stop if the tag, target SHA, CI run, or notes do not match.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag, or draft metadata is missing or mismatched | Stop; do not create or publish the release. Report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further actions. Do not delete, retarget, or withdraw the published release or tag without separate explicit owner authorization. Propose a corrected release through change control. No runtime rollback applies. |

## Communication

No wider announcement is authorized. Confirm the audience and message with the owner before
making any announcement.
