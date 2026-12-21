# Deployment plan - v1.17.0 to github-release

Status: Candidate plan; no deployment request or approval exists.
Deployment ID: To be assigned by the tracker | Window: None required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-071 | Intended baseline: BL-022; confirm the baseline recorded by the
deployment request before execution.

## Prerequisites

- Fresh G4 approval for this exact v1.17.0 candidate and a separate deployment approval.
- Candidate metadata, CHANGELOG, release notes, guides, and `sdlc/VERSION` identify v1.17.0.
- Candidate `69b124e8a047ee2b44847ab4bd2bec531aad4d0d` is the merged `release/R1.0-candidate`
  commit containing PRs #351 and #346. Full local suite and all five hosted checks pass on this
  candidate; see the current test report.
- The owner accepted all six stale-evidence proposals. Actual Copilot-agent session reuse remains
  unverified and is a disclosed v1.17.0 limitation to be assessed during the first
  product-repository pilot. No agent-session reuse or token-savings claim is made. NFR-04 remains
  deferred under CR-029.
- The synthetic FR-02/FR-08 contradiction is isolated test evidence, not a resolution of product
  intent. BUG-013's transient SQLite-lock fallback was fixed and verified.
- The 2026-12-21 pre-G4 `issues sync --dry-run` on this candidate reported 343 unchanged and
  zero pending changes; no live sync was run. Repeat the dry-run before a deployment request if
  tracker state changes, and obtain confirmation before applying any changes.
- Verify `gh` authentication and repository permissions at execution time. Do not copy
  credentials into this plan or chat.
- No runtime service, database migration, feature flag, endpoint, or maintenance window is
  expected for a GitHub Release.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Complete release-readiness review for merged candidate `69b124e8a047ee2b44847ab4bd2bec531aad4d0d`. | Review and test reports identify the exact candidate; verification and accepted limitation are recorded. | Prepared; owner review pending |
| 2 | Pending owner agreement with the Go recommendation; then request fresh G4 for the exact review and test report. | Human G4 approval is recorded against these reviewed artifacts. | Owner / Operator |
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
