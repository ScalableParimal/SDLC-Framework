# Requirements analysis - <project>

Sources: List the discussion notes or other inputs reviewed, with dates or versions when known.
Keep the source notes unchanged. Use this checklist as guidance aligned with ISO/IEC/IEEE
29148:2018, not as evidence of certification.

## Completeness review

For each topic, cite the source section or note that it is missing. Mark the topic
`Covered`, `Gap`, or `Not applicable` (with a reason). Link each missing, ambiguous, or
conflicting item to a question in [open-questions.md](open-questions.md), including a
recommended default. If there is no safe default, recommend leaving the decision open.

| Topic | What to check | Source / evidence | Result | Questions (Q-xxx) |
|---|---|---|---|---|
| Purpose | Business problem, goals, and measures of success | | | |
| Scope | Product boundary, included and excluded work | | | |
| Stakeholders | Users, operators, decision makers, and their needs | | | |
| Functions | Main workflows, exceptions, and business rules | | | |
| Quality attributes | Measurable targets such as performance, security, availability, usability, and accessibility | | | |
| Interfaces | Users, hardware, software integrations, and communication boundaries as applicable | | | |
| Data | Entities, ownership, retention, privacy, and migration as applicable | | | |
| Constraints | Technology, budget, schedule, hosting, and regulatory limits | | | |
| Assumptions and dependencies | Unconfirmed conditions, external dependencies, and risks if assumptions fail | | | |
| Verification | Observable acceptance criteria and an appropriate verification method per requirement | | | |

## Requirement quality review

For each candidate requirement, check whether it:

- Is **necessary** for a stated goal or stakeholder need.
- Is **appropriate** to the specification level without prescribing unnecessary design.
- Is **unambiguous**: terms and thresholds have one intended interpretation.
- Is **complete**: relevant inputs, conditions, and outcomes are stated.
- Is **singular**: it expresses one independently verifiable obligation.
- Is **feasible** within known technical and business constraints.
- Is **verifiable** by test, inspection, analysis, or demonstration.
- Is **correct** against the cited source and confirmed stakeholder decisions.
- **Conforms** to the project's requirement format, terminology, and ID conventions.

Review the set for gaps, duplicates, contradictions, and collective feasibility. Record findings
below; use a source reference if a requirement ID has not yet been assigned.

| Requirement ID or source | Quality issue | Question (Q-xxx) or resolution |
|---|---|---|
| | | |

## Requirement agreement and scope readiness

Use the tracker as the source of truth for maturity, deferral, owners, and endorsements.
Complete this review table for candidate requirements before G1; an endorsement is stakeholder
input, not formal baseline approval. Link every unresolved issue to an open question.

| REQ ID | Scope (in / deferred / out) | Maturity | Owner(s) | Endorsements | Linked Q/D IDs | Rationale or target release |
|---|---|---|---|---|---|---|
| REQ-001 | | proposed / in-discussion / agreed | | | | |

## Discussion-round record

Capture each agreed discussion round with `req round capture --label "<round>"`. Keep the
generated round ID and summary here for review; do not edit or reuse an earlier snapshot.

| Round ID | Label | Date | REQ IDs reviewed | Linked Q/D IDs | Summary / next step |
|---|---|---|---|---|---|
| RD-001 | | | | | |
