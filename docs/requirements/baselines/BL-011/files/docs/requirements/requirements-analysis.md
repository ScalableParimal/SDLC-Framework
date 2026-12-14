# Requirements analysis - Agentic SDLC Framework (CR-018)

Date: 2026-12-13

## Sources and scope

- [CR-018](changes/CR-018.md), approved by the requester and recorded in the tracker.
- [Current SRS](srs.md), including the approved baseline history through BL-010.
- [Open questions and decisions](open-questions.md), Q-021 through Q-025.

This analysis covers the eight proposed capabilities for iterative business-analysis work and
their interaction with existing requirements REQ-022, REQ-024 and REQ-050. Their registered
acceptance criteria are not changed by CR-018. This analysis does not authorize implementation.
All eight proposed requirements are Must and are intended as one delivery.

## Completeness review

| Topic | Source / evidence | Result | Questions |
|---|---|---|---|
| Purpose | CR-018; support multi-round elicitation and controlled post-baseline changes | Covered | None open |
| Scope | CR-018; REQ-057–REQ-064; all capabilities included | Covered | Q-023 answered |
| Stakeholders | Business analyst, assigned requirement owners, named human approver | Covered | Q-024 answered |
| Functions | Maturity, question/decision records, snapshots, endorsements, triage, clarification addenda, baseline summaries | Covered | Q-021, Q-022, Q-025 answered |
| Quality attributes | Auditability, immutable approved baselines, accurate impact and traceability | Covered | No new numeric targets proposed |
| Interfaces | Tracker CLI, Markdown SRS/CR/question records, baseline reports | Covered | Implementation interface details remain for G2 |
| Data | Requirement maturity and owner, Q/D records, round snapshots, CR state, clarification addenda | Covered | Storage schema remains for G2 |
| Constraints | Existing human G1 approval, approved CR before edits, no mutation of approved snapshots, no production implementation before G3 | Covered | None open |
| Assumptions and dependencies | Existing tracker, immutable snapshots, G1–G3 sequencing, and requirement history are reused | Covered | Design dependencies to be reviewed at G2 |
| Verification | Each new requirement has observable acceptance criteria and `test` verification | Covered | Test design and task mapping remain for G3 |

## Requirement quality review

| Requirement | Quality review |
|---|---|
| REQ-057 | Defines the effective baseline during re-baselining, affected-work pause, unknown-impact treatment, and the prohibition on starting proposed-scope work. |
| REQ-058 | Separates maturity from approval status and specifies active-baseline eligibility, deferral, and reactivation. |
| REQ-059 | Specifies identifiers, links, ownership, dates, blocking behavior, and preservation of unresolved questions. |
| REQ-060 | Requires uniquely identified, retained discussion snapshots and reviewable differences. |
| REQ-061 | Defines owner assignment and endorsement conditions while preserving G1 as the only formal baseline gate. |
| REQ-062 | Defines the initial and disposition states, BA triage responsibility, human approval, and reasoned history. |
| REQ-063 | Preserves approved artifact integrity by using a linked addendum; normative changes use full G1. |
| REQ-064 | Defines summary contents and prohibits unsupported impact or estimate claims. |

## Decisions and remaining design work

The requester confirmed the decisions recorded in Q-021 through Q-025: agreed-only G1
eligibility; separate clarification addenda for behavior-preserving wording; all eight
capabilities as Must and delivered together; endorsements from all assigned owners before
agreement; and BA-led triage with a named human making formal decisions.

No blocking requirements questions remain for this CR. G2 must define the tracker data model,
state transitions, CLI operations, snapshot and addendum format, migration compatibility, and
the generation of business-readable baseline differences. Those are design decisions, not
assumptions made by this requirements baseline.

## Impact confirmation and verification evidence

The post-approval candidate scan was run with:

`python sdlc/tools/sdlc.py cr impact CR-018 --path sdlc/tools/sdlc.py --path sdlc/tools/test_sdlc.py`

It found candidate code in `sdlc/tools/sdlc.py`, regression tests in
`sdlc/tools/test_sdlc.py`, and candidate documents in this analysis, the SRS, the requirements
history report, and CR-018. It found no open tasks or ADR matches. It listed ten historical
deployments for baseline-link review only. The requester confirmed tracker/state, tests,
requirements artifacts, workflows/templates/guidance, architecture/ADRs, downstream proposal/
delivery/test plans, and historical baseline-link review as the impact scope. The requester
confirmed that historical releases are not to be modified.

The impact command cautions that static matches are candidates, not a complete blast-radius
claim; indirect dependencies still need review during design. No product tests were run because
this step changes only requirements and documentation.

`python sdlc/tools/sdlc.py validate` was run after registering the requirements and exited 1.
It reports eight errors because each new Must requirement has no task yet; the approved
workflow schedules task planning only after G1. It also reports missing issue-number warnings
for the new requirements, unapproved-change warnings while they await G1, existing legacy
deployment-baseline warnings, and proposal-coverage warnings. These are recorded as outstanding
follow-up evidence, not treated as passing validation.
