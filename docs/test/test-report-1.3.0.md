# Test report - Agentic SDLC Framework v1.3.0 candidate

Date: 2026-12-05. Build: local, uncommitted CR-007 working tree.
Environment: Windows, Python 3.14.7.

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| Framework unittest suite | 149 | 149 | 0 | 0 | `python -m unittest discover -s sdlc\tools` |

- Tracker validation exited 0 with the expected warnings that legacy deployments D-001 and
  D-002 have no recorded approved requirement baseline.
- `git diff --check` exited 0.
- After T-070 was accepted and completed, traceability was regenerated and marks REQ-029 through
  REQ-035 covered.

## Failures and skips

No failures or skips.

## Defects

No defects were opened as a result of this test run.

## Requirement coverage

The [test plan](test-plan.md) maps REQ-029 through REQ-035 to the CR-007 regression and
documentation tests. The final [traceability matrix](../pm/traceability.md) marks these
requirements covered; all active must requirements are covered.

## Exit criteria - met for local G4 review

The local automated test suite passes, all active must requirements are covered in traceability,
and tracker validation reports no errors. Hosted governance CI and a live stakeholder walkthrough
were not run; this local report does not imply either. Complete those checks before publishing.

This report is evidence for review only. It is not G4 approval and does not authorize publishing
or deployment.

## CR-008 verification supplement - 2026-12-07

**Required tier: T2 targeted walkthrough.** The change modifies assistant-facing workflows. The
approved design keeps human gate approval semantics unchanged; synthetic decisions are restricted
to isolated fixture projects and are explicitly labelled and audited. Local walkthrough evidence
and hosted governance CI succeeded for commit `89180adb3f096383734abe0635b3a257b18cf7dd`.
This report update followed that run, so hosted CI must be repeated on the final reviewed commit
before requesting G4.

Focused local evidence for CR-008:

| Check | Result |
|---|---|
| `python -m unittest discover -s sdlc/tools -p test_sdlc.py -v` | 74 passed |
| `python sdlc/tools/test_docs.py` | 6 passed |
| `python sdlc/tools/sdlc.py validate` | Exit 0; only the existing unlinked-baseline warnings for D-001 and D-002 |
| `python -m py_compile sdlc/tools/sdlc.py sdlc/tools/test_sdlc.py sdlc/tools/test_docs.py` | Passed |
| `git diff --check` | Passed |
| [Hosted governance CI run 47790722906](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/47790722906) | Success on `89180adb3f096383734abe0635b3a257b18cf7dd`; GitHub emitted a Node.js 20 deprecation annotation for existing actions |

The targeted walkthrough used temporary sample projects at design, test, and review. In the
design sample, a proposed CR recorded T2 rationale/evidence, `cr impact` was exercised, and
validation found no missing-tier warning; the walkthrough stopped before CR approval. The test
sample recorded tiered test-plan/report evidence and exercised `status` and `validate`. The review
sample recorded the same tier evidence, documented a No-go while hosted CI and CR-007 evidence
remain outstanding, and stopped before requesting G4. Fixture gate labels were explicitly
synthetic. No real project or human approval was used.

This supplement does not combine the focused CR-008 counts with the earlier 149-test CR-007 run.
The CR-008 walkthrough does not substitute for CR-007 evidence; see the separate CR-007 supplement
below. The hosted CI result is on the candidate commit above and is not G4 approval. Because this
report was updated afterward, rerun CI on the final evidence commit before requesting G4.

## CR-007 verification supplement - 2026-12-07

The release review classifies CR-007's assistant-facing workflow changes as T2. The local
targeted walkthrough used isolated sample projects; no product implementation or human decision
was simulated:

- Intake sample: checked `status` and `validate`, then stopped before G1.
- Change sample: registered and impact-assessed a synthetic CR, recorded its T2 rationale,
  validated the tier declaration, and stopped before CR approval or requirement edits.
- History/status sample: `baseline list` reported no snapshots; `req report` generated a sample
  history without inventing a baseline. No approved SRS edition was generated because the fixture
  has no approved snapshot.
- Release/review: read the real project's baseline and deployment lists (BL-001 and BL-002;
  D-001 and D-002 remain unlinked), and checked that a review-phase fixture leaves G4
  `not-requested`. No deployment request, approval, or execution was performed.

The original CR-007 local run remains recorded separately as 149 passing tests. A subsequent
current-worktree run, `python -m unittest discover -s sdlc/tools -v`, passed 160 tests; this
includes CR-008 tests and is not added to the historical 149 count. Hosted governance CI also
succeeded on the candidate commit listed in the CR-008 supplement. The T2 walkthroughs are
complete, but CI must be rerun after this post-run evidence update is committed. This supplement
is not G4 approval.
