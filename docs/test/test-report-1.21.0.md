# Test report - v1.21.0 candidate

Date: 2026-12-23
Environment: Windows, Python 3.14.7
Version-aligned candidate commit: `430e87ab8243df7fe73d6e0fbbf081c021d215b3` (pushed to `release/R1.0-candidate`)

T-268 hosted CI evidence below is from the earlier candidate commit
`ef03e1d40c8ada0007e6d1556ff40b93d1ef7098`. T-269 documentation and tracker changes are in the
current candidate commit above.

## T-268 — CR-036 targeted T2 walkthrough

| Check | Command / evidence | Result |
|---|---|---|
| REQ-049 timing regressions | `python -m unittest discover -s sdlc\tools -p test_sdlc.py -k req_049_cycle_time -v` | 2 passed, 0 failures. Missing timing evidence is surfaced, overlaps remain separate, and timing report generation does not mutate tracker state. |
| Documentation consistency | `python -m unittest discover -s sdlc\tools -p test_docs.py -v` | 22 passed, 0 failures. |
| Disposable T2 walkthrough | `sdlc sample create --phase review` with synthetic in-memory events | Passed. The generated report exposed a missing task interval and overlapping implementation/verification intervals without summing them or claiming savings/a target. The review-phase sample rejected `gate check G4`; no real G4 request or approval was created. |
| Approved timing review | [CR-034 cycle-time baseline](../pm/cycle-time-baseline.md) | Comparison remains post-release work. It does not qualify a baseline or authorize savings claims; any target waits for comparable measured evidence. |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. Legacy D-001/D-002 baseline-link warnings remain. |
| Hosted governance CI | [Run 51321736392](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51321736392) | Success on exact candidate commit `ef03e1d40c8ada0007e6d1556ff40b93d1ef7098`. Tracker self-test, validation, APICM freshness advisory, and traceability summary all succeeded. |

## Failures, skips, and limitations

- No failures or skips in the local checks or hosted governance CI.
- The existing G4 approval predates this candidate; no real G4 request or approval was made during T-268.
- This is T-268 evidence only; it is not G4 approval, release approval, or deployment evidence.

## T-268 exit status

Local walkthrough, focused timing tests, documentation tests, validation, and hosted governance CI are complete for the T-268 candidate commit `ef03e1d40c8ada0007e6d1556ff40b93d1ef7098`. The timing comparison remains post-release work with no savings claim or target; human G4 review and approval remain separate.

## T-269 - CR-037 release-document alignment

T-269 is a documentation-only task. G1 is approved in BL-030 with CR-037 classified
requirement-neutral; G2 and G3 are approved for the current scope. G4 was later approved for a
pre-alignment candidate, but `sdlc/VERSION` was then corrected from `1.20.0` to `1.21.0`; a fresh
candidate verification and G4 decision are required.

| Check | Command / evidence | Result |
|---|---|---|
| Current release scope | G1 baseline BL-030; approved CR-033 through CR-036; CR-037 tracker state | CR-037 is baselined; CR-035 remains unchanged. No requirement wording changes were made for CR-037. |
| Documentation tests | `python -X utf8 sdlc/tools/test_docs.py` | 22 passed, 0 failures. The first run after BL-030 found two stale client-handover baseline assertions; the handover was updated and the rerun passed. |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. Legacy D-001/D-002 baseline-link warnings remain. |
| Documentation outcomes | `python sdlc/tools/sdlc.py docs status` | Product documentation enabled; no missing task outcomes. |
| Task-start sync | Preview `925d1b91172c4b48bebe3eb12686efbd9ca1f582fb020e1cf4cee29fffc1a482` | Applied after explicit confirmation: four issue-body updates and four Project Status fields. The following dry run `b0737f08f148eec32e6c90aabc91ebba7c0663cd56deec8c19d7aacdd80bd51a` reported zero actions, but did not resolve older pending records. |
| Review sync | Preview `1992384c50789059fcf9b873adb7e26f52c4d8db6f79303a625ea46cd9b7b929` | Applied after explicit confirmation: four issue-body updates and four Project Status fields set to In review. Follow-up dry run `c93a71535b9cd9c6be96e1350f31f8b67f896a826abdf11a40f033f976d1ec7c` reported zero actions. `python sdlc/tools/sdlc.py issues pending verify` still reports older unresolved actions for PS-001–PS-005; zero-action previews do not resolve them. |
| Completion sync | Preview `207daae4fb9061190c1457b72aa73f7a1aac01e31cd7c262820527bf8a496140` | Applied after explicit confirmation: four issue-body updates and four issue closures (#433, #127, #360, #434). Follow-up dry run `8d9a710579e637659eaa5ad0f06eb189fa8a149c782c36e439c9e61cfae204c4` reported zero actions. Older PS-001–PS-005 records remain unresolved; the sync does not resolve them. |
| Legacy sync investigation | `python sdlc/tools/sdlc.py issues pending verify`; `gh issue view 127 --json number,title,state,body,url`; `gh issue view 360 --json number,title,state,body,url`; `gh issue view 433 --json number,title,state,body,url`; `gh issue view 434 --json number,title,state,body,url` | 71 older actions remain pending: 64 unknown actions in PS-001–PS-003 have no supported postcondition descriptor; 7 applied actions in PS-004/PS-005 mismatch their recorded postconditions. Those mismatches map to four issue-creation snapshots (M82, T-268, M83, T-269) and three issue-body snapshots (#177, #127, #360). The four current issues exist and are closed, and the latest dry run has zero actions; neither fact proves the historical action-specific outcomes. No pending record was manually resolved. |
| Owner risk decision | User decision recorded in this review | Parimal Shere accepted the 71 unresolved actions as release risk, citing a manual GitHub cross-check. This is owner-reported rationale, not framework-verified evidence; the pending ledger and historical verification results are unchanged. |
| Fresh G4 checkpoint | `python sdlc/tools/sdlc.py issues sync --dry-run` | Preview fingerprint `8d9a710579e637659eaa5ad0f06eb189fa8a149c782c36e439c9e61cfae204c4`: created=0, updated=0, closed=0, reopened=0, linked=0; 421 unchanged. This confirms no current projection diff, not historical pending-action resolution. |
| Pre-alignment G4 evidence | `python sdlc/tools/sdlc.py gate evidence G4` | Superseded [packet](../review/gate-evidence/G4-66758c2d95fe5c8a566f9542f174ae970ef78dd5546e4261497a19e34c928335.md), generated before `sdlc/VERSION` was aligned. Do not use for the current candidate. |
| Pre-alignment governance CI | [Run 51335746423](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51335746423) | Passed on commit `cfbb7336d8879c998b8f9d728e072a16b4f5c77d`; it does not verify the version-aligned candidate. |

## Version-aligned candidate follow-up

| Check | Command / evidence | Result |
|---|---|---|
| Release version metadata | `sdlc/VERSION`; `docs/release/release-notes-1.21.0.md`; `CHANGELOG.md` | `sdlc/VERSION` is `1.21.0`; the draft release notes and Unreleased changelog cover v1.21.0. |
| Documentation tests | `python -X utf8 sdlc/tools/test_docs.py` | 22 passed, 0 failures. |
| Installer tests | `python -m unittest discover -s sdlc\tools -p test_install.py` | 30 passed, 0 failures. |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0; legacy D-001/D-002 baseline-link warnings remain. |
| Hosted governance CI | [Run 51344022912](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51344022912) | Passed on exact version-aligned candidate `430e87ab8243df7fe73d6e0fbbf081c021d215b3`; all steps succeeded. Actions checkout/setup-python emitted a non-failing Node.js 20 deprecation warning. |

The prior G4 approval and packet predate this version alignment; they do not authorize deployment.
A fresh G4 packet and request are the next step. No deployment request, publication, or tag change
has been made. The APICM NFR-04
benchmark and CR-034 timing comparison remain deferred; no savings or improvement-target claim is
made. Q-024 remains open and non-blocking.