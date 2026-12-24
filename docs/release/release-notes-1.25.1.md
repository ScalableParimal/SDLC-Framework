# Release notes - v1.25.1

Draft patch-release notes. Publication requires G4 approval and a separate deployment approval.

Scope: two defect fixes on top of the published
[v1.25.0](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.25.0). There are no
new commands, options, state files or requirement changes.

## Fixes

- **CLI output on legacy consoles (BUG-016, T-299, REQ-079).** Tracker commands no longer stop
  with `UnicodeEncodeError` when they print non-ASCII tracker text, such as a CR title containing
  `→`, to a console or redirected output that uses a legacy encoding like Windows cp1252.
  Characters the stream cannot encode are printed as `?`. Stored tracker data is unchanged. See
  [BUG-016](../test/bugs/BUG-016-cli-cp1252-output-crash.md).
- **APICM repair of moved citations (BUG-015, T-298, REQ-071).** `apicm proposal repair` now
  accepts a pending `citation-refresh` proposal as its source. Owners can retarget a record whose
  cited symbol moved to another module and review the repair through the normal accept path. A
  pending repair also survives a refresh that keeps its source proposal. See
  [BUG-015](../test/bugs/BUG-015-apicm-retarget-moved-citation.md).

See the [CHANGELOG](../../CHANGELOG.md) section 1.25.1.

## Upgrade / migration notes

- Run the usual reviewed upgrade: `python sdlc/tools/install.py <target>`, then
  `--apply-plan <digest>`. The upgrade updates `sdlc/tools/sdlc_cli/cli.py`,
  `sdlc/tools/apicm_index.py`, `README.md` (the `apicm proposal repair` description), the tool
  tests and `sdlc/VERSION`. No tracker state is migrated.
- Setting `PYTHONIOENCODING=utf-8` is no longer needed to avoid the crash. It is still
  recommended when you want non-ASCII text shown exactly instead of as `?`.

## Known limitations

- On a legacy console, characters outside the console encoding are shown as `?`. This affects
  only the display, not tracker data.
- The installer, security CI and MCP server entry points were not changed. The MCP server runs
  the CLI in a subprocess, so it gets the fix through the CLI.
- The limitations listed for v1.25.0 still apply, apart from the `cr list` cp1252 defect, which
  this release fixes.
