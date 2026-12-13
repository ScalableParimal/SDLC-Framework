# Deployment plan - v1.10.0 to github-release

Status: Proposed; no deployment requested or approved.
Deployment ID: Not assigned | Window: No service downtime | Owner: ScalableParimal

Requirements: REQ-039, REQ-041, REQ-042, REQ-044, REQ-045, REQ-056.
Expected baseline: BL-010; verify the actual baseline in the deployment record.

## Prerequisites

- Target an unpublished GitHub Release draft in `ScalableParimal/SDLC-Framework`.
  No runtime service, migration, or feature-flag change is involved.
- Review the complete release candidate diff, including any changes carried forward from
  the v1.9.0 candidate, and reconcile the release notes with that scope before tagging.
- The existing G4 approval predates CR-017. Require a fresh G4 decision based on a versioned
  test report, review report, and successful hosted governance CI on the exact release commit.
- Verify GitHub release and tag permissions through the owner's authenticated GitHub session.
  Do not share credentials.

## Steps

These steps are proposed, not executed.

| # | Step | Expected result | Who |
|---|---|---|---|
| 1 | Review the candidate and notes; with separate authorization, commit and push the candidate and run `.github/workflows/sdlc-governance.yml`. | `gh run view <run-id> --repo ScalableParimal/SDLC-Framework --json headSha,conclusion,url` shows success for the exact candidate commit. Stop on failure or SHA mismatch. | Owner |
| 2 | Run `/sdlc-test` and `/sdlc-review`. Record local and hosted results; preview `python sdlc/tools/sdlc.py issues sync --dry-run` and document any outstanding changes before requesting G4. Run a live sync only after explicit confirmation. | The owner makes a fresh G4 decision against the reviewed evidence. | Assistant / Owner |
| 3 | After fresh G4 approval, enter release phase, preview sync before the request, and run `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.10.0 --plan docs/release/deployment-plan-1.10.0.md`. Verify the assigned record's baseline with `deploy list`; preview sync again after the tracker change. | Deployment request references BL-010. The owner runs `python sdlc/tools/sdlc.py deploy approve <deployment-id> --by "<name>"`. | Assistant / Owner |
| 4 | Confirm `python sdlc/tools/sdlc.py deploy check <deployment-id>` exits 0. Verify that `git tag --list v1.10.0` and `git ls-remote --tags origin refs/tags/v1.10.0` both succeed without finding the tag. With owner authorization, tag the verified commit with `git tag -a v1.10.0 -m "Release v1.10.0" <verified-commit>` and run `git push origin v1.10.0`. | The remote tag resolves to the exact reviewed and CI-verified commit. Stop if a tag already exists or a check fails. | Owner |
| 5 | Run `gh release create v1.10.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.10.0" --notes-file docs/release/release-notes-1.10.0.md --draft --verify-tag`. | `gh release view v1.10.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url` shows the correct tag and `isDraft: true`. Stop at the draft; publication requires separate explicit authorization. | Owner |

## Smoke tests and health checks

- Record the tracker and documentation suite results, including the offline reference
  walkthrough, alongside `validate` and `git diff --check` results.
- Match the approved deployment baseline, hosted CI `headSha`, tagged commit, and draft notes.
  Confirm the release is still unpublished. There is no runtime health endpoint.

## Monitoring

Monitor governance CI through completion and verify the draft's tag and state after creation.

## Rollback

| Trigger | Steps |
|---|---|
| Check fails or draft metadata is incorrect | Stop, keep the release unpublished, correct the candidate or draft, and repeat the applicable checks. Do not delete or retarget a tag without separate authorization. |

## Communication

Share the verified draft link with the owner. Do not announce a public release while it is a draft.
