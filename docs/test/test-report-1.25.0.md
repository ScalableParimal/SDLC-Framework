# Test report - v1.25.0 candidate

Date: 2026-12-24
Environment: Windows, Python 3.14.7 and Python 3.12
Scope: CR-038 M4 (M87, T-290–T-297): local MCP server and Spec Kit v1.5.1 interoperability
(REQ-080, REQ-081, REQ-072; ADR-030)
Candidate: the T-297 commit on `release/R1.0-candidate` (hash recorded in the T-297 task evidence).

## T-297 — CR-038 M4 T3 walkthrough

| Check | Command / evidence | Result |
|---|---|---|
| Synthetic T3 walkthrough | `python -m unittest test_speckit.McpSpecKitT3WalkthroughTest -v` (from `sdlc/tools`) | 1 passed. A synthetic Spec Kit feature folder is previewed and applied with the typed phrase: 4 proposed requirements and 2 blocking questions. A stdio MCP session (`2025-11-25`, Assisted profile) lists only read-only tools. It reads the requirement list, one requirement (`proposed`, with its `#US2` source), the questions and `validate`. The excluded `speckit_import` is refused, and tracker files are byte-identical afterwards. The questions are answered, and G1–G3 are approved through the normal human path. A second MCP session reads `BL-001`, a task and the baselined requirements. `speckit export` writes a folder that re-parses with no errors, has no omitted G3 artifacts, and lists all 4 requirements and 2 tasks. Tracker state and the source folder are unchanged, and `validate` exits 0. |
| MCP suite | `python -m unittest test_mcp` | 21 passed. Covers protocol negotiation and refusal, pre-initialize handling, JSON-RPC errors, closed schemas, exclusions checked against the real parser, the tool-table check, autonomy gating with fail-closed and per-call recheck, option-injection and path containment, failure mapping, no shell or stdin, no network imports, and a stdio round trip on a sample project. |
| Spec Kit suite | `python -m unittest test_speckit` | 11 passed (10 plus the walkthrough). Covers read-only preview, proposed-only apply, idempotency and changed-item reporting, refusals that write nothing, malformed-structure reporting, folder containment, the CR requirement after G1, export layout and manifest, destination and approval refusals, and omission of G3 artifacts that changed. |
| Split regression harness | `python -m unittest test_cli_split` | Passed in the full suites. The new commands (`task/cr/req show`, `speckit`) are declared, and every existing parser, help and transcript golden matches. |
| Full suite, Python 3.14 | `python -m unittest discover -s sdlc/tools` | 551 passed, 0 failures, 0 errors (after the `sdlc/VERSION` bump to 1.25.0). |
| Full suite, Python 3.12 | `py -3.12 -m unittest discover -s sdlc/tools` | 551 run, OK, 1 skipped (the 3.14-only help golden, by design). |
| Documentation tests | `python -m unittest test_docs` | Passed (in the full suites and in the T-296 targeted run). |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. The legacy D-001/D-002 baseline-link warnings remain. |
| Module size | Line count of `sdlc/tools/sdlc_cli/*.py` and `sdlc_mcp.py` | The largest is `qa.py` at 1,733 lines. `speckit.py` has 659, `record_views.py` 26 and `sdlc_mcp.py` 468. All are under the 2,500-line limit. |
| Whitespace | `git diff --check` | Exit 0. |
| Hosted governance CI | Run after push | Recorded in the T-297 task evidence. |

## Failures, skips, and limitations

- Hosted CI run 51542633883 on `3e41b9b` failed one test on Linux:
  `test_req080_documentation_paths_must_stay_inside_the_repository`. On POSIX, `C:/Windows/x.md`
  parses as a relative path, so the MCP `contained_path` check accepted it. A backslash `..\`
  would have slipped through the same way. The fix applies the Windows path rules on every
  platform. The test now also covers `docs\..\..\x.md` and `C:x.md`, and the fix was re-verified
  in hosted CI (see the T-297 task evidence).
- No local failures. The single 3.12 skip is the 3.14-only help golden.
- All Spec Kit fixtures are synthetic files shaped like v1.5.1 output. No folder produced by the
  real Spec Kit CLI was imported, and none of its tools consumed the exported folder.
- MCP was exercised over stdio with this repository's own client code only. No third-party MCP
  host (for example VS Code) was connected. The `.vscode/mcp.json` example is documentation, not
  verified host behavior.
- Requirements imported from `FR-nnn` lines have no acceptance criteria. `validate` warns about
  them until a BA adds criteria during clarification. A must-have import also needs a plan task
  before G3, like any other requirement.
- `cr list` still fails on `→` under a cp1252 console (pre-existing, reported separately).
- APICM reports 20 pending citation-refresh proposals (informational; unchanged by M87).
- This is T-297 evidence only. It is not a G4 approval, a release approval or deployment
  evidence. G4 for the held v1.22.0–v1.25.0 candidates is the owner's decision.
