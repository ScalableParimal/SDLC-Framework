# Test report - CR-021 framework upgrades

Date: 2026-12-14. Environment: Windows, Python 3.14.7. Candidate version: `1.13.0`.
The candidate is an uncommitted working tree based on task/evidence commit `eddbffb`;
installer code is unchanged from implementation commit `c863bda1f46287d606347325492f7679119934b1`.
Requirement: REQ-068 (BL-014).
Tier: T2, because assistant-facing product instructions were updated.

## Observed results

| Suite or check | Result | Command |
|---|---|---|
| Framework regression suite | 295 passed, 0 failed, 0 skipped with `sdlc/VERSION` set to `1.13.0` | `python -X utf8 -m unittest discover -s sdlc\tools` |
| Documentation tests | 17 passed, 0 failed, 0 skipped with v1.13.0 release notes and deployment plan | `python -X utf8 -m unittest discover -s sdlc\tools -p 'test_docs.py'` |
| Tracker validation | Exit 0; missing GitHub mappings and two legacy deployments without baseline links remain warnings | `python -X utf8 sdlc\tools\sdlc.py validate` |
| Patch whitespace | Exit 0 | `git diff --check` |
| T2 synthetic adopter | Full walkthrough and v1.13.0 release-identity smoke passed; see steps below | `python -X utf8 -` with disposable fixtures |
| Hosted governance CI | Passed on implementation commit `c863bda1f46287d606347325492f7679119934b1`; exact v1.13.0 candidate commit is pending | [Run 49359785947](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49359785947) |

The initial full run found two handover fixture errors: tracker initialization alone was
incorrectly classified as an existing framework installation. This was fixed in T-171; the
full suite passed on rerun. The first walkthrough script incorrectly expected no workflow
directory, although the sample already ships its own CI workflow. The rerun verified
preservation rather than directory absence and completed all checks. The current tracker
task list contains no open bug tasks.

## Targeted synthetic walkthrough (T-173)

1. `git archive --format=zip v1.12.1` took the legacy installer from local tag `2814044`.
   In temporary directories only, a synthetic obsolete framework file was added to the
   old source and the brownfield sample was adopted with
   `install.py <target> --adopt --name "CR-021 T2 Fixture" --exclude-github-workflows`.
   Installation exited 0; the receipt contained no `framework_release` values.
2. From the candidate source, `install.py <target> --adopt --exclude-github-workflows
   --prune-obsolete --replace sdlc/templates/test-plan.md --dry-run` exited 0. The repeated
   preview returned the same hash, reported unknown prior release, showed the matching
   development notes, listed the selected replacement and proposed removal, and changed
   no target files.
3. After a local edit, the same choices with `--apply-plan <stale-hash>` returned exit 2
   and left every file unchanged. A new preview and `--apply-plan <reviewed-hash>` exited 0.
   The selected path was updated, the unselected local edit and product instruction suffix
   survived, only the eligible obsolete fixture was removed, and the receipt recorded
   the source release. All tracker state other than the installation receipt stayed identical.
4. The trusted offline validator exited 0. A fresh preview and matching apply, without the
   resolved replacement selection, recorded zero changes and left the target byte-identical.
5. After setting the candidate version to `1.13.0`, a fresh temporary adopter fixture from
   local tag `v1.12.1` reported `Upgrade source release: 1.13.0` and a plan hash. Applying
   that reviewed plan exited 0, the receipt recorded `framework_release: 1.13.0`, and the
   trusted validator exited 0. The fixture was removed automatically.

## Coverage and remaining evidence

- T-166–T-171: automated cases cover the REQ-068 install and validation acceptance criteria,
  including partial apply and validator isolation. No tracker migration was needed or tested.
- T-172: documented flags and versioned release notes checked against installer help and
  `sdlc/VERSION`.
- T-173: local targeted walkthrough and [execution traceability](../pm/traceability-CR-021.md).
  Local exit criteria are met, and the owner accepted the local evidence on 2026-12-14.
  Hosted governance CI passed on the implementation commit and was recorded as observed
  external evidence EV-006. The owner accepted that evidence and T-173 was marked done on
  2026-12-14. The v1.13.0 candidate still needs hosted CI on its exact final commit before
  requesting G4. No new G4 or deployment approval is implied.
- Product verification commands, live GitHub synchronization, and native Linux/macOS
  walkthroughs were not run. No gates were approved in the fixture.
