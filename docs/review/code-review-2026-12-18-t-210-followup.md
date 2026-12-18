# Follow-up code review: T-210 (2026-12-18)

Type: Code

Scope: Local, uncommitted T-210 changes in `cr-028-apicm`; remote PR #346 remains at
`e160c96594f2109c30907a1f97dfc80955fbcbbc`.
Reviewer: AI (proposed) + human

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-028 | T2 | APICM changes shared assistant-facing workflow guidance. | Local APICM and documentation tests, record validation, tracker validation, and clean diff check. Hosted checks have not run against this local candidate. | None recorded. |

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
- The task-specific APICM context request used the accepted-record index but returned unrelated
  records and reported truncation. Source and tests were inspected directly; the retrieval result
  was not treated as task evidence.
- Five local APICM proposals for records citing the modified `sdlc/tools/test_apicm.py` remain
  pending owner review. None were accepted or rejected.
- The enabled-path T2 walkthrough is not recorded. NFR-04 remains unmet as documented in the
  original review; this report does not imply owner risk acceptance.
- The local candidate is uncommitted and unpushed. Hosted checks and review of the updated PR head
  remain outstanding.

## Recommendation: No-go

Do not merge PR #346 at its current remote head: it does not contain either local fix. After
owner acceptance and authorized publication of the candidate, rerun hosted checks and review the
updated PR head. Keep task completion and merge approval as separate owner decisions.
