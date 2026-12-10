# CR-014 test report — Brownfield Phase 2

Date: 2026-12-10. Scope: REQ-049–REQ-052, baseline BL-007, tasks T-106–T-115.
Required tier: **T3**. Candidate worktree is based on commit
`199180493fbaa2a7ea16fb298b48a27f7c95efca`; the CR-014 changes are uncommitted.
Environment: Windows, Python 3.14.7.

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
| Hosted governance CI | — | — | — | — | Not run on this uncommitted candidate. Latest successful run [48493085053](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48493085053) was on v1.7.0 commit `6f994f4dad3b1eb01bf0276b9f7419eb034cec32`; it does not verify CR-014. |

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
- Unsupported or unrun evidence: hosted governance CI on the CR-014 candidate; no Linux/macOS
  execution; no real external product command.

## Exit criteria — **not met**

Local mapped tests, the synthetic T3 walkthrough, traceability, validation, and whitespace
checks passed. The T3 exit criteria remain incomplete because hosted governance CI has not run
on the reviewed CR-014 commit. The new release version and its release/deployment artifacts also
remain unconfirmed. The published v1.7.0 release and its earlier G4 approval do not constitute
CR-014 evidence or approval.

This report records test evidence only. It does not request or approve G4 and does not
authorize deployment.
