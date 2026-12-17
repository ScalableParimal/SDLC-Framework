# Deployment plan - v1.15.0 release-notes correction to github-release

Status: D-019 requested; separate deployment approval required. No public edit is authorized yet.
Deployment ID: D-019 | Window: none required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-070 | Baseline: the deployment request will capture the latest approved baseline.
This correction does not change D-017, which records the original v1.15.0 release at BL-016.

## Prerequisites

- Fresh G4 for the documentation corrections was approved by Parimal Shere on 2026-12-17.
- Hosted governance run [50054595712](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50054595712)
  succeeded on correction commit `3fc3e4d1ba6c16e607f1d5cad6eb8931583d1387`.
- D-017 remains succeeded for the original v1.15.0 publication at BL-016. D-018 is the separate
  v1.16.0 deployment and does not authorize this update.
- The current v1.15.0 GitHub release is published (`isDraft=false`), has zero assets, and its
  body still contains the candidate/not-published disclaimer. The current public body differs
  from the corrected local notes in the candidate title, disclaimer, and the sentence describing
  the v1.14.0 release.
- The approved local content is
  [`release-notes-1.15.0.md`](release-notes-1.15.0.md). The planned operation replaces only the
  existing release body with this file. Keep the v1.15.0 tag, target, assets, implementation,
  release name, and D-017 outcome unchanged.
- Both pre-request and post-request Issues/Project dry runs report 13 creates, 15 updates,
  12 closes, 0 reopens, 8 links, and 288 unchanged. Live synchronization is deferred until the
  end; no live sync was run.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Completed: `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.15.0 --plan docs/release/deployment-plan-1.15.0-release-notes-correction.md`; `deploy list` confirms D-019 at BL-020. | D-019 is requested for the in-place content correction. This does not alter D-017. | Operator |
| 2 | Pending: owner runs `python -X utf8 sdlc\tools\sdlc.py deploy approve D-019 --by "<name>"` interactively and types the required confirmation. | Separate human deployment approval is recorded for this exact plan and environment. | Owner |
| 3 | Pending: verify `python -X utf8 sdlc\tools\sdlc.py deploy check D-019` exits 0. Obtain separate explicit owner authorization for the public content edit below. | Both the deployment approval and specific public-edit authorization are present before mutation. | Owner |
| 4 | Only after steps 2 and 3: `gh release edit v1.15.0 --repo ScalableParimal/SDLC-Framework --notes-file docs/release/release-notes-1.15.0.md`. | The existing release body is replaced with the approved local notes. No tag, release target, assets, or binary changes. | Operator |
| 5 | Pending: read back `gh api repos/ScalableParimal/SDLC-Framework/releases/tags/v1.15.0` and compare the body with the local notes; confirm `tag_name=v1.15.0`, `draft=false`, and zero assets. Then record with `python -X utf8 sdlc\tools\sdlc.py deploy record D-019 --result succeeded --evidence "<verified release URL, body comparison, tag, draft state, and asset count>"`. | The body matches the approved notes and the tracker records the verified outcome. | Operator |

## Smoke tests and health checks

There is no runtime service or health endpoint. Verify the release body against the approved local
notes and confirm the tag, published state, and asset count are unchanged. Stop if any metadata
differs from the expected values.

## Monitoring

No runtime monitoring window applies. Verify GitHub release metadata and the read-back body once
after the edit. Do not make a wider announcement without owner approval.

## Rollback

| Trigger | Steps |
|---|---|
| Deployment approval or explicit content-edit authorization is missing | Do not run `gh release edit`. |
| Read-back body or release metadata is unexpected | Stop further changes and report the exact mismatch. Do not automatically restore the old body; restoration is another public mutation requiring fresh explicit owner authorization. |

## Communication

No announcement is authorized by this plan. Confirm audience and wording with the owner before
communicating externally.
