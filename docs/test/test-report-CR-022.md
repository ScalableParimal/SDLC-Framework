# Test report - CR-022 product documentation lifecycle

Date: 2026-12-16. Environment: Windows. Requirement: REQ-069 (BL-015).
Tier: T2, because the change modifies the CLI and assistant-facing workflows.
Candidate: v1.14.0. The earlier candidate commit was
`58d7b1005bd82096ad50b12987aff3f4882884ad`; hosted results below are tied to their listed
SHAs, and the final candidate result will be recorded with the fresh G4 request.

## Observed results

| Check | Command | Result |
|---|---|---|
| Governance CI test step, run locally against the current working tree | `python -X utf8 -m unittest discover -s sdlc\tools -v` | 301 passed, 0 failed, 0 skipped |
| Tracker and installer regression suite | `python -X utf8 sdlc\tools\test_sdlc.py` | 177 passed, 0 failed, 0 skipped |
| Documentation checks | `python -X utf8 sdlc\tools\test_docs.py` | 17 passed, 0 failed, 0 skipped |
| Tracker validation | `python sdlc\tools\sdlc.py validate` | Exit 0; D-001 and D-002 remain legacy warnings for missing baseline links |
| Patch whitespace | `git diff --check` | Exit 0 |
| Targeted synthetic walkthrough | `python -X utf8 -` with a disposable sample fixture | Passed after correcting the initial fixture setup; see below |
| Hosted governance CI | [Run 49727233731](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49727233731) | Success on commit `e91718a4bf1b04b9ac47415ce8f36199a08dd01e`; checkout, dependency install, tracker self-test, validation, and traceability summary passed. |
| Latest committed-state hosted governance CI | [Run 49728588386](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49728588386) | Success on commit `314a47982c48426afb75315cb779638fe87e7b48`; this predates the local documentation drafts and 87-task outcome backfill in the 1.14.0 review. |
| Candidate hosted governance CI | [Run 49743595263](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49743595263) | `gh run watch --exit-status` exited 0; `gh run view` confirmed `success` on earlier candidate SHA `58d7b1005bd82096ad50b12987aff3f4882884ad`. |
| Existing v1.14.0 tag-target governance CI | [Run 49755634153](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49755634153) | Success on tag target `69adeeb925b962e2e20e4b22784658e6e80baa6e`; this run predates the corrected release evidence. See the later corrected-evidence run and verify again if the final tag target differs. |
| Corrected evidence candidate governance CI | [Run 49758939277](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49758939277) | Success on commit `98e260dd1c65008fa927630c1dfd649a7b623c41`. The evidence-only update in this report produces a new SHA; verify governance on the exact final tag target. |
| Evidence-update candidate governance CI | [Run 49759599739](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49759599739) | Success on commit `52384464b918ace0847026d5c75ee6b5f0d555a1`. The final candidate SHA and run will be recorded with the fresh G4 request. |

The focused regressions cover disabled and legacy behavior, completed-task backfill, the two
outcome forms, path containment (including a link outside the project), enabling and
disabling with confirmation, outcome preservation, and enforcement in task transitions,
validation, and G4 requests.

## T-180 targeted walkthrough

1. `sample create --dir <fixture> --phase review` created an isolated synthetic tracker.
   The first attempt tried to add a requirement after synthetic G1 and correctly exited 2.
   The rerun used two bug tasks, which do not require a requirement ID in the fixture.
2. With documentation disabled, synthetic T-001 moved to `done` without an outcome.
   `docs status` listed it, and `docs enable --by SyntheticT2Owner` exited 2. Recording
   `task update T-001 --docs-not-needed "Synthetic internal fix only"` preserved `done`.
   The next enablement exited 0 with interactive confirmation simulated only in the fixture.
3. Synthetic T-002 entered `in-progress`. Review and direct completion without an outcome
   both exited 2; `validate` exited 1 and identified T-002; `gate request G4` exited 2.
4. The fixture recorded an update to `docs/business/user-guide.md`. T-002 transitioned to
   `review` and `done`; `validate` exited 0 with the synthetic fixture warning. A new G4
   request exited 0 and `status` showed it pending. No gate was approved. The temporary
   project was removed automatically.

## Remaining evidence

Local and hosted verification and walkthrough evidence do not establish release readiness or
the accuracy of any client document. Run hosted governance on the corrected candidate before
updating the tag or publishing. No product test commands, live GitHub tracker sync, or deployment
were run as part of this verification.
