# Test report - CR-023 deployment supersession

Date: 2026-12-16. Environment: Windows. Requirement: REQ-070 (BL-016).
Tier: T3, because supersession changes whether an existing deployment approval can be used.
The results below are local working-tree evidence, not hosted CI on a release candidate.

## Results

| Check | Command | Result |
|---|---|---|
| Governance test suite, run locally | `python -X utf8 -m unittest discover -s sdlc\tools -v` | 309 passed, 0 failed, 0 skipped |
| Selected deployment, baseline, history and reconciliation regressions | `python -X utf8 -m unittest discover -s sdlc\tools -p 'test_*.py' -k deployment -k req_070 -k req_029 -k req_030 -k req_055 -v` | 21 passed before the walkthrough and documentation example cases were added |
| Isolated walkthrough and workflow command example | `python -X utf8 -m unittest discover -s sdlc\tools -k t3_synthetic_intake_to_release -k workflow_supersession_example -v` | 2 passed |
| Tracker validation | `python sdlc\tools\sdlc.py validate` | Exit 0; GitHub issue links for REQ-070, M53–M55 and T-181–T-185 are pending; D-001 and D-002 have legacy unlinked baselines |
| Patch whitespace | `git diff --check` | Exit 0 |
| Hosted SDLC governance | Not run on a reviewed CR-023 commit | Pending authorization to commit and push a candidate |

No local failures, skips, or new Critical/High defects were observed. No configured product
verification commands were run.

## Requirement coverage

| Cases | Mapped requirement and tasks | Observed coverage |
|---|---|---|
| `test_req_070_*` in `test_sdlc.py`, excluding the walkthrough | REQ-070; T-181–T-183 | Named confirmation and reason; rejection without writes; request order instead of timestamps; correct state and audit record; saved approval and baseline; replacement reporting, execution guards, and audit consistency. |
| `test_req_029_*`, `test_req_030_*`, `test_req_055_*` | REQ-070 compatibility; T-183, T-185 | Legacy baseline and history reporting remain compatible; reconciliation preserves audit event multiplicity. |
| `test_req_070_workflow_supersession_example_matches_cli` | REQ-070; T-184, T-185 | The deploy workflow example parses as the supersession command with the documented arguments. |
| `test_req_070_t3_synthetic_intake_to_release_walkthrough` | REQ-070; T-185 | The CLI walked a disposable project through intake, G1–G4 and release, then retired its unused approval and verified the audit, traceability, deployment check and status recommendation. |

## T3 walkthrough boundary

Gate and deployment decisions were simulated in the test harness and attributed to
`Synthetic fixture only`. The fixture recorded success for its corrected candidate, then
confirmed supersession using both deployment IDs. Its original approval was no longer
actionable, its baseline remained visible, and validation passed. No real approval,
supersession, deployment, release, or GitHub issue synchronization was performed.

## Exit criteria

Local criteria are met. T3 remains incomplete until hosted governance passes on the reviewed
commit. T-185 remains in review pending that evidence; G4 and the real tracker reconciliation
of D-015 to D-016 have not been performed. GitHub issue sync is deferred to a single batch
with a dry-run preview and separate confirmation before applying it.
