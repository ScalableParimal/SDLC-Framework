# ADR-029: Modular tracker CLI package

Status: Proposed for G2 review under approved CR-038 · Date: 2026-12-23 · Requirements: REQ-079, REQ-065, REQ-066, REQ-067, REQ-068

## Context

`sdlc/tools/sdlc.py` is a single 17,210-line module with about 422 top-level functions and
classes. Its size slows review and makes agent-assisted changes riskier. REQ-079 (answer to
Q-027) requires a standard-library domain split, no module over 2,500 lines, and the CLI kept
unchanged:
- `sdlc.py` remains the entry point;
- commands, arguments, output, exit codes, state and history are unchanged;
- existing tests pass without changes to assertions.

The existing tests patch 102 `sdlc.<name>` attributes, for example `now` (17), `run_gh` (15),
`confirm_human` (12), `subprocess`, `verification_input_fingerprint` and
`windows_sandbox_reason`. After a split, a patch on the facade does not affect a function
defined and looked up in another module. Only `test_sdlc.py` and `test_apicm.py` import `sdlc`.
The installer copies the whole `sdlc/` tree (`MANIFEST` in `install.py`), so new files are
installed and receipt-tracked without manifest changes.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Package `sdlc/tools/sdlc_cli/` with domain modules and a seams module; `sdlc.py` is a thin entry and re-export facade | Clear namespace; one place for side-effect seams; facade keeps `import sdlc` working | Test patch targets must be retargeted |
| Flat sibling modules `sdlc_*.py` next to `sdlc.py` | Matches the `security_*.py` precedent | Crowds `sdlc/tools/`; same patching issue |
| Facade resolves seams dynamically from the `sdlc` module, so tests need no edits | Zero test edits | Hidden coupling and circular-import risk; hard to reason about |

## Decision

1. Create the package `sdlc/tools/sdlc_cli/`. Its domain modules cover:
   - store and state I/O;
   - requirements, discussion and baselines;
   - change requests and impact;
   - gates;
   - tasks, bugs and batches;
   - deployments;
   - verification;
   - GitHub sync and import;
   - autonomy;
   - QA;
   - documentation outcomes;
   - reports and trace;
   - validation;
   - CLI parser and dispatch.

   G3 finalizes the module list from measured line counts. Every module stays at or below
   2,500 lines.
2. Put the side-effect seams in `sdlc_cli/seams.py`: clock (`now`), GitHub (`run_gh`), human
   confirmation (`confirm_human`), and process, filesystem and OS handles. Domain modules call
   them through the module (`seams.now()`) rather than binding names at import time, so a
   single patch target controls each seam.
3. `sdlc.py` keeps the shebang and usage docstring. It adds `sdlc/tools` to the import path when
   run as a script, re-exports the public and test-used names explicitly, and calls the package
   `main`. `python sdlc/tools/sdlc.py …` and `import sdlc` keep working.
4. The only test edits allowed are changes to the patch-target strings and objects, retargeted to
   the module where each name is looked up. A committed check script compares the test diff and
   fails if any changed line is not a patch target. Assertion lines stay byte-identical.
5. Add regression checks:
   - CLI help for every command and subcommand matches a captured golden copy;
   - representative command output and exit codes match on a synthetic project;
   - a module-size check enforces the 2,500-line limit;
   - an import check confirms no dependency outside the standard library.
6. Move code mechanically, one domain at a time, in dependency order. Do not change behavior
   during the split. Any defect found is recorded separately and not fixed inside a move.
7. Add tests for install, upgrade and export of the new module set (REQ-065 to REQ-068),
   including upgrading a synthetic project installed with the previous release and pruning the
   obsolete content of the old single module.

The owner selected the package-with-seams option for G2 review. This ADR is not accepted until
G2 approval.

## Consequences

- Later features (ADR-027, ADR-028, ADR-030) are built on the package. The split is milestone M1
  and comes first.
- `sdlc.py` shrinks to a small facade. Code reviews and APICM citations point to domain modules.
  Existing APICM records that cite `sdlc.py` symbols become invalid and need repair proposals;
  this is expected.
- Product-owned code that imported private `sdlc` helpers keeps working only for re-exported
  names. Other private names are not a supported interface.
- T3 applies. Evidence must include the full existing test suites, the diff check that patch
  targets are the only test changes, golden help and output comparisons, and the
  install/upgrade/export walkthrough.
