# Publication plan - v1.1.0 to GitHub Release

Deployment ID: D-001 (GitHub release publication only; no runtime deployment)
Window: No outage window; publish only at a time explicitly selected by the owner after CI passes
Owner: ScalableParimal

## Prerequisites (access, configuration, migrations, feature flags)

- G4 is approved for the 1.1.0 candidate.
- The source is `release/R1.0-candidate`, as selected by the owner. Its current worktree is not
  clean; review and commit only the intended candidate changes, then push the commit to `origin`.
- The governance workflow must pass on the pushed release commit. The workflow supports
  `workflow_dispatch` on a selected branch; it also runs on pushes to `main` and pull requests.
- Confirm the `v1.1.0` tag does not already exist locally or on `origin` before creating it.
- Use the already-authenticated GitHub CLI account with permission to push the tag and create a
  release. Never paste credentials into chat.
- The release notes are a candidate and must be reviewed before publication.

## Steps

| # | Step / command | Expected result | Who |
|---|---|---|---|
| 1 | Review `git status --short` and the complete diff; stage only the intended release files (do not use `git add -A` while the worktree is dirty). | Only reviewed 1.1.0 candidate changes are staged. | Owner |
| 2 | Commit the approved changes on `release/R1.0-candidate`, then push that branch to `origin`. | The release commit is available on GitHub and the worktree is clean. | Owner |
| 3 | Run `gh workflow run sdlc-governance.yml --repo ScalableParimal/SDLC-Framework --ref release/R1.0-candidate`; inspect the created run with `gh run list --repo ScalableParimal/SDLC-Framework --workflow sdlc-governance.yml --branch release/R1.0-candidate`. | Governance checks pass for the exact release commit. Stop if the run fails. | Owner |
| 4 | Confirm the remote tag is absent with `git ls-remote --tags origin refs/tags/v1.1.0`; create the annotated tag for the verified commit with `git tag -a v1.1.0 -m "Release v1.1.0" <verified-commit>`. | Local `v1.1.0` points to the verified release commit. | Owner |
| 5 | Push the tag with `git push origin v1.1.0`. | `origin` contains the tag pointing to the verified commit. | Owner |
| 6 | Create a GitHub Release draft with `gh release create v1.1.0 --repo ScalableParimal/SDLC-Framework --target <verified-commit> --title "v1.1.0" --notes-file docs/release/release-notes-1.1.0.md --draft --verify-tag`. | A draft release exists with the reviewed notes and correct tag. | Owner |
| 7 | Review the draft, then publish only after the owner explicitly selects the publication time and confirms publishing it. | The GitHub Release becomes public with the approved notes. | Owner |

Do not run these steps until this plan is approved through the tracker. Steps 4-7 change
GitHub-visible release state. A separate explicit confirmation is required before publishing
the draft.

## Smoke tests and health checks

Before tagging, rerun on the release commit:

- `python -m unittest discover -s sdlc/tools -v`
- `py -3.12 -m unittest discover -s sdlc/tools -v`
- `python sdlc/tools/test_docs.py`
- `python sdlc/tools/sdlc.py validate`
- `python sdlc/tools/sdlc.py issues sync --dry-run --repo ScalableParimal/SDLC-Framework --project ScalableParimal/5`

Confirm both test suites pass, documentation tests pass, validation returns `OK`, and the dry
run plans no writes. After creating the draft, verify it with
`gh release view v1.1.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,url` and
confirm `v1.1.0` resolves to the verified commit with
`git rev-parse "v1.1.0^{commit}"`.

## Monitoring (what to watch, for how long)

No runtime service is deployed. After publication, verify the release page and tag remain
available and the governance run remains green. The owner chooses any further observation
period based on download or issue activity.

## Rollback

| Trigger | Steps |
|---|---|
| Incorrect notes or metadata while the release is still a draft | Keep it unpublished, correct the draft, and repeat the draft checks. Do not delete or retarget the tag without separate explicit approval. |
| A material issue is found after publication | Notify the owner, mark the release as withdrawn or superseded with a correction notice, and prepare a corrected release. Do not delete or retarget the published tag without separate explicit approval. |

## Communication

After publication, share the GitHub Release URL and candidate notes with the audience selected by
the owner. Do not announce the candidate as released before the draft is explicitly published.
