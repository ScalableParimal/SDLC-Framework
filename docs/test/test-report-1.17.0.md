# Test report - APICM v1.17.0 candidate

Date: 2026-12-21 | Baseline: BL-022 | Requirement: REQ-071
Reviewed candidate: `69b124e8a047ee2b44847ab4bd2bec531aad4d0d` (`release/R1.0-candidate`)

Initial candidate evidence below was collected on Windows/Python 3.12 and PR head `a266daa`.
The 2026-12-21 BUG-013 follow-up was run locally on Windows/Python 3.14.7 and hosted on commit
`360b69d`.

## Summary

| Suite or check | Result | Command or evidence |
|---|---|---|
| Full framework unittest discovery on merged candidate | 341 passed, zero failures or skips reported | Windows/Python 3.14.7; `python -X utf8 -m unittest discover -s sdlc\tools` |
| APICM regression suite after the added acceptance regression | 21 passed | `python -X utf8 -m unittest discover -s sdlc\tools -p test_apicm.py` |
| Tracker and documentation status | Validation exit 0; two legacy baseline-link warnings (D-001/D-002); documentation enabled, no missing outcomes | `python -X utf8 sdlc/tools/sdlc.py validate`; `python -X utf8 sdlc/tools/sdlc.py docs status` |
| Approved acceptance delta | NFR-04 is the only removed REQ-071 acceptance criterion; the other 12 are unchanged | `python -X utf8 sdlc/tools/sdlc.py baseline diff BL-021 BL-022` |
| Hosted status on `a266daa` | Five checks passed: four Windows/Linux APICM jobs (Python 3.10/3.14) and one governance job | [APICM run 50645958277](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958277); [governance run 50645958179](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50645958179) |
| BUG-013 local follow-up | Full framework suite: 341 passed; ten simultaneous CLI pairs returned matching nonempty accepted records and citations | Windows/Python 3.14.7; `python -m unittest discover -s sdlc/tools`; bounded concurrency probe recorded in BUG-013 |
| Hosted status on `360b69d` | Five checks passed: APICM on Ubuntu and Windows (Python 3.10/3.14), plus governance | [APICM run 50736611462](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50736611462); [governance run 50736611459](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50736611459) |
| Hosted status on merged candidate `69b124e` | Five checks passed: APICM on Ubuntu and Windows (Python 3.10/3.14), plus governance | [APICM run 50739165166](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50739165166); [governance run 50739165194](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50739165194) |
| Isolated FR-02/FR-08 sample | Three synthetic accepted records validated and retrieved in two separate CLI processes; the contradictory fixture test was separately executed and failed as expected | Temporary no-SRS sample; no product-project source changed |
| Self-hosted FR-02/FR-08 check | On the owner-enabled framework repository, two sequential context processes returned identical accepted-record results (6 records, 7 citations); one record citation was invalidated on refresh and local proposals were created | BUG-013 now retries one transient SQLite lock and preserves explicit fallback after persistent contention. Actual Copilot-agent sessions were not exercised. |

## REQ-071 acceptance coverage

| Criterion | Evidence | Current limit |
|---|---|---|
| FR-01 | Local inventory and Python evidence fixture | Parser/exclusion limits are reported. |
| FR-02 | In the no-SRS fixture, records distinguish observed workflow, inferred rule, and conflicting source/test evidence. In the owner-enabled framework repository, retrieval returned an owner-accepted observed rule for post-baseline requirement changes with its test citation. | The fixture conflict is synthetic; the self-hosted repository also has formal requirements and does not establish actual agent-session reuse. |
| FR-03 | Versioned record validation and clean index rebuild tests | The index is not published knowledge or an approved baseline. |
| FR-04 | Budgeted ranked context, citations, and stale-record fallback tests | Budget accounting is estimated. |
| FR-05 | Relationship traversal and unresolved edge test | Candidates do not establish complete impact. |
| FR-06 | Proposal acceptance/rejection tests and shared review-checkpoint instructions | Owner/delegate decisions in fixtures are not product approvals. |
| FR-07 | Record validation, staleness, stale-result exclusion, and explicit source/test conflict classification; self-hosted refresh invalidated evidence and created local proposals | The owner accepted the six stale-evidence proposals; no pending proposal remains in the current listing. |
| FR-08 | Sequential retrieval and ten simultaneous CLI pairs returned matching accepted-record context and citations; BUG-013 retries one transient lock, with a regression for persistent-lock fallback | CLI-process persistence is verified; actual Copilot-agent session reuse remains unverified and is an owner-accepted v1.17.0 limitation, to be assessed in the first product-repository pilot. |
| FR-09 | Incremental versus clean rebuild, worktree isolation, and revision-only freshness regressions (T-210) | Verification includes a deterministic fallback. |
| NFR-01 | Tests for excluded evidence and no command/network execution from untrusted repository content | Local synthetic fixtures. |
| NFR-02 | Opt-in isolation and legacy no-write tests; this repository's owner opt-in and accepted records validate through the actual CLI | Fixture decisions remain synthetic; the self-hosted evidence applies only to this repository. |
| NFR-03 | Inventory/parser fixtures, deterministic fallback, hosted Windows/Linux Python 3.10/3.14 matrix, and full 341-test suite on merged candidate `69b124e` | No candidate-specific test gap remains. |

## Failures, skips, and unrun checks

- No failures or skips were reported in the framework unittest suites. Known BUG-012's freshness
  regression is covered; see the [T-210 review](../review/code-review-2026-12-18-t-210-followup.md).
- The separate synthetic contradictory test exited 1 with the expected `AssertionError`; this is
  observed conflict evidence, not a framework suite failure or resolution of product intent.
- The original simultaneous two-process probe produced one `path-only-fallback` result with an
  explicit `database is locked` warning. BUG-013 now addresses this with a bounded retry and
  explicit persistent-failure fallback. Its focused regression and hosted matrix pass.
- The owner confirmed all six stale-evidence proposals were accepted; `apicm proposal list`
  returned no pending proposals.
- NFR-04 is deferred under CR-029. The benchmark was not run for this review, T-211 was
  retired unverified, and M66 retains the follow-up. The [historical report](test-report-CR-028.md)
  records the unmet byte-based estimate; it is not measured token savings.
- Actual Copilot-agent session reuse and a product-repository pilot were not tested. The owner
  accepted this as a disclosed v1.17.0 limitation; no agent-session reuse or token-savings claim
  is made. No rollout or deployment tests were performed.

## Exit criteria - met for G4 review

The BUG-013 regression, full local suite on the exact merged candidate, concurrent CLI probe,
hosted matrix, tracker validation, documentation outcome check, and zero-change GitHub Project
sync preview meet the recorded release exit criteria. The six proposals were accepted by the
owner and both prerequisite PRs are merged. Actual agent-session reuse remains unverified but is
an explicitly accepted and disclosed v1.17.0 limitation. This report does not constitute G4 or
deployment approval.
