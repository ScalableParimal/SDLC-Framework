# Review: PR #346 (2026-12-18)

Type: Code

Scope: `cr-028-apicm` against `cr-023-deployment-supersession`, through commit
`e160c96594f2109c30907a1f97dfc80955fbcbbc`
Reviewer: AI (proposed) + human

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-028 | T2 | APICM changes shared assistant-facing workflow guidance. | Hosted APICM matrix (Windows/Linux, Python 3.10/3.14) and governance checks passed on `e160c96`. The test report documents a synthetic disabled-path walkthrough, but explicitly leaves the enabled-path walkthrough outside its evidence. A targeted clean-cache reproduction found stale revision-only evidence is served as current. | None recorded. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | `sdlc/tools/apicm.py:164-166`; `sdlc/tools/apicm_index.py:467-475` | Evidence may contain only a `revision`, which validation accepts, but freshness checking only compares a declared `sha256:` fingerprint. On an index rebuild with no prior cache, the cited file is hashed but its digest is not compared with the record's revision or any stored digest. A changed source file therefore leaves a revision-only record indexed as `current` and retrievable. Reproduced with a temporary fixture: changed the cited file, removed the cache, rebuilt, and observed `invalidated=0` with the record still returned as `current`. | Resolve revision-only evidence against the local Git blob, compare it with the current source, and cover a changed-source clean rebuild with a regression test. | Fixed locally; hosted verification pending |

## Review notes

- The targeted APICM context request returned path-only fallback because the accepted-record index was unavailable; it also reported omitted path references. The implementation and tests were therefore inspected directly rather than treating fallback output as product evidence.
- The test report records an estimated median token reduction of -47.5%; the NFR-04 target is unmet and no same-model token savings are claimed.
- The documented T2 walkthrough covers the disabled path only; the report says an enabled-path walkthrough was not performed. This leaves the affected opted-in workflow without walkthrough evidence.
- Hosted APICM CI and SDLC governance checks passed on the reviewed commit. Those checks do not cover the revision-only clean-cache case above.
- Follow-up: the regression first failed with `invalidated=0`; the working-tree fix now verifies local Git blobs for revision-only citations. The focused regression and full APICM suite pass locally. The fix is not yet committed or pushed, so the existing PR head still contains the finding.

## Recommendation: No-go

Do not merge PR #346 at its current head. After pushing the local fix, verify hosted checks and complete and record the enabled-path T2 walkthrough before treating the assistant-facing workflow verification as complete. NFR-04 remains unmet; this report does not imply owner risk acceptance, change any gate decision, or approve merging.
