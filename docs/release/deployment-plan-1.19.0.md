# Deployment plan - v1.19.0

Status: Draft; no deployment request or approval exists.
Proposed environment: `github-release` (confirm in the deployment workflow).
Deployment ID: Pending tracker request | Window: None expected for a GitHub Release; confirm
before deployment | Owner: Pending confirmation

Requirements: REQ-017, REQ-018, REQ-020, REQ-049, REQ-051, REQ-073–REQ-076 |
Baseline: BL-024 (verify from the deployment record; do not infer).

The implementation candidate commit `cb263c3f33828edb226f661dd1ee6aab01393f39` passed hosted
governance CI. The exact release commit and tag target are not yet selected; they must be
reviewed after release artifacts are finalized. This draft authorizes no GitHub write,
tag creation, or publication.

## Prerequisites

- Confirm the target environment, release method, owner, and communication audience.
- Obtain a fresh G4 approval for the exact CR-031 review and test evidence.
- Request the deployment through the SDLC CLI and verify the resulting deployment record
  captures BL-024.
- Obtain separate human deployment approval and confirm `deploy check` exits successfully.
- Verify the final release candidate commit and hosted governance result before any tag or
  release operation. Do not tag an evidence commit that differs from the reviewed candidate.
- Confirm GitHub access at execution time. Do not record credentials in this plan or chat.
- No runtime service, database migration, or feature-flag change is expected from the approved
  CR-031 scope; recheck this against the final candidate.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the versioned release notes, test report, readiness review, changelog, and guide metadata. | All artifacts identify v1.19.0 and BL-024; owner confirms release target and audience. | Owner/reviewer |
| 2 | Run `python sdlc\tools\sdlc.py issues sync --dry-run` before requesting deployment. | Show the complete preview; apply only after explicit per-run confirmation if changes are proposed. | Owner/assistant |
| 3 | Request deployment with `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.19.0 --plan docs/release/deployment-plan-1.19.0.md`. | Tracker creates a request linked to BL-024; verify the deployment record. | Owner |
| 4 | Approve the deployment in an interactive terminal and run `python sdlc\tools\sdlc.py deploy check <deployment-id>`. | Named human approval is recorded and the check exits 0. | Owner |
| 5 | After separate explicit authorization, create an annotated tag on the approved candidate and verify its peeled commit before creating a draft GitHub Release with `docs\release\release-notes-1.19.0.md`. | Draft tag and release point to the exact approved candidate; no publication occurs yet. | Owner |
| 6 | Review the draft title, tag, body, and target SHA; publish only after explicit owner authorization. | Published release matches the approved notes and candidate. | Owner |
| 7 | Record only the observed deployment outcome, then preview and confirm any required GitHub Project sync. | Tracker evidence and Project state match the verified release. | Owner/assistant |

## Smoke tests and health checks

There is no runtime service or health endpoint for a GitHub Release. Verify the hosted
governance result for the exact candidate, `deploy check`, the annotated tag target, release
state, and the published release-notes body.

## Monitoring

No service monitoring window applies. Verify GitHub release metadata, tag target, approval
state, and CI results. Confirm the audience and message before any announcement.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, CI, tag target, or release metadata is missing or mismatched | Stop. Do not create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further changes. Do not delete, retarget, or withdraw a published release or tag without separate explicit owner authorization. Propose a correction through change control. No runtime rollback applies. |

## Communication

No release announcement is authorized by this draft. Confirm the audience, channel, and message
with the owner before publication.
