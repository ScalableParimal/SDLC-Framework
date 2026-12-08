# CR-010 / CR-011 verification — opt-in UX

Date: 2026-12-08. Scope: REQ-039–REQ-043, BL-004, tasks T-083–T-090.
Required tier: **T3**, because the change adds an optional lifecycle gate and changes when
G3 requests and frontend work can start. No tier reduction has been approved.

## Verified locally

| Check | Result |
| --- | --- |
| `python -m unittest discover -s sdlc/tools` | 180 passed, zero failures or skips. |
| `python sdlc/tools/sdlc.py validate` | Exit 0; two legacy deployment-baseline warnings (D-001 and D-002). |
| `git diff --check` | Exit 0. |
| Hosted governance CI | Run [48036979356](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48036979356) succeeded on code commit `bdd520824a1671ffa96f313e6414003ad13abc4e` (workflow dispatch on `release/R1.0-candidate`). Subsequent commits changed tracker evidence only. |
| `sample create --dir <temp>/<phase> --phase <phase>`, then `status` and `validate` | Intake, design, plan, implement, test, and review sample checkpoints all exited 0. These were independent synthetic checkpoints, not a continuous run or human approvals. |
| `python -m unittest discover -s sdlc/tools -p test_sdlc.py -k lite_sample_continuous -v` | A temporary fixture followed intake → requirements → design → planning → implementation → testing → review → release with UX Lite enabled before G2/G3. G3 was blocked until UX approval. Confirmation input was simulated inside the isolated test only; no real approvals or project state were created. |
| Gate-off implementation sample | `task add --type bug --title "Prototype UI" --ui` and `task update T-001 --status in-progress` exited 0; `gate check UX` exited 2 because UX was off. The first walkthrough attempt used an unregistered requirement and stopped; the corrected run used a bug task to check the gate-off behavior without inventing a registered requirement. |
| Human decision boundaries | Noninteractive `ux enable` exited 2. The review sample's `gate check G4` exited 1; no release or deployment command was run. |
| Selected sample prototype | Project owner selected direction B and approved the P1–P16 sample decisions; see [UX validation](fixtures/ux-lite/docs/ux/ux-validation.md). Browser checks verified task completion, keyboard state, and no horizontal overflow at 1280px and 360px. The owner reported acceptable rendering at 200% zoom and passed the manual screen-reader review. `python sdlc/tools/sdlc.py --root docs/test/fixtures/ux-lite ux check` returned 0 errors and 0 warnings. |

The REQ-040/041 integration tests cover the synthetic opt-in request and approval path,
G2 ordering, G3 blocking, stale G1 baselines, artifact integrity, and frontend task classification.
They also cover invalid tokens, contrast thresholds, and warning-only diagnostics. The REQ-039
documentation test checks local prototype links and token references. The REQ-043 documentation
test checks the complete practice catalogue and five defaults. These tests do not establish that a
product's UI is usable, responsive at its target breakpoints, or fully WCAG conformant.
The continuous walkthrough test uses isolated temporary state and test-harness confirmation
input; it does not record real approvals.

## Evidence status and remaining release decisions

- The screen-reader walkthrough and 200% zoom review are complete per the owner's report; the
  browser accessibility tree was not treated as a substitute.
- T-090 is done. Its completion and the hosted CI result are recorded in the tracker; Project
  sync is complete.
- The owner selected v1.5.0 and the GitHub Release draft method. Versioned release notes and a
  deployment/rollback plan are prepared; see [release notes](../release/release-notes-1.5.0.md)
  and [deployment plan](../release/deployment-plan-1.5.0.md).
- The stored G4 approval is for v1.4.0 and is not approval for CR-010/CR-011. A fresh human G4
  decision is required after a Go review; no gate or deployment approval is implied here.
