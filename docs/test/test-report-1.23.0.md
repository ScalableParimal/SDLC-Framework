# Test report - v1.23.0 candidate

Date: 2026-12-23
Environment: Windows, Python 3.14.7 and Python 3.12
Scope: CR-038 M2 (M85, T-278–T-283): opt-in risk-tiered change routing and combined change
reviews (REQ-077, REQ-036, REQ-049; ADR-027)
Candidate: uncommitted working tree on `release/R1.0-candidate`; the commit and hosted CI
results are recorded after push.

## T-283 — CR-038 M2 T3 walkthrough

| Check | Command / evidence | Result |
|---|---|---|
| Synthetic T3 walkthrough | `python -m unittest test_risk_routing.RiskRoutingT3WalkthroughTest -v` (from `sdlc/tools`) | 1 passed. A human-assigned Minor CR changes G2 through one combined review, RV-001, with G1/G3 reuse checked. A second, unassigned CR routes as Major; a combined review is refused both while unassigned and after a Major assignment, and G2/G3 are then approved sequentially. `status`, `trace` and the G3 evidence packet show both classes and the review source. No G4 or deployment event is written, and `gate check G4` still fails. `validate` exits 0. All decisions are synthetic test fixtures, not approvals. |
| Risk routing suite | `python -m unittest test_risk_routing` | 18 passed on 3.14 and 3.12. This covers opt-in default, unchanged disabled-mode output, uncertain/trigger → Major, agent proposal and non-TTY refusal, staleness, artifact-hash refusal, the tier floor, G4/deployment exclusion, a pending-gate refusal, a bug affecting G1, disabled routing, a G1 review creating a new baseline, and detection of a forged review. |
| Split regression harness | `python -m unittest test_cli_split` | Passed. Commands added after the split (`bug`, `risk-routing`, `cr risk`, `change-review`) are declared and stripped; every pre-existing parser, help and transcript golden matches. |
| Full suite, Python 3.14 | `python -m unittest discover -s sdlc/tools` | 501 passed, 0 failures, 0 errors (after the `sdlc/VERSION` bump to 1.23.0). |
| Full suite, Python 3.12 | `py -3.12 -m unittest discover -s sdlc/tools` | 501 run, OK, 1 skipped (the 3.14-only help golden, by design). |
| Documentation tests | `python -m unittest test_docs` | 22 passed. |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. The legacy D-001/D-002 baseline-link warnings remain. Routing is not enabled in this repository, so `status`/`trace` output is unchanged. |
| Module size | Line count of `sdlc/tools/sdlc_cli/*.py` | Largest is `qa.py` at 1,733 lines, under the 2,500-line limit. |
| Whitespace | `git diff --check` | Exit 0. |
| Hosted governance CI | Pending | To be recorded after the M85 commit is pushed. |

## Failures, skips, and limitations

- No local failures. The single 3.12 skip is the 3.14-only help golden.
- `cr list` still fails on `→` under a cp1252 console (pre-existing, reported separately).
- APICM reports 20 pending citation-refresh proposals (informational; unchanged by M85).
- The walkthrough is synthetic. Risk routing has not been enabled in this repository, and doing so is an owner decision.
- This is T-283 evidence only. It is not a G4 approval, a release approval or deployment evidence. Per the owner's decision, G4 is held until CR-038 completes.
