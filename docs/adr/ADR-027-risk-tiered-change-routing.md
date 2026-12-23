# ADR-027: Risk-tiered change routing and combined change review

Status: Proposed for G2 review under approved CR-038 · Date: 2026-12-23 · Requirements: REQ-077, REQ-049, REQ-036, REQ-023, REQ-026

## Context

Every approved change that affects approved artifacts currently re-requests G1, G2 and G3 in
order, each with its own human approval. This is safe, but small or contained changes pay the same
coordination cost as changes to approval semantics or architecture. CR-038 (answer to Q-025)
requires an opt-in routing model. A named human assigns one of three classes, Minor, Standard or
Major; uncertain means Major. Minor and Standard changes use one combined, hash-bound human review
of the affected artifacts only. G4, deployment approval and immutable G1 baselines are unchanged.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Class assignment | Inferred automatically from impact candidates | No extra human step | Agents could lower risk; candidate matches are incomplete (ADR-012) |
| Class assignment | Named human assigns with typed confirmation; agents may only propose | Human-owned risk decision; auditable | One more interactive command per change |
| Combined review | Extend `gate request/approve` to accept several gates | Reuses gate commands | Blurs per-gate semantics and the existing gate records |
| Combined review | New `change-review request/approve/reject` bound to one CR or bug, recording an approval entry for each affected gate | Clear scope; existing gate commands unchanged for Major | New command group and record type |

## Decision

1. **Opt-in.** Risk routing is a project setting changed only through the CLI and off by default.
   When it is off, change and fix routing is exactly as today.
2. **Criteria.** A framework-owned `sdlc/core/risk-classes.md` defines the classes. Any of these
   makes a change **Major**:
   - approval, gate, authorization or autonomy semantics;
   - security, authentication or secrets handling;
   - tracker schema or data migration;
   - deployment or infrastructure;
   - a G2 architecture boundary or ADR decision;
   - unresolved or unknown impact.

   **Standard** covers requirement acceptance or design changes contained within one component,
   with none of the Major triggers. **Minor** covers changes that preserve behavior: wording,
   documentation, tests only, or a contained fix with no change to requirement acceptance.
   Classes map to verification tiers T1/T2/T3 as a floor. The rules in `verification-tiers.md`
   can still raise the tier.
3. **Assignment.** `cr risk CR-xxx` and `bug risk BUG-xxx` with `--class minor|standard|major
   --by "<name>" --rationale "<why>"` assign a class only after an interactive typed
   confirmation (`confirm_human`). An agent may record a non-authoritative proposal with
   `--propose <class>`; a proposal never routes work. A missing class, an uncertain answer, or
   a proposal without assignment is treated as Major.
4. **Reclassification.** The record binds the class to the CR's requirement list and the
   gate-impact assessment from `cr impact --gate-impact`. A later requirement, artifact or
   gate-impact change marks the class stale; routing then refuses until a named human
   reclassifies. Lowering a class always requires a fresh human assignment.
5. **Major routing** keeps the existing G1-to-G2-to-G3 requests and approvals.
6. **Minor and Standard routing** use `change-review request CR-xxx|BUG-xxx --artifact <path> …`.
   - The request records hashes of only the artifacts for gates assessed as affected, using the
     existing `artifact_digest` normalization.
   - `change-review approve|reject … --by "<name>"` is interactive and human-only.
   - Approval re-verifies every hash and refuses on any change. It then records, for each affected
     gate, an approval entry carrying the approver, time, CR/bug ID and artifact hashes.
   - When G1 is affected, approval produces a new immutable G1 baseline through the same baseline
     code as `gate approve G1`.
   - Unaffected gates keep their approvals only under the existing reuse rule (ADR-011).
7. **Unchanged controls.** No class removes human approval. G4 release readiness, per-deployment
   approval, the autonomy profile (ADR-023), batch authorization (ADR-025) and the opt-in QA
   strict checks (ADR-024) are not changed by routing.

The owner selected these options for G2 review. This ADR is not accepted until G2 approval.

## Consequences

- CR and bug records gain a versioned risk-class block. Legacy records without it remain valid and
  route as Major when routing is enabled.
- Gate records gain approval entries whose source is a change review. `status`, `validate`, gate
  evidence packets and `trace` must show the class and the review source.
- The class criteria become a framework-owned document. Changing them is a framework CR.
- Tests cover opt-in defaults, uncertain treated as Major, refusing agent-assigned or lowered
  classes, stale reclassification, hash refusal, per-gate recording, the G1 baseline on combined
  review, and unchanged G4 and deployment paths. T3 applies because approval semantics change.
