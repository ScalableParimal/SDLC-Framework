# Publication plan - v1.5.0 GitHub Release draft

Deployment ID: Assigned by tracker | Window: No service outage; create the unpublished draft only after deployment approval | Owner: ScalableParimal

Requirements: REQ-039–REQ-043 | Baseline: BL-004 is latest; verify the baseline captured on the deployment record

## Prerequisites (access, configuration, migrations, feature flags)

- Target: GitHub Release draft for v1.5.0 (`github-release`); no runtime service is deployed.
  The owner selected the same publication-only method used for prior releases.
- A fresh G4 review and human approval for v1.5.0 are required. The stored G4 approval is for
  v1.4.0 and does not authorize this release.
- Hosted governance CI must pass on the exact final reviewed commit. The existing run
  [48047899511](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48047899511)
  passed on review-package commit `5a1ef4c220508f53ee1984f71fd0d5fcbe13f892`; rerun it if the
  final reviewed release content changes.
- The local test report records T3 evidence for CR-010/CR-011. Run the full suite, documentation
  tests, `validate`, traceability generation, and `git diff --check` on the final candidate.
- BL-004 is the latest approved requirements baseline. Confirm the deployment request records
  BL-004; do not infer or backdate a baseline.
- No runtime migration, feature flag change, or service downtime is required. UX remains off by
  default for adopters.
- Use the authenticated GitHub CLI session and verify its required permissions before creating
  a tag or draft. Never paste credentials into chat.
- If any check fails, keep the release unpublished. After publication, withdraw or supersede a
  materially incorrect release; do not delete or retarget a tag without separate approval.
- No v1.5.0 deployment request, deployment approval, tag, draft, or publication has been made.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the v1.5.0 plan, notes, test report and review report. Run `git diff --check` and inspect the complete diff. | Only reviewed v1.5.0 release evidence is included. | Owner |
| 2 | After explicit owner direction, commit and push the reviewed candidate. Run `python -m unittest discover -s sdlc/tools`, `python sdlc/tools/test_docs.py`, `python sdlc/tools/sdlc.py validate`, and `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`. | Local checks pass; only the documented legacy D-001/D-002 warnings remain. | Owner |
| 3 | Run `gh workflow run sdlc-governance.yml --ref release/R1.0-candidate`; inspect with `gh run view <run-id> --json headSha,conclusion,url`. | Hosted governance CI succeeds on the exact final reviewed commit. Stop on failure or a SHA mismatch. | Owner |
| 4 | After a Go review and owner agreement, request G4 with the reviewed test, review and release artifacts. The owner runs `gate approve G4 --by "<name>"`. | A fresh human G4 approval is recorded for v1.5.0; the v1.4.0 approval is not reused. | Owner |
| 5 | Run `issues sync --dry-run` before the deployment request; show the full preview and obtain explicit authorization before any live sync. Then request deployment with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.5.0 --plan docs/release/deployment-plan-1.5.0.md`. Review `deploy list` and confirm BL-004 is recorded. | A D-00x record captures the approved baseline; the request alone authorizes no release action. | Owner |
| 6 | The owner reviews the plan and approves with `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"`. Run `python sdlc/tools/sdlc.py deploy check D-00x`. | A named human approval is recorded and the deployment check exits 0. | Owner |
| 7 | Immediately before tagging, verify `git tag --list v1.5.0` and `git ls-remote --tags origin refs/tags/v1.5.0` show no existing tag. Confirm the approved commit SHA and release notes. | The tag is absent and the target SHA matches the approved, CI-verified commit. Stop on any mismatch. | Owner |
| 8 | Create the annotated tag with `git tag -a v1.5.0 -m "Release v1.5.0" <verified-commit>` and push with `git push origin v1.5.0`. Create an unpublished draft with `gh release create v1.5.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.5.0" --notes-file docs/release/release-notes-1.5.0.md --draft --verify-tag`. Verify with `gh release view v1.5.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The tag points to the exact reviewed commit and the release remains a draft. Stop if checks fail. | Owner |
| 9 | Review the draft. Publish only after a separate explicit owner confirmation with `gh release edit v1.5.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the verified outcome with `python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "<verified publication URL and tag SHA>"`. | Publication occurs only after separate confirmation; tracker evidence records the published URL and tag SHA. | Owner |

## Smoke tests and health checks

- Require the Python test suite, focused documentation tests, tracker validation, and traceability
  generation to pass on the final release candidate.
- Require hosted governance CI to pass on the exact final reviewed commit.
- Confirm the deployment request records BL-004 and `deploy check D-00x` exits 0.
- Verify the release is a draft and `git rev-parse "v1.5.0^{commit}"` matches the approved CI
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
