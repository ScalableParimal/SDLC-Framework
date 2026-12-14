# Deployment plan - v1.12.0 to github-release

Status: Succeeded; GitHub Release published.
Deployment ID: D-012 | Window: No service downtime | Owner: Parimal Shere

Requirements: REQ-065–REQ-067 | Requirement baseline: BL-012, verified in D-012.

## Prerequisites

- Target is a GitHub Release in `ScalableParimal/SDLC-Framework`, using the prior
  `github-release` draft-then-publish method.
- The owner confirmed v1.12.0, no service downtime, and GitHub authentication/permissions
  are available. Do not share credentials in chat.
- Candidate source commit is `71264f0fa582981f4dfd9fa88982121760bf0caa` on
  `release/R1.0-candidate`. Hosted governance run
  [49309489758](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49309489758)
  succeeded on that exact SHA. The Node.js 20 deprecation annotation is non-blocking.
- Any code or tracker-state change after the hosted-tested commit requires a new exact-SHA
  CI run and review. Evidence-only updates to the test/review/deployment documents are not
  changes to the tested source.
- Fresh G4 for CR-019 / BL-012 was approved by ScalableParimal at
  `2026-12-14T14:35:56+00:00`, as verified by `python -X utf8 sdlc\tools\sdlc.py status`.
  The earlier v1.11.0 / BL-011 approval was not reused.
- The owner-authorized syncs recorded all mappings and issue updates. The final
  `issues sync --dry-run` reported 0 pending changes and 270 unchanged.
- Confirm `gh` authentication and repository permissions at execution time.
- Rollback: stop on any mismatch. Do not retarget, delete or withdraw a published release
  or tag without separate explicit owner authorization.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review `docs/test/test-report-1.12.0.md`, `docs/review/review-1.12.0.md`, release notes and traceability for candidate commit `71264f0fa582981f4dfd9fa88982121760bf0caa`. | Exact candidate SHA identified. | Completed |
| 2 | Verify hosted governance run 49309489758 and inspect its conclusion and `headSha`. | Success on exact candidate SHA; test and review evidence updated. | Completed |
| 3 | Refresh `python -X utf8 sdlc\tools\sdlc.py issues sync --dry-run`. | Final preview is clean: 0 pending changes and 270 unchanged. | Completed |
| 4 | Verify the human G4 and D-012 approvals. | `deploy check D-012` exited 0; `deploy list` confirmed BL-012. | Completed |
| 5 | Create and push annotated tag `v1.12.0`, then verify its remote target with `git ls-remote --tags`. | The remote tag resolves to the approved and CI-verified SHA. | Completed |
| 6 | `gh release create v1.12.0 --draft --verify-tag --title "v1.12.0" --notes-file docs\release\release-notes-1.12.0.md`; verify draft metadata with `gh release view`. | [Draft](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/untagged-24d45cece68a3b79a4d8) verified with `isDraft=true`, the expected tag, and matching notes. | Completed |
| 7 | After separate owner authorization, publish with `gh release edit v1.12.0 --repo ScalableParimal/SDLC-Framework --draft=false --verify-tag`; verify `isDraft=false`, release URL and tag target. | Published as https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.12.0. Tag peels to `71264f0fa582981f4dfd9fa88982121760bf0caa`; hosted governance run 49309489758 succeeded on that SHA. | Completed |

The deployment remains approved, not succeeded. Step 7 requires separate explicit
publication authorization. Record success only after verifying the published release.

## Smoke tests and health checks

Verified `gh release view v1.12.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url`:
`tagName=v1.12.0`, `isDraft=false`, target `release/R1.0-candidate`, URL
https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.12.0. The remote
annotated tag peels to the approved candidate SHA. There is no runtime service or health
endpoint in this deployment.

## Monitoring

No service monitoring window applies. Verify hosted governance CI and release/tag metadata.

## Rollback

| Trigger | Steps |
|---|---|
| CI, tag, draft metadata or release notes do not match the reviewed candidate | Stop. Do not publish; report the mismatch and wait for owner direction. |
| Published release content or target is incorrect | Stop further release actions. Do not delete, retarget or withdraw the tag/release without separate explicit owner authorization. No runtime rollback applies. |

## Communication

Published release: https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.12.0
at candidate SHA `71264f0fa582981f4dfd9fa88982121760bf0caa`. Any wider announcement requires
separate owner direction.
