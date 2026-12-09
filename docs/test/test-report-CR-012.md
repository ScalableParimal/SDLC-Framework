# CR-012 verification - product-specific Copilot instructions

Date: 2026-12-09. Scope: REQ-044 and REQ-045; tasks T-091–T-096.
Required tier: **T2**, because the change modifies assistant-facing workflows and adds a template,
without changing gate or approval rules.

## Verified locally

| Check | Result |
|---|---|
| `python -m unittest discover -s sdlc/tools` | 186 passed, 0 failures, 0 skipped. |
| `python sdlc/tools/sdlc.py validate` | Exit 0; existing D-001/D-002 legacy warnings and the expected missing product-instructions warning. |
| `git diff --check` | Exit 0. |
| Synthetic T2 walkthrough | Passed; details below. Temporary sample projects were cleaned up. |
| Hosted governance CI | Passed: implementation run [48260217677](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48260217677) completed on `a0ed04833ed5c6833425bad022b3b85dcee61acf`; candidate run [48265187343](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48265187343) completed on `d1a6d8f96aea90b45bcecbbcc921e021856fd343`; updated review-package run [48265923992](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48265923992) completed on `31b7d144b5e3a89bc59ed0e7ed80e234491a3605`. All runs passed tracker self-test, validation, and traceability summary. |

## T2 targeted walkthrough

The walkthrough used isolated projects created with `sample create`. Their G1/G2/G3 decisions
were synthetic fixture data, labelled as such; they were not human approvals.

### Post-G2 drafting and G3 boundary

- Created a `plan` sample with synthetic G1/G2 approvals and G3 not requested.
- Installed the framework, drafted `.github/instructions/product.instructions.md` from its
  template, and cited the sample architecture. `Verified commands` was initially empty.
- Added a documentation task and requested G3 with the delivery plan and product instructions as
  evidence. `status` showed G3 pending. The walkthrough stopped there; no gate approval was made.

### Implementation checks

- Created an `implement` sample with synthetic G1-G3 decisions and installed the framework.
- `validate` exited 0 while warning that product instructions were missing. With a documentation
  task in progress, `python sdlc/tools/sdlc.py validate` again exited 0; its result was recorded as
  task evidence and then included in the instructions' `Verified commands` section.
- Made the instructions older than `docs/design/architecture.md`. `validate` exited 0 and named
  the newer architecture source in its stale warning. No frontend warning appeared because UX
  was not enabled.
- Changed the installed framework template, then ran `install.py --force`. The framework template
  was refreshed and the project-owned product instructions remained byte-for-byte unchanged.
- The walkthrough stopped before G4. It made no human approvals or deployments.

## Failures and skips

No failures or skipped automated tests.

## Defects

No defects were opened as a result of this verification.

## Requirement coverage

The [test plan](test-plan.md) maps REQ-044 and REQ-045 to the focused installer and tracker tests,
`validate`, and this walkthrough. The [traceability matrix](../pm/traceability.md) is the
authoritative task-status view.

## Exit criteria - local and hosted verification complete

Automated tests, validation, the T2 walkthrough, diff checks, and hosted governance CI passed.
This report is evidence only and is not G4 approval or deployment authorization.
