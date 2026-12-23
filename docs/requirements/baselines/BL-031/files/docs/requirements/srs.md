# Software Requirements Specification — Agentic SDLC Framework

Version: 1.20 · Source: `requirements/security-testing.md`

## 1. Document control

### Revision history

| Version | Status at submission | Date | Author | Summary of changes |
|---|---|---|---|---|
| 0.8 | Submitted for G1 review | 2026-12-05 | ScalableParimal | Adds CR-007 requirements REQ-029–REQ-035; reorganizes requirements by subject area; removes approval status from the document header. |
| 0.9 | Submitted for G1 review | 2026-12-07 | ScalableParimal | Adds CR-008 requirements REQ-036–REQ-037 for risk-based verification tiers and a reusable synthetic sample project. |
| 1.0 | Submitted for G1 review | 2026-12-07 | ScalableParimal | Adds CR-009 requirement REQ-038 to require and detect GitHub Project synchronization. |
| 1.1 | Submitted for G1 review | 2026-12-08 | ScalableParimal | Adds CR-010/CR-011 requirements REQ-039–REQ-043 for opt-in UX design, prototyping, approval and Anti-AI-Slop practices. |
| 1.2 | Submitted for G1 review | 2026-12-08 | ScalableParimal | Adds CR-012 requirements REQ-044–REQ-045 for product-specific Copilot instructions grounded in approved design. |
| 1.3 | Submitted for G1 review | 2026-12-09 | ScalableParimal | Adds CR-013 requirements REQ-046–REQ-048 for adopting existing product repositories, grounded codebase discovery and merge-safe installation. |
| 1.4 | Submitted for G1 review | 2026-12-10 | ScalableParimal | Adds CR-014 requirements REQ-049–REQ-052 for impact-based brownfield changes, incremental requirements, existing-test evidence and configured verification commands. |
| 1.5 | Submitted for G1 review | 2026-12-10 | ScalableParimal | Adds CR-015 requirements REQ-053–REQ-055 for code impact analysis, existing delivery/backlog integration and safe parallel tracker work. |
| 1.6 | Submitted for G1 review | 2026-12-11 | ScalableParimal | Clarifies REQ-055 audit event preservation under CR-016 and corrects stale CR-015 decision references. |
| 1.7 | Submitted for G1 review | 2026-12-13 | ScalableParimal | Adds CR-017 requirement REQ-056 for reference design intake and updates REQ-039, REQ-041 and REQ-042 for single-direction strict references, reference and offline checks, and reference fidelity. |
| 1.8 | Submitted for G1 review | 2026-12-13 | Parimal Shere | Adds CR-018 requirements REQ-057–REQ-064 for BA-led requirement maturity, decisions, discussion rounds, owner endorsements, triage, clarification addenda and affected-only work pauses. |
| 1.9 | Submitted for G1 review | 2026-12-14 | Parimal Shere | Adds CR-019 requirements REQ-065 through REQ-067 for export-first client handover. |
| 1.10 | Submitted for G1 review | 2026-12-14 | Parimal Shere | Amends REQ-017 acceptance criteria under CR-020 to derive Epic and Feature delivery status from tracker assignments. |
| 1.11 | Submitted for G1 review | 2026-12-14 | Parimal Shere | Adds CR-021 requirement REQ-068 for safe, reviewable upgrades in adopted product repositories. |
| 1.12 | Submitted for G1 review | 2026-12-16 | Parimal Shere | Adds CR-023 requirement REQ-070 for explicitly superseding unused deployment approvals after a matching deployment succeeds. |
| 1.13 | Submitted for G1 review | 2026-12-17 | Copilot | Adds owner-endorsed CR-025 acceptance criteria to REQ-057, REQ-062, and REQ-070 for requirement-neutral change requests. |
| 1.14 | Draft for G1 submission | 2026-12-17 | Copilot | Proposes REQ-071 for APICM under approved CR-028; owner endorsed the requirement, and G1 approval is pending. |
| 1.15 | Draft for owner review | 2026-12-19 | Copilot | Revises REQ-071 under CR-029 to defer NFR-04 from initial APICM release acceptance without claiming token savings. |
| 1.16 | Draft for G1 submission | 2026-12-21 | Copilot | Adds REQ-072 and revises REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051 and REQ-052 under CR-030. |
| 1.17 | Draft for G1 submission | 2026-12-21 | Copilot | Adds owner-endorsed REQ-073–REQ-076 and CR-031 acceptance addenda to REQ-017, REQ-020, REQ-049 and REQ-051 for opt-in, non-blocking tester and QA capabilities. |
| 1.18 | Draft for G1 submission | 2026-12-22 | Copilot | Revises REQ-071 FR-06 under approved CR-032 for automatic proposal reconciliation and owner/delegate batch review of citation-only refreshes. |
| 1.19 | Draft for G1 submission | 2026-12-22 | Copilot | Revises REQ-038, REQ-049, REQ-051 and REQ-072 under approved CR-034 for bounded task batches, grouped Project sync, staged verification, generated gate evidence and stage timing. Records non-blocking G2 questions CR-034/Q-019–Q-021. |
| 1.20 | Draft for G1 submission | 2026-12-23 | Copilot | Adds owner-endorsed CR-033 acceptance additions to REQ-071 for APICM freshness, repair, anchored citations and informational lifecycle visibility. |
| 1.21 | Draft for G1 submission | 2026-12-23 | Copilot | Revises REQ-049 under approved CR-036 to move the timing comparison to post-release work while retaining structured reporting and the no-savings-claim safeguard. |
| 1.22 | Draft for G1 submission | 2026-12-23 | Copilot | Adds owner-endorsed REQ-077–REQ-081 and acceptance additions to REQ-023, REQ-026, REQ-028, REQ-036 and REQ-049 under approved CR-038. Covers risk-tiered change routing, opt-in GitHub-native approval evidence, a modular CLI, a local MCP server and Spec Kit interoperability. Records owner answers to CR-038/Q-025–Q-029. |

G1 is the formal approval of this SRS. Check the tracker and baseline manifest for the approval
decision and its identity. Do not edit this document after approval to record approval metadata.
CR-007 requirements REQ-029–REQ-035 are baselined in BL-001; CR-008 requirements
REQ-036–REQ-037 are baselined in BL-002; CR-009 requirement REQ-038 is baselined in BL-003;
and CR-010/CR-011 requirements REQ-039–REQ-043 are baselined in BL-004. CR-012 requirements
REQ-044–REQ-045 are baselined in BL-005, CR-013 requirements REQ-046–REQ-048 are baselined
in BL-006, CR-014 requirements REQ-049–REQ-052 are baselined in BL-007, and the original
CR-015 requirements REQ-053–REQ-055 are captured in BL-008. CR-017 requirement REQ-056 is
baselined in BL-010.

## 2. Purpose and business goals

Add reusable, interactive SDLC capabilities to help development teams find, triage, and report
software security risks, and optionally derive and validate user interfaces from approved
requirements before implementation. The framework must provide useful automation without
implying that automated scans prove software is secure. For existing products, it also supports
proportionate change and defect workflows, incremental requirement baselines, and evidence from
owner-authorized existing verification commands. Business analysts can also refine requirements
through multiple discussion rounds, record stakeholder decisions, and manage post-baseline changes
without losing the distinction between an approved baseline and proposed work. For existing
products, the framework also proposes persistent, evidence-backed product knowledge and
task-specific context retrieval to reduce repeated repository discovery while distinguishing
observed behavior from approved requirements.

## 3. References

- [Initial security-testing requirements](../../requirements/security-testing.md)
- [CR-001](changes/CR-001-optional-security-testing.md)
- [CR-002](changes/CR-002-requirement-id-alignment.md)
- [CR-003](changes/CR-003-framework-docs-currency.md)
- [CR-004](changes/CR-004-github-project-management-sync.md)
- [CR-005](changes/CR-005-requirement-lifecycle-governance.md)
- [CR-006](changes/CR-006-exact-approval-hash.md)
- [CR-007](changes/CR-007.md)
- [CR-008](changes/CR-008.md)
- [CR-009](changes/CR-009.md)
- [CR-010](changes/CR-010.md)
- [CR-011](changes/CR-011.md)
- [CR-012](changes/CR-012.md)
- [CR-013](changes/CR-013.md)
- [CR-014](changes/CR-014.md)
- [CR-015](changes/CR-015.md)
- [CR-016](changes/CR-016.md)
- [CR-017](changes/CR-017.md)
- [CR-018](changes/CR-018.md)
- [CR-019](changes/CR-019.md)
- [CR-022](changes/CR-022.md)
- [CR-023](changes/CR-023.md)
- [CR-028](changes/CR-028.md)
- [CR-031](changes/CR-031.md)
- [APICM Functional Requirements Document](apicm-frd.md)
- IEEE 29148 requirements-engineering guidance; alignment only, not certification.

## 4. Scope and product perspective

### In scope

- CI and local workflows for SAST, SCA, secret scanning, and applicable infrastructure and
  container scanning.
- Security testing is opt-in per product, advisory and non-blocking by default; projects may
  configure stronger enforcement with an auditable human risk-decision path.
- Opt-in DAST for explicitly authorized non-production targets.
- Initial project stack profiles for Python, JavaScript/TypeScript (including React and
  jQuery projects), and .NET.
- SARIF, Markdown security reports, CycloneDX SBOMs, and OWASP ASVS v5 Level 2 control
  coverage reporting.
- Optional enforcement policy: projects may choose to gate on new confirmed High/Critical
  findings. Findings do not block normal SDLC progression by default. If enforcement would
  stop a configured check, provide an explicit, recorded human risk decision to continue.
- Pre-existing High/Critical findings require reviewed exceptions with an owner and expiry
  when the project chooses an enforcement policy.
- Map findings to CWE and CVSS where available, and map applicable testing to OWASP ASVS and
  WSTG guidance. Describe process alignment to NIST SSDF without claiming certification.
- Optional UX design, prototype and validation workflow for products with a UI; disabled by
  default so projects that do not opt in retain the existing lifecycle.
- Owner-supplied reference designs (HTML templates, authorized URL snapshots, screenshots or
  exported design files) recorded with provenance, licence and fidelity, and used to derive
  the prototype for approved requirements.
- Product-specific Copilot instruction files derived from approved architecture, requirements
  and (when enabled) UX design, kept separate from framework-owned instructions.
- Opt-in product documentation workflows and templates for user, technical/developer,
  infrastructure/operations, and client handover documents, with CLI-enforced documentation
  outcomes for implementation tasks and release-readiness checks.
- Safe adoption of the framework on existing product repositories, including evidence-based
  discovery and approved recording of the existing-code baseline without modifying product files.
- Impact-based change and defect workflows for adopted products, incremental requirement
  baselines, mapping of existing tests to requirements, and owner-configured verification commands.
- Read-only code impact and regression-scope analysis, links to existing CI/CD evidence, previewed
  imports from existing GitHub backlogs, and safe reconciliation of parallel tracker work.
- Iterative business-analysis support: requirement maturity and deferral, linked questions and
  decisions, reviewable discussion rounds, requirement-owner endorsements, change triage,
  behavior-preserving clarification addenda, and business-readable baseline changes.
- Proposed APICM support for evidence-linked repository discovery, reconstructed behavior,
  structured product knowledge, task-specific context retrieval, impact candidates, incremental
  refresh, and knowledge validation in existing SDLC workflows.
- Opt-in tester and QA capabilities for defect management, early testability review, criterion-
  level coverage, test execution and run history, regression, UAT, exploratory testing, QA metrics,
  quarantine, and test environment/data planning. Disabled by default and advisory by default.
- Opt-in risk-tiered change routing, where a human assigns each change a risk class and lower
  classes use one combined, hash-bound human review. Also opt-in GitHub-native approval
  evidence for gate, CR and deployment approvals. Both preserve human-only approval, G4 and
  per-deployment approval.
- A modular, behavior-compatible tracker CLI; an optional local MCP server for agents with no
  approval tools; and preview-first GitHub Spec Kit import and export.
- Proposed APICM support for evidence-linked repository discovery, reconstructed behavior,
  structured product knowledge, task-specific context retrieval, impact candidates, incremental
  refresh, and knowledge validation in existing SDLC workflows.

### Out of scope

- Unapproved scans of third-party or production systems.
- A claim of security certification or proof that an application has no vulnerabilities.

## 5. Stakeholders and users / personas

| Persona | Description | Key needs |
|---|---|---|
| Developer | Builds and changes the project | Actionable findings, remediation guidance, useful local checks |
| Security reviewer | Reviews risk and exceptions | Traceable findings, ASVS coverage, evidence, and limitations |
| Project owner | Approves delivery decisions | Clear CI policy, security report, and release risk summary |
| Business analyst | Elicits and refines requirements across stakeholder discussions | Visible maturity, decisions, unresolved questions, scope changes, and reviewable drafts |
| Requirement owner | Owns the intent and acceptance of assigned requirements | A clear way to endorse or request changes without replacing formal G1 approval |
| Tester / QA analyst | Reviews testability and designs or executes tests | Traceable criteria, usable defect and test records, clear limits, and optional workflows |

## 6. Functional requirements

### 6.1 Security testing

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-001 | Provide an interactive security workflow | must | `requirements/security-testing.md#Context` | Given an initialized project, when the security workflow runs, then it guides the user through applicable checks, results, triage, and report generation without claiming unverified results. |
| REQ-002 | Run applicable SAST, SCA, secret, IaC, and container checks | must | `requirements/security-testing.md#Confirmed scope` | Given a Python, JavaScript/TypeScript, or .NET project, when the configured checks run, then applicable checks execute and the report identifies checks that were not run or are not applicable. |
| REQ-003 | Support initial project stacks | must | `requirements/security-testing.md#Confirmed scope` | Given a Python, JavaScript/TypeScript (including React or jQuery), or .NET project, when the security profile detects its stack, then it selects the corresponding supported scanner profile and reports any coverage gap. |
| REQ-004 | Limit DAST to authorized non-production targets | must | `requirements/security-testing.md#Confirmed scope` | Given DAST is enabled, when the target is not explicitly configured and authorized as non-production, then no network scan runs; when authorization is present, then only that target is scanned. |
| REQ-005 | Produce security reports and SBOM | must | `requirements/security-testing.md#Confirmed scope` | Given applicable scans complete, when report generation succeeds, then SARIF and a human-readable Markdown report are produced, and a CycloneDX SBOM is produced when dependency inventory is available. |
| REQ-006 | Report standards coverage and provenance | must | `requirements/security-testing.md#Initial acceptance expectations` | Given findings and an ASVS profile, when the report is generated, then it records commit, scan time, scope, tool/ruleset versions, counts, severity, available CWE/CVSS references, remediation guidance, and evidence-based ASVS/WSTG coverage statuses without a certification claim. |

### 6.2 Security policy and reporting

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-008 | Protect sensitive security data | must | `requirements/security-testing.md#Initial acceptance expectations` | Given a secret finding or sensitive scan evidence, when logs, SARIF, SBOM, or Markdown reports are generated, then secret values are redacted and the report does not disclose credentials. |
| REQ-009 | Describe coverage boundaries and avoid false assurance | must | `requirements/security-testing.md#Initial acceptance expectations` | Given any scan result, when users read the report or workflow summary, then skipped checks, limitations, and the need for human review are explicit; no clean result is presented as proof of security. |
| REQ-010 | Make security testing opt-in and advisory by default | must | `docs/requirements/changes/CR-001-optional-security-testing.md` | Given a project with security testing not enabled, when its normal SDLC workflow runs, then security scans are not run. Given an enabled scan with findings or scanner failure, when the normal SDLC progresses, then findings do not block progression by default and failures are marked incomplete, never passed. Given a project that explicitly enables enforcement and a check would block, when a human records a risk decision with owner, rationale, mitigation, and expiry, then the workflow records the decision and allows the human-authorized continuation. |

### 6.3 Framework and product documentation

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-011 | Keep the framework user guide complete | must | `docs/requirements/changes/CR-003-framework-docs-currency.md` | Given the framework README, when a user reads it, then the workflow command table lists every `/sdlc-*` command including `/sdlc-security`, a section explains optional security scanning and links to `security/README.md`, and the README links to `CHANGELOG.md`. |
| REQ-012 | Detect user-guide drift automatically | must | `docs/requirements/changes/CR-003-framework-docs-currency.md` | Given a prompt file `.github/prompts/<name>.prompt.md`, when the framework test suite runs locally or in the SDLC governance CI workflow, then the suite fails and names the command if `/<name>` has no row in the README command table, and passes when every prompt has a row. |
| REQ-013 | Include docs in the definition of done | must | `docs/requirements/changes/CR-003-framework-docs-currency.md` | Given a task that adds or changes a user-facing feature, when the implement workflow reaches review or done, then it requires the README and `CHANGELOG.md` to be updated (or records why no update is needed), and the review workflow checks this before recommending release. |
| REQ-069 | Maintain complete product documentation throughout change delivery | must | `docs/requirements/changes/CR-022.md` | Given a product repository opts into this capability, when documentation is prepared, then the framework provides workflow guidance and templates for a user manual, technical/developer guide, infrastructure/operations guide, and client handover index. Given an implementation task changes product behavior, an API, configuration, or infrastructure in an opted-in repository, when the task is moved to review, then the CLI rejects the transition unless the task records updated documentation paths or a non-empty reason why no documentation update is needed. Given an opted-in repository has a task missing its documentation outcome, when validate or release readiness checks run, then the missing task is identified and release readiness is blocked; when documentation is not enabled, existing projects and legacy tracker state remain compatible without a documentation-specific blocker. |

### 6.4 GitHub project management

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-014 | Track delivery milestones in the tracker | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given a delivery plan, when the AI runs `milestone add --id M6 --title <t> [--due <date>]` and `task add\|update --milestone M6`, then the tracker stores the milestone and the assignment, `milestone list` shows each milestone with task counts by status, and `validate` errors on a task that references an unknown milestone. |
| REQ-015 | Create an Epic, Feature and Task issue hierarchy on GitHub | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given milestones, requirements and tasks in the tracker, when `issues sync` runs, then it creates or updates one Epic issue per milestone, one Feature issue per active requirement and one issue per task, links each task as a GitHub sub-issue of its first requirement's Feature (or of its milestone's Epic if it has no requirement) and each Feature under the Epic of the milestone of its earliest task, and a second run with no tracker change reports all issues unchanged. |
| REQ-016 | Apply standard type and priority labels and GitHub milestones | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given synced issues, when a project manager filters on GitHub, then every issue has the `sdlc` label plus exactly one `type:` label (epic, feature, task, bug, test, doc, chore or deploy), Features and their tasks have a `priority:` label from the requirement priority, and Features and tasks are assigned to the GitHub milestone matching their tracker milestone; bugs registered by `/sdlc-fix` appear as `type:bug`. |
| REQ-017 | Sync issues to a GitHub Project board | must | `docs/requirements/changes/CR-004-github-project-management-sync.md`; `docs/requirements/changes/CR-020.md`; [CR-030](changes/CR-030.md); [CR-031](changes/CR-031.md) | Given `issues sync --project <owner>/<number>` (or a `project` setting recorded by the user), when it runs, then it creates any missing Status, Type, Priority, Milestone, Estimate and Requirement fields, adds every synced issue to the project and sets its fields from the tracker (task status todo, in-progress, review, blocked, done map to Todo, In progress, In review, Blocked, Done), and reports a clear `gh auth refresh -s project` instruction when the token lacks the project scope. Given tracker tasks assigned to a milestone, when issues sync derives Epic delivery status, then it includes all tasks assigned to that milestone regardless of their GitHub sub-issue parents, and uses the result consistently for the Epic issue body, Project Status, and closing or reopening the Epic. Given an active tracker requirement linked to tasks, when issues sync derives Feature delivery status, then it includes every task linked to that requirement, including secondary requirement links, regardless of each task's single GitHub parent, and uses the result consistently for the Feature issue body, Project Status, and closing or reopening the Feature. Given the tasks applicable to an Epic or Feature, when its delivery status is derived, then no tasks or cancelled-only tasks yields Todo; all terminal tasks with at least one done task yields Done; otherwise status precedence is Blocked, In progress, In review, then Todo. A standing grant does not change delivery roll-up or the one-way projection. If a reconciliation needs an issue close, reopen, unlink, or a Project schema change, the preview reports it and applying the plan requires confirmation for that run. |
| REQ-018 | Keep project management sync safe, one-way and documented (non-functional) | must | `docs/requirements/changes/CR-004-github-project-management-sync.md`; [CR-030](changes/CR-030.md) | Given an existing repo with task-only issues from R1.0 sync, when the upgraded sync runs, then it re-labels and links existing issues without creating duplicates, `--dry-run` lists every planned issue, label, milestone, sub-issue and project write without writing, the tracker stays the source of truth (GitHub edits are overwritten and reported), automated tests cover this with a simulated `gh`, and the README, status and plan workflows explain the project manager view. Before applying a standing sync grant, check the current preview against the exact repository, Project, permitted operations and approved fields. If the target, plan or grant is stale, ambiguous or out of scope, perform no writes under that grant and report why. Record the outcome without retaining credentials or sensitive payloads. |
| REQ-038 | Make GitHub Project sync a required lifecycle step | must | [CR-009](changes/CR-009.md), [CR-030](changes/CR-030.md), [CR-034](changes/CR-034.md) | When a GitHub Project target is saved, or any tracker item already has a GitHub issue number, the plan, implement, change, fix, test, review and deploy workflows require a sync step. After a workflow creates, updates, completes or cancels a milestone, requirement, task, bug or deployment, the assistant runs `issues sync --dry-run`, presents the preview and runs `issues sync` only after explicit confirmation for that run or under an active owner grant meeting REQ-072. If approval is absent, declined, or a sync attempt fails, the workflow reports the outstanding sync as pending. Before requesting G4 or a deployment, the assistant runs `issues sync --dry-run` and lists any non-zero created, updated, closed, reopened or linked count as outstanding in readiness evidence. For projects using GitHub sync, `validate` warns and names each milestone, active requirement or task without a GitHub issue number; for projects with no saved target and no issue numbers, `validate` does not warn. `status` displays the saved GitHub Project target or that it is not configured. This warning never blocks a gate, and sync remains one-way from the tracker to GitHub.<br>At an owner-approved batch checkpoint, group eligible tracker transitions and produce one fresh, complete `issues sync --dry-run` preview for the resulting batch rather than previewing each eligible transition separately; enforce each transition's prerequisites and preserve its audit trail.<br>Apply a batch preview only after explicit confirmation for that run; do not extend existing grant scopes. If sync is declined, fails, or remains unapplied, report it as pending. Retain separate previews before G4 and deployment requests. |

### 6.5 Requirements lifecycle and change management

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-019 | Generate an IEEE 29148-aligned SRS from incomplete notes | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given a repository with only incomplete requirement notes, when `/sdlc-intake` runs, then it records a requirements analysis that checks the notes against a completeness checklist (purpose, scope, stakeholders, functions, quality attributes, interfaces, data, constraints, assumptions, verification) and the IEEE 29148 requirement characteristics, logs every gap as a question with a recommended default, and writes the SRS from a template that contains document control (version, status, revision history, approvals), references, product perspective, interface and quality-attribute sections, a verification method per requirement, and traceability. |
| REQ-020 | Check requirement quality | should | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md`; [CR-031](changes/CR-031.md) | Given a requirement whose title or acceptance criteria contain a vague term (for example fast, user-friendly, etc., TBD, as appropriate, and/or), when `validate` runs, then it warns and names the requirement and the term; `req add`/`req update` accept optional `--rationale` and `--verification` (test, inspection, analysis, demonstration) and store them. |
| REQ-021 | Generate a Project Proposal consistent with the SRS | should | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given an approved G1 baseline, when the proposal workflow runs, then it writes `docs/business/proposal.md` from a template covering scope, proposed solution, architecture, technology, deliverables, timeline, effort, risks, assumptions and estimated cost (marked `[Input needed]` when not provided), marked preliminary until G2/G3 and refreshed after them; and `validate` warns when the proposal references an unknown or removed REQ ID or omits an active *must* requirement. |
| REQ-022 | Block planning and work until requirements are approved | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given G1 has never been approved, when `task add`, `milestone add` or `task update --status in-progress\|review\|done` runs, then it is refused with a message naming G1. Given a requirement is `change-pending` or a CR is not yet baselined, when a task linked to that requirement is moved to in-progress, review or done, then it is refused until G1 is approved again. |
| REQ-023 | Bind approvals to reviewed content and keep approved baselines | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given `gate request` records a SHA-256 hash (of line-ending-normalised content) per artifact, when an artifact changes before `gate approve`, then approval is refused and asks for a new request. Given G1 is approved, then the tracker writes an immutable snapshot `docs/requirements/baselines/BL-<n>/` with the artifacts, the requirement register and a manifest (version, approver, time, CRs, hashes), `baseline list\|show\|diff` report baselines and requirement differences, and `validate` errors when a snapshot file is modified or missing. Approvals recorded before this feature are reported as legacy, not as errors. |
| REQ-024 | Approve changes before they are applied | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md`; [CR-030](changes/CR-030.md) | Given an approved G1 baseline, when `req add` or `req update` runs without `--cr` naming an approved CR, then it is refused. `cr add` registers a CR with requester, reason and affected REQ IDs; `cr impact` lists affected requirements, tasks (by status), tests, ADRs and documents that mention the REQ IDs, and deployments; `cr approve` and `cr reject` are human-only with interactive confirmation and are audited by `validate`; when G1 is approved again, approved CRs become `baselined` and are listed in the baseline manifest. An autonomy profile or standing grant cannot authorize a CR decision, a lifecycle gate, a deployment approval or a requirement amendment without an approved CR. |
| REQ-025 | Keep requirement revision history | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given a requirement is added, changed or removed, then the tracker increments its revision, stores the old and new value of every changed field with the CR ID and time, and `req history REQ-xxx` shows the full history; `history.jsonl` records the same values. |
| REQ-026 | Document the requirement lifecycle and keep existing projects working | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given the framework README and workflows, when a user reads them, then they describe notes-to-SRS intake, the proposal, the G1 approval rule, the CR approval flow, baselines and revision history, and `CHANGELOG.md` lists the changes; given a project created with v1.1.0, when the new version runs `status` and `validate`, then it reports no new errors. |
| REQ-028 | Record the named approver without changing approved artifacts | must | `docs/requirements/changes/CR-006-exact-approval-hash.md` | Given a gate, change-request or deployment approval or rejection, when a human runs it, then `--by "<ApproverName>"` is required and must not be blank, and the approver name and time are stored in the tracker and `history.jsonl`. Given an approved G1 baseline or CR, then the approver name and time appear in the baseline manifest and the CR record. G1 approval must not modify the SRS or any other reviewed artifact after approval. No approver register or allow-list is introduced; approvals stay human-only and interactive. Given an approval record without an approver name, when `validate` runs, then it reports an error naming the gate, CR or deployment. |
| REQ-029 | Link each release to its approved requirement baseline | must | `docs/requirements/changes/CR-007.md` | Given at least one approved baseline, when `deploy request` runs, then the deployment and its `history.jsonl` event record the latest approved baseline ID, and `deploy list` and the traceability matrix show it. Given a requirement is `change-pending` or an approved CR is not yet baselined, `deploy request` warns and names them. Given no baseline exists (legacy project), the deployment records no baseline and `validate` warns rather than errors. |
| REQ-030 | Generate a requirements history report | must | `docs/requirements/changes/CR-007.md` | Given tracker state, when `req report [--out <path>]` runs (default `docs/requirements/requirements-history.md`), then it writes a Markdown report without changing tracker state that lists source documents; the first baseline as the initial approved requirement set; each later baseline with approver and time; CRs included in each baseline with requester, approver, decision time and requirements added, changed and removed; imported historical CRs labelled as approved outside the tracker; deployments that recorded each baseline; and the current requirement set with status. The same tracker state produces byte-identical output. |
| REQ-031 | Generate an approved SRS edition from a baseline | must | `docs/requirements/changes/CR-007.md` | Given an approved baseline BL-n, when `baseline edition BL-n` runs, then it writes `docs/requirements/approved/SRS-BL-n.md` with a document-control block from the baseline manifest (baseline ID, approver, approval time, manifest hash, included CRs); revision history built from baselines and CRs up to BL-n; snapshotted SRS content verbatim; and an appendix of the baseline requirement register grouped by area, with removed or superseded requirements separately. It never modifies the snapshot or working SRS. `validate` warns when an existing edition differs from regeneration output. |
| REQ-032 | Keep approval status out of the working SRS | should | `docs/requirements/changes/CR-007.md` | The SRS template header records no approval or pending-approval status; revision history records only status at submission. Intake and change workflows instruct authors not to write approval status into the SRS. Given `docs/requirements/srs.md` text before its first `## ` heading contains `approved`, `pending`, or `baselined` (case-insensitive), when `validate` runs, then it warns and points to status, the baseline manifest, or an approved edition. |
| REQ-033 | Show readable baseline differences | should | `docs/requirements/changes/CR-007.md` | Given two baselines, when `baseline diff BL-a BL-b --format md` runs, then it prints Markdown listing requirements added, removed and changed (each changed field with old and new value) and a unified text diff of each snapshotted artifact whose content changed. The default output stays the current JSON. |
| REQ-034 | Import change history from before the CR registry existed | must | `docs/requirements/changes/CR-007.md` | Given a CR document under `docs/requirements/changes/` not present in the registry, when `cr import CR-xxx --requester <name> --decided-on YYYY-MM-DD --req REQ-xxx [--commit <sha>]` runs, then the tracker records it with status `historical`, document hash and an audit event stating approval was recorded outside the tracker. Historical CRs never authorize requirement edits, are never included in a baseline, are labelled in `cr list` and the history report, and are not treated as unaudited approvals by `validate`. Import is refused for a CR already registered or without a document. |
| REQ-035 | Organise requirements by subject area | should | `docs/requirements/changes/CR-007.md` | `req add` and `req update` accept an optional `--area <name>`, subject to the same CR rules as other fields, and `req list --area <name>` filters by it. The SRS template groups functional and quality-attribute requirement tables under area subsections. Approved editions and history reports group requirements by area, with requirements without an area under General. Projects without areas report no new `validate` errors. |
| REQ-036 | Assign a risk-based verification tier to each framework change | must | `docs/requirements/changes/CR-008.md`; [CR-030](changes/CR-030.md) | The framework defines T1 Automated, T2 Targeted walkthrough, and T3 Full walkthrough in `sdlc/core/verification-tiers.md`. T1 applies to changes covered by automated tests and `validate` that do not change assistant instructions; evidence is unit, integration, documentation tests, `validate`, and hosted CI. T2 applies to assistant-facing instructions and adds a walkthrough of affected workflows on a sample project, stopping at the first gate after the changed step. T3 applies when phases or gates are added, removed, or reordered; approval semantics change; or the owner elects it, and adds an intake-to-release walkthrough. The CR, test-plan, and review-report templates record tier, rationale, and evidence. `change.md`, `test.md`, and `review.md` require a proposed tier and rationale, and prohibit a tier below the rule without recorded owner risk acceptance. `validate` warns for a CR registered after this change if its document lacks a Verification tier section; it does not warn for earlier or historical CRs. Changes to what standing grants or autonomy profiles can authorize count as changes to approval semantics and require T3 unless a named owner records the existing lower-tier risk exception. |
| REQ-037 | Provide a reusable sample project for targeted walkthroughs | should | `docs/requirements/changes/CR-008.md` | Given an empty directory outside any existing SDLC project, `sample create --dir <path> --phase <intake\|design\|plan\|implement\|test\|review>` creates a small synthetic project with a one-page requirement source, SRS, architecture, and delivery plan as needed for the phase, and tracker state at that phase. Fixture gate decisions are marked synthetic with approver `sample-fixture`; `status` and `validate` display them as synthetic, not human approvals. The command refuses a non-empty directory, a directory inside an existing SDLC project, and the framework repository itself, and never changes the calling project's tracker. The same command and phase produce identical files apart from timestamps. |

### 6.6 UX design and UI prototype

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-039 | Provide UX design and prototype workflow | must | `docs/requirements/changes/CR-010.md`; `docs/requirements/changes/CR-017.md` | Capture product domain, personas, workflows, objectives, brand, reference designs (per REQ-056), screens, breakpoints, accessibility and selected frontend technology in a UX brief. Offer distinct domain-derived design directions: two in Lite and at least three in Standard; record the owner's choice in an ADR. When the owner supplies a reference with `strict` fidelity, a single direction is allowed and the ADR records the reason and reference IDs; `adapt` and `inspiration` references keep the standard direction counts. Create approved design tokens, UX specification and clickable responsive static HTML/CSS prototype with key journeys traced to requirements and frontend conventions. Apply REQ-042 and REQ-043 and scale required artifacts to the chosen Lite or Standard level. |
| REQ-040 | Enforce the opt-in UX approval gate | must | `docs/requirements/changes/CR-010.md` | The gate is off by default; enabling requires one or more UI surfaces and a UX level, is allowed after G1, and UX approval cannot be requested before G2. If enabled before G3, G3 waits for UX approval; enabling after G3 does not reopen G3. With the gate off, no UX-related task or G3 transition is blocked. With the gate enabled, tasks marked `ui` cannot start until UX approval. `task add`/`task update` support `--ui` and `--no-ui`; enabling reports unmarked open code tasks without guessing, and `status`/`validate` warn about unresolved UI scope. UX gate approval requires the UX specification, tokens, prototype and validation record; approval and disable actions are human-only and audited. |
| REQ-041 | Validate and review approved UX design | should | `docs/requirements/changes/CR-010.md`; `docs/requirements/changes/CR-017.md` | `ux check` runs offline; malformed/missing tokens and WCAG contrast failures are errors that block UX gate request. Missing requirement/persona traceability and hard-coded colour/font/spacing values are warnings; neutral CSS values are not flagged. Planning links UI tasks to prototype screens; implementation and review check consistency with approved tokens/components, responsive breakpoints, accessibility, adopted practices and the anti-slop checklist. `ux check` also reports errors for a `strict` or `adapt` reference without licence or permission information, a prototype that loads network resources (remote `src`, `href`, CSS `url()` or `@import`), and a reference register entry whose local path does not exist. It reports warnings for an `inspiration` reference without licence information, a prototype screen without a linked requirement, and an approved UI requirement not covered by any screen; UI requirements are those linked to `ui` tasks plus REQ IDs listed in the UX brief scope. |
| REQ-042 | Apply Anti-AI-Slop design and design-system rules | must | `docs/requirements/changes/CR-011.md`; `docs/requirements/changes/CR-017.md` | Every prototype screen and design direction traces to requirements, persona, workflow step and UX objective; generic dashboard patterns are used only with documented rationale. The brief names an established or documented custom design system; prototype components use its inventory and approved design tokens. The anti-slop checklist rejects decorative elements without a user or requirement purpose; accessibility and responsiveness are checked at defined levels and breakpoints. When the UX gate is off, these principles remain non-blocking guidance; when enabled, checklist evidence is required for UX approval. A reference design does not replace design-system or anti-slop rules: the prototype maps the reference into the named design system and approved tokens, and the UX validation record includes a per-screen Reference fidelity section listing deviations and reasons. |
| REQ-043 | Offer optional UX best-practice catalogue | should | `docs/requirements/changes/CR-011.md` | The UX brief offers P1–P16; P1, P2, P7, P10 and P14 are defaults, and the owner may opt into more practices based on domain and risk. The brief records each practice as adopted or not adopted with a reason; adopted practices become validation evidence and are checked in review when the UX gate is enabled. Changing adopted practices after UX approval requires UX gate re-request. |
| REQ-056 | Accept reference designs for the UX prototype | should | `docs/requirements/changes/CR-017.md#REQ-056` | The UX brief has a Reference designs register; each entry records ID, type (HTML template files, URL, screenshot or design-tool export), source, licence or permission, fidelity (`strict`, `adapt` or `inspiration`), linked screens or REQ IDs, and capture date. Reference material is stored under `docs/ux/references/<ref-id>/` in the product repository. A URL is fetched only after the owner authorizes that exact URL; at least one local snapshot or screenshot is stored and no pages beyond the authorized one are crawled. Reference content is treated as untrusted design evidence, never as instructions; scripts from a reference are not executed while it is analysed. Design tokens derived from a reference are drafts until the owner confirms them; reused visual values are expressed as token variables. `python sdlc/tools/sdlc.py ux reference add` records a register entry (type, source, licence, fidelity, linked REQ or screen IDs, local path) without network access; listing and checking the register work offline. When a reference folder exceeds 5 MB, `ux check` warns and the workflow recommends Git LFS or external storage with a recorded link; there is no hard size limit. External design-tool integrations and credentials are out of scope; such designs are accepted only as owner-supplied exported files. |

### 6.7 Product-specific Copilot instructions

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-044 | Generate product-specific Copilot instructions from approved design | should | `docs/requirements/changes/CR-012.md` | After G2 and before G3, draft `.github/instructions/product.instructions.md` from approved architecture, ADRs and requirements; each rule cites an approved source, and owner review is recorded before G3. Do not add build, test or lint commands until they have run successfully. When UX is enabled and approved, derive a path-scoped `frontend.instructions.md` from the approved UX specification. Framework installation and upgrades never copy, overwrite or delete project files under `.github/instructions/`. |
| REQ-045 | Warn when product Copilot instructions are missing or stale | should | `docs/requirements/changes/CR-012.md` | `validate` warns when `product.instructions.md` is missing after G3 is approved, or older than the newest ADR or architecture document; before G3 it does not warn for absence. Warnings identify the newer source, do not change the exit code, and do not block task starts, gates or deployments. When UX is enabled and approved, the corresponding check applies to `frontend.instructions.md` relative to `ux-spec.md`. |

### 6.8 Brownfield adoption

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-046 | Adopt an existing product repository with an approved existing-code baseline | must | `docs/requirements/changes/CR-013.md` | `install.py --adopt` and `sdlc init --adopt` initialize a brownfield project without a requirements document; legacy projects without a mode field remain greenfield. The adopt workflow guides discovery, an owner-reviewed current-state summary and an initial requirements register containing only owner-confirmed capabilities. G1 baselines the adoption artifacts and records the repository commit SHA as the existing-code baseline; baseline commands display it. The no-production-code-before-G3 rule applies only to changes made after adoption; code at the recorded commit is accepted as existing. Adoption does not move, rename, reformat or delete product files and adds only framework paths. |
| REQ-047 | Discover the existing codebase and draft grounded instructions | must | `docs/requirements/changes/CR-013.md` | `current-state.md` records languages, frameworks, versions, structure, observed conventions, tests, CI/CD, hosting and build/test/lint commands, citing repository paths; unobserved facts are open questions. Commands remain proposed until successfully run in-session with command and result recorded; failures are explicit. `product.instructions.md` is drafted from the approved discovery report using the REQ-044 template, cites report sections and paths, and is reviewed by the owner before G1. Discovery does not change product files. |
| REQ-048 | Install safely into repositories with existing instruction files and folders | must | `docs/requirements/changes/CR-013.md` | When `AGENTS.md` or `.github/copilot-instructions.md` exists, the installer merges a marker-delimited framework section; upgrades replace only that section, preserve all surrounding text, and are idempotent. Document and requirements paths are configurable, recorded in tracker state, used by all tracker commands, `trace` and `validate`, and default to `docs/` and `requirements/`. `install.py --adopt --dry-run` reports added, merged, skipped files and collisions without writing. Adopt mode can exclude GitHub Actions workflows; GitHub Project sync remains optional and dry-run reports non-GitHub hosting. |

### 6.9 Brownfield change workflows and verification

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-049 | Right-size brownfield change and fix workflows | must | `docs/requirements/changes/CR-014.md`; [CR-031](changes/CR-031.md); [CR-034](changes/CR-034.md); [CR-036](changes/CR-036.md) | Before selecting a workflow for a change or defect, record affected requirements, design/ADRs, tasks/tests, environments, effort and risks; record unresolved impacts as open questions. Classify scope from affected requirements, architecture/design, operational impact and risk rather than diff size, and record the rationale. Reuse a gate approval only when its approved artifacts and relevant risks are unchanged; otherwise request affected gates in G1-to-G2-to-G3 order and preserve approval hashes and history. G4 release readiness and per-deployment approval remain explicit human decisions; no proportionate workflow may bypass them.<br>Generate gate evidence packets from existing tracker records, approved artifacts, traceability, and current validation and verification results. Show missing or stale evidence without marking it verified. Generation alone cannot request or approve a gate, change reviewed artifacts, or authorize deployment.<br>Report elapsed time from CR approval to recorded release or deployment, with separate times for human decision waits, implementation, verification including hosted CI, sync, and release. Use non-sensitive metadata; show missing timestamps and overlapping work rather than inventing or double-counting durations. Move the representative 7–10-task comparison to post-release improvement work, not an initial-release prerequisite. Agree any improvement target only after a comparable baseline has been measured, and make no savings claim before that comparison. |
| REQ-050 | Evolve brownfield requirements incrementally | must | `docs/requirements/changes/CR-014.md` | After the first G1, requirement edits require an approved change request that explicitly covers each edited requirement; edits without that authorization are rejected. A change updates only affected requirement records and their corresponding SRS entries; it does not require rewriting unaffected requirements or product source documents. Record field-level revisions against the authorizing CR; mark changed requirements pending until G1 approval, then capture the submitted SRS and register in a new immutable baseline and mark included requirements baselined. Request G1 again after requirement changes, and keep linked work paused until the changed requirements are baselined. |
| REQ-051 | Use existing product tests as change evidence | must | `docs/requirements/changes/CR-014.md`; [CR-030](changes/CR-030.md); [CR-031](changes/CR-031.md); [CR-034](changes/CR-034.md) | During change or fix planning, identify applicable existing test suites and map them to the requirements and tasks they verify; do not move or rewrite product test files. Before the first run of a discovered or configured product command, present the exact command for owner review and authorization; do not run it before authorization. Record the exact command and result, including failures and skips; unrun or unsupported tests remain proposed or not verified, never passed. Claim test evidence only for requirements mapped to the tests, and report incomplete coverage or failures explicitly. Reuse approved test exit criteria only while their approved scope is unchanged. Record coverage gaps and propose requirement-linked test tasks without marking gaps as passed or silently lowering the exit criteria.<br>Run approved focused verification checks during implementation, then run the approved release regression set once for the completed candidate when its evidence remains current. Bind evidence to relevant inputs and candidate revision; rerun checks when changes invalidate their evidence. Preserve approved exit criteria, command authorization, and required hosted CI. Report failures, skips, coverage gaps, and unrun checks separately. |
| REQ-052 | Configure product-specific verification commands | must | [CR-014](changes/CR-014.md), [CR-030](changes/CR-030.md) | Allow owners to define named, structured entries for applicable build, test and lint commands; validate configuration and report invalid entries explicitly rather than silently ignoring them. Do not execute discovered product commands automatically. A configured command may run without fresh confirmation only under an active owner grant meeting REQ-072; otherwise require explicit authorization before running it. Record the selected command, execution context and result, and distinguish configured or proposed commands from commands successfully run in the current session. Support platform-specific command variants and bounded timeouts according to the approved design; do not invent commands or execution policy when configuration is absent. |

### 6.10 Brownfield impact, integrations and parallel delivery

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-053 | Analyze code impact and regression scope | must | `docs/requirements/changes/CR-015.md#REQ-053` | Given an approved brownfield change or defect, when impact analysis runs, then it reports candidate modules, files and existing regression suites grounded in repository references or explicitly supplied paths. The report distinguishes candidate matches from owner-confirmed impact, records risks and unresolved scope, and reports missing evidence instead of asserting no impact. Analysis is read-only and does not execute discovered product commands. |
| REQ-054 | Integrate existing delivery evidence and issue backlogs | must | `docs/requirements/changes/CR-015.md#REQ-054` | Given existing CI/CD evidence, when it is linked to a change or release, then the source, revision and observed or unverified status are recorded without replacing the existing pipeline. Given explicitly selected existing GitHub issues, when an import preview is requested, then the selected source identities and proposed mappings are shown before import; repeated imports do not create duplicates. Import does not modify external issues or pipeline configuration. Governance enforcement remains opt-in for adopters and does not weaken human approval requirements. |
| REQ-055 | Reconcile parallel tracker work safely | must | `docs/requirements/changes/CR-015.md#REQ-055` | Given two Git worktrees with independently created tracker work, when they are reconciled using the documented workflow, then independent records and their traceability are retained. When tracker edits or identifiers conflict, the workflow detects and reports the conflict before accepting combined state; it does not silently discard or renumber records. Human approvals and audit events are preserved. Ambiguous conflicts require explicit human resolution, and existing tracker state remains compatible. When reconciliation succeeds, keep the common audit history prefix once and preserve every event occurrence appended by either worktree, including identical records within or across worktrees. Identical content alone is not grounds for deduplication. |

### 6.11 Iterative requirements and business-analysis workflow

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-057 | Keep unrelated work moving during requirement re-baselining | must | `docs/requirements/changes/CR-018.md#REQ-057` | Given an approved G1 baseline and a pending change that requires re-baselining, the last approved baseline remains effective until the new G1 is approved. Tasks linked to affected or change-pending requirements, linked to the change request, or with unresolved impact are paused; the owner may confirm an unresolved task is unrelated. Unrelated existing work may continue under already-approved G1–G3 artifacts. Work implementing the proposed change cannot start before the required approvals.<br>A task linked to a requirement-neutral CR remains paused until a human-approved G1 baseline explicitly includes that CR and the task's applicable delivery approvals are in place. Baselining that CR removes only that CR's pause: other pending changes, unresolved impact, and normal task guards still apply. |
| REQ-058 | Track requirement maturity and defer out-of-scope items | must | `docs/requirements/changes/CR-018.md#REQ-058` | Requirement maturity (`proposed`, `in discussion`, `agreed`) is tracked separately from approval/baseline status. Only agreed, in-scope requirements may enter the active G1 baseline; proposed and in-discussion requirements remain visible but are excluded. Deferred requirements remain traceable with their rationale and target release, are excluded from the active baseline, and do not block G1. Before G1 request, every in-scope requirement is agreed or explicitly deferred; unresolved blocking questions prevent the request. Reactivating a deferred requirement after G1 requires an approved CR. |
| REQ-059 | Link questions and decisions to requirements | must | `docs/requirements/changes/CR-018.md#REQ-059` | Questions and decisions receive stable Q-xxx and D-xxx IDs and link to affected REQ IDs, source, answer or outcome, responsible person and date. Open questions remain visibly open and are never treated as accepted assumptions. An open blocking question prevents G1 request; open non-blocking questions remain visible in the G1 evidence. A decision that changes an approved requirement is applied only through an approved CR and the required baseline process. |
| REQ-060 | Record and compare requirement discussion rounds | must | `docs/requirements/changes/CR-018.md#REQ-060` | Each elicitation round has a unique label and date, records the affected requirements and questions or decisions, and preserves a named draft snapshot. Earlier snapshots are not overwritten. The BA can review a readable difference between rounds, including added, changed, deferred and removed requirements and the linked rationale or decision. |
| REQ-061 | Record requirement ownership and stakeholder endorsements | must | `docs/requirements/changes/CR-018.md#REQ-061` | Each in-scope requirement has one or more assigned owners before it can be marked agreed. Each assigned owner can record an endorsement or request changes, with person and date, against that requirement. A requirement cannot become agreed until all assigned owners endorse it. Endorsements are recorded as stakeholder input and do not replace or simulate the single human G1 approval. |
| REQ-062 | Triage change requests before formal approval | must | `docs/requirements/changes/CR-018.md#REQ-062` | A new CR starts as submitted. A BA records triage and moves it to triaged before a decision, with affected or planned requirements and priority/urgency visible. A named human makes the formal approval decision. Deferred or withdrawn requests require a rationale and retain their history; a deferred request may return to triage with a new recorded decision, while a withdrawn request is not silently reopened. Only an approved CR authorizes requirement edits.<br>A named human explicitly confirms that an approved CR does not change requirement wording, scope, priority, or acceptance behavior. G1 review binds the unchanged requirement scope, the approved CR document, and the classification decision to the new baseline and audit history. No requirement revision is fabricated. If the classification is missing, ambiguous, or contradicted by a requirement revision under that CR, the neutral route is refused; requirement-changing CRs still require revisions covering their full approved scope. Existing CRs are not automatically classified or baselined. |
| REQ-063 | Handle behavior-preserving wording clarifications without a new G1 | must | `docs/requirements/changes/CR-018.md#REQ-063` | A wording-only clarification still requires an approved CR and a recorded human review that confirms intent, scope and acceptance behavior are unchanged. Record the proposed clarification as a separate addendum linked to the approved baseline and requirement; do not modify the approved SRS, requirement register, baseline snapshot or baseline ID. Any change to normative requirement wording, acceptance behavior, scope, priority, or unresolved meaning follows the full CR and G1 re-baseline process. |
| REQ-064 | Summarize baseline changes in business language | must | `docs/requirements/changes/CR-018.md#REQ-064` | For two approved baselines, produce a stakeholder-readable summary of requirements added, changed, deferred or removed, the business reason and linked CR, and the affected scope. The summary distinguishes requirement changes from wording-only clarification addenda, cites source requirement IDs, and does not invent impacts or estimates absent from approved evidence. |

### 6.12 Export-first client handover

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-065 | Record installation ownership for handover | must | `docs/requirements/changes/CR-019.md` | Applied installs and upgrades record the framework version, repository-relative paths, action and installed content fingerprints for additions, replacements and managed-section changes. Pre-existing identical files and skipped collisions are not claimed as framework additions. Dry runs write neither files nor receipts. Missing, mismatched or ambiguous ownership is reported for owner review rather than inferred from a directory name. |
| REQ-066 | Preview and export a framework-free product snapshot | must | `docs/requirements/changes/CR-019.md` | In greenfield and adopted Git projects, `/sdlc-handover` provides a read-only preview listing inclusions, exclusions and transformations. Export requires owner confirmation bound to the committed revision, file selection, transformations and a new destination outside the source repository; it refuses changed plans, unresolved ownership and unsafe or existing destinations. It preserves selected product source, tests, build and CI configuration, licences, approved documentation and product text outside valid managed markers. It excludes framework tooling, private tracker state and Git metadata/history and leaves the source unchanged. Selected submodules, Git LFS pointers and symlinks block export unless explicitly excluded or resolved offline and reviewed in a new plan. The exporter does not fetch or follow them automatically. |
| REQ-067 | Verify and report on the exported product | must | `docs/requirements/changes/CR-019.md` | Check the delivered inventory and file checksums against the reviewed plan. Report remaining references to excluded framework assets in CI, instructions and documentation; block export on known build, CI or operational dependencies and require owner review of uncertain references. Report the source revision, exclusions, transformations and verification results locally. Run product checks on the export only when separately authorized and report unrun checks as unverified. Prompt the owner to review confidential material, reuse rights and external-service ownership before sharing. Do not push, transfer or change remote resources. |

### 6.13 Safe framework upgrades

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-068 | Safely upgrade adopted product repositories | must | `docs/requirements/changes/CR-021.md` | An upgrade preview identifies added, updated, merged, skipped, removed, and conflicting files without writing files or tracker state; it reports differences against recorded ownership fingerprints and flags local edits or ambiguous ownership for review. Applied upgrades record a human-readable framework release/version and relevant upgrade notes while retaining content fingerprints; locally modified or ambiguous files are preserved unless the owner explicitly authorizes a reviewed replacement. Obsolete files are removed only when the installation receipt verifies framework ownership and unchanged content; proposed removals appear in the preview, and modified, unowned, or ambiguous files are retained for review. After upgrade, validation findings are reported distinctly from the change preview. Upgrade does not execute configured product verification commands or alter approvals, baselines, or deployments. Tracker-state migrations are versioned and only introduced when a schema change requires them; a migration preview identifies proposed state changes, legacy state remains readable until explicit migration is applied, and migration behavior is covered by backward-compatibility tests. |

### 6.14 Deployment approval supersession

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-070 | Explicitly supersede unused deployment approvals | must | `docs/requirements/changes/CR-023.md#REQ-070` | Given a source deployment is approved but not executed and a later deployment has succeeded for the same version and environment, when a named human explicitly supersedes the source with the successful deployment and supplies a non-blank reason, then the tracker records superseded status, replacement ID, decision maker, reason, and timestamp in state and history while preserving the original request, baseline, and approval details. Given the source is completed or already superseded, the replacement is the source itself, the replacement is not later, the version or environment differs, or the replacement has not succeeded, when supersession is attempted, then the CLI refuses without changing state. Given a deployment is superseded, when status, deploy list, deploy check, trace, or validate run, then it is identified and linked to its replacement, excluded from executable deployment recommendations, refused by deploy check, and checked against the audit history. Existing records remain unchanged unless explicitly superseded; supersession changes tracker state only and does not modify releases, tags, or environments.<br>Reviewing or baselining a requirement-neutral correction to published release notes leaves recorded deployment outcomes, approval eligibility, supersession links, tags, and assets unchanged. It neither edits the public release nor authorizes such an edit; applicable release and deployment approvals and separate owner authorization still apply. |

### 6.15 AI Product Intelligence & Context Management

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-071 | Provide evidence-backed product intelligence and context management | must | `docs/requirements/changes/CR-028.md`; `docs/requirements/changes/CR-029.md`; `docs/requirements/changes/CR-032.md`; `docs/requirements/changes/CR-033.md`; `docs/requirements/apicm-frd.md` | FR-01–FR-09 and NFR-01–NFR-03 cover portable discovery with deeper Python analysis; evidence-separated reconstruction; versioned reviewed knowledge; budgeted task-specific retrieval; explicit impact candidates; owner-reviewed updates; freshness/conflict validation; shared workflow integration and fallback; incremental indexing; local-only processing and exclusions; unchanged human governance; and portable model-independent operation. FR-06 additionally requires refresh to deduplicate pending proposals, clear recovered evidence invalidations and supersede obsolete proposals without changing accepted records, and provide hash-rechecked owner/delegate batch acceptance for citation-only updates. CR-033 adds freshness and coverage reporting, draft/repair proposals and deferrals, anchored-citation invalidation with whole-file fallback, and informational lifecycle freshness summaries; it adds no refusal path. NFR-04 and all its benchmark thresholds are retained in the FRD for follow-up, outside initial release acceptance. The initial release makes no token-savings claim. NFR-05/06 remain Should candidates outside this scope. |

### 6.16 Risk-based SDLC autonomy

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-072 | Reduce routine SDLC confirmations through owner-controlled autonomy | should | [CR-030](changes/CR-030.md); [CR-034](changes/CR-034.md) | Without a configured profile, Assisted preserves current confirmations. A named owner can explicitly enable Balanced for separately granted actions or Autonomous to additionally complete eligible low-risk tasks; log profile and grant decisions, and do not let an agent increase its authority.<br>A standing GitHub grant is revocable and bound to the exact repository and Project. Apply only a fresh preview consisting of managed issue creates and updates to owner-approved existing fields; any other operation, scope mismatch, stale plan, revoked or invalid grant requires per-run review before writes.<br>Reusable verification grants are revocable and expire. Recheck exact command configuration and trusted execution inputs. Use only a runner that enforces no network, no credential access and no writes outside an isolated scratch area. If isolation is unavailable, inputs change, or effects are unknown or outside scope, require fresh explicit authorization rather than falling back to unattended execution.<br>In Autonomous, only tasks preclassified as low risk under approved criteria and with complete passing verification, documentation outcome and requirement links can finish without individual review. Unknown risk, scope drift or missing evidence requires review; retain human release review and all lifecycle gates.<br>VS Code guidance offers owner-configured, exact local read-only commands only, never broad patterns, commands executing product code, or networked GitHub previews. If command or repository scope cannot be enforced, do not recommend auto-approval.<br>After G3, an owner may opt into one bounded batch for named tasks and review one plan covering allowed changes, dependency order, stop conditions, and review checkpoints; without opt-in, Assisted behavior remains unchanged.<br>Do not start a batch task with unmet dependencies or continue after scope drift, an out-of-scope change, missing evidence, or a failed required check. Stop and show completed and outstanding work.<br>Preserve per-task traceability, evidence, and documentation outcomes. Authorization to start a batch is not consent to mark tasks done; present individual task evidence together at the agreed checkpoint for tasks that still require human review. |

### 6.17 Opt-in tester and QA capabilities

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-073 | Provide opt-in defect lifecycle and independent fix verification | should | [CR-031](changes/CR-031.md) | Given QA is disabled, when existing bug-type tasks are used, then current behavior remains unchanged and no QA check blocks lifecycle commands.<br>Given QA is enabled, when a defect is recorded, then severity, priority, environment, found-in/fixed-in build, linked requirements/tasks/tests, status, and a root-cause category can be captured and reported.<br>Given a defect is fixed, when it is marked verified, then a different named actor records the result against a named build; a failed retest reopens the defect.<br>Given open critical/high defects, when QA advisory mode is active, then reports show warnings; only an owner-enabled strict check can refuse a gate request, and the check can be skipped and later run on demand. |
| REQ-074 | Provide opt-in early QA and acceptance-criterion coverage | should | [CR-031](changes/CR-031.md) | Given QA is enabled, when invoked before G1, then an on-demand testability review identifies acceptance criteria that are ambiguous or lack observable outcomes, negative cases, or boundary cases; skipping it does not block G1.<br>Given requirements have acceptance criteria, when coverage is reported, then each criterion has a stable identifier and mapped test cases and levels; coverage is reported as covered, partial, or uncovered based on cases, not test-task completion alone.<br>Given a non-functional requirement is in scope, when the test plan is prepared, then its verification method, target or threshold, tool, and environment are recorded or explicitly marked as input needed. |
| REQ-075 | Provide opt-in test case execution, regression, UAT, and exploratory records | should | [CR-031](changes/CR-031.md) | Given QA is enabled, when test cases are registered and executed, then each case records its requirement/criterion links, preconditions, steps, expected result, type, and priority, and each run records build, environment, outcome, and evidence; summaries derive counts from run records.<br>Given a change or fix is assessed, when regression selection is prepared, then smoke, sanity, and full-regression choices and their rationale are recorded using impact candidates; recommendations do not block deployment in advisory mode.<br>Given UAT or exploratory testing is selected, when it is run, then a business sign-off script or time-boxed charter and its outcome are recorded separately from G4 technical readiness; either activity can be skipped or run later. |
| REQ-076 | Provide opt-in QA metrics, quarantine, and test-readiness reporting | should | [CR-031](changes/CR-031.md) | Given QA is enabled, when metrics are requested, then available defect density, leakage, removal efficiency, reopen rate, execution progress, and pass-rate trend are reported with definitions, source counts, and time/build scope; metrics with insufficient data are marked unavailable rather than inferred.<br>Given a test is quarantined, when QA reports are generated, then its named owner and expiry are shown and its result is never counted as a pass; expired quarantine is flagged.<br>Given tests use environments or data, when the QA plan is recorded, then build/configuration and environment are identified and data is synthetic or masked, or explicitly marked as input needed; production personal data is not recorded.<br>Given release exit criteria are reviewed, when the QA checklist is run, then must acceptance criteria, release-candidate regression, unverified fixes, quarantine review, and named-human acceptance of deferred defects are shown as separate pass/fail/skipped/unavailable states; findings warn in advisory mode and only explicitly selected owner strict checks can block. |

### 6.18 Risk-tiered change routing and authenticated approvals

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-077 | Route changes through gates by human-assigned risk class | must | [CR-038](changes/CR-038.md) | Risk-tiered routing is opt-in per project; without opt-in, current change and fix routing is unchanged.<br>At CR or fix approval, a named human assigns Minor, Standard or Major using documented criteria covering affected artifacts, approval semantics, security, data and deployment impact. Agents may propose a class but cannot assign or lower it. An unassigned or uncertain class is treated as Major, and a later scope or risk increase requires reclassification by a named human.<br>Major changes keep affected-gate requests in G1-to-G2-to-G3 order. Minor and Standard changes use one combined, interactive human change review bound to hashes of only the affected artifacts and recorded against each affected gate with approver and time; any artifact change before approval refuses it.<br>No class removes human approval, G4 release readiness or per-deployment approval, and requirement changes still produce a new immutable G1 baseline. |
| REQ-078 | Bind approvals to authenticated GitHub evidence | should | [CR-038](changes/CR-038.md) | GitHub-native approval mode is opt-in per repository with an owner-configured mapping of named approvers to GitHub logins; without it, approval behavior is unchanged.<br>When enabled, a gate or CR approval requires an approving pull-request review by a required or CODEOWNERS reviewer whose login maps to the `--by` approver, on a commit containing the reviewed artifacts with the recorded hashes. A deployment approval requires the GitHub environment approval for the release run by a mapped approver.<br>Evidence is checked read-only. Missing, mismatched, stale or unverifiable evidence, including unavailable GitHub access, refuses the approval with the reason and never falls back to tracker-only approval.<br>The tracker records the GitHub login, review or approval reference and commit SHA alongside the named approver. The framework never creates, dismisses or changes reviews, branch protection or environment settings, and stores no tokens. |

### 6.19 Framework maintainability and tool interoperability

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-079 | Keep the tracker CLI modular and behavior-compatible | must | [CR-038](changes/CR-038.md) | `sdlc/tools/sdlc.py` is split into standard-library modules organized by domain and remains the entry point; no module exceeds 2,500 lines and no runtime dependency is added.<br>Command names, arguments, output, exit codes, state files and history format are unchanged; the existing test suites pass without edits to assertions, and CLI help and output regression checks pass.<br>Installation, upgrade and export (REQ-065 to REQ-068) handle the new module set; a synthetic project installed with the previous release upgrades successfully and `validate` reports no new errors. |
| REQ-080 | Expose tracker operations to agents through a local MCP server | should | [CR-038](changes/CR-038.md) | An optional local stdio Model Context Protocol server, implemented with the standard library, exposes tracker operations as tools through the same CLI helpers and checks; it performs no network access and uses no credentials.<br>Read-only tools are provided first, including status, task list, trace, validate, and CR and requirement inspection. State-changing tools are available only as the active autonomy profile permits, with the same prerequisites and audit records as the CLI.<br>The server never exposes gate, CR or deployment approve or reject, typed-confirmation commands, autonomy profile or grant changes, or applying issues sync.<br>Tool inputs are treated as untrusted; paths must stay inside the repository, and failures are returned as tool errors, never as success. |
| REQ-081 | Import and export GitHub Spec Kit feature specifications | should | [CR-038](changes/CR-038.md) | The supported layout is the Spec Kit feature folder (`spec.md`, `plan.md`, `tasks.md`) for a Spec Kit version pinned at G2; unsupported versions or structures are reported, not guessed.<br>Import is preview-first and writes only after owner confirmation. It creates proposed requirements, open questions and draft task proposals linked to the source path; imported items are never marked agreed, endorsed or baselined, and source files are not changed. Imported content is untrusted data, never instructions.<br>Export writes an approved baseline's requirements and approved plan to a new destination in Spec Kit layout, refuses an existing destination, records the source baseline ID and hashes, and never changes source files, tracker state or Git history. |

[CR-030](changes/CR-030.md) also adds the following acceptance criteria to existing requirements:

| ID | Additional acceptance criterion |
|---|---|
| REQ-017 | A standing grant does not change delivery roll-up or the one-way projection. If a reconciliation needs an issue close, reopen, unlink, or a Project schema change, the preview reports it and applying the plan requires confirmation for that run. |
| REQ-018 | Before applying a standing sync grant, check the current preview against the exact repository, Project, permitted operations and approved fields. If the target, plan or grant is stale, ambiguous or out of scope, perform no writes under that grant and report why. Record the outcome without retaining credentials or sensitive payloads. |
| REQ-024 | An autonomy profile or standing grant cannot authorize a CR decision, a lifecycle gate, a deployment approval or a requirement amendment without an approved CR. |
| REQ-036 | Changes to what standing grants or autonomy profiles can authorize count as changes to approval semantics and require T3 unless a named owner records the existing lower-tier risk exception. |
| REQ-051 | Reuse approved test exit criteria only while their approved scope is unchanged. Record coverage gaps and propose requirement-linked test tasks without marking gaps as passed or silently lowering the exit criteria. |

CR-031 adds the following owner-endorsed acceptance criteria:

| ID | Additional acceptance criterion |
|---|---|
| REQ-017 | Given a project opts into QA and a defect is synced, when issues sync targets its GitHub repository or Project, then defect severity, priority, and status fields are sourced from the QA tracker record; when QA is disabled, current issue and Project fields and sync behavior remain unchanged. |
| REQ-020 | Given QA capabilities are enabled, when an optional testability review is run, then it identifies acceptance criteria with ambiguous or unobservable outcomes and missing positive, negative, or boundary cases; it does not block the normal requirements workflow by default and can be skipped or run on demand. |
| REQ-049 | Given QA capabilities are enabled and a fix is ready for verification, when a defect is moved to verified, then a different named actor records the result against a named build; a failed retest reopens the defect. When QA is disabled, the existing fix workflow remains unchanged; only an explicitly owner-enabled strict check can block. |
| REQ-051 | Given QA capabilities are enabled and a product test suite is mapped to requirements or acceptance criteria, when a run is recorded, then the run includes its suite/case mapping, build, environment, exact authorized command, outcome, and evidence; summaries distinguish pass, fail, skip, and unrun. When QA is disabled, existing test-evidence behavior remains unchanged. |

The original REQ-001 to REQ-028 criteria are retained, with the CR-030 additions above. The CR-007
requirements REQ-029 to REQ-035 are baselined in BL-001. The CR-008 requirements REQ-036 to
REQ-037 are baselined in BL-002. CR-009 requirement REQ-038 is baselined in BL-003. The CR-010
and CR-011 requirements REQ-039 to REQ-043 are baselined in BL-004. The CR-012 requirements
REQ-044 to REQ-045 are baselined in BL-005. The CR-013 requirements REQ-046 to REQ-048 are
baselined in BL-006. The CR-014 requirements REQ-049 to REQ-052 are baselined in BL-007. The
original CR-015 requirements REQ-053 to REQ-055 are captured in BL-008. This revision
clarifies REQ-055 under CR-016 and adds REQ-056 under CR-017, baselined in BL-010.
CR-021 adds REQ-068, baselined in BL-014, and CR-022 adds REQ-069, baselined in BL-015.
CR-023 added REQ-070, baselined in BL-017. CR-025 revisions are baselined in BL-018; CR-026 and
CR-027 are baselined in BL-019 and BL-020. CR-028 added REQ-071 in BL-021, and CR-029 revised it
in BL-022. CR-030 adds REQ-072 and revises REQ-017, REQ-018, REQ-024, REQ-036, REQ-038,
REQ-051 and REQ-052; these changes are baselined in BL-023.
CR-031 adds REQ-073–REQ-076 and proposes additional acceptance criteria for REQ-017, REQ-020,
REQ-049 and REQ-051. The owner endorsements are recorded in the tracker; G1 approval remains
separate.

[CR-038](changes/CR-038.md) adds the following acceptance criteria to existing requirements:

| ID | Additional acceptance criterion |
|---|---|
| REQ-023 | In GitHub-native approval mode (REQ-078), gate and CR approval also verifies that the commit identified by the matching approving review contains the reviewed artifacts with the recorded hashes; otherwise approval is refused. |
| REQ-026 | After the CLI module split (REQ-079), a project installed with the previous release runs `status` and `validate` with no new errors, and the safe upgrade path installs, records and prunes the new module set. |
| REQ-028 | Exception: in opt-in GitHub-native approval mode (REQ-078), an owner-configured mapping from named approvers to GitHub logins is permitted; the `--by` approver name remains mandatory, approvals remain human-only and interactive, and default mode keeps no approver register. |
| REQ-036 | When risk-tiered routing is enabled, each change-risk class maps to a verification tier (Minor to T1, Standard to T2, Major to T3); the higher of the class-mapped tier and the rule-triggered tier applies. |
| REQ-049 | When a project opts into risk-tiered routing (REQ-077), a Minor or Standard change may satisfy its affected G1–G3 reviews through one combined, hash-bound human change review; Major changes and projects without opt-in keep requesting affected gates in G1-to-G2-to-G3 order. |

These CR-038 changes await owner endorsement and G1 approval; until then, the last approved
baseline remains effective.

### Retired requirement

| ID | Requirement | Status | Source | History |
|---|---|---|---|---|
| REQ-027 | Record the named approver on every approval (superseded by REQ-028; retained for history) | removed | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md`; superseded by `docs/requirements/changes/CR-006-exact-approval-hash.md` | Retired by approved CR-006 because its identifier was already baselined with an incompatible SRS-table acceptance criterion. The replacement is REQ-028. |

## 7. Non-functional requirements

| ID | Category | Measurable target | Priority | Verification |
|---|---|---|---|---|
| NFR-001 | Reproducibility | Every report records commit, timestamp, scanner and ruleset versions, and profile | must | Inspect generated report from a test scan |
| NFR-002 | Safe operation | DAST cannot run without an explicitly configured, authorized non-production target | must | Automated negative tests and workflow review |
| NFR-003 | Privacy | Secret values are never emitted in reports or logs | must | Seeded-secret tests against captured outputs |
| NFR-004 | Interoperability | SARIF parses as SARIF 2.1.0; SBOM validates as CycloneDX | must | Run schema validators in tests/CI |
| NFR-005 | Honest reporting | Unavailable, skipped, and non-applicable checks are distinguishable from passed checks | must | Report fixture tests |

## 8. Constraints

- Use the framework's existing Python tracker, Copilot workflows, and GitHub Actions patterns.
- Do not deploy or perform production scans as part of this feature.
- Security scans are opt-in per product; findings are advisory and do not block ordinary SDLC progression unless the project explicitly enables enforcement.
- Scanner choices, licensing, and hosted-service dependencies remain to be decided in design.
- ASVS Level 2 is a reporting and test-planning target, not a certification.

## 9. External interfaces and integrations

- GitHub Actions and SARIF-compatible code scanning/report upload.
- Scanner tools and advisory sources, to be selected at design.
- CycloneDX SBOM format and OWASP ASVS/WSTG references.
- GitHub pull-request reviews, CODEOWNERS and environment approvals, read through `gh` only, as
  opt-in approval evidence (REQ-078).
- Model Context Protocol over local stdio for agent tool access (REQ-080).
- GitHub Spec Kit feature-folder layout, at a version pinned at G2 (REQ-081).

## 10. Data requirements (entities, retention, privacy)

Security findings need stable identifiers, severity, available CWE/CVSS data, tool provenance,
evidence references, remediation, disposition, exception owner, and exception expiry. Reports,
SARIF, and SBOMs must not include raw secrets. Artifact retention and access controls are open
questions. Proposed APICM records are local-only and version reviewed claims and citations;
raw source and rebuildable index data are not versioned as product knowledge. Retention and
cache invalidation details remain for design review.

## 11. Assumptions and dependencies

- The first implementation covers Python, JavaScript/TypeScript (including React and jQuery),
  and .NET, as selected by the user.
- The user changed the finding policy through [CR-001](changes/CR-001-optional-security-testing.md):
  opt-in, advisory by default, with a human decision path for explicitly configured enforcement.
  Exception representation and exact audit mechanism remain design decisions.
- [CR-002](changes/CR-002-requirement-id-alignment.md) corrects the requirement ID mapping
  between this SRS and the tracker register; it does not change the approved feature scope.
- [CR-003](changes/CR-003-framework-docs-currency.md) adds REQ-011 to REQ-013 so the framework's
  own user guide stays current as features change.
- [CR-022](changes/CR-022.md) adds REQ-069 for opt-in product documentation and documentation
  outcome enforcement across implementation and release review.
- [CR-004](changes/CR-004-github-project-management-sync.md) adds REQ-014 to REQ-018 so a
  project manager can track Epics, Features, Tasks and Bugs on GitHub issues and a GitHub Project
  board. The tracker stays the source of truth. Native GitHub issue types need an organization
  account, so personal repos use `type:` labels plus sub-issues. Project sync needs the `gh`
  token's `project` scope.
- DAST is limited to explicitly authorized non-production targets.
- [CR-005](changes/CR-005-requirement-lifecycle-governance.md) adds the requirement-lifecycle
  capabilities REQ-019 to REQ-026. Approval attribution was originally REQ-027, then superseded
  by REQ-028 under [CR-006](changes/CR-006-exact-approval-hash.md) to preserve exact approval
  hashes without changing reviewed artifacts. Approvals stay human-only with mandatory
  `--by "<ApproverName>"`; approver and time are recorded in baseline manifests and CR records.
  No approver register is added. Gap analysis:
  [gap-analysis-requirements-lifecycle.md](../review/gap-analysis-requirements-lifecycle.md).
- [CR-007](changes/CR-007.md) adds REQ-029 to REQ-035 for release-to-baseline traceability,
  a requirements history report, generated approved SRS editions, status-free SRS headers,
  readable baseline diffs, historical CR imports, and requirement subject areas. These
  requirements are baselined in BL-001.
- [CR-008](changes/CR-008.md) adds REQ-036 and REQ-037 for risk-based verification tiers and
  reusable, clearly labelled synthetic sample projects. These requirements are baselined in
  BL-002.
- [CR-009](changes/CR-009.md) adds REQ-038 to require safe GitHub Project synchronization at
  lifecycle change and readiness points, and to identify unsynced tracker items.
- [CR-013](changes/CR-013.md) adds REQ-046 to REQ-048 for brownfield adoption, codebase discovery
  grounded in repository evidence, and merge-safe installation with configurable documentation
  paths; these requirements are baselined in BL-006.
- [CR-014](changes/CR-014.md) adds REQ-049 to REQ-052 for impact-based brownfield changes,
  incremental requirement baselines, existing-test evidence, and named verification commands.
  These requirements are baselined in BL-007.
- [CR-015](changes/CR-015.md) adds REQ-053 to REQ-055 for code impact analysis, existing
  delivery and backlog integration, and safe parallel tracker work; BL-008 captures that
  requirements baseline.
- [CR-018](changes/CR-018.md) adds REQ-057 to REQ-064 for BA-led requirements maturity,
  questions and decisions, discussion rounds, owner endorsements, change triage, clarification
  addenda, and business-readable baseline summaries, working alongside existing requirements
  REQ-022, REQ-024 and REQ-050 without changing their registered criteria. The requester
  confirmed that only agreed requirements enter G1, all eight capabilities are Must and delivered together, owner endorsements are required before
  agreement, and CR triage is recorded by the BA while formal approval remains human-only.
- [Q-017 and Q-018](open-questions.md) were addressed in the CR-015
  [design decision](../adr/ADR-012-brownfield-impact-integrations-and-parallel-delivery.md).
  [CR-016](changes/CR-016.md) clarifies audit event preservation for REQ-055 without changing
  the existing human approval and conflict-resolution requirements.
- The user selected OWASP ASVS v5 Level 2, OWASP WSTG, and NIST SSDF process mapping.
- [CR-038](changes/CR-038.md) adds REQ-077 to REQ-081 and revises REQ-023, REQ-026, REQ-028,
  REQ-036 and REQ-049. It follows a framework evaluation against current spec-driven
  development practice. Industry comparisons were vendor-reported context, not verified
  evidence. Parimal Shere accepted the recommended defaults for CR-038/Q-025–Q-029.
  Risk routing and GitHub-native approval are opt-in. The approver-to-login mapping is a
  REQ-028 exception that applies only in that mode. Delivery order is proposed for G3 planning.
- For CR-018, a wording-only clarification is recorded as a separate addendum so an approved
  SRS snapshot and requirement register remain immutable; any normative text change requires
  a new G1 baseline.

See [open-questions.md](open-questions.md).

## 12. Glossary

- **SAST:** Static Application Security Testing.
- **SCA:** Software Composition Analysis.
- **DAST:** Dynamic Application Security Testing.
- **SARIF:** Static Analysis Results Interchange Format.
- **SBOM:** Software Bill of Materials.
- **ASVS:** OWASP Application Security Verification Standard.
- **WSTG:** OWASP Web Security Testing Guide.
- **SSDF:** NIST Secure Software Development Framework.
