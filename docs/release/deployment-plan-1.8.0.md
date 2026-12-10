# Publication plan - v1.8.0 GitHub Release draft

Status: Published 2026-12-10
Deployment ID: D-008 | Window: No service outage or maintenance window | Owner: ScalableParimal

Requirements: REQ-049–REQ-052 | Baseline: BL-007

## Verified publication outcome

- D-008 succeeded; GitHub Release: https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.8.0
- Tag `v1.8.0` resolves to approved commit `d60eca1669c83e56d7c31b52466acd1034f93346`.
- GitHub reports `isDraft=false`; hosted governance CI run
  [48545499525](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48545499525)
  succeeded on the same commit.
- This is a GitHub Release only; no runtime service was deployed.

## Prerequisites (access, configuration, migrations, feature flags)

- Target: GitHub Release draft for v1.8.0 (`github-release`) in
  `ScalableParimal/SDLC-Framework`. This is publication only; no runtime service is deployed.
- The previous releases used GitHub Releases. Verify release/tag permissions before any
  publication action; never paste credentials into chat.
- G4 is approved for CR-014, and the tracker records a separate human approval for D-008.
- Readiness evidence is in the [CR-014 review](../review/review-CR-014.md) and
  [T3 test report](../test/test-report-CR-014.md). Hosted governance run
  [48541624318](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48541624318)
  passed on the earlier reviewed candidate `7164936d883092bc810b3c7f8d6db22ad0f24cc5`.
  Before tagging, verify a successful run on the exact commit selected for publication.
- Local evidence records 216 framework tests and 14 documentation tests passing. `validate`
  exits 0 with the legacy baseline-link warnings for D-001 and D-002.
- D-008 records BL-007, the approved baseline for REQ-049–REQ-052.
- No runtime migration, feature-flag change, service downtime or maintenance window is required.
- Keep the release unpublished if any check fails. Publish only after a separate explicit
  owner confirmation. Do not delete or retarget a tag without separate approval.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review this plan, [v1.8.0 release notes](release-notes-1.8.0.md), CR-014 review and test report; inspect the candidate diff. | Only reviewed CR-014 release content is included. | Owner |
| 2 | Run `python -m unittest discover -s sdlc/tools -p "test_*.py"`, `python sdlc/tools/sdlc.py validate`, `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`, and `git diff --check`. | Local checks pass; document D-001/D-002 warnings. | Owner |
| 3 | Verify hosted governance CI with `gh run view <run-id> --json headSha,conclusion,url`. | The run succeeds and its `headSha` matches the exact candidate to be tagged. Stop on failure or mismatch. | Owner |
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

Share the draft link privately for owner review. Share the public release URL and announce
the release only after the owner explicitly confirms publication and it is verified.
