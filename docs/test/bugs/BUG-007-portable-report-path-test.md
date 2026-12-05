# BUG-007: Make report traversal regression test portable

Severity: low | Found in: v1.3.0 candidate, GitHub-hosted Linux CI | Task: T-071 | REQ: REQ-030

## Steps to reproduce

Run the `sdlc-governance.yml` workflow on a Linux runner.

## Expected vs actual

Expected: `test_req_030_requirements_history_report_handles_project_without_baselines`
rejects a parent-traversal output path.

Actual: The test passed `..\outside.md`, which is a parent path on Windows but an ordinary
filename on Linux. The CLI accepted it, and the test failed.

## Evidence (logs, screenshots)

Run: https://github.com/ScalableParimal/SDLC-Framework/actions/runs/47529143426

The tracker self-test failed at the traversal assertion with `AssertionError: 0 != 2`.

## Root cause

The test hard-coded a Windows path separator, so its traversal input did not represent parent
traversal on POSIX systems.

## Fix and regression test

Use `str(Path("..") / "outside.md")` to construct the path with the host platform's separator.
The existing REQ-030 regression test checks the same traversal behavior on Windows and Linux;
`python -m unittest discover -s sdlc\tools` passed all 149 tests locally, and
`python sdlc\tools\test_docs.py` passed all 4 documentation tests. Hosted governance CI run
[47529676410](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/47529676410)
passed on commit `2206e4868de5650798252b963d838f8174a6e69d`.
