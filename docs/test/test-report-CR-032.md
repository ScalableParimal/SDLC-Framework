# Test report - CR-032 APICM maintenance automation (T2)

- Date: 2026-12-22
- CR-032 implementation test base: `3923cc93226fb8f21cb2a9fe28135d42df236a28` (initial
  candidate; the release candidate was later corrected to set the framework version to 1.20.0)
- Environment: Windows, Python 3.14.7; local APICM index using SQLite FTS5

## Summary

| Suite or check | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| APICM regression suite | 31 | 31 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_apicm.py` |
| Tracker regression suite | 222 | 222 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_sdlc.py` |
| Installer regression suite | 30 | 30 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_install.py` |
| Documentation regression suite | 21 | 21 | 0 | 0 | `python -m unittest discover -s sdlc\tools -p test_docs.py` |
| Tracker validation | – | – | 0 | – | `python sdlc\tools\sdlc.py validate`: exit 0; legacy D-001/D-002 warnings remain |
| Whitespace check | – | – | 0 | – | `git diff --check`: clean |

No test failures or skips were reported.

## T2 walkthrough and product-knowledge state

- The final `python sdlc\tools\sdlc.py apicm refresh` left the index unchanged (20 records),
  reported zero invalidations, and created no new proposals.
- The preceding code-review refresh created six citation-refresh proposals. Each was inspected
  with `apicm proposal show`; the claims were unchanged and only citation metadata was proposed.
- The current queue contains 7 pending proposals: 6 citation-refresh proposals for
  `PK-APICM-INDEX-FRESHNESS`, `PK-APICM-OPT-IN-FALLBACK`, `PK-NEUTRAL-CR-AUDIT`,
  `PK-APICM-OWNER-REVIEW`, `PK-APICM-BOUNDED-CONTEXT`, and `PK-APICM-IMPACT-CANDIDATES`;
  plus 1 invalidation proposal for `PK-UX-REFERENCES-OFFLINE`.
- A read-only batch preview included the six citation-refresh proposals with zero stale and zero
  excluded items. No batch confirmation, acceptance, or rejection was performed. The synthetic
  CLI regression test applies a two-item batch only inside a temporary test repository.
- No accepted product-knowledge record files changed during the walkthrough.

The original CR-032 observation of 22 obsolete proposals and 2 citation changes was not reproduced
as a current-queue count: the final repository queue differs. The implementation scenarios are
covered by temporary-project tests; the live queue was not modified to recreate historical state.

## Requirement and task coverage

| Suite or case | Requirement | Tasks | Result and limit |
|---|---|---|---|
| Evidence recovery, supersession, and one-pending-proposal reconciliation | REQ-071 | T-238, T-241 | Covered by focused temporary-repository tests. |
| Citation-only proposal generation and accepted-record immutability | REQ-071 | T-239, T-241 | Covered; proposal claims remain unchanged and no accepted record is written during refresh. |
| Batch confirmation binding, record/evidence rechecks, exclusions, reviewer authorization, and recovery after partial writes | REQ-071 | T-240, T-241 | Covered by focused tests, including tampered record identity and citation line/symbol metadata. |
| APICM, tracker, and documentation regression suites | REQ-071 | T-241 | All three local suites passed; hosted and cross-platform checks were not run for this candidate. |
| User, developer, operations, and shared-workflow guidance | REQ-071 | T-242 | Updated; documentation regression suite passed. |
| Current-repository refresh and read-only batch preview | REQ-071 | T-243 | Completed without accepting or rejecting live proposals; current counts are recorded above. |

## Failures, skips, defects, and unrun checks

- Failures: none.
- Skips: none.
- New defects identified: none.
- The full `unittest` discovery suite was not run; the three CR-032-required suites were run
  separately.
- Hosted governance CI and the Windows/Linux, Python 3.10+ matrix were not run for this
  uncommitted candidate.
- Live owner/delegate acceptance was not run. The seven pending proposals remain for owner review.

## End-of-change GitHub sync

The confirmed sync against `ScalableParimal/5` created milestone M75 and issues #394–#400,
updated 20 issue bodies, closed 7 completed issues, and linked T-238 through T-242 under REQ-071.
The first run stopped while linking T-243 because issue node IDs were unavailable in that run.
An authorized recovery linked T-243 and set the 32 remaining Project fields. A fresh preview then
showed 5 dependency-reference body updates for T-239–T-243; after a separate explicit
confirmation, those updates were applied. The final `python sdlc\tools\sdlc.py issues sync
--dry-run` reported 0 creates, updates, closes, reopens, links, unlinks, or Project-field changes,
with 387 items unchanged.

## Hosted CI evidence

The initial workflows ran against commit
`3923cc93226fb8f21cb2a9fe28135d42df236a28` via `workflow_dispatch`:

- [SDLC governance run 51032536656](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51032536656)
  and [APICM CI run 51032536483](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51032536483)
  passed, but that commit was not release-eligible because it still reported version 1.19.0.

The version-corrected candidate is
`dad3de7341f836508ce2bc4caa6681f789f56c71` (`sdlc/VERSION` = `1.20.0`). On that exact commit:

- [SDLC governance run 51036990057](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51036990057)
  passed tracker self-test, validation, and traceability summary.
- [APICM CI run 51036990090](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51036990090)
  passed on Ubuntu and Windows with Python 3.10 and 3.14.

The corrected-candidate runs emitted non-failing Node.js 20 deprecation warnings for
`actions/checkout@v4` and `actions/setup-python@v5`.

## Draft release verification

- The annotated `v1.20.0` tag resolves to candidate commit
  `dad3de7341f836508ce2bc4caa6681f789f56c71`, whose `sdlc/VERSION` is `1.20.0`.
- The [GitHub Release draft](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/untagged-8bf2a5e22ee646f0498c)
  is unpublished and its body matches `release-notes-1.20.0.md`.
- D-023 remains approved; no deployment outcome has been recorded and the draft has not been
  published.

## Exit criteria

Local T2 regression, installer, documentation, tracker-validation, refresh, and read-only preview
evidence is assembled. Hosted checks passed on the version-corrected candidate. D-023 approval is
recorded; the annotated tag and unpublished draft release were verified. The historical
22-obsolete/2-citation queue was not reproduced because it is no longer the current queue; no live
proposal decision was made.
