# CR-014 test report — Brownfield Phase 2

Date: 2026-12-10. Scope: REQ-049–REQ-052, baseline BL-007, tasks T-106–T-115.
Required tier: **T3**. Candidate implementation commit: `16ab10df87bcb00a4d2b54cf363a32537bf497a4`
(pushed to `release/R1.0-candidate`). Environment: Windows, Python 3.14.7.
The v1.8.0 release notes, deployment plan and final readiness updates were drafted after this
CI run and are not included in that implementation commit; no code or tracker state changed.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| CR-014 synthetic T3 walkthrough | 1 | 1 | 0 | 0 | `python -m unittest discover -s sdlc/tools -p test_sdlc.py -k synthetic_change_to_release -v` |
| Documentation tests | 14 | 14 | 0 | 0 | `python -m unittest discover -s sdlc/tools -p test_docs.py` |
| Framework suite | 216 | 216 | 0 | 0 | `python -m unittest discover -s sdlc/tools -p "test_*.py"` |
| Tracker validation | — | — | 0 | — | `python sdlc/tools/sdlc.py validate`: exit 0; legacy D-001/D-002 baseline-link warnings |
| Traceability | — | — | 0 | — | `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: wrote report |
| Diff whitespace | — | — | 0 | — | `git diff --check`: clean |
| GitHub Project preview | — | — | 0 | — | `python sdlc/tools/sdlc.py issues sync --dry-run`: created, updated, closed, reopened and linked all 0; 193 unchanged |
| Hosted governance CI | — | — | 0 | — | [Run 48539098810](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48539098810): success on exact candidate commit `16ab10df87bcb00a4d2b54cf363a32537bf497a4`; includes tracker self-test, validation and traceability. Non-blocking Node.js 20 deprecation annotation. |

The focused walkthrough and documentation suite are included in the full framework suite;
their counts are not additive. No local test failures or skips occurred.

## T3 synthetic change-to-release walkthrough

`test_req_049_050_051_052_synthetic_change_to_release` uses a disposable fixture. It checks
impact assessment, affected-gate ordering, approved incremental G1 re-baselining, product test
discovery, command registration without execution, explicit fixture consent, the test result
and task evidence, and enforcement of the G4 boundary. The fixture product test was run as
`python -B -m unittest discover -s tests` and passed (1 test).

All approvals and product decisions in this walkthrough are simulated test data. The test
does not approve this repository's gates or perform a deployment. The fixture contains one
product test and does not establish compatibility with an external adopted product.

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Redacted evidence / coverage limits |
|---|---|---|---|---|
| `test_req_049_assessment_*`, `test_req_049_req_050_gate_reuse_rejects_tampered_baseline_snapshot`, `test_req_050_incremental_brownfield_baseline_requires_and_preserves_revised_srs` | REQ-049–REQ-050 | T-106–T-108 | Pass | Temporary tracker roots; no real owner approvals. |
| `test_req_051_authorization_is_exact_session_local_and_fresh_for_effects`, `test_req_052_registry_*`, runner consent, timeout and result tests | REQ-051–REQ-052 | T-109–T-112 | Pass | Isolated test commands only; no project command was configured or run in this repository. |
| `test_req_049_050_051_052_synthetic_change_to_release` | REQ-049–REQ-052 | T-115 | Pass | One synthetic product test; fixture approvals only; no deployment. |
| `sdlc/tools/test_docs.py` | REQ-049–REQ-052 | T-113–T-114 | Pass | Documentation checks are included in the full suite. |

The generated traceability matrix maps all four must requirements to completed implementation
and test tasks. No CR-014 requirement or task is unmapped.

## Failures, skips, and defects

- Failures: none.
- Skips: none.
- Defects filed during this test run: none. The tracker CLI has no `bug list` command, so this
  report does not claim an independently verified defect-backlog count.
- Unsupported or unrun evidence: no Linux/macOS execution; no real external product command.

## Exit criteria — **met**

Local mapped tests, the synthetic T3 walkthrough, traceability, validation, whitespace checks,
and hosted governance CI on the exact implementation commit passed. The candidate release
version is v1.8.0. No Critical/High code finding was recorded in the CR-014 readiness pass; the
tracker cannot independently enumerate an external defect backlog. No Linux/macOS or real
external product command was run. The v1.8.0 release-artifact bundle was drafted after the CI
run and needs a final hosted run on its committed candidate. The published v1.7.0 release and
its earlier G4 approval do not constitute CR-014 evidence or approval.

This report records test evidence only. It does not request or approve G4 and does not
authorize deployment.
