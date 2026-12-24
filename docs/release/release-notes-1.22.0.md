# Release notes - v1.22.0

Draft release-candidate notes. Publication requires G4 approval and a separate deployment approval.

Requirement baseline: [BL-031](../requirements/baselines/BL-031/manifest.json).

Scope: [CR-038](../requirements/changes/CR-038.md) milestone M1 (M84, T-270–T-277) only: the
modular tracker CLI package (REQ-079, REQ-026; [ADR-029](../adr/ADR-029-modular-tracker-cli.md)).
Risk routing (M85), GitHub approval evidence (M86) and MCP/Spec Kit interoperability (M87) are
planned as later releases and are not part of v1.22.0.

## Highlights

- The 17,000-line tracker CLI is now split into the `sdlc/tools/sdlc_cli/` package of focused,
  standard-library modules, each at most 2,500 lines.
- No user-visible behavior changes: command names, options, help, output, exit codes and
  tracker state are unchanged.

## Changes

### Modular tracker CLI (CR-038 M1; REQ-079, REQ-026)

`sdlc/tools/sdlc.py` remains the documented entry point. It is now a thin compatibility facade
that re-exports the names existing callers import and delegates to `sdlc_cli.cli.main`. A new
regression harness (`test_cli_split.py`) compares the parser, help and a representative command
transcript with goldens captured from the unsplit CLI. It also enforces the module size limit and
standard-library-only imports, and allows only patch-target changes to existing tests.

### Install, upgrade and handover export (REQ-026)

Upgrading from v1.21.0 adds the package files and updates `sdlc.py`, with each file recorded in
the installation receipt. Handover export treats the package as framework-owned.
`__pycache__` is never installed.

## Upgrade / migration notes

- Run the usual reviewed upgrade: `python sdlc/tools/install.py <target>`, then
  `--apply-plan <digest>`. Expect 28 added `sdlc/tools/sdlc_cli/*.py` files and an updated
  `sdlc/tools/sdlc.py`. No files are pruned and no tracker state is migrated.
- Code that **patches** tracker internals through `sdlc.<name>` (for example in custom tests) must
  patch `sdlc_cli.seams` or the owning `sdlc_cli.<module>` instead; patching the re-exported
  name no longer changes behavior. Plain imports from `sdlc` continue to work.

## Known limitations

- After the split, all 20 APICM citations to moved tracker code are reported invalid. This
  report is informational and changes no accepted records.
- Exact help-text golden comparison runs only on Python 3.14; other versions compare
  parser structure and transcripts.
- `cr list` can fail on a cp1252 Windows console because of a `→` character. This defect
  predates the split and is tracked for a separate fix.
