# Deployment plan - v1.18.0 to github-release

Status: Published and verified on 2026-12-21 | Deployment ID: D-021
Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052, REQ-072 |
Recorded baseline: BL-023.

Release: [v1.18.0 on GitHub](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.18.0).
The remote annotated tag resolves to `7c7e07e10e73008152f2ea43f2e7423fd9eea1d9`;
the published release body matches the notes in that commit.

## Prerequisites

- The owner confirmed `github-release`, version `1.18.0`, GitHub Release method, no maintenance
  window, and the D-020 correction policy.
- `baseline list` and `baseline show BL-023` report CR-030 baselined in BL-023. Verify the
  baseline recorded by the eventual deployment request; do not infer or edit the snapshot.
- The reviewed tag candidate is `7c7e07e10e73008152f2ea43f2e7423fd9eea1d9` on
  `release/R1.0-candidate`. Its framework version is `1.18.0`. APICM CI run 50835074082 and
  SDLC governance run 50835074668 passed on this exact SHA. Do not tag a later evidence commit.
- Fresh G4 for this exact release review was approved by Parimal Shere at
  `2026-12-21T15:35:52+00:00`. The approval remains separate from deployment approval.
- The owner-approved restricted pilot keeps verification on per-run consent and leaves reusable
  Sandbox grants and custom VS Code auto-approval disabled. No successful Windows Sandbox runtime
  session or active VS Code harness/settings scope was verified.
- No v1.18.0 tag or GitHub Release existed when checked. Recheck immediately before publication.
- No runtime service, endpoint, database migration, feature flag, or maintenance window applies.
- Verify `gh auth status` and repository permissions at execution time. Never include credentials
  in this plan or chat.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the versioned release notes, test report, readiness review, changelog, and guide metadata. | Candidate documents agree on v1.18.0, BL-023, restricted-pilot limits, and tag candidate `7c7e07e10e73008152f2ea43f2e7423fd9eea1d9`. | Done |
| 2 | Run `python sdlc\tools\sdlc.py issues sync --dry-run` before the deployment request; apply only after explicit confirmation if a preview reports changes. | Dry run reported zero changes; no live sync was needed. | Done |
| 3 | Request G4 with `python sdlc\tools\sdlc.py gate request G4 --artifact docs/review/review-1.18.0.md --artifact docs/test/test-report-1.18.0.md --summary "v1.18.0 restricted-pilot release readiness: Go (7c7e07e10e73008152f2ea43f2e7423fd9eea1d9)"`. | Fresh G4 request references the reviewed v1.18.0 artifacts. | Done |
| 4 | Owner approves G4 in an interactive terminal after reviewing both artifacts. | G4 approval recorded for the reviewed artifacts. | Done — Parimal Shere, `2026-12-21T15:35:52+00:00` |
| 5 | Run `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.18.0 --plan docs/release/deployment-plan-1.18.0.md`; inspect the created deployment record and its baseline. | Tracker creates a deployment request; verify its baseline is BL-023. | Done — D-021 |
| 6 | After the deployment request, run `python sdlc\tools\sdlc.py issues sync --dry-run`; show any non-zero changes and apply only after explicit confirmation. | Preview is recorded; no live sync without owner confirmation. | Done — zero changes |
| 7 | Owner reviews the plan and runs `python sdlc\tools\sdlc.py deploy approve D-021 --by "Parimal Shere"` in an interactive terminal. | Separate deployment-specific human approval is recorded. | Approved by owner |
| 8 | Run `python sdlc\tools\sdlc.py deploy check D-021`. | Exit 0 before any release publication. | Done — exit 0 |
| 9 | After explicit authorization, create and push the annotated tag with `git tag -a v1.18.0 7c7e07e10e73008152f2ea43f2e7423fd9eea1d9 -m "v1.18.0"` and `git push origin refs/tags/v1.18.0`. Verify the peeled commit with `git ls-remote --tags origin 'refs/tags/v1.18.0^{}'` before creating the draft with `gh release create v1.18.0 --verify-tag --draft --title "v1.18.0" --notes-file docs\release\release-notes-1.18.0.md`. | Remote annotated tag resolves to the approved, CI-verified commit. The approved notes are the release body, not an uploaded asset. | Done — authorized and verified |
| 10 | Verify the draft via `gh release view v1.18.0 --json name,tagName,url,isDraft,body` and compare the body against the notes stored in the tagged commit. After explicit publication authorization, run `gh release edit v1.18.0 --draft=false` and recheck the release and peeled tag. | Draft content is correct before publication; final release is not a draft and still points to the reviewed commit. | Done — authorized and verified |
| 11 | After owner-authorized publication and verification, run `python sdlc\tools\sdlc.py deploy record D-021 --result succeeded --evidence "<release URL, tag target SHA, and verified CI/release checks>"`. Preview GitHub Project sync and apply only with explicit confirmation. | Tracker records only the observed outcome. | Done — succeeded; dry run had zero changes |

## Smoke tests and health checks

There is no runtime service or health endpoint for a GitHub Release. Use the hosted APICM and
governance checks on the exact reviewed code SHA, `deploy check`, and post-publication
verification of the annotated tag target, release state, and release-notes body.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata, tag target, approval state,
and CI results after publication. No wider announcement is authorized; confirm audience and
message with the owner.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag target, or release metadata is missing or mismatched | Stop. Do not create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further publication changes. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a correction through change control. No runtime rollback applies. |
