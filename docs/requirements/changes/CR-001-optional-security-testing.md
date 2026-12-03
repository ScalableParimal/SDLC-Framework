# CR-001: Make security testing opt-in and non-blocking by default

Requested by: User · Date: 2026-12-03 · Urgency: High · Status: Approved

## Description and rationale

Security testing is an optional product-development step, enabled by the project owner.
When enabled, findings must not silently prevent the rest of the SDLC from progressing.
Use advisory reporting by default and provide an explicit, auditable human decision to
continue when an enforcement policy or incomplete scan would otherwise stop a check.

The approved G1 requirement REQ-007 specified blocking on High/Critical findings. This
change supersedes that behavior.

## Impact analysis

| Area | Impact |
|---|---|
| Requirements (REQ IDs) | Supersedes REQ-007; introduces REQ-010 for opt-in, advisory-by-default behavior and human risk acceptance |
| Design / ADRs | Add project-level enablement, report-only/advisory mode, optional enforcement, and recorded human risk decisions |
| Tasks | No implementation tasks exist yet; planning must cover config, exception records, CLI/workflow UX, and tests |
| Tests | Cover disabled-by-default behavior, advisory findings, enforcement policy, human override, and incomplete scans |
| Deployed environments | None; no security tooling has been implemented or deployed |
| Effort / schedule / risk | Adds policy and workflow design. Advisory-by-default reduces delivery friction but can let unresolved risk proceed; reports and human decisions must make residual risk visible. |

## Options

| Option | Pros | Cons |
|---|---|---|
| Mandatory scans and hard blocking | Strong default enforcement | Conflicts with the user's optional-product workflow and can halt unrelated SDLC work |
| Optional scans, advisory by default, configurable enforcement with a documented human override | Flexible per product; findings remain visible; humans can make traceable risk decisions | Requires well-defined exception and audit records |
| Always report-only, no enforcement mode | Lowest friction | No stronger CI policy for teams that want it |

## Decision (by whom, when)

The user selected optional security testing, advisory/non-blocking behavior by default, and
a human decision path to continue if an optional enforcement policy would otherwise block.
Scanner failures must be reported as incomplete, never as passed. This change is approved
for requirements re-baselining; it does not approve any future risk exception or deployment.
