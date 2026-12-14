# Requirements history - Agentic SDLC Framework

## Source documents

- `requirements/security-testing.md`

## Approved baselines

### BL-001 - Initial approved requirement set

- Approved by: ScalableParimal
- Approved at: 2026-12-05T04:01:07+00:00

#### Initial approved requirement set

#### General

| ID | Status | Priority | Type | Title | Acceptance criteria |
|---|---|---|---|---|---|
| REQ-001 | Included | must | functional | Provide guided security testing workflow | Given an initialized project When the security workflow runs Then it guides a user through applicable security checks, triage, and report generation while separating proposed from verified results. |
| REQ-002 | Included | must | functional | Run applicable security scanners | Given a supported project When security checks run Then applicable SAST, SCA, secret, IaC, and container checks execute and skipped or inapplicable checks are reported. |
| REQ-003 | Included | must | functional | Support initial project stacks | Given a Python, JavaScript/TypeScript including React or jQuery, or .NET project When the workflow detects its stack Then it selects the corresponding supported profile. |
| REQ-004 | Included | must | functional | Limit DAST to authorized non-production targets | Given DAST is enabled When a target is not explicitly configured and authorized as non-production Then no network scan runs; when authorization and target are present Then only that target is scanned. |
| REQ-005 | Included | must | functional | Produce security reports and SBOM | Given applicable scans complete When report generation succeeds Then SARIF and Markdown reports are produced and a CycloneDX SBOM is produced when dependency inventory is available. |
| REQ-006 | Included | must | functional | Report standards coverage and provenance | Given a scan report When it is generated Then it includes scan scope, commit, timestamp, tool and ruleset versions, result counts, available CWE/CVSS references, remediation, and ASVS v5 Level 2 coverage status. |
| REQ-007 | Removed | must | functional | Enforce security CI policy | Given a scanner fails or a new confirmed High/Critical finding is detected When CI runs Then the security job fails; pre-existing findings require an unexpired reviewed exception. |
| REQ-008 | Included | must | functional | Protect security data | Given a scanner detects a secret When logs and report artifacts are generated Then the secret value is redacted and absent from outputs. |
| REQ-009 | Included | must | functional | Report scan limitations honestly | Given any check is skipped, unavailable, or not automatable When the report is generated Then it is marked not run/not tested/not applicable rather than passed, and the report states scans do not certify security. |
| REQ-010 | Included | must | functional | Make security testing opt-in and advisory by default | Given security testing is disabled, normal SDLC runs do not invoke security scans; when enabled, findings are advisory and do not block normal progression; scanner failures are marked incomplete, never passed; if a project explicitly enables enforcement and a check would block, a human can record an auditable risk decision with owner, rationale, mitigation, and expiry to continue. |
| REQ-011 | Included | must | functional | Keep the framework user guide complete | README command table lists every /sdlc-* command including /sdlc-security&lt;br&gt;README has an optional security scanning section linking security/README.md&lt;br&gt;README links to CHANGELOG.md |
| REQ-012 | Included | must | functional | Detect user-guide drift automatically | Test suite fails and names the command when a .github/prompts/&lt;name&gt;.prompt.md has no /&lt;name&gt; row in the README command table&lt;br&gt;The check runs in the SDLC governance CI workflow and passes when every prompt has a row |
| REQ-013 | Included | must | functional | Include docs in the definition of done | Implement workflow requires README and CHANGELOG updates (or a recorded reason) for tasks that add or change user-facing features before review or done&lt;br&gt;Review workflow checks README and CHANGELOG currency before recommending release |
| REQ-014 | Included | must | functional | Track delivery milestones in the tracker | Given a delivery plan, when the AI runs 'milestone add --id M6 --title &lt;t&gt; [--due &lt;date&gt;]' and 'task add\|update --milestone M6', then the tracker stores the milestone and the assignment, 'milestone list' shows each milestone with task counts by status, and 'validate' errors on a task that references an unknown milestone. |
| REQ-015 | Included | must | functional | Create an Epic, Feature and Task issue hierarchy on GitHub | Given milestones, requirements and tasks in the tracker, when 'issues sync' runs, then it creates or updates one Epic issue per milestone, one Feature issue per active requirement and one issue per task, links each task as a GitHub sub-issue of its first requirement's Feature (or of its milestone's Epic if it has no requirement) and each Feature under the Epic of the milestone of its earliest task, and a second run with no tracker change reports all issues unchanged. |
| REQ-016 | Included | must | functional | Apply standard type and priority labels and GitHub milestones | Given synced issues, when a project manager filters on GitHub, then every issue has the 'sdlc' label plus exactly one 'type:' label (epic, feature, task, bug, test, doc, chore or deploy), Features and their tasks have a 'priority:' label from the requirement priority, and Features and tasks are assigned to the GitHub milestone matching their tracker milestone; bugs registered by /sdlc-fix appear as 'type:bug'. |
| REQ-017 | Included | must | functional | Sync issues to a GitHub Project board | Given 'issues sync --project &lt;owner&gt;/&lt;number&gt;' (or a 'project' setting recorded by the user), when it runs, then it creates any missing Status, Type, Priority, Milestone, Estimate and Requirement fields, adds every synced issue to the project and sets its fields from the tracker (task status todo, in-progress, review, blocked, done map to Todo, In progress, In review, Blocked, Done), and reports a clear 'gh auth refresh -s project' instruction when the token lacks the project scope. |
| REQ-018 | Included | must | non-functional | Keep project management sync safe, one-way and documented | Given an existing repo with task-only issues from R1.0 sync, when the upgraded sync runs, then it re-labels and links existing issues without creating duplicates, '--dry-run' lists every planned issue, label, milestone, sub-issue and project write without writing, the tracker stays the source of truth (GitHub edits are overwritten and reported), automated tests cover this with a simulated gh, and the README, status and plan workflows explain the project manager view. |
| REQ-019 | Included | must | functional | Generate an IEEE 29148-aligned SRS from incomplete notes | Given only incomplete notes, when /sdlc-intake runs, then it records a requirements analysis against a completeness checklist and IEEE 29148 characteristics, logs each gap as a question with a recommended default, and writes the SRS from a template with document control, references, product perspective, interfaces, quality attributes, verification method per requirement and traceability. |
| REQ-020 | Included | should | functional | Check requirement quality | Given a requirement whose title or acceptance contains a vague term, when validate runs, then it warns naming the requirement and term; req add/update accept optional --rationale and --verification (test, inspection, analysis, demonstration) and store them. |
| REQ-021 | Included | should | functional | Generate a Project Proposal consistent with the SRS | Given an approved G1 baseline, when the proposal workflow runs, then docs/business/proposal.md covers scope, solution, architecture, technology, deliverables, timeline, effort, risks, assumptions and cost ([Input needed] when unknown), is marked preliminary until G2/G3, and validate warns on unknown/removed REQ IDs or omitted active must requirements. |
| REQ-022 | Included | must | functional | Block planning and work until requirements are approved | Given G1 was never approved, when task add, milestone add or task update to in-progress/review/done runs, then it is refused naming G1; given a linked requirement is change-pending, task start/review/done is refused until G1 is approved again. |
| REQ-023 | Included | must | functional | Bind approvals to reviewed content and keep approved baselines | Given gate request records normalised SHA-256 per artifact, when an artifact changes before gate approve, then approval is refused; on G1 approval an immutable snapshot docs/requirements/baselines/BL-n/ with artifacts, register and manifest is written; baseline list/show/diff work; validate errors on modified or missing snapshot files; pre-existing approvals are reported as legacy. |
| REQ-024 | Included | must | functional | Approve changes before they are applied | Given an approved baseline, when req add/update runs without --cr naming an approved CR, then it is refused; cr add registers requester, reason and REQ IDs; cr impact lists affected requirements, tasks, tests, ADRs, documents and deployments; cr approve/reject are human-only and audited by validate; on G1 re-approval approved CRs become baselined and appear in the manifest. |
| REQ-025 | Included | must | functional | Keep requirement revision history | Given a requirement is added, changed or removed, then its revision increments, old and new values of every changed field are stored with CR ID and time, req history REQ-xxx shows them, and history.jsonl records the same values. |
| REQ-026 | Included | must | non-functional | Document the requirement lifecycle and keep existing projects working | Given the README and workflows, then they describe notes-to-SRS intake, proposal, G1 approval rule, CR approval flow, baselines and revision history, and CHANGELOG lists the changes; given a v1.1.0 project, when status and validate run on the new version, then no new errors are reported. |
| REQ-027 | Removed | must | functional | Record the named approver on every approval | Given a gate, change-request or deployment approval, when a human approves or rejects it, then --by &lt;ApproverName&gt; is required and must be non-blank, and the approver name and time are stored in the tracker and history.jsonl.&lt;br&gt;Given an approved G1 baseline or CR, then the approver name and time appear in the baseline manifest, the SRS document-control approvals table and the CR record; no approver register or allow-list is introduced and approvals stay human-only and interactive.&lt;br&gt;Given an approval record without an approver name, when validate runs, then it reports an error naming the gate, CR or deployment. |
| REQ-028 | Included | must | functional | Record the named approver without changing approved artifacts | Given a gate, change-request or deployment approval or rejection, --by &lt;ApproverName&gt; is required and non-blank, and the approver name and time are stored in the tracker and history.jsonl.&lt;br&gt;Given an approved G1 baseline or CR, the approver name and time appear in the baseline manifest and CR record; approval does not modify the SRS or any other reviewed artifact.&lt;br&gt;No approver register or allow-list is introduced; approvals remain human-only and interactive. validate errors when an approval record has no approver name. |
| REQ-029 | Included | must | functional | Link each release to its approved requirement baseline | Given at least one approved baseline, when deploy request runs, then the deployment and its history.jsonl event record the latest approved baseline ID, and deploy list and the traceability matrix show it. Given a requirement is change-pending or an approved CR is not yet baselined, deploy request warns and names them. Given no baseline exists (legacy project), the deployment records no baseline and validate warns rather than errors. |
| REQ-030 | Included | must | functional | Generate a requirements history report | Given tracker state, when req report [--out &lt;path&gt;] runs (default docs/requirements/requirements-history.md), then it writes a Markdown report without changing tracker state that lists source documents; the first baseline as the initial approved requirement set; each later baseline with approver and time; CRs included in each baseline with requester, approver, decision time and requirements added, changed and removed; imported historical CRs labelled as approved outside the tracker; deployments that recorded each baseline; and the current requirement set with status. The same tracker state produces byte-identical output. |
| REQ-031 | Included | must | functional | Generate an approved SRS edition from a baseline | Given an approved baseline BL-n, when baseline edition BL-n runs, then it writes docs/requirements/approved/SRS-BL-n.md with a document-control block from the baseline manifest (baseline ID, approver, approval time, manifest hash, included CRs); revision history built from baselines and CRs up to BL-n; snapshotted SRS content verbatim; and an appendix of the baseline requirement register grouped by area, with removed or superseded requirements separately. It never modifies the snapshot or working SRS. validate warns when an existing edition differs from regeneration output. |
| REQ-032 | Included | should | functional | Keep approval status out of the working SRS | The SRS template header records no approval or pending-approval status; revision history records only status at submission. Intake and change workflows instruct authors not to write approval status into the SRS. Given docs/requirements/srs.md text before its first ## heading contains approved, pending, or baselined (case-insensitive), when validate runs, then it warns and points to status, the baseline manifest, or an approved edition. |
| REQ-033 | Included | should | functional | Show readable baseline differences | Given two baselines, when baseline diff BL-a BL-b --format md runs, then it prints Markdown listing requirements added, removed and changed (each changed field with old and new value) and a unified text diff of each snapshotted artifact whose content changed. The default output stays the current JSON. |
| REQ-034 | Included | must | functional | Import change history from before the CR registry existed | Given a CR document under docs/requirements/changes/ not present in the registry, when cr import CR-xxx --requester &lt;name&gt; --decided-on YYYY-MM-DD --req REQ-xxx [--commit &lt;sha&gt;] runs, then the tracker records it with status historical, document hash and an audit event stating approval was recorded outside the tracker. Historical CRs never authorize requirement edits, are never included in a baseline, are labelled in cr list and the history report, and are not treated as unaudited approvals by validate. Import is refused for a CR already registered or without a document. |
| REQ-035 | Included | should | functional | Organise requirements by subject area | req add and req update accept an optional --area &lt;name&gt;, subject to the same CR rules as other fields, and req list --area &lt;name&gt; filters by it. The SRS template groups functional and quality-attribute requirement tables under area subsections. Approved editions and history reports group requirements by area, with requirements without an area under General. Projects without areas report no new validate errors. |

#### CR-007: Requirement history, release baselines and approved SRS editions

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-05T03:51:58+00:00
- Requirements added: `REQ-029` Link each release to its approved requirement baseline, `REQ-030` Generate a requirements history report, `REQ-031` Generate an approved SRS edition from a baseline, `REQ-032` Keep approval status out of the working SRS, `REQ-033` Show readable baseline differences, `REQ-034` Import change history from before the CR registry existed, `REQ-035` Organise requirements by subject area
- Requirements changed: none
- Requirements removed: none

#### Deployments

_No deployments recorded this baseline._

### BL-002 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-07T08:13:17+00:00

#### CR-008: Risk-based verification tiers for framework changes

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-07T08:08:18+00:00
- Requirements added: `REQ-036` Assign a risk-based verification tier to each framework change, `REQ-037` Provide a reusable sample project for targeted walkthroughs
- Requirements changed: none
- Requirements removed: none

#### Deployments

- D-003: succeeded - 1.3.0 to github-release

### BL-003 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-07T11:43:27+00:00

#### CR-009: Make GitHub Project sync a required lifecycle step

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-07T10:40:28+00:00
- Requirements added: `REQ-038` Make GitHub Project sync a required lifecycle step
- Requirements changed: none
- Requirements removed: none

#### Deployments

- D-004: succeeded - 1.4.0 to github-release

### BL-004 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-08T07:49:04+00:00

#### CR-010: Opt-in UX design and UI prototype gate

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-08T07:16:41+00:00
- Requirements added: `REQ-039` Provide UX design and prototype workflow, `REQ-040` Enforce the opt-in UX approval gate, `REQ-041` Validate and review approved UX design
- Requirements changed: none
- Requirements removed: none

#### CR-011: Anti-AI-Slop design rules and UX best-practice catalogue (companion to CR-010)

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-08T07:16:53+00:00
- Requirements added: `REQ-042` Apply Anti-AI-Slop design and design-system rules, `REQ-043` Offer optional UX best-practice catalogue
- Requirements changed: none
- Requirements removed: none

#### Deployments

- D-005: succeeded - 1.5.0 to github-release

### BL-005 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-08T14:34:44+00:00

#### CR-012: Product-specific Copilot instructions grounded in approved design

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-08T14:15:34+00:00
- Requirements added: `REQ-044` Generate product-specific Copilot instructions from approved design, `REQ-045` Warn when product Copilot instructions are missing or stale
- Requirements changed: none
- Requirements removed: none

#### Deployments

- D-006: succeeded - 1.6.0 to github-release

### BL-006 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-09T11:14:14+00:00

#### CR-013: Brownfield adoption on existing product repositories (Phase 1)

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-09T10:52:10+00:00
- Requirements added: `REQ-046` Adopt an existing product repository with an approved existing-code baseline, `REQ-047` Discover the existing codebase and draft grounded instructions, `REQ-048` Install safely into repositories with existing instruction files and folders
- Requirements changed: none
- Requirements removed: none

#### Deployments

- D-007: succeeded - 1.7.0 to github-release

### BL-007 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-10T09:26:29+00:00

#### CR-014: Brownfield Phase 2: change-sized workflows and verification

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-10T09:07:52+00:00
- Requirements added: `REQ-049` Right-size brownfield change and fix workflows, `REQ-050` Evolve brownfield requirements incrementally, `REQ-051` Use existing product tests as change evidence, `REQ-052` Configure product-specific verification commands
- Requirements changed: none
- Requirements removed: none

#### Deployments

- D-008: succeeded - 1.8.0 to github-release

### BL-008 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-10T16:02:56+00:00

#### CR-015: Brownfield impact, integrations and parallel delivery

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-10T14:45:32+00:00
- Requirements added: `REQ-053` Analyze code impact and regression scope, `REQ-054` Integrate existing delivery evidence and issue backlogs, `REQ-055` Reconcile parallel tracker work safely
- Requirements changed: none
- Requirements removed: none

#### Deployments

_No deployments recorded this baseline._

### BL-009 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-11T12:34:38+00:00

#### CR-016: Preserve reconciliation audit events and align CR-015 evidence

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-11T12:28:40+00:00
- Requirements added: none
- Requirements changed: `REQ-055` Reconcile parallel tracker work safely
- Requirements removed: none

#### Deployments

- D-009: succeeded - 1.9.0 to github-release

### BL-010 - Approved requirement changes

- Approved by: ScalableParimal
- Approved at: 2026-12-13T13:18:32+00:00

#### CR-017: Reference design intake for UX prototypes

- Requested by: ScalableParimal
- Approved by: ScalableParimal
- Decision time: 2026-12-13T13:08:23+00:00
- Requirements added: `REQ-056` Accept reference designs for the UX prototype
- Requirements changed: `REQ-039` Provide UX design and prototype workflow, `REQ-041` Validate and review approved UX design, `REQ-042` Apply Anti-AI-Slop design and design-system rules
- Requirements removed: none

#### Deployments

- D-010: succeeded - 1.10.0 to github-release

## Historical change requests

### CR-001: CR-001: Make security testing opt-in and non-blocking by default

**Approved outside the tracker; not a tracker-approved baseline change.**

- Requested by: User
- External decision date: 2026-12-03
- Requirements: `REQ-007`, `REQ-010`

### CR-002: CR-002: Align SRS requirement IDs with the approved tracker register

**Approved outside the tracker; not a tracker-approved baseline change.**

- Requested by: Product owner
- External decision date: 2026-12-03
- Requirements: `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`

### CR-003: CR-003: Keep the framework user guide current

**Approved outside the tracker; not a tracker-approved baseline change.**

- Requested by: User
- External decision date: 2026-12-03
- Requirements: `REQ-011`, `REQ-012`, `REQ-013`

### CR-004: CR-004: GitHub project management sync (Epic → Feature → Task)

**Approved outside the tracker; not a tracker-approved baseline change.**

- Requested by: User
- External decision date: 2026-12-04
- Requirements: `REQ-014`, `REQ-015`, `REQ-016`, `REQ-017`, `REQ-018`

### CR-005: CR-005: Requirement lifecycle governance (notes → SRS → proposal → approval → change control)

**Approved outside the tracker; not a tracker-approved baseline change.**

- Requested by: ScalableParimal
- External decision date: 2026-12-04
- Requirements: `REQ-019`, `REQ-020`, `REQ-021`, `REQ-022`, `REQ-023`, `REQ-024`, `REQ-025`, `REQ-026`, `REQ-027`

### CR-006: CR-006: Preserve exact approval hashes without editing the approved SRS

**Approved outside the tracker; not a tracker-approved baseline change.**

- Requested by: ScalableParimal
- External decision date: 2026-12-04
- Requirements: `REQ-027`, `REQ-028`

## Deployments without a recorded baseline

- D-001: succeeded - 1.1.0 to github-release
- D-002: succeeded - 1.2.0 to github-release

## Current requirement set

#### Brownfield lifecycle

| ID | Status | Priority | Type | Title | Acceptance criteria |
|---|---|---|---|---|---|
| REQ-049 | baselined | must | functional | Right-size brownfield change and fix workflows | Before selecting a workflow for a change or defect, record affected requirements, design/ADRs, tasks/tests, environments, effort, and risks; record unresolved impacts as open questions.&lt;br&gt;Classify scope from affected requirements, architecture/design, operational impact, and risk rather than diff size, and record the rationale.&lt;br&gt;Reuse a gate approval only when its approved artifacts and relevant risks are unchanged; otherwise request affected gates in G1-to-G2-to-G3 order and preserve approval hashes and history.&lt;br&gt;G4 release readiness and per-deployment approval remain explicit human decisions; no proportionate workflow may bypass them. |
| REQ-050 | baselined | must | functional | Evolve brownfield requirements incrementally | After the first G1, requirement edits require an approved change request that explicitly covers each edited requirement; edits without that authorization are rejected.&lt;br&gt;A change updates only affected requirement records and their corresponding SRS entries; it does not require rewriting unaffected requirements or product source documents.&lt;br&gt;Record field-level revisions against the authorizing CR; mark changed requirements pending until G1 approval, then capture the submitted SRS and register in a new immutable baseline and mark included requirements baselined.&lt;br&gt;Request G1 again after requirement changes, and keep linked work paused until the changed requirements are baselined. |
| REQ-051 | baselined | must | functional | Use existing product tests as change evidence | During change or fix planning, identify applicable existing test suites and map them to the requirements and tasks they verify; do not move or rewrite product test files.&lt;br&gt;Before the first run of a discovered or configured product command, present the exact command for owner review and authorization; do not run it before authorization.&lt;br&gt;Record the exact command and result, including failures and skips; unrun or unsupported tests remain proposed or not verified, never passed.&lt;br&gt;Claim test evidence only for requirements mapped to the tests, and report incomplete coverage or failures explicitly. |
| REQ-052 | baselined | must | functional | Configure product-specific verification commands | Allow owners to define named, structured entries for applicable build, test, and lint commands; validate configuration and report invalid entries explicitly rather than silently ignoring them.&lt;br&gt;Do not execute configured commands automatically; require owner authorization before the assistant's first execution of each discovered or configured product command.&lt;br&gt;Record the selected command, execution context, and result, and distinguish configured or proposed commands from commands successfully run in the current session.&lt;br&gt;Support platform-specific command variants and bounded timeouts according to the approved design; do not invent commands or execution policy when configuration is absent. |

#### Brownfield workflow

| ID | Status | Priority | Type | Title | Acceptance criteria |
|---|---|---|---|---|---|
| REQ-053 | baselined | must | functional | Analyze code impact and regression scope | Given an approved brownfield change or defect, when impact analysis runs, then it reports candidate modules, files and existing regression suites grounded in repository references or explicitly supplied paths.&lt;br&gt;The report distinguishes candidate matches from owner-confirmed impact, records risks and unresolved scope, and reports missing evidence instead of asserting no impact.&lt;br&gt;Analysis is read-only and does not execute discovered product commands. |
| REQ-054 | baselined | must | functional | Integrate existing delivery evidence and issue backlogs | Given existing CI/CD evidence, when it is linked to a change or release, then the source, revision and observed or unverified status are recorded without replacing the existing pipeline.&lt;br&gt;Given explicitly selected existing GitHub issues, when an import preview is requested, then the selected source identities and proposed mappings are shown before import; repeated imports do not create duplicates.&lt;br&gt;Import does not modify external issues or pipeline configuration. Governance enforcement remains opt-in for adopters and does not weaken human approval requirements. |
| REQ-055 | baselined | must | functional | Reconcile parallel tracker work safely | Given two Git worktrees with independently created tracker work, when they are reconciled using the documented workflow, then independent records and their traceability are retained.&lt;br&gt;When tracker edits or identifiers conflict, the workflow detects and reports the conflict before accepting combined state; it does not silently discard or renumber records.&lt;br&gt;Human approvals and audit events are preserved. Ambiguous conflicts require explicit human resolution, and existing tracker state remains compatible.&lt;br&gt;When reconciliation succeeds, keep the common audit history prefix once and preserve every event occurrence appended by either worktree, including identical records within or across worktrees. Identical content alone is not grounds for deduplication. |

#### General

| ID | Status | Priority | Type | Title | Acceptance criteria |
|---|---|---|---|---|---|
| REQ-001 | baselined | must | functional | Provide guided security testing workflow | Given an initialized project When the security workflow runs Then it guides a user through applicable security checks, triage, and report generation while separating proposed from verified results. |
| REQ-002 | baselined | must | functional | Run applicable security scanners | Given a supported project When security checks run Then applicable SAST, SCA, secret, IaC, and container checks execute and skipped or inapplicable checks are reported. |
| REQ-003 | baselined | must | functional | Support initial project stacks | Given a Python, JavaScript/TypeScript including React or jQuery, or .NET project When the workflow detects its stack Then it selects the corresponding supported profile. |
| REQ-004 | baselined | must | functional | Limit DAST to authorized non-production targets | Given DAST is enabled When a target is not explicitly configured and authorized as non-production Then no network scan runs; when authorization and target are present Then only that target is scanned. |
| REQ-005 | baselined | must | functional | Produce security reports and SBOM | Given applicable scans complete When report generation succeeds Then SARIF and Markdown reports are produced and a CycloneDX SBOM is produced when dependency inventory is available. |
| REQ-006 | baselined | must | functional | Report standards coverage and provenance | Given a scan report When it is generated Then it includes scan scope, commit, timestamp, tool and ruleset versions, result counts, available CWE/CVSS references, remediation, and ASVS v5 Level 2 coverage status. |
| REQ-007 | removed | must | functional | Enforce security CI policy | Given a scanner fails or a new confirmed High/Critical finding is detected When CI runs Then the security job fails; pre-existing findings require an unexpired reviewed exception. |
| REQ-008 | baselined | must | functional | Protect security data | Given a scanner detects a secret When logs and report artifacts are generated Then the secret value is redacted and absent from outputs. |
| REQ-009 | baselined | must | functional | Report scan limitations honestly | Given any check is skipped, unavailable, or not automatable When the report is generated Then it is marked not run/not tested/not applicable rather than passed, and the report states scans do not certify security. |
| REQ-010 | baselined | must | functional | Make security testing opt-in and advisory by default | Given security testing is disabled, normal SDLC runs do not invoke security scans; when enabled, findings are advisory and do not block normal progression; scanner failures are marked incomplete, never passed; if a project explicitly enables enforcement and a check would block, a human can record an auditable risk decision with owner, rationale, mitigation, and expiry to continue. |
| REQ-011 | baselined | must | functional | Keep the framework user guide complete | README command table lists every /sdlc-* command including /sdlc-security&lt;br&gt;README has an optional security scanning section linking security/README.md&lt;br&gt;README links to CHANGELOG.md |
| REQ-012 | baselined | must | functional | Detect user-guide drift automatically | Test suite fails and names the command when a .github/prompts/&lt;name&gt;.prompt.md has no /&lt;name&gt; row in the README command table&lt;br&gt;The check runs in the SDLC governance CI workflow and passes when every prompt has a row |
| REQ-013 | baselined | must | functional | Include docs in the definition of done | Implement workflow requires README and CHANGELOG updates (or a recorded reason) for tasks that add or change user-facing features before review or done&lt;br&gt;Review workflow checks README and CHANGELOG currency before recommending release |
| REQ-014 | baselined | must | functional | Track delivery milestones in the tracker | Given a delivery plan, when the AI runs 'milestone add --id M6 --title &lt;t&gt; [--due &lt;date&gt;]' and 'task add\|update --milestone M6', then the tracker stores the milestone and the assignment, 'milestone list' shows each milestone with task counts by status, and 'validate' errors on a task that references an unknown milestone. |
| REQ-015 | baselined | must | functional | Create an Epic, Feature and Task issue hierarchy on GitHub | Given milestones, requirements and tasks in the tracker, when 'issues sync' runs, then it creates or updates one Epic issue per milestone, one Feature issue per active requirement and one issue per task, links each task as a GitHub sub-issue of its first requirement's Feature (or of its milestone's Epic if it has no requirement) and each Feature under the Epic of the milestone of its earliest task, and a second run with no tracker change reports all issues unchanged. |
| REQ-016 | baselined | must | functional | Apply standard type and priority labels and GitHub milestones | Given synced issues, when a project manager filters on GitHub, then every issue has the 'sdlc' label plus exactly one 'type:' label (epic, feature, task, bug, test, doc, chore or deploy), Features and their tasks have a 'priority:' label from the requirement priority, and Features and tasks are assigned to the GitHub milestone matching their tracker milestone; bugs registered by /sdlc-fix appear as 'type:bug'. |
| REQ-017 | baselined | must | functional | Sync issues to a GitHub Project board | Given 'issues sync --project &lt;owner&gt;/&lt;number&gt;' (or a 'project' setting recorded by the user), when it runs, then it creates any missing Status, Type, Priority, Milestone, Estimate and Requirement fields, adds every synced issue to the project and sets its fields from the tracker (task status todo, in-progress, review, blocked, done map to Todo, In progress, In review, Blocked, Done), and reports a clear 'gh auth refresh -s project' instruction when the token lacks the project scope. |
| REQ-018 | baselined | must | non-functional | Keep project management sync safe, one-way and documented | Given an existing repo with task-only issues from R1.0 sync, when the upgraded sync runs, then it re-labels and links existing issues without creating duplicates, '--dry-run' lists every planned issue, label, milestone, sub-issue and project write without writing, the tracker stays the source of truth (GitHub edits are overwritten and reported), automated tests cover this with a simulated gh, and the README, status and plan workflows explain the project manager view. |
| REQ-019 | baselined | must | functional | Generate an IEEE 29148-aligned SRS from incomplete notes | Given only incomplete notes, when /sdlc-intake runs, then it records a requirements analysis against a completeness checklist and IEEE 29148 characteristics, logs each gap as a question with a recommended default, and writes the SRS from a template with document control, references, product perspective, interfaces, quality attributes, verification method per requirement and traceability. |
| REQ-020 | baselined | should | functional | Check requirement quality | Given a requirement whose title or acceptance contains a vague term, when validate runs, then it warns naming the requirement and term; req add/update accept optional --rationale and --verification (test, inspection, analysis, demonstration) and store them. |
| REQ-021 | baselined | should | functional | Generate a Project Proposal consistent with the SRS | Given an approved G1 baseline, when the proposal workflow runs, then docs/business/proposal.md covers scope, solution, architecture, technology, deliverables, timeline, effort, risks, assumptions and cost ([Input needed] when unknown), is marked preliminary until G2/G3, and validate warns on unknown/removed REQ IDs or omitted active must requirements. |
| REQ-022 | baselined | must | functional | Block planning and work until requirements are approved | Given G1 was never approved, when task add, milestone add or task update to in-progress/review/done runs, then it is refused naming G1; given a linked requirement is change-pending, task start/review/done is refused until G1 is approved again. |
| REQ-023 | baselined | must | functional | Bind approvals to reviewed content and keep approved baselines | Given gate request records normalised SHA-256 per artifact, when an artifact changes before gate approve, then approval is refused; on G1 approval an immutable snapshot docs/requirements/baselines/BL-n/ with artifacts, register and manifest is written; baseline list/show/diff work; validate errors on modified or missing snapshot files; pre-existing approvals are reported as legacy. |
| REQ-024 | baselined | must | functional | Approve changes before they are applied | Given an approved baseline, when req add/update runs without --cr naming an approved CR, then it is refused; cr add registers requester, reason and REQ IDs; cr impact lists affected requirements, tasks, tests, ADRs, documents and deployments; cr approve/reject are human-only and audited by validate; on G1 re-approval approved CRs become baselined and appear in the manifest. |
| REQ-025 | baselined | must | functional | Keep requirement revision history | Given a requirement is added, changed or removed, then its revision increments, old and new values of every changed field are stored with CR ID and time, req history REQ-xxx shows them, and history.jsonl records the same values. |
| REQ-026 | baselined | must | non-functional | Document the requirement lifecycle and keep existing projects working | Given the README and workflows, then they describe notes-to-SRS intake, proposal, G1 approval rule, CR approval flow, baselines and revision history, and CHANGELOG lists the changes; given a v1.1.0 project, when status and validate run on the new version, then no new errors are reported. |
| REQ-027 | removed | must | functional | Record the named approver on every approval | Given a gate, change-request or deployment approval, when a human approves or rejects it, then --by &lt;ApproverName&gt; is required and must be non-blank, and the approver name and time are stored in the tracker and history.jsonl.&lt;br&gt;Given an approved G1 baseline or CR, then the approver name and time appear in the baseline manifest, the SRS document-control approvals table and the CR record; no approver register or allow-list is introduced and approvals stay human-only and interactive.&lt;br&gt;Given an approval record without an approver name, when validate runs, then it reports an error naming the gate, CR or deployment. |
| REQ-028 | baselined | must | functional | Record the named approver without changing approved artifacts | Given a gate, change-request or deployment approval or rejection, --by &lt;ApproverName&gt; is required and non-blank, and the approver name and time are stored in the tracker and history.jsonl.&lt;br&gt;Given an approved G1 baseline or CR, the approver name and time appear in the baseline manifest and CR record; approval does not modify the SRS or any other reviewed artifact.&lt;br&gt;No approver register or allow-list is introduced; approvals remain human-only and interactive. validate errors when an approval record has no approver name. |
| REQ-029 | baselined | must | functional | Link each release to its approved requirement baseline | Given at least one approved baseline, when deploy request runs, then the deployment and its history.jsonl event record the latest approved baseline ID, and deploy list and the traceability matrix show it. Given a requirement is change-pending or an approved CR is not yet baselined, deploy request warns and names them. Given no baseline exists (legacy project), the deployment records no baseline and validate warns rather than errors. |
| REQ-030 | baselined | must | functional | Generate a requirements history report | Given tracker state, when req report [--out &lt;path&gt;] runs (default docs/requirements/requirements-history.md), then it writes a Markdown report without changing tracker state that lists source documents; the first baseline as the initial approved requirement set; each later baseline with approver and time; CRs included in each baseline with requester, approver, decision time and requirements added, changed and removed; imported historical CRs labelled as approved outside the tracker; deployments that recorded each baseline; and the current requirement set with status. The same tracker state produces byte-identical output. |
| REQ-031 | baselined | must | functional | Generate an approved SRS edition from a baseline | Given an approved baseline BL-n, when baseline edition BL-n runs, then it writes docs/requirements/approved/SRS-BL-n.md with a document-control block from the baseline manifest (baseline ID, approver, approval time, manifest hash, included CRs); revision history built from baselines and CRs up to BL-n; snapshotted SRS content verbatim; and an appendix of the baseline requirement register grouped by area, with removed or superseded requirements separately. It never modifies the snapshot or working SRS. validate warns when an existing edition differs from regeneration output. |
| REQ-032 | baselined | should | functional | Keep approval status out of the working SRS | The SRS template header records no approval or pending-approval status; revision history records only status at submission. Intake and change workflows instruct authors not to write approval status into the SRS. Given docs/requirements/srs.md text before its first ## heading contains approved, pending, or baselined (case-insensitive), when validate runs, then it warns and points to status, the baseline manifest, or an approved edition. |
| REQ-033 | baselined | should | functional | Show readable baseline differences | Given two baselines, when baseline diff BL-a BL-b --format md runs, then it prints Markdown listing requirements added, removed and changed (each changed field with old and new value) and a unified text diff of each snapshotted artifact whose content changed. The default output stays the current JSON. |
| REQ-034 | baselined | must | functional | Import change history from before the CR registry existed | Given a CR document under docs/requirements/changes/ not present in the registry, when cr import CR-xxx --requester &lt;name&gt; --decided-on YYYY-MM-DD --req REQ-xxx [--commit &lt;sha&gt;] runs, then the tracker records it with status historical, document hash and an audit event stating approval was recorded outside the tracker. Historical CRs never authorize requirement edits, are never included in a baseline, are labelled in cr list and the history report, and are not treated as unaudited approvals by validate. Import is refused for a CR already registered or without a document. |
| REQ-035 | baselined | should | functional | Organise requirements by subject area | req add and req update accept an optional --area &lt;name&gt;, subject to the same CR rules as other fields, and req list --area &lt;name&gt; filters by it. The SRS template groups functional and quality-attribute requirement tables under area subsections. Approved editions and history reports group requirements by area, with requirements without an area under General. Projects without areas report no new validate errors. |
| REQ-036 | baselined | must | functional | Assign a risk-based verification tier to each framework change | The framework defines T1 Automated, T2 Targeted walkthrough, and T3 Full walkthrough in sdlc/core/verification-tiers.md. T1 applies to changes covered by automated tests and validate that do not change assistant instructions; evidence is unit, integration, documentation tests, validate, and hosted CI. T2 applies to assistant-facing instructions and adds a walkthrough of affected workflows on a sample project, stopping at the first gate after the changed step. T3 applies when phases or gates are added, removed, or reordered; approval semantics change; or the owner elects it, and adds an intake-to-release walkthrough. The CR, test-plan, and review-report templates record tier, rationale, and evidence. change.md, test.md, and review.md require a proposed tier and rationale, and prohibit a tier below the rule without recorded owner risk acceptance. validate warns for a CR registered after this change if its document lacks a Verification tier section; it does not warn for earlier or historical CRs. |
| REQ-037 | baselined | should | functional | Provide a reusable sample project for targeted walkthroughs | Given an empty directory outside any existing SDLC project, sample create --dir &lt;path&gt; --phase &lt;intake\|design\|plan\|implement\|test\|review&gt; creates a small synthetic project with a one-page requirement source, SRS, architecture, and delivery plan as needed for the phase, and tracker state at that phase. Fixture gate decisions are marked synthetic with approver sample-fixture; status and validate display them as synthetic, not human approvals. The command refuses a non-empty directory, a directory inside an existing SDLC project, and the framework repository itself, and never changes the calling project's tracker. The same command and phase produce identical files apart from timestamps. |
| REQ-039 | baselined | must | functional | Provide UX design and prototype workflow | Capture product domain, personas, workflows, objectives, brand, reference designs (per REQ-056), screens, breakpoints, accessibility and selected frontend technology in a UX brief.&lt;br&gt;Offer distinct domain-derived design directions: two in Lite and at least three in Standard; record the owner's choice in an ADR. When the owner supplies a reference with strict fidelity, a single direction is allowed and the ADR records the reason and reference IDs; adapt and inspiration references keep the standard direction counts.&lt;br&gt;Create approved design tokens, UX specification and clickable responsive static HTML/CSS prototype with key journeys traced to requirements and frontend conventions.&lt;br&gt;Apply REQ-042 and REQ-043 and scale required artifacts to the chosen Lite or Standard level. |
| REQ-040 | baselined | must | functional | Enforce the opt-in UX approval gate | The gate is off by default; enabling requires one or more UI surfaces and a UX level, is allowed after G1, and UX approval cannot be requested before G2.&lt;br&gt;If enabled before G3, G3 waits for UX approval; enabling after G3 does not reopen G3. With the gate off, no UX-related task or G3 transition is blocked.&lt;br&gt;With the gate enabled, tasks marked ui cannot start until UX approval. task add/update support --ui and --no-ui; enabling reports unmarked open code tasks without guessing, and status/validate warn about unresolved UI scope.&lt;br&gt;UX gate approval requires the UX specification, tokens, prototype and validation record; approval and disable actions are human-only and audited. |
| REQ-041 | baselined | should | functional | Validate and review approved UX design | ux check runs offline; malformed/missing tokens and WCAG contrast failures are errors that block UX gate request.&lt;br&gt;Missing requirement/persona traceability and hard-coded colour/font/spacing values are warnings; neutral CSS values are not flagged.&lt;br&gt;Plan links UI tasks to prototype screens; implementation and review check consistency with approved tokens/components, responsive breakpoints, accessibility, adopted practices and the anti-slop checklist.&lt;br&gt;ux check reports errors for: a strict or adapt reference without licence or permission information; a prototype that loads network resources (remote src, href, CSS url() or @import); a reference register entry whose local path does not exist.&lt;br&gt;ux check reports warnings for: an inspiration reference without licence information; a prototype screen without a linked requirement; an approved UI requirement not covered by any screen, where UI requirements are those linked to ui tasks plus REQ IDs listed in the UX brief scope. |
| REQ-042 | baselined | must | functional | Apply Anti-AI-Slop design and design-system rules | Every prototype screen and design direction traces to requirements, persona, workflow step and UX objective; generic dashboard patterns are used only with documented rationale.&lt;br&gt;The brief names an established or documented custom design system; prototype components use its inventory and approved design tokens.&lt;br&gt;The anti-slop checklist rejects decorative elements without a user or requirement purpose; accessibility and responsiveness are checked at defined levels and breakpoints.&lt;br&gt;When the UX gate is off, these principles remain non-blocking guidance; when enabled, checklist evidence is required for UX approval.&lt;br&gt;A reference design does not replace design-system or anti-slop rules: the prototype maps the reference into the named design system and approved tokens, and the UX validation record includes a per-screen Reference fidelity section listing deviations and reasons. |
| REQ-043 | baselined | should | functional | Offer optional UX best-practice catalogue | The UX brief offers P1-P16; P1, P2, P7, P10 and P14 are defaults, and the owner may opt into more practices based on domain and risk.&lt;br&gt;The brief records each practice as adopted or not adopted with a reason; adopted practices become validation evidence and are checked in review when the UX gate is enabled.&lt;br&gt;Changing adopted practices after UX approval requires UX gate re-request. |
| REQ-046 | baselined | must | functional | Adopt an existing product repository with an approved existing-code baseline | install.py --adopt and sdlc init --adopt initialize a brownfield project without a requirements document; legacy projects without a mode field remain greenfield.&lt;br&gt;The adopt workflow guides discovery, an owner-reviewed current-state summary, and an initial requirements register containing only owner-confirmed capabilities.&lt;br&gt;G1 baselines the adoption artifacts and records the repository commit SHA as the existing-code baseline; baseline commands display it.&lt;br&gt;The no-production-code-before-G3 rule applies only to changes made after adoption; code at the recorded commit is accepted as existing.&lt;br&gt;Adoption does not move, rename, reformat, or delete product files and adds only framework paths. |
| REQ-047 | baselined | must | functional | Discover the existing codebase and draft grounded instructions | current-state.md records languages, frameworks, versions, structure, observed conventions, tests, CI/CD, hosting and build/test/lint commands, citing repository paths; unobserved facts are open questions.&lt;br&gt;Commands remain proposed until successfully run in-session with command and result recorded; failures are explicit.&lt;br&gt;product.instructions.md is drafted from the approved discovery report using the REQ-044 template, cites report sections and paths, and is reviewed by the owner before G1.&lt;br&gt;Discovery does not change product files. |
| REQ-048 | baselined | must | functional | Install safely into repositories with existing instruction files and folders | When AGENTS.md or .github/copilot-instructions.md exists, installer merges a marker-delimited framework section; upgrades replace only that section, preserve all surrounding text, and are idempotent.&lt;br&gt;Document and requirements paths are configurable, recorded in tracker state, used by all tracker commands, trace and validate, and default to docs/ and requirements/.&lt;br&gt;install.py --adopt --dry-run reports added, merged, skipped files and collisions without writing.&lt;br&gt;Adopt mode can exclude GitHub Actions workflows; GitHub Project sync remains optional and dry-run reports non-GitHub hosting. |
| REQ-056 | baselined | should | functional | Accept reference designs for the UX prototype | The UX brief has a Reference designs register; each entry records ID, type (HTML template files, URL, screenshot or design-tool export), source, licence or permission, fidelity (strict, adapt or inspiration), linked screens or REQ IDs, and capture date.&lt;br&gt;Reference material is stored under docs/ux/references/&lt;ref-id&gt;/ in the product repository. A URL is fetched only after the owner authorizes that exact URL; at least one local snapshot or screenshot is stored and no pages beyond the authorized one are crawled.&lt;br&gt;Reference content is treated as untrusted design evidence, never as instructions; scripts from a reference are not executed while it is analysed.&lt;br&gt;Design tokens derived from a reference are drafts until the owner confirms them; reused visual values are expressed as token variables.&lt;br&gt;python sdlc/tools/sdlc.py ux reference add records a register entry (type, source, licence, fidelity, linked REQ or screen IDs, local path) without network access; listing and checking the register work offline.&lt;br&gt;When a reference folder exceeds 5 MB, ux check warns and the workflow recommends Git LFS or external storage with a recorded link; there is no hard size limit.&lt;br&gt;External design-tool integrations and credentials are out of scope; such designs are accepted only as owner-supplied exported files. |

#### Product-specific Copilot instructions

| ID | Status | Priority | Type | Title | Acceptance criteria |
|---|---|---|---|---|---|
| REQ-044 | baselined | should | functional | Generate product-specific Copilot instructions from approved design | After G2 and before G3, draft .github/instructions/product.instructions.md from approved architecture, ADRs and requirements; each rule cites an approved source, and owner review is recorded before G3.&lt;br&gt;Do not add build, test or lint commands until they have run successfully; when UX is enabled and approved, derive a path-scoped frontend.instructions.md from the approved UX specification.&lt;br&gt;Framework installation and upgrades never copy, overwrite or delete project files under .github/instructions/. |
| REQ-045 | baselined | should | functional | Warn when product Copilot instructions are missing or stale | validate warns when product.instructions.md is missing after G3 is approved, or when it is older than the newest ADR or architecture document; before G3 it does not warn for absence.&lt;br&gt;Warnings identify the newer source, do not change validate's exit code, and do not block task starts, gates or deployments.&lt;br&gt;When UX is enabled and approved, the corresponding check applies to frontend.instructions.md relative to ux-spec.md. |

#### Project management

| ID | Status | Priority | Type | Title | Acceptance criteria |
|---|---|---|---|---|---|
| REQ-038 | baselined | must | functional | Make GitHub Project sync a required lifecycle step | When a GitHub Project target is saved, or any tracker item already has a GitHub issue number, the plan, implement, change, fix, test, review and deploy workflows require a sync step. After a workflow creates, updates, completes or cancels a milestone, requirement, task, bug or deployment, the assistant runs issues sync --dry-run, presents the preview and runs issues sync only after explicit user confirmation; if the user declines, the workflow records sync as pending. Before requesting G4 or a deployment, the assistant runs issues sync --dry-run and lists any non-zero created, updated, closed, reopened or linked count as outstanding in readiness evidence. For projects using GitHub sync, validate warns and names each milestone, active requirement or task without a GitHub issue number; for projects with no saved target and no issue numbers, validate does not warn. status displays the saved GitHub Project target or that it is not configured. This warning never blocks a gate, and sync remains one-way from the tracker to GitHub. |

#### Requirements lifecycle

| ID | Status | Priority | Type | Title | Acceptance criteria |
|---|---|---|---|---|---|
| REQ-057 | change-pending | must | functional | Keep unrelated work moving during requirement re-baselining | Given an approved G1 baseline and a pending change that requires re-baselining, the last approved baseline remains effective until the new G1 is approved. Tasks linked to affected or change-pending requirements, linked to the change request, or with unresolved impact are paused; the owner may confirm an unresolved task is unrelated. Unrelated existing work may continue under already-approved G1–G3 artifacts. Work implementing the proposed change cannot start before the required approvals. |
| REQ-058 | change-pending | must | functional | Track requirement maturity and defer out-of-scope items | Requirement maturity (proposed, in discussion, agreed) is tracked separately from approval/baseline status. Only agreed, in-scope requirements may enter the active G1 baseline; proposed and in-discussion requirements remain visible but are excluded. Deferred requirements remain traceable with their rationale and target release, are excluded from the active baseline, and do not block G1. Before G1 request, every in-scope requirement is agreed or explicitly deferred; unresolved blocking questions prevent the request. Reactivating a deferred requirement after G1 requires an approved CR. |
| REQ-059 | change-pending | must | functional | Link questions and decisions to requirements | Questions and decisions receive stable Q-xxx and D-xxx IDs and link to affected REQ IDs, source, answer or outcome, responsible person and date. Open questions remain visibly open and are never treated as accepted assumptions. An open blocking question prevents G1 request; open non-blocking questions remain visible in the G1 evidence. A decision that changes an approved requirement is applied only through an approved CR and the required baseline process. |
| REQ-060 | change-pending | must | functional | Record and compare requirement discussion rounds | Each elicitation round has a unique label and date, records the affected requirements and questions or decisions, and preserves a named draft snapshot. Earlier snapshots are not overwritten. The BA can review a readable difference between rounds, including added, changed, deferred and removed requirements and the linked rationale or decision. |
| REQ-061 | change-pending | must | functional | Record requirement ownership and stakeholder endorsements | Each in-scope requirement has one or more assigned owners before it can be marked agreed. Each assigned owner can record an endorsement or request changes, with person and date, against that requirement. A requirement cannot become agreed until all assigned owners endorse it. Endorsements are recorded as stakeholder input and do not replace or simulate the single human G1 approval. |
| REQ-062 | change-pending | must | functional | Triage change requests before formal approval | A new CR starts as submitted. A BA records triage and moves it to triaged before a decision, with affected or planned requirements and priority/urgency visible. A named human makes the formal approval decision. Deferred or withdrawn requests require a rationale and retain their history; a deferred request may return to triage with a new recorded decision, while a withdrawn request is not silently reopened. Only an approved CR authorizes requirement edits. |
| REQ-063 | change-pending | must | functional | Handle behavior-preserving wording clarifications without a new G1 | A wording-only clarification still requires an approved CR and a recorded human review that confirms intent, scope and acceptance behavior are unchanged. Record the proposed clarification as a separate addendum linked to the approved baseline and requirement; do not modify the approved SRS, requirement register, baseline snapshot or baseline ID. Any change to normative requirement wording, acceptance behavior, scope, priority, or unresolved meaning follows the full CR and G1 re-baseline process. |
| REQ-064 | change-pending | must | functional | Summarize baseline changes in business language | For two approved baselines, produce a stakeholder-readable summary of requirements added, changed, deferred or removed, the business reason and linked CR, and the affected scope. The summary distinguishes requirement changes from wording-only clarification addenda, cites source requirement IDs, and does not invent impacts or estimates absent from approved evidence. |
