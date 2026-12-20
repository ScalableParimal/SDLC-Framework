# Deployment plan - v1.17.0 to github-release

Status: Candidate plan; no deployment request or approval exists.
Deployment ID: To be assigned by the tracker | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-071 | Intended baseline: BL-022; confirm the baseline recorded by the
deployment request before execution.

## Prerequisites

- Fresh G4 approval for this exact v1.17.0 candidate and a separate deployment approval.
- Candidate metadata, CHANGELOG, release notes, guides, and `sdlc/VERSION` identify v1.17.0.
- The synthetic FR-02/FR-08 contradiction is now reproduced in an isolated test, but product
  intent and actual agent-session reuse remain unverified. Self-hosted sequential retrieval from
  owner-accepted records succeeded, but a simultaneous request fell back after a SQLite lock
  warning, and one stale-citation proposal awaits review. Assess these findings before requesting
  G4. NFR-04 remains deferred under CR-029; no token-savings claim.
- Hosted governance and the Windows/Linux APICM matrix passed on PR #346 head `a266daa`.
  Re-run and confirm checks on the exact reviewed candidate before G4.
- PR #346 currently targets `cr-023-deployment-supersession`, as selected by the owner.
  Draft PR #351 now proposes integrating that base into `release/R1.0-candidate`. GitHub
  compare reports 32 commits ahead, 0 behind, and 147 changed files; its governance check passed.
  The stack is broad and remains unmerged. Complete human review before deciding whether to merge
  it; only the draft PR was authorized.
- The GitHub Project synchronization is current as of 2026-12-19; run a fresh dry-run before
  any release gate or deployment request and obtain confirmation before applying changes.
- Verify `gh` authentication and repository permissions at execution time. Do not copy
  credentials into this plan or chat.
- No runtime service, database migration, feature flag, endpoint, or maintenance window is
  expected for a GitHub Release.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review the stale-citation proposal and concurrent SQLite-lock fallback; assess remaining agent-session evidence; complete human review and decide whether to merge draft PR #351; prepare the exact candidate and run hosted checks. | Evidence and integration decisions are recorded; hosted checks match the candidate SHA. | Team / Owner |
| 2 | Pending: complete release-readiness review and obtain fresh G4 approval. | The exact reviewed candidate and current test report are approved. | Owner |
| 3 | Pending: `python sdlc\tools\sdlc.py deploy request --env github-release --version 1.17.0 --plan docs/release/deployment-plan-1.17.0.md`. | Tracker assigns a deployment ID and records BL-022. | Operator |
| 4 | Pending: owner runs `python sdlc\tools\sdlc.py deploy approve D-<id> --by "<name>"`. | Human deployment approval is recorded. | Owner |
| 5 | Pending: run `python sdlc\tools\sdlc.py deploy check D-<id>` and stop unless it exits 0. | The deployment is eligible for execution. | Operator |
| 6 | Only after fresh G4, deployment approval, and candidate CI: create annotated tag `v1.17.0` and a draft GitHub Release using `docs/release/release-notes-1.17.0.md`. | Tag and draft target the exact approved, CI-verified commit. | Operator |
| 7 | Publish only after separate, explicit owner authorization; verify release tag, target commit, URL, and body. | Published metadata matches the approved candidate. | Owner / Operator |
| 8 | Record the result with `python sdlc\tools\sdlc.py deploy record D-<id> --result succeeded --evidence "<release URL and verified checks>"`. | Tracker records the verified release outcome. | Operator |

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
