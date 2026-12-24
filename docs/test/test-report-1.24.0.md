# Test report - v1.24.0 candidate

Date: 2026-12-23
Environment: Windows, Python 3.14.7 and Python 3.12
Scope: CR-038 M3 (M86, T-284–T-289): opt-in GitHub-native approval evidence for gate, CR,
change-review and deployment approvals (REQ-078, REQ-028; ADR-028)
Candidate: commit `fbba743` on `release/R1.0-candidate`.

## T-289 — CR-038 M3 T3 walkthrough

| Check | Command / evidence | Result |
|---|---|---|
| Synthetic T3 walkthrough | `python -m unittest test_github_approvals.GitHubApprovalT3WalkthroughTest -v` (from `sdlc/tools`) | 1 passed. With the mode enabled and one approver mapped, G1–G4 are each approved with verified PR review evidence. G1's reviewed artifacts include `.sdlc/` tracker files covered by CODEOWNERS. An unmapped approver is refused, and so is a G2 approval where the content at the reviewed commit differs from the request. A deployment request binds the candidate revision, `deploy approve --github-run` records the environment approval for the mapped `staging` environment, and `deploy check` exits 0. Every `gh` call is a read-only `api` GET. `validate` exits 0. After disabling, `status` no longer shows the mode, and `validate` still exits 0. All approvals, reviews and runs are synthetic fixtures. |
| GitHub approval suite | `python -m unittest test_github_approvals` | 18 passed. Covers opt-in default, typed confirmation, mapping, validate tamper detection, gate/CR/change-review/deployment evidence, unchanged disabled-mode behavior, and every refusal reason: `gh` failure, repository mismatch, review state (including a comment after approval and dismissed reviews), CODEOWNERS missing/unmatched/last-match/team/email/nested/precedence, artifact missing or changed, CRLF normalization, and environment repository/head SHA/environment/login/rejection. |
| Split regression harness | `python -m unittest test_cli_split` | Passed. New commands (`github-approvals`, `approvers`) and options (`--github-pr`, `--github-run`) are declared and stripped; every pre-existing parser, help and transcript golden matches. |
| Full suite, Python 3.14 | `python -m unittest discover -s sdlc/tools` | 519 passed, 0 failures, 0 errors (after the `sdlc/VERSION` bump to 1.24.0). |
| Full suite, Python 3.12 | `py -3.12 -m unittest discover -s sdlc/tools` | 519 run, OK, 1 skipped (the 3.14-only help golden, by design). |
| Documentation tests | `python -m unittest test_docs` | 22 passed. |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. The legacy D-001/D-002 baseline-link warnings remain. The mode is not enabled in this repository, so `status` output is unchanged. |
| Module size | Line count of `sdlc/tools/sdlc_cli/*.py` | Largest is `qa.py` at 1,733 lines; `github_approvals.py` is 498. All under the 2,500-line limit. |
| Whitespace | `git diff --check` | Exit 0. |
| Hosted governance CI | `gh run watch 51528867938 --exit-status` | Succeeded on `fbba743` (workflow_dispatch, `release/R1.0-candidate`): tracker self-test, `validate`, APICM advisory and traceability steps passed. |

## Failures, skips, and limitations

- No local failures. The single 3.12 skip is the 3.14-only help golden.
- Verification was tested only against recorded fixtures through the `run_gh` seam. No live
  GitHub PR, CODEOWNERS file or environment approval was exercised, and the mode has not been
  enabled in this repository; doing so is an owner decision.
- Team-only and email CODEOWNERS entries are refused because membership cannot be verified.
  A comment by the approver after approving makes the latest review non-approving (ADR-028
  "latest non-dismissed review").
- `cr list` still fails on `→` under a cp1252 console (pre-existing, reported separately).
- APICM reports 20 pending citation-refresh proposals (informational; unchanged by M86).
- This is T-289 evidence only. It is not a G4 approval, a release approval or deployment
  evidence. Per the owner's decision, G4 is held until CR-038 completes.
