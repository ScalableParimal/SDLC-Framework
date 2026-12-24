# Deployment plan - v1.25.1 to github-release

Status: D-026 succeeded. [v1.25.1](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.25.1)
was published on 2026-12-24 at 12:03:48 UTC and is marked Latest. The published body matched the
release notes, and the annotated tag (dc74b77) resolves to the approved candidate 6f52ed4.
Deployment ID: D-026.
Environment: `github-release` | Method: annotated Git tag and GitHub Release draft.
Window: None (source-only patch release) | Owner: Parimal Shere.

Scope: patch release for two bug fixes:
- [BUG-015](../test/bugs/BUG-015-apicm-retarget-moved-citation.md) (T-298): APICM can now retarget
  a record whose cited symbol moved to another module behind a re-export.
- [BUG-016](../test/bugs/BUG-016-cli-cp1252-output-crash.md) (T-299): the CLI no longer crashes
  when it prints to a console that can't encode some characters, such as cp1252.

There are no requirement or design changes. Baseline to verify: BL-031. Confirm it with
`deploy list` after the request.

## Prerequisites

- G4 is approved for v1.25.1 by Parimal Shere (2026-12-24T11:57:34Z), with artifacts
  [review-1.25.1.md](../review/review-1.25.1.md),
  [test-report-1.25.1.md](../test/test-report-1.25.1.md) and the G4 evidence packet.
  `python sdlc/tools/sdlc.py gate check G4` reported `approved`.
- Release tag target: candidate commit `6f52ed4ea854dd471a137e957426c0d76eb18f32`, where
  `sdlc/VERSION` is `1.25.1`.
  - Later branch commits change only tracker state and files under `docs/` (19 files, none
    outside `docs/` or `.sdlc/`).
  - Those commits are not part of the tag target.
- Hosted CI runs
  [51577625658](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51577625658) and
  [51577632034](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51577632034)
  passed on the exact candidate commit.
- When this plan was prepared, tag `v1.25.1` and release `v1.25.1` did not exist. Recheck
  immediately before creating either, and stop if one exists or points elsewhere.
- GitHub approval evidence is disabled, so tracker typed-confirmation approval applies.
- QA integration is disabled and no deployment-boundary checks are selected, so no QA evidence
  is claimed.
- APICM: 72 current records, 0 invalid, 0 pending proposals, and no active requirement without
  accepted knowledge. APICM is advisory and does not block deployment.
- The owner accepted the pending sync records PS-001 to PS-008 as residual risk in the G4 review.
  Re-run the sync preview before the deployment request.
- GitHub authentication must be available through the configured CLI. Do not paste credentials
  into chat or store them in release artifacts.
- Do not create or push a tag, create or publish a release, or change anything else on GitHub
  until the deployment is approved and `deploy check` exits 0.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Run `python sdlc/tools/sdlc.py issues sync --dry-run`, then `python sdlc/tools/sdlc.py deploy request --env github-release --version 1.25.1 --plan docs/release/deployment-plan-1.25.1.md`. | Fresh sync counts are recorded. The request captures the approved baseline and the plan path. | Assistant prepares; owner reviews |
| 2 | Owner runs `python sdlc/tools/sdlc.py deploy approve D-026 --by "Parimal Shere"`. Then verify with `python sdlc/tools/sdlc.py deploy check D-026`. | Human approval is recorded and the check exits 0. Nothing proceeds otherwise. | Owner |
| 3 | Recheck that the remote tag and release are absent, and that `git show 6f52ed4ea854dd471a137e957426c0d76eb18f32:sdlc/VERSION` prints `1.25.1`. Then run `git tag -a v1.25.1 6f52ed4ea854dd471a137e957426c0d76eb18f32 -m "v1.25.1"` and `git push origin refs/tags/v1.25.1`. | The annotated tag resolves to the approved candidate commit. Stop on any mismatch. | Assistant, after approval |
| 4 | Create an unpublished draft with `gh release create v1.25.1 --draft --verify-tag --title "v1.25.1" --notes-file docs/release/release-notes-1.25.1.md`. Inspect it with `gh release view v1.25.1 --json tagName,isDraft,url`. | The draft points to the approved tag, its body matches the reviewed release notes, and it stays unpublished. | Assistant, after approval |
| 5 | Publish with `gh release edit v1.25.1 --draft=false`, only after the owner confirms the draft and while the deployment approval is still valid. | The release is published only after approval and draft review. It becomes Latest. | Owner reviews; assistant publishes |
| 6 | Verify the published state and tag target. Record the result with `python sdlc/tools/sdlc.py deploy record D-026 --result succeeded --evidence "<verified release URL, published state, tag target>"`. Then run the sync dry-run and apply only after confirmation. | The release and tag match the plan, and the outcome is recorded and synced. | Assistant |

`deploy request` assigned D-026 and recorded baseline BL-031. The pre-request sync preview
reported zero changes, with 460 unchanged.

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
