# Test report - v1.22.0 candidate

Date: 2026-12-23
Environment: Windows, Python 3.14.7
Scope: CR-038 M1 (M84, T-270–T-277): modular tracker CLI package (REQ-079, REQ-026; ADR-029)
Base revision: `7d3431e278f2844a5b2cb085d3d71ba8c9a8a5e4` (unsplit CLI; golden source)
Candidate commit: [pending — recorded after the owner-authorized commit and push]

## T-277 — CR-038 M1 T3 walkthrough

| Check | Command / evidence | Result |
|---|---|---|
| Split regression harness | `python -m unittest test_cli_split` (from `sdlc/tools`) | 9 passed. Parser, help and transcript goldens match; every module ≤ 2,500 lines; standard-library-only imports; existing-test changes are patch targets only; upgrade-from-v1.21.0 and export tests pass. |
| Full local suites | `python -m unittest discover -s sdlc/tools` | 483 passed, 0 failures, 0 errors (after the `sdlc/VERSION` bump to 1.22.0). The 4 earlier `test_docs` failures (stale BL/ADR references) were fixed by T-276. |
| Documentation tests | `python -X utf8 -m unittest discover -s sdlc/tools -p test_docs.py` | 22 passed. |
| Synthetic intake-to-release walkthrough | `python -X utf8 -m unittest discover -s sdlc/tools -p test_sdlc.py -k T3Walkthrough -v` | 1 passed (`AutonomyT3WalkthroughTest`, through the split package). Its gate and deployment decisions are synthetic fixtures, not approvals. |
| CLI walkthrough, split vs unsplit | `sample create --phase intake/design/plan/implement/test/review`, then `status`, `validate`, `trace`, `task list`, `gate check G1`, `gate check G4`, `deploy check D-001` in each sample, through both the split facade and the unsplit CLI from the base revision | 48 commands. The normalized output and exit codes are identical (339 lines). `status`, `validate` and `trace` exit 0 in every phase; unapproved gate checks and the missing deployment fail closed. No `__pycache__` is written to the sample projects. |
| Upgrade from v1.21.0 | `CliPackageInstallTest.test_req_079_upgrade_from_previous_release_adds_package_and_validates` | The plan adds all 28 package files and updates `sdlc.py`; `--prune-obsolete` proposes no removals; the post-upgrade validation exits 0; the receipt fingerprints every package file; `status` and `validate` exit 0; no `__pycache__`. |
| Handover export | `CliPackageInstallTest.test_req_079_handover_export_plan_classifies_package_as_framework_owned` | The package files and `sdlc.py` are classified `exclude` ("unchanged installer-created file"), so the export treats them as framework-owned. The owner accepted this reading of "export includes the package". |
| Tracker validation | `python sdlc/tools/sdlc.py validate` | Exit 0. The legacy D-001/D-002 baseline-link warnings remain. |
| Whitespace | `git diff --check` | Exit 0. |
| Hosted governance CI | [pending — requires owner-authorized push and workflow dispatch] | Not yet run. The workflow now checks out full history (`fetch-depth: 0`) so the patch-target check can reach the split base. |

## Failures, skips, and limitations

- No local failures or skips.
- Hosted governance CI has not run on the candidate. Release readiness stays incomplete until it does.
- APICM reports `invalid=20` after the split, because the citations point to moved code. This is expected under ADR-029 and is informational only; no records were changed.
- `cr list` fails on the `→` character under a cp1252 console. The fault predates the split, so it is reported separately for `/sdlc-fix`.
- This is T-277 evidence only. It is not a G4 approval, a release approval or deployment evidence.
