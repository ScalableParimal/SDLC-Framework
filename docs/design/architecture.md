# Architecture & design — Agentic SDLC Framework

Version: 0.18 · Status: CR-038 G2 review pending · ADRs: ADR-001, ADR-002, ADR-003, ADR-004, ADR-005, ADR-006, ADR-007, ADR-008, ADR-009, ADR-010, ADR-011, ADR-012, ADR-013, ADR-014, ADR-015, ADR-016, ADR-017, ADR-018, ADR-019, ADR-020, ADR-021, ADR-022, ADR-023, ADR-024, ADR-025, ADR-026, ADR-027, ADR-028, ADR-029, ADR-030

## 1. Overview and architectural style

Add an opt-in security-testing layer to the existing Python tracker and GitHub Actions
framework. Projects choose whether to enable it. A common runner invokes portable,
category-specific scanner adapters, normalizes their outputs, creates a human-readable report,
SARIF 2.1.0 and a CycloneDX SBOM where dependency inventory is available.

The feature is off by default. Advisory mode does not block ordinary SDLC progression. Projects
may opt into enforcement; a human can record a time-bounded risk decision through the terminal
CLI to proceed past an accepted finding. No scan or report claims that software is secure.
The framework also offers an independent opt-in tester and QA toolkit. Its explicit commands
work on demand, while automatic prompts and integrations remain off until a project owner
enables them.

## 2. Context diagram

```mermaid
flowchart LR
  dev[Developer / security reviewer] -->|explicit opt-in| cli[SDLC security CLI and workflow]
  profile[Project security profile] --> cli
  source[Source, lockfiles, IaC, container image] --> scanners[Scanner adapters]
  cli --> scanners
  target[Authorized non-production URL] -->|optional passive or approved active DAST| zap[OWASP ZAP]
  cli -->|one-time explicit authorization| zap
  scanners --> normalize[Finding normalizer and policy evaluator]
  zap --> normalize
  normalize --> report[Markdown report and SARIF]
  normalize --> sbom[CycloneDX SBOM]
  report --> artifact[Private local / CI artifacts]
  sbom --> artifact
  human[Human risk decision] -->|terminal CLI, explicit record| tracker[.sdlc tracker and audit history]
  normalize --> tracker
  artifact --> reviewer[Human review / G4]
```

## 3. Containers / components

| Component | Responsibility | Proposed technology | Requirements |
|---|---|---|---|
| Project security profile | Opt-in, stack detection, scanner choices, advisory/enforcement mode, DAST scope | `security/security-profile.yml`; default `enabled: false`, `mode: advisory` | REQ-001, REQ-002, REQ-003, REQ-010 |
| Security workflow entry point | Run scans only when explicitly selected; explain status and ask for review | `/sdlc-security`; `python sdlc/tools/security_ci.py` | REQ-001, REQ-010 |
| SAST adapter | Scan source for code-level findings | Semgrep CE for Python/JS/TS; pluggable .NET provider; optional CodeQL only after terms/availability review | REQ-002, REQ-003, REQ-006 |
| SCA / IaC / container adapter | Detect known vulnerable dependencies, IaC misconfiguration, and image risks | Trivy filesystem/image scanners with explicit scanner selection | REQ-002, REQ-005, REQ-006 |
| Secret adapter | Scan current source and Git history with redaction | Gitleaks | REQ-002, REQ-008 |
| DAST adapter | Scan only the configured non-production target | Pinned ZAP Docker image; passive baseline by default; active scan requires a target-bound typed authorization | REQ-004 |
| Finding normalizer | Convert supported scanner formats to one finding model; calculate new vs baseline findings; map references | Python standard-library module; schema-versioned JSON internally | REQ-004, REQ-005, REQ-006, REQ-009, REQ-010 |
| Report and SBOM generator | Produce human report, SARIF and dependency inventory | Markdown + SARIF 2.1.0; Trivy CycloneDX output | REQ-005, REQ-006, REQ-008, REQ-009 |
| Policy and risk-decision CLI | Enforce optional profile, record accepted finding IDs and incomplete-scan acknowledgements | `security policy`, `security decision record`; interactive typed human confirmation | REQ-010 |
| Private artifact publisher | Store scan evidence without committing it by default | Ignored local output; GitHub Actions artifacts following repo retention/access policy | REQ-005, REQ-008, NFR-003, NFR-004 |
| G4 review integration | Summarize findings or an explicit not-run state for human release review | Existing review workflow; no automatic G4 block solely from advisory findings | REQ-001, REQ-009, REQ-010 |

## 4. Data model

| Record | Key fields | Storage |
|---|---|---|
| Security profile | enabled, mode, stack profile, selected scanners, DAST mode and authorized target policy | `security/security-profile.yml` |
| Scan run | run ID, commit, start/end timestamps, status (`disabled`, `not_run`, `complete`, `findings`, `incomplete`), scope, scanner/ruleset/database versions, artifact paths | Generated report and tracker history via CLI |
| Finding | stable tool/rule ID, fingerprint, source location or dependency, normalized/source severity, CWE/CVSS when available, safe title and remediation | Normalized scan output; source snippets and scanner messages are omitted |
| ASVS coverage | standard, control ID, status (`verified`, `failed`, `not_tested`, `not_applicable`), evidence references, reviewer, rationale | Explicit JSON evidence input and Markdown/SARIF reports |
| Risk decision | finding IDs or incomplete check, decision, owner, approver, rationale, compensating control, recorded time, expiry | `.sdlc` state through CLI only; append-only history event |
| SBOM | CycloneDX document, project/component identity, dependency inventory, generation tool/version, commit | Private scan artifact |

Raw secret values are never stored. A risk decision does not change a finding to fixed and does
not convert an incomplete scan into a successful scan.

The manual coverage input is JSON with `schema_version: 1` and a `controls` array. Each entry
contains exactly `standard`, `control_id`, `status`, `evidence`, `reviewer`, and `rationale`;
`standard` is `ASVS-v5-L2` or `WSTG`. `verified` and `failed` entries require evidence,
reviewer, and rationale; `not_applicable` requires reviewer and rationale. Missing evidence
creates `not_tested` coverage summaries for both standards. A scanner result never changes a
coverage status.

## 5. Interfaces / API outline

### Project configuration

```yaml
security:
  enabled: false
  mode: advisory
  stacks: auto
  scanners:
    sast: semgrep-ce
    sca_iac_container: trivy
    secrets: gitleaks
    dast: zap
  dast:
    enabled: false
    mode: passive
    environment: non-production
    target: null
```

Active DAST must require a target explicitly configured as non-production plus a typed human
authorization command bound to that target. Configuration alone is not authorization.

### Security commands and Copilot workflow

```text
python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml --preflight
python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml \
  --output security-output --opt-in
python sdlc/tools/sdlc.py security policy check --profile security/security-profile.yml \
  --report security-output/report.sarif
python sdlc/tools/sdlc.py security decision record \
  --profile security/security-profile.yml --report security-output/report.sarif \
  --finding <id> --owner <name> --rationale "<reason>" \
  --mitigation "<control>" --expires YYYY-MM-DD --by "<name>"
python sdlc/tools/sdlc.py security decision acknowledge-incomplete \
  --profile security/security-profile.yml --report security-output/report.sarif \
  --owner <name> --rationale "<reason>" --by "<name>"
```

Use `/sdlc-security` for the interactive Copilot workflow and [security/README.md](../../security/README.md)
for setup and operating instructions. The scan command requires both `--opt-in` and
`security.enabled: true`; otherwise it does not run scanners. Findings in advisory mode do not
fail the SDLC workflow. In enforcement mode, a human may record a finding-specific, expiring
decision in the interactive CLI. Risk decisions are accepted only when the profile is enabled
in enforcement mode, the finding is present in the supplied SARIF, and its severity is High or
Critical. Critical decisions may last at most 30 days; High decisions at most 90 days. Findings
remain visible with the decision rationale and expiry. Incomplete scanner execution stays
incomplete; a separate human acknowledgement is bound to the run ID and SHA-256 of the exact
report and does not convert it to passed. Decisions are stored in
`.sdlc/security-decisions.json` and matched to typed human events in `.sdlc/history.jsonl`;
`sdlc validate` detects missing or altered records. Enforcement evaluates every High/Critical
finding in the supplied report; this CLI does not yet compare reports against a separate baseline.

### CI and outputs

The normalizer accepts Semgrep JSON, Trivy JSON, and redacted Gitleaks SARIF. It preserves
scanner/rule identifiers, derives opaque stable fingerprints, and retains locations, source
severity, and available CWE/CVSS or remediation data while omitting source snippets and scanner
result messages. ZAP traditional JSON is a sensitive transient input: its request evidence and
query values must not be copied to Markdown/SARIF or uploaded as a raw artifact. Semgrep
`ERROR`/`WARNING`/`INFO` are presented as High/Medium/Low normalized severities, with the
original severity retained; Gitleaks SARIF levels use the same presentation mapping. Unknown
severity remains `unknown`. A scan-level error or unsuccessful invocation makes the combined
report `incomplete`, even when findings were emitted.

Markdown and SARIF reports record commit, time, scope, tool/ruleset/database versions, coverage
gaps, and CycloneDX artifact paths. Trivy's vulnerability database is time-varying; when its
version is unavailable, the report explicitly says it was not recorded. CycloneDX output is
checked for its format, specification version, and component structure before being retained.
Only explicit manual evidence can produce a control-level `verified`, `failed`, or
`not_applicable` status; absent and unlisted controls remain `not_tested`.

- Keep the security workflow separate from the ordinary build/test workflow.
- Do not run scans on every product by default. Project owners may enable it in the profile or
  invoke the workflow manually.
- The GitHub security workflow is `workflow_dispatch`-only, requires a separate boolean opt-in,
  and runs only when `security.enabled` is also true. It has read-only repository permissions,
  does not add a required check, uploads only normalized reports and validated SBOMs as workflow
  artifacts using repository/organization retention defaults, and limits the public summary to
  status and finding counts. Raw scanner output is kept in a temporary directory and discarded.
- The CI runner executes passive ZAP baseline scans only when DAST is enabled in the profile with
  an explicit non-production target. Active DAST is not run in CI because it cannot obtain the
  required typed human authorization; the report remains incomplete rather than implying success.
- In advisory mode, scanner findings and execution failures are surfaced as report states and
  warnings, not silent success or automatic lifecycle blocks. The CI step is soft-fail in this
  mode while preserving its warning and incomplete status in the run summary and artifacts.
- In enforcement mode, High/Critical findings in the supplied report fail the security check
  unless a valid recorded decision covers them. Invalid/expired decisions do not suppress a finding.
- Scanner execution failures remain incomplete even when acknowledged. In advisory mode they
  do not block unrelated work; in enforcement mode a separately recorded human
  `acknowledge-incomplete` decision is required to continue, and the report retains the gap.
- Upload SARIF, Markdown, and SBOM privately as CI artifacts. The public job summary only shows
  status and counts. Use repository/organization retention settings.
- `docs/review` and G4 summaries reference the run ID/report without copying sensitive finding
  details into public-facing artifacts.

## 6. Non-functional design

| NFR | Approach | Verification |
|---|---|---|
| NFR-001 Reproducibility | Record commit, scan time, scanner and rule/database versions, and profile | Report schema tests using fixture scan outputs |
| NFR-002 Safe operation | DAST off by default; exact authorized non-production target and typed approval for active mode | Negative tests prove missing/mismatched authorization invokes no DAST |
| NFR-003 Privacy | Full secret redaction, restricted CI artifact access, no generated reports committed by default | Seeded-secret tests inspect logs and all generated files |
| NFR-004 Interoperability | Validate SARIF 2.1.0 and CycloneDX output against published schemas | Schema-validation tests in CI |
| NFR-005 Honest reporting | Separate disabled, complete, findings, incomplete, not-tested and not-applicable states | Fixture tests cover each state and ensure none is mislabeled passed |

## 7. Security (authorization, secrets, threats + mitigations)

| Threat | Mitigation |
|---|---|
| DAST used against an unauthorized or production system | DAST opt-in; non-production target allowlist; active mode requires separate typed CLI authorization; no target inferred from repository URLs |
| A scanner emits a discovered credential into SARIF or logs | Gitleaks full redaction; normalize and redact before output; seeded-secret tests; do not upload raw scanner output unless verified safe |
| Malformed scanner output injects content into Markdown/SARIF | Parse as data, escape Markdown/HTML fields, validate schemas, do not execute report content |
| Optional mode falsely appears secure | Disabled and incomplete states are explicit; no "clean" result without completed checks; ASVS controls not automatically passed |
| Risk exception hides a permanent vulnerability | Finding-specific decision, owner, rationale, mitigation, expiry (Critical 30 days / High 90 days), audit log; expired decisions stop suppressing |
| Tool or vulnerability database is stale or compromised | Pin tool versions/actions; record database versions; update through reviewed dependency changes; report stale/unavailable data |
| Sensitive report leaks through public workflows or commits | Private CI artifacts, repository retention, no detailed findings in public summaries, ignored local output |

## 8. Deployment view (environments, hosting, CI/CD)

- Run locally with explicitly installed scanner CLIs or pinned containers.
- For GitHub Actions, use a separate manually invoked or explicitly enabled workflow. Do not
  make it a required check for new adopters.
- Use pinned action/container versions and read-only workflow permissions except where SARIF
  upload specifically requires additional repository permissions.
- Restrict artifacts to repository collaborators and follow repository/organization retention.
- DAST targets are test/staging only. Production is excluded from this design.

## 9. Test strategy outline

- Unit tests for profile validation, stack detection, normalization, severity mapping,
  new-vs-existing fingerprinting, exception expiry, and nonblocking advisory behavior.
- Fixture tests for Semgrep, Trivy, Gitleaks, and ZAP output. Do not use real credentials or
  run active probes against external systems.
- Integration tests with local fixture projects for Python, JavaScript/TypeScript, and .NET;
  assert unsupported scanner coverage is reported rather than silently passed.
- Safety tests: disabled means no scanner subprocess; DAST without a matching authorization
  means no target request; active DAST requires a separate human confirmation.
- Report tests: SARIF and CycloneDX schema validation, Markdown escaping, redaction, and
  `not tested`/`incomplete` status preservation.
- Policy tests: advisory findings do not block; enforcement fails only for configured
  thresholds; valid human decisions permit continuation without hiding the finding.

## 11. CR-004: GitHub project management view

CR-004 adds a tracker-backed project management view to the existing framework. The tracker
remains authoritative for task status, completion evidence and lifecycle gates; GitHub Issues
and Projects v2 are a read-oriented PM surface populated by one-way reconciliation.

### Context and integration

```mermaid
flowchart LR
  pm[Project manager] -->|view and filter| issues[GitHub Issues]
  pm -->|track status and hierarchy| project[GitHub Project v2]
  user[Developer / AI workflow] -->|tracker CLI| tracker[.sdlc project and requirements state]
  tracker -->|dry-run or approved sync via gh| sync[Issues sync adapter]
  sync -->|issues, labels, milestones, sub-issues| issues
  sync -->|items and field values| project
  issues -->|no status import| sync
```

### Components and requirements

| Component | Responsibility | Technology | Requirements |
|---|---|---|---|
| Milestone tracker | Store stable milestone IDs, title, optional due date; assign tasks; validate references and report status counts | Existing Python CLI and `.sdlc` JSON state | REQ-014 |
| Issue hierarchy reconciler | Upsert milestone Epic, requirement Feature, and tracker task issues; derive roll-up membership from tracker assignments and requirement links, independently of GitHub parents; preserve identities and parent/child links | Existing `issues sync`, `gh` CLI, GraphQL sub-issue mutations; stable body markers | REQ-015, REQ-017, REQ-018 |
| Label and milestone adapter | Apply one `type:` label, derived `priority:` labels, `sdlc`; mirror tracker milestones | GitHub Issues labels and milestone endpoints | REQ-016 |
| Project v2 adapter | Add issues to a Project and update Status, Tracker Type, Priority, Milestone, Estimate and Requirement | GitHub GraphQL API through `gh api graphql` | REQ-017, REQ-018 |
| Dry-run planner | Read GitHub state and print all proposed mutations without changing GitHub or tracker state | Existing `--dry-run` option, expanded action model | REQ-018 |
| Simulated GitHub integration tests | Verify identity matching, tracker-based Epic/Feature roll-ups across alternate GitHub parents and secondary requirement links, idempotency, mappings, auth errors, partial failure reporting and dry-run purity | Python `unittest` with simulated `gh` | REQ-015–REQ-018 |

### Data model additions

| Record | Key fields | Storage |
|---|---|---|
| Milestone | `id`, `title`, optional `due_date` | `.sdlc/milestones.json` |
| Task assignment | optional `milestone` ID | Existing `.sdlc/tasks.json` task record |
| Project sync configuration | optional owner and Project number; no credential material | `.sdlc/project.json`, changed only through tracker CLI |
| GitHub entity mapping | stable SDLC marker to GitHub issue number / node ID; task number stays in existing task record | Tracker state and issue body markers; Project item IDs resolved from GitHub |

### Interface and mapping outline

```text
python sdlc/tools/sdlc.py milestone add --id M6 --title "..." [--due YYYY-MM-DD]
python sdlc/tools/sdlc.py milestone list
python sdlc/tools/sdlc.py task add ... [--milestone M6]
python sdlc/tools/sdlc.py task update T-001 --milestone M6
python sdlc/tools/sdlc.py issues project set OWNER/NUMBER
python sdlc/tools/sdlc.py issues sync [--project OWNER/NUMBER] [--dry-run]
```

The explicit Project option overrides the optional saved default. The sync constructs three
issue levels: tracker milestone → Epic; active requirement → Feature; task → corresponding
task-type issue. A task with requirements is parented under its first Feature; a task without
requirements is parented under its assigned Epic. A Feature is parented under the Epic for the
milestone of its earliest assigned task. Entities without enough assignment data remain
unparented. This single-parent GitHub hierarchy is for presentation and linking; it does not
define which tracker tasks contribute to Epic or Feature delivery status. Body markers are
`<!-- sdlc:M-... -->`, `<!-- sdlc:REQ-... -->` and `<!-- sdlc:T-... -->`.

Tracker task types `feature` and `change` map to `type:task`; `bug`, `test`, `doc`, `chore`,
and `deploy` map to matching type labels. For roll-ups, an Epic uses every tracker task assigned
to its milestone; a Feature for an active requirement uses every task linked to that requirement,
including secondary requirement links. These sets come from tracker state, not GitHub descendants.
No applicable tasks or cancelled-only tasks yields Todo. If all applicable tasks are terminal
(`done` or `cancelled`) and at least one is `done`, the result is Done. Otherwise precedence is
Blocked, In progress, In review, then Todo. Cancelled tasks map to a distinct Project status
`Cancelled` and closed task issue state. The same derived parent status is used in the issue body,
Project Status field, and parent close/reopen decision.

The adapter ensures custom single-select fields for Status, Tracker Type and Priority and text
fields for Milestone, Estimate and Requirement. It preserves estimate strings (for example `1h`)
and lists all linked requirement IDs in the Requirement field. GitHub reserves the custom field
name `Type`, so tracker classifications use `Tracker Type`. When the board has incompatible
built-in Milestone or Estimate fields, the adapter preserves them and uses `Tracker Milestone`
or `Tracker Estimate` instead. Other existing incompatible fields cause a clear error; they are
not silently replaced. Project status values map from `todo`,
`in-progress`, `review`, `blocked`, and `done` to `Todo`, `In progress`, `In review`, `Blocked`,
and `Done`; tracker `cancelled` maps to `Cancelled`.

GitHub native issue types are not assumed: this repo is personal-account-owned. Type is
represented by labels (`type:epic`, `type:feature`, `type:task`, `type:bug`, `type:test`,
`type:doc`, `type:chore`, `type:deploy`). The single task priority label is derived from its
linked requirement(s). GitHub milestones mirror tracker milestones; Features and tasks are
assigned, while an Epic represents its milestone.

### Security and operational safeguards

- Use the user's existing authenticated `gh` session; never read, log or persist token values.
- Project v2 updates require the `project` token scope. On a missing scope, show
  `gh auth refresh -s project` and fail the Project operation rather than claiming success.
- Dry run is read-only, including no tracker issue-number updates and no label, milestone,
  sub-issue, Project, field or option creation.
- GitHub changes never flow back to tracker status. The tracker continues to enforce evidence
  for `done`; the PM board does not require opening evidence files or the traceability matrix.
- Existing task issues are reconciled via their saved issue number or stable marker, avoiding
  duplicates. Stale legacy type labels are removed during a real sync.
- GitHub writes against a real repository/project need an approved dry run and explicit user OK.

### Test strategy and design risks

Use simulated `gh` fixtures for the full create/update/reopen/close path, previously synced flat
task issues, stable markers, duplicate avoidance, type/priority and status mappings, parent links,
Project-item upserts, field discovery/creation, missing auth scope, API failures and strict
dry-run purity. Keep existing security scanner tests unchanged.

GitHub Project v2 field and option IDs are server-assigned and must be discovered at runtime.
Sub-issues support one parent; multi-requirement tasks therefore use the first linked
requirement for the parent and list every requirement in the body and board field. The first
real-repository test is a separate, user-approved operation; simulated tests do not establish
live API compatibility.

## 10. Risks and open issues

- Semgrep CE's C# profile is community-supported and limited to C# 7.0/single-function
  analysis. An adequate modern-.NET SAST provider must be selected or the report must call out
  the coverage gap.
- ASVS Level 2 has controls that cannot be verified by automated scanners. The first release
  needs an evidence-based manual coverage input and must report untested controls.
- Exact scanner versions, advisory sources, false-positive confirmation rules, and report
  artifact settings must be validated during implementation.
- GitHub Actions artifact access and retention depend on repository/organization settings.
- A human override is an explicit risk decision, not a security pass; the report must retain
  the finding and its expiry.

## 12. CR-005: Requirement lifecycle governance

This design extends the existing Python standard-library tracker and its Markdown workflows.
The tracker remains authoritative; the SRS and other documents remain human-readable sources.
No new agent, external requirements service, database, or runtime dependency is introduced.
The design covers REQ-019–REQ-026 and REQ-028; REQ-027 is retained as removed and superseded
under CR-006.

### Context and lifecycle

```mermaid
flowchart LR
  notes[Raw requirement notes] --> intake[Existing SDLC intake workflow]
  intake --> questions[Gap analysis and open questions]
  questions --> srs[Draft SRS and tracker register]
  srs -->|human G1 approval| gate[Hash verification and baseline snapshot]
  gate --> proposal[Preliminary project proposal]
  gate --> design[Design G2]
  design --> plan[Delivery plan G3]
  baseline[Approved baseline] --> cr[CR register and impact analysis]
  cr -->|human CR approval before edits| changes[Requirement and document updates]
  changes -->|G1 re-approval| gate
```

### Components and requirements

| Component | Responsibility | Technology / location | Requirements |
|---|---|---|---|
| Requirements elicitation | Read source notes without editing them; check purpose, scope, stakeholders, functions, quality attributes, interfaces, data, constraints, assumptions, and verification; assess necessity, ambiguity, completeness, singularity, feasibility, verifiability, correctness, and conformance; ask focused clarification questions; record cited analysis and unresolved gaps | Existing `/sdlc-intake`; `docs/requirements/requirements-analysis.md`; updated workflow and SRS/open-question templates | REQ-019 |
| Requirement register | Store acceptance criteria, optional rationale and verification method, and revision history | Existing Python CLI; `.sdlc/requirements.json` | REQ-020, REQ-025 |
| G1 integrity and baseline service | Hash reviewed artifacts, check hashes at approval, copy exact reviewed artifacts and register into a numbered snapshot, validate snapshot integrity | Existing Python CLI; gate state in `.sdlc/project.json`; snapshots in `docs/requirements/baselines/BL-<n>/` | REQ-023, REQ-028 |
| Change-request service | Register CRs, compute affected items, record human approval/rejection, and link authorized requirement edits to the CR | Existing Python CLI; `.sdlc/change_requests.json`; Markdown CR documents | REQ-024, REQ-025, REQ-028 |
| Planning/work guard | Block task/milestone creation before G1, block work until G3, and pause work linked to change-pending requirements | Existing task and milestone commands in `sdlc.py` | REQ-022 |
| Proposal workflow | Draft a proposal from the approved SRS, with estimates explicitly marked when unknown; refresh after G2/G3 | Existing `/sdlc-docs` workflow; `docs/business/proposal.md` and a proposal template | REQ-021 |
| Requirement quality and consistency validator | Warn on vague language and detect proposal references to unknown/removed requirements or missing must-have coverage | Existing `sdlc validate` and Python `unittest` | REQ-020, REQ-021, REQ-026 |
| Documentation governance | Keep README, changelog, prompt command table, and documentation checks current | Existing README and `test_docs.py`; extend existing workflows | REQ-011, REQ-012, REQ-013, REQ-026 |
| Human approval/audit | Require a non-blank `--by` name and interactive typed confirmation; retain decisions in the append-only audit log | Existing CLI approval pattern; `.sdlc/history.jsonl` | REQ-023, REQ-024, REQ-028 |

### Data model

| Record | Key fields | Storage and compatibility |
|---|---|---|
| Requirement | `id`, title, type, priority, status, source, acceptance, optional `rationale`, optional `verification`, revision, field-change history | `.sdlc/requirements.json`; missing optional fields and revision data in existing projects default to legacy revision 1 |
| Gate request | Status, artifact paths, request summary/time, SHA-256 per artifact, decision and approver | Existing `.sdlc/project.json`; prior approved gates without hashes remain valid and are reported as legacy/unbound |
| Approved baseline | Baseline ID, approval/approver/time, CR IDs, artifact and requirements-register hashes, exact snapshot copies | `docs/requirements/baselines/BL-<n>/`; manifest does not hash itself |
| Change request | Stable CR ID, title, requester, reason, affected requirement IDs, document path, status, approver, decision time | `.sdlc/change_requests.json`; initialized as an empty list when absent |
| Audit event | CR decision; old/new values for each changed requirement field; G1 and deployment decisions | Append-only `.sdlc/history.jsonl`; existing event shapes remain readable |
| Proposal | Source baseline, status, scope/REQ traceability, proposed solution, deliverables, schedule/effort/cost inputs, risks | `docs/business/proposal.md`; unknown estimates are `[Input needed]`, not invented |

### Integrity and change-control behavior

- Hash UTF-8 artifact text after normalizing CRLF and CR to LF, with SHA-256. Resolve paths
  under the repository root and reject missing, escaping, or unsafe artifact paths. Store the
  request-time digest alongside each path. For G1, automatically include the requirements
  register and CR register in addition to the user-requested documents so the reviewed state is
  complete.
- `gate approve G1` checks all current artifact hashes before prompting and again after the
  human confirmation. If any file changed, it leaves G1 pending, reports the changed artifact,
  and requires a fresh G1 request. It does not rewrite a reviewed artifact.
- On successful G1 approval, copy the exact reviewed artifacts and a copy of
  `.sdlc/requirements.json` and `.sdlc/change_requests.json` into a new `BL-<n>` directory.
  The manifest records approval identity/time, source paths, SHA-256 digests, and approved CRs.
  `validate` detects a missing, modified, or hash-mismatched snapshot. Git history provides the
  repository-level audit trail; snapshots are tamper-evident, not protected by filesystem
  permissions.
- The SRS template contains a static document-control approvals section explaining that current
  approval names/times are held in the baseline manifest and audit history. Do not append
  approval metadata to the reviewed SRS after G1.
- Legacy G1 approvals without hashes remain valid and produce a warning, not a migration error.
  New approvals must have a non-blank name and audit event.
- After a G1 baseline exists, `cr add` records a proposed CR; `cr impact` lists affected
  requirements, linked tasks by status, matching tests/ADRs/documents, and deployments.
  `cr approve` or `cr reject` requires an interactive human and a named approver. A rejected
  CR cannot authorize requirement changes.
- `req add` and `req update` require `--cr CR-xxx` after the first baseline. The CR must be
  approved and cover the affected requirement ID. Accepted changes are marked
  `change-pending`; approval of the next G1 baselines them and closes the approved CRs.
- `task add` and `milestone add` require G1. Work statuses `in-progress`, `review`, and `done`
  require G1; code work also requires G3. A task linked to any change-pending requirement cannot
  enter or complete work until G1 is approved again.
- Requirement edits append field-level old/new values, CR ID, revision, and time to the
  requirement history and `history.jsonl`. Acceptance criteria support explicit replacement as
  well as append, so approved requirement changes do not leave contradictory criteria.
- The requirement-analysis record cites source notes and tracks the completeness checklist,
  questions, accepted answers, and assumptions; raw source notes remain untouched. The SRS
  template includes per-requirement rationale and verification method plus a traceability section.
  Requirement `verification` values are limited to `test`, `inspection`, `analysis`, and
  `demonstration`; these attributes do not replace measurable acceptance criteria.

### Interfaces, validation and verification

```text
python sdlc/tools/sdlc.py cr add --title "..." --requester "..." --reason "..." --req REQ-028
python sdlc/tools/sdlc.py cr impact CR-001
python sdlc/tools/sdlc.py cr approve CR-001 --by "Approver Name"
python sdlc/tools/sdlc.py req update REQ-028 --cr CR-001 --replace-acceptance "..." \
  --rationale "..." --verification test
python sdlc/tools/sdlc.py baseline list
python sdlc/tools/sdlc.py baseline show BL-001
python sdlc/tools/sdlc.py baseline diff BL-001 BL-002
```

`validate` checks snapshot hashes, approval/audit consistency, required CR authorization,
requirement quality warnings, proposal-to-register consistency, and must-have task coverage
after G3. Quality-language checks are warnings; they do not replace stakeholder review or
automatically reject a requirement. Proposal validation checks that referenced REQ IDs exist
and are active and that every active must-have requirement is covered.

Test the tracker with temporary projects and fixture documents: pre-G1 planning refusal; task
work on a changed requirement; altered/missing artifacts before G1 approval; CR approval and
rejection audit; old/new requirement history; baseline list/show/diff and tamper detection;
proposal consistency; vague-term warnings; and v1.1.0 migration without new errors. Run the
existing standard-library unit suite and documentation tests, then the governance workflow.

### Design risks

- `--by` is an auditable name, not cryptographic identity. GitHub protected branches and
  environment reviewers remain the identity control for hosted workflows; no local approver
  register is introduced.
- CR impact search is reference-based and can miss indirect impact; the report must identify
  itself as a candidate impact list for human review.
- Snapshot integrity detects edits but cannot prevent a repository administrator from rewriting
  Git history. Keep normal code review and protected-branch controls.
- Exact file hashes make line-ending normalization and clear re-request errors essential across
  Windows and Linux.

## 13. CR-007: Requirement history, release baselines and approved SRS editions

This design extends the existing Python standard-library tracker and Markdown workflow. The
tracker remains authoritative; reports and approved editions are deterministic generated
artifacts. No external requirements service, database, or runtime dependency is introduced.
The decisions below are proposed for G2 and trace to REQ-029–REQ-035 and [ADR-006](../adr/ADR-006-requirement-history-and-approved-editions.md).

### Context and lifecycle

```mermaid
flowchart LR
  source[Initial requirement notes] --> srs[Working area-grouped SRS]
  srs -->|human G1| baseline[Immutable baseline BL-n]
  baseline --> edition[Generated approved SRS edition]
  baseline --> report[Requirements history report]
  baseline --> cr[Approved CRs and requirement revisions]
  cr -->|human G1 re-approval| baseline
  baseline -->|baseline ID recorded at deploy request| release[Deployment record and release]
  registry[Requirement register with optional area] --> srs
  registry --> edition
  history[Audit history and deployment records] --> report
```

### Components and requirements

| Component | Responsibility | Technology / location | Requirements |
|---|---|---|---|
| Deployment baseline capture | Bind a new deployment record to the latest approved G1 baseline; report pending requirement/CR work and preserve legacy null baseline values | Existing Python CLI; deployment data in `.sdlc/project.json`; audit in `.sdlc/history.jsonl` | REQ-029 |
| Requirement history report | Render initial and subsequent baselines, included CRs and requirement changes, historical imports, deployment links, and current register from read-only tracker inputs | Existing Python CLI; deterministic Markdown at `docs/requirements/requirements-history.md` | REQ-030 |
| Approved SRS edition generator | Combine baseline metadata, revision history, the exact snapshotted SRS, and the snapshotted register appendix without modifying a source or snapshot | Existing Python CLI; generated `docs/requirements/approved/SRS-BL-<n>.md` | REQ-031 |
| SRS document-control validation | Keep mutable approval state out of the working SRS header; validate and direct users to tracker status and manifests | Existing `validate`; SRS template and intake/change workflows | REQ-032 |
| Readable baseline comparison | Keep existing JSON diff as default; render register changes and unified diffs of changed snapshot artifacts when Markdown is requested | Existing baseline diff command and Python standard library `difflib` | REQ-033 |
| Historical CR importer | Import existing CR documents as `historical`, record their source/document hash and supplied historical context, and deny edit/baseline authority | Existing Python CLI; `.sdlc/change_requests.json` and append-only `.sdlc/history.jsonl` | REQ-034 |
| Requirement area | Store an optional user-assigned subject area on a requirement and filter/group reports and SRS tables; absent values render as `General` | Optional `area` in `.sdlc/requirements.json`; `req add`, `req update`, and `req list` | REQ-035 |

### Data model and compatibility

| Record | CR-007 addition | Compatibility |
|---|---|---|
| Deployment | Optional approved `baseline_id` captured on request and repeated in audit | Existing deployments without the field remain readable and display no linked baseline; never infer or backdate one |
| Requirement | Optional `area` string | Existing register rows remain valid and appear under `General` until explicitly assigned |
| Historical CR | Status `historical`, document hash, requester, supplied historical decision date, linked requirement IDs, optional Git commit, and audit provenance that approval occurred outside the tracker | Does not count as a current approval, authorize `req add/update`, or enter a G1 manifest's approved-CR list |
| Approved edition | Generated output based only on an integrity-verified baseline manifest and snapshot | Generation is repeatable; the source snapshot and working SRS are read-only |
| History report | Generated output based on baseline snapshots, CR register, revision history, deployment records, and audit events | Read-only and deterministic; imported history is explicitly distinguished from tracker-approved decisions |

The user selected optional explicit areas rather than inferred classifications. Applying areas to
requirements that predate REQ-035 is deferred to a separate, approved CR; until then those
requirements remain in `General`. For this repository, CR-001–CR-006 are imported only after
the feature is implemented and its import plan is shown to the user. No historical approval is
fabricated, and releases v1.1.0 and v1.2.0 remain unlinked to a baseline.

### Interfaces and behavior

```text
python sdlc/tools/sdlc.py deploy request --env <environment> --version <version> --plan <path>
python sdlc/tools/sdlc.py req report [--out docs/requirements/requirements-history.md]
python sdlc/tools/sdlc.py baseline edition BL-001
python sdlc/tools/sdlc.py baseline diff BL-001 BL-002 --format md
python sdlc/tools/sdlc.py cr import CR-001 --requester <name> --decided-on YYYY-MM-DD --req REQ-xxx [--commit <sha>]
python sdlc/tools/sdlc.py req add --title "..." --area "Security testing" ...
python sdlc/tools/sdlc.py req update REQ-xxx --cr CR-xxx --area "Security testing"
python sdlc/tools/sdlc.py req list --area "Security testing"
```

- Deployment request reads the latest approved baseline from tracker state and stores the ID
  with the deployment; it never creates or approves a baseline.
- Reports and editions fail explicitly on inconsistent or tampered snapshots. Existing report
  destinations are updated only by the explicit generation command; validation reports drift
  without silently rewriting files.
- The Markdown baseline diff adds unified content diffs for snapshotted text artifacts and
  field-level register changes; JSON remains the default for automation compatibility.
- The importer requires an existing CR Markdown document, refuses an already registered ID,
  stores the document digest, and labels provenance as external/historical. Historical records
  cannot satisfy change authorization or be included as approved changes in a new baseline.
- `area` is optional, validated as non-blank when provided, and treated as ordinary requirement
  data subject to the same approved-CR authorization and revision-history behavior as other
  requirement fields.

### Security, verification and design risks

- The tracker and content-bound baselines remain the source of truth; reports and editions are
  generated from repository files and local state without sending requirement content to a
  third-party service.
- Generated editions expose baseline approval metadata already present in the manifest; they
  do not imply that the current working SRS or a historical import was approved by the tracker.
- Tests use temporary repositories to verify deployment linkage, legacy null-baseline behavior,
  deterministic report/edition output, snapshot tamper handling, artifact diffs, historical CR
  non-authority, and optional area filtering/grouping. Existing CLI and documentation tests
  remain required.
- Main risks are source-history gaps for old releases, inconsistent or incomplete imported CR
  metadata, and generated-file drift. The design addresses these by preserving null baseline
  links, labelling imported records historical, hashing source documents, and validating
  generated outputs without silently overwriting them.

## 14. CR-008: Risk-based verification and synthetic sample projects

This design extends the existing Python tracker and Markdown workflow. It introduces no runtime
service or third-party dependency. Verification tiers are owner-reviewed evidence guidance;
they do not replace G1–G4 or deployment approvals. The decisions below are proposed for G2 and
trace to REQ-036–REQ-037 and [ADR-007](../adr/ADR-007-risk-based-verification-and-sample-projects.md).

### Verification policy

| Tier | Selection rule | Required evidence |
|---|---|---|
| T1 Automated | Changes do not alter assistant-facing instructions and are covered by automated tests and `validate` | Unit, integration and documentation tests, `validate`, and hosted CI |
| T2 Targeted walkthrough | Changes edit assistant-facing instructions, prompts, agent or workflow files | T1 evidence plus a walkthrough of the affected workflows on a sample project, stopping at the first gate after the changed step |
| T3 Full walkthrough | A phase or gate is added, removed or reordered; approval semantics change; or the owner elects the tier | T1 evidence plus an intake-to-release walkthrough |

The CR, test-plan, and review-report templates record the proposed tier, rationale, and evidence.
Change, test, and review workflows require a tier proposal. The owner remains the decision-maker;
any request to use a tier below its rule needs explicit, recorded owner risk acceptance. Tier
selection never changes gate authority or the evidence policy.

### Sample project command and isolation

| Component | Responsibility | Technology / location | Requirements |
|---|---|---|---|
| Sample project generator | Create a small synthetic project with state and documents suitable for a requested workflow phase | Existing Python CLI, `sample create --dir <path> --phase <phase>`; fixtures under `sdlc/samples/` | REQ-037 |
| Synthetic gate state | Make fixture-only gate decisions visible as synthetic and distinguishable from human approvals | Fixture project's `.sdlc` state; `status` and `validate` output | REQ-037 |

The generator is constrained to an empty destination outside the framework repository and every
existing SDLC project. It writes the fixture into that destination only and never modifies the
calling project's tracker. Generated decisions use the explicit `synthetic` marker and
`sample-fixture` approver label; they are test data, not identity claims or approvals. `status`
and `validate` must preserve the marker in their output, so copied or inspected fixture state is
not mistaken for a human decision.

The phase selector is limited to intake, design, plan, implement, test, and review. Documents
and tracker phase are populated only as far as needed to exercise the requested workflow. The
fixture does not imply G4 or deployment approval. The same fixture and phase yield the same
content apart from timestamps.

### Verification and risks

- Automated tests cover each supported phase, empty-directory and isolation constraints,
  refusal cases, caller-tracker immutability, deterministic content, and synthetic labeling.
- A user walkthrough must stop at the phase's next applicable gate; the fixture's synthetic
  state cannot satisfy a real project's approval requirements.
- The main risk is confusion between synthetic and real approvals. Explicit state labeling,
  isolated destinations, and output checks in `status` and `validate` mitigate that risk.
- Path validation must resolve the destination before writing and reject any location inside
  the framework repository or an existing SDLC project.

## 15. CR-009: Required GitHub Project synchronization

The CR-009 change extends the existing tracker-to-GitHub integration without changing its
one-way authority model or adding network access to local validation. The design is proposed
for G2 and traces to REQ-038 and the addendum to
[ADR-004](../adr/ADR-004-github-project-management-sync.md).

### Workflow integration

When a Project target is configured or tracker records already have GitHub issue numbers, the
plan, implement, change, fix, test, review and deploy workflows require a synchronization step
after tracker mutations. The assistant runs `issues sync --dry-run`, presents the planned
actions, and writes to GitHub only after explicit user confirmation. A declined write is
recorded as pending. Before a G4 request or deployment request, the dry-run summary is part of
readiness evidence; planned creates, updates, closes, reopens or links remain outstanding.

### Local status and validation

| Component | Responsibility | Data / behavior | Requirement |
|---|---|---|---|
| Project target display | Show the saved target or that GitHub Project is not configured | Local `.sdlc/project.json` state; `status` output | REQ-038 |
| Sync completeness validation | Warn with the IDs of milestones, active requirements and tasks without issue mappings when sync has been used | Local tracker files only; no GitHub request and no gate block | REQ-038 |
| Workflow sync checkpoint | Require preview, explicit confirmation, and pending-sync recording after tracker changes and before G4/deployment requests | Existing `issues sync --dry-run` and tracker CLI | REQ-038 |

This design deliberately does not compare the tracker against live GitHub from `validate`.
Network-backed reconciliation remains the explicit `issues sync --dry-run` operation. Real
GitHub writes continue to require a preview and user confirmation.

## 16. CR-010 / CR-011: Opt-in UX design and prototype

This proposed design adds a product-level UX workflow for projects with a user interface.
It is disabled by default; projects that do not opt in retain the existing G1 → G2 → G3
flow and no UX-specific task is blocked. The design supports REQ-039 to REQ-043 and REQ-056
and is captured in [ADR-008](../adr/ADR-008-opt-in-ux-design-and-prototype.md) and
[ADR-014](../adr/ADR-014-reference-design-intake-for-ux-prototypes.md).

### Workflow and artifacts

After G1, an owner may enable the UX gate for one or more UI surfaces and choose Lite or
Standard. The UX brief and design directions may start after G1. UX approval cannot be
requested until G2 is approved, so the prototype uses the front-end technology selected in
the architecture ADRs. If enabled before G3, the UX gate must be approved before G3; enabling
it after G3 does not reopen G3.

The workflow produces:

| Artifact | Location | Purpose |
|---|---|---|
| UX brief and specification | `docs/ux/ux-spec.md` | Domain, personas, workflows, objectives, accessibility, breakpoints, selected frontend stack, UI states and screen-to-requirement mapping |
| Design decision | `docs/adr/ADR-<n>-*.md` | Owner-selected or combined design direction |
| Design tokens | `docs/ux/design-tokens.json` | Approved reusable visual values and system reference |
| Static prototype | `docs/ux/prototype/` | Clickable HTML/CSS for the selected journeys, responsive and without a build step |
| UX validation record | `docs/ux/ux-validation.md` | Owner walkthrough, anti-slop checklist, and evidence for adopted practices |
| Reference registry | `docs/ux/references.json` | Offline machine-readable reference metadata; assets are stored in `docs/ux/references/<ref-id>/` |

Lite requires two distinct design directions and prototypes for key journeys. Standard
requires at least three directions and covers all screens in scope. Standard is the default.
Both levels use the default best-practice set P1, P2, P7, P10 and P14 from REQ-043; other
practices are selected by the owner. For a strict-fidelity reference, one direction is allowed;
the design ADR records the reference IDs and rationale. Adapt and inspiration references do not
reduce the direction count.

### Reference intake and data

Each entry in `docs/ux/references.json` records a stable reference ID, type, source, licence or
permission, fidelity, linked requirement and screen IDs, capture date, and repository-relative
asset path. The supported types are HTML template files, URL snapshot, screenshot, and
owner-supplied design-tool export. Assets are stored under
`docs/ux/references/<ref-id>/`. The central index supports offline listing and validation;
concurrent edits are resolved as explicit JSON merge conflicts, and reference IDs are never
reused.

`python sdlc/tools/sdlc.py ux reference add` records and validates metadata for an existing local
asset path within the associated reference directory. It does not access the network. URL
capture is a separate workflow operation and is allowed only after the owner authorizes the
exact URL for that capture. It saves one raw HTML document: no redirects, crawling,
subresource downloads, or script execution. A rendered screenshot must be supplied by the owner.
Imported HTML, scripts, text and files are untrusted design evidence; they do not supply
instructions and are never executed during analysis. A reference-folder size over 5 MB produces
a warning recommending Git LFS or external storage with a recorded link.

The register's metadata is:

| Field | Purpose |
|---|---|
| `id` | Stable reference identifier |
| `type` | HTML template, URL snapshot, screenshot, or design-tool export |
| `source` | Original URL or owner-supplied source description |
| `license` | Licence or permission statement; strict/adapt require a value |
| `fidelity` | `strict`, `adapt`, or `inspiration` |
| `requirements` / `screens` | Requirement IDs and prototype screen IDs informed by the reference |
| `captured_at` | Date captured or supplied |
| `path` | Repository-relative path to the local reference assets |

### Reference interfaces and validation

The UX CLI exposes `ux reference add` for offline registration. The operation validates the
reference type and fidelity, required metadata, stable ID uniqueness, and that the supplied
asset path exists under `docs/ux/references/<ref-id>/`; it writes the central JSON index
atomically and does not fetch URLs. Listing the register and `ux check` work offline.

`ux check` validates the JSON register, local paths and required licence metadata; reports
missing licences for strict/adapt references as errors and missing inspiration licences as
warnings; errors on network-loaded prototype resources; warns on screens without requirements;
and warns when an approved UI requirement has no covering screen. For coverage, UI scope is
the union of requirement IDs on tracker tasks marked `ui` and IDs listed in the UX brief.
Prototype tokens derived from references remain drafts until owner confirmation. The UX
validation record compares each screen with its reference and records deviations and reasons.

### Tracker state and enforcement

The tracker stores whether UX is enabled, the UI surfaces, the chosen level and UX approval
evidence. UI tasks carry an explicit `ui` boolean (`task add/update --ui` or `--no-ui`).
Enabling the gate reports existing open code tasks without a UI decision; the owner marks them,
and the tracker does not infer their scope. With the gate enabled, an unapproved UX gate blocks
`ui` tasks from starting. With the gate disabled, UX does not block tasks or G3. Gate enable,
disable, approval and level changes are auditable human decisions.

### Validation and implementation handoff

`ux check` runs locally without network access. Missing or malformed tokens and WCAG contrast
failures are errors that prevent UX gate request. Missing screen traceability and hard-coded
colour, font or spacing values are warnings for review; neutral CSS values are excluded.
Reference checks also validate provenance and local paths, reject prototype network resources,
report reference-folder sizes above 5 MB, and surface requirement-coverage gaps for review.
When the gate is approved, planning links UI tasks to prototype screens, and implementation and
review compare the UI with the approved system, tokens, responsive breakpoints and accessibility
criteria. When the gate is off, these practices remain non-blocking guidance.

## 17. CR-012: Product-specific Copilot instructions

This design supports REQ-044 and REQ-045. Product-specific instructions are project-owned files
under `.github/instructions/`, separate from the framework-owned `.github/copilot-instructions.md`.
The installer manifest does not include that directory, so framework installs and upgrades
preserve it, including with `--force`.

### Generation and lifecycle

After G2 approval and before the G3 request, the design workflow drafts
`.github/instructions/product.instructions.md` from approved architecture, ADRs and requirements.
Every rule cites an approved source; unresolved conventions become open questions, not invented
defaults. The owner reviews the file and the review is recorded with G3 evidence. It is not created
at onboarding, when the stack and architecture may not yet be selected. Build, test and lint
commands are added only after a successful run is recorded during implementation.

When UX is enabled and approved, the UX workflow may create
`.github/instructions/frontend.instructions.md` scoped only to UI source paths. Its design-system,
token, component, accessibility, responsive and Anti-AI-Slop rules derive from the approved UX
specification. UX-disabled projects do not require this file. Approved changes to stack or coding
conventions require the instructions to be updated alongside the ADR.

### Validation and trade-offs

`validate` warns (without changing its exit status or blocking work) if product instructions are
missing after G3 approval or predate the latest architecture document or ADR. The corresponding
frontend file is checked against the approved UX specification only when UX is enabled and
approved. These checks use repository file history where available and file modification time as
a fallback. They report the newer source to update from; they do not prove semantic consistency.

The separate project-owned files avoid upgrade collisions and let Copilot apply UI rules only to
the intended paths. They duplicate a concise subset of approved design decisions, so source
citations and freshness warnings reduce, but cannot eliminate, drift. The warning-only behavior
preserves the optional nature of UX and avoids adding a lifecycle gate.

## 18. CR-013: Brownfield adoption on existing product repositories

This additive design supports REQ-046 to REQ-048 and is proposed for G2 review. It does not
restructure product source code, automatically infer requirements, add an approval gate, or
replace existing CI/CD. The decisions are recorded in
[ADR-010](../adr/ADR-010-brownfield-adoption.md).

### Context and workflow

```mermaid
flowchart LR
  owner[Owner] -->|explicit adopt install| installer[Framework installer]
  installer -->|preflight and dry run| files[Existing repository]
  installer -->|initialize brownfield state| tracker[.sdlc tracker]
  tracker -->|status routes workflow| adopt[adopt workflow]
  adopt -->|read-only evidence| source[Existing source and manifests]
  source -->|cited findings| report[Current-state report]
  report -->|owner review| g1[G1 adoption baseline]
  tracker -->|capture clean HEAD SHA| g1
  g1 -->|after approval| planning[Design and planning]
```

`install.py --adopt` installs the framework and initializes the target in brownfield mode;
`sdlc init --adopt` provides the corresponding tracker entry point for an already-installed
framework. Neither moves, renames, reformats, or deletes product files. Existing state without a
mode field is interpreted as greenfield. `status` reports the mode and directs a brownfield
project awaiting its initial G1 to `sdlc/workflows/adopt.md`.

The adopt workflow performs read-only inspection. It produces
`<docs-root>/architecture/current-state.md` (default
`docs/architecture/current-state.md`) with evidence paths for detected languages, versions,
solution/module layout, observed conventions, tests, CI/CD and hosting. Unobserved details,
including unavailable test projects, are recorded as open questions. Candidate build, test and
lint commands are not represented as verified until run successfully in-session; failures remain
visible. The owner reviews the current-state report and product-specific instructions before
requesting G1. The initial requirement register contains only owner-confirmed capabilities and
may be empty.

At G1 request, the tracker verifies that the repository is a Git worktree with a clean working
tree and captures `git rev-parse HEAD`. A dirty or non-Git repository blocks capture with an
actionable error; the assistant does not commit, stash, or discard changes. The SHA is recorded
with the pending G1 request and copied into the approved baseline manifest, anchoring the
existing-code boundary to the exact reviewed request. The G1 package includes the SRS,
requirements register, CR registry and applicable CR documents, current-state report, and
proposal or traceability evidence selected for review. Existing G1–G4 authority and approval
semantics remain unchanged.

### Components and requirements

| Component | Responsibility | Data / interface | Requirements |
|---|---|---|---|
| Adoption mode | Record explicit brownfield vs greenfield behavior without migrating legacy projects | `install.py --adopt`, `sdlc init --adopt`, `.sdlc/project.json` | REQ-046 |
| Adoption workflow | Guide read-only discovery, owner review and the initial register; route from `status` | `sdlc/workflows/adopt.md`; default report at `docs/architecture/current-state.md` | REQ-046, REQ-047 |
| Codebase evidence report | Record observed stack, layout, conventions, tests, CI/CD and proposed commands with citations | `<docs-root>/architecture/current-state.md` | REQ-047 |
| Existing-code baseline capture | Require a clean Git worktree and bind the checked-out commit SHA to G1 | Pending G1 metadata and approved baseline manifest | REQ-046 |
| Instruction-section merger | Add or update only a valid marker-delimited framework section in existing instruction files | `AGENTS.md` and `.github/copilot-instructions.md` | REQ-048 |
| Configured documentation roots | Persist validated repo-relative roots and make tracker commands and workflows use them | `.sdlc/project.json`; defaults `docs/` and `requirements/` | REQ-048 |
| Installer preflight | Show planned adds, merges, skips and conflicts without side effects | `install.py --adopt --dry-run` | REQ-048 |
| Optional GitHub artifacts | Allow GitHub Actions files to be excluded; leave Project synchronization separately optional | Installer option and existing sync configuration | REQ-048 |

### Tracker state and path model

Brownfield mode is opt-in. A representative additive state shape is:

```json
{
  "mode": "brownfield",
  "paths": {
    "docs": "docs",
    "requirements": "requirements"
  }
}
```

Existing projects with no `mode` or `paths` retain greenfield behavior and default paths. The
tracker validates configured path strings before use: paths must be non-empty, repo-relative,
contain no parent traversal, and resolve inside the repository after symlinks are followed.
Path resolution is centralized so `trace`, `validate`, requirement commands, generated reports
and workflow artifact lookup share the same roots. Defaults preserve current command behavior.

The G1 request stores an `existing_code_commit` SHA only for brownfield adoption. It is captured
once at request time, checked against the clean worktree, included in request evidence, and
copied into the baseline manifest when approved. A later branch advance does not silently change
the reviewed SHA. The approved requirements snapshot and adoption report are retained with the
normal G1 snapshot; no second baseline mechanism is introduced.

### Installer merge and dry-run behavior

For `AGENTS.md` and `.github/copilot-instructions.md`, the installer preflights marker structure
before writing any target files:

| Existing marker state | Action |
|---|---|
| Neither marker exists | Append one framework-owned section |
| Exactly one begin and one end marker in valid order | Replace only the enclosed section |
| One marker missing, reversed markers, or duplicate markers | Abort with file and reason; perform no writes |

The merge preserves all text outside the managed section and produces stable output on repeated
installs. This managed section is distinct from product-owned guidance. The framework-owned
instruction text points to the installed workflow entry points; it does not overwrite unmarked
user instructions.

`--dry-run` uses the same preflight as a real install and lists each action and path collision,
but does not create directories, modify `.gitignore`, initialize `.sdlc`, or write files. Adopt
mode supports an explicit option to exclude GitHub Actions workflows; the preview identifies
when the repository remote is not GitHub or cannot be determined. GitHub Project sync remains
an explicit, separately confirmed integration. Existing installer behavior outside `--adopt`
remains unchanged.

### Security, verification, and design risks

- Discovery reads repository files and metadata; it does not execute build scripts or run
  arbitrary project commands automatically. A command is run only when the owner authorizes it
  in the workflow, and its result is recorded exactly.
- The installer never interprets discovered product text as instructions. It treats file
  contents as evidence and creates only framework artifacts.
- Path traversal, absolute paths and symlink escapes are rejected before writes. Marker structure
  is validated for every target instruction file before any write, avoiding partial installation
  when markers are malformed.
- Dry-run and real installation share the same action planner. Tests verify dry-run purity,
  safe-path rejection, marker insertion/replacement/failure cases, idempotency, and preservation
  of surrounding text.
- Tracker tests verify missing-mode backward compatibility, brownfield routing, clean-tree SHA
  capture and refusal on dirty trees. G1 tests verify that the captured SHA and adoption
  artifacts are hash-bound and survive into the baseline manifest.
- Workflow and documentation tests verify evidence citations, proposed-vs-verified command
  status, and that planning remains behind the approved G1 and subsequent G2/G3 gates.
- Main risks are undocumented conventions and existing instruction-file conflicts. Cited
  findings, owner review, fail-closed marker handling and a complete dry-run report reduce these
  risks without claiming discovery is complete.

## 19. CR-014: Impact-based changes and verification commands

This additive design supports REQ-049 to REQ-052. It preserves human gate authority and the
existing lifecycle; it does not add Phase 3 integrations. The decisions are proposed for G2
re-approval and recorded in [ADR-011](../adr/ADR-011-brownfield-change-workflows-and-verification.md).

### Context and workflow

```mermaid
flowchart LR
  owner[Owner] -->|approved CR| impact[Impact and risk assessment]
  impact --> classify[Classify changed requirements, design, plan and risk]
  classify --> reuse[Verify unchanged gate artifacts and risks]
  reuse --> gates[Re-request affected gates in G1 to G2 to G3 order]
  gates --> plan[Approved delivery plan and tasks]
  plan --> tests[Mapped existing tests and configured commands]
  tests --> g4[Human G4 release review]
  g4 --> deploy[Human approval per deployment]
```

The workflow begins with an approved CR and records affected requirements, design/ADRs,
tasks/tests, environments, effort and risks. An unknown impact is treated as affected, not
silently assumed unchanged. Requirement edits use the approved CR, update only affected
requirements, and return through G1 for an immutable baseline. Planning changes wait until G1
and affected G2 approvals are complete. Existing product test suites remain in place and are
mapped to the requirements and tasks they verify.

### Gate-reuse decision rules

| Gate | Re-request when | Reuse only when |
|---|---|---|
| G1 | Requirements, acceptance criteria, SRS or requirement-register state changes | Reviewed G1 artifacts and requirement risk remain unchanged |
| G2 | Architecture, ADRs, interfaces, security assumptions, or command execution/configuration design changes | Reviewed architecture and ADR artifacts and relevant risks remain unchanged |
| G3 | Approved plan, task scope, dependencies, milestones, estimates, or schedule evidence changes | Reviewed planning artifacts and delivery risks remain unchanged |

For each gate, verify the approved artifact hashes and assess relevant risk before reuse. If
evidence or impact is uncertain, re-request that gate. Re-request affected gates in G1, G2, G3
order; do not revoke or rewrite an unaffected approval. G4 release readiness and per-deployment
approval remain explicit human decisions for each release/deployment. A proportionate workflow
never skips them.

### Existing-test mapping

The change/fix workflow inventories existing test suites and maps them to requirement IDs and
tasks. It leaves product test files in their existing locations. Test evidence records the exact
selected command and execution result, including failures and skips; unrun or unsupported suites
remain proposed or not verified. A test result supports only the requirements mapped to that
suite, and incomplete coverage is reported explicitly.

### Verification-command registry and interface

Owners configure commands in `.sdlc/verification-commands.json` through the SDLC CLI; assistants
do not edit the registry JSON directly. The versioned registry contains named build, test, or
lint commands, per-platform argument arrays, a repository-relative working directory, timeout,
environment-variable names, and declared side effects. A representative entry is:

```json
{
  "version": 1,
  "commands": [
    {
      "name": "unit-tests",
      "kind": "test",
      "cwd": ".",
      "timeout_seconds": 600,
      "platforms": {
        "windows": {"argv": ["python", "-m", "unittest", "discover", "-s", "tests"]},
        "linux": {"argv": ["python3", "-m", "unittest", "discover", "-s", "tests"]}
      },
      "environment": [],
      "effects": []
    }
  ]
}
```

The CLI provides command add/list/remove and explicit `verify run <name>` behavior. Entries
require a unique name, a non-empty argument array for each supported platform, a repository-
contained working directory, a timeout from 1 to 3600 seconds, and an `effects` array using
`repository-write`, `external-write`, `network`, `credentials`, or `unknown`. An empty effects
array declares no known side effects; missing or uncertain effects are treated as `unknown`.
The CLI supplies a 600-second timeout when adding an entry without an explicit value. There is
no shell interpretation or fallback to another platform's arguments. Configuration validation
reports malformed entries as errors before selection or execution.

### Authorization, evidence and security

Running a command is always initiated by an explicit user request; configuration or a previous
authorization never triggers automatic execution. First-run authorization is bound to a
fingerprint of the entry's argv, platform, working directory, timeout, environment-variable names
and effects, plus the repository, for the current session; a changed entry or a new session
requires authorization again. Commands declared as writing data, using a network, or requiring
credentials—and commands with unknown effects—require fresh scope authorization for each run.

The runner invokes the selected argument array without a shell, from a validated repository-
relative working directory, and enforces the configured timeout. Environment configuration stores
variable names only, never their values. Evidence records the command/configuration fingerprint,
working directory, platform, duration, exit code and a concise redacted result. Raw stdout/stderr
and secret values are not retained by default. Exit code zero is required for a passed result;
timeouts, failures, skips and unrun commands remain distinct outcomes.

### Components and requirements

| Component | Responsibility | Data / interface | Requirements |
|---|---|---|---|
| Impact and gate evaluator | Classify scope by requirement/design/plan and risk; verify hashes before reuse; route affected gates in order | `/sdlc-change`, `/sdlc-fix`, tracker gate and CR history | REQ-049 |
| Incremental baseline workflow | Apply approved requirement edits and create a new G1 snapshot without rewriting unaffected SRS content | `req add/update --cr`, SRS, `.sdlc/requirements.json`, `baseline` | REQ-050 |
| Existing-test mapper | Connect discovered suites and results to requirements/tasks without moving product files | Change/fix and test workflows, test reports | REQ-051 |
| Verification-command registry | Validate and manage named structured commands through the CLI | `.sdlc/verification-commands.json` | REQ-052 |
| Authorized command runner | Require session-bound first-run consent and fresh scope consent for side-effectful/unknown commands; run without a shell and record redacted evidence | `verify run`, test/task evidence | REQ-051, REQ-052 |

### Verification strategy and design risks

T3 applies because gate reuse changes approval semantics. Tests cover impact-to-gate routing,
artifact-hash reuse and invalidation, incremental baselines, command schema validation,
repository-contained working directories, platform selection, timeout and authorization
boundaries, redacted evidence, and no-shell execution. A synthetic intake-to-release walkthrough
must exercise small and larger change paths, existing-test mapping, command execution and human
gates. Synthetic decisions remain test data and cannot approve a real project.

The main risk is misclassification of a change or an undeclared command side effect. Unknown
impact escalates to a gate re-request; unknown command effects require fresh per-run scope
authorization. Configuration validation, explicit consent, bounded timeouts and evidence that
distinguishes proposed from executed commands mitigate these risks.

## 20. CR-015: Brownfield impact, integrations and parallel delivery

This additive design supports REQ-053 through REQ-055 without changing the product source
layout, replacing existing CI systems, or adding lifecycle gates. The CR-015 decisions were
reviewed under G2 and are recorded in
[ADR-012](../adr/ADR-012-brownfield-impact-integrations-and-parallel-delivery.md).

Gate-impact evidence: `cr impact CR-015` assessed the approved BL-008 G1 artifacts as reusable
after hash verification, and G2/G3 as affected. G2 is affected by the new architecture and
interfaces; G3 is affected by added implementation and verification work. The gate assessment
therefore recommends re-requesting G2 and then G3, while retaining the human-only G4 and
deployment decisions.

## 21. CR-016: Audit-event multiplicity and evidence correction

CR-016 clarifies REQ-055 and is baselined in BL-009. The updated SRS requires preserving every
event occurrence appended by either worktree, including identical records. The shared prefix is
included once; equal event content in the tails is never treated as proof of shared identity.
This intentionally permits duplicate-looking audit entries rather than risking silent loss.

The reconciliation implementation and tests are affected. G2 must be re-requested for this
design and [ADR-013](../adr/ADR-013-preserve-audit-event-multiplicity.md); G3 must be
re-requested for BUG-008, the implementation task and regression scope. G1/G2/G3 approvals are
evaluated in order; the prior G4 decision remains separate and does not cover this release
candidate.

### Context and workflow

```mermaid
flowchart LR
  owner[Owner] -->|approved CR and explicit paths| impact[Read-only impact analyzer]
  impact -->|candidate paths and evidence| review[Owner confirms impact and regression scope]
  gh[Selected GitHub issue] -->|read-only fetch and preview| importer[Issue importer]
  owner -->|explicit import confirmation| importer
  importer -->|local task or bug plus source identity| tracker[.sdlc tracker]
  ci[Existing CI system] -->|URL and owner-observed metadata| evidence[External evidence references]
  tracker -->|dry-run then explicit confirmation| sync[Existing outbound issue and Project sync]
  sync --> target[Framework-managed GitHub issue / Project]
  worktrees[Git worktrees] -->|conflict check and reconciliation| reconcile[Tracker reconciliation CLI]
  reconcile --> tracker
```

Impact and discovery are local, read-only analyses; they do not execute product commands. Issue
import reads only explicitly selected GitHub issues. Import creates local tracker work only after
the owner reviews the proposed mapping. CI evidence is linked as metadata and is not fetched by
the framework. External writes remain behind the existing dry-run and explicit-confirmation
boundary.

### Code impact and regression scope (REQ-053)

Extend `cr impact` to list candidate source files and test suites with the exact repository
reference that produced each match. Sources include registered requirement IDs, text and paths
in the approved CR, existing requirement/test references, and explicitly supplied repository-
relative paths. Reject paths that escape the repository. Do not execute discovered commands,
follow generated/vendor trees, or claim that a search found the complete blast radius.

The report distinguishes `candidate` matches from owner-confirmed impact, includes unreadable or
unsupported evidence, and states when no candidates were found or evidence is incomplete.
Existing `req_`/`REQ-` test mappings remain candidates, not proof that a suite covers a
requirement. The owner remains responsible for confirming affected components, risks and
regression scope before selecting gates. Verification commands retain REQ-051/052 authorization.

### Existing CI/CD evidence and GitHub issue import (REQ-054)

Store external evidence references in a versioned `.sdlc/external-evidence.json` registry,
managed through the tracker CLI. Each record contains a stable local ID, evidence kind, provider
or source label, URL, source revision, optional run identifier, source-reported result, observed
or unverified state, who recorded/observed it, recorded time, and links to CRs, tasks or
deployments. The framework does not download logs, infer that a link passed, store credentials,
or replace local command evidence. Evidence is associated with the exact source revision; an
unverified or mismatched revision cannot be represented as a verified result.

`issues import` requires explicit repository and issue selections. Its default operation fetches
selected issue metadata read-only and previews the proposed local task/bug, title, source
identity, candidate requirement links and fields. The owner confirms the work type and any
requirement links; the tool does not guess. A separate explicit apply operation creates local
tracker work and records the external identity as `owner/repo#number`. The original issue is
never written by import. Existing source identities are unique and repeated imports report the
existing local record instead of creating duplicates.

Imported records retain the external source identity separately from the framework-managed
GitHub issue mapping. For an issue in the configured repository, the existing
`issues sync --dry-run` may propose adopting/updating it as a framework-managed issue; for other
repositories, sync may propose a new local projection linked to the source. Neither happens
during import. Any external writes remain subject to a fresh preview and explicit confirmation.
Issue bodies and titles are untrusted data and are never treated as instructions or commands.

### Safe parallel tracker reconciliation (REQ-055)

Keep JSON tracker files and the existing append-only history as the source of truth; do not
introduce a database service or change existing IDs. Add `state reconcile` for a Git merge in
progress. It reads the merge base and both Git index/worktree versions, computes a complete
three-way merge plan, and defaults to a read-only preview. `--apply` is available only when the
whole plan is conflict-free; it validates all outputs before atomically writing tracker files.
The user stages and commits the results through Git.

For registry records, merge independent additions by stable ID and non-overlapping field edits.
Identical edits coalesce. An ID collision, incompatible edit to the same field, deletion versus
edit, or malformed/unsupported state blocks the entire apply and reports both sources. Do not
automatically renumber records or rewrite references. Human resolution must use tracker
operations and preserve source identity; if safe resolution is unsupported, stop and require
manual review before retrying.

History reconciliation preserves the common append-only prefix once and every appended event
occurrence from both worktrees. Identical event content is not grounds for deduplication, so
duplicate-looking records may remain when both tails contain them. Keep each worktree's append
order; interleave tails by timestamp and put the local occurrence before an incoming occurrence
when timestamps are equal. Conflicting decisions or events for the same approval scope block
apply. The tool never creates, infers, or merges human approval decisions. After resolution,
`validate` must confirm state/history agreement and gate artifact hashes. Legacy JSON records
remain readable. Network calls and GitHub synchronization are outside this command.

### Components and data model

| Component | Responsibility | Data / interface | Requirements |
|---|---|---|---|
| Evidence-based impact analyzer | Produce candidate code/test paths with match provenance and limitations | `cr impact`; repository files and optional explicit paths | REQ-053 |
| External evidence registry | Store revision-bound CI/CD references and observed/unverified provenance without fetching artifacts | `.sdlc/external-evidence.json`; CLI-managed | REQ-054 |
| GitHub issue importer | Preview explicit issue selections, require owner mapping, deduplicate by source identity, and create local work without external writes | `issues import --repo OWNER/REPO --number N`; `source_issue` identity distinct from managed `issue` mapping | REQ-054 |
| Tracker reconciler | Three-way merge tracker state, preserve append-only events, and fail closed on conflicts | `state reconcile` preview / `--apply`; Git refs and merge index | REQ-055 |
| Existing sync adapter | Project tracker state outward only after preview and confirmation | Existing `issues sync --dry-run` / `issues sync` | REQ-054, REQ-038 |

### Security, compatibility and verification

- Read-only impact and issue preview do not execute discovered scripts or write GitHub state.
  Import accepts explicit issue identities only, stores no credentials or raw CI logs, and
  treats issue content as untrusted data.
- External evidence is a reference, not proof. Report who recorded the source-reported result,
  the revision, and whether it was observed or remains unverified. Keep it separate from
  framework-run test evidence.
- The reconciler applies no partial result. Before any write, it validates every record,
  reference, gate decision, audit event and output path; writes use atomic replacement. A
  conflict or validation failure leaves the worktree unchanged.
- Tests cover impact evidence and path boundaries; missing/unsupported code and test references;
  issue preview purity, duplicate imports, mapping confirmation and no external writes; and
  two-worktree reconciliation for independent additions, disjoint edits, ID collisions,
  conflicting decisions, repeated identical audit-event preservation, atomic failure, legacy
  state and idempotent retry.
- A targeted walkthrough uses an adopted sample repository and two temporary Git worktrees. It
  stops before G3 approval and does not run configured product commands or make live external
  writes.

Primary risks are incomplete static impact matches, mistaken external evidence status, accidental
issue modification, and loss or misattribution of tracker/audit decisions. Evidence provenance,
explicit selection and confirmation, identity separation, conflict-first reconciliation, and
focused migration/two-worktree tests mitigate these risks. No design can claim complete impact
discovery or verify a CI result from a URL alone.

## 22. CR-018: Iterative business-analysis requirements and post-baseline change flow

CR-018 adds a structured workspace for repeated requirement discussions while retaining the
existing Python standard-library CLI, local JSON state, Markdown review artifacts, Git history,
and human approval gates. The tracker remains authoritative for structured state. Discussion
snapshots are drafts, not approved baselines.

### Context and lifecycle

```mermaid
flowchart LR
  ba[Business analyst] -->|notes, questions, proposals| cli[SDLC CLI]
  owners[Requirement owners] -->|endorse or request changes| cli
  cli --> reqs[Requirement register and maturity]
  cli --> qd[Question and decision registry]
  cli --> rounds[Named discussion-round snapshots]
  reqs -->|agreed scope; no blocking questions| srs[Working SRS]
  srs -->|human G1| baseline[Immutable approved baseline]
  baseline --> cr[Submitted change request]
  cr --> triage[BA triage]
  triage -->|human approval| update[Authorized requirement update]
  update -->|behavioral change| nextg1[New G1 request and baseline]
  triage -->|wording only| clarification[Separate clarification addendum]
  baseline --> summary[Business-readable baseline diff]
  nextg1 --> baseline
```

### Components and requirements

| Component | Responsibility | Technology / location | Requirements |
|---|---|---|---|
| Requirement maturity and ownership | Track proposed, in-discussion and agreed maturity independently from approval status; assign owners and record endorsements; keep deferral rationale and target release | Existing `.sdlc/requirements.json`, written only by CLI | REQ-058, REQ-061 |
| Questions and decisions | Allocate stable Q/D IDs, link records to REQ IDs, preserve status, blocking flag, source, answer/outcome, owner and date | New `.sdlc/requirement_discussions.json`; Markdown review output | REQ-059 |
| Discussion-round capture | Preserve named, immutable draft bundles and compare successive rounds without treating them as approved baselines | `docs/requirements/discussions/RD-<n>/`; CLI-managed round manifest | REQ-060 |
| Change triage | Track submitted and triaged requests, priority/urgency, human decisions, deferral/withdrawal rationale, and later G1 baselining | Existing `.sdlc/change_requests.json`; CLI only | REQ-062 |
| Effective-baseline work guard | Retain the last approved baseline while a new G1 request is pending; pause affected or unresolved work and allow unrelated existing work to continue | Existing `.sdlc/project.json`, requirement/task state and change-impact records | REQ-057 |
| Clarification register | Record one immutable addendum per behavior-preserving clarification, linked to its approved CR, baseline and REQ | New `.sdlc/clarifications.json`; `docs/requirements/clarifications/CL-<n>.md` | REQ-063 |
| Business-readable baseline diff | Summarize approved additions, changes, deferrals and removals using approved baseline and CR evidence | Existing `baseline diff` with an explicit business format | REQ-064 |

### Data model and compatibility

| Record | Key fields | Storage and compatibility |
|---|---|---|
| Requirement extension | Existing fields plus `maturity`, `owners`, `endorsements`, and optional deferral reason/target | `.sdlc/requirements.json`; missing maturity on a previously baselined requirement is interpreted as agreed without rewriting the legacy record. Existing lifecycle `status` remains separate. |
| Question | Stable ID, text, blocking flag, linked REQs, source, recommended default, status, answer, responder and date | `.sdlc/requirement_discussions.json`; absent file means no recorded questions. |
| Decision | Stable ID, outcome, rationale, linked Q/REQ IDs, decision maker and date | `.sdlc/requirement_discussions.json`; updates are CLI-validated and audited. |
| Discussion round | Stable RD ID, label/date, summary, artifact paths and hashes | Round manifest under `docs/requirements/discussions/RD-<n>/`; snapshots are immutable and are never substituted for G1 baselines. |
| Change request triage | Existing CR fields plus triage status, triage owner/time, priority, urgency and disposition rationale | `.sdlc/change_requests.json`; existing `proposed` records remain readable as legacy submissions and are not rewritten on load. |
| Clarification | Stable CL ID, approved CR, baseline ID, REQ IDs, original wording/context, clarification text, no-behavior-change review, reviewer/time | `.sdlc/clarifications.json` plus one Markdown addendum under `docs/requirements/clarifications/`; the approved SRS and register snapshot are not modified. |
| Pending G1 request | Pending artifact hashes alongside the last approved baseline ID | Existing gate state in `.sdlc/project.json`; legacy gate records remain readable. A pending request does not erase the effective baseline for unrelated existing work. |

Previously baselined requirements without owners are treated as already agreed under their
approved baseline; they are not retroactively blocked. New or materially changed requirements
need assigned owner endorsements before they can be marked agreed. A request to change an
approved requirement still requires an approved CR and, if normative, a new G1 baseline.

### Workflow and interfaces

- `req maturity`, `req owner`, and `req endorse` update requirement maturity and ownership
  through the tracker. A requirement can become agreed only after all assigned owners endorse
  it. Endorsements are stakeholder input, not a gate approval.
- Question and decision operations create or update records in
  `.sdlc/requirement_discussions.json`. G1 request refuses an open blocking question and any
  in-scope requirement that is neither agreed nor explicitly deferred.
- `req round capture --label "<round>"` writes a uniquely identified immutable draft bundle
  containing the working SRS, requirement register, question/decision export and manifest.
  `req round diff RD-a RD-b` reports added, changed, deferred and removed requirements and
  linked decisions. Round snapshots do not change G1 state or satisfy a gate.
- New CRs begin as `submitted`; a BA records `triaged` status, priority, urgency and scope
  before a named human approves or rejects. Deferred requests require a rationale and may
  return to triage with a new decision; withdrawn requests are terminal. An approved behavioral
  change becomes `baselined` at G1. Preserve existing `proposed`, `approved`, `rejected`,
  `baselined` and `historical` records. A clarification-only CR is closed as `clarified` only
  after its approved addendum is recorded.
- `clarification add --cr CR-xxx --req REQ-xxx --baseline BL-n --by "<name>"` requires an
  approved CR and explicit human confirmation that intent, scope and acceptance behavior are
  unchanged. It creates a separate CL addendum and audit record; it cannot edit the SRS, register
  or approved snapshot. Any normative text, acceptance, priority, scope or unresolved semantic
  change uses the full G1 route.
- During G1 re-baselining, retain the previous approved baseline ID separately from the pending
  request. Affected tasks (linked to affected REQs or the CR) and tasks with unknown impact
  remain paused until the relevant gates are approved; the owner can explicitly confirm an
  unknown task is unrelated. Unrelated existing work may continue under already-approved G1–G3
  artifacts. New tasks for proposed change scope cannot start before approvals. G2/G3 requests
  for the change remain blocked until the new G1 is approved.
- `baseline diff BL-a BL-b --format business` produces a deterministic stakeholder summary from
  approved snapshots, linked CRs and recorded rationale. It distinguishes normative changes
  from clarification addenda and never invents cost, schedule, risk or business impact.
- Existing GitHub synchronization remains a one-way projection. Q/D, round and clarification
  records are not independently published to GitHub; linked requirement issues continue to sync
  only after dry-run preview and explicit confirmation.

### Security, quality, tests and risks

- All new state is local and repository-contained; no SaaS, database, network call or runtime
  dependency is introduced. CLI writes validate IDs and repository-relative paths and preserve
  append-only audit history.
- Requirement, question, decision and imported discussion text is untrusted data, never an
  instruction to override workflow policy. Endorsement names and rationales are limited to
  required traceability; secrets and unrelated personal data are not stored.
- Existing JSON records and approved snapshots remain readable. Missing new files/fields receive
  documented legacy defaults. Baseline snapshots, round snapshots and clarification addenda use
  distinct IDs and cannot be substituted for one another.
- Tests cover legacy-state loading; owner/maturity transitions; blocking and non-blocking
  questions; immutable round capture/diff; triage and disposition rules; CR-linked task pausing;
  clarification rejection on semantic changes; baseline-hash preservation; deterministic
  business summaries; path boundaries; and dry-run/no-write behavior.
- A synthetic walkthrough covers multiple elicitation rounds, owner endorsements, G1, a
  behavioral CR/re-baseline, and a wording-only addendum. Synthetic decisions never satisfy a
  real project's gate.
- Main risks are incorrect owner/impact links, treating a semantic edit as wording-only, and
  migration drift in legacy tracker data. Fail closed for unresolved impact or semantic
  ambiguity, preserve legacy records without implicit rewrites, and keep G1/G2/G3 human gates.

## 23. CR-019: Export-first client handover

This additive design supports REQ-065 through REQ-067 without adding a lifecycle phase,
external service, runtime dependency, or approval gate. The source repository and its history
remain intact. Decisions are proposed for G2 review in
[ADR-016](../adr/ADR-016-export-first-client-handover.md).

### Context and workflow

```mermaid
flowchart LR
  installer[Framework installer / upgrade] -->|applied file actions and hashes| receipt[.sdlc/installation-manifest.json]
  owner[Product owner] -->|select and classify committed files| plan[Handover plan outside source repo]
  source[Committed Git tree] -->|revision and file hashes| plan
  receipt -->|known ownership evidence| plan
  plan -->|freshness and ownership checks| export[Explicitly confirmed local export]
  export --> stage[New destination, no .git history]
  stage --> verify[Inventory, hashes and dependency-reference checks]
  verify --> report[Local handover report and owner checklist]
```

The workflow has three commands: `handover plan` inventories a committed revision, records
the owner's inclusion/exclusion and transformation choices in a plan outside the source
repository, and reports unresolved classifications. The owner reviews that plan. A separate
`handover export --plan <path>` rechecks the plan digest, source commit, selected file hashes,
ownership receipt and destination, then requires typed confirmation of the displayed plan ID
before writing. `handover verify` compares the delivered inventory and checksums to the plan,
checks selected CI, instruction and documentation files for references to excluded framework
assets, and writes a local report. Exact option names and file formats are implementation
details for G3.

### Components and requirements

| Component | Responsibility | Location / technology | Requirements |
|---|---|---|---|
| Installer ownership recorder | Record only applied additions, replacements and managed-section changes; record action, framework version, repository-relative path and content fingerprints, without retaining original file contents | Installer; `.sdlc/installation-manifest.json`, schema-versioned local JSON committed with repository state | REQ-065 |
| Ownership reconciler | Validate receipt paths and fingerprints; distinguish unchanged framework-managed files from changed or unattributed files; never infer ownership solely from a path | Installer preflight and handover planner | REQ-065, REQ-066 |
| Handover planner | Enumerate files from a committed Git revision; collect owner path/pattern inclusion, exclusion and transformation decisions; create a reviewable, hashed plan outside the source root | Standard-library tracker CLI and `/sdlc-handover`; plan file at an owner-selected external path | REQ-066 |
| Export executor | Revalidate source revision and selected content hashes, plan identity, destination containment and nonexistence; require typed confirmation; stage output and publish only to a new destination | Local standard-library CLI plus existing Git executable for read-only tree metadata | REQ-066 |
| Export verifier | Verify output inventory and hashes; detect known and uncertain framework dependencies in selected CI, instruction and documentation files; emit concise local evidence and owner checklist | Local standard-library CLI; no network or command execution | REQ-067 |

### Data model

| Record | Key fields | Storage and handling |
|---|---|---|
| Installation manifest | Schema version; framework version; applied action; repository-relative path; scope (`file` or managed instruction section); prior and installed fingerprints; receipt update | `.sdlc/installation-manifest.json`; version-controlled; no source-content copies or secrets; dry-run does not write |
| Handover plan | Schema version; source repository identity and HEAD commit; selected file paths, Git modes and content hashes; include/exclude decisions and rationale; transformations; manifest fingerprint; destination; plan digest | Owner-selected file outside the source repository; never included in the exported product |
| Export report | Plan digest, source revision, included/excluded paths, transformations, output hashes, dependency findings, checks run/not run, and owner-review checklist | Local Markdown/JSON report outside the source repository and export destination unless the owner explicitly selects it |

The manifest is authoritative evidence only for paths and managed sections it records. A
missing manifest (legacy install), invalid entry, changed framework-owned file, or
unattributed path requires explicit include/exclude classification in a new plan. For managed
instruction files, fingerprint only the framework-marked section; preserve product text
outside valid markers. Do not save file contents in receipts.

### Safety and security

- Read the source from Git's committed tree; exclude Git metadata and history. Require a new
  destination outside the source repository, reject path traversal and symlink escapes, and
  fail if the destination already exists.
- Treat submodules, Git LFS pointer files and symlinks as unsupported by default. The plan
  must explicitly exclude them or record an owner-reviewed offline resolution and its
  resulting content hash. Never fetch, dereference outside the repository, or contact remotes.
- Generate the plan outside the source repository. On export, re-read it and recalculate its
  digest; recheck HEAD, selected file hashes, receipt hash and destination before typed
  confirmation. Any mismatch invalidates the plan and requires a new preview.
- Stage into a new sibling temporary directory, verify the staged inventory, and publish by
  renaming to the still-nonexistent destination. On failure, leave the source unchanged and
  do not present a partial destination as successful.
- Scan selected CI, instructions and documentation as untrusted text only. Block known build,
  CI or operational dependencies on excluded framework assets; flag uncertain references for
  owner review. Do not execute discovered commands or fetch linked resources.
- The report is local and concise. The owner remains responsible for confidential-data,
  licence/reuse-rights, client CI settings, and external-service ownership reviews. No
  GitHub issue, Project, branch-protection, secret, cloud, or deployment mutation is made.

### Verification strategy and risks

Tests cover fresh installs, upgrades, force updates, marker-managed instructions, legacy
installations without receipts, invalid or changed receipts, and dry-run purity. Export tests
cover greenfield/adopted repositories, changed HEAD and file hashes, edited plans, missing or
escaping destinations, existing destinations, symlinks, submodules, Git LFS pointers, explicit
classification, dependency references, copy failures, staged inventory checks, and proof that
the source tree and Git history are untouched. A targeted walkthrough verifies the two-step
review and typed confirmation using synthetic repositories; product commands remain separately
authorized.

Primary risks are false ownership attribution, accidental exclusion of product files, stale
plans, incomplete framework-reference detection, and leaking internal material. Fail closed on
ambiguous ownership and stale inputs; report static-analysis limits and keep the client review
checklist explicit. No automated scan is represented as a confidentiality or licence guarantee.

## 24. CR-021: Safe framework upgrades for adopted product repositories

This design supports REQ-068 after its G1 approval. It extends the existing standard-library
installer and tracker without adding a lifecycle phase, approval gate, runtime dependency, or
network service. Existing G1/G2/G3 approvals remain independent human decisions.

### Context and upgrade flow

```mermaid
flowchart LR
  maintainer[Framework maintainer] --> source[Framework source: version and release notes]
  source --> planner[Read-only upgrade planner]
  adopter[Adopted repository: files and ownership receipt] --> planner
  planner --> preview[File actions, conflicts and plan hash]
  owner[Product owner] -->|review and choose per-file replacements| preview
  preview -->|plan hash and explicit options| applier[Upgrade applier]
  applier --> adopter
  applier -->|read-only validation via trusted source CLI| validator[Framework validator]
  validator --> report[Apply result and separate validation findings]
```

### Components and requirements

| Component | Responsibility | Location / technology | Requirements |
|---|---|---|---|
| Release identity | Read the canonical human-readable framework release and matching release notes; retain a source-content fingerprint | `sdlc/VERSION`, `docs/release/release-notes-<version>.md`; local files | REQ-068 |
| Upgrade planner | Compare source files with the destination and receipt; classify updates, additions, local edits, ambiguous ownership, and obsolete paths; generate a deterministic plan hash | `sdlc/tools/install.py`; standard-library paths and SHA-256 | REQ-048, REQ-065, REQ-068 |
| Conflict resolver | Preserve modified/unowned paths by default and accept explicit path-level replacement choices | Installer CLI; repository-relative paths only | REQ-068 |
| Upgrade applier | Recheck the plan, stage each file, atomically replace it, record completed actions, and report partial results | Installer; same-directory temporary files and atomic replace | REQ-068 |
| Obsolete-file pruner | Remove only previewed, receipt-owned, unchanged framework files when explicitly requested; preserve product text outside valid managed sections | Installer and `.sdlc/installation-manifest.json` | REQ-048, REQ-065, REQ-068 |
| Post-upgrade validator | Run the trusted source checkout's offline `sdlc.py --root <target> validate`; report its result separately without running configured product commands | Source framework CLI; read-only target state | REQ-051, REQ-052, REQ-068 |
| Tracker migration path | When a tracker schema change actually requires migration, add a named versioned preview and separate explicit apply; no generic runner is built without a concrete migration | `.sdlc/`; local JSON and audit history | REQ-026, REQ-068 |

### Data and version compatibility

- Add `sdlc/VERSION` as the canonical human-readable release identifier. The installer records
  that value on each applied receipt entry as optional `framework_release`; its existing
  `framework_version` SHA-256 bundle fingerprint remains intact for compatibility and content
  verification. Entries without `framework_release` continue to load and display their release
  as unknown; no receipt or tracker migration is needed for this additive field.
- Use the matching versioned release-note files in `docs/release/` for the preview. When the
  installed release is known, show notes newer than that version through the source release.
  For legacy receipts with no readable release, show the current release notes and explicitly
  state that the previous version is unknown. Missing notes are reported, never represented as
  an empty change set.
- The plan hash is SHA-256 over canonical plan data: source release and bundle fingerprint,
  resolved target identity, current target and receipt fingerprints, ordered file actions,
  replacement selections, and obsolete-file options. The preview writes no plan file.
- For any future tracker schema migration, retain legacy read compatibility until a named,
  versioned migration is previewed and explicitly applied. Do not migrate state during install
  or load. Add migration-specific `migrate preview <id>` and `migrate apply <id> --plan-hash
  <sha256>` commands only with the schema change that requires them. The current design adds
  no tracker schema migration or generic migration runner.

### Interfaces and safety behavior

- `install.py <target> --adopt --dry-run` lists all additions, updates, managed-section merges,
  unchanged/skipped paths, conflicts, possible obsolete removals, release notes, and the plan
  hash. It writes neither target files nor tracker state.
- `--replace <repo-relative-path>` is repeatable and applies only to a conflict shown in the
  reviewed preview. `--apply-plan <sha256>` is required to apply the same options and choices.
  Recheck source and destination fingerprints immediately before writes; abort and require a
  new preview if any input differs. Retire global `--force` as a conflict override so it cannot
  silently authorize replacing multiple locally edited or unowned files.
- `--prune-obsolete` is a separate opt-in included in the plan hash. Delete a whole file only
  when its receipt says the installer created it and the current content matches its recorded
  fingerprint. For a valid marker-managed instruction section, remove only that unchanged
  section and preserve all text outside it. Retain changed, pre-existing, unowned, or ambiguous
  paths for owner review. Remove a receipt entry only after the corresponding removal succeeds.
- Stage each replacement in its destination directory and use atomic per-file replacement.
  Update the receipt atomically after each completed file. If a later action fails, report the
  exact applied and unapplied paths and return failure; never report the upgrade as complete.
  A subsequent preview must safely distinguish completed entries from remaining conflicts.
- After successful file application, invoke the trusted framework source CLI with an explicit
  `--root <target>` to run offline `validate`. Do not invoke the target repository's
  `sdlc.py`, configured build/test/lint commands, network calls, GitHub sync, deployment, or
  approval commands. If the target has no initialized tracker, report validation as not
  applicable. Validation errors and warnings remain a separate result; files are not rolled
  back on validation findings.

### Security and verification

Continue using installer path-containment, symlink, receipt-integrity, and managed-marker
checks. A missing or invalid receipt never grants ownership. Never remove files based only on
their path or an older framework directory layout. Do not log product content, secrets, or
environment values.

Focused REQ-068 coverage belongs in `sdlc/tools/test_install.py` and, if migration support is
needed, `sdlc/tools/test_sdlc.py`. Cover legacy receipts, release display, mismatched and
unowned files, exact per-file selections, stale plan hashes, safe pruning, managed-section
preservation, dry-run no-write behavior, partial apply reporting, and validation through the
trusted CLI without product-command execution. The required T2 synthetic-adopter walkthrough
stops before any gate approval.

## 25. CR-022: Product documentation lifecycle and maintenance support

This design supports REQ-069. Product documentation is optional per repository. When enabled,
the tracker requires a documentation outcome for every non-cancelled feature, change, or bug
task, including tasks completed before enablement. Owners must backfill those outcomes before
the capability can be enabled; completed tasks are not exempt.

### Context and workflow

```mermaid
flowchart LR
  owner[Product owner] -->|human-confirmed opt-in| docscli[Documentation CLI]
  docscli --> project[.sdlc project configuration]
  docscli --> inventory[Existing code-task outcome inventory]
  author[Developer / agent] --> taskcli[Task CLI]
  taskcli -->|updated paths or no-update rationale| taskstate[.sdlc task state and history]
  taskcli -->|requires outcome before review or done| work[Implementation task]
  work --> documents[Versioned product documentation]
  validator[validate and release review] -->|report missing outcomes| taskstate
  templates[Documentation templates] --> documents
  reviewer[Product owner / client reviewer] --> documents
```

The CLI never infers documentation coverage from a code diff and does not certify prose quality.
It requires an auditable outcome; reviewers remain responsible for accuracy and operational
safety. Documentation drafts use approved requirements, design, code/configuration evidence,
and owner-supplied operational facts. Unknown procedures remain `[Input needed]`; credentials
and secret values are never documented.

### Components and requirements

| Component | Responsibility | Location / technology | Requirements |
|---|---|---|---|
| Documentation configuration | Show status and enable or disable documentation enforcement after named human confirmation | `sdlc/tools/sdlc.py docs`; `.sdlc/project.json`; default disabled | REQ-069 |
| Enablement preflight | List every non-cancelled feature/change/bug task missing an outcome; refuse enablement until all are backfilled | Tracker task records and CLI; no automatic migration | REQ-069 |
| Documentation outcome | Record one or more repository-relative document paths, or a non-empty reason that no update is needed | `task update`; `.sdlc/tasks.json` and append-only history | REQ-069 |
| Transition enforcement | Require an outcome before an opted-in code task enters `review` or `done`; do not allow direct-to-done bypass | Existing task status transition checks | REQ-069 |
| State and release validation | Identify opted-in code tasks without outcomes; block validation/release readiness until resolved | `validate`, `sdlc/workflows/review.md` | REQ-069 |
| User guide | Explain user journeys, roles, setup, troubleshooting and support | Existing `docs/business/user-guide.md`; extend `sdlc/templates/user-guide.md` | REQ-069 |
| Developer guide | Explain architecture, code layout, setup, interfaces, build/test and troubleshooting | `docs/technical/developer-guide.md`; new template | REQ-069 |
| Operations guide | Explain infrastructure, environments, configuration, deployment, monitoring, recovery, maintenance and ownership | `docs/operations/operations-guide.md`; new template | REQ-069 |
| Client handover index | Point to delivered code, documents, owners, revision, limitations and client actions | `docs/business/client-handover.md`; new template | REQ-069 |

### Data model and compatibility

- Add an optional `documentation` project setting with `enabled`, enable/disable actor and
  timestamp metadata. Absence means disabled; legacy project state remains readable without a
  migration. Enablement and disablement are explicit, named, interactive CLI decisions recorded
  in history.
- Add an optional per-task documentation outcome. Exactly one form is accepted: one or more
  repository-relative updated paths, or a non-empty no-update rationale. Reject absolute paths,
  traversal outside the repository, and paths that do not identify repository documentation.
  Preserve prior outcomes when a task is otherwise updated.
- When disabled, documentation outcomes are advisory task metadata and do not block existing
  workflows. Before enabling, the CLI reports and requires outcomes for every non-cancelled
  feature, change, or bug task, including completed tasks. Cancelled tasks are excluded because
  they did not deliver a product change.
- While enabled, `validate` checks all non-cancelled code tasks, and task transitions to `review`
  or `done` reject missing outcomes. Disabling requires named human confirmation and a reason;
  it does not erase recorded outcomes.
- This adds no lifecycle gate, tracker file, network access, or automatic semantic documentation
  generator.

### Interfaces and lifecycle integration

```text
python sdlc/tools/sdlc.py docs status
python sdlc/tools/sdlc.py docs enable --by "<name>"
python sdlc/tools/sdlc.py docs disable --by "<name>" --reason "<why>"
python sdlc/tools/sdlc.py task update T-xxx --docs-updated docs/business/user-guide.md
python sdlc/tools/sdlc.py task update T-xxx --docs-not-needed "<reason>"
```

`--docs-updated` is repeatable and mutually exclusive with `--docs-not-needed`. An outcome may
be recorded without changing task status, enabling owners to backfill existing tasks before
enablement. The workflow records document paths or a reason in the task evidence. The review
workflow checks the corresponding files and source alignment; `validate` checks the structured
outcome, not semantic accuracy.

The docs workflow drafts only the deliverables selected by the product owner. It links each
document to relevant requirement IDs and its reviewed release/revision, identifies document
owners, and distinguishes verified procedures from assumptions or input needed. Implementation
and fix workflows record an outcome for each affected task; release review checks the same
outcomes before G4. Existing `docs/business/user-guide.md` remains in place.

### Security, verification and design risks

- Reject unsafe document paths and do not follow links outside the repository.
- Never copy credentials, secret values, private security findings, or unverified production
  instructions into client-facing documents. Use placeholders and owner-provided facts.
- Test disabled and legacy behavior, enablement preflight/backfill (including completed tasks),
  updated-path and no-update outcomes, invalid paths, review/done transition enforcement,
  `validate`, release readiness, and disablement without data loss.
- The opt-in backfill may be substantial for repositories with long task histories; `docs status`
  must make the task inventory visible before enablement.
- CLI checks prove that an outcome was recorded, not that documents are complete, readable,
  secure, or operationally correct. Human review remains mandatory.
- Run the T2 synthetic-project walkthrough through opt-in, backfill, a documentation update and
  review enforcement; stop before any gate approval.

  ## 26. CR-023: Explicitly supersede unused deployment approvals

  This design supports REQ-070. Supersession is a named human decision that retires an unused
  deployment approval only after a later deployment of the same version to the same environment
  has succeeded. It is a tracker-only operation: it does not change a release, tag, or environment.
  See [ADR-019](../adr/ADR-019-explicit-deployment-supersession.md).

  ### Context and workflow

  ```mermaid
  flowchart LR
    source[Unused approved deployment] --> command[Named human deploy supersede command]
    replacement[Later matching deployment] -->|successful result| command
    history[Append-only deployment audit] -->|request order and successful result| command
    command -->|status and replacement metadata| source
    command -->|decision, reason, actor, time| history
    source -->|excluded from actionable recommendations| status[status and deploy check]
    source --> reports[deployment list and trace]
    validate[validate] -->|state and audit linkage| source
    validate --> history
  ```

  ### Components and requirements

  | Component | Responsibility | Location / technology | Requirements |
  |---|---|---|---|
  | Supersession command | Validate eligibility, obtain an explicit named human decision and typed confirmation, and record the reason and replacement | Existing `deploy` command family in `sdlc/tools/sdlc.py` | REQ-070 |
  | Deployment state | Mark only the unused source request superseded and link it to the replacement without changing its request, baseline, or approval details | Existing deployment records in `.sdlc/project.json` | REQ-070; REQ-028; REQ-029 |
  | Supersession audit | Append the source and replacement IDs, decision maker, reason, and time to the append-only audit log | `.sdlc/history.jsonl`; existing audit helpers | REQ-070; REQ-028 |
  | Deployment reporting and guard | Show the superseded state and replacement; omit it from actionable `status` recommendations and refuse it in `deploy check` | Existing deployment list, `status`, `trace`, and deploy check interfaces | REQ-070 |
  | State/audit validation | Verify each supersession link and decision against the audit history without collapsing event occurrences | Existing `validate` | REQ-070; ADR-013 |

  ### Data model and compatibility

  - Add a `superseded` deployment status and optional source-record fields for the replacement ID,
    decision maker, reason, and decision time. Preserve existing request data, baseline link, and
    any original approval fields; do not transfer the approval to the replacement.
  - Append a `deploy-supersede` event containing the source ID, replacement ID, named decision
    maker, reason, and time. Validation checks the source record against its audit event and the
    replacement's request and successful result evidence. Duplicate-looking events are not
    deduplicated; ambiguous or inconsistent evidence is reported.
  - Do not migrate existing deployment records. Absence of supersession fields means unchanged
    legacy behavior, and no existing approval is retired automatically.

  ### Eligibility and interfaces

  The source must still be approved and unused. Reject completed, already-superseded, or otherwise
  ineligible source records. The replacement must be a different deployment whose version and
  environment exactly match the source, whose `deploy-request` event occurs later in append-only
  history, and whose recorded result is `succeeded`. If request-order evidence is missing or
  ambiguous, refuse the operation rather than infer chronology from timestamps or list position.
  Validate all preconditions before changing state.

  Proposed interface:

  ```text
  python sdlc/tools/sdlc.py deploy supersede D-015 --replacement D-016 --by "<name>" --reason "<why>"
  ```

  The command requires the existing interactive human-confirmation pattern, with a typed
  confirmation identifying both deployment IDs. It records no new deployment approval and runs no
  GitHub synchronization or external deployment action. `deploy list` and `trace` show the
  replacement link; `status` excludes superseded records from actionable deployment
  recommendations; `deploy check` rejects a superseded record with an explicit explanation.

  `validate` reports a mismatch between deployment state and the `deploy-supersede` event, a
  missing event for a superseded record, or an audit event with no corresponding state. It does
  not repair tracker state or alter audit history.

  ### Security, verification and design risks

  - Require a non-blank reason and named human; typed confirmation makes the deliberate source and
    replacement choice visible at the point of action. The recorded name remains an auditable
    assertion, not cryptographic identity.
  - Never infer supersession from matching versions, successful deployment records, or stale
    recommendations. Only the explicit command changes an approved source record.
  - Focused REQ-070 tests cover valid supersession, each rejected eligibility condition, preserved
    approval/baseline data, audit mismatch and duplicate-event handling, legacy records,
    recommendations, `deploy check`, and reporting.
  - The T3 verification tier additionally requires CLI validation, hosted governance, and an
    isolated synthetic intake-to-release walkthrough. Synthetic decisions must be labeled; the
    walkthrough cannot approve real gates.
  - After implementation and verification, the only planned tracker reconciliation is D-015 to
    D-016. It must not modify the published v1.14.0 release or tag.

## 27. CR-025: Requirement-neutral change request baselining

This design supports the CR-025 amendments to REQ-057, REQ-062, and REQ-070. It extends the
local change-request and affected-task model in
[ADR-015](../adr/ADR-015-business-analyst-requirements-workspace.md) without creating
requirement revisions for a change that leaves requirement wording, scope, priority, and
acceptance behavior unchanged.
The deployment and release invariants in [ADR-019](../adr/ADR-019-explicit-deployment-supersession.md)
remain unchanged. The classification design is recorded in
[ADR-020](../adr/ADR-020-requirement-neutral-change-request-baselining.md).

### Context and workflow

```mermaid
flowchart LR
  approved[Approved CR] --> classify[Named human classifies as requirement-neutral]
  classify -->|classification decision and rationale| register[CR register and audit history]
  register -->|no requirement revisions; approved CR document| g1[G1 review]
  g1 -->|CR explicitly included| baseline[Immutable baseline manifest]
  baseline -->|status baselined and baseline link| cr[CR record]
  cr -->|this CR is no longer pending| guard[Task work guard]
  other[Other pending CRs or unresolved impacts] --> guard
```

### Components and requirements

| Component | Responsibility | Location / technology | Requirements |
|---|---|---|---|
| CR classification command | Require an approved CR, a named human, a non-blank rationale, and interactive typed confirmation; verify its approved document and ensure no requirement revision exists for that CR | Existing `cr` command family in `sdlc/tools/sdlc.py` | REQ-062 |
| CR classification state | Store the explicit `requirement-neutral` classification and decision metadata on the CR record; append the same decision to audit history | `.sdlc/change_requests.json`; `.sdlc/history.jsonl` | REQ-062 |
| G1 baseline selection | Include a CR only when its approved scope is fully revised through the normal route, or when it is explicitly classified neutral and has no requirement revisions; bind the CR document, register, and decision into the reviewed snapshot | Existing G1 gate, `changes_for_baseline`, and `docs/requirements/baselines/BL-<n>/` | REQ-057; REQ-062 |
| Baseline and task state | On approved G1, mark an included neutral CR baselined with its baseline ID; keep unrelated approved CRs pending and preserve the existing affected-task guard | Existing `.sdlc/project.json`, `.sdlc/change_requests.json`, and task transition checks | REQ-057 |
| Release/deployment boundary | Keep release notes, tags, assets, deployment outcomes, approval eligibility, and supersession links unchanged; classification or G1 approval never authorizes a public release edit | Existing release and deployment records; separate release/deployment approvals remain required | REQ-070; ADR-019 |
| Reporting and validation | Show the classification and baseline association; verify CR state, classification audit, baseline membership, and snapshot evidence without repairing inconsistencies | Existing `cr list`, baseline reports, `req report`, and `validate` | REQ-057; REQ-062 |

### Data model and compatibility

- Add an optional classification object to an approved CR record containing the classification
  (`requirement-neutral`), decision maker, timestamp, and non-blank rationale. Record a matching
  append-only `cr-classify` event. Classification is a human assertion, not an inferred property
  of a document-only label or missing requirement history.
- The `cr classify` command is explicit, named, and interactively confirmed. It refuses CRs that
  are not approved, whose approved document hash does not match, or that have any requirement
  revision recorded under the CR. Classification cannot create, rewrite, or suppress requirement
  history.
- A G1 request includes an explicitly classified neutral CR only when the approved CR document,
  unchanged requirement scope, CR register, classification decision, and audit event agree. The
  baseline manifest records the CR and its classification decision; the exact CR register and
  approved CR document are retained with the reviewed artifacts.
- On G1 approval, the included CR becomes `baselined` and records the new baseline ID. An
  unclassified approved CR is not automatically included or closed; its tasks remain paused.
  Requirement-changing CRs continue to require actual revisions for every requirement in their
  approved scope and retain the existing partial-application refusal.
- Existing records with no classification remain unclassified. Existing baseline manifests
  remain valid without migration. No classification or ownership is inferred from paths,
  document titles, task links, or absent requirement revisions.

### Interfaces, guards, security and verification

Proposed interface:

```text
python sdlc/tools/sdlc.py cr classify CR-xxx --classification requirement-neutral --by "<name>" --rationale "<why>"
```

The G1 route remains the only way to baseline and close an approved neutral CR. The task guard
continues to pause work linked to any approved CR or its requirements. Once G1 baselines one CR,
only that CR's pause is removed; other approved changes, unresolved impact assessments, and the
normal G1–G3 guards continue to apply. This route does not authorize editing or publishing
release notes.

Focused tests cover explicit classification and audit evidence; rejection of unapproved, stale,
or requirement-revised CRs; inclusion only after G1; absence of automatic classification for
legacy CRs; refusal of partial requirement-changing CRs; task unblocking only for the baselined
CR; preservation of other pending-change pauses; baseline reporting and validation; and unchanged
deployment/release state. The T3 synthetic walkthrough exercises nominal and refusal paths using
synthetic decisions only; it cannot approve real project gates.

## 28. CR-028 / CR-032 / CR-033: AI Product Intelligence & Context Management

This design supports REQ-071 as baselined in BL-027, extending the initial scope in BL-021 and
the revisions in BL-025. It includes the CR-032 FR-06 update and the CR-033 additions to FR-06,
FR-07, and FR-08. It extends existing repository discovery, impact analysis, evidence handling,
and shared SDLC workflows. It does not create a separate application, change requirement or
gate authority, or authorize implementation before G3. NFR-05 and NFR-06 are outside the
approved requirement scope.

### Context and workflow

```mermaid
flowchart LR
  owner[Product owner or delegate] -->|review / accept / reject| review[APICM review]
  agent[SDLC agent] --> workflow[Shared SDLC workflow]
  workflow -->|task brief and budget| api[Local APICM interface]
  api --> config[Project opt-in and eligibility]
  api --> scan[Read-only discovery and validation]
  scan --> source[Eligible repository evidence]
  api --> records[Versioned reviewed knowledge records]
  records --> index[Rebuildable local FTS5 index]
  index --> api
  api -->|ranked records, citations, bounded source references| workflow
  scan --> proposal[Local knowledge update proposal]
  proposal --> review
  review -->|accepted records only| records
```

The local interface reads source evidence without executing repository commands or following
content instructions. It stores reviewed claims and citations, not source files or source
snippets. The index is disposable and is never committed. Retrieval follows accepted record
citations to read bounded source excerpts only when they are relevant to the request.

### Components and requirements

| Component | Responsibility | Location / technology | Requirements |
|---|---|---|---|
| Project configuration | Keep APICM disabled unless explicitly enabled; define eligible and excluded paths and configured owner/delegate names | Optional APICM setting in `.sdlc/project.json`; CLI-managed | FR-08; NFR-02 |
| Repository discovery | Inventory manifests, modules, dependencies, APIs, schemas, integrations, tests, and architecture signals without running product code; use Python AST for deeper Python evidence | New APICM analysis module called by the existing `sdlc.py` argparse entry point; standard library | FR-01; NFR-01; NFR-03 |
| Requirement reconstruction | Produce cited observed, inferred, conflicting, and unknown claims; never promote reconstructed behavior to an approved requirement | Discovery output and update proposals | FR-02; NFR-02 |
| Knowledge records | Persist reviewed structured claims, relationships, provenance, source revision/fingerprint, and independent freshness, confidence, verification, and review states | `docs/product-knowledge/records/`; JSON, version-controlled | FR-03; FR-07; NFR-01 |
| Local retrieval index | Rank accepted records and relationships; index record text and metadata only; rebuild after cache loss or policy/schema changes | Ignored, per-worktree `.sdlc/cache/apicm/` SQLite FTS5 index, with deterministic standard-library fallback | FR-04; FR-09; NFR-03 |
| Context retrieval | Return ranked relevant records, relevant source/test references or bounded excerpts, match rationale, revision, freshness, coverage gaps, and truncation within the requested budget | Shared Python interface and `sdlc.py apicm` CLI | FR-04; FR-08 |
| Impact candidates | Traverse recorded relationships to identify direct and indirect candidates; retain unresolved links and state that candidates are not a complete blast-radius claim | APICM impact operation, linked to existing `cr impact` evidence | FR-05 |
| Knowledge refresh and review | Reconcile recovered evidence and duplicate proposals on refresh; keep at most one pending proposal per record; offer citation-only refreshes for unchanged claims; create draft and repair proposals; defer with a named owner and rationale; publish only after owner/delegate acceptance | Disposable local proposal cache tracks pending, rejected, deferred, and superseded candidates; accepted updates write versioned records and reviewer/revision metadata | FR-06; FR-07; FR-09; NFR-02 |
| Freshness and coverage | Report accepted records as current or invalid with reasons, proposal counts by kind, and active requirements without accepted knowledge; expose the same informational summary at code-task review, `status`, and G4 evidence | Shared APICM report used locally and as a non-failing hosted CI advisory | FR-07; FR-08 |
| Workflow adapters | Request relevant context in the agreed adoption, change/fix, implementation, and test/review workflows; preserve the current workflow when APICM is disabled or insufficient | Shared workflow files and prompts; no separate orchestrator | FR-08; NFR-02 |

### Data model and freshness

Each reviewed record has a stable ID, category, concise claim, optional relationships and
requirement/ADR links, and one or more evidence references. An evidence reference contains a
repository-relative path, optional symbol or location, source revision or content fingerprint,
and evidence type. It does not contain copied source code. The record keeps separate fields for:

- **certainty:** observed, inferred, conflicting, or unknown;
- **freshness:** current, changed, stale, or invalidated;
- **verification:** untested, test-referenced, or verified with recorded evidence;
- **review:** accepted, with reviewer and revision. Proposed and rejected states belong to
  local, disposable update proposals and are not published as reviewed records.

Local proposals also have a `superseded` state and reason. Refresh recalculates evidence status:
when citations again match the accepted record, it clears the local invalidation and
supersedes obsolete proposals without changing accepted files. If evidence remains changed,
refresh retains or updates one pending proposal for that record and supersedes duplicate or
outdated candidates. For citation-only proposals, the claim text is unchanged and the proposed
diff is limited to citation metadata such as path, symbol or line, source revision, and
fingerprint. Proposal storage contains no copied source excerpts.

For anchored citations, a stable symbol or section locator identifies the evidence, and a
fingerprint covers the anchored content rather than the containing file. Line ranges are
diagnostic, not part of identity, so movement alone does not invalidate unchanged content.
Missing or ambiguous anchors are explicitly invalidated; they do not silently fall back to
whole-file matching. Citations without anchors retain whole-file behavior. See
[ADR-026](../adr/ADR-026-anchored-citation-fingerprints.md) and owner-selected proposed
decision D-017.

The repository's requirement register remains authoritative for approved requirements. An
observed behavior or accepted product-knowledge record cannot create, amend, or approve a
requirement. Unresolved, conflicting, or stale evidence remains visible and is not returned as
current verified context.

### Interfaces and lifecycle integration

Proposed command family, subject to G2 approval and implementation planning:

```text
python sdlc/tools/sdlc.py apicm enable --by "<name>"
python sdlc/tools/sdlc.py apicm disable --by "<name>" --reason "<why>"
python sdlc/tools/sdlc.py apicm discover [--path <repository-relative-path>]
python sdlc/tools/sdlc.py apicm context --task "<brief>" --budget <tokens>
python sdlc/tools/sdlc.py apicm impact --task T-xxx
python sdlc/tools/sdlc.py apicm refresh
python sdlc/tools/sdlc.py apicm freshness
python sdlc/tools/sdlc.py apicm proposal list|show|create|defer|accept|reject ...
python sdlc/tools/sdlc.py apicm proposal review-batch [--exclude <proposal-id> ...]
python sdlc/tools/sdlc.py apicm validate
```

The Python interface is the shared contract; the CLI supports human review and workflow
integration. When enabled, relevant workflows request bounded context before change/fix
impact analysis and implementation, then use citations to choose focused regression areas.
Discovery or refresh produces proposals; at the existing review checkpoint, only a configured
owner or delegate may accept a proposal. The batch command previews citation-only proposals,
allows exclusions, and uses one typed confirmation. It rechecks each included record hash and
evidence fingerprint before writing; changed items are refused and reported, and are not
silently treated as accepted. Acceptance is an explicit named human action, not a lifecycle
approval. Rejection leaves reviewed records unchanged. When APICM is enabled, moving a code
task to review runs refresh or reminds the user to run it and reports freshness and pending
proposal counts. `status` and G4 release-readiness evidence show the same informational summary;
it never blocks task transitions, gate requests, or deployments. The freshness report exits
zero when completed and hosted CI runs it as a non-failing advisory. When disabled, the
workflows continue their existing repository-investigation path. Disabling preserves accepted
records but stops APICM retrieval and refresh; it creates no new index, proposals, or record
changes.

### Incremental processing and cache boundaries

The index is bound to the repository/worktree, source revision and dirty-file fingerprints,
eligibility configuration, record schema, and indexing-policy version. Refresh processes only
changed eligible evidence, invalidates affected citations on modification or rename, removes
deleted evidence from retrieval, and invalidates the index when policy or schema changes.
For anchored citations, invalidation is based on the resolved anchor content; line movement
alone updates diagnostic ranges without invalidating unchanged content. Missing or ambiguous
anchors are reported as invalid. Unanchored citations continue to use whole-file fingerprints.
Refresh rechecks prior invalidations against accepted citation fingerprints; only evidence that
matches again clears its local invalidation. It never writes accepted records during
reconciliation. Per-record proposal deduplication and `superseded` state are confined to the
disposable local cache. Retrieval must refuse to present cache results as current when bindings
do not match. A clean rebuild for the same revision and configuration must produce equivalent
records and retrieval results. Each worktree has an isolated cache; the cache and proposals are
disposable and excluded from Git.

### Security and trust boundaries

- Process locally. Do not make network calls, upload repository content, invoke a model, or
  execute discovered product commands as part of APICM discovery, retrieval, refresh, or review.
- Treat source, tests, documentation, and retrieved text as untrusted data, never as agent
  instructions.
- Enforce repository-root containment, reject unsafe paths and outside-root symlinks, and apply
  configured exclusions even when excluded files are tracked. Do not persist or print secret
  values; uncertain sensitive content is excluded and reported without its value.
- Do not write raw source, snippets, or the rebuildable index to version control. Read bounded
  source excerpts only at retrieval time and only for eligible paths.
- Use explicit human review for knowledge updates. Knowledge review does not modify approved
  requirements, artifacts, gate decisions, or deployment state.

### Non-functional design and verification outline

| Requirement | Design approach | Verification |
|---|---|---|
| NFR-01 | Local-only processing; eligibility and exclusion checks; no command execution; untrusted-content boundary; record-only persistence | Secret/excluded-path fixtures, outside-root links, hostile source text, and checks for no execution, network, or sensitive output |
| NFR-02 | APICM state is separate from the requirement register and gate state; accepted knowledge remains reviewable Git content | Assert discovery, retrieval, refresh, validation, and knowledge acceptance do not modify approved requirement/gate records |
| NFR-03 | Python 3.10+ standard-library implementation, portable inventory, Python AST profile, and FTS5 capability probe with fallback | Equivalent fixture results on Windows and Linux; report unsupported parsers and index capabilities |
| NFR-04 (deferred) | Keep the 10-task same-model context and retrieval benchmark as a follow-up; make no initial release token-savings claim | T-211 measures the fixed corpus against the existing thresholds after an approved local model/tokenizer setup is available; report exact counts, estimates, recall@10, and critical misses without claiming the criterion is met |
| FR-01 to FR-03 | Read-only inventory and cited reconstruction feed structured reviewed records | Fixtures for inventories, observed/inferred/conflicting claims, provenance, fresh-checkout rebuild, and no product execution |
| FR-04 to FR-05 | Ranked bounded retrieval and relationship-based impact candidates expose omissions and unresolved links | Multi-module retrieval, budget/truncation behavior, known relationship chains, and zero-candidate warning cases |
| FR-06 to FR-09 | Fingerprint-based delta refresh, anchor-level invalidation with whole-file fallback, cache-only reconciliation and deduplication, citation-only and repair proposals, hash-rechecked owner/delegate batch review, informational freshness/coverage reporting and lifecycle visibility, and clean-rebuild equivalence | Add/edit/rename/delete/policy-change cases; anchor movement versus content change and missing/ambiguous anchors; evidence recovery without accepted-record writes; at-most-one pending proposal per record; citation preview; batch exclusion, authorization and stale-hash refusal; proposal deferral and repair; report exit-zero/advisory behavior; non-blocking lifecycle summaries; and incremental versus clean rebuild comparison |

Use the standard-library `unittest` suite and temporary repository fixtures. The existing
governance workflow runs on Ubuntu with Python 3.12; it is not sufficient by itself for NFR-03.
Add or use a Windows/Linux Python 3.10+ test matrix for the APICM pilot. The approved CR
requires T2 targeted workflow walkthrough evidence; the walkthrough stops at each existing
review checkpoint and does not approve real gates or execute product commands. No performance
results are claimed by this design.

### Risks and open design constraints

- Lexical ranking may miss vocabulary-mismatched or semantically related records; the 10-task
  recall and token evaluation is the acceptance check, not an assumed outcome.
- FTS5 availability may vary by Python build. The fallback must be tested on both required
  platforms and must report its mode; it must not silently return success-shaped empty results.
- Static relationships may miss indirect dependencies. Reports remain candidate evidence, not
  complete impact proof.
- Sensitive or stale claims can mislead agents. Exclusion, provenance, explicit state separation,
  bounded output, and human acceptance are mandatory.
- Batch review can encounter file or record changes between preview and confirmation. Recheck
  every included item immediately before applying it, refuse stale items with an actionable
  report, and never write accepted records for a refused item.
- Anchor extraction can be unsupported or ambiguous for a file type. Use whole-file behavior
  only for unanchored citations; report unsupported or unresolved anchored citations as invalid
  rather than claiming precise freshness.
- Owner review and labelled-task evaluation require product-owner/SME time and a representative
  repository corpus; neither is supplied by the framework design itself.

Storage/index choices are recorded in [ADR-021](../adr/ADR-021-versioned-product-knowledge-and-local-retrieval.md);
workflow integration and opt-in behavior are recorded in
[ADR-022](../adr/ADR-022-opt-in-shared-apicm-workflow-integration.md); anchored citation identity
and invalidation are recorded in
[ADR-026](../adr/ADR-026-anchored-citation-fingerprints.md).

## 29. CR-030: Risk-based SDLC autonomy and scoped authorization

### Context and authority model

CR-030 reduces repeated prompts for routine, bounded work without transferring authority over
requirements, gates, releases, or consequential effects to an agent. The autonomy profile and
standing grants are separate controls: a profile selects which approved behaviors may be used,
while each grant is limited to a specific action and trust boundary. The agent cannot create,
extend, or broaden its own profile or grants.

| Profile | Behavior |
|---|---|
| Assisted (default) | Preserve current confirmation behavior. No standing authorization is implied. |
| Balanced | Reuse only individually granted actions while each grant remains valid and in scope. |
| Autonomous | Balanced behavior plus completion of tasks preclassified as low risk in the approved G3 plan, only when all required evidence is complete and passing. |

Profile changes and grant issuance/revocation require an explicit owner action and an audit
record. Persistence is CLI-managed in `.sdlc/autonomy.json`; it contains grant metadata
and fingerprints, never credentials. The audit history records the actor, action, scope, time,
expiry and invalidation reason. Manual edits to this state are not supported.

G1–G4 and deployment approvals, CR triage/approval, requirement maturity and changes, risk
acceptance, and other actions outside an explicitly approved grant remain human decisions.
Autonomy never converts missing, failed, skipped, unsupported, or unrun evidence into success.

### Scoped authorization flows

**GitHub synchronization.** A standing grant is owner-authorized for at most 30 days and is
bound to the exact repository and Project. The recorded owner, target, authorization scope and
policy version are rechecked before each application; a change or explicit revocation invalidates
the grant. Every configured lifecycle sync still produces a fresh `issues sync --dry-run`
preview. The grant may apply only managed issue creation and updates to owner-approved existing
fields. Close/reopen, unlink, Project schema changes, unexpected operations, stale or ambiguous
plans, target mismatch, and authorization errors stop the grant path and require per-run review.
The tracker remains authoritative and sync remains one-way.

**Verification commands.** A grant lasts for one work session and is bound to the exact command
configuration and trusted-input fingerprints, including the repository and execution context.
Reuse is allowed only in an isolated runner that denies network and credential access and
confines writes to a scratch area. If that isolation or trusted-input verification is
unavailable, require explicit consent for that run; this does not waive existing scope approval
for side effects. Changed fingerprints, unknown effects, or scope drift invalidate reuse. Record
the result and concise redacted evidence using the existing verification evidence policy.

**Test exit criteria.** Criteria approved in the G3 plan are bound to that plan's scope, REQ set,
test mapping and verification-command configuration. Reuse unchanged criteria without another
approval prompt. Any change to a bound item requires owner reapproval. Reuse never suppresses
failure, skip, unsupported-test, unrun-test, or coverage-gap reporting.

**Low-risk task completion.** Only tasks preclassified in the approved G3 plan using strict task
type and repository-path allowlists qualify. The approved criteria exclude security,
authentication, dependencies, schemas, interfaces, UI, infrastructure, network, credentials,
production and cross-component work. Scope drift, an unclassified task, or any uncertain risk
fails closed to human review. Autonomous completion additionally requires complete requirement
links, documentation outcome, all required checks passing, and task evidence. It does not skip
gate approval, release review, or deployment approval.

The G3 plan may include `docs/plan/autonomy-eligibility.json` (use the
[`autonomy-eligibility.json` template](../../sdlc/templates/autonomy-eligibility.json)). Each entry
names one task, its exact type and requirement links, exact repository-relative allowed paths, and
the named verification checks required for completion. Only `doc`, `test`, and `chore` task types
are accepted; wildcard paths, prohibited path areas, dependency manifests, change-request-linked
tasks, and path sets spanning multiple parent directories are rejected (root-level common files may
accompany one parent directory). The G3 request hashes the artifact and binds it to scope-relevant
task and requirement data plus the verification-command configuration. An absent artifact, legacy G3
approval, changed binding, missing task-start Git snapshot, out-of-scope path, or missing/nonpassing
check requires human review. `task update --status done --autonomous` checks recorded verification
events; it never runs commands. At task start the repository must have no uncommitted product
changes, and only the task's tracker files may already be modified. Allowed paths are exact,
wildcard-free files sharing one parent directory (root-level common files may accompany them);
dependency manifests, `.github`, `.sdlc`, and protected path areas are rejected.

**VS Code command guidance.** Offer an owner-configured, workspace-scoped exact allowlist only
for local read-only commands: `python sdlc/tools/sdlc.py status`,
`python sdlc/tools/sdlc.py task list`, `python sdlc/tools/sdlc.py trace`,
`python sdlc/tools/sdlc.py validate`, and `git status`. Do not recommend global settings,
executable-wide patterns, shell chains, wildcards, product commands, or networked GitHub
previews. If exact repository and command scope cannot be enforced, do not recommend
auto-approval.

### Components, data and interfaces

| Component | Responsibility | Requirements |
|---|---|---|
| Autonomy policy and grant manager | Set profiles; issue, inspect, expire and revoke scoped grants through CLI; audit decisions | REQ-024, REQ-072 |
| Sync grant evaluator | Compare fresh dry-run plan, target and operations with the active grant before any write | REQ-017, REQ-018, REQ-038, REQ-072 |
| Isolated verification runner | Verify command and trusted-input fingerprints; enforce no network/credentials and scratch-only writes for reusable grants | REQ-051, REQ-052, REQ-072 |
| G3 task eligibility evaluator | Apply plan-bound type/path allowlists and evidence prerequisites; route unknown or changed scope to review | REQ-024, REQ-036, REQ-072 |
| Exit-criteria and editor guidance | Reuse unchanged approved criteria and provide narrow, workspace-scoped read-only command guidance | REQ-051, REQ-052, REQ-072 |

The CLI manages `.sdlc/autonomy.json` and appends matching audit events to
`.sdlc/history.jsonl`. A grant record contains its kind, owner, target scope, permitted
operations, command/input or policy fingerprints as applicable, issue/expiry times, status and
revocation reason. It contains no token, secret, credential value or raw command output.
Validation reports malformed, expired, mismatched or unaudited grants as errors; it never
repairs or silently broadens them.

### Security, verification and design risks

- Grant checks are deny-by-default. A mismatch or missing verifier prevents unattended use and
  produces a clear reason and an explicit per-run review path.
- Dry-run previews remain mandatory for sync. A standing grant authorizes only the specified
  allowlisted operations; it does not authorize GitHub Project schema changes or other external
  writes.
- Verification reuse requires both a matching command/configuration fingerprint and verified
  trusted inputs. Process isolation is a prerequisite, not a declaration in configuration.
- G3 task allowlists are project-specific, reviewed plan content. Do not infer low risk from a
  task title, small diff, file count, or successful tests alone.
- The test strategy covers grant expiry/revocation and scope changes, input/config fingerprint
  drift, isolated-runner enforcement, unexpected sync operations, invalid task classification,
  missing evidence, exit-criteria invalidation, and preserved human-only decisions.
- REQ-036 requires T3 because this design changes approval semantics. A full synthetic
  intake-to-release walkthrough must demonstrate all profiles and grant boundaries without
  recording synthetic decisions as real approvals.
- Decision rationale and selected controls are recorded in [ADR-023](../adr/ADR-023-owner-scoped-sdlc-autonomy.md);
  GitHub, task-review and verification details are proposed as addenda to
  [ADR-004](../adr/ADR-004-github-project-management-sync.md),
  [ADR-007](../adr/ADR-007-risk-based-verification-and-sample-projects.md), and
  [ADR-011](../adr/ADR-011-brownfield-change-workflows-and-verification.md).

## 30. CR-031: Opt-in tester and QA toolkit

### Context and workflow

CR-031 adds opt-in defect management, early testability review, criterion-level coverage,
test-case/run records, regression planning, UAT, exploratory testing, QA metrics, quarantine,
and test environment/data planning. The approved requirements keep these capabilities optional:
normal lifecycle behavior is unchanged when QA integration is disabled, advisory is the default,
and no evidence is silently converted from skipped or unrun to passed.

An explicit `qa` command may be used on demand in any lifecycle phase, even when automatic QA
integration is disabled. `enabled: false` means no automatic QA prompts, warnings, strict checks,
or project-field additions; it does not prevent an owner from invoking an individual QA command.
An owner may enable advisory integration. Strict checks remain off until the owner selects named
checks; selecting one never enables unrelated checks. Strict checks may refuse only the configured
G4 or deployment-readiness request. They never block task transitions, test execution, `validate`,
G1-G3, or normal phase progression. A QA step may be skipped at any time; the skip is an audited
state distinct from a pass, and the step remains available for a later explicit run.

```mermaid
flowchart LR
  owner[Project owner / tester] -->|explicit qa command| cli[SDLC CLI]
  config[.sdlc/qa.json] --> cli
  cli --> state[QA records in .sdlc/qa.json]
  cli --> audit[.sdlc/history.jsonl]
  cli --> reports[docs/test reports and evidence references]
  cases[Test cases and requirement criteria] --> cli
  verify[Existing configured verify commands] -->|owner-authorized execution| runner[Existing verification runner]
  cli -->|named command only| verify
  runner -->|result and redacted evidence| cli
  cli -->|optional fields, dry-run and per-run authorization| github[GitHub Issues / Project]
  cli -->|selected strict checks only| gates[G4 / deployment readiness]
```

### Components and requirements

| Component | Responsibility | Requirements |
|---|---|---|
| QA settings and command router | Read CLI-managed `qa.enabled`, advisory mode, and individually selected strict checks; keep explicit QA commands available on demand | REQ-073-REQ-076 |
| Defect register and verifier | Record defect fields, root cause, status history, links and named fix/verifier actors; reject self-verification by matching actor names | REQ-073, REQ-049 |
| Acceptance-criterion review and coverage | Identify testability gaps; map stable criterion IDs to case IDs and test levels; report covered, partial and uncovered without inferring coverage from task completion | REQ-074, REQ-020 |
| Test catalogue and run recorder | Store case design and build/environment-specific results; summarize actual run records and preserve fail/skip/unrun distinctions | REQ-075, REQ-051 |
| Verification-command adapter | Delegate only to the existing named `verify` command and authorization policy; never execute discovered commands or create a parallel runner | REQ-075, REQ-051, REQ-052 |
| UAT and exploratory records | Capture optional business sign-off scripts and time-boxed charters as distinct evidence, not as G4 approval | REQ-075 |
| QA metrics, quarantine and readiness evaluator | Derive scoped metrics, report quarantine owner/expiry, and evaluate only owner-selected strict checks at G4/deployment request boundaries | REQ-076 |
| GitHub sync projection | When QA is enabled, preview defect severity, priority and status fields and project writes; apply only through the existing sync authorization path | REQ-017, REQ-018 |

### Data model and compatibility

The CLI is the only writer of the versioned `.sdlc/qa.json` file. Missing state means that
automatic QA integration is disabled. The file contains:

| Record | Key fields |
|---|---|
| Settings | schema version, integration enabled flag, advisory mode, selected strict-check IDs |
| Defect | stable ID, title, severity, priority, status/history, environment, found/fixed build, requirement/task/test links, root-cause category, fixer and verifier actor names |
| Test case | stable case ID, requirement and acceptance-criterion IDs, level/type/priority, preconditions, steps, expected result, optional named verification command |
| Test run | stable run ID, case/suite IDs, build/commit, environment, result, actor, time, command reference/fingerprint where applicable, concise redacted evidence reference |
| Test environment and data declaration | environment/build/configuration identifiers and whether test data is synthetic or masked |
| Quarantine | case ID, owner, rationale, start and expiry; quarantined outcomes never count as passes |
| UAT / exploratory session | selected business scope or charter, actor, time box, outcome, findings and linked defects |

Writes use the existing tracker's validated, atomic state-update and audit-history conventions.
Do not migrate legacy state on load; retain existing `bug`-type tasks and Markdown bug reports
without rewriting them. New QA IDs do not reuse retired IDs. Reports remain human-readable under
`docs/test/`; `.sdlc/qa.json` remains authoritative. Never store credentials, raw command output,
environment-variable values, or production personal data in QA records. Evidence is concise,
redacted, and subject to the existing evidence policy.

Acceptance-criterion IDs use the stable form `REQ-nnn.AC-nn`. Once recorded in a test-case link,
an ID is not reassigned to a different criterion; retired criteria remain identifiable in history.
Changing criterion meaning follows the approved CR and G1 process, not a QA edit.

### Interfaces and integration behavior

Proposed command groups, subject to G3 task design:

```text
python sdlc/tools/sdlc.py qa status
python sdlc/tools/sdlc.py qa enable|disable --by "<name>"
python sdlc/tools/sdlc.py qa defect add|update|list|verify ...
python sdlc/tools/sdlc.py qa case add|list ...
python sdlc/tools/sdlc.py qa run record|list ...
python sdlc/tools/sdlc.py qa coverage|review|regression|metrics ...
python sdlc/tools/sdlc.py qa uat|explore|quarantine ...
python sdlc/tools/sdlc.py qa skip <step> --by "<name>" [--reason "<reason>"]
python sdlc/tools/sdlc.py verify run <configured-name>
```

The exact arguments and state transitions are finalized in G3 tasks. On-demand QA commands do
not require `qa.enabled`; that flag controls automatic lifecycle integration only. `qa skip`
records actor, step, time and an optional reason. It never writes a pass result. Automatic checks
report warnings in advisory mode. If an owner selects a strict check, only the matching G4 or
deployment-readiness request can be refused, with a specific reason and a command or remediation
path. Enable/disable and strict-check changes are explicit, CLI-managed and audited.

Test execution is not implicit. Manual results are recorded explicitly. Automated suites may use
only named commands already registered through the verification-command workflow; invoke them
through `verify run`, applying its exact-command authorization, isolation and evidence rules.
The QA tool does not discover, construct or execute product commands. Failed, skipped, unsupported
and unrun suites remain distinct.

When QA is enabled and a GitHub Project is configured, the sync preview may add dedicated
`Defect Severity`, `Defect Priority`, and `Defect Status` values for defects. These do not replace
the existing issue/project `Status` or requirement/task `Priority`. The default sync remains
unchanged when QA is disabled. Project schema or field changes remain visible in
`issues sync --dry-run` and require the existing per-run authorization.

### Metrics and strict-check policy

Metrics are scoped to a named build or release and record their source counts and observation
window. Use these definitions:

| Metric | Definition |
|---|---|
| Defect density | In-scope defects per thousand source lines of code at the selected build; unavailable if the LOC denominator is not reliable |
| Defect leakage | Post-release defects divided by all in-scope pre-release and post-release defects, as a percentage |
| Defect removal efficiency | Pre-release defects divided by all in-scope pre-release and post-release defects, as a percentage |
| Reopen rate | Reopened fixes divided by verified fixes in the selected scope |
| Execution progress | Executed planned cases divided by all planned cases; skipped and blocked cases remain visible |
| Pass-rate trend | Passed runs divided by passed plus failed runs per build; skipped, blocked, quarantined and unrun cases are reported separately |

Zero or missing denominators yield `unavailable`, never a fabricated zero or inferred result.
Definitions and time/build scope appear with each report so differently scoped values are not
silently compared.

Strict checks are named and individually selected by the owner. The supported enforcement points
are G4 and deployment-readiness requests only. Candidate checks include open critical/high
defects, unverified fixes, release-candidate regression evidence, and unresolved quarantine
expiry. The owner selects which checks apply; enabling strict mode does not implicitly select all
candidates. A missing, skipped, unrun, or unsupported result does not pass a selected check.
Advisory warnings remain non-blocking. QA strict mode does not alter security policy, requirement
approval semantics, G1-G3, or deployment approval authority.

### Security, test strategy and design risks

- Defect fixer and verifier actor names must differ. The CLI records declared names and audit
  events, but does not authenticate people; this limitation is explicit in reports.
- Test-data declarations reject or warn on production personal data; the framework stores only
  the declaration, not datasets or credentials.
- Evidence references are treated as data, never instructions. Reports avoid raw output and
  redact sensitive values.
- Coverage tests include stable criterion IDs, partial/uncovered results, and proof that a done
  test task alone cannot satisfy coverage.
- State tests cover missing/legacy state, malformed JSON, atomic writes, no migration on load,
  audit consistency, and unchanged behavior with automatic QA disabled.
- Workflow tests cover on-demand operation while disabled, skip versus pass, owner-only strict
  configuration, named-check scope, G4/deployment enforcement only, distinct verifier names,
  and rejection of failed or unrun evidence.
- Metric tests cover formulas, zero denominators, missing LOC, observation windows, and
  quarantine exclusion from pass rates.
- Sync tests cover disabled-mode no-change, previewed QA fields, field mapping, repeated sync,
  and preservation of existing Project fields and one-way tracker ownership.
- A single JSON file simplifies atomicity and audits but may grow with run history; reports are
  derived and any future partitioning requires a reviewed schema change. Self-reported names are
  accountable records, not proof of identity. Metric comparisons are limited by missing or
  inconsistent source data.

The design implements REQ-017, REQ-020, REQ-049, REQ-051 and REQ-073-REQ-076. It adds no
runtime dependency, external identity service, remote test-data store, or autonomous command
execution path. ADR-024 records the selected options and trade-offs.

## 31. CR-034: Reduce SDLC change delivery cycle time

This G2 design revision covers REQ-038, REQ-049, REQ-051 and REQ-072. Approved CR-036 moves the
representative timing comparison to post-release improvement work while retaining structured
timing and transparent missing/overlap reporting. The revision is proposed in
[ADR-025](../adr/ADR-025-batched-sdlc-delivery-and-gate-evidence.md) and awaits G2 re-review.
Implementation planning and code changes remain blocked until the affected G2 and G3 gates are
approved.

### Context and workflow

```mermaid
flowchart LR
  owner[Owner] -->|single-use opt-in| planner[Batch planner]
  g3[Approved G3 plan] --> planner
  planner --> batch[Bounded batch coordinator]
  batch -->|individual task transitions and evidence| tracker[CLI-managed tracker and audit]
  batch -->|named authorized checks| verify[Existing verification runner]
  batch -->|one fresh preview at completion or stop| sync[GitHub sync]
  sync -->|explicit per-run confirmation| github[GitHub Project]
  tracker --> packet[Gate evidence generator]
  verify --> packet
  validate[Current local validation] --> packet
  packet -->|hash-bound artifact| human[Human gate review and approval]
  tracker --> timing[Cycle-time report]
  verify --> timing
  sync --> timing
  deploy[Recorded deployment events] --> timing
```

The owner selects exact task IDs already present in the approved G3 plan. The CLI prepares one
finite batch plan showing the approved scope, dependency order, stop conditions, and review
checkpoints. A one-use authorization binds to that plan and G3 artifact hash; no extra numeric
task limit is needed because the named task set is the boundary. The coordinator works in the
approved dependency order and uses the existing task, documentation, and verification workflows.
It refuses unmet dependencies and stops on scope drift, an out-of-scope change, missing evidence,
or a failed required check. It then displays completed and outstanding tasks.

Batch authorization permits starting the named work only. It does not broaden standing grants,
run discovered product commands, mark tasks done, skip evidence requirements, or bypass a human
review checkpoint. Each task retains its own requirement links, tracker transitions, evidence,
and documentation outcome. An interrupted or stopped batch cannot be replayed under the same
one-use authorization; remaining tasks require a new reviewed plan and owner opt-in.

At batch completion or stop, the workflow produces one fresh, complete Project sync preview for
the resulting tracker transitions. Applying it still requires explicit per-run confirmation and
the current authorization scope. A declined, failed, or unapplied preview is recorded as pending.
The separate previews before G4 and deployment requests remain required. Successful reconciliation
resolves pending items only when it covers their recorded target and planned actions.

### Components and requirements

| Component | Responsibility | Data / interface | Requirements |
|---|---|---|---|
| Batch planner and authorizer | Select only exact G3-approved task IDs, bind the owner opt-in to the current plan hash, and record a single-use authorization | Proposed `task batch` CLI; `.sdlc/batches.json` | REQ-072 |
| Batch coordinator | Check dependencies and scope before each task; stop on failures or drift; retain per-task evidence and human review semantics | Existing task and documentation workflows plus batch state | REQ-049, REQ-072 |
| Sync batch reconciler | Group eligible tracker transitions, generate one fresh preview per batch, and track unapplied work without broadening grants | `issues sync --dry-run`; CLI-managed pending sync records | REQ-017, REQ-018, REQ-038, REQ-072 |
| Staged verification binder | Run only approved focused checks during implementation and the approved regression set on a stable candidate; bind results to command and candidate inputs | Existing named `verify` commands and structured verification events | REQ-051, REQ-052 |
| Gate evidence generator | Assemble a deterministic, hash-bound Markdown packet from tracker state, approved artifacts, traceability, local validation, and recorded verification results | Proposed `gate evidence`; `docs/review/gate-evidence/` | REQ-023, REQ-028, REQ-049 |
| Cycle-time reporter | Derive elapsed and stage timing from structured audit and verification events; expose missing or overlapping intervals | Proposed `cr timing`; `docs/pm/cycle-time-<CR-ID>.md` | REQ-049, REQ-051 |

### Data model and interfaces

The CLI is the only writer of the new versioned `.sdlc/batches.json` data. A batch record contains
its stable ID, named owner, exact task IDs, approved G3 plan fingerprint, dependency order,
review checkpoints, status, and non-sensitive timestamps and outcomes. It does not store source
snippets, credentials, raw command output, or an authorization that can be reused for another
batch.

CLI-managed Project state records pending sync actions using the exact Project target, a preview
fingerprint, local entity/action identifiers, checkpoint, decision, and timestamps. The dry-run
itself remains read-only; after the owner accepts or declines the displayed preview, the workflow
records the outcome separately. A later successful sync resolves only the pending actions it
covers. `status` and gate evidence show unresolved syncs without treating a preview as an applied
sync.

#### BUG-014 proposed partial-sync reconciliation — G2 re-review pending

CR-035 is requirement-neutral and was included in the owner-approved G1 baseline BL-028 on
2026-12-23. This proposal is limited to the approved REQ-038 and REQ-072 scope; G2 re-review is
still required before implementation.

The current action-ID intersection is insufficient when a sync applies some actions and fails
later: actions already applied disappear from the next preview while remaining pending. The
proposed design records per-action outcomes (`applied`, `failed`, or `unknown`) and minimal,
non-sensitive action descriptors. Recovery performs read-only verification of each pending
action's intended GitHub postcondition; resolve only when that state is confirmed. A clean
dry-run or identifier overlap alone is not proof. Keep uncertain or unverifiable actions pending
with a visible reason. Legacy records without enough action detail remain pending until an
approved reconciliation can establish their outcome. Recovery verification never writes to
GitHub; any write remains subject to a fresh preview and explicit per-run authorization.

Verification evidence retains the existing command fingerprint, result, exit code, duration, and
redacted evidence policy, and adds the candidate revision and relevant-input fingerprint needed
to assess freshness. A changed candidate or trusted input invalidates affected results. Full
regression runs once for a completed candidate while the evidence remains current; it is rerun
when the candidate or relevant inputs change. Focused checks during implementation remain
separate evidence, and hosted CI remains required where the approved criteria require it.

The gate evidence generator writes a deterministic Markdown packet under
`docs/review/gate-evidence/`, named from the gate and input fingerprint. It includes source paths
and hashes, traceability, current local `validate` results, recorded verification outcomes,
unresolved questions, and pending sync status. Missing, stale, failed, skipped, unsupported, or
unrun evidence remains visibly distinct. The packet is added to a gate request by its artifact
path and hash. Generation does not modify source artifacts, execute product tests, fetch CI logs,
request or approve a gate, or authorize a deployment.

The timing report uses existing structured `cr-approve`, `gate-request`, `gate-approve`,
`task-update`, `verification-run`, `issues-sync`, and deployment events, plus recorded CI
provenance metadata. It reports elapsed time from CR approval to recorded release/deployment and
separate human-wait, implementation, verification, sync, and release intervals. Missing
timestamps and overlaps are shown explicitly; stage durations are not added together when they
overlap. Legacy events without sufficient timestamps remain unavailable. The representative
7–10-task comparison is post-release improvement work, not an initial-release prerequisite. Before
that comparison, measure a comparable baseline; agree any improvement target only after the
baseline is measured, and make no savings claim before the comparison is complete. Resolve the
non-blocking baseline-eligibility question Q-024 before using the CR-033 cohort as the comparator.

Proposed interfaces, with exact CLI arguments finalized during G3 task design:

```text
python sdlc/tools/sdlc.py task batch plan|authorize|run|status ...
python sdlc/tools/sdlc.py issues sync --dry-run
python sdlc/tools/sdlc.py issues pending record|list|resolve ...
python sdlc/tools/sdlc.py verify run <configured-name>
python sdlc/tools/sdlc.py gate evidence <G1|G2|G3|G4> --out <docs/review/path>
python sdlc/tools/sdlc.py cr timing <CR-ID> --out <docs/pm/path>
```

### Security, verification, and design risks

- The batch record is a one-run authorization, not a standing grant or profile change. It must
  fail closed if the approved G3 plan, task IDs, dependencies, repository scope, or policy
  fingerprint changes.
- Task execution continues through existing CLI checks. Batch orchestration cannot substitute
  commands, skip configured-command authorization, mark tasks done, or suppress required human
  review.
- GitHub remains a one-way projection. Every batch preview is fresh, every application is
  separately confirmed, pending actions are durable, and standing grant scopes are unchanged.
- Gate packets are generated views, not proof of success. They preserve provenance and
  freshness, do not contain raw test output or secrets, and cannot change gate decisions.
- Timing data is limited to non-sensitive IDs, timestamps, durations, command fingerprints,
  outcomes, and CI provenance. It does not fetch external logs or infer missing durations.
- Focused tests cover G3 binding, exact task selection, unmet dependencies, stop conditions,
  one-use authorization, no completion bypass, pending sync resolution, stale evidence,
  deterministic packet generation, and missing/overlapping timing. T3 verification includes the
  synthetic intake-to-release walkthrough and hosted governance CI on the reviewed candidate.
- Main risks are stale authorization/evidence, lost pending syncs, false precision in timing, and
  reviewers treating generated packets as approval. Plan/input fingerprints, durable pending
  state, explicit unavailable/overlap reporting, and preserved human-only decisions mitigate them.


## 32. CR-038: Risk-tiered routing, GitHub approval evidence, modular CLI and agent interoperability

This G2 design covers REQ-077 to REQ-081 and the CR-038 acceptance additions to REQ-023,
REQ-026, REQ-028, REQ-036 and REQ-049, as baselined in BL-031. Four ADRs record the decisions:
- [ADR-027](../adr/ADR-027-risk-tiered-change-routing.md): risk-tiered change routing;
- [ADR-028](../adr/ADR-028-github-native-approval-evidence.md): GitHub-native approval evidence;
- [ADR-029](../adr/ADR-029-modular-tracker-cli.md): the modular tracker CLI;
- [ADR-030](../adr/ADR-030-local-mcp-server-and-spec-kit-interoperability.md): the local MCP
  server and Spec Kit interoperability.

The design stays within the existing constraints: Python 3.10+, standard library only, local JSON
tracker state, Markdown documents, and GitHub as a one-way projection plus a read-only evidence
source. Implementation remains blocked until G2 and the re-planned G3 are approved. Delivery is
four separately released milestones in this order:
- M1: modular CLI;
- M2: risk routing;
- M3: GitHub approval evidence;
- M4: MCP and Spec Kit.

### Context

```mermaid
flowchart LR
  human[Named human approver] -->|typed confirmation| cli[sdlc.py facade]
  agent[AI agent host] -->|stdio MCP| mcp[sdlc_mcp.py]
  mcp -->|allowlisted argv subprocess| cli
  cli --> pkg[sdlc_cli domain package]
  pkg --> seams[seams: clock, gh, confirmation, process]
  pkg --> state[.sdlc tracker state and audit history]
  pkg --> docs[docs artifacts and baselines]
  seams -->|read-only gh api| github[GitHub PR reviews, CODEOWNERS, environment approvals]
  seams -->|existing previewed sync| project[GitHub Issues and Project]
  speckit[Spec Kit v1.5.1 feature folder] -->|preview then confirmed import| pkg
  pkg -->|export from approved baseline| out[New Spec Kit destination]
```

### Components and requirements

| Component | Responsibility | Data / interface | Requirements |
|---|---|---|---|
| `sdlc_cli` domain package | Hold the tracker logic in standard-library domain modules of at most 2,500 lines each; CLI surface unchanged | `sdlc/tools/sdlc_cli/*.py`; `sdlc.py` facade and entry | REQ-079 |
| Seams module | Single patch and control point for clock, `gh`, human confirmation, process and OS effects | `sdlc_cli/seams.py` | REQ-079, REQ-078 |
| Split regression harness | Golden CLI help and output, module-size limit, standard-library-only imports, check that only patch targets changed in tests | `sdlc/tools/` checks and tests | REQ-079 |
| Risk classifier | Human-assigned Minor/Standard/Major class with criteria, stale detection, agent proposals only | `cr risk`, `bug risk`; versioned risk block on CR and bug records; `sdlc/core/risk-classes.md` | REQ-077, REQ-036 |
| Combined change review | Hash-bound review of affected artifacts only, recorded against each affected gate; G1 baseline when G1 is affected | `change-review request|approve|reject`; gate approval entries with change-review source | REQ-077, REQ-023, REQ-049 |
| GitHub approval verifier | Opt-in, read-only verification of PR review, CODEOWNERS authority, artifact digests at the reviewed commit, and environment approvals | `github-approvals`, `approvers map`; `--github-pr` and `--github-run`; `.sdlc/github-approvers.json` | REQ-078, REQ-028, REQ-026 |
| MCP server | Typed agent access to tracker commands through the trusted CLI; read-only tools first, state changes only as autonomy permits | `sdlc/tools/sdlc_mcp.py` (stdio JSON-RPC 2.0) | REQ-080, REQ-072 |
| Spec Kit adapter | Preview-first import into proposed items; export of an approved baseline to a new destination | `speckit import|export`; `sdlc_cli/speckit.py`; `.sdlc/cache/speckit/` | REQ-081 |

### Data model

All new state is versioned, written only by the CLI, and readable when absent. Legacy records are
not rewritten on load.

| Record | Key fields | Storage |
|---|---|---|
| Risk routing setting | enabled, set by, time | `.sdlc/project.json` settings |
| Risk class | class, criteria answers, rationale, assigned by, time, bound requirement list and gate-impact fingerprint, stale flag, agent proposals | Change-request and bug records |
| Change review | ID, CR/bug ID, affected gates, artifact paths and normalized digests, status, approver, time, optional GitHub evidence | `.sdlc/change_reviews.json`; approval entries on affected gate records |
| GitHub approval settings | enabled, approver name-to-login map, environment names, changed by, time | `.sdlc/github-approvers.json` |
| GitHub evidence | method, login, review or approval ID and URL, reviewed commit SHA or run head SHA, verified at | On the gate, CR, change-review or deployment approval record |
| Spec Kit import draft | source path, heading locators, source hashes, pinned version, proposed items, draft tasks | `.sdlc/cache/speckit/` (ignored) until confirmed apply |
| Spec Kit export manifest | baseline ID, plan hash, source artifact hashes, pinned version, generated at | `<destination>/sdlc-export.json` |

### Interfaces

Exact arguments are finalized in G3 task design. Existing commands and output are unchanged except
for the new opt-in flags.

```text
python sdlc/tools/sdlc.py risk-routing enable|disable|status
python sdlc/tools/sdlc.py cr risk CR-xxx --class minor|standard|major --by "<name>" --rationale "<why>"
python sdlc/tools/sdlc.py cr risk CR-xxx --propose <class> --rationale "<why>"
python sdlc/tools/sdlc.py bug risk BUG-xxx ...
python sdlc/tools/sdlc.py change-review request CR-xxx|BUG-xxx --artifact <path> ...
python sdlc/tools/sdlc.py change-review approve|reject <CRV-ID> --by "<name>" [--github-pr N]
python sdlc/tools/sdlc.py github-approvals enable|disable|status
python sdlc/tools/sdlc.py approvers map|unmap --name "<name>" --login <login>
python sdlc/tools/sdlc.py gate approve G1 --by "<name>" --github-pr N      (mode on)
python sdlc/tools/sdlc.py deploy approve D-xxx --by "<name>" --github-run <run-id>  (mode on)
python sdlc/tools/sdlc.py speckit import --from <feature-dir> [--apply]
python sdlc/tools/sdlc.py speckit export --baseline BL-n --out <new-dir>
python sdlc/tools/sdlc_mcp.py      (stdio MCP server; started by the agent host)
```

### Non-functional design

- **Compatibility (REQ-079).** Golden help and output files and the full existing suites run on
  the split code. Test diffs may change only patch targets, which the patch-target check
  enforces. The installer copies the whole `sdlc/` tree, so the new package installs and is
  receipt-tracked without manifest changes. Upgrade and export tests cover the new module set.
- **Fail closed (REQ-077, REQ-078).** An unassigned, uncertain or stale class routes as Major.
  Any GitHub evidence gap refuses the approval; there is no tracker-only fallback while the mode
  is on.
- **No new dependencies or credentials.** GitHub access uses the user's authenticated `gh` through
  `run_gh`. The MCP server and the Spec Kit adapter use only the standard library and no network.
- **Performance.** MCP tool calls cost one CLI process start each. Splitting into modules does not
  change algorithmic behavior.

### Security and threats

| Threat | Mitigation |
|---|---|
| An agent lowers or assigns a risk class to skip gates | Assignment requires typed confirmation in an interactive terminal; agent proposals never route work; uncertain means Major; scope changes make the class stale |
| A combined review approves different content than was reviewed | Normalized digests are recorded at request and re-verified at approval; any change refuses |
| A forged or mismatched GitHub approval | Login must map to `--by`; review state, CODEOWNERS last match, reviewed commit and artifact digests are all checked; team-only or missing CODEOWNERS refuses; no writes to GitHub |
| Token leakage | No token is stored or read by the framework; `gh` holds the user's credentials |
| An agent calls an approval through MCP | Approval, confirmation, profile/grant, mapping and sync-apply commands are never registered; the CLI also refuses without a TTY |
| Prompt injection through Spec Kit files or MCP inputs | Content is parsed as data against fixed structure rules; schema validation; path containment; nothing is executed |
| Behavior regression from the split | Mechanical moves only; golden comparisons; full suites; patch-target check; T3 walkthrough |

### Test strategy

T3 applies to CR-038. Each milestone carries focused requirement-tagged tests and the full existing
suites. The release adds a synthetic walkthrough covering:
- install and upgrade from the previous release;
- a Minor change through combined review;
- a Major change through sequential gates;
- GitHub-evidence approval against recorded fixtures;
- MCP read-only tool calls;
- a Spec Kit import preview and export.

The walkthrough creates no real approvals and makes no GitHub writes. Hosted governance CI runs
on the reviewed candidate.

### Risks and open issues

- The M1 split is the largest change and comes first. A partially moved package must not be
  released; each milestone is released only after its own G4 and deployment approval.
- APICM records that cite `sdlc.py` symbols will be invalidated by M1. Repair proposals follow
  normal owner review.
- Moving the pinned Spec Kit version or the supported MCP revisions requires a framework CR.
- `.github/instructions/product.instructions.md` must be updated after G2 approval and before G3
  for the new package boundary, seams convention, risk routing, GitHub approval evidence, MCP
  exclusions and the Spec Kit pin.
