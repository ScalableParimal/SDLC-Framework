# Deployment plan - v1.20.0 (draft)

Status: D-023 is approved; annotated tag `v1.20.0` and a matching draft GitHub Release exist.
Publication still requires separate explicit authorization.
Environment: `github-release` | Method: GitHub Release with an annotated tag.
Deployment ID: D-023 | Window: None (source-only release) |
Owner: Parimal Shere.

Requirements: REQ-071 | Recorded baseline: BL-025.
Candidate source commit: `dad3de7341f836508ce2bc4caa6681f789f56c71` on
`release/R1.0-candidate`; `sdlc/VERSION` is `1.20.0`. Tag only this exact, owner-reviewed
commit. The earlier commit `3923cc9` was not release-eligible because it contained version
`1.19.0`.
Draft release: [v1.20.0](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/untagged-8bf2a5e22ee646f0498c);
the tag resolves to the candidate commit and the draft body matches the approved release notes.

## Prerequisites

- The owner confirmed version `1.20.0`, target, method, window, and rollback expectations.
  The latest published release and tag are v1.19.0 (published 2026-12-22). The changelog now
  distinguishes the 1.20.0 candidate from the published 1.19.0 release. The candidate commit
  itself must contain `sdlc/VERSION` = `1.20.0` before it can be tagged.
- Hosted governance CI passed in run
  [51036990057](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51036990057);
  the APICM Windows/Linux matrix passed in run
  [51036990090](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51036990090)
  on the exact candidate commit above. Both runs emitted a non-failing Node.js 20 deprecation
  warning for `actions/checkout@v4` and `actions/setup-python@v5`.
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
| 1 | Set `sdlc/VERSION` to `1.20.0` in the candidate and verify its version against the changelog and release notes. | The tagged source will report the same version as the GitHub Release. | Assistant prepares; owner reviews |
| 2 | Commit and publish the reviewed candidate; run hosted governance CI and the Windows/Linux APICM matrix on that exact revision. | Clean candidate with all required checks passing. | Owner / CI |
| 3 | Run `python sdlc\tools\sdlc.py validate` and `python sdlc\tools\sdlc.py gate check G4`. | Validation has no unresolved blockers; G4 is approved for the exact reviewed scope. | Assistant prepares evidence; owner reviews |
| 4 | Before the deployment request, run `python sdlc\tools\sdlc.py issues sync --dry-run` again and show its preview; apply any newly proposed changes only after explicit owner confirmation. | No outstanding projection changes, or any unapplied changes are recorded and reported as pending. | Assistant prepares preview; owner authorizes any writes |
| 5 | Request only after owner review: `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.20.0 --plan docs/release/deployment-plan-1.20.0.md`. | Tracker creates a deployment request linked to the latest approved baseline. | Assistant after owner review |
| 6 | Owner runs `python sdlc\tools\sdlc.py deploy approve D-00x --by "<name>"`; then check with `python sdlc\tools\sdlc.py deploy check D-00x`. | Typed human approval is recorded and the deployment check exits 0. | Owner |
| 7 | Create the authorized annotated tag and draft GitHub Release from the approved notes. Verify the tag target and draft metadata. | Completed: `v1.20.0` points to the exact candidate; draft notes match. Do not publish without separate owner authorization. | Assistant |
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
