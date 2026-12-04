# BUG-001: GitHub Project dry-run rejects authentication scope metadata

Severity: medium
Found during planned 1.1.0 release validation: Windows, Python 3.14.7, GitHub CLI 2.106.0
Task: T-041
REQ: REQ-017

## Steps to reproduce

Run:

```text
python sdlc/tools/sdlc.py issues sync --dry-run --repo ScalableParimal/SDLC-Framework --project ScalableParimal/5
```

with the active `github.com` account in `gh` lacking the `project` scope.

## Expected vs actual

Expected: the read-only preview either recognizes the active account's scopes and reports the
missing `project` scope with the documented `gh auth refresh -s project` guidance, or proceeds
when the scope is present.

Actual before the fix: the command exited with
`error: GitHub CLI returned invalid authentication status data.`

Actual after the fix: the command exits with a clear missing-scope message and the `gh auth
refresh -s project` instruction. Once authorized, the preview can continue to Project reads.

## Evidence (logs, screenshots)

Before the fix, the command above failed as described. The active GitHub CLI status exposed
`github.com` scopes as the comma-separated string `gist, read:org, repo`; the required `project`
scope was absent. After the fix, the same read-only preview correctly reports the missing scope.
Neither attempt performed GitHub writes or queried the Project.

## Root cause

`gh auth status --json hosts --no-refresh --jq ...` emits the selected `scopes` string as a
comma-separated value, not JSON. `require_github_project_scope` attempted to decode that string
with `json.loads` and treated the normal `gh` output as malformed data.

## Fix and regression test

The scope check now accepts both the comma-separated string returned by GitHub CLI and the
JSON-list form used by existing tests. The focused regression
`test_req_017_project_sync_parses_gh_scope_string` verifies the missing-scope guidance. The
complete SDLC tool suite passed on Python 3.14.7 and 3.12.10: 114 tests on each runtime,
0 failures. `python sdlc/tools/test_docs.py` passed both documentation tests.
