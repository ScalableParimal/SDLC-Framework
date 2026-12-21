# ADR-020: Explicitly baseline requirement-neutral change requests

Status: Accepted for CR-025 G2 | Date: 2026-12-17 | Requirements: REQ-057, REQ-062, REQ-070

## Context

CR-025 addresses approved changes that do not alter requirement wording, scope, priority, or
acceptance behavior. The current G1 selection includes approved CRs only when requirement
revisions exist. This leaves an approved documentation-only CR unbaselined and its linked task
paused, while a metadata-only G1 does not close that CR. The design must provide an auditable
route without fabricating a requirement revision, weakening the G1 approval, or changing the
release/deployment behavior protected by REQ-070.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Classification storage | Store an explicit classification, actor, time, and rationale on the approved CR record; record the decision in audit history | Reuses the authoritative CR register already included in G1 artifact hashing and baseline snapshots; no new state file | Requires validation to keep mutable CR state, audit history, and the approved baseline consistent |
| Classification storage | Add a separate immutable classification registry | Keeps classification decisions separate from CR lifecycle fields | Adds a state file, snapshot/hashing requirements, and cross-register consistency checks |
| Classification source | Infer requirement-neutral status from a documentation-only title, unchanged SRS, or absence of requirement revisions | No extra user interaction | Ambiguous and unsafe; absence of edits does not prove that the approved scope is requirement-neutral |

## Decision

1. Use the existing `.sdlc/change_requests.json` record as the source for an explicit
   `requirement-neutral` classification and its named decision maker, timestamp, and rationale.
   The classification command requires an approved CR and interactive typed confirmation. It
   verifies the approved document hash and refuses a CR with any requirement revision recorded
   under it.
2. Record the classification in the append-only audit log. G1 review must bind the unchanged
   requirement scope, approved CR document, CR register, and classification decision. A
   requirement-neutral CR is included in a baseline only when it was explicitly classified; G1
   approval marks it `baselined` and records the baseline ID. No requirement revision is created.
3. Keep the existing requirement-changing route: every requirement in the approved CR scope
   must have an applied revision before G1 can baseline that CR. Refuse mixed or partial states;
   never treat a neutral classification as permission to omit a required change.
4. Do not infer classification for existing approved CRs. A missing classification means
   unclassified and pending; it is not automatically baselined or closed.
5. Keep the task guard fail-closed. It continues to pause work for each approved CR and its
   linked requirements. Baselining one CR removes only that CR's pause; other pending changes,
   unresolved impact, and ordinary delivery approvals still apply.
6. Preserve REQ-070's boundary: classification and G1 review do not edit or publish release
   notes, alter tags or assets, change deployment outcomes or eligibility, or modify
   supersession links. Applicable release/deployment approvals and separate owner authorization
   remain necessary.
7. Keep existing baseline manifests and CR records readable without migration. Extend manifests
   additively to record classification details for newly included neutral CRs; validation checks
   their consistency with the snapshotted register and audit history.

## Consequences

- Approved requirement-neutral work can be explicitly reviewed and closed through G1 without
  inventing requirement history or weakening the baseline approval.
- Owners must classify each neutral CR deliberately; legacy approved CRs remain pending until
  separately reviewed.
- G1 snapshots, audit history, CR status, and task guards gain additional consistency rules and
  require focused backward-compatibility and refusal-path tests.
- No external service, dependency, migration, release mutation, or automatic GitHub synchronization
  is introduced.
