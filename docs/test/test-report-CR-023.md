# Test report - CR-023 deployment supersession

Date: 2026-12-16. Environment: Windows. Requirement: REQ-070 (BL-016).
Tier: T3, because supersession changes whether an existing deployment approval can be used.
Reviewed candidate: `df547c72cb0ded198cb197aa4e29ceddd43e4d66`
(`cr-023-deployment-supersession`). The report also distinguishes the earlier local checks.

## Results

| Check | Command | Result |
|---|---|---|
| Governance test suite, run locally | `python -X utf8 -m unittest discover -s sdlc\tools -v` | 309 passed, 0 failed, 0 skipped |
| Selected deployment, baseline, history and reconciliation regressions | `python -X utf8 -m unittest discover -s sdlc\tools -p 'test_*.py' -k deployment -k req_070 -k req_029 -k req_030 -k req_055 -v` | 21 passed before the walkthrough and documentation example cases were added |
| Isolated walkthrough and workflow command example | `python -X utf8 -m unittest discover -s sdlc\tools -k t3_synthetic_intake_to_release -k workflow_supersession_example -v` | 2 passed |
| Tracker validation | `python sdlc\tools\sdlc.py validate` | Exit 0; before the final sync, new issue links were pending and D-001/D-002 had legacy unlinked baselines. After sync, validation warns only about D-001/D-002. |
| Patch whitespace | `git diff --check` | Exit 0 |
| Hosted SDLC governance | `gh run watch 49817886788 --repo ScalableParimal/SDLC-Framework --exit-status --compact`; `gh run view 49817886788 --repo ScalableParimal/SDLC-Framework --json headSha,status,conclusion,url` | [Run 49817886788](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49817886788) succeeded on the exact candidate; GitHub warned about the Node.js 20 runtime targeted by checkout and setup-python |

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
`Synthetic fixture only`. The fixture recorded success for its corrected candidate, then confirmed supersession using
both deployment IDs. Its original approval was no longer actionable, its baseline remained
visible, and validation passed. No real approval, deployment, or release was performed as part
of the walkthrough.

## Exit criteria

The local and hosted T3 criteria are met for the reviewed candidate commit. This does not grant
G4 or authorize a deployment.

After the owner separately confirmed the tracker-only reconciliation, D-015 was superseded by
D-016. `deploy list` reports the replacement, `status` no longer recommends D-015, and
`validate` exits 0 with only the legacy D-001/D-002 baseline warnings. No deployment, release,
tag, or environment was changed by this reconciliation.

After all five tasks were closed, the owner confirmed the end-of-work GitHub Project batch and
the four follow-up issue body updates needed to link newly assigned dependency numbers.
`python sdlc\tools\sdlc.py issues sync --dry-run` reported 303 unchanged records and zero
planned writes. This sync is tracker projection evidence, not release or deployment evidence.
