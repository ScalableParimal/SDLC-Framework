# Deployment plan - v1.21.0 to github-release

Status: Draft for owner review; no deployment approval or release action has been recorded.
Deployment ID: D-024 (to be confirmed from the tracker after request).
Environment: `github-release` | Method: annotated Git tag and GitHub Release draft.
Window: None (source-only release) | Owner: Parimal Shere.

Requirements: REQ-038, REQ-049, REQ-051, REQ-071, REQ-072.
Baseline: The tracker should record the latest approved baseline at request time; BL-030 is
currently approved and must be confirmed against the deployment record before execution.

## Prerequisites

- G4 is approved for the version-aligned v1.21.0 candidate; `python sdlc/tools/sdlc.py gate check G4`
  exited 0.
- Release tag target: candidate commit
  `430e87ab8243df7fe73d6e0fbbf081c021d215b3`. That commit has `sdlc/VERSION` set to `1.21.0`.
  The subsequent branch changes are tracker state and release-readiness evidence/review/test
  documents; they are not part of the release tag target.
- Hosted governance CI run [51344022912](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51344022912)
  passed on the exact candidate commit. The documented installer and documentation tests passed.
- The GitHub tag `v1.21.0` and release were not present when this plan was prepared. Recheck both
  immediately before creating either; stop if either already exists or points elsewhere.
- QA integration is disabled. No QA checks are selected for the deployment boundary; no QA
  evidence is claimed by this plan.
- GitHub authentication must be available through the configured CLI. Do not paste credentials
  into chat or store them in release artifacts.
- A fresh Project sync preview reported zero current changes and 421 unchanged items. Historical
  PS-001–PS-005 records still contain 71 unresolved actions; the G4 review records the owner's
  acceptance of that residual risk. The preview does not resolve or verify those historical
  postconditions. Re-run the preview before the deployment request and report its counts.
- Do not create or push a tag, create or publish a release, or otherwise mutate GitHub before the
  deployment is approved and `deploy check` exits 0.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Run `python sdlc/tools/sdlc.py issues sync --dry-run`, then `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.21.0 --plan docs/release/deployment-plan-1.21.0.md`. | Fresh sync counts are recorded; deployment request captures the approved baseline and plan path. | Assistant prepares; owner reviews |
| 2 | Owner runs `python sdlc/tools/sdlc.py deploy approve D-024 --by "Parimal Shere"`; then verify with `python sdlc/tools/sdlc.py deploy check D-024`. | Human approval is recorded and the check exits 0. No deployment action proceeds otherwise. | Owner |
| 3 | Recheck that the remote tag and release are absent; verify `git show 430e87ab8243df7fe73d6e0fbbf081c021d215b3:sdlc/VERSION` prints `1.21.0`. Create and push the annotated tag with `git tag -a v1.21.0 430e87ab8243df7fe73d6e0fbbf081c021d215b3 -m "v1.21.0"` and `git push origin refs/tags/v1.21.0`. | The annotated tag resolves to the exact approved candidate commit. Stop on any mismatch. | Assistant, after approval |
| 4 | Create the unpublished draft with `gh release create v1.21.0 --draft --verify-tag --title "v1.21.0" --notes-file docs/release/release-notes-1.21.0.md`. Inspect it with `gh release view v1.21.0 --json tagName,isDraft,url`. | The draft points to the approved tag and its body matches the reviewed release notes; it remains unpublished. | Assistant, after approval |
| 5 | Present the draft metadata and rendered notes to the owner for review. Publish only after the owner confirms the draft is correct and the deployment approval remains valid, using `gh release edit v1.21.0 --draft=false`. | The GitHub Release is published only after approval and draft review. | Owner reviews; assistant publishes |
| 6 | Verify the published release state and tag target; record the concise, redacted result with `python sdlc/tools/sdlc.py deploy record D-024 --result succeeded --evidence "<verified release URL, published state, and tag target>"`. | Release metadata and annotated tag match the plan; deployment outcome is recorded. | Assistant |

## Smoke tests and health checks

This is a source-only GitHub Release; no runtime service, endpoint, or application health probe
is expected. Verify the approved candidate commit, `sdlc/VERSION`, hosted governance CI result,
annotated tag target, release tag, release notes body, and final published state.

## Monitoring

No service monitoring window applies. Verify GitHub Release metadata, tag target, and tracker
outcome after publication. No separate announcement is proposed.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, deployment check, candidate version, tag target, or release metadata is missing or mismatched | Stop immediately; do not create or publish the release. Report the mismatch and wait for owner direction. |
| An unpublished draft is incorrect | Keep it unpublished; correct it only within the approved plan, then present it again for owner review. |
| Published release content or target is wrong | Stop further changes. Do not delete, retarget, or withdraw the published release or tag without separate explicit authorization. Propose a correction through change control. No runtime rollback applies. |

## Communication

No separate announcement is proposed, following the prior source-only release precedent. Confirm
audience and wording with the owner before sending any announcement.
