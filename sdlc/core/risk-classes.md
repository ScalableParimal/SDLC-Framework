# Change risk classes

Risk-tiered routing is opt-in for each project
(`python sdlc/tools/sdlc.py risk-routing enable --by "<name>"`). When it is off, change and
fix routing is unchanged: affected gates are requested in G1-to-G2-to-G3 order. Changing these
criteria is a framework change request.

## Who assigns the class

A named human assigns the class to an approved change request (`cr risk`) or an open bug task
(`bug risk`). Assignment needs typed confirmation in an interactive terminal. An assistant may
record a proposal with `--propose`. A proposal never routes work.

These cases route as **Major**:

- no assigned class;
- only an agent proposal;
- any gate impact assessed as `unknown`;
- a stale class.

A class becomes stale when the requirement list, the CR document or the gate-impact assessment
changes after assignment. For a bug task, the title also counts. A stale class must be
reassigned by a named human, and lowering a class always needs a fresh human assignment.

## Major

The change is **Major** if any of these apply:

| Trigger | Examples |
|---|---|
| `approval-semantics` | Gates, approvals, authorization, autonomy profiles or grants |
| `security` | Security controls, authentication or secrets handling |
| `schema-migration` | Tracker or product schema changes, data migration |
| `deployment` | Deployment, release or infrastructure |
| `architecture` | A G2 architecture boundary or an ADR decision |
| `unknown-impact` | Unresolved or unknown impact |

Major changes keep the existing route: request each affected gate in G1-to-G2-to-G3 order, each
with its own human approval.

## Standard

Requirement acceptance or design changes contained within one component, with no Major trigger.

## Minor

Behavior-preserving changes:

- wording or documentation;
- tests only;
- a contained fix that does not change requirement acceptance.

## Routing and verification tier

| Class | Route | Verification tier floor |
|---|---|---|
| Minor | One combined, hash-bound `change-review` of the affected artifacts | T1 |
| Standard | One combined, hash-bound `change-review` of the affected artifacts | T2 |
| Major | Affected gates requested in G1-to-G2-to-G3 order | T3 |

The tier floor combines with [verification-tiers.md](verification-tiers.md). The higher of the
class floor and the rule-triggered tier applies.

## Unchanged by every class

- Every route needs human approval.
- Requirement changes still produce a new immutable G1 baseline.
- G4 release readiness and per-deployment approval are separate human decisions.
- The autonomy profile, batch authorization and QA strict checks are unchanged.
