# Deployment plan - v1.12.0 to github-release

Status: Draft; no deployment request or approval.
Deployment ID: Pending | Window: No service downtime | Owner: Parimal Shere

Requirements: REQ-065–REQ-067 | Requirement baseline: BL-012, approved. The deployment
record must be checked after request; do not infer a baseline if the tracker records otherwise.

## Prerequisites

- Target is a GitHub Release in `ScalableParimal/SDLC-Framework`, using the prior
  `github-release` draft-then-publish method.
- The owner confirmed v1.12.0, no service downtime, and GitHub authentication/permissions
  are available. Do not share credentials in chat.
- The CR-019 changes are currently uncommitted. Establish and review the exact candidate
  commit before requesting deployment. Run hosted governance CI on that exact source SHA;
  no such run is currently verified.
- Obtain a fresh G4 decision for CR-019 / BL-012. The existing G4 approval is for
  v1.11.0 / BL-011 and is not reused.
- The owner-authorized sync retry recorded local mappings and Project fields. The follow-up
  `issues sync --dry-run` reports 9 issue-body updates and no other changes. Obtain separate
  explicit authorization before any further live sync.
- Confirm `gh` authentication and repository permissions at execution time.
- Rollback: stop on any mismatch. Do not retarget, delete or withdraw a published release
  or tag without separate explicit owner authorization.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review `docs/test/test-report-1.12.0.md`, `docs/review/review-1.12.0.md`, release notes and traceability; finalize a candidate commit. | Reviewed source and exact SHA identified. | Owner + developer |
| 2 | Run the repository governance workflow on that exact candidate SHA and inspect its conclusion and `headSha`. | Hosted CI succeeds on the reviewed SHA; update test and review evidence. | Developer |
| 3 | Refresh `python -X utf8 sdlc\tools\sdlc.py issues sync --dry-run`; apply only after separate explicit owner confirmation. | Sync reconciled, or pending state and counts recorded. | Owner + developer |
| 4 | Request fresh G4 for the final evidence; then request `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.12.0 --plan docs\release\deployment-plan-1.12.0.md`. | Human G4 and deployment approvals recorded; confirm D-012 and BL-012 with `deploy list`. | Owner |
| 5 | After deployment approval and `deploy check D-012` exits 0, create the annotated tag with `git tag -a v1.12.0 <approved-sha> -m "v1.12.0"` and push it with `git push origin refs/tags/v1.12.0`; verify the remote tag target. | Tag points to the exact approved and CI-verified SHA. | Owner + developer |
| 6 | `gh release create v1.12.0 --draft --verify-tag --title "v1.12.0" --notes-file docs\release\release-notes-1.12.0.md`; verify draft metadata with `gh release view`. | Draft uses the expected tag, target and notes. | Owner + developer |
| 7 | Publish only after a separate explicit owner confirmation, then verify `isDraft=false`, release URL and tag target. | Published release matches the approved candidate. | Owner + developer |

No deployment command has been run. Steps 4–7 are blocked until their respective approvals.

## Smoke tests and health checks

Verify GitHub release metadata with `gh release view v1.12.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url`
and verify the remote annotated tag peels to the approved candidate SHA. There is no runtime
service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify hosted governance CI and release/tag metadata.

## Rollback

| Trigger | Steps |
|---|---|
| CI, tag, draft metadata or release notes do not match the reviewed candidate | Stop. Do not publish; report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further release actions. Do not delete, retarget or withdraw the tag/release without separate explicit owner authorization. No runtime rollback applies. |

## Communication

After publication, provide the verified GitHub Release URL and candidate SHA to the owner.
Any wider announcement requires separate owner direction.
