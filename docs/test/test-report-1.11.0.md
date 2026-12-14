# Test report - v1.11.0 candidate

Date: 2026-12-14. Scope: CR-018, REQ-057–REQ-064, baseline BL-011.
Environment: Windows, Python 3.14.7. Candidate revision is not finalized: `dc9c51c` is the
current base revision and the worktree contains uncommitted candidate changes. This report is
local verification evidence, not release approval or deployment authorization.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| Tracker suite | 160 | 160 | 0 | 0 | `python sdlc\tools\test_sdlc.py` |
| Documentation suite | 17 | 17 | 0 | 0 | `python sdlc\tools\test_docs.py` |
| CR-018 focused walkthrough | 1 | 1 | 0 | 0 | `python sdlc\tools\test_sdlc.py SdlcCliTest.test_req_057_064_cr018_synthetic_ba_walkthrough`; included in the tracker-suite count |
| Tracker validation | — | — | 0 | — | `python sdlc\tools\sdlc.py validate`: exit 0; legacy D-001/D-002 warnings |
| Traceability | — | — | 0 | — | `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md`: exit 0; REQ-057–REQ-064 covered |
| Whitespace | — | — | 0 | — | `git diff --check`: clean |
| Hosted governance CI | — | — | — | — | Not run on a final candidate commit |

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
- No hosted governance run was observed for the final candidate source revision because the
  worktree remains uncommitted.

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

Local test, validation, documentation, traceability, and whitespace checks passed. The T3
release exit criteria are **not met**: hosted governance CI must pass on the final reviewed
candidate commit, and a fresh human G4 review must cover CR-018. The currently recorded G4
approval predates BL-011 and is not treated as approval for this candidate.
