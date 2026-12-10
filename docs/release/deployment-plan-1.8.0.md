# Publication plan - v1.8.0 GitHub Release draft

Status: Draft; G4 and deployment approval pending
Deployment ID: Assigned by tracker after G4 | Window: No service outage or maintenance window | Owner: ScalableParimal

Requirements: REQ-049–REQ-052 | Baseline: BL-007

## Prerequisites (access, configuration, migrations, feature flags)

- Target: GitHub Release draft for v1.8.0 (`github-release`) in
  `ScalableParimal/SDLC-Framework`. This is publication only; no runtime service is deployed.
- The previous releases used GitHub Releases. Verify release/tag permissions before any
  publication action; never paste credentials into chat.
- A fresh G4 decision for CR-014 is required before requesting deployment. The existing G4
  approval applies to v1.7.0 only.
- Readiness evidence is in the [CR-014 review](../review/review-CR-014.md) and
  [T3 test report](../test/test-report-CR-014.md). Hosted governance run
  [48539098810](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48539098810)
  passed on implementation commit `16ab10df87bcb00a4d2b54cf363a32537bf497a4`. Re-run CI if
  the reviewed implementation candidate changes.
- Local evidence records 216 framework tests and 14 documentation tests passing. `validate`
  exits 0 with the legacy baseline-link warnings for D-001 and D-002.
- BL-007 is the approved baseline for REQ-049–REQ-052; confirm the baseline captured in the
  eventual deployment request. Do not infer or backdate it.
- No runtime migration, feature-flag change, service downtime or maintenance window is required.
- Keep the release unpublished if any check fails. Publish only after a separate explicit
  owner confirmation. Do not delete or retarget a tag without separate approval.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review this plan, [v1.8.0 release notes](release-notes-1.8.0.md), CR-014 review and test report; inspect the candidate diff. | Only reviewed CR-014 release content is included. | Owner |
| 2 | Run `python -m unittest discover -s sdlc/tools -p "test_*.py"`, `python sdlc/tools/sdlc.py validate`, `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`, and `git diff --check`. | Local checks pass; document D-001/D-002 warnings. | Owner |
| 3 | Verify hosted governance CI with `gh run view <run-id> --json headSha,conclusion,url`. | The run succeeds and its `headSha` matches the reviewed implementation candidate. Stop on failure or mismatch. | Owner |
| 4 | Run `python sdlc/tools/sdlc.py issues sync --dry-run`; show the full preview and obtain explicit authorization before any live sync. After fresh G4 approval, request deployment with `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.8.0 --plan docs/release/deployment-plan-1.8.0.md`. Review `deploy list` and confirm BL-007 is recorded. | A D-00x request captures the approved baseline; the request alone authorizes no release action. | Assistant / Owner |
| 5 | The owner reviews the plan and approves with `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"`. Run `python sdlc/tools/sdlc.py deploy check D-00x`. | A named human approval is recorded and the deployment check exits 0. | Owner |
| 6 | Immediately before tagging, verify `git tag --list v1.8.0` and `git ls-remote --tags origin refs/tags/v1.8.0` show no existing tag. Confirm the approved commit SHA and notes. | The tag is absent and the target SHA matches the approved, CI-verified commit. | Owner |
| 7 | Create the annotated tag with `git tag -a v1.8.0 -m "Release v1.8.0" <verified-commit>` and push with `git push origin v1.8.0`. Create an unpublished draft with `gh release create v1.8.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.8.0" --notes-file docs/release/release-notes-1.8.0.md --draft --verify-tag`. Verify with `gh release view v1.8.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The tag points to the exact approved commit and the release remains a draft. | Owner |
| 8 | Review the draft. Publish only after a separate explicit owner confirmation with `gh release edit v1.8.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the verified outcome with `python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "<verified publication URL and tag SHA>"`. | Publication occurs only after separate confirmation; tracker evidence records the URL and tag SHA. | Owner |

## Smoke tests and health checks

- Require the Python test suite, tracker validation and hosted governance CI on the final
  implementation candidate.
- Confirm the deployment request records BL-007 and `deploy check D-00x` exits 0.
- Verify the release is a draft and its tag resolves to the approved, CI-verified commit.
- There is no runtime service health endpoint for this publication-only release.

## Monitoring

No runtime service is deployed. Monitor the hosted workflow through completion and verify the
release page and tag after publication. The owner selects any further observation period based
on release downloads and issue activity.

## Rollback

| Trigger | Steps |
|---|---|
| A check fails or draft metadata is incorrect | Keep the release unpublished, correct the draft or candidate, and repeat the required checks. |
| A material issue is found after publication | Withdraw or supersede the release with a correction notice. Do not delete or retarget the tag without separate approval. |

## Communication

Share the GitHub Release URL and reviewed notes only after publication. Do not announce the
candidate as released while it is a draft or before the owner explicitly confirms publication.
