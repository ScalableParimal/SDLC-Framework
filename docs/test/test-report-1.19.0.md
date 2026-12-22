# Test report - v1.19.0 candidate

- Change: CR-031
- Requirement baseline: BL-024
- Candidate release commit: `3096607ff40d3507dc8ca80ec02a74b1969cfba1`
- Environment: Windows, Python 3.14.7. GitHub tests use fake responses; deployment is simulated.
- No tag has been created and no release has been published.

## Verified results

| Check | Command / evidence | Result |
|---|---|---|
| Full framework regression | `python -X utf8 -m unittest discover -s sdlc\tools -v` | 410 passed, 0 failures, 0 skips. |
| Documentation tests | `python -X utf8 -m unittest discover -s sdlc\tools -p test_docs.py -v` | 21 passed after the v1.19.0 release artifact updates. |
| Synthetic T3 walkthrough | `python -X utf8 -m unittest discover -s sdlc\tools -k t3_synthetic_qa_intake_to_release -v` | 1 passed in an isolated project; included in the full suite. All gate and deployment decisions were synthetic test data. |
| Tracker validation | `python sdlc\tools\sdlc.py validate` | Exit 0. Existing warnings identify legacy D-001/D-002 records without linked approved baselines. |
| Traceability | `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md` | Exit 0. All must requirements and CR-031 REQ-073–REQ-076 are covered by tracker tasks. |
| Documentation outcomes | `python sdlc\tools\sdlc.py docs status` | Product documentation is enabled; no task outcomes are missing. |
| Hosted governance CI (implementation commit) | [Run 50978145228](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50978145228) | Success on `cb263c3f33828edb226f661dd1ee6aab01393f39`. Tracker self-test, validation, and traceability summary passed. Existing Node.js 20 deprecation annotation was non-blocking. |
| Hosted governance CI (v1.19.0 candidate) | [Run 50986538359](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50986538359) | Success on exact candidate release commit `3096607ff40d3507dc8ca80ec02a74b1969cfba1`. Tracker self-test, validation, and traceability summary passed. Existing Node.js 20 deprecation annotation was non-blocking. |
| Repository QA state | `python sdlc\tools\sdlc.py qa status` | Integration disabled. No real build, test environment, or regression plan was supplied; optional real-project QA readiness was not run. |

## Detailed CR-031 evidence

The [CR-031 test report](test-report-CR-031.md) records the focused behavior coverage and
synthetic walkthrough details. The walkthrough verifies disabled, advisory, and selected-strict
paths; audited skips remain skips; and test-fixture approvals are not real project decisions.
It does not establish real-product QA outcomes or approve a release.

## Limitations

Governance CI passed on the exact candidate release commit. Keep that SHA as the proposed tag
target; do not tag a later evidence-only commit. Existing D-001/D-002 validation warnings are
unrelated legacy baseline-link warnings and remain visible.
