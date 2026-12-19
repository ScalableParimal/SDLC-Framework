# Test report — APICM verification (CR-028; T-207, T-209, T-210)

Date: 2026-12-19

Original pilot commit: `4fc79f068b5e4cbca7ce9c750a1df8f114f5215d`
Follow-up fix commit: `6f852eae848a5571fb7ff1577ac6c8f55ed66204`

Environment: Local Windows; Python 3.14.7 and 3.12.10. Hosted APICM CI: Ubuntu and Windows,
Python 3.10 and 3.14. Hosted governance CI: Ubuntu, Python 3.12.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / evidence |
|---|---:|---:|---:|---:|---|
| Accepted APICM records validated | 20 | 20 | 0 | 0 | `python sdlc/tools/sdlc.py apicm validate --path docs/product-knowledge/records` |
| FTS5 index refresh | 20 | 20 | 0 | 0 | `python sdlc/tools/sdlc.py apicm refresh --path docs/product-knowledge/records` |
| Owner-labeled top-10 retrieval | 10 tasks | 10 | 0 | 0 | Per-task rankings and labels in [pilot evidence](apicm-pilot-evidence.json); retrieval inspection budget 100,000 |
| NFR-04 estimated median reduction ≥30% | 1 | 0 | 1 | 0 | Conservative estimate and per-task calculation in [pilot evidence](apicm-pilot-evidence.json) |
| APICM regression suite | 19 | 19 | 0 | 0 | `python -X utf8 -m unittest discover -s sdlc\tools -p test_apicm.py` |
| Tracker regression suite | 192 | 192 | 0 | 0 | `python -X utf8 sdlc\tools\test_sdlc.py` |
| Documentation regression suite | 20 | 20 | 0 | 0 | `python -X utf8 sdlc\tools\test_docs.py` |
| Full local unittest discovery | 338 | 338 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc\tools -v` |
| Hosted APICM CI matrix | 4 jobs | 4 | 0 | 0 | [Run 50293927013](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50293927013), commit `4fc79f068b5e4cbca7ce9c750a1df8f114f5215d` |
| Hosted SDLC governance CI | 1 workflow | 1 | 0 | 0 | [Run 50293927011](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50293927011), commit `4fc79f068b5e4cbca7ce9c750a1df8f114f5215d` |
| Synthetic T2 disabled-path walkthrough | 1 | 1 | 0 | 0 | `sample create --dir <isolated-temp-path> --phase implement`; then sample `status`, `apicm status`, disabled `context`, and `validate` |
| Traceability and tracker validation | 2 | 2 | 0 | 0 | `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`; `python sdlc/tools/sdlc.py validate` |
| T-210 APICM regression suite | 20 | 20 | 0 | 0 | `python -X utf8 -m unittest discover -s sdlc\tools -p test_apicm.py` |
| T-210 tracker and documentation suites | 212 | 212 | 0 | 0 | `python -X utf8 sdlc\tools\test_sdlc.py` (192); `python -X utf8 sdlc\tools\test_docs.py` (20) |
| T-210 hosted APICM matrix and governance | 5 jobs | 5 | 0 | 0 | [APICM run 50348786365](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50348786365) and [governance run 50348786343](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50348786343), commit `6f852ea` |
| Synthetic T2 enabled-path follow-up | 1 | 1 | 0 | 0 | Disposable sample: owner-enabled APICM, static discovery, context path-only fallback, and `validate`; details below |

APICM achieved mean recall@10 of 100% with zero misses for the critical T-098 labels. The
conservative estimated median token reduction is **-47.5%** (an estimated 47.5% increase), so
the 30% reduction target is **not met**. This is an estimate, not a measured model-token result.

## Failures and skips (all of them)

- NFR-04's estimated median reduction target was not met. The value is negative because the
  APICM-side estimate includes both retrieved context and the implementation/test evidence
  needed to validate the retrieved records.
- The initial governance run and its retry both failed validation because Git normalized the
  RD-001 and RD-002 discussion snapshots differently across platforms. Byte-preserving
  `.gitattributes` files were added for both snapshot directories; the follow-up governance run
  passed. See [run 50285278730](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50285278730)
  and the successful [run 50293927011](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50293927011).
- No test suites were skipped in this pilot. Framework regression suites, the T-209 T2
  walkthrough, and hosted CI were not run as part of T-207; they are reported separately below,
  not attributed to the pilot.

## Defects

| BUG | Severity | Status |
|---|---|---|
| None opened from this pilot | — | The NFR-04 shortfall is reported as an unmet criterion, not silently classified as a defect. |

## Requirement coverage (from traceability.md)

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Redacted evidence / coverage limits |
|---|---|---|---|---|
| 10-task owner-labeled retrieval pilot | REQ-071 | T-207 | Partial | 100% recall@10; zero critical misses. Task briefs are historical paraphrases from the same repository corpus and may bias recall upward. |
| Conservative context-size comparison | REQ-071 (NFR-04) | T-207 | Not met | Median estimated reduction -47.5%; `ceil(UTF-8 bytes / 3)` is approximate and is not a model tokenizer. |
| APICM record validation and FTS5 refresh | REQ-071 | T-207 | Passed | 20 accepted records validated and indexed. Records use `test-referenced`, not `verified`; the T-209 suites ran separately and do not establish owner validation of every record. |
| APICM, tracker, and documentation regression suites | REQ-071 | T-209 | Passed locally | 19 APICM, 192 tracker, 20 documentation, and 338 full-discovery tests passed locally. |
| Hosted APICM matrix and governance checks | REQ-071 | T-196, T-209 | Passed, observed | APICM matrix passed on Ubuntu/Windows with Python 3.10/3.14; governance passed on commit `4fc79f0`. Run links are listed above. Results were observed through GitHub check status; raw logs were not fetched. |
| Synthetic implementation-phase fallback walkthrough | REQ-071 | T-209 | Partial | APICM was disabled in the sample; context retrieval refused with no cache write. G1–G3 were synthetic fixture decisions and G4 remained not requested. Sample validation also warned that product instructions were missing. |
| Traceability and tracker validation | REQ-071 | T-209 | Passed with warnings | Traceability was regenerated; `validate` exited 0 with legacy D-001/D-002 baseline warnings. |

## Method and limitations

The baseline estimate uses the selected implementation-function and regression-test/documentation
spans for each task. The APICM estimate uses the actual task-context estimate at a 2,000-token
budget, plus the same implementation excerpts and cited test/documentation excerpts needed to
validate the owner-labeled gold records. Both use `ceil(UTF-8 bytes / 3)`; task briefs are
excluded from both sides. Exact source spans, fingerprints, labels, rankings, and per-task
estimates are in [pilot evidence](apicm-pilot-evidence.json).

At the 2,000-token budget, estimated returned context ranged from 1,762 to 1,974 tokens and was
truncated for every task. All gold records remained in the returned set. The 100,000-token
inspection budget was used to inspect ranked results for top-10 recall; it was not used as the
task context budget.

The 10 historical task briefs were paraphrased from the same repository used for records and
tests, which may bias retrieval upward. The byte-based estimates do not establish same-model
token savings, latency reduction, or production performance.

## T2 walkthrough and readiness

The original T-209 walkthrough created an isolated synthetic implementation-phase sample. APICM
was disabled; context retrieval refused with an explicit opt-in error, and no APICM cache was
created. No real gate was approved. Sample `validate` exited 0 while warning that its project and
G1–G3 decisions were synthetic and that `.github/instructions/product.instructions.md` was
missing. This verifies the opt-out path only.

On 2026-12-19, a second disposable implementation-phase sample was created at
`%TEMP%\sdlc-apicm-t2-20261219-0955`. The owner enabled APICM in that sample through the
interactive `ENABLE APICM` confirmation. `apicm discover` returned four documentation/requirements
paths in `static-local` mode, with no source values or technology signals. An enabled
`apicm context` request returned `path-only-fallback`, listing three relevant paths and explicitly
warning that the sample has no accepted-record index. It returned no accepted records and made no
claim that the paths establish behavior. Sample `validate` exited 0 with expected warnings for
synthetic G1–G3 fixture decisions and the missing sample product-instructions file. No real
project configuration or lifecycle decision was changed.

The enabled sample exercised owner opt-in, discovery, context fallback, and validation; it did
not demonstrate retrieval from accepted knowledge records because the sample has none. The
automated `test_req_071_budgeted_context_returns_ranked_record_citations` covers accepted-index
retrieval, citations, budgeting, and stale-record fallback. The walkthrough does not itself
validate the sample's underlying product behavior or substitute for human lifecycle approvals.

The generated [traceability report](../pm/traceability.md) maps REQ-071, T-209, and T-210 as done.
The [v1.16.0 deployment plan](../release/deployment-plan-1.16.0.md) now identifies BL-021 and
marks the prior candidate commit/CI as stale. The hosted checks passed on the reviewed APICM PR
commit `4fc79f0`; this is not a release candidate approval or G4 decision.

## Unverified requirements or tasks

- NFR-04's 30% median token-reduction target remains unmet under this conservative estimate.
- The pilot did not measure same-model token savings, production latency, or production performance.
- The sample walkthrough did not exercise accepted-index retrieval; that path is covered by the
  focused automated test noted above.
- The existing G4 record is not a new approval for the follow-up commit or a deployment approval.

## Exit criteria — T2 walkthroughs recorded with limits; NFR-04 remains unmet

The disabled and enabled-path sample walkthroughs, local suites, hosted governance workflow, and
hosted Windows/Linux APICM matrix are recorded with their limits. The enabled sample followed
the explicit no-accepted-index fallback; accepted-index behavior is covered by automated tests.
The pilot's NFR-04 token-reduction target remains unmet; do not claim verified token savings.
This report does not grant G4 approval, deployment approval, or release approval.
