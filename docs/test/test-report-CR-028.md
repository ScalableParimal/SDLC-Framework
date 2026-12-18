# Test report — APICM verification (CR-028; T-207, T-209)

Date: 2026-12-18

Commit/build: base revision `b7e95ae`; pilot evidence generated from the current worktree

Environment: Windows; Python 3.14.7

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
| Synthetic T2 disabled-path walkthrough | 1 | 1 | 0 | 0 | `sample create --dir <isolated-temp-path> --phase implement`; then sample `status`, `apicm status`, disabled `context`, and `validate` |
| Traceability and tracker validation | 2 | 2 | 0 | 0 | `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`; `python sdlc/tools/sdlc.py validate` |

APICM achieved mean recall@10 of 100% with zero misses for the critical T-098 labels. The
conservative estimated median token reduction is **-47.5%** (an estimated 47.5% increase), so
the 30% reduction target is **not met**. This is an estimate, not a measured model-token result.

## Failures and skips (all of them)

- NFR-04's estimated median reduction target was not met. The value is negative because the
  APICM-side estimate includes both retrieved context and the implementation/test evidence
  needed to validate the retrieved records.
- No test suites were skipped in this pilot. Framework regression suites, the T-209 T2
  walkthrough, and hosted governance CI were not run as part of T-207; they are reported
  separately below, not attributed to the pilot.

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
| APICM, tracker, and documentation regression suites | REQ-071 | T-209 | Passed locally | 19 APICM, 192 tracker, and 20 documentation tests passed. These results do not replace hosted governance or Windows/Linux CI. |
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

Created an isolated synthetic sample at implementation phase. Its status showed synthetic G1–G3
fixture decisions, G4 not requested, and the next step as testing. APICM status was disabled;
the context command refused retrieval with an explicit opt-in error, and no APICM cache was
created. No real gate was approved; sample G1–G3 remained synthetic fixture decisions. Sample
`validate` exited 0 while warning that the project and
G1–G3 decisions were synthetic and that `.github/instructions/product.instructions.md` was
missing. This walkthrough verifies the opt-out fallback path; it does not represent a full
enabled-path demonstration or human gate approval.

The generated [traceability report](../pm/traceability.md) maps REQ-071 to T-209 as in progress.
The [v1.16.0 deployment plan](../release/deployment-plan-1.16.0.md) now identifies BL-021 and
marks the prior candidate commit/CI as stale. Fresh hosted governance CI on the reviewed commit
and the T-196 Windows/Linux APICM CI evidence remain outstanding.

## Unverified requirements or tasks

- NFR-04's 30% median token-reduction target remains unmet under this conservative estimate.
- Hosted governance CI on the reviewed commit and T-196's hosted Windows/Linux APICM matrix remain
  pending; T2 evidence is not complete.
- Framework suites outside the APICM, tracker, and documentation suites were not run for T-209.

## Exit criteria — not met

The recall and critical-miss criteria are met, but the NFR-04 token-reduction target is not.
The estimated comparison is not a model-token measurement. The T2 disabled-path walkthrough and
local suites are recorded, but hosted governance CI and the Windows/Linux APICM matrix are
outstanding. Do not report the NFR-04 target or full T2 exit criteria as passed.
