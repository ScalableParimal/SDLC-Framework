# Test report - v1.25.1 candidate

Date: 2026-12-24
Environment: Windows, Python 3.14.7 and Python 3.12.10; hosted Linux CI
Scope: patch release with two defect fixes on top of v1.25.0
- BUG-016 (T-299, REQ-079): CLI output on legacy-encoding consoles
- BUG-015 (T-298, REQ-071): APICM repair of moved citations

Candidate: `6f52ed4ea854dd471a137e957426c0d76eb18f32` on `release/R1.0-candidate`. Here
`sdlc/VERSION` is `1.25.1`. Later commits change only tracker state, traceability and
review/release documents.

## Results

| Check | Command / evidence | Result |
|---|---|---|
| BUG-016 regression test | `python -m unittest test_sdlc.CliOutputEncodingTest` (from `sdlc/tools`) | Failed before the fix with `UnicodeEncodeError: 'charmap' codec can't encode character '\u2192'`, and passed after it. The test runs `cr list` in a subprocess with `PYTHONIOENCODING=cp1252` and `PYTHONUTF8=0`, then checks exit 0 and the replaced title. |
| BUG-016 manual check | `python sdlc/tools/sdlc.py cr list` on this repository with `PYTHONIOENCODING` unset and `PYTHONUTF8=0` | Exit 0. Before the fix it exited 1 at `change_control.py` line 208. |
| BUG-015 regression tests | `ApicmRepositoryTest.test_req_071_bug_015_repair_retargets_record_with_pending_citation_refresh` and the refresh-survival assertion in `test_req_071_repair_acceptance_refuses_changed_accepted_record` | Passed in the full suites. |
| Full suite, Python 3.14 | `python -m unittest discover -s . -p "test_*.py"` (from `sdlc/tools`, after the version bump) | 553 run, OK. |
| Full suite, Python 3.12 | `py -3.12 -m unittest discover -s . -p "test_*.py"` (from `sdlc/tools`) | 553 run, OK, 1 skipped (the 3.14-only help golden, by design). |
| Split regression harness | `test_cli_split` (in the full suites) | Passed. Parser, help and transcript goldens are unchanged. |
| Hosted governance CI | [SDLC governance 51577625658](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51577625658) on `6f52ed4` | Success. Runs the full tracker suite on Linux, `validate`, and the APICM advisory. |
| Hosted APICM CI | [APICM CI 51577632034](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51577632034) on `6f52ed4` | Success. Ubuntu and Windows, Python 3.10 and 3.14. |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. The legacy D-001/D-002 baseline-link warnings remain. |
| Whitespace | `git diff --check` before the candidate commit | Exit 0. |
| Module size | `sdlc/tools/sdlc_cli/cli.py` | 1,115 lines, under the 2,500-line limit. |

## Failures, skips, and limitations

- No failures. The single 3.12 skip is the 3.14-only help golden.
- The cp1252 behavior was tested by forcing the stream encoding. No other legacy code page was
  tested; the same `errors="replace"` handling applies to any stream encoding.
- The installer, security CI and MCP server entry points were not changed. The MCP server runs the
  CLI in a subprocess, so it gets the fix through the CLI.
- APICM reports 13 pending citation-refresh proposals. The new BUG-016 test class in
  `test_sdlc.py` changed that file's whole-file fingerprint; the cited claims are unchanged. This
  is informational under ADR-022.
- This report is test evidence only. It is not a G4 approval, a release approval or deployment
  evidence.
