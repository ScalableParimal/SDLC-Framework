# Test report - Agentic SDLC Framework v1.12.0 candidate

Date: 2026-12-14

Candidate source: `30dff409e302ee5c32e6266a639845439094b508` plus uncommitted CR-019 changes
in the working tree. This is not a final release commit; no hosted CI run is associated
with the current CR-019 source.

Environment: Windows, Python 3.14

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| SDLC tools unittest suite | 285 | 285 | 0 | 0 | `python -X utf8 -m unittest discover -s sdlc\tools -v` |

Additional verification on 2026-12-14:

- `python -X utf8 sdlc\tools\sdlc.py validate` exited 0 after the approved sync retry.
  It warned that legacy deployments D-001 and D-002 have no linked baseline.
- `python -X utf8 sdlc\tools\sdlc.py trace --out docs\pm\traceability.md` exited 0.
- `git diff --check` exited 0.
- After adding the release-readiness documents, `python -X utf8 sdlc\tools\test_docs.py`
  passed 17 tests with no failures or skips.
- The approved `issues sync` retry exited 0 and recorded the outstanding local mappings.
  Its follow-up dry run reported 9 issue updates and 0 for other change counts; no second
  live sync was authorized.
- The handover walkthrough covers installed greenfield and adopted fixtures and asserts the
  delivered inventory and unchanged source state.

## Failures and skips

No failures or skipped tests in the local suite.

## Requirement coverage

| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Limits |
|---|---|---|---|---|
| Installer ownership tests | REQ-065 | T-155, T-156, T-162 | Passed in the 285-test suite | Synthetic repository fixtures only. |
| Plan/export and greenfield/adopted walkthrough tests | REQ-066 | T-157, T-158, T-161, T-162 | Passed in the 285-test suite | No real client repository or delivery. |
| Dependency detection and inventory verification tests | REQ-067 | T-159, T-161, T-162 | Passed in the 285-test suite | Static checks do not prove dependency completeness or clear confidential/licensed material. |
| Documentation and tracker checks | REQ-065–REQ-067 | T-160, T-162, T-164 | Passed in the 285-test suite; validation and traceability commands exited 0 | GitHub sync and hosted governance CI remain pending. |

## Unrun and unsupported checks

- Hosted governance CI on the final CR-019 candidate commit: not run; there is no final
  committed candidate.
- Native Linux/macOS no-replace publication behavior: not run.
- Product build/tests on a real exported client repository: not run.
- Confidentiality, licensing, client-service ownership and operational readiness: require
  owner review for each actual delivery.

## Exit criteria - local scope met; release criteria not met

The local T2 suite, synthetic walkthroughs, tracker validation, traceability generation and
whitespace check passed. The release criteria are not met because hosted governance CI has
not run on the final reviewed commit and the current G4 approval is for v1.11.0 / BL-011,
not CR-019 / BL-012. The follow-up GitHub sync preview reports nine remote issue-body
updates; another live sync requires separate explicit authorization.
