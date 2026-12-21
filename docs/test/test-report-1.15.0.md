# Test report - v1.15.0 candidate

Date: 2026-12-16. Environment: Windows. Scope: CR-023 / REQ-070, baseline BL-016.
Required tier: T3. The detailed requirement-to-test mapping is in
[test-report-CR-023.md](test-report-CR-023.md).

## Results

| Check | Command / evidence | Result |
|---|---|---|
| Governance test suite | `python -X utf8 -m unittest discover -s sdlc\tools -v` | 309 passed, 0 failed, 0 skipped |
| Documentation consistency suite | `python -X utf8 sdlc\tools\test_docs.py` | 18 passed, 0 failed |
| T3 synthetic walkthrough and documented command example | `python -X utf8 -m unittest discover -s sdlc\tools -k t3_synthetic_intake_to_release -k workflow_supersession_example -v` | 2 passed |
| Tracker and audit validation | `python sdlc\tools\sdlc.py validate` | Exit 0; warnings only for legacy D-001/D-002 unlinked baselines |
| Documentation outcomes | `python sdlc\tools\sdlc.py docs status` | Enabled; no missing outcomes |
| Traceability | `python sdlc\tools\sdlc.py trace --out docs\pm\traceability.md` | Generated; REQ-070 is covered by T-181–T-185; D-015 is superseded by D-016 |
| Deployment state | `python sdlc\tools\sdlc.py deploy list`; `python sdlc\tools\sdlc.py status` | D-015 is superseded by D-016; status no longer recommends D-015 |
| Superseded approval execution check | `python sdlc\tools\sdlc.py deploy check D-015` | Exit 1 as expected; output identifies D-015 as superseded by D-016 |
| GitHub Project preview | `python sdlc\tools\sdlc.py issues sync --dry-run` | 0 planned writes; 303 unchanged |
| Previous release metadata | `gh release view v1.14.0 --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,publishedAt,body` | `isDraft=false`, published 2026-12-16; remote body matches the local release-notes file, including its pre-existing candidate disclaimer |
| Hosted governance | [Run 49817886788](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49817886788) | Passed on implementation commit `df547c72cb0ded198cb197aa4e29ceddd43e4d66`; GitHub emitted Node.js 20 deprecation warnings |
| Patch whitespace | `git diff --check` | Exit 0 |

The complete suite and hosted run verify the implementation commit. The current G4 candidate
adds release documentation, version metadata, and the tracker-only D-015 reconciliation; no
production code changed after that implementation commit. The full local suite was rerun for the
current working tree and passed with 309 tests, 0 failures, and 0 skips.

## Tracker-only reconciliation boundary

The owner separately confirmed and performed the human-only D-015 to D-016 supersession.
Validation confirms the audit record. This action changed tracker metadata only; it did not
deploy, publish, retag, or alter an environment.

## Unrun checks and limitations

- No configured product verification commands were run.
- No deployment or release publication was performed.
- Legacy baseline warnings for D-001 and D-002 remain.
