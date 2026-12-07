# Publication plan - v1.3.0 to GitHub Release

Deployment ID: D-00x (assigned by tracker) | Window: No outage; owner selects after prerequisites pass | Owner: ScalableParimal

Requirements: REQ-029-REQ-037 | Baseline: BL-002 is currently latest; verify the ID captured on the deployment record

## Prerequisites (access, configuration, migrations, feature flags)

- The existing G4 approval covers earlier scope, not the CR-007/CR-008 v1.3.0 candidate. A new
  human G4 decision and a separate deployment approval are required. This is a GitHub Release
  publication only; no runtime service is deployed.
- Publish only after hosted governance CI succeeds on the reviewed commit and each change has
  its required verification-tier evidence. CR-008's T2 targeted walkthrough is recorded in the
  test report. CR-007's T2 local walkthrough is also recorded there; CR-008 evidence does not
  substitute for it. Hosted governance CI succeeded on commit
  `89180adb3f096383734abe0635b3a257b18cf7dd` (run 47790722906). If any files change, rerun CI
  on the final reviewed commit. The test/review evidence was updated after that run, so it remains
  outstanding for the final evidence commit. No full lifecycle walkthrough is required unless a
  CR triggers T3 or the owner elects one.
- Candidate commit `89180adb3f096383734abe0635b3a257b18cf7dd` is pushed to
  `release/R1.0-candidate`. Review and verify any follow-up changes before release; do not assume
  the existing CI result covers a later commit.
- The latest approved requirements baseline is currently BL-002. The tracker captures the
  baseline when the deployment request is created; verify the actual D-00x record and do not
  infer or backdate a baseline.
- Verify `gh auth status` locally and confirm permission to push the reviewed branch and tag
  and create a draft release. Never paste credentials into chat.
- The release date is not set. Select a no-outage publication window only after hosted CI and
  all required tier evidence are verified.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review `git status --short` and the complete diff. Stage only reviewed v1.3.0 files, run `git diff --cached --check`, and commit on `release/R1.0-candidate` after explicit owner direction. | The commit contains only reviewed candidate changes; unrelated work remains unstaged. | Owner |
| 2 | On the committed tree, run `python -m unittest discover -s sdlc/tools -v`, `py -3.12 -m unittest discover -s sdlc/tools -v`, `python sdlc/tools/test_docs.py`, and `python sdlc/tools/sdlc.py validate`. | Tests pass and validation has no new errors; investigate any failure before proceeding. | Owner |
| 3 | After explicit owner direction, push the reviewed branch commit and run `gh workflow run sdlc-governance.yml --repo ScalableParimal/SDLC-Framework --ref release/R1.0-candidate`. Inspect with `gh run list --repo ScalableParimal/SDLC-Framework --workflow sdlc-governance.yml --branch release/R1.0-candidate --limit 5`, then `gh run view <run-id> --repo ScalableParimal/SDLC-Framework --json headSha,conclusion,url`. | The workflow succeeds on the exact reviewed commit SHA. Stop on failure or a SHA mismatch. | Owner |
| 4 | Verify each CR's approved verification tier and evidence. For T2, walk only the affected workflow steps using `sample create` at the needed phase and stop at the first human decision after the changed step. For T3, complete and record the full intake-to-release walkthrough. | The evidence and any owner-accepted tier exception are recorded in the test/review artifacts; no synthetic fixture decision is treated as a human approval. | Owner / stakeholder |
| 5 | Once steps 1-4 pass, request tracker approval with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.3.0 --plan docs/release/deployment-plan-1.3.0.md`. Review the captured baseline with `deploy list`, then ask the owner to approve the returned D-00x using `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"`. | A human-approved deployment request records the baseline; no publication is authorized by the request alone. | Owner |
| 6 | Run `python sdlc/tools/sdlc.py deploy check D-00x`. Confirm the local and remote `v1.3.0` tag is absent with `git tag --list v1.3.0` and `git ls-remote --tags origin refs/tags/v1.3.0`; verify the approved commit SHA and release notes. | Deployment check exits 0; tag is absent; release notes and commit SHA match the reviewed candidate. | Owner |
| 7 | Create an annotated tag on the verified commit with `git tag -a v1.3.0 -m "Release v1.3.0" <verified-commit>`, then push it with `git push origin v1.3.0`. Create a draft only with `gh release create v1.3.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.3.0" --notes-file docs/release/release-notes-1.3.0.md --draft --verify-tag`. Verify using `gh release view v1.3.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The tag points to the exact commit whose hosted workflow passed, and the draft is unpublished. Stop if the tag already exists or any SHA differs. | Owner |
| 8 | Review the draft. Publish it only after the owner separately confirms with `gh release edit v1.3.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the result with `python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "<verified publication URL and tag SHA>"`. | The release is public only after separate explicit confirmation; the tracker records the verified result. | Owner |

The candidate branch push and hosted CI run above have completed for commit
`89180adb3f096383734abe0635b3a257b18cf7dd`. The evidence update is not yet committed or covered by
hosted CI. No G4 request, deployment request, tag, draft, publication, or runtime deployment has
been executed. Do not publish until the final evidence commit passes CI and the human G4 and
deployment decisions are recorded. Publishing the draft is a separate explicit decision. No
runtime deployment is included.

## Smoke tests and health checks

- On the release commit, require both Python test commands, `python sdlc/tools/test_docs.py`,
  and `python sdlc/tools/sdlc.py validate` to complete successfully.
- Require the hosted `sdlc-governance.yml` run to pass on the exact commit SHA.
- Complete and record the evidence required by each approved CR verification tier before
  creating the tag or draft. Do not require a full walkthrough for a T1/T2 change.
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
