# Follow-up code review: T-210 (updated 2026-12-19)

Type: Code

Scope: T-210 fix on draft PR #346, commit
`6f852eae848a5571fb7ff1577ac6c8f55ed66204`.
Reviewer: AI (proposed) + human

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-028 | T2 | APICM changes shared assistant-facing workflow guidance. | Local APICM, tracker, and documentation suites; enabled sample walkthrough; record and tracker validation; hosted APICM matrix and governance checks on the fix commit. | None recorded. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | `sdlc/tools/apicm_index.py:440-520` | Revision-only evidence could remain current after a clean index rebuild because its cited Git revision was not compared with current content. | Resolve the cited revision locally, compare its blob with current content, and invalidate mismatches or unverifiable evidence. | Fixed locally; clean-rebuild regression passes. |
| 2 | Medium | `sdlc/tools/apicm_index.py:582-590` | A cache with records but no `index_version` was treated as compatible. Unchanged records could skip revision verification while refresh stamped the cache as current version 2. A regression reproduced `invalidated=0` when the version metadata was removed and Git verification was unavailable. | Rebuild records whenever the stored index version is not exactly the current version; require successful revision verification before keeping revision-only evidence current. | Fixed locally; versionless-cache regression passes. |

## Review notes

- `python -X utf8 -m unittest discover -s sdlc/tools -p test_apicm.py`: 20 passed after both fixes.
- `python -X utf8 sdlc/tools/test_docs.py`: 20 passed.
- `python sdlc/tools/sdlc.py apicm validate`: 20 accepted records valid.
- `python sdlc/tools/sdlc.py validate`: exited 0 with legacy baseline warnings for D-001 and D-002.
- `git diff --check`: clean.
- Hosted APICM matrix passed on Ubuntu/Windows with Python 3.10/3.14:
  [run 50348786365](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50348786365).
- Hosted SDLC governance passed:
  [run 50348786343](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50348786343).
- The task-specific APICM context request used the accepted-record index but returned unrelated
  records and reported truncation. Source and tests were inspected directly; the retrieval result
  was not treated as task evidence.
- The 2026-12-19 enabled synthetic walkthrough confirmed sample-only owner opt-in, static
  discovery, explicit path-only fallback when the sample had no accepted records, and validation.
  The accepted-record-index path is covered by
  `test_req_071_budgeted_context_returns_ranked_record_citations`; that behavior was not
  demonstrated with accepted knowledge in the sample.
- Five local APICM proposals for records citing the modified `sdlc/tools/test_apicm.py` remain
  pending owner review. None were accepted or rejected.
- NFR-04 remains unmet as documented in the original review. This report does not imply owner
  risk acceptance or release readiness.

## Recommendation: Go for the T-210 code change

Both T-210 findings are fixed, focused regressions pass, the targeted T2 workflow evidence is
recorded with its limit, and hosted checks pass on the current PR head. This is a code-review
recommendation only; it is not G4, deployment, merge, or owner risk approval. The PR remains a
draft, and the NFR-04 shortfall remains unresolved.
