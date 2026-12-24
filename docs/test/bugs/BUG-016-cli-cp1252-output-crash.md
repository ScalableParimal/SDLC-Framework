# BUG-016: CLI crashes printing non-ASCII tracker text on a cp1252 console

Severity: medium (owner-confirmed) | Found in: v1.25.0, Windows/Python 3.14, cp1252 console | Task: T-299 | REQ: REQ-079

## Steps to reproduce

1. On Windows, use a console or redirected output whose encoding is cp1252, with
   `PYTHONIOENCODING` unset and `PYTHONUTF8=0`.
2. Have a change request whose title contains a non-ASCII character, for example `→`.
3. Run `python sdlc/tools/sdlc.py cr list`.

## Expected vs actual

- **Expected:** the command lists every change request and exits 0.
- **Actual:** the command stops with `UnicodeEncodeError: 'charmap' codec can't encode character
  '\u2192'` from the `print` in `cmd_cr_list` (`sdlc/tools/sdlc_cli/change_control.py`), and
  exits 1. The same happens with redirected output. Any command that prints non-ASCII tracker
  text is affected, including commands that write state before they print.

## Evidence (logs, screenshots)

- Manual reproduction in this repository (default cp1252 stdout): `cr list` failed at
  `change_control.py` line 208 with the error above, exit 1.
- New regression test before the fix:
  `python -m unittest test_sdlc.CliOutputEncodingTest` → `FAILED (failures=1)` with the same
  `UnicodeEncodeError`.

## Root cause

The CLI prints tracker text with plain `print`. Python encodes standard output with the console
code page and the `strict` error handler, so any character outside cp1252 raises an exception.
Nothing in the CLI entry point configured a tolerant error handler.

## Impact and gate review

- Affected: REQ-079 (behavior-compatible tracker CLI). There are no requirement, design or ADR
  changes, and no tracker data changes.
- Fix scope: the shared CLI entry point (`sdlc/tools/sdlc_cli/cli.py`, `main`). The MCP server
  runs the CLI in a subprocess and is covered through it. The installer and security CI entry
  points are unchanged.
- Gates: G1–G3 are reusable (no requirement, design or plan change). The fix ships in patch
  release v1.25.1, which needs G4 release readiness and deployment approval.

## Fix and regression test

- `cli.py`: `main` calls `_tolerate_unencodable_output()`, which reconfigures `sys.stdout` and
  `sys.stderr` with `errors="replace"` when the stream supports `reconfigure`. The stream
  encoding is unchanged, unencodable characters print as `?`, and in-memory streams used by tests
  are left alone.
- Regression test: `CliOutputEncodingTest.test_bug_016_req_079_cli_output_survives_cp1252_stdout`
  in `sdlc/tools/test_sdlc.py` runs `cr list` in a subprocess with `PYTHONIOENCODING=cp1252`
  and checks for exit 0 and the replaced title.
- Verified in this session: the new test passes, and the full tool suite
  (`python -m unittest discover -s . -p "test_*.py"` in `sdlc/tools`) ran 553 tests, OK.
- Owner Parimal Shere accepted the fix on 2026-12-24; T-299 is done and synced to GitHub #473.
  Release: patch v1.25.1.
