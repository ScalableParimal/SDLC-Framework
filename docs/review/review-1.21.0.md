# Release-readiness review - v1.21.0 (2026-12-23)

Type: Release readiness
Reviewer: AI (proposed) + human
Scope: CR-033 through CR-036; current approved requirement baseline BL-030
Version-aligned candidate commit: `430e87ab8243df7fe73d6e0fbbf081c021d215b3` on `release/R1.0-candidate`; hosted governance CI passed on this commit.
Gate state: G1 BL-030, G2, and G3 are approved. G4 was approved for the pre-alignment candidate while `sdlc/VERSION` was `1.20.0`; after correcting the version to `1.21.0`, this candidate requires fresh verification and G4 review.

## Verification tier evidence

| CR | Required tier | Evidence reviewed | Status |
|---|---|---|---|
| CR-033 | T2 | [CR-033 test report](../test/test-report-CR-033.md) records the local 469-test suite and T2 evidence; candidate governance run 51321736392 passed on the candidate commit. The approved scope defers NFR-04 benchmark work. | Evidence present; do not make a savings claim. |
| CR-034 | T3 | [CR-034 test report](../test/test-report-CR-034.md) records the synthetic T3 walkthrough and local framework suite; hosted governance run 51321736392 passed on the candidate commit. The timing comparison is deferred under approved CR-036. | Evidence present; readiness blocked by findings below. |
| CR-035 | T2 | [BUG-014 test report](../test/test-report-BUG-014.md) records focused tracker/documentation tests and the synthetic sync recovery walkthrough; hosted governance run 51321736392 passed on the earlier candidate commit. | CR-037 is approved and baselined in BL-030; preserve CR-035 unchanged. Current PS-001–PS-005 records remain pending. |
| CR-036 | T2 | [v1.21.0 test report](../test/test-report-1.21.0.md) records the disposable timing walkthrough, REQ-049 tests, documentation tests, validation, and hosted CI. | T-268 is done; release readiness remains No-go. |

## Findings

| # | Severity | Location | Finding | Required follow-up | Status |
|---|---|---|---|---|---|
| 1 | High | [Fresh G4 evidence packet](gate-evidence/G4-66758c2d95fe5c8a566f9542f174ae970ef78dd5546e4261497a19e34c928335.md) and [sdlc/VERSION](../../sdlc/VERSION) | The previous G4 packet and approval predate the version alignment. `sdlc/VERSION` is now `1.21.0`, so the prior candidate verification and G4 approval do not cover the current candidate. The packet also reports four accepted historical hashes: the G1 change-request register and G1/G2/G3 traceability snapshots. | Verify the version-aligned candidate, regenerate the packet, and request a fresh G4 review. Keep the four historical hash explanations visible; no G1–G3 re-request is needed solely for those accepted snapshots. | Re-review required after version alignment |
| 2 | High | [CR-035](../requirements/changes/CR-035.md) and [CR-037](../requirements/changes/CR-037.md) | The approved CR-035 document remains unchanged. CR-037 is approved, classified requirement-neutral, and baselined in BL-030; T-267, T-268, and T-269 are done. PS-001–PS-005 remain unresolved; the owner accepted this residual sync risk, which does not resolve the ledger or verify historical postconditions. | Keep the 71 unresolved actions visible in release evidence; do not infer reconciliation from the CR baseline or a zero-action dry run. | Risk accepted by owner; ledger remains pending |
| 3 | Medium | [Release notes](../release/release-notes-1.21.0.md) and [changelog](../../CHANGELOG.md) | Local v1.21.0 notes and changelog entries describe CR-033 through CR-036 and remain draft candidate artifacts. The APICM benchmark and timing comparison remain deferred. | Retain the deferrals and no-savings-claim safeguard; do not publish before G4 and deployment approvals. | Draft candidate; publication gated |
| 4 | Medium | [Pending sync ledger](../../.sdlc/pending_sync.json) and [fresh G4 evidence packet](gate-evidence/G4-66758c2d95fe5c8a566f9542f174ae970ef78dd5546e4261497a19e34c928335.md) | PS-001–PS-003 contain 64 unknown actions with no supported postcondition descriptors. PS-004/PS-005 contain 7 applied actions that mismatch their recorded postconditions: four issue-creation snapshots for M82, T-268, M83, and T-269, plus issue-body snapshots for #177, #127, and #360. The owner reports a manual GitHub cross-check and accepts this residual risk; that report is not independent verification of all 71 historical postconditions. | Keep all unresolved actions visible; the owner acceptance does not resolve them or change the verifier results. | Risk accepted by Parimal Shere; historical postconditions remain unverified |
| 5 | Process | G4 approval and deployment readiness | G4 was approved for the pre-alignment candidate; the new version-aligned candidate has no current G4 approval. No v1.21.0 deployment record exists. | After fresh G4 review and approval, prepare the deployment/rollback plan and obtain separate deployment approval. | Pending fresh human G4 review |

## Evidence reviewed

- G1 baseline BL-030 includes CR-037 and its recorded requirement-neutral classification; G2 and G3 approvals are recorded for the current scope. The previous G4 approval covered the pre-alignment candidate only.
- T-268 and T-269 evidence is recorded in the [v1.21.0 test report](../test/test-report-1.21.0.md). T-269's documentation was accepted by the owner; release approval remains separate.
- `python sdlc/tools/sdlc.py validate`: exit 0; legacy D-001/D-002 baseline-link warnings remain.
- `python sdlc/tools/sdlc.py docs status`: product documentation enabled; no missing task outcomes.
- Fresh release-readiness checks: `python -X utf8 sdlc/tools/test_docs.py` passed 22 tests; `python -m unittest discover -s sdlc\tools -p test_install.py` passed 30 tests; `validate` exited 0 with legacy D-001/D-002 warnings; `docs status` reported no missing outcomes; version metadata matches v1.21.0.
- The task-start, review, and completion Project sync previews were applied with explicit confirmation. The fresh G4 checkpoint dry run reported zero actions (fingerprint `8d9a710579e637659eaa5ad0f06eb189fa8a149c782c36e439c9e61cfae204c4`); older PS-001–PS-005 actions remain pending and the preview is not proof of their reconciliation.
- The previous G4 packet input fingerprint was `66758c2d95fe5c8a566f9542f174ae970ef78dd5546e4261497a19e34c928335`; packet SHA-256 was `e070896fd9fed2c9ffecf2604050d53d136e200c9ef16e4d17fa58dcb79a86fd`. It predates the version-aligned candidate and is superseded.
- Read-only inspection of issues #127, #360, #433, and #434 confirms their current state is closed. The pending verifier still reports 64 unknown and 7 mismatched older outcomes; no action was manually resolved.
- Parimal Shere explicitly accepted the 71 unresolved actions as release risk, citing a manual GitHub cross-check. This is recorded as owner-reported rationale, not framework-verified evidence; the local pending ledger remains unchanged.
- Earlier CR-033–CR-036 hosted governance CI: [run 51321736392](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51321736392), success on `ef03e1d40c8ada0007e6d1556ff40b93d1ef7098`.
- Pre-alignment hosted governance CI: [run 51335746423](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51335746423), success on `cfbb7336d8879c998b8f9d728e072a16b4f5c77d`.
- Version-aligned hosted governance CI: [run 51344022912](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/51344022912), success on `430e87ab8243df7fe73d6e0fbbf081c021d215b3`. Actions checkout/setup-python emitted the existing Node.js 20 deprecation warning; all job steps succeeded.
- Open question Q-024 remains non-blocking for this release; do not use CR-033 as a comparator or claim savings before the post-release comparability review and measurement.

## Release checklist

- [x] All must requirements are covered in the current traceability matrix.
- [x] T-268 walkthrough, focused timing tests, documentation tests, validation, and candidate governance CI are recorded.
- [x] Owner confirmed CR-033 through CR-036 are in v1.21.0 scope.
- [x] Owner reviewed and accepted the packet's stale G1/G2/G3 hashes as expected lifecycle/progress snapshots; current baseline and delivery-plan artifacts are current.
- [x] T-269 release-document updates and owner review are complete.
- [x] PS-001–PS-005 remain unresolved and are explicitly accepted as a release risk by the owner; the historical postconditions are still unverified.
- [ ] No open high findings remain; version-aligned candidate verification and G4 review are pending.
- [ ] Fresh G4 review and human approval for the version-aligned candidate are recorded.
- [ ] Separate deployment approval is recorded.

## Recommendation: No-go pending refreshed G4

The approved G4 review covered a candidate whose `sdlc/VERSION` was `1.20.0`, not the intended
`1.21.0`. The version metadata is now aligned, but the updated candidate still needs hosted
verification, a fresh evidence packet, and a new human G4 decision. The owner-accepted sync risk
and historical gate-hash explanations remain disclosed; the 71 historical sync postconditions are
still unverified. Do not request deployment, publish, tag, or deploy until the refreshed G4
approval is recorded. Deployment planning and separate deployment approval follow G4.
