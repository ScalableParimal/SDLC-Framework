# Deployment plan - v1.16.0 to github-release

Status: Candidate plan; no deployment request or approval exists.
Deployment ID: To be assigned by the tracker | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-057, REQ-062, REQ-070, REQ-071 | Intended baseline: BL-021; confirm the baseline
recorded by the deployment request before execution.

## Prerequisites

- Fresh G4 approval for the v1.16.0 release candidate and a separate deployment approval are
  required. Existing G4 approval for CR-023 / BL-016 is not reused.
- The candidate version, CHANGELOG, release notes, and `sdlc/VERSION` must identify v1.16.0.
- The previously recorded candidate commit `958a2bbbf63a27324a7ee242b6fed56a454e6ba3` and
  hosted governance run [50008428751](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50008428751)
  predate CR-028 and BL-021; they do not verify this expanded candidate. A new reviewed commit
  and hosted governance result are required for the release candidate. The draft CR-028 PR commit
  `4fc79f068b5e4cbca7ce9c750a1df8f114f5215d` passed hosted governance run
  [50293927011](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50293927011) and
  the T-196 Windows/Linux APICM matrix in
  [run 50293927013](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50293927013).
  These results do not replace fresh CI on the exact final release candidate after G4 review.
- The GitHub Issues/Project sync preview currently has outstanding changes. The owner previously
  declined live synchronization; record it as pending unless the owner later authorizes it.
  Outstanding sync alone does not block a deployment request.
- Verify `gh` authentication and repository permissions at execution time. Do not copy
  credentials into this plan or chat.
- No runtime service, database migration, feature flag, endpoint, or maintenance window is
  expected for a GitHub Release.
- CR-024 and CR-026 remain approved but unbaselined and are outside this release's implementation
  scope. Their post-release G1 and successor-task work must remain separate.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Pending: complete release-readiness review and obtain fresh G4 approval. | The exact reviewed candidate and test report are approved. | Owner |
| 2 | Pending: `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.16.0 --plan docs/release/deployment-plan-1.16.0.md`. | Tracker assigns a deployment ID and records the latest approved baseline; verify it is BL-021. | Operator |
| 3 | Pending: owner runs `python sdlc\tools\sdlc.py deploy approve D-<id> --by "<name>"`. | Human deployment approval is recorded. | Owner |
| 4 | Pending: run `python sdlc\tools\sdlc.py deploy check D-<id>` and stop unless it exits 0. | The approved request is eligible for execution. | Operator |
| 5 | Pending after fresh G4, deployment approval, and hosted CI: `git tag -a v1.16.0 -m "Release v1.16.0" <reviewed-commit>`; `git push origin v1.16.0`; then `gh release create v1.16.0 docs/release/release-notes-1.16.0.md --repo ScalableParimal/SDLC-Framework --title "v1.16.0" --draft --verify-tag`. | The annotated tag and draft target the exact approved, CI-verified commit; the draft body matches the approved candidate notes. | Operator |
| 6 | Publish only after separate, explicit owner authorization; verify with `gh release view v1.16.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url,body`. | The public release metadata and body match the approved candidate. | Owner / Operator |
| 7 | Record the result with `python sdlc\tools\sdlc.py deploy record D-<id> --result succeeded --evidence "<release URL and verified checks>"`. | The tracker records the verified release outcome. | Operator |

## Smoke tests and health checks

Verify hosted governance on the candidate commit, the annotated tag target, release state, URL,
and release body. There is no runtime service or health endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata and hosted governance. Stop
if the tag, target SHA, approvals, CI result, or notes do not match.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag, or release metadata is missing or mismatched | Stop. Do not create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further publication changes. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a correction through change control. No runtime rollback applies. |

## Communication

No wider announcement is authorized. Confirm the audience and message with the owner before
making any announcement.
