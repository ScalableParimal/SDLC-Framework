# Test report - APICM v1.17.0 candidate

Date: 2026-12-20 | Baseline: BL-022 | Requirement: REQ-071

Local: Windows, Python 3.12. Hosted verification passed on PR #346 head `a266daa`.
The code-bearing candidate is unchanged; this report update adds self-hosted APICM evidence
from the owner-enabled framework repository.

## Summary

| Suite or check | Result | Command or evidence |
|---|---|---|
| Full framework unittest discovery | 340 passed, zero failures or skips reported | `py -3.12 -X utf8 -m unittest discover -s sdlc\tools` |
| APICM regression suite after the added acceptance regression | 21 passed | `python -X utf8 -m unittest discover -s sdlc\tools -p test_apicm.py` |
| Tracker and documentation status | Validation exit 0; two legacy baseline-link warnings (D-001/D-002); documentation enabled, no missing outcomes | `python -X utf8 sdlc/tools/sdlc.py validate`; `python -X utf8 sdlc/tools/sdlc.py docs status` |
| Approved acceptance delta | NFR-04 is the only removed REQ-071 acceptance criterion; the other 12 are unchanged | `python -X utf8 sdlc/tools/sdlc.py baseline diff BL-021 BL-022` |
| Hosted status on `a266daa` | Five checks passed: four Windows/Linux APICM jobs (Python 3.10/3.14) and one governance job | [APICM run 50645958277](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958277); [governance run 50645958179](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958179) |
| Isolated FR-02/FR-08 sample | Three synthetic accepted records validated and retrieved in two separate CLI processes; the contradictory fixture test was separately executed and failed as expected | Temporary no-SRS sample; no product-project source changed |
| Self-hosted FR-02/FR-08 check | On the owner-enabled framework repository, two sequential context processes returned identical accepted-record results (6 records, 7 citations); one record citation was invalidated on refresh and a local proposal created | One simultaneous context process fell back to path-only results with `database is locked`; no actual Copilot-agent sessions were exercised |

## REQ-071 acceptance coverage

| Criterion | Evidence | Current limit |
|---|---|---|
| FR-01 | Local inventory and Python evidence fixture | Parser/exclusion limits are reported. |
| FR-02 | In the no-SRS fixture, records distinguish observed workflow, inferred rule, and conflicting source/test evidence. In the owner-enabled framework repository, retrieval returned an owner-accepted observed rule for post-baseline requirement changes with its test citation. | The fixture conflict is synthetic; the self-hosted repository also has formal requirements and does not establish actual agent-session reuse. |
| FR-03 | Versioned record validation and clean index rebuild tests | The index is not published knowledge or an approved baseline. |
| FR-04 | Budgeted ranked context, citations, and stale-record fallback tests | Budget accounting is estimated. |
| FR-05 | Relationship traversal and unresolved edge test | Candidates do not establish complete impact. |
| FR-06 | Proposal acceptance/rejection tests and shared review-checkpoint instructions | Owner/delegate decisions in fixtures are not product approvals. |
| FR-07 | Record validation, staleness, stale-result exclusion, and explicit source/test conflict classification; self-hosted refresh invalidated one record after a citation fingerprint mismatch and created a review proposal | The proposal is local and unreviewed; one concurrent context invocation degraded to path-only fallback after a SQLite lock warning. |
| FR-08 | Two sequential `sdlc.py apicm context` processes on the owner-enabled framework repository retrieved identical accepted-record context and citations | Sequential process persistence is verified; simultaneous requests can hit a database lock, and actual Copilot-agent session reuse remains unverified. |
| FR-09 | Incremental versus clean rebuild, worktree isolation, and revision-only freshness regressions (T-210) | Verification includes a deterministic fallback. |
| NFR-01 | Tests for excluded evidence and no command/network execution from untrusted repository content | Local synthetic fixtures. |
| NFR-02 | Opt-in isolation and legacy no-write tests; this repository's owner opt-in and accepted records validate through the actual CLI | Fixture decisions remain synthetic; the self-hosted evidence applies only to this repository. |
| NFR-03 | Inventory/parser fixtures, deterministic fallback, and hosted Windows/Linux matrix on `a266daa` | Hosted checks must be repeated on the exact release candidate. |

## Failures, skips, and unrun checks

- No failures or skips were reported in the framework unittest suites. Known BUG-012's freshness
  regression is covered; see the [T-210 review](../review/code-review-2026-12-18-t-210-followup.md).
- The separate synthetic contradictory test exited 1 with the expected `AssertionError`; this is
  observed conflict evidence, not a framework suite failure or resolution of product intent.
- A simultaneous two-process context probe produced one `path-only-fallback` result with an
  explicit `database is locked` warning. Sequential context retrieval immediately afterward
  succeeded with identical accepted-record results. This is a reliability limitation requiring
  review; no code change or proposal acceptance was performed.
- NFR-04 is deferred under CR-029. The benchmark was not run for this review, T-211 was
  retired unverified, and M66 retains the follow-up. The [historical report](test-report-CR-028.md)
  records the unmet byte-based estimate; it is not measured token savings.
- The hosted checks recorded above apply to `a266daa`; confirm checks on the exact candidate
  head before G4. No rollout or deployment tests were performed.

## Exit criteria - not met

Local regression passes; the synthetic source/test contradiction is reproduced; and sequential
context reuse is demonstrated against owner-accepted records in the framework repository. The
simultaneous SQLite-lock fallback, unreviewed stale-record proposal, lack of actual agent-session
evidence, and unintegrated prerequisite base remain open. Hosted checks passed on `a266daa`;
verify the exact candidate head after subsequent changes.
