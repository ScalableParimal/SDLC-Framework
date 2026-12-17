# Deployment plan - v1.15.0 release-notes correction to github-release

Status: D-019 succeeded on 2026-12-17. Only the public release body was updated.
Deployment ID: D-019 | Window: none required for a GitHub Release | Owner: Parimal Shere

Requirements: REQ-070 | D-019 baseline: BL-020.
This correction does not change D-017, which records the original v1.15.0 release at BL-016.

## Prerequisites

- Fresh G4 for the documentation corrections was approved by Parimal Shere on 2026-12-17.
- Hosted governance run [50054595712](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50054595712)
  succeeded on correction commit `3fc3e4d1ba6c16e607f1d5cad6eb8931583d1387`.
- D-017 remains succeeded for the original v1.15.0 publication at BL-016. D-018 is the separate
  v1.16.0 deployment and does not authorize this update.
- Before D-019, the v1.15.0 GitHub release was published (`isDraft=false`), had zero assets, and its
  body still contained the candidate/not-published disclaimer. The old public body differed
  from the corrected local notes in the candidate title, disclaimer, and the sentence describing
  the v1.14.0 release.
- The approved local content is
  [`release-notes-1.15.0.md`](release-notes-1.15.0.md). The planned operation replaces only the
  existing release body with this file. Keep the v1.15.0 tag, target, assets, implementation,
  release name, and D-017 outcome unchanged.
- The pre-request Issues/Project dry run previewed 13 creates, 15 updates, 12 closes,
  0 reopens, 8 links, and 288 unchanged.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Completed: `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version 1.15.0 --plan docs/release/deployment-plan-1.15.0-release-notes-correction.md`; `deploy list` confirms D-019 at BL-020. | D-019 is requested for the in-place content correction. This does not alter D-017. | Operator |
| 2 | Completed: the owner ran `python -X utf8 sdlc\tools\sdlc.py deploy approve D-019 --by "Parimal Shere"` interactively. | Separate human deployment approval recorded. | Owner |
| 3 | Completed: `python -X utf8 sdlc\tools\sdlc.py deploy check D-019` exited 0; the owner separately authorized the public edit. | Both approvals were present before mutation. | Owner / Operator |
| 4 | Completed: `gh release edit v1.15.0 --repo ScalableParimal/SDLC-Framework --notes-file docs/release/release-notes-1.15.0.md`. | Only the body was replaced. | Operator |
| 5 | Completed: read back `gh api repos/ScalableParimal/SDLC-Framework/releases/tags/v1.15.0`, verified the body and metadata, and recorded D-019 as succeeded through the tracker. | The body matches the approved notes and the tracker records the verified outcome. | Operator |

## Execution and verification

The owner approved D-019 interactively and separately authorized the public body edit.
`deploy check D-019` exited 0 before execution. The notes file matched the G4-approved SHA-256.
After the edit, the [public release](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.15.0)
body matched the approved notes after normalizing line endings and the final newline. The release
ID, name, target, draft and prerelease flags, publication timestamp, and zero assets were unchanged.
The annotated tag was unchanged and still peels to `7512e59c4e5c4d515a68bc1bb7151b592df07c0e`.
The tracker recorded D-019 as succeeded; D-017 remains the original publication record.

The owner authorized the live Issues/Project synchronization after reviewing the dry run.
The first sync created 13 issues, updated 15, closed 12, and linked 8. Its follow-up dry run
showed three task-body dependency links still to apply (#319/T-188 under #318/T-187;
#320/T-189 under #319/T-188; #321/T-190 under #320/T-189). After separate owner authorization,
the second sync applied those three updates. The final dry run reports 0 creates, updates,
closes, reopens, or links and 316 unchanged. No sync work remains.

## Smoke tests and health checks

There is no runtime service or health endpoint. The release-body and metadata read-back passed;
the v1.15.0 tag, published state, and zero assets remained unchanged.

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
