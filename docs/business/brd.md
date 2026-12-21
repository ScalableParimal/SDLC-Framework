# Business Requirements Document — Agentic SDLC Framework

| Document control | Value |
|---|---|
| Status | Draft for stakeholder review |
| Version | 0.1 |
| Date | 2026-12-15 |
| Business scope authority | Approved requirements baseline BL-014 |
| Detailed specification | [Approved SRS edition BL-014](../requirements/approved/SRS-BL-014.md) |
| Approval purpose | Stakeholder confirmation of business outcomes and scope |

This BRD is a business-facing summary of the approved scope, not a replacement for the SRS.
The tracker records G1 approval of BL-014 on 2026-12-14. The traceability report marks the
active requirements as covered. Stakeholder approval of this BRD is a separate business
decision and does not approve or reopen an SDLC gate.

## 1. Executive summary

The Agentic SDLC Framework provides reusable, human-governed workflows for software teams to
define requirements, plan and track delivery, verify changes, and maintain evidence through
release. It combines local Python tooling, Markdown project documents, Git-based history, and
optional GitHub Project synchronization. It is designed to work for both new projects and
existing product repositories.

The approved scope includes opt-in security testing, controlled requirement baselines and
changes, delivery traceability, optional UX design, brownfield adoption and change support,
client handover exports, and safe framework upgrades. Human owners retain decisions about
requirements, risk exceptions, synchronization, file replacement, and approvals. Automation
must report its limits and must not imply that a scan or generated report guarantees security.

## 2. Business problem and opportunity

The approved requirements address the need to keep software delivery work connected to
business intent and reviewable evidence. Without shared controls, teams can lose the link
between requirements, implementation, tests, and releases; apply changes before their scope
is approved; or mistake incomplete automated checks for successful verification. Teams
adopting a framework in an existing repository also need to preserve product-owned files and
local conventions.

The framework provides an opportunity to make these activities repeatable while keeping
owners in control. Its benefits are expected to include clearer scope, safer changes, more
useful verification evidence, and easier handover. The project has not supplied measured
current-state volumes, costs, or improvement targets; these are **[Input needed]** before
quantifying business value.

## 3. Objectives and success metrics (KPIs)

The following are proposed measures for stakeholder consideration. The framework requirements
define safety and traceability behaviors, but project-specific targets and reporting cadence
have not been supplied.

| Objective | Proposed measure | Target / owner |
|---|---|---|
| Keep approved scope traceable through delivery | Active requirements linked to implementation and verification evidence; releases linked to the applicable approved baseline | **[Input needed]** |
| Make verification status trustworthy | Checks distinguished as passed, incomplete, not run, or not applicable; security reports include scope and limitations | No false “passed” state is allowed by the requirements; business reporting target **[Input needed]** |
| Protect existing product content during adoption and upgrades | Locally modified, unowned, or ambiguous files preserved unless explicitly selected for replacement; removals limited to verified unchanged framework-owned files | Safety behavior is specified; operational KPI and review cadence **[Input needed]** |
| Make controlled change practical | Time or effort to assess and approve a change; number of affected requirements and tasks identified before work proceeds | **[Input needed]** |
| Improve stakeholder confidence and usability | Stakeholder feedback on clarity of requirements, change history, and reports | Survey method, target, and owner **[Input needed]** |

These measures are not additional acceptance criteria or commitments until stakeholders confirm
the targets, data sources, and accountable owners.

## 4. Stakeholders

| Role | Responsibility / interest |
|---|---|
| Project owner / business approver | Confirms business outcomes, scope, priorities, and acceptance of this BRD |
| Requirement owner | Confirms requirement intent and records endorsement or requested changes |
| Business analyst | Facilitates requirement discussions, questions, decisions, and change triage |
| Developer / delivery team | Implements approved scope and provides task and verification evidence |
| Security reviewer | Reviews findings, coverage limits, exceptions, and remediation evidence |
| UX reviewer / product representative | Reviews UX artifacts when a project opts into the UX workflow |
| Product repository owner | Authorizes adoption, verification commands, upgrades, exports, and any file-level replacement |

Names, delegated decision rights, and stakeholder contact details are **[Input needed]** where
they have not been recorded in the project tracker. Formal SDLC gate and deployment decisions
remain with their designated human approvers.

## 5. Scope

### In scope

- Guided, opt-in security testing for supported Python, JavaScript/TypeScript, and .NET project
  profiles, with advisory results by default and explicitly authorized non-production DAST.
- Human-readable security reports, SARIF, dependency SBOM output where available, and honest
  reporting of coverage, provenance, skipped checks, and limitations.
- Requirement analysis, quality checks, stakeholder questions and decisions, endorsements,
  immutable approved baselines, change control, and requirement history.
- Delivery planning and traceability across requirements, tasks, tests, milestones, releases,
  and approved requirement baselines.
- Optional one-way synchronization to GitHub Issues and Projects, with previews and explicit
  owner confirmation before writes.
- Risk-based verification, reusable synthetic sample projects, and documentation checks.
- Optional UX design, prototypes, reference intake, and product-specific Copilot guidance for
  teams that choose to use those capabilities.
- Brownfield adoption, evidence-based code discovery, proportionate change and defect workflows,
  owner-authorized verification, and safe parallel tracker reconciliation.
- Reviewed, framework-free client handover exports and ownership-aware upgrades that preserve
  modified or ambiguous product content by default.

### Out of scope

- Security certification, proof that software has no vulnerabilities, or automatic approval of
  business or SDLC decisions.
- DAST against production or third-party targets without explicit authorization and a
  non-production scope.
- Mandatory UX work for projects that do not opt in.
- An external requirements-management service, automatic electronic signatures, or automatic
  Word/PDF generation.
- Automatic execution of configured product verification commands.
- Remote publishing, Git-history transfer or rewriting, client account transfer, and automatic
  changes to external services as part of handover.

## 6. Business requirements (map to REQ IDs)

The business requirements below group the approved system requirements into stakeholder-level
outcomes. The SRS remains authoritative for detailed acceptance criteria and verification.
“Mixed” priority means the linked requirements include both Must and Should priorities.

| BR | Description | Priority | Related REQ |
|---|---|---|---|
| BR-01 | Help teams perform authorized security checks and review results without false assurance or exposure of sensitive findings. | Must | REQ-001–REQ-006, REQ-008–REQ-010 |
| BR-02 | Establish measurable requirements from incomplete input, preserve human approval, and control changes to approved scope. | Mixed | REQ-019–REQ-026, REQ-028 |
| BR-03 | Preserve requirement history, compare approved baselines, and show which approved requirement set a release implements. | Mixed | REQ-029–REQ-035 |
| BR-04 | Scale verification effort to change risk and provide safe synthetic projects for targeted workflow walkthroughs. | Mixed | REQ-036–REQ-037 |
| BR-05 | Track delivery milestones and work in the SDLC tracker, with an optional, previewed one-way view in GitHub Issues and Projects. | Must | REQ-014–REQ-018, REQ-038 |
| BR-06 | Let product teams with user interfaces opt into requirement-led, accessible UX design and prototype review using owner-approved references. | Mixed | REQ-039–REQ-043, REQ-056 |
| BR-07 | Provide product-specific Copilot instructions derived from approved project decisions and warn when those instructions are missing or stale. | Should | REQ-044–REQ-045 |
| BR-08 | Let existing product teams adopt the framework using reviewed repository evidence, while preserving existing files and conventions. | Must | REQ-046–REQ-048 |
| BR-09 | Support proportionate brownfield changes and fixes, incremental requirement updates, and evidence from owner-authorized existing tests. | Must | REQ-049–REQ-052 |
| BR-10 | Help owners assess likely code and regression impact, connect existing delivery evidence and selected backlog items, and reconcile parallel work safely. | Must | REQ-053–REQ-055 |
| BR-11 | Support iterative business analysis with requirement maturity, linked questions and decisions, endorsements, change triage, and readable baseline changes. | Must | REQ-057–REQ-064 |
| BR-12 | Allow owners to review and export a framework-free product snapshot without altering the source repository or transferring Git history. | Must | REQ-065–REQ-067 |
| BR-13 | Allow adopters to preview and apply framework upgrades while preserving local modifications and ambiguous ownership unless an owner explicitly authorizes a reviewed change. | Must | REQ-068 |
| BR-14 | Keep framework guidance current and make documentation part of delivery completion. | Must | REQ-011–REQ-013 |

The approved SRS retains superseded REQ-007 and REQ-027 for history; they are not active
business requirements in this mapping.

## 7. Business processes (current → future)

The project has not documented or measured the organization’s current operating processes.
Current-state steps, tools, volumes, and pain points are **[Input needed]** for stakeholder
confirmation. The future-state flows below summarize the approved scope.

| Process | Future-state flow |
|---|---|
| Requirement intake and approval | Analyze source notes → record gaps as questions → refine and endorse requirements → request human G1 approval → retain an immutable baseline. |
| Plan and deliver | Link approved requirements to design, tasks, tests, and milestones → obtain applicable human approvals → record implementation and verification evidence. |
| Security verification | Enable checks explicitly → run only applicable and authorized checks → report findings and limitations → support human review and risk decisions. |
| Change an existing product | Assess candidate impact and risks → confirm affected scope with the owner → approve the change before requirement edits → pause affected work until required approvals are recorded → verify with authorized tests. |
| Release and hand over | Link a release to its approved baseline → prepare a reviewable export or upgrade plan when needed → recheck the reviewed plan → require owner confirmation for consequential writes. |

## 8. Assumptions, constraints, and dependencies

- The tracker is the source of truth; project documents are Markdown, structured lifecycle state
  is JSON, and Git preserves the versioned record.
- BL-014 is the approved G1 scope baseline. The corresponding approved SRS contains 66 active
  requirements; two superseded requirements are retained separately for history.
- Security testing and UX workflows are opt-in. Security findings are advisory by default.
- GitHub synchronization requires a configured target and suitable authorization; a dry-run
  preview and explicit owner confirmation precede live writes.
- Existing-product verification commands are owner-configured and must not be run automatically.
- The default implementation architecture uses Python 3.10+ standard-library tooling, local
  Markdown/JSON, Git, and existing GitHub Actions patterns; no external runtime service is
  required by the approved scope.
- Business KPI targets, budget, cost rates, current-state measurements, and target dates are
  **[Input needed]**. No financial or schedule commitment is made by this BRD.
- Standards references (including OWASP ASVS/WSTG and NIST SSDF) guide reporting and process
  alignment; they do not represent certification.

## 9. Risks

| Risk | Business impact | Mitigation / treatment |
|---|---|---|
| Automated security results are interpreted as proof of security | Unaddressed risks may be accepted unknowingly | State scan scope and limitations; distinguish incomplete and unrun checks; retain human review and no-certification language. |
| Product-owned or locally changed files are overwritten during adoption or upgrade | Loss of product guidance, configuration, or data | Use ownership evidence and previews; preserve modified, unowned, and ambiguous files unless explicitly reviewed and selected. |
| Requirements or tracker work diverge from approved scope | Rework, delivery of unapproved behavior, or weak auditability | Link work to requirement IDs; require approved changes and baselines; keep decisions and history visible. |
| GitHub synchronization changes are unexpected | External project records may be stale or incorrectly updated | Preview changes, require explicit confirmation, retain the tracker as source of truth, and verify synchronization results. |
| Product verification has side effects or lacks authorization | Data loss, external changes, or misleading evidence | Require owner authorization for the exact command and scope; report unrun checks as unverified. |
| Missing business targets or current-state data prevent benefit measurement | Stakeholders cannot quantify value or assess improvement | Confirm KPI definitions, owners, measurement sources, and targets before claiming quantified benefits. |

## 10. Approval

This approval is for business acceptance of this BRD. It does not replace requirement-owner
endorsements, G1–G4 gate decisions, or deployment approvals recorded in the SDLC tracker.

| Role | Name | Decision | Date | Comments |
|---|---|---|---|---|
| Business approver | **[Input needed]** | Pending stakeholder review | **[Input needed]** | |
| Product owner | **[Input needed]** | Pending stakeholder review | **[Input needed]** | |

## 11. Sources and traceability

- [Approved SRS edition BL-014](../requirements/approved/SRS-BL-014.md) — normative requirement
  scope and acceptance criteria.
- [BL-014 manifest](../requirements/baselines/BL-014/manifest.json) — approval identity,
  timestamp, included change requests, and artifact integrity metadata.
- [Requirements traceability matrix](../pm/traceability.md) — requirement-to-task and
  requirement-to-test coverage record.
- [Release notes v1.13.0](../release/release-notes-1.13.0.md) — delivered framework-upgrade
  capability and release evidence.
- [Business document workflow](../../sdlc/workflows/docs.md) and
  [BRD template](../../sdlc/templates/brd.md) — document workflow and structure.
