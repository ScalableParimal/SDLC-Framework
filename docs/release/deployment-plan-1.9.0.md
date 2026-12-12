# Deployment plan - v1.9.0 to github-release

Status: Draft; no deployment request or approval exists
Deployment ID: Not assigned | Window: No service outage or maintenance window
Owner: ScalableParimal (review and approvals pending)

Requirements: REQ-053–REQ-055 | Baseline: Not yet recorded; after G4, verify the tracker
deployment request captures the latest approved baseline, expected to be BL-009.

## Prerequisites (access, configuration, migrations, feature flags)

- Target: GitHub Release draft for v1.9.0 in `ScalableParimal/SDLC-Framework`. This is
  publication only; no runtime service is deployed.
- The owner must review the candidate changelog, release notes, test report, review report, and
  this plan. Hosted governance run 48976535202 passed on reviewed source revision
  `5c2cad2c932240fa459bb6349d50657eef127d00`; the readiness documentation/evidence overlay is
  not covered by that run. The recorded G4 approval predates CR-015/CR-016 and must not be reused.
- Before a G4 or deployment request, run `python sdlc/tools/sdlc.py issues sync --dry-run`;
  show the complete preview and obtain explicit owner confirmation before applying any live
  sync changes.
- The owner must explicitly authorize candidate commit/push and hosted CI separately. Verify
  the successful governance workflow's `headSha` matches the reviewed candidate commit.
- Confirm release/tag permissions in advance. Do not paste credentials into chat.
- No runtime migration, feature-flag change, service downtime, or maintenance window is
  required.
- Keep the release unpublished if any prerequisite or check fails. Publication requires a
  separate explicit owner confirmation.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the v1.9.0 candidate artifacts and inspect the complete diff. | Owner confirms version, scope, notes, test evidence, review findings, and plan; no gate or deployment approval is implied. | Owner |
| 2 | After explicit authorization, commit and push the reviewed candidate; run the repository governance workflow. | A candidate commit is available and the hosted workflow completes successfully on that exact commit. | Owner |
| 3 | Verify the workflow with `gh run view <run-id> --json headSha,conclusion,url`. Run the required local checks and record exact results. | Hosted `conclusion` is successful and `headSha` matches the reviewed commit; local results are recorded in the versioned report. | Owner |
| 4 | Run `python sdlc/tools/sdlc.py validate`, `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`, and `python sdlc/tools/sdlc.py issues sync --dry-run`. Request G4 only after reviewing all evidence: `python sdlc/tools/sdlc.py gate request G4 --artifact docs/review/review-1.9.0.md --artifact docs/test/test-report-1.9.0.md --summary "v1.9.0 release readiness: Go"`. | Validation and traceability are current; any sync changes are owner-authorized; G4 is requested only if the review recommendation becomes Go. | Assistant / Owner |
| 5 | The owner makes a fresh G4 decision with `python sdlc/tools/sdlc.py gate approve G4 --by "<name>"`, then enter release phase and request deployment: `python sdlc/tools/sdlc.py phase release` and `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.9.0 --plan docs/release/deployment-plan-1.9.0.md`. | G4 is freshly approved; the tracker assigns the deployment ID and records the applicable baseline. Verify the record shows BL-009 before proceeding. | Owner / Assistant |
| 6 | The owner reviews the assigned deployment record and approves it with `python sdlc/tools/sdlc.py deploy approve <deployment-id> --by "<name>"`; run `python sdlc/tools/sdlc.py deploy check <deployment-id>`. | Named human approval is recorded and the deployment check exits 0. | Owner |
| 7 | Immediately before tagging, verify `git tag --list v1.9.0` and `git ls-remote --tags origin refs/tags/v1.9.0` show no existing tag. Confirm the approved commit SHA and release notes. Create the annotated tag and push it only after confirming the approved commit. | The tag is absent beforehand and points to the exact approved, CI-verified commit. | Owner |
| 8 | Create an unpublished draft with `gh release create v1.9.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.9.0" --notes-file docs/release/release-notes-1.9.0.md --draft --verify-tag`. Verify with `gh release view v1.9.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url`. | The release is a draft with the verified tag and remains unpublished for owner review. | Owner |
| 9 | Publish only after a separate explicit owner confirmation with `gh release edit v1.9.0 --repo ScalableParimal/SDLC-Framework --draft=false`. Record the verified outcome with `python sdlc/tools/sdlc.py deploy record <deployment-id> --result succeeded --evidence "<verified publication URL and tag SHA>"`. | Publication occurs only after separate confirmation; tracker evidence records the release URL and tag SHA. | Owner |

## Smoke tests and health checks

- Require the tracker and documentation suites, tracker validation, traceability, whitespace
  checks, and hosted governance CI on the final reviewed commit.
- Verify the hosted workflow `headSha` equals the commit selected for the tag.
- Confirm the deployment request records BL-009 and `deploy check <deployment-id>` exits 0.
- Verify the GitHub Release remains a draft until separate publication confirmation.
- There is no runtime service health endpoint for this publication-only release.

## Monitoring (what to watch, for how long)

No runtime service is deployed. Monitor the hosted workflow through completion and verify the
release page and tag after publication. The owner selects any further observation period based
on release downloads and issue activity.

## Rollback

| Trigger | Steps |
|---|---|
| A check fails or draft metadata is incorrect | Keep the release unpublished, correct the draft or candidate, and repeat the required checks. |
| A material issue is found after publication | Withdraw or supersede the release with a correction notice. Do not delete or retarget the tag without separate approval. |

## Communication

Share the draft link privately for owner review. Share the public release URL and announce the
release only after the owner explicitly confirms publication and it is verified.
