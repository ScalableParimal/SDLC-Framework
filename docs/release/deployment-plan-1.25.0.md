# Deployment plan - v1.25.0 to github-release

Status: D-025 succeeded. [v1.25.0](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.25.0)
was published on 2026-12-24 at 08:53:37 UTC and is marked Latest. The published body matched the
release notes, and the annotated tag resolves to the approved candidate e2f89ba. No v1.22.0–v1.24.0 tags or
releases were created.
Deployment ID: D-025.
Environment: `github-release` | Method: annotated Git tag and GitHub Release draft.
Window: None (source-only release) | Owner: Parimal Shere.

Scope: all of [CR-038](../requirements/changes/CR-038.md), milestones M1–M4. The held v1.22.0,
v1.23.0 and v1.24.0 candidates are included and do **not** get their own tags or releases.
Requirements: REQ-077, REQ-078, REQ-079, REQ-080, REQ-081, plus the related REQ-023, REQ-026,
REQ-028 and REQ-072.
Baseline to verify: BL-031. The tracker records the latest approved baseline on the request;
confirm it with `deploy list`.

## Prerequisites

- G4 is approved for v1.25.0 by Parimal Shere (2026-12-24T08:36:37Z), with artifacts
  [review-1.25.0.md](../review/review-1.25.0.md),
  [test-report-1.25.0.md](../test/test-report-1.25.0.md) and the G4 evidence packet.
  `python sdlc/tools/sdlc.py gate check G4` exited 0.
- Release tag target: candidate commit `e2f89baa6abac692f8edb979d191a478615af5db`, where
  `sdlc/VERSION` is `1.25.0`.
  - The later branch commits (`a833994`, `c4cd994` and the tracker update for this plan) change
    only tracker state and review, release or traceability documents.
  - Those commits are not part of the tag target.
- Hosted governance CI run
  [51543418591](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51543418591)
  passed on the exact candidate commit.
- When this plan was prepared, the tags `v1.22.0`–`v1.25.0` and release `v1.25.0` did not exist.
  Recheck immediately before creating either, and stop if one exists or points elsewhere.
- GitHub approval evidence is disabled, so tracker typed-confirmation approval applies.
- QA integration is disabled and no deployment-boundary checks are selected, so no QA evidence
  is claimed.
- GitHub authentication must be available through the configured CLI. Do not paste credentials
  into chat or store them in release artifacts.
- The G4 Project sync preview reported zero changes, with 458 unchanged.
  - Historical PS-001 to PS-006 still hold 114 unresolved actions. The owner accepted that
    residual risk in the G4 review.
  - Re-run the preview before the deployment request.
- Do not create or push a tag, create or publish a release, or change anything else on GitHub
  until the deployment is approved and `deploy check` exits 0.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Run `python sdlc/tools/sdlc.py issues sync --dry-run`, then `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.25.0 --plan docs/release/deployment-plan-1.25.0.md`. | Fresh sync counts are recorded. The request captures the approved baseline and the plan path. | Assistant prepares; owner reviews |
| 2 | Owner runs `python sdlc/tools/sdlc.py deploy approve D-025 --by "Parimal Shere"`. Then verify with `python sdlc/tools/sdlc.py deploy check D-025`. | Human approval is recorded and the check exits 0. Nothing proceeds otherwise. | Owner |
| 3 | Recheck that the remote tag and release are absent, and that `git show e2f89baa6abac692f8edb979d191a478615af5db:sdlc/VERSION` prints `1.25.0`. Then run `git tag -a v1.25.0 e2f89baa6abac692f8edb979d191a478615af5db -m "v1.25.0"` and `git push origin refs/tags/v1.25.0`. | The annotated tag resolves to the approved candidate commit. Stop on any mismatch. | Assistant, after approval |
| 4 | Create an unpublished draft with `gh release create v1.25.0 --draft --verify-tag --title "v1.25.0" --notes-file docs/release/release-notes-1.25.0.md`. Inspect it with `gh release view v1.25.0 --json tagName,isDraft,url`. | The draft points to the approved tag, its body matches the reviewed release notes, and it stays unpublished. | Assistant, after approval |
| 5 | Show the owner the draft metadata and notes. Publish with `gh release edit v1.25.0 --draft=false` only after the owner confirms the draft and the deployment approval is still valid. | The release is published only after approval and draft review. It becomes Latest. | Owner reviews; assistant publishes |
| 6 | Verify the published state and tag target. Record the result with `python sdlc/tools/sdlc.py deploy record D-025 --result succeeded --evidence "<verified release URL, published state, tag target>"`. Then run the sync dry-run and apply only after confirmation. | The release and tag match the plan, and the outcome is recorded and synced. | Assistant |

`deploy request` assigned D-025 and recorded baseline BL-031. The pre-request sync preview reported zero changes, with 458 unchanged.

## Smoke tests and health checks

This is a source-only GitHub Release, so there is no runtime service, endpoint or health probe.
Verify:
- the candidate commit and its `sdlc/VERSION`;
- the hosted CI result on that commit;
- the annotated tag target;
- the release tag and the release notes body;
- the final published (non-draft) state.

## Monitoring

No service monitoring window applies. After publication, verify the GitHub Release metadata, the
tag target and the tracker outcome.

## Rollback

| Trigger | Steps |
|---|---|
| G4, deployment approval, deployment check, candidate version, tag target or release metadata is missing or mismatched | Stop immediately and do not create or publish the release. Report the mismatch and wait for owner direction. |
| An unpublished draft is incorrect | Keep it unpublished. Correct it only within the approved plan, then present it again for owner review. |
| Published release content or target is wrong | Stop further changes. Do not delete, retarget or withdraw the published release or tag without separate explicit authorization. Propose a correction through change control. No runtime rollback applies. |

## Communication

No separate announcement is proposed, following the earlier source-only releases. Confirm the
audience and wording with the owner before sending any announcement.
