# BUG-009: Worktree merge tests depend on ambient Git identity

Severity: medium | Found in: v1.9.0 candidate, GitHub Actions Ubuntu / local Windows | Task: T-131 | REQ: REQ-055

## Steps to reproduce

1. Run either failing test with Git global and system configuration disabled:
   - `StateReconcileWorktreeTest.test_req_055_real_worktrees_merge_independent_records_and_preserve_audit`
   - `Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough`
2. Both tests create conflicting branches and invoke `git merge incoming` without an explicit committer identity.

## Expected vs actual

- Expected: Git creates the intended conflicted merge state so each test can verify reconciliation behavior.
- Actual: On a runner with no configured Git identity, Git exits before attempting the merge. The merge state and unmerged paths are absent, causing the later reconciliation assertions to fail.

## Evidence (logs, screenshots)

The two tests were run locally with Git global and system configuration disabled and no author or committer identity environment variables:

```text
py -3.12 -m unittest -v test_sdlc.Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough test_sdlc.StateReconcileWorktreeTest.test_req_055_real_worktrees_merge_independent_records_and_preserve_audit
```

Result: 2 tests failed. The walkthrough reported `No Git merge is in progress`; the worktree test found no unmerged `.sdlc/history.jsonl`.

A minimal conflicting-repository reproduction exited 128 with `Committer identity unknown` and did not create `MERGE_HEAD` when identity was absent. With a test identity, Git exited 1 with `CONFLICT (content)` and created `MERGE_HEAD`.

The hosted governance run reported Tracker self-test failure on commit `37870805a2aec02a8e1d0d9169d535bf06114038`; raw logs were not fetched. The local no-identity reproduction matches the reported failure mode, but the hosted log did not independently confirm the exact Git error.

## Root cause

The fixture commit helper supplies `user.name` and `user.email` per command. The merge commands do not. Git requires a committer identity before starting a merge, including a merge that will end in conflicts. Developer machines with global identity configured mask this test-environment dependency.

## Impact and gate review

REQ-055's implementation is not implicated; these test fixtures fail before exercising reconciliation. The affected scope is limited to the two Git integration tests and hosted tracker-test reliability. No production code, approved requirements, design, or deployed environment changes are needed. The v1.9.0 candidate remains No-go until hosted governance passes and a fresh G4 decision is made.

## Fix and regression test

Use the fixture's explicit test identity for both merge commands and assert the expected conflict is present, so a Git setup failure cannot masquerade as a valid conflicted merge.

The fix supplies `user.name=SDLC Test` and `user.email=sdlc-test@example.invalid` to each merge command, checks for exit code 1, and verifies that unmerged paths exist. With Git global/system configuration disabled and no identity environment variables:

- The two focused regressions passed: `py -3.12 -m unittest -v test_sdlc.Cr015WalkthroughTest.test_req_053_054_055_adopted_product_two_worktree_walkthrough test_sdlc.StateReconcileWorktreeTest.test_req_055_real_worktrees_merge_independent_records_and_preserve_audit` (2 tests).
- The full CI discovery command passed: `py -3.12 -m unittest discover -s sdlc/tools -v` (235 tests).

Hosted governance run [48822858758](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48822858758)
passed on fix commit `b42b03f7d4d1a1d11a7bfedc229185351b8ac74a`; EV-002 records the observed result.
The exact error from the earlier failed run was not independently confirmed because its raw logs
were not fetched.
