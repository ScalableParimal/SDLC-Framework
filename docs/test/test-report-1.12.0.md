# Test report - Agentic SDLC Framework v1.12.0 candidate

Date: 2026-12-14

Candidate source: `71264f0fa582981f4dfd9fa88982121760bf0caa` on
`release/R1.0-candidate`.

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
- Hosted governance run [49309489758](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49309489758)
  completed successfully on the exact candidate SHA above. Tracker self-test, state
  validation and traceability summary steps passed. GitHub forced the Node.js 24 runtime
  for actions that currently target Node.js 20; this produced a deprecation annotation.
- The owner-authorized sync retry recorded local mappings and Project fields. A subsequent
  separately authorized `issues sync` updated nine issue bodies. The final
  `issues sync --dry-run` exited 0 with all change counts at 0 and 270 unchanged.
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
| Documentation and tracker checks | REQ-065–REQ-067 | T-160, T-162, T-164 | Passed in the 285-test suite; docs tests 17/17; validation and traceability exited 0; hosted CI succeeded | No product commands run on a real client export. |

## Unrun and unsupported checks

- Native Linux/macOS no-replace publication behavior: not run.
- Product build/tests on a real exported client repository: not run.
- Confidentiality, licensing, client-service ownership and operational readiness: require
  owner review for each actual delivery.

## Exit criteria - local scope met; release criteria not met

The local T2 suite, synthetic walkthroughs, tracker validation, traceability generation,
whitespace check and hosted governance CI on the exact candidate SHA passed. Release
publication still requires a fresh G4 decision for CR-019 / BL-012; the existing approval
is for v1.11.0 / BL-011. The final GitHub sync preview is clean.
