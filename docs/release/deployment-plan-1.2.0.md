# Publication plan - v1.2.0 to GitHub Release

Deployment ID: D-002 (GitHub Release publication only; no runtime deployment)
Window: No outage; owner selects publication time after hosted CI and stakeholder walkthrough pass
Owner: ScalableParimal

## Prerequisites (access, configuration, migrations, feature flags)

- G4 is approved in the tracker. The G4 review also records that publishing remains blocked
  until hosted governance CI and a live stakeholder walkthrough are complete.
- Candidate version: `v1.2.0`. Source branch: `release/R1.0-candidate`.
- The candidate worktree is currently uncommitted. Review the entire diff and stage only the
  intended v1.2.0 changes. Do not use `git add -A` on the dirty worktree.
- Re-run local tests and tracker validation on the release commit. Push the commit and require
  a successful `sdlc-governance.yml` run for that exact commit before tagging.
- Complete the live intake/proposal walkthrough in an isolated scratch project, not against
  production requirements or tracker data.
- Confirm that `v1.2.0` does not already exist locally or on `origin`.
- Before any GitHub write, the owner verifies `gh auth status` locally and confirms the account
  has permission to push the branch and tag and create a release. Never paste credentials into
  chat.
- The previous release used this GitHub Release-only method in
  [deployment-plan-1.1.0.md](deployment-plan-1.1.0.md). No runtime service is involved.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review `git status --short` and the complete diff. Stage only the reviewed v1.2.0 files; run `git diff --cached --check`; commit on `release/R1.0-candidate`. | The commit contains only reviewed candidate changes; unrelated work remains unstaged. | Owner |
| 2 | On the committed tree, run `python -m unittest discover -s sdlc/tools -v`, `py -3.12 -m unittest discover -s sdlc/tools -v`, `python sdlc/tools/test_docs.py`, and `python sdlc/tools/sdlc.py validate`. | All tests pass and validation has no new errors; investigate any failure before proceeding. | Owner |
| 3 | After D-002 approval, push the reviewed branch commit to `origin` and dispatch `gh workflow run sdlc-governance.yml --repo ScalableParimal/SDLC-Framework --ref release/R1.0-candidate`. Inspect runs with `gh run list --repo ScalableParimal/SDLC-Framework --workflow sdlc-governance.yml --branch release/R1.0-candidate --limit 5`, then inspect the selected run using `gh run view <run-id> --repo ScalableParimal/SDLC-Framework --json headSha,conclusion,url`. | The workflow conclusion is successful and `headSha` is the exact reviewed release commit. Stop on failure or a SHA mismatch. | Owner |
| 4 | In an isolated scratch project, run a live `/sdlc-intake` walkthrough from incomplete discussion notes. Review the source-backed gap analysis and clarification questions, answer them, inspect the generated SRS, and verify planning/proposal work remains gated until G1 approval. After G1, inspect the proposal for consistency with the approved requirements. Record stakeholder acceptance and any findings. | The stakeholder confirms the notes-to-SRS-to-proposal flow; no real project data is modified. Record defects and stop release if acceptance fails. | Owner / stakeholder |
| 5 | Confirm the tag is absent with `git tag --list v1.2.0` and `git ls-remote --tags origin refs/tags/v1.2.0`. Verify the approved commit SHA and release notes. | No existing local or remote `v1.2.0` tag; release notes match the verified commit. | Owner |
| 6 | Create an annotated tag on the verified commit: `git tag -a v1.2.0 -m "Release v1.2.0" <verified-commit>`, then push it with `git push origin v1.2.0`. | The remote tag points to the exact commit whose hosted governance workflow passed. Stop if the tag already exists or the SHA differs. | Owner |
| 7 | Create a draft only: `gh release create v1.2.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.2.0" --notes-file docs/release/release-notes-1.2.0.md --draft --verify-tag`. Verify with `gh release view v1.2.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | A draft release exists for the verified tag and is not published. | Owner |
| 8 | Review the draft and publish only after the owner separately confirms publication: `gh release edit v1.2.0 --repo ScalableParimal/SDLC-Framework --draft=false`. | The release is public only after the separate explicit confirmation. | Owner |

Do not execute deployment steps until D-002 is approved through the tracker. Hosted CI and the
stakeholder walkthrough are mandatory prerequisites; a deployment approval does not waive them.
Publishing the draft is a separate, explicit decision. No runtime deployment is included.

## Smoke tests and health checks

- On the release commit, require both Python test commands, `python sdlc/tools/test_docs.py`,
  and `python sdlc/tools/sdlc.py validate` to complete successfully.
- Require the hosted `sdlc-governance.yml` run to pass on the exact commit SHA.
- Complete the live isolated notes-to-SRS-to-proposal walkthrough described in step 4 and record
  stakeholder acceptance before creating the tag or draft.
- Confirm the draft with `gh release view v1.2.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`.
- Confirm the tag resolves to the verified commit with `git rev-parse "v1.2.0^{commit}"`.
- There is no runtime service health endpoint for this publication-only release.

## Monitoring (what to watch, for how long)

No runtime service is deployed. Monitor the hosted workflow through completion and verify the
release page and tag after publication. The owner selects any further observation period based
on release downloads and issue activity.

## Rollback

| Trigger | Steps |
|---|---|
| Incorrect notes or metadata while the release is a draft | Keep it unpublished, correct the draft, and repeat the draft checks. |
| A material issue is found after publication | Notify the owner and withdraw or supersede the release with a correction notice and corrected release. Do not delete or retarget the tag without separate approval. |

## Communication

Share the GitHub Release URL and reviewed notes only after publication. Do not announce the
candidate as released while it is a draft or before the owner explicitly confirms publication.
