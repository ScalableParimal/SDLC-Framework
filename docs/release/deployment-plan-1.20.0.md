# Deployment plan - v1.20.0 (draft)

Status: Draft; release parameters confirmed, but no deployment request or deployment approval is recorded.
Environment: `github-release` | Method: GitHub Release with an annotated tag.
Deployment ID: Not requested | Proposed window: None (source-only release) |
Owner: Parimal Shere.

Requirements: REQ-071 | Proposed baseline: BL-025 (verify from the deployment record).
Candidate source commit: `3923cc93226fb8f21cb2a9fe28135d42df236a28` on
`release/R1.0-candidate`. Hosted checks passed on this exact commit. It is not yet approved for
release; do not tag or publish before owner plan review and deployment approval.

## Prerequisites

- The owner confirmed version `1.20.0`, target, method, window, and rollback expectations.
  The latest published release and tag are v1.19.0 (published 2026-12-22). The changelog now
  distinguishes the 1.20.0 candidate from the published 1.19.0 release; keep `sdlc/VERSION` at
  1.19.0 until 1.20.0 is actually published.
- The candidate was committed and pushed to `release/R1.0-candidate`. Hosted governance CI
  passed in run
  [51032536656](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51032536656);
  the APICM matrix passed in run
  [51032536483](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51032536483)
  on the exact candidate commit above. Both runs emitted a Node.js 20 deprecation warning for
  `actions/checkout@v4` and `actions/setup-python@v5`; no check failed.
- Re-run `python sdlc\tools\sdlc.py validate` and confirm `gate check G4` for the reviewed scope.
- The previously authorized sync created 7 issues, updated 20 issue bodies, closed 7 completed
  issues, linked 6 tasks, and set 39 Project fields. Recovery linked T-243 under REQ-071 and set
  the 32 remaining Project fields. After mappings were recorded, a fresh preview showed 5
  dependency-reference body updates for T-239–T-243; the owner explicitly authorized and those
  updates were applied. The final `issues sync --dry-run` reported 0 actions and 387 unchanged.
- Do not accept or reject APICM proposals as part of deployment. The local queue is not part of
  the release artifact; owner/delegate review remains separate.
- Use configured GitHub authentication at execution time. Do not paste credentials into chat or
  record them in release artifacts.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Keep the published version in `sdlc/VERSION`; ensure the candidate changelog and release notes match v1.20.0. | Version metadata accurately distinguishes the published release from the candidate. | Assistant prepares; owner reviews |
| 2 | Commit and publish the reviewed candidate; run hosted governance CI and the Windows/Linux APICM matrix on that exact revision. | Clean candidate with all required checks passing. | Owner / CI |
| 3 | Run `python sdlc\tools\sdlc.py validate` and `python sdlc\tools\sdlc.py gate check G4`. | Validation has no unresolved blockers; G4 is approved for the exact reviewed scope. | Assistant prepares evidence; owner reviews |
| 4 | Before the deployment request, run `python sdlc\tools\sdlc.py issues sync --dry-run` again and show its preview; apply any newly proposed changes only after explicit owner confirmation. | No outstanding projection changes, or any unapplied changes are recorded and reported as pending. | Assistant prepares preview; owner authorizes any writes |
| 5 | Request only after owner review: `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.20.0 --plan docs/release/deployment-plan-1.20.0.md`. | Tracker creates a deployment request linked to the latest approved baseline. | Assistant after owner review |
| 6 | Owner runs `python sdlc\tools\sdlc.py deploy approve D-00x --by "<name>"`; then check with `python sdlc\tools\sdlc.py deploy check D-00x`. | Typed human approval is recorded and the deployment check exits 0. | Owner |
| 7 | After separate explicit authorization, create an annotated tag and draft GitHub Release from the approved notes. Verify the tag target and draft metadata before publishing. | Draft references the exact approved candidate and notes; do not publish without a separate owner instruction. | Owner / assistant after authorization |
| 8 | After publication, verify the release body and tag target; record the observed outcome with `python sdlc\tools\sdlc.py deploy record D-00x --result succeeded --evidence "<redacted verification summary>"`. | Tracker records the verified release outcome. | Owner / assistant |

## Smoke tests and health checks

No runtime service or health endpoint is expected for a source-only GitHub Release. Require the
approved hosted governance and APICM matrix checks, `deploy check`, tag-target verification, and
release-body verification on the exact candidate.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata, annotated tag target, CI
results, and tracker state. No separate announcement is proposed.

## Rollback

| Trigger | Steps |
|---|---|
| Candidate, G4, deployment approval, CI, tag target, or release metadata is missing or mismatched | Stop; do not create or publish the release. Report the mismatch and wait for owner direction. |
| Published release content or target is wrong | Stop further changes. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a correction through change control. No runtime rollback applies. |

## Communication

No separate announcement is proposed, following D-022 precedent. Confirm audience and wording with
the owner before sending any announcement.
