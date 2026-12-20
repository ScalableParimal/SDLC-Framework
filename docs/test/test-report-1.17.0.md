# Test report - APICM v1.17.0 candidate

Date: 2026-12-20 | Baseline: BL-022 | Requirement: REQ-071

Local: Windows, Python 3.12. Hosted verification passed on PR #346 head `a266daa`.
The code-bearing candidate is unchanged; this report update records additional isolated
synthetic conflict evidence.

## Summary

| Suite or check | Result | Command or evidence |
|---|---|---|
| Full framework unittest discovery | 340 passed, zero failures or skips reported | `py -3.12 -X utf8 -m unittest discover -s sdlc\tools` |
| APICM regression suite after the added acceptance regression | 21 passed | `python -X utf8 -m unittest discover -s sdlc\tools -p test_apicm.py` |
| Tracker and documentation status | Validation exit 0; two legacy baseline-link warnings (D-001/D-002); documentation enabled, no missing outcomes | `python -X utf8 sdlc/tools/sdlc.py validate`; `python -X utf8 sdlc/tools/sdlc.py docs status` |
| Approved acceptance delta | NFR-04 is the only removed REQ-071 acceptance criterion; the other 12 are unchanged | `python -X utf8 sdlc/tools/sdlc.py baseline diff BL-021 BL-022` |
| Hosted status on `a266daa` | Five checks passed: four Windows/Linux APICM jobs (Python 3.10/3.14) and one governance job | [APICM run 50645958277](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958277); [governance run 50645958179](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958179) |
| Isolated FR-02/FR-08 sample | Three synthetic accepted records validated and retrieved in two separate CLI processes; the contradictory fixture test was separately executed and failed as expected | Temporary no-SRS sample; no product-project source changed |

## REQ-071 acceptance coverage

| Criterion | Evidence | Current limit |
|---|---|---|
| FR-01 | Local inventory and Python evidence fixture | Parser/exclusion limits are reported. |
| FR-02 | In a no-SRS fixture, manually authored records distinguish a source-observed workflow, inferred business rule, and conflicting source/test evidence; citations validated and records retrieved. A separately executed generated test failed because the source rejects operator cancellation while the test expects it. | Synthetic code and records; this reproduces the conflict but does not establish product intent or owner-accepted product knowledge. |
| FR-03 | Versioned record validation and clean index rebuild tests | The index is not published knowledge or an approved baseline. |
| FR-04 | Budgeted ranked context, citations, and stale-record fallback tests | Budget accounting is estimated. |
| FR-05 | Relationship traversal and unresolved edge test | Candidates do not establish complete impact. |
| FR-06 | Proposal acceptance/rejection tests and shared review-checkpoint instructions | Owner/delegate decisions in fixtures are not product approvals. |
| FR-07 | Record validation, staleness, stale-result exclusion, and explicit source/test conflict classification; the synthetic contradictory test was run and failed as expected | The conflicting evidence is surfaced, not resolved; product intent remains unknown. |
| FR-08 | Two independent `sdlc.py apicm context` invocations retrieved identical accepted records from the same source revision; shared workflow links and legacy no-write regression | Process-level session simulation; the fixture's owner opt-in confirmation was mocked. The product repository remained disabled. |
| FR-09 | Incremental versus clean rebuild, worktree isolation, and revision-only freshness regressions (T-210) | Verification includes a deterministic fallback. |
| NFR-01 | Tests for excluded evidence and no command/network execution from untrusted repository content | Local synthetic fixtures. |
| NFR-02 | Opt-in isolation, legacy no-write coverage, and sample tracker validation | Sample decisions are synthetic and do not authorize anything in this project. |
| NFR-03 | Inventory/parser fixtures, deterministic fallback, and hosted Windows/Linux matrix on `a266daa` | Hosted checks must be repeated on the exact release candidate. |

## Failures, skips, and unrun checks

- No failures or skips were reported in the framework unittest suites. Known BUG-012's freshness
  regression is covered; see the [T-210 review](../review/code-review-2026-12-18-t-210-followup.md).
- The separate synthetic contradictory test exited 1 with the expected `AssertionError`; this is
  observed conflict evidence, not a framework suite failure or resolution of product intent.
- NFR-04 is deferred under CR-029. The benchmark was not run for this review, T-211 was
  retired unverified, and M66 retains the follow-up. The [historical report](test-report-CR-028.md)
  records the unmet byte-based estimate; it is not measured token savings.
- The hosted checks recorded above apply to `a266daa`; confirm checks on the exact candidate
  head before G4. No rollout or deployment tests were performed.

## Exit criteria - not met

Local regression passes, the synthetic source/test contradiction is reproduced, and a
process-level context-persistence demonstration is recorded. The fixture is not owner-approved
product knowledge, actual agent-session reuse is not demonstrated, and the prerequisite base
branch remains unintegrated. Hosted checks passed on `a266daa`; verify the exact candidate head
after subsequent changes.
