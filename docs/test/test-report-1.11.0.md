# Test report - v1.11.0 candidate

Date: 2026-12-14. Scope: CR-018, REQ-057–REQ-064, baseline BL-011.
Environment: Windows, Python 3.14.7. Candidate source commit:
`4afa5b1fdb2db9c6ea0d9cf724b49123f06adbc2` on `release/R1.0-candidate`. This report is an
evidence-only working-tree overlay updated after the hosted run; no source or tracker changes
were made after that candidate commit. This is not release approval or deployment authorization.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| Tracker suite | 160 | 160 | 0 | 0 | `python sdlc\tools\test_sdlc.py` |
| Documentation suite | 17 | 17 | 0 | 0 | `python sdlc\tools\test_docs.py` |
| CR-018 focused walkthrough | 1 | 1 | 0 | 0 | `python sdlc\tools\test_sdlc.py SdlcCliTest.test_req_057_064_cr018_synthetic_ba_walkthrough`; included in the tracker-suite count |
| Tracker validation | — | — | 0 | — | `python sdlc\tools\sdlc.py validate`: exit 0; legacy D-001/D-002 warnings |
| Traceability | — | — | 0 | — | `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: exit 0; REQ-057–REQ-064 covered |
| Whitespace | — | — | 0 | — | `git diff --check`: clean |
| Hosted governance CI | — | — | 0 | — | Run [49250340942](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49250340942): success; exact `headSha` matches candidate commit |

## Scope and evidence

The local tracker suite covers requirement maturity, owner endorsements, linked questions and
decisions, immutable rounds, triage, impact-based work pauses, clarification immutability,
business-readable baseline diffs, and legacy compatibility. The isolated CR-018 walkthrough
demonstrates the multi-round and post-baseline BA flow using disposable test fixtures only.
Synthetic confirmations are not approvals in this repository.

The documentation suite passed after preparing the v1.11.0 release plan, release notes, and
changelog version split. The traceability report maps all eight CR-018 must requirements to
completed tasks. The latest Project sync was owner-authorized and succeeded; its follow-up dry
run reported zero pending changes and 254 unchanged.

## Failures, skips, and limitations

- The first focused test invocation used the wrong unittest class name and failed during test
  discovery; the corrected focused run passed.
- An initial full-suite run was stopped before completion and is not counted. The completed
  tracker and documentation suite runs passed with zero failures and zero skips.
- Validation reports legacy/unlinked deployment warnings for D-001 and D-002; validation exits 0.
- Hosted governance run 49250340942 succeeded on the exact candidate SHA. Its only reported
  annotation was a non-blocking Node.js 20 deprecation notice for the pinned GitHub Actions.

## Requirement coverage

| Requirement | Evidence | Result |
|---|---|---|
| REQ-057 | Focused and tracker tests; synthetic walkthrough | Covered |
| REQ-058 | Focused and tracker tests; synthetic walkthrough | Covered |
| REQ-059 | Focused and tracker tests; synthetic walkthrough | Covered |
| REQ-060 | Focused and tracker tests; synthetic walkthrough | Covered |
| REQ-061 | Focused and tracker tests; synthetic walkthrough | Covered |
| REQ-062 | Focused and tracker tests; synthetic walkthrough | Covered |
| REQ-063 | Focused and tracker tests; synthetic walkthrough | Covered |
| REQ-064 | Focused and tracker tests; synthetic walkthrough | Covered |

## Exit criteria

Local test, validation, documentation, traceability, whitespace, and hosted CI checks passed for
the candidate source commit. The T3 verification evidence is complete. A fresh human G4 review
for CR-018 remains a separate release-readiness decision; the currently recorded G4 approval
predates BL-011 and is not treated as approval for this candidate.
