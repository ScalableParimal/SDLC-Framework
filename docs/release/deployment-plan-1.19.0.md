# Deployment plan - v1.19.0

Status: Published and verified on 2026-12-22.
Environment: `github-release` | Method: GitHub Release with an annotated tag and reviewed draft.
Deployment ID: D-022 | Window: None required | Owner: Parimal Shere

Requirements: REQ-017, REQ-018, REQ-020, REQ-049, REQ-051, REQ-073–REQ-076 |
Recorded baseline: BL-024.

Candidate release commit: `3096607ff40d3507dc8ca80ec02a74b1969cfba1`.
[Hosted governance CI](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50986538359)
passed on this exact commit. The annotated tag for the
[published release](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.19.0)
resolves to that commit, and the published release body matches its release notes.

## Prerequisites

- The owner confirmed `github-release`, GitHub Release with an annotated tag, and no expected
  maintenance window on 2026-12-22. No separate announcement was authorized.
- Fresh G4 was approved by Parimal Shere on 2026-12-22 for the exact CR-031 review and test
  evidence.
- D-022 was requested through the SDLC CLI and records BL-024.
- Parimal Shere approved D-022; `deploy check D-022` exited 0 before publication.
- The candidate release commit `3096607ff40d3507dc8ca80ec02a74b1969cfba1` passed hosted
  governance CI. Do not tag an evidence commit that differs from this reviewed candidate.
- GitHub CLI authorization was available for the tag and release actions. No credentials were
  recorded in this plan or chat.
- No runtime service, database migration, or feature-flag change is expected from the approved
  CR-031 scope; recheck this against the final candidate.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the versioned release notes, test report, readiness review, changelog, and guide metadata. | Done: artifacts identify v1.19.0/BL-024; owner confirmed GitHub Release and no separate announcement. | Done |
| 2 | Run `python sdlc\tools\sdlc.py issues sync --dry-run` before requesting deployment. | Done: zero pending changes; 380 unchanged. | Done |
| 3 | Request deployment with `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.19.0 --plan docs/release/deployment-plan-1.19.0.md`. | Done: D-022 requested and linked to BL-024. | Done |
| 4 | Obtain human deployment approval and run `python sdlc\tools\sdlc.py deploy check D-022`. | Done: approval recorded and check exited 0 before publication. | Owner/assistant |
| 5 | After separate explicit authorization, create and push the annotated tag, verify its peeled commit, then create the draft release from the candidate release notes. | Done: tag target and draft title, tag and body verified. | Owner/assistant |
| 6 | Publish the verified draft only after explicit owner authorization. | Done: published release rechecked against the candidate and approved notes. | Owner/assistant |
| 7 | Record the observed deployment outcome, then preview any required GitHub Project sync. | Done: D-022 succeeded; post-record dry run had zero pending changes and 380 unchanged. | Done |

## Smoke tests and health checks

There is no runtime service or health endpoint for a GitHub Release. Verified: hosted governance
run 50986538359 passed on the exact candidate, `deploy check D-022` exited 0, the annotated tag
resolves to the candidate commit, and the published release body matches the approved notes.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata, tag target, approval
state, and CI results. Confirm the audience and message before any announcement.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag target, or release metadata is missing or mismatched | Stop. Do not create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further changes. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a correction through change control. No runtime rollback applies. |

## Communication

The owner confirmed GitHub Release only. No separate announcement was sent.
