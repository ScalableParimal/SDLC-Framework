# Test report addendum - v1.15.0 documentation corrections

Date: 2026-12-17. This report supplements the [original v1.15.0 test report](test-report-1.15.0.md);
it does not retest or re-baseline the published release. The evidence covers T-191 (CR-024,
REQ-070, BL-019), T-192 (CR-027, REQ-069/REQ-070, BL-020), and T-193
([BUG-011](bugs/BUG-011-document-cross-reference-currency.md), REQ-069, BL-020).
The shipped release still links to BL-016.

## Results

| Scope | Check | Result |
|---|---|---|
| T-191 / REQ-070 | `git diff ae8e09d^ ae8e09d -- docs/release/release-notes-1.15.0.md` and `gh api repos/ScalableParimal/SDLC-Framework/releases/tags/v1.15.0` | The local correction removes the candidate disclaimer and keeps the release identity and baseline. The public release is published, has zero assets, and its body still says “Candidate notes; not a published release.” The bodies do not match. |
| T-192 / REQ-069, REQ-070 | Reviewed guide changes in `7326b8b` | The user, developer, and operations guides changed their revision labels to v1.15.0 without removing the draft notices. |
| T-193 / REQ-069 | Regression evidence in BUG-011 and `python -X utf8 sdlc/tools/test_docs.py` | Before the fix the targeted case reported five failed assertions. After correction, the suite was rerun for this addendum: 19 passed, no failures or skips. |
| Correction tracker state | `python -X utf8 sdlc/tools/sdlc.py validate`; `python -X utf8 sdlc/tools/sdlc.py docs status`; `python -X utf8 sdlc/tools/sdlc.py trace` | Validation exited 0 with 15 warnings: 13 unmapped GitHub items and two legacy deployments without linked baselines. Documentation outcomes are complete. REQ-069 and REQ-070 are covered in traceability. |

## Hosted governance

`gh run view` confirmed a successful run on each exact correction commit:

| Task | Commit | GitHub Actions |
|---|---|---|
| T-191 | `ae8e09d00ce1216f9c83cd80b0fbdcb7e1294ff6` | [50024420974](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50024420974) |
| T-192 | `7326b8b4404df2f28520aef8f7a26a88eadafa62` | [50035198943](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50035198943) |
| T-193 | `3fc3e4d1ba6c16e607f1d5cad6eb8931583d1387` | [50054595712](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50054595712); tracker self-test and validation steps succeeded |

The focused checks and hosted runs meet the T1 verification scope for these documentation
corrections. The original T3 evidence remains attached to the original release scope. No
configured product verification, public release edit, or deployment was performed for this
addendum.
