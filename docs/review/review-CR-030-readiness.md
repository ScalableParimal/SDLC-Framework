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
| 1 | High | Hosted governance CI | Run [50806223191](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/50806223191) failed at `Tracker self-test` on Ubuntu/Python 3.12. Owner-supplied assertion summaries identify two host-dependent REQ-052 fixtures. Both fixtures are corrected; all 13 targeted tests pass locally on Windows/Python 3.12. | Rerun governance CI on the commit containing the fixture corrections. | Open pending hosted rerun |
| 2 | Medium | Windows Sandbox verification | The real CLI refused reusable verification preflight when Windows Sandbox was unavailable. The consent regression passed with a simulated backend failure; no successful isolated run was verified. | Keep per-run verification consent wherever Sandbox is unavailable or unverified. Verify the backend before enabling isolated grant reuse. | Deferred for restricted pilot; do not issue grants |
| 3 | Medium | VS Code auto-approval | The exact command list is checked in documentation tests. Current [VS Code approval guidance](https://code.visualstudio.com/docs/agents/run/approvals#_configure-terminal-approval-rules) says local Copilot terminal rules belong in User settings, not Workspace settings; that does not meet the approved repository-only scope. | Keep custom auto-approval disabled for the pilot. Reconcile the approved scope with the active VS Code harness before enabling any rule. | Deferred for restricted pilot; no custom rule enabled |

## Release checklist

- [x] Local tracker and documentation suites pass.
- [x] Synthetic intake-to-release walkthrough passes without live GitHub writes or deployment.
- [x] Owner chose the restricted path: per-run verification consent; no reusable Sandbox grants or custom VS Code auto-approval.
- [ ] Hosted governance CI on the reviewed commit passes.
- [ ] Runtime Windows Sandbox boundary is exercised before enabling reusable verification grants.
- [ ] Active VS Code harness/settings scope is verified before enabling custom auto-approval.
- [ ] G4 readiness decision is made by the human approver.

## Recommendation: No-go for CR-030 G4

The owner-approved restricted pilot can proceed without Sandbox grant reuse or custom VS Code
auto-approval; those paths remain disabled. The two reported tracker self-test failures have
test-only corrections, but hosted governance has not run on the corrected revision. This report
is not a gate approval; do not request G4 or claim CR-030 release readiness until the hosted
workflow passes.

## Owner decision: restricted pilot without a Sandbox test machine

On 2026-12-21, the owner approved proceeding without a separate Sandbox machine. For this pilot,
verification commands must use per-run consent; do not issue verification reuse grants or enable
custom VS Code auto-approval. This is not acceptance of unverified isolation, does not lower the
T3 tier, and does not approve release readiness. The current
[governance workflow](../../.github/workflows/sdlc-governance.yml) runs on Ubuntu; passing it
cannot establish the Windows Sandbox runtime boundary.
