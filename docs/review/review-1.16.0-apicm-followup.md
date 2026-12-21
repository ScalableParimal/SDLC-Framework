# Review: v1.16.0 APICM follow-up candidate (2026-12-19)

Type: Release readiness
Scope: CR-028 candidate on draft PR #346, head `524b0ed5c3fffc2c92801f80f0854fc8addfb490`
Reviewer: AI (proposed) + human

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-028 | T2 | APICM changes shared assistant-facing workflow guidance. | [CR-028 test report](../test/test-report-CR-028.md), [T2 walkthrough record](../test/test-plan.md), T-210 follow-up review, current hosted checks on PR #346, current tracker validation and documentation status. | None recorded. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | [CR-028 test report](../test/test-report-CR-028.md), NFR-04 | The approved 30% median token-reduction target is not met. The conservative estimate is -47.5% and is not a same-model token measurement. No approved requirement change or owner risk acceptance permits treating this criterion as satisfied. | Meet the approved target with appropriate evidence, or use change control to revise the requirement and obtain the required human approval before release review. | Open; release blocker |
| 2 | High | `.sdlc/project.json`, G4 | The recorded G4 approval is for v1.15.0 documentation corrections, with artifacts for that scope. It does not cover CR-028 or this candidate. `gate check G4` status must not be treated as fresh release approval. | Complete a new review against the final candidate and request a fresh G4 decision only when all release criteria are met. | Open; release blocker |
| 3 | High | [deployment plan](../release/deployment-plan-1.16.0.md), GitHub release tag `v1.16.0` | The GitHub release `v1.16.0` is already published at commit `958a2bbbf63a27324a7ee242b6fed56a454e6ba3` (BL-018 / CR-025 scope). The current CR-028 candidate is at `524b0ed` and its plan calls for the same version with intended baseline BL-021. This is a version and baseline collision; the existing tag or published release must not be retargeted or overwritten. | Select a new candidate version and reconcile the deployment plan, release notes, changelog, and intended baseline before requesting release approval. | Open; release blocker |
| 4 | Medium | [release notes](../release/release-notes-1.16.0.md), [CHANGELOG](../../CHANGELOG.md) | The release notes say no separate BUG IDs are included, while the candidate changelog includes BUG-012. | Align the release notes with the approved candidate's actual fixes after its version and scope are settled. | Open |

## Release checklist

- [x] All tasks are done or cancelled in the CR-028 PR worktree (195 done, 15 cancelled).
- [x] Current test report and T2 walkthrough evidence exist; the enabled sample's path-only fallback and the accepted-index automated-test coverage are distinguished.
- [x] No open critical/high code finding remains for T-210; its follow-up code review recommends Go for that code change only.
- [x] Documentation status reports no missing task outcomes; tracker validation exits 0 with legacy D-001/D-002 baseline warnings.
- [ ] Approved NFR-04 exit criterion met or revised through approved change control.
- [ ] Fresh G4 review for the exact release candidate.
- [ ] Candidate version, baseline, changelog, and release notes are consistent and available for this release.
- [ ] Separate deployment approval and deployment checks completed.

## Verification observed

- `python sdlc/tools/sdlc.py validate`: exit 0; warnings remain for legacy D-001/D-002 baseline links.
- `python sdlc/tools/sdlc.py docs status`: enabled; no missing documentation outcomes.
- `git diff --check`: clean in the APICM PR worktree.
- `gh pr checks 346 --repo ScalableParimal/SDLC-Framework`: all five hosted checks passed (four APICM matrix jobs and SDLC governance).
- The PR remains open and draft. These checks do not constitute G4, deployment approval, or permission to publish.
- The test report records the local regression suites and synthetic enabled/disabled T2 walkthroughs. The enabled sample had no accepted-record index; accepted-record retrieval is covered separately by an automated test.

## Recommendation: No-go

NFR-04 remains unmet, the recorded G4 approval does not cover CR-028, and the proposed v1.16.0 candidate conflicts with an already-published v1.16.0 release and its BL-018 record. The release-note BUG-012 inconsistency also needs correction. No owner risk acceptance is recorded.

Do not request G4, create a deployment request, retarget the existing tag, merge, or publish on the basis of this review. Reconcile the requirement outcome and select a new candidate version/baseline first. This report is a readiness assessment only; it does not approve a gate, deployment, merge, or release.
