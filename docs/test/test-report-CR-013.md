# CR-013 test report — Brownfield adoption

Date: 2026-12-10. Scope: REQ-046–REQ-048, tasks T-097–T-105.
Required tier: **T3**. The report records local evidence; it does not approve G4 or deployment.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command / result |
|---|---:|---:|---:|---:|---|
| Brownfield T3 walkthrough | 1 | 1 | 0 | 0 | `python -m unittest discover -s sdlc/tools -p test_sdlc.py -k brownfield_t3 -v` |
| Documentation tests | 14 | 14 | 0 | 0 | `python -m unittest discover -s sdlc/tools -p test_docs.py` |
| Framework suite | 205 | 205 | 0 | 0 | `python -m unittest discover -s sdlc/tools -p "test_*.py"` |
| Tracker validation | — | — | 0 | — | `python sdlc/tools/sdlc.py validate`: exit 0; legacy warnings D-001 and D-002 |
| Traceability | — | — | 0 | — | `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md`: wrote report |
| Diff whitespace | — | — | 0 | — | `git diff --check`: clean |

## T3 synthetic adoption-to-release walkthrough

`test_req_046_047_048_brownfield_t3_adopt_to_release` creates a temporary copy of the Stockroom
sample and runs the adopt installer and tracker. It verifies that:

- adoption leaves the existing source and test files byte-identical and routes the project to
  `adopt.md`;
- the current-state report cites observed files, records an unknown, and labels owner review as
  test-fixture data; generated instructions cite that report and the product source;
- only a fixture-confirmed capability is registered, and the clean Git commit is captured in the
  brownfield G1 request and baseline;
- the project proceeds through requirements, design, planning, implementation, testing, review,
  G4 and release, with a working sample change and three passing product tests; and
- the fixture reaches release without requesting or recording a deployment.

Gate confirmation input is simulated only inside the isolated test harness. These decisions are
not human approvals and do not affect this repository's gates. The product test command exercised
inside the fixture is `python -m unittest discover -s tests` (3 tests passed).

## Pilot evidence from T-103

The real pilot was limited to `install.py --adopt --dry-run`; it exited successfully and left its
files, HEAD and worktree unchanged. Full adoption and validation ran only in a disposable clone,
which was removed afterward. The pilot identity and source details remain outside this public
repository.

## Failures, skips and defects

The focused walkthrough, documentation tests and full framework suite had no failures or skips.
No new defect was found in the covered flow. Local tests do not establish hosted CI status.

## Outstanding evidence and exit criteria

- Hosted governance CI has **not** been run on a reviewed commit. The current changes are
  uncommitted, so local test success is not a substitute; hosted CI remains a release prerequisite.
- The tracker shows an earlier G4 approval. It is not approval for CR-013; no G4 request or
  approval was made as part of this test.
- While T-105 was in progress, the Project preview also showed M28 as In progress. The completion
  preview now projects M28, REQ-046 and T-105 as Done; the earlier status followed the active
  requirement work and is not an outstanding discrepancy.

Local REQ-046–REQ-048 acceptance evidence and the synthetic T3 flow are recorded. Overall release
exit criteria are **not met** until hosted governance CI succeeds on the reviewed commit and the
owner makes a fresh G4 decision.
