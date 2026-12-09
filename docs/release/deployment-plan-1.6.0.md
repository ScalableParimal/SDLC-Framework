# Publication plan - v1.6.0 GitHub Release draft

Deployment ID: Assigned by tracker | Window: No service outage; publication only | Owner: ScalableParimal

Requirements: REQ-044–REQ-045 | Baseline: BL-005 is latest; verify the baseline captured on the deployment record

## Prerequisites (access, configuration, migrations, feature flags)

- Target: GitHub Release draft for v1.6.0 (`github-release`) in
  `ScalableParimal/SDLC-Framework`, using an annotated Git tag and the `gh` CLI. The owner
  confirmed this publication-only method; it deploys no runtime service.
- A fresh G4 review and human approval for v1.6.0 are required. The stored G4 approval is for
  v1.5.0 and does not authorize this release.
- Hosted governance CI must pass on the exact final reviewed commit. Run
  [48260217677](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48260217677)
  passed on commit `a0ed04833ed5c6833425bad022b3b85dcee61acf`; rerun it if the final
  reviewed release content changes.
- T2 verification for CR-012 is recorded in
  [test-report-CR-012.md](../test/test-report-CR-012.md): full suite, `validate`, focused
  walkthrough, installer preservation and hosted CI evidence.
- BL-005 is the latest approved requirements baseline. Confirm the deployment request records
  BL-005; do not infer or backdate a baseline.
- No runtime migration, feature flag change, service downtime or maintenance window is required.
- Use the authenticated GitHub CLI session and verify its required permissions before creating
  a tag or draft. Never paste credentials into chat.
- If any check fails, keep the release unpublished. After publication, withdraw or supersede a
  materially incorrect release; do not delete or retarget a tag without separate approval.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the v1.6.0 plan, notes, test report and review report. Run `git diff --check` and inspect the complete diff. | Only reviewed v1.6.0 release evidence is included. | Owner |
| 2 | Run the full suite, `validate`, traceability generation and hosted governance CI on the final reviewed commit. | Local and hosted checks pass; warnings are documented. | Owner |
| 3 | After the owner agrees with the Go recommendation, request G4 using the review and test evidence. The owner runs `gate approve G4 --by "<name>"`. | A fresh human G4 approval is recorded for v1.6.0; the v1.5.0 approval is not reused. | Owner |
| 4 | Run `issues sync --dry-run`; show the full preview and obtain explicit authorization before any live sync. Then request deployment with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.6.0 --plan docs/release/deployment-plan-1.6.0.md`. Review `deploy list` and confirm BL-005 is recorded. | A D-00x record captures the approved baseline; the request alone authorizes no release action. | Owner |
| 5 | The owner reviews the plan and approves with `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"`. Run `python sdlc/tools/sdlc.py deploy check D-00x`. | A named human approval is recorded and the deployment check exits 0. | Owner |
| 6 | Immediately before tagging, verify `git tag --list v1.6.0` and `git ls-remote --tags origin refs/tags/v1.6.0` show no existing tag. Confirm the approved commit SHA and release notes. | The tag is absent and the target SHA matches the approved, CI-verified commit. | Owner |
| 7 | Create the annotated tag with `git tag -a v1.6.0 -m "Release v1.6.0" <verified-commit>` and push with `git push origin v1.6.0`. Create an unpublished draft with `gh release create v1.6.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.6.0" --notes-file docs/release/release-notes-1.6.0.md --draft --verify-tag`. Verify with `gh release view v1.6.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The tag points to the exact reviewed commit and the release remains a draft. Stop if checks fail. | Owner |
| 8 | Review the draft. Publish only after separate explicit owner confirmation with `gh release edit v1.6.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the verified outcome with `python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "<verified publication URL and tag SHA>"`. | Publication occurs only after separate confirmation; tracker evidence records the published URL and tag SHA. | Owner |

## Smoke tests and health checks

- Require the Python test suite, documentation tests, tracker validation and traceability
  generation on the final release candidate.
- Require hosted governance CI to pass on the exact final reviewed commit.
- Confirm the deployment request records BL-005 and `deploy check D-00x` exits 0.
- Verify the release is a draft and `git rev-parse "v1.6.0^{commit}"` matches the approved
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
