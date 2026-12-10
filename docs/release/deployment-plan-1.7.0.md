# Publication plan - v1.7.0 GitHub Release draft

Deployment ID: Assigned by tracker | Window: No service outage; no scheduled maintenance window | Owner: ScalableParimal

Requirements: REQ-046–REQ-048 | Baseline: BL-006 is expected; verify the baseline captured on the deployment record

## Prerequisites (access, configuration, migrations, feature flags)

- Target: GitHub Release draft for v1.7.0 (`github-release`) in
  `ScalableParimal/SDLC-Framework`. This is publication only; no runtime service is deployed.
- The owner selected the GitHub Release method, no scheduled window, and the rollback expectations
  below. Existing authenticated `gh` CLI access is intended; verify release/tag permissions before
  creating a tag or draft. Never paste credentials into chat.
- The tracker records G4 approved for CR-013. Verify with `python sdlc/tools/sdlc.py gate check G4`
  before requesting deployment.
- The [CR-013 review](../review/review-CR-013.md) and
  [T3 test report](../test/test-report-CR-013.md) provide readiness evidence. Hosted governance
  run [48490520631](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48490520631)
  passed on implementation commit `71a9445`; rerun governance CI on the exact final v1.7.0
  candidate commit after the release notes and plan are included.
- Local evidence records 205 framework tests and 14 documentation tests passing. `validate`
  exits 0 with legacy baseline-link warnings D-001 and D-002.
- BL-006 is expected to be the latest approved requirements baseline for REQ-046–REQ-048. Confirm
  the baseline captured by the deployment request with `deploy list`; do not infer or backdate it.
- No runtime migration, feature-flag change, service downtime, or maintenance window is required.
- Keep the release unpublished if any check fails. Create the tag and draft only after the
  deployment receives human approval and `deploy check` exits 0. Publish the draft only after a
  separate explicit owner confirmation.
- If a check fails, keep the release unpublished. If a material issue is found after publication,
  withdraw or supersede the release. Do not delete or retarget a tag without separate approval.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review this plan, [v1.7.0 release notes](release-notes-1.7.0.md), CR-013 review and test report; inspect the full candidate diff. | Only reviewed CR-013 release content is included. | Owner |
| 2 | Run `python -m unittest discover -s sdlc/tools -p "test_*.py"`, `python -m unittest discover -s sdlc/tools -p test_docs.py`, `python sdlc/tools/sdlc.py validate`, `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`, and `git diff --check`. | Local checks pass; document any existing D-001/D-002 warnings. | Owner |
| 3 | Run hosted governance CI on the exact final v1.7.0 candidate commit and verify its `headSha` with `gh run view <run-id> --json headSha,conclusion,url`. | CI succeeds on the reviewed candidate commit. Stop on failure or a SHA mismatch. | Owner |
| 4 | Run `python sdlc/tools/sdlc.py issues sync --dry-run`; show the full preview and obtain explicit authorization before any live sync. Then request deployment with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.7.0 --plan docs/release/deployment-plan-1.7.0.md`. Review `deploy list` and confirm BL-006 is recorded. | A D-00x request captures the approved baseline; the request alone authorizes no release action. | Assistant / Owner |
| 5 | The owner reviews the plan and approves with `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"`. Run `python sdlc/tools/sdlc.py deploy check D-00x`. | A named human approval is recorded and the deployment check exits 0. | Owner |
| 6 | Immediately before tagging, verify `git tag --list v1.7.0` and `git ls-remote --tags origin refs/tags/v1.7.0` show no existing tag. Confirm the approved commit SHA and notes. | The tag is absent and the target SHA matches the approved, CI-verified commit. | Owner |
| 7 | Create the annotated tag with `git tag -a v1.7.0 -m "Release v1.7.0" <verified-commit>` and push with `git push origin v1.7.0`. Create an unpublished draft with `gh release create v1.7.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.7.0" --notes-file docs/release/release-notes-1.7.0.md --draft --verify-tag`. Verify with `gh release view v1.7.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The tag points to the exact reviewed commit and the release remains a draft. Stop if checks fail. | Owner |
| 8 | Review the draft. Publish only after a separate explicit owner confirmation with `gh release edit v1.7.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the verified outcome with `python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "<verified publication URL and tag SHA>"`. | Publication occurs only after separate confirmation; tracker evidence records the published URL and tag SHA. | Owner |

## Smoke tests and health checks

- Require the Python test suite, documentation tests, tracker validation and hosted governance CI
  on the final candidate commit.
- Confirm the deployment request records BL-006 and `deploy check D-00x` exits 0.
- Verify the release is a draft and `git rev-parse "v1.7.0^{commit}"` matches the approved,
  CI-verified commit before publication.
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
