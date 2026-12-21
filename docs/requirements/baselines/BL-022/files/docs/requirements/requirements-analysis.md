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

## APICM (CR-028) requirements analysis

Date: 2026-12-17

### Sources and scope

- [CR-028](changes/CR-028.md), approved by Parimal Shere and recorded in the tracker.
- [APICM FRD](apicm-frd.md), revision 0.3, draft for owner review.
- [Working SRS](srs.md), revision 1.14 draft; BL-020 remains the last approved baseline.
- Tracker questions Q-001 through Q-006 and discussion snapshot
  [RD-001](discussions/RD-001/manifest.json).
- Existing brownfield adoption, change/fix, implementation, agent, evidence, and impact
  workflows cited in the FRD.

This analysis addresses only APICM requirements. The approved CR authorizes planned REQ-071.
Parimal Shere is assigned as owner; endorsement has not been recorded. No G1 approval, design,
implementation plan, or development is implied.

### Completeness review

| Topic | Source / evidence | Result | Questions |
|---|---|---|---|
| Purpose | CR-028; FRD §1; reduce repeated discovery and preserve evidence quality | Covered | Q-004 records proposed pilot success targets |
| Scope | CR-028; FRD §§1, 3–4; stakeholder selected a brownfield workflow pilot with portable inventory and deeper Python analysis | Covered | Q-001, Q-005 answered |
| Stakeholders | FRD §1; product owner/delegate accepts knowledge proposals; Parimal Shere owns and endorsed REQ-071 | Covered | Formal G1 approval remains pending |
| Functions | FRD FR-01–FR-09; repository discovery, behavior reconstruction, knowledge, retrieval, impact, updates, validation, workflow reuse, incremental refresh | Covered | Exact parser coverage is a design concern |
| Quality attributes | FRD NFR-01–NFR-04; local-only boundary, governance, Windows/Linux on Python 3.10+, and measurable retrieval targets | Partial | Sensitive-content exclusion policy needs design validation |
| Interfaces | FRD §5; common local retrieval interface through existing workflows | Partial | API/CLI contract and workflow-specific handoff are for G2 |
| Data | FRD §5; reviewed claims and citations versioned, raw source and rebuildable index not versioned | Partial | Cache location, retention, invalidation and dirty-worktree policy are for G2 |
| Constraints | Approved CR; no hosted service, automatic requirement approval, or product-command execution in discovery | Covered | No new gate is proposed |
| Assumptions and dependencies | FRD §§1, 5–6; eligible Git repository, pilot tasks, owner/SME and controlled verification | Partial | Pilot corpus and hardware must be selected before measuring targets |
| Verification | Thirteen Must criteria under REQ-071; each has a keyed acceptance criterion in the FRD; ten labelled tasks proposed | Partial | Targets are proposed and have not been measured |

### Requirement quality review

| Requirement | Quality review |
|---|---|
| REQ-071 | Thirteen independently testable acceptance criteria are grouped under the one identifier authorized by CR-028. This preserves approved scope but makes the umbrella broad; preserve FR/NFR criterion keys in tests and impact evidence. The two Should-level NFRs are excluded from the G1 scope. |

### Agreement and scope readiness

| REQ ID | Scope | Maturity | Owner(s) | Endorsements | Linked Q/D IDs | Rationale or target release |
|---|---|---|---|---|---|---|
| REQ-071 | In scope | Agreed | Parimal Shere | Endorsed by Parimal Shere | Q-001–Q-007 | High-level APICM capability; G1 approval is still required for the active baseline. |

Q-001 through Q-006 are answered and captured in [RD-001](discussions/RD-001/manifest.json);
Q-007 and the owner endorsement are captured in
[RD-002](discussions/RD-002/manifest.json). They record pilot scope, local data handling,
refresh/review ownership, evaluation targets, requirement mapping, requirement ownership, and
the Windows/Linux, Python 3.10+ pilot matrix. The owner endorsement is not G1 approval. NFR-05
and NFR-06 remain outside the active scope unless separately authorized.

### Impact and verification

The post-approval impact scan was run as:

`python sdlc/tools/sdlc.py cr impact CR-028 --path sdlc/tools/sdlc.py --path sdlc/tools/test_sdlc.py`

It found candidate code in `sdlc/tools/sdlc.py`, tests in `sdlc/tools/test_sdlc.py`, and
documents in `docs/business/proposal.md`, the APICM FRD, CR-028, the open-question log, this
analysis, and the SRS. It found no existing tasks or ADR matches; no owner-confirmed impact has
been recorded. Static matches are not a complete blast-radius claim, and the report lists
historical GitHub-release deployments for review. Existing source confirms reuse candidates in
brownfield adoption and impact workflows.

## CR-029 requirements delta

The [approved CR-029](changes/CR-029.md) changes only the initial APICM release acceptance
scope. The [working SRS](srs.md) and [FRD](apicm-frd.md) retain FR-01 through FR-09 and
NFR-01 through NFR-03 as the 12 Must criteria for REQ-071. In particular, FR-04 still requires
budgeted retrieval. NFR-04's full benchmark remains traceable to T-211 for later verification;
it was not met by the pilot, and the initial release makes no token-savings claim.

BL-021 retains the original criterion. The revised REQ-071 needs a new owner endorsement
and G1 decision. Q-008 (follow-up milestone/date) and Q-009 (initial release version) remain
open and do not change the requirements in this review.

The discussion-round comparison `python sdlc/tools/sdlc.py req round diff RD-001 RD-002`
shows REQ-071 owner endorsement and maturity changing to agreed, plus Q-007 answered. It also
lists REQ-007 and REQ-027 as removed between snapshots; both were already marked removed before
CR-028 and were not changed by this work. Their historical removal rationale is absent from the
round snapshots.

`python sdlc/tools/sdlc.py issues sync --dry-run` proposed creating one GitHub issue for REQ-071,
adding it to Project ScalableParimal/5, and setting four Project fields. Live synchronization
has not been run; explicit owner authorization is still required.

`python sdlc/tools/sdlc.py validate` exited 1. It reports one error because Must-have REQ-071
has no task; task planning is deferred until after G1. It also reports that the GitHub issue is
not yet mapped, the requirement change is unapproved by G1, and the two existing legacy
deployment-baseline warnings. No tests or product commands were run for this requirements-only
step. The proposed T2 tier remains appropriate because eventual changes are expected in
assistant-facing workflows or prompts; verify the affected workflow set during design.

All APICM discussion questions are answered and REQ-071 is agreed and owner-endorsed. G1 has not
been requested or approved. Confirm the working SRS and FRD with the owner before requesting the
human G1 decision. G2 technology choices and delivery planning remain out of scope here.
