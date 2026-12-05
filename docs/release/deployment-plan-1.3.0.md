# Publication plan - v1.3.0 to GitHub Release

Deployment ID: D-00x (assigned by tracker) | Window: No outage; owner selects after prerequisites pass | Owner: ScalableParimal

Requirements: REQ-029-REQ-035 | Baseline: BL-001 is currently latest; verify the ID captured on the deployment record

## Prerequisites (access, configuration, migrations, feature flags)

- G4 is approved for the CR-007 v1.3.0 candidate. This is a GitHub Release publication only;
  no runtime service is deployed.
- The G4 review requires successful hosted governance CI and a live stakeholder walkthrough
  before publication. A deployment approval does not waive these prerequisites.
- The current candidate worktree is uncommitted. Review the complete diff and stage only the
  intended v1.3.0 files. Do not use `git add -A` on the dirty worktree.
- The latest approved requirements baseline is currently BL-001. The tracker captures the
  baseline when the deployment request is created; verify the actual D-00x record and do not
  infer or backdate a baseline.
- Verify `gh auth status` locally and confirm permission to push the reviewed branch and tag
  and create a draft release. Never paste credentials into chat.
- The release date is not set. Select a no-outage publication window only after hosted CI and
  the stakeholder walkthrough pass.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review `git status --short` and the complete diff. Stage only reviewed v1.3.0 files, run `git diff --cached --check`, and commit on `release/R1.0-candidate` after explicit owner direction. | The commit contains only reviewed candidate changes; unrelated work remains unstaged. | Owner |
| 2 | On the committed tree, run `python -m unittest discover -s sdlc/tools -v`, `py -3.12 -m unittest discover -s sdlc/tools -v`, `python sdlc/tools/test_docs.py`, and `python sdlc/tools/sdlc.py validate`. | Tests pass and validation has no new errors; investigate any failure before proceeding. | Owner |
| 3 | After explicit owner direction, push the reviewed branch commit and run `gh workflow run sdlc-governance.yml --repo ScalableParimal/SDLC-Framework --ref release/R1.0-candidate`. Inspect with `gh run list --repo ScalableParimal/SDLC-Framework --workflow sdlc-governance.yml --branch release/R1.0-candidate --limit 5`, then `gh run view <run-id> --repo ScalableParimal/SDLC-Framework --json headSha,conclusion,url`. | The workflow succeeds on the exact reviewed commit SHA. Stop on failure or a SHA mismatch. | Owner |
| 4 | In an isolated scratch project, complete the live `/sdlc-intake` walkthrough from incomplete discussion notes. Review the source-backed gap analysis and clarification questions, inspect the generated SRS, verify work remains gated until G1 approval, then inspect proposal consistency after G1. Record stakeholder acceptance and findings. | Stakeholder accepts the notes-to-SRS-to-proposal flow; no real project data is modified. Stop if acceptance fails. | Owner / stakeholder |
| 5 | Once steps 1-4 pass, request tracker approval with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.3.0 --plan docs/release/deployment-plan-1.3.0.md`. Review the captured baseline with `deploy list`, then ask the owner to approve the returned D-00x using `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"`. | A human-approved deployment request records the baseline; no publication is authorized by the request alone. | Owner |
| 6 | Run `python sdlc/tools/sdlc.py deploy check D-00x`. Confirm the local and remote `v1.3.0` tag is absent with `git tag --list v1.3.0` and `git ls-remote --tags origin refs/tags/v1.3.0`; verify the approved commit SHA and release notes. | Deployment check exits 0; tag is absent; release notes and commit SHA match the reviewed candidate. | Owner |
| 7 | Create an annotated tag on the verified commit with `git tag -a v1.3.0 -m "Release v1.3.0" <verified-commit>`, then push it with `git push origin v1.3.0`. Create a draft only with `gh release create v1.3.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.3.0" --notes-file docs/release/release-notes-1.3.0.md --draft --verify-tag`. Verify using `gh release view v1.3.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The tag points to the exact commit whose hosted workflow passed, and the draft is unpublished. Stop if the tag already exists or any SHA differs. | Owner |
| 8 | Review the draft. Publish it only after the owner separately confirms with `gh release edit v1.3.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the result with `python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "<verified publication URL and tag SHA>"`. | The release is public only after separate explicit confirmation; the tracker records the verified result. | Owner |

No step above has been executed by this plan. Do not publish until hosted CI and stakeholder
acceptance are recorded. Publishing the draft is a separate explicit decision. No runtime
deployment is included.

## Smoke tests and health checks

- On the release commit, require both Python test commands, `python sdlc/tools/test_docs.py`,
  and `python sdlc/tools/sdlc.py validate` to complete successfully.
- Require the hosted `sdlc-governance.yml` run to pass on the exact commit SHA.
- Complete and record the isolated stakeholder walkthrough before creating the tag or draft.
- Confirm the deployment request records the expected baseline; do not infer one.
- Confirm the draft is unpublished and the tag resolves to the verified commit with
  `git rev-parse "v1.3.0^{commit}"`.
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
