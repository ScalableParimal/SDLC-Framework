# Software Requirements Specification — Agentic SDLC Framework

Version: 0.7 · Status: Draft (CR-006 G1 re-baseline pending) · Source: `requirements/security-testing.md`

## 1. Purpose and business goals

Add a reusable, interactive security-testing capability to help development teams find,
triage, and report software security risks throughout the SDLC. The capability must provide
useful automation without implying that automated scans prove software is secure.

## 2. Scope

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

### Out of scope

- Unapproved scans of third-party or production systems.
- A claim of security certification or proof that an application has no vulnerabilities.
- GitHub Issues sync improvements, which are deferred until after this security capability.

## 3. Stakeholders and users / personas

| Persona | Description | Key needs |
|---|---|---|
| Developer | Builds and changes the project | Actionable findings, remediation guidance, useful local checks |
| Security reviewer | Reviews risk and exceptions | Traceable findings, ASVS coverage, evidence, and limitations |
| Project owner | Approves delivery decisions | Clear CI policy, security report, and release risk summary |

## 4. Functional requirements

| ID | Requirement | Priority | Source | Acceptance criteria |
|---|---|---|---|---|
| REQ-001 | Provide an interactive security workflow | must | `requirements/security-testing.md#Context` | Given an initialized project, when the security workflow runs, then it guides the user through applicable checks, results, triage, and report generation without claiming unverified results. |
| REQ-002 | Run applicable SAST, SCA, secret, IaC, and container checks | must | `requirements/security-testing.md#Confirmed scope` | Given a Python, JavaScript/TypeScript, or .NET project, when the configured checks run, then applicable checks execute and the report identifies checks that were not run or are not applicable. |
| REQ-003 | Support initial project stacks | must | `requirements/security-testing.md#Confirmed scope` | Given a Python, JavaScript/TypeScript (including React or jQuery), or .NET project, when the security profile detects its stack, then it selects the corresponding supported scanner profile and reports any coverage gap. |
| REQ-004 | Limit DAST to authorized non-production targets | must | `requirements/security-testing.md#Confirmed scope` | Given DAST is enabled, when the target is not explicitly configured and authorized as non-production, then no network scan runs; when authorization is present, then only that target is scanned. |
| REQ-005 | Produce security reports and SBOM | must | `requirements/security-testing.md#Confirmed scope` | Given applicable scans complete, when report generation succeeds, then SARIF and a human-readable Markdown report are produced, and a CycloneDX SBOM is produced when dependency inventory is available. |
| REQ-006 | Report standards coverage and provenance | must | `requirements/security-testing.md#Initial acceptance expectations` | Given findings and an ASVS profile, when the report is generated, then it records commit, scan time, scope, tool/ruleset versions, counts, severity, available CWE/CVSS references, remediation guidance, and evidence-based ASVS/WSTG coverage statuses without a certification claim. |
| REQ-010 | Make security testing opt-in and advisory by default | must | `docs/requirements/changes/CR-001-optional-security-testing.md` | Given a project with security testing not enabled, when its normal SDLC workflow runs, then security scans are not run. Given an enabled scan with findings or scanner failure, when the normal SDLC progresses, then findings do not block progression by default and failures are marked incomplete, never passed. Given a project that explicitly enables enforcement and a check would block, when a human records a risk decision with owner, rationale, mitigation, and expiry, then the workflow records the decision and allows the human-authorized continuation. |
| REQ-008 | Protect sensitive security data | must | `requirements/security-testing.md#Initial acceptance expectations` | Given a secret finding or sensitive scan evidence, when logs, SARIF, SBOM, or Markdown reports are generated, then secret values are redacted and the report does not disclose credentials. |
| REQ-009 | Describe coverage boundaries and avoid false assurance | must | `requirements/security-testing.md#Initial acceptance expectations` | Given any scan result, when users read the report or workflow summary, then skipped checks, limitations, and the need for human review are explicit; no clean result is presented as proof of security. |
| REQ-011 | Keep the framework user guide complete | must | `docs/requirements/changes/CR-003-framework-docs-currency.md` | Given the framework README, when a user reads it, then the workflow command table lists every `/sdlc-*` command including `/sdlc-security`, a section explains optional security scanning and links to `security/README.md`, and the README links to `CHANGELOG.md`. |
| REQ-012 | Detect user-guide drift automatically | must | `docs/requirements/changes/CR-003-framework-docs-currency.md` | Given a prompt file `.github/prompts/<name>.prompt.md`, when the framework test suite runs locally or in the SDLC governance CI workflow, then the suite fails and names the command if `/<name>` has no row in the README command table, and passes when every prompt has a row. |
| REQ-013 | Include docs in the definition of done | must | `docs/requirements/changes/CR-003-framework-docs-currency.md` | Given a task that adds or changes a user-facing feature, when the implement workflow reaches review or done, then it requires the README and `CHANGELOG.md` to be updated (or records why no update is needed), and the review workflow checks this before recommending release. |
| REQ-014 | Track delivery milestones in the tracker | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given a delivery plan, when the AI runs `milestone add --id M6 --title <t> [--due <date>]` and `task add\|update --milestone M6`, then the tracker stores the milestone and the assignment, `milestone list` shows each milestone with task counts by status, and `validate` errors on a task that references an unknown milestone. |
| REQ-015 | Create an Epic, Feature and Task issue hierarchy on GitHub | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given milestones, requirements and tasks in the tracker, when `issues sync` runs, then it creates or updates one Epic issue per milestone, one Feature issue per active requirement and one issue per task, links each task as a GitHub sub-issue of its first requirement's Feature (or of its milestone's Epic if it has no requirement) and each Feature under the Epic of the milestone of its earliest task, and a second run with no tracker change reports all issues unchanged. |
| REQ-016 | Apply standard type and priority labels and GitHub milestones | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given synced issues, when a project manager filters on GitHub, then every issue has the `sdlc` label plus exactly one `type:` label (epic, feature, task, bug, test, doc, chore or deploy), Features and their tasks have a `priority:` label from the requirement priority, and Features and tasks are assigned to the GitHub milestone matching their tracker milestone; bugs registered by `/sdlc-fix` appear as `type:bug`. |
| REQ-017 | Sync issues to a GitHub Project board | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given `issues sync --project <owner>/<number>` (or a `project` setting recorded by the user), when it runs, then it creates any missing Status, Type, Priority, Milestone, Estimate and Requirement fields, adds every synced issue to the project and sets its fields from the tracker (task status todo, in-progress, review, blocked, done map to Todo, In progress, In review, Blocked, Done), and reports a clear `gh auth refresh -s project` instruction when the token lacks the project scope. |
| REQ-018 | Keep project management sync safe, one-way and documented (non-functional) | must | `docs/requirements/changes/CR-004-github-project-management-sync.md` | Given an existing repo with task-only issues from R1.0 sync, when the upgraded sync runs, then it re-labels and links existing issues without creating duplicates, `--dry-run` lists every planned issue, label, milestone, sub-issue and project write without writing, the tracker stays the source of truth (GitHub edits are overwritten and reported), automated tests cover this with a simulated `gh`, and the README, status and plan workflows explain the project manager view. |
| REQ-019 | Generate an IEEE 29148-aligned SRS from incomplete notes | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given a repository with only incomplete requirement notes, when `/sdlc-intake` runs, then it records a requirements analysis that checks the notes against a completeness checklist (purpose, scope, stakeholders, functions, quality attributes, interfaces, data, constraints, assumptions, verification) and the IEEE 29148 requirement characteristics, logs every gap as a question with a recommended default, and writes the SRS from a template that contains document control (version, status, revision history, approvals), references, product perspective, interface and quality-attribute sections, a verification method per requirement, and traceability. |
| REQ-020 | Check requirement quality | should | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given a requirement whose title or acceptance criteria contain a vague term (for example fast, user-friendly, etc., TBD, as appropriate, and/or), when `validate` runs, then it warns and names the requirement and the term; `req add`/`req update` accept optional `--rationale` and `--verification` (test, inspection, analysis, demonstration) and store them. |
| REQ-021 | Generate a Project Proposal consistent with the SRS | should | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given an approved G1 baseline, when the proposal workflow runs, then it writes `docs/business/proposal.md` from a template covering scope, proposed solution, architecture, technology, deliverables, timeline, effort, risks, assumptions and estimated cost (marked `[Input needed]` when not provided), marked preliminary until G2/G3 and refreshed after them; and `validate` warns when the proposal references an unknown or removed REQ ID or omits an active *must* requirement. |
| REQ-022 | Block planning and work until requirements are approved | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given G1 has never been approved, when `task add`, `milestone add` or `task update --status in-progress\|review\|done` runs, then it is refused with a message naming G1. Given a requirement is `change-pending` or a CR is not yet baselined, when a task linked to that requirement is moved to in-progress, review or done, then it is refused until G1 is approved again. |
| REQ-023 | Bind approvals to reviewed content and keep approved baselines | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given `gate request` records a SHA-256 hash (of line-ending-normalised content) per artifact, when an artifact changes before `gate approve`, then approval is refused and asks for a new request. Given G1 is approved, then the tracker writes an immutable snapshot `docs/requirements/baselines/BL-<n>/` with the artifacts, the requirement register and a manifest (version, approver, time, CRs, hashes), `baseline list\|show\|diff` report baselines and requirement differences, and `validate` errors when a snapshot file is modified or missing. Approvals recorded before this feature are reported as legacy, not as errors. |
| REQ-024 | Approve changes before they are applied | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given an approved G1 baseline, when `req add` or `req update` runs without `--cr` naming an approved CR, then it is refused. `cr add` registers a CR with requester, reason and affected REQ IDs; `cr impact` lists affected requirements, tasks (by status), tests, ADRs and documents that mention the REQ IDs, and deployments; `cr approve` and `cr reject` are human-only with interactive confirmation and are audited by `validate`; when G1 is approved again, approved CRs become `baselined` and are listed in the baseline manifest. |
| REQ-025 | Keep requirement revision history | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given a requirement is added, changed or removed, then the tracker increments its revision, stores the old and new value of every changed field with the CR ID and time, and `req history REQ-xxx` shows the full history; `history.jsonl` records the same values. |
| REQ-026 | Document the requirement lifecycle and keep existing projects working | must | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md` | Given the framework README and workflows, when a user reads them, then they describe notes-to-SRS intake, the proposal, the G1 approval rule, the CR approval flow, baselines and revision history, and `CHANGELOG.md` lists the changes; given a project created with v1.1.0, when the new version runs `status` and `validate`, then it reports no new errors. |
| REQ-027 | Record the named approver on every approval (superseded by REQ-028; retained for history) | removed | `docs/requirements/changes/CR-005-requirement-lifecycle-governance.md`; superseded by `docs/requirements/changes/CR-006-exact-approval-hash.md` | Retired by approved CR-006 because its identifier was already baselined with an incompatible SRS-table acceptance criterion. The replacement is REQ-028. |
| REQ-028 | Record the named approver without changing approved artifacts | must | `docs/requirements/changes/CR-006-exact-approval-hash.md` | Given a gate, change-request or deployment approval or rejection, when a human runs it, then `--by "<ApproverName>"` is required and must not be blank, and the approver name and time are stored in the tracker and `history.jsonl`. Given an approved G1 baseline or CR, then the approver name and time appear in the baseline manifest and the CR record. G1 approval must not modify the SRS or any other reviewed artifact after approval. No approver register or allow-list is introduced; approvals stay human-only and interactive. Given an approval record without an approver name, when `validate` runs, then it reports an error naming the gate, CR or deployment. |

## 5. Non-functional requirements

| ID | Category | Measurable target | Priority | Verification |
|---|---|---|---|---|
| NFR-001 | Reproducibility | Every report records commit, timestamp, scanner and ruleset versions, and profile | must | Inspect generated report from a test scan |
| NFR-002 | Safe operation | DAST cannot run without an explicitly configured, authorized non-production target | must | Automated negative tests and workflow review |
| NFR-003 | Privacy | Secret values are never emitted in reports or logs | must | Seeded-secret tests against captured outputs |
| NFR-004 | Interoperability | SARIF parses as SARIF 2.1.0; SBOM validates as CycloneDX | must | Run schema validators in tests/CI |
| NFR-005 | Honest reporting | Unavailable, skipped, and non-applicable checks are distinguishable from passed checks | must | Report fixture tests |

## 6. Constraints

- Use the framework's existing Python tracker, Copilot workflows, and GitHub Actions patterns.
- Do not deploy or perform production scans as part of this feature.
- Security scans are opt-in per product; findings are advisory and do not block ordinary SDLC progression unless the project explicitly enables enforcement.
- Scanner choices, licensing, and hosted-service dependencies remain to be decided in design.
- ASVS Level 2 is a reporting and test-planning target, not a certification.

## 7. External interfaces and integrations

- GitHub Actions and SARIF-compatible code scanning/report upload.
- Scanner tools and advisory sources, to be selected at design.
- CycloneDX SBOM format and OWASP ASVS/WSTG references.

## 8. Data requirements (entities, retention, privacy)

Security findings need stable identifiers, severity, available CWE/CVSS data, tool provenance,
evidence references, remediation, disposition, exception owner, and exception expiry. Reports,
SARIF, and SBOMs must not include raw secrets. Artifact retention and access controls are open
questions.

## 9. Assumptions and dependencies

- The first implementation covers Python, JavaScript/TypeScript (including React and jQuery),
  and .NET, as selected by the user.
- The user changed the finding policy through [CR-001](changes/CR-001-optional-security-testing.md):
  opt-in, advisory by default, with a human decision path for explicitly configured enforcement.
  Exception representation and exact audit mechanism remain design decisions.
- [CR-002](changes/CR-002-requirement-id-alignment.md) corrects the requirement ID mapping
  between this SRS and the tracker register; it does not change the approved feature scope.
- [CR-003](changes/CR-003-framework-docs-currency.md) adds REQ-011 to REQ-013 so the framework's
  own user guide stays current as features change.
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
- The user selected OWASP ASVS v5 Level 2, OWASP WSTG, and NIST SSDF process mapping.

See [open-questions.md](open-questions.md).

## 10. Glossary

- **SAST:** Static Application Security Testing.
- **SCA:** Software Composition Analysis.
- **DAST:** Dynamic Application Security Testing.
- **SARIF:** Static Analysis Results Interchange Format.
- **SBOM:** Software Bill of Materials.
- **ASVS:** OWASP Application Security Verification Standard.
- **WSTG:** OWASP Web Security Testing Guide.
- **SSDF:** NIST Secure Software Development Framework.
