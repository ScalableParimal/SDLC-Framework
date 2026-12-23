# Test report - v1.21.0 candidate

Date: 2026-12-23
Environment: Windows, Python 3.14.7
Checked-out HEAD: `26ab3a2139b4a66900e18e42a9283c645f44ca59` (not a reviewed candidate commit; the worktree is dirty)

## T-268 — CR-036 targeted T2 walkthrough

| Check | Command / evidence | Result |
|---|---|---|
| REQ-049 timing regressions | `python -m unittest discover -s sdlc\tools -p test_sdlc.py -k req_049_cycle_time -v` | 2 passed, 0 failures. Missing timing evidence is surfaced, overlaps remain separate, and timing report generation does not mutate tracker state. |
| Documentation consistency | `python -m unittest discover -s sdlc\tools -p test_docs.py -v` | 22 passed, 0 failures. |
| Disposable T2 walkthrough | `sdlc sample create --phase review` with synthetic in-memory events | Passed. The generated report exposed a missing task interval and overlapping implementation/verification intervals without summing them or claiming savings/a target. The review-phase sample rejected `gate check G4`; no real G4 request or approval was created. |
| Approved timing review | [CR-034 cycle-time baseline](../pm/cycle-time-baseline.md) | Comparison remains post-release work. It does not qualify a baseline or authorize savings claims; any target waits for comparable measured evidence. |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. Legacy D-001/D-002 baseline-link warnings remain. |
| Hosted governance CI | `gh run list --commit 26ab3a2139b4a66900e18e42a9283c645f44ca59 --json databaseId,headSha,status,conclusion,createdAt,url,workflowName --limit 10` | No runs found for checked-out HEAD. This HEAD does not include the uncommitted candidate changes and is not candidate CI evidence. |

## Failures, skips, and limitations

- No failures or skips in the local checks above.
- Hosted governance CI remains unrun for a reviewed candidate commit. The current worktree changes are not represented by HEAD.
- This is T-268 evidence only; it is not G4 approval, release approval, or deployment evidence.

## T-268 exit status

Local walkthrough, focused timing tests, documentation tests, and validation are complete. T-268 remains in progress until hosted governance CI is observed on the reviewed candidate commit.