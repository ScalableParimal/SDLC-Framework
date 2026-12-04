# Test report - Agentic SDLC Framework v1.2.0 candidate

Date: 2026-12-04. Build: local, uncommitted CR-005/006 working tree.
Environment: Windows, Python 3.12.10 and 3.14.7.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| Governance regression | 135 | 135 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc/tools` |
| Governance regression | 135 | 135 | 0 | 0 | `python -m unittest discover -s sdlc/tools` |

- Tracker validation exited 0 with four expected legacy gate warnings; `git diff --check`
  exited 0. No Critical or High defects were recorded for this local run.
- A temporary extraction from `git archive --format=zip v1.1.0` passed `status` and `validate`
  under both the tagged and enhanced tracker. Five state files matched by SHA-256 before
  and after. The enhanced tracker reported legacy approvals as warnings.
- The temporary installer check copied both requirements templates. Intake inspection
  checked the ten completeness topics, verification fields, links, and three G1 artifact
  paths. Proposal inspection checked the G1 precondition and use of approved design/plan.
- A temporary Git index with `core.autocrlf=true` preserved CRLF snapshot bytes.

## Failures, skips, and limits

No failures or skips in the final automated suites. GitHub-hosted CI, a live Copilot intake
or proposal session, and a live stakeholder decision were not run. Approval scenarios in the
suite use isolated test fixtures, not project approvals.

## Requirement coverage

See the [test plan](test-plan.md), [task tracker](../../.sdlc/tasks.json), and
[traceability matrix](../pm/traceability.md). The CR-005/006 must requirements have local
evidence; REQ-019 uses installation and workflow inspection rather than live interaction.

## Exit criteria

Local regression and review evidence are ready for release-readiness review. This report is
not G4 approval and does not authorize publishing or deployment.
