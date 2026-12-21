# Review — CR-030 readiness (2026-12-21)

Type: Release readiness evidence review (not a G4 request)
Reviewer: AI (proposed); owner review pending

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance |
|---|---|---|---|---|
| CR-030 | T3 | Scoped standing authorization and task-review bypass change approval semantics. | [T3 test report](../test/test-report-CR-030.md); 222 tracker tests, 21 documentation tests, local validation, synthetic intake-to-release walkthrough, and no-write sync preview. | None recorded. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | Hosted governance CI | The corrected fixtures passed `Tracker self-test` in [run 50814247595](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50814247595) on `e8c3bc9`, but `Validate SDLC state` failed because the RD-003 through RD-005 snapshot bytes changed on checkout. | Preserve the nine original snapshot artifact byte streams in Git using the established per-snapshot attributes. Leave the manifests and decisions unchanged, then validate the exact commit. | Fixed in `8d7dd75`; [hosted run 50825101518](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50825101518) passed tracker self-test, state validation and traceability. |
| 2 | Medium | Windows Sandbox verification | The real CLI refused reusable verification preflight when Windows Sandbox was unavailable. The consent regression passed with a simulated backend failure; no successful isolated run was verified. | Keep per-run verification consent wherever Sandbox is unavailable or unverified. Verify the backend before enabling isolated grant reuse. | Deferred for restricted pilot; do not issue grants |
| 3 | Medium | VS Code auto-approval | The exact command list is checked in documentation tests. Current [VS Code approval guidance](https://code.visualstudio.com/docs/agents/run/approvals#_configure-terminal-approval-rules) says local Copilot terminal rules belong in User settings, not Workspace settings; that does not meet the approved repository-only scope. | Keep custom auto-approval disabled for the pilot. Reconcile the approved scope with the active VS Code harness before enabling any rule. | Deferred for restricted pilot; no custom rule enabled |
| 4 | High | Approved baseline content | `baseline show BL-023` reports CR-030 approved by Parimal Shere, but the captured [BL-023 SRS](../requirements/baselines/BL-023/files/docs/requirements/srs.md) and current [SRS](../requirements/srs.md) say G1 approval is pending and BL-022 remains the last approved baseline. | Do not edit the immutable BL-023 snapshot. Have the owner resolve this through a behavior-preserving clarification addendum or an approved corrective change and new baseline; verify the tracker and SRS agree before requesting deployment. | Open; deployment request blocked pending owner resolution |

## Release checklist

- [x] Local tracker and documentation suites pass.
- [x] Synthetic intake-to-release walkthrough passes without live GitHub writes or deployment.
- [x] Owner chose the restricted path: per-run verification consent; no reusable Sandbox grants or custom VS Code auto-approval.
- [x] Hosted governance CI on commit `8d7dd75` passes (run 50825101518).
- [ ] Runtime Windows Sandbox boundary is exercised before enabling reusable verification grants.
- [ ] Active VS Code harness/settings scope is verified before enabling custom auto-approval.
- [ ] G4 readiness decision is made by the human approver.
- [ ] Resolve the BL-023 approval-text inconsistency before any deployment request.

## Recommendation: Hold deployment request pending baseline consistency resolution

Hosted governance checks now pass on the snapshot-preserving commit. The owner-approved
restricted pilot keeps per-run verification consent and custom VS Code auto-approval disabled;
the Windows Sandbox boundary and active VS Code settings remain unverified. T-220 evidence has
been accepted and the task is complete. Although `gate check G4` exits 0, the approved baseline
record conflicts with its captured SRS text. Do not create a deployment request until the owner
resolves that inconsistency without editing the immutable snapshot. The confirmed target is
`github-release` v1.18.0, but no deployment request, approval, or execution has occurred.

## Owner decision: restricted pilot without a Sandbox test machine

On 2026-12-21, the owner approved proceeding without a separate Sandbox machine. For this pilot,
verification commands must use per-run consent; do not issue verification reuse grants or enable
custom VS Code auto-approval. This is not acceptance of unverified isolation, does not lower the
T3 tier, and does not approve release readiness. The current
[governance workflow](../../.github/workflows/sdlc-governance.yml) runs on Ubuntu; passing it
cannot establish the Windows Sandbox runtime boundary.
