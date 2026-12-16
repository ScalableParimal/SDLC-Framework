# ADR-019: Explicit deployment supersession

Status: Proposed for G2 review | Date: 2026-12-16 | Requirements: REQ-070

## Context

CR-023 addresses an unused approved deployment request that remains actionable after a later
deployment of the same version to the same environment has succeeded. Marking the old request
failed or rolled back would misrepresent what happened. REQ-070 requires a named human decision,
an explanation, preserved approval history, safe eligibility checks, reporting, and audit
validation.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| State representation | Store superseded status and replacement metadata on the source record, plus an audit event | Direct reporting; additive fields; uses existing tracker and audit stores | State and audit must be checked for consistency |
| State representation | Keep deployment status unchanged and derive a separate supersession registry/view | Leaves original status untouched | Adds another state model and more complex status/reporting logic |
| Replacement chronology | Compare deployment request-event order in append-only history | Auditable, deterministic, and independent of clock quality | Cannot proceed if history does not unambiguously establish order |
| Replacement chronology | Compare request timestamps | Easy to inspect | Timestamps may be missing, duplicated, or inconsistent |

## Decision

1. Change only the eligible source deployment record to status `superseded`. Add its replacement
   ID, decision maker, non-blank reason, and decision time, and append a `deploy-supersede` audit
   event with the same decision details. Preserve the source's request, baseline, and approval
   fields. Do not copy approval to the replacement.
2. Require an explicit command in the `deploy` family with a named human, a reason, and
   interactive typed confirmation naming both deployments. Never infer or automatically apply
   supersession.
3. The source must be approved and unused. The replacement must be a distinct, successful
   deployment with exactly matching version and environment. Its request event must be later
   than the source request event in append-only history. Refuse when chronology is missing or
   ambiguous; do not use timestamps or tracker-list order as a fallback.
4. Do not migrate existing deployment records. Treat absent supersession fields as the existing
   unsuperseded state.
5. Show the superseded state and replacement in deployment reporting, exclude superseded records
   from actionable `status` recommendations, and reject them in `deploy check`.
6. Make `validate` check that each superseded source, its replacement, the explicit decision
   fields, and the audit event agree. Preserve event multiplicity; report inconsistent or
   ambiguous history rather than deduplicating or repairing it.
7. Keep the operation tracker-only. It does not publish or alter releases or tags, touch an
   environment, or synchronize GitHub issues.
8. After implementation and verification, reconcile D-015 to D-016 only. This records the
   already-completed publication accurately and does not change the v1.14.0 release or tag.

## Consequences

- Stale approved requests can be retired without mislabeling them as failed, rolled back, or
  executed.
- The deployment record remains directly readable, while the append-only event provides the
  decision history; validation is required to detect partial or inconsistent state.
- Existing records remain readable without migration, and none is changed unless a human
  explicitly invokes the command.
- A request history that cannot prove ordering safely blocks supersession and requires owner
  review rather than relying on timestamps.
- The T3 synthetic walkthrough must exercise the command and downstream status/reporting checks
  without approving real project gates.
