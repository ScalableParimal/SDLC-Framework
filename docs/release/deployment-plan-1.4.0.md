# Publication plan - v1.4.0 GitHub Release draft

Deployment ID: Assigned by tracker | Window: No service outage; create the unpublished draft only after deployment approval | Owner: ScalableParimal

Requirements: REQ-038 | Baseline: BL-003 is latest; verify the baseline captured on the deployment record

## Prerequisites (access, configuration, migrations, feature flags)

- Target: GitHub Release draft for v1.4.0 (`github-release`); no runtime service is deployed.
  The owner selected the same publication-only method used for v1.3.0. No ADR documents this
  release method.
- The tracker G4 approval is tied to v1.3.0 review artifacts. A fresh G4 review and human approval
  for v1.4.0 are required before requesting a deployment.
- The current source commit is `916c10f5ddc6649fe7589c306a840b67f3f1d429`. The v1.4.0 review
  artifacts are uncommitted; publish and run hosted governance CI on the exact final reviewed
  commit before requesting G4.
- Hosted governance CI passed on the current source commit (run 47982633824). Local v1.4.0
  review checks and CR-009 T2 evidence are recorded in the associated reports.
- BL-003 is the latest approved requirements baseline. Confirm the deployment request records
  BL-003; do not infer or backdate a baseline.
- Use the existing authenticated GitHub CLI session and verify its required permissions before
  creating a tag or draft. Never paste credentials into chat.
- The maintenance window is no service outage. If any check fails, keep the release unpublished.
  Correct an unpublished draft and repeat its checks. After publication, withdraw or supersede a
  materially incorrect release; do not delete or retarget a tag without separate approval.
- No v1.4.0 deployment request, deployment approval, tag, draft, or publication has been made.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the v1.4.0 plan, release notes, test report, and review report. Run `git diff --check` and inspect the complete diff. | Only reviewed v1.4.0 release evidence is included. | Owner |
| 2 | After explicit owner direction, commit and push the reviewed candidate. Run `python -m unittest discover -s sdlc/tools`, `python sdlc/tools/test_docs.py`, `python sdlc/tools/sdlc.py validate`, and `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`. | Local checks pass; only the documented legacy D-001/D-002 warnings remain. | Owner |
| 3 | Run `gh workflow run sdlc-governance.yml --ref release/R1.0-candidate`; inspect with `gh run view <run-id> --json headSha,conclusion,url`. | Hosted governance CI succeeds on the exact final reviewed commit. Stop on failure or a SHA mismatch. | Owner |
| 4 | Request and obtain the fresh v1.4.0 G4 decision using the reviewed artifacts. | G4 is approved for the v1.4.0 scope; the v1.3.0 approval is not reused. | Owner |
| 5 | Request the deployment with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.4.0 --plan docs/release/deployment-plan-1.4.0.md`. Review `python sdlc/tools/sdlc.py deploy list` and confirm the recorded baseline is BL-003. | A D-00x record captures the approved baseline; the request alone authorizes no release action. | Owner |
| 6 | The owner reviews the plan and approves the deployment using `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"`. Run `python sdlc/tools/sdlc.py deploy check D-00x`. | A named human approval is recorded and the deployment check exits 0. | Owner |
| 7 | Immediately before tagging, verify `git tag --list v1.4.0` and `git ls-remote --tags origin refs/tags/v1.4.0` show no existing tag. Confirm the approved commit SHA and release notes. | The tag is absent and the target SHA matches the approved, CI-verified commit. Stop on any mismatch. | Owner |
| 8 | Create the annotated tag with `git tag -a v1.4.0 -m "Release v1.4.0" <verified-commit>` and push it with `git push origin v1.4.0`. Create an unpublished draft with `gh release create v1.4.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.4.0" --notes-file docs/release/release-notes-1.4.0.md --draft --verify-tag`. Verify using `gh release view v1.4.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The tag points to the exact reviewed commit and the release remains a draft. Stop if checks fail. | Owner |
| 9 | Review the draft. Publish only after a separate explicit owner confirmation with `gh release edit v1.4.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the verified result with `python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "<verified publication URL and tag SHA>"`. | Publication occurs only after separate confirmation; tracker evidence records the published URL and tag SHA. | Owner |

## Smoke tests and health checks

- Require the Python test suite, focused documentation tests, tracker validation, and traceability
  generation to pass on the final release candidate.
- Require hosted governance CI to pass on the exact final reviewed commit.
- Confirm the deployment request records BL-003 and `deploy check D-00x` exits 0.
- Verify the release is a draft and `git rev-parse "v1.4.0^{commit}"` matches the approved CI
  commit before publication.
- There is no runtime service health endpoint for this publication-only release.

## Monitoring (what to watch, for how long)

No runtime service is deployed. Monitor the hosted workflow through completion and verify the
release page and tag after publication. The owner selects any further observation period based on
release downloads and issue activity.

## Rollback

| Trigger | Steps |
|---|---|
| A check fails or draft metadata is incorrect | Keep the release unpublished, correct the draft or candidate, and repeat the required checks. |
| A material issue is found after publication | Withdraw or supersede the release with a correction notice. Do not delete or retarget the tag without separate approval. |

## Communication

Share the GitHub Release URL and reviewed notes only after publication. Do not announce the
candidate as released while it is a draft or before the owner explicitly confirms publication.
