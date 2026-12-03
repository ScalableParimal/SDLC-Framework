# ADR-002: Make security checks opt-in and advisory by default

Status: Accepted · Date: 2026-12-03 · Requirements: REQ-001, REQ-004, REQ-010 (supersedes REQ-007)

## Context

Security testing should be available during product development without forcing every project
to run it or making findings silently stop unrelated lifecycle work. Teams may still want an
explicit enforcement policy, and humans need a traceable way to proceed when they accept risk.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Always run and fail on High/Critical findings | Strong uniform enforcement | Conflicts with opt-in product workflows and can halt ordinary delivery |
| Opt-in, advisory by default, optional enforcement with human risk acceptance | Respects project choice while preserving a stronger policy path and audit trail | Requires policy configuration and risk-decision records |
| Always advisory; no enforcement mode | Lowest friction | No supported route for teams that explicitly need CI enforcement |

## Decision

- Security checks are **disabled by default** and run only when the project owner opts in.
- The default mode is **advisory**. Findings do not block ordinary SDLC phase transitions.
- A project may explicitly opt into enforcement. The current CLI evaluates all High/Critical
  findings in the supplied report; it does not yet distinguish new findings from a separate
  baseline. A valid per-finding risk decision is therefore required for any such finding that
  should not block continuation. Baseline comparison may narrow enforcement in a future change.
- In enforcement mode, a human may record a per-finding risk acceptance with finding ID,
  owner, rationale, compensating control, approver, timestamp, and expiry. Critical exceptions
  expire after 30 days; High after 90 days. The approval is a terminal CLI action and is
  accepted only with an enabled enforcement profile, typed confirmation, and a matching finding
  in the supplied SARIF. It is recorded in versioned tracker state and matched to the audit log,
  not inferred from chat or edited state.
- Scanner execution failures are **incomplete**, never passed. In advisory mode they appear as
  a visible warning and do not silently stop unrelated SDLC work. If enforcement is enabled,
  a human must explicitly acknowledge incomplete coverage before proceeding. The acknowledgement
  is bound to the run ID and SHA-256 of the exact report and does not change its incomplete status.
- The normal G4 reviewer sees security results when scans were run; "not run" because the
  project opted out is not represented as a pass.

## Consequences

- Configuration and reporting must clearly distinguish disabled, advisory, enforcement,
  passed, findings-present, and incomplete states.
- Reports and summaries must never hide accepted findings; they remain visible with the
  acceptance rationale and expiry.
- A human override does not change a finding to "fixed" and does not change an incomplete scan
  to "passed".
