# Project Proposal — Agentic SDLC Framework

| Document control | Value |
|---|---|
| Status | CR-023 G1/G2/G3 approved; verification in progress, release not authorized |
| Version | 1.7 |
| Date | 2026-12-16 |
| Source baseline | BL-015 for current requirements; prior release/baseline references retained below |
| Decision authority | ScalableParimal |

## 1. Executive summary

Extend the existing Agentic SDLC Framework so teams can identify the initial and latest approved
requirements, see the change requests applied between baselines, and obtain a complete standalone
SRS edition tied to the release that implemented it. CR-007 adds release-to-baseline links,
deterministic history reports, approved SRS editions, readable baseline diffs, explicitly
historical imports for older CRs, and optional requirement areas. CR-008 adds risk-based
verification tiers and a reusable synthetic sample project, replacing the expectation that every
framework change needs a full temporary product walkthrough. Both changes extend the current
tracker and workflows rather than introducing an external requirements service or runtime.

CR-018 extends the framework for iterative Business Analyst work: requirement maturity and
endorsements, linked questions and decisions, immutable discussion rounds, change-request triage,
affected-only work pauses, behavior-preserving clarification addenda, and business-readable
baseline differences.
CR-019 adds export-first client handover: versioned installation ownership receipts, a
reviewable plan bound to a committed revision, a separately confirmed local export without Git
history, and output verification. It preserves the source repository and does not automate
remote changes, in-place removal, or client account transfers.
CR-021 proposes a safe, reviewable upgrade path for adopted repositories: detect local edits,
identify framework releases, retire only verified obsolete framework files, report validation
findings, and preview any required tracker migration. It preserves customized and ambiguous
content and does not change approvals or baselines automatically.
CR-022 proposes an opt-in product documentation lifecycle with user, technical/developer,
infrastructure/operations, and client handover documents. It adds structured documentation
outcomes to task tracking, CLI enforcement before review, and validation/release checks; the
capability remains disabled unless a product owner enables it.
CR-009 makes the existing one-way GitHub Project sync a required lifecycle action and adds local
signals for missing synchronization. Workflows require a dry-run and explicit confirmation before
writes; `status` and offline `validate` expose the target and missing mappings without changing
gate behavior or the sync direction.

CR-010 and companion CR-011 propose an opt-in UX design workflow for products with a UI. It
adds Lite and Standard levels, domain-derived design directions, an approved responsive HTML/CSS
prototype, design tokens, and owner validation before frontend work only when the UX gate is
enabled. The Anti-AI-Slop rules prohibit generic layouts unsupported by requirements and user
workflows. The feature extends existing tracker and documentation workflows and does not add a
runtime service or mandatory external design tool.

CR-013 proposes a brownfield adoption path for existing product repositories. It records the
existing code as a G1-approved starting baseline, grounds product instructions in read-only
codebase discovery, and makes installation merge-safe for existing instruction files and
configurable documentation paths. It adds no new approval gate and does not modify existing
product files.

CR-014 extends brownfield adoption with impact-based change and fix workflows, incremental
requirement baselines, mapped existing-test evidence, and named, structured verification
commands. The approved scope preserves unchanged approvals, reopens affected gates in order,
and retains human G4 and deployment decisions.

CR-015 proposes read-only code impact and regression-scope analysis, links to evidence from
existing delivery pipelines, preview-first imports of selected GitHub backlog issues, and safe
reconciliation of parallel tracker work. It retains existing product layouts and pipelines,
preserves human approvals, and treats unresolved integration and reconciliation choices as G2
design questions.

CR-028 proposes AI Product Intelligence & Context Management (APICM) as an optional,
framework-integrated capability for evidence-backed product knowledge and task-specific context
retrieval. Proposed REQ-071 remains under requirements review; this proposal records the intended
business direction only and does not approve the requirement baseline or implementation.

CR-038 proposes aligning the framework with current spec-driven development practice. It adds
opt-in risk-tiered change routing and opt-in authenticated GitHub approval evidence. It also
splits the tracker CLI into modules without changing behavior, and adds an optional local MCP
tool server and preview-first GitHub Spec Kit import and export. Human-only approvals, G4 and
per-deployment approval are unchanged. The requirements are owner-endorsed and await G1; this
section approves neither the baseline nor implementation.

## 2. Business need and objectives

The current framework provides interactive clarification and a G1 approval gate, but the
assessment found that some planning can begin before G1, approval is not bound to reviewed
content, and post-baseline changes lack a tracked approval and revision history. The project
will close these gaps while preserving the existing human-in-the-loop governance model.

Success means:

- incomplete notes are analyzed against a documented completeness and quality checklist;
- an SRS captures measurable requirements, verification methods, references, and traceability;
- planning and work cannot bypass the G1/G3 gates or proceed on unapproved changed requirements;
- each approved baseline is retained and verifiable;
- requirement changes are impact-assessed, approved before edits, and traceable to old/new values;
- each new deployment identifies the latest approved requirement baseline it implements;
- a generated history report brings baselines, CRs, revisions, historical imports, and releases
  together without overstating legacy evidence;
- a generated SRS edition contains the exact approved SRS and register snapshot plus approval
  metadata, while the working SRS remains immutable after approval;
- proposals remain consistent with the approved SRS and do not invent estimates or costs.
- verification effort is proportionate to change risk, with targeted workflow walkthroughs
  starting from a reusable sample project and full walkthroughs reserved for major lifecycle
  changes or owner choice.
- tracker changes are reconciled to GitHub Issues and the configured Project after a dry-run
  preview and explicit confirmation, with unsynced work visible before review and deployment.
- UI teams that opt in can validate domain-derived designs and clickable responsive prototypes
  before frontend implementation, while non-UI projects and projects with the gate off retain
  the current workflow.
- Existing product teams can adopt the framework without a complete up-front SRS or changes to
  their source structure; existing-code facts and conventions are documented with repository
  evidence and reviewed through G1.
- Brownfield teams can route scoped changes proportionately, incrementally baseline changed
  requirements, and use existing tests and owner-authorized verification commands as evidence.
- Brownfield teams can identify candidate code and regression impact, connect existing delivery
  evidence and selected backlog issues, and reconcile concurrent tracker work without losing
  records or approval history.
- Product owners can create a locally verified product snapshot for client handover without
  transferring framework tooling, private tracker state, or Git history, while reviewing
  ambiguous ownership, unsupported files and remaining framework dependencies.
- Existing adopters can receive framework improvements through a reviewable upgrade that
  detects local changes and avoids silently replacing product content or tracker decisions.
- Product owners can maintain user, developer, operations, and handover documentation alongside
  product changes, with an explicit recorded outcome when a change does not require a document update.

## 3. Scope

### In scope

- Extend `/sdlc-intake`, `/sdlc-change`, `/sdlc-docs`, `/sdlc-plan`, and lifecycle guidance.
- Improve the SRS, open-question, change-request, and proposal templates.
- Add quality checks, rationale and verification attributes, content-bound approvals, baseline
  snapshots, CR tracking, change-impact reporting, and requirement revision history.
- Enforce G1 before planning artifacts and pause work linked to pending requirement changes.
- Preserve existing project data and legacy approved gates without hashes.
- Add focused regression, migration, documentation, and governance tests.
- Implement CR-007: deployment baseline capture, a deterministic requirement-history report,
  generated approved SRS editions, status-free SRS headers, Markdown baseline diffs, historical
  CR imports, and optional requirement areas.
- Implement CR-008 under its approved G1/G2/G3 scope: define verification tiers; record the selected
  tier and evidence in CR, test, and review artifacts; validate tier declarations for new CRs;
  and generate isolated synthetic sample projects for targeted walkthroughs.
- Implement CR-009: require the existing GitHub sync step across lifecycle workflows, report
  likely unsynced tracker records in local status and validation without making network calls,
  and list outstanding sync actions before G4 or deployment requests.
- Implement CR-010/CR-011 after their revised G1 and affected G2/G3 approvals: provide an
  opt-in UX gate, Lite/Standard design process, design tokens, static prototype, accessibility
  and responsive checks, and Anti-AI-Slop guidance and validation. No UX tasks are blocked when
  the gate is disabled.
- Implement CR-013 after its revised G1 and affected G2/G3 approvals: provide a brownfield
  adoption entry path and G1 existing-code baseline, evidence-based current-state discovery,
  merge-safe framework instructions, configurable documentation paths, and optional GitHub
  workflow installation.
- Implement CR-014 after its revised G1 and affected G2/G3 approvals: provide impact-based
  change/fix sizing, incremental requirement baselines, existing-test mapping, and named
  verification command configuration.
- Implement CR-015 after its revised G1 and affected G2/G3 approvals: provide read-only code
  impact analysis, links to existing CI/CD evidence, preview-first selected GitHub issue imports,
  and safe parallel tracker reconciliation. Do not modify adopter product files, pipelines, or
  external issues during analysis or import.
- Implement CR-018 within its approved G1/G2/G3 scope: provide the BA requirements workspace
  and post-baseline change flow described by REQ-057–REQ-064, without changing the existing
  standard-library, local-tracker architecture.
- Implement approved CR-019 after fresh G3 approval: record installer ownership evidence,
  plan and confirm a local export from a committed revision, verify the exported copy, and
  require explicit review for legacy ownership and unsupported content. CR-019 does not add
  an in-place framework uninstall, rewrite Git history, fetch assets, execute product commands
  automatically, or mutate remote services.
- Implement approved CR-021 only after the updated G1 and affected G2/G3 approvals: provide
  previewable, ownership-aware upgrades, release identification, safe retirement of verified
  obsolete files, separate validation reporting, and explicit migration previews only when
  tracker schema changes require them. Preserve locally modified or ambiguous files; do not
  change approval or baseline state automatically.
- Implement CR-022 after BL-015 and approved G2, with a fresh G3 plan: provide owner-controlled opt-in,
  user/technical/operations/handover templates, structured task documentation outcomes, and
  validation/release checks. Backfill all non-cancelled feature/change/bug tasks before
  enablement; do not block projects that leave the capability disabled.

Traceability for CR-007: REQ-029, REQ-030, REQ-031, REQ-032, REQ-033, REQ-034, and REQ-035.
Traceability for CR-008: REQ-036 and REQ-037.
Traceability for CR-009: REQ-038.
Traceability for CR-010/CR-011: REQ-039 to REQ-043 (proposed pending G1).
Traceability for CR-013: REQ-046 to REQ-048 (baselined in BL-006).
Traceability for CR-014: REQ-049 to REQ-052 (approved CR; pending G1 baseline).
Traceability for CR-015: REQ-053 to REQ-055 (original requirements captured in BL-008).
Traceability for CR-016: REQ-055 (preserve repeated audit event occurrences).
Traceability for CR-018: REQ-057, REQ-058, REQ-059, REQ-060, REQ-061, REQ-062, REQ-063, and
REQ-064 (baselined in BL-011).
Traceability for CR-019: REQ-065, REQ-066, and REQ-067 (baselined in BL-012).
Traceability for CR-021: REQ-068 (baselined in BL-014).
Traceability for CR-022: REQ-069 (baselined in BL-015; G2 and affected G3 approved).
Traceability for CR-023: REQ-070 (baselined in BL-016; G2 and affected G3 approved).
Traceability for CR-038: new REQ-077 to REQ-081; revises REQ-023, REQ-026, REQ-028, REQ-036 and
REQ-049 (approved CR; owner-endorsed; pending G1 baseline). REQ-077 and REQ-079 would
join the active must-have set. REQ-078, REQ-080 and REQ-081 are should-priority.
CR-021, CR-022, and CR-023 add REQ-068, REQ-069, and REQ-070 to the active must-have set,
baselined in BL-014, BL-015, and BL-016 respectively.
The active must-have set through CR-016 is REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006,
REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017,
REQ-018, REQ-019, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-028, REQ-029, REQ-030,
REQ-031, REQ-034, REQ-036, REQ-038, REQ-039, REQ-040, REQ-042, REQ-046, REQ-047, and
REQ-048, REQ-049, REQ-050, REQ-051, REQ-052, REQ-053, REQ-054, and REQ-055. CR-018 adds the
active must-have requirements REQ-057, REQ-058, REQ-059, REQ-060, REQ-061, REQ-062, REQ-063,
and REQ-064. CR-019 adds REQ-065, REQ-066 and REQ-067. Should-priority requirements are
REQ-020, REQ-021, REQ-032, REQ-033, REQ-035, REQ-037, REQ-041, and REQ-043.
See [CR-005](../requirements/changes/CR-005-requirement-lifecycle-governance.md),
[CR-006](../requirements/changes/CR-006-exact-approval-hash.md), and
[CR-007](../requirements/changes/CR-007.md) and [CR-008](../requirements/changes/CR-008.md)
for requirement evolution and decisions.

### Out of scope

- A new specialized AI agent or an external requirements service.
- An approver registry or identity provider; `--by` remains a human-entered name.
- Automatic Word/PDF generation, electronic signatures, or certification claims.
- Runtime deployment or changes to the published v1.1.0 release.
- Full in-place framework removal/uninstall, Git-history rewriting, remote publishing or
  cleanup, and automatic transfer of client accounts or external services. CR-021's
  ownership-verified removal of obsolete framework files during an upgrade is in scope.

## 4. Proposed solution and architecture

Extend the existing Python standard-library tracker and Markdown workflow system. The tracker
continues as the source of truth; `.sdlc/` holds structured project state and
`docs/requirements/baselines/BL-<n>/` holds reviewable snapshots. The selected CR register is
`.sdlc/change_requests.json`. Human approvals remain interactive and are recorded in the
append-only audit log. The G2-approved [architecture](../design/architecture.md) and
[ADR-006](../adr/ADR-006-requirement-history-and-approved-editions.md) define seven additive
components: deployment baseline capture; history-report and approved-edition generators;
SRS document-control validation; readable baseline comparison; a historical CR importer; and
optional requirement-area support. Reports and editions are deterministic, read-only views of
tracker records and integrity-verified snapshots.

The CR-008 architecture and [ADR-007](../adr/ADR-007-risk-based-verification-and-sample-projects.md)
define a risk-based evidence policy and a `sample create` command. The sample generator is
confined to an empty directory outside existing SDLC projects and labels fixture decisions as
synthetic; it cannot approve gates in a real project. G1 BL-002, G2, and the revised G3 plan are
approved in the tracker; implementation and release readiness remain subject to task evidence,
human G4, and separate deployment approval.

CR-009 retains the tracker as the source of truth and projects changes one-way to GitHub. Lifecycle
workflows preview sync changes and require explicit confirmation before writes; declined syncs
remain pending. Real sync stores issue numbers for milestones, active requirements and tasks so
local `validate` can identify missing mappings without network access. The warnings do not block
gates.

At G1 request, the tracker hashes each reviewed file using SHA-256 after line-ending
normalization. Approval verifies that those files still match, then snapshots the exact files
and requirement register with an approver/time manifest. Post-baseline edits require an
approved CR and produce a new G1 baseline. New deployment requests record the latest approved
baseline; previously published releases are not assigned inferred baselines. CR-001–CR-006 can
be imported as `historical` only after implementation and explicit user confirmation; those
records do not authorize future edits. GitHub Actions and the existing Python unittest suite
validate the framework; no runtime service is added.

**Technology:** existing Python 3.10+ standard library, JSON state, Markdown, Git, and GitHub
Actions. No additional runtime dependency is proposed.

For CR-019, the approved [architecture section 23](../design/architecture.md) and
[ADR-016](../adr/ADR-016-export-first-client-handover.md) define a version-controlled
installation manifest, an external reviewable plan bound to the committed tree, a separately
confirmed local export, and integrity/dependency verification. Missing or changed ownership
evidence requires explicit classification; no source, Git history, or remote service is mutated.

For CR-022, approved G2 [architecture section 25](../design/architecture.md) and
[ADR-018](../adr/ADR-018-product-documentation-lifecycle.md) define an owner-controlled,
disabled-by-default capability. Structured task outcomes identify updated document paths or a
reasoned no-update decision. Enablement preflights all non-cancelled feature/change/bug tasks,
including completed history. User, developer, operations, and handover documents use established
repository paths; CLI checks do not certify content accuracy. Implementation follows the
G3-approved [delivery plan](../plan/delivery-plan.md).

## 5. Deliverables

1. Deployment requests linked to the latest approved requirement baseline.
2. A deterministic Markdown requirements-history report covering approved baselines, CRs,
   revisions, historical imports, releases, and current requirements.
3. Snapshot-based standalone approved SRS editions with approval metadata and a grouped register
   appendix.
4. Human-readable baseline comparisons while preserving JSON as the default output.
5. Historical CR import that records external approval provenance without granting authority.
6. Optional requirement areas, SRS document-control validation, and area-grouped templates.
7. Focused migration, regression, documentation, traceability, and governance tests.
8. Risk-based verification tiers, with rationale and evidence recorded in change, test, and
   review artifacts.
9. A reusable synthetic sample project for phase-scoped walkthroughs, with isolation and
   synthetic-approval safeguards.
10. Required GitHub Project reconciliation and local unsynced-item warnings, without a network
    dependency in `validate`.
11. An optional UX workflow with a responsive static prototype, owner approval and Anti-AI-Slop
    design-system rules for products that choose to enable it.
12. A brownfield adoption workflow, existing-code baseline, evidence-based discovery and
    merge-safe installation, with no modification to product source files.
13. Impact-based brownfield change/fix workflows, incremental requirements, existing-test
    evidence, and owner-configured verification commands.
14. Read-only code impact and regression-scope analysis, existing CI/CD evidence links,
    preview-first GitHub backlog imports, and safe parallel tracker reconciliation.
15. A BA requirements workspace for maturity, endorsements, linked Q/D records, immutable
    discussion rounds, change triage, clarification addenda, affected-only pauses, and
    stakeholder-readable baseline differences.
16. An ownership manifest and reviewed export/verification workflow for framework-free client
    handover, preserving the original repository and explicitly resolving ambiguous files.
17. A previewable, ownership-aware framework upgrade for existing adopters, including cautious
    obsolete-file handling and explicit tracker migration only where needed.
18. An opt-in product documentation lifecycle with structured task outcomes, four document
    templates, and CLI/release checks.

## 6. Delivery plan

| Item | Preliminary estimate |
|---|---|
| Target release | Future release after the G3-approved CR-022 plan is implemented, version/date TBD; subject to G4 readiness and separate deployment approval |
| Schedule and target dates | CR-018: four planned iterations; CR-019 and CR-022: three planned one-week iterations each; approval-based, no fixed calendar date |
| Effort | CR-007: 14.5 provisional person-days across 10 tasks; CR-008: 8.5 across six tasks; CR-009: 7.5 across five tasks; CR-018: 18 across 14 tasks; CR-019: 13.5 across 10 tasks; CR-022: 11 across seven tasks. Estimates are provisional and exclude approval/review wait time. |
| Team and roles | One developer; Parimal Shere is product owner and approver; no additional capacity or reviewer availability is assumed |
| Cost | [Input needed — no rates, budget, or billable team capacity were provided] |

The estimate covers only the CR-007 backlog T-061–T-070 in
[delivery-plan.md](../plan/delivery-plan.md); it is provisional, not a schedule or cost
commitment. The three iterations are a planning cadence, not fixed dates. The CR-008 estimate
is recorded in the approved revised G3 plan. The CR-009 estimate is recorded in its approved plan.
The CR-018 estimate and four-iteration sequencing are detailed in
[delivery-plan.md](../plan/delivery-plan.md). The CR-019 estimate and three-iteration sequencing
are provisional and are detailed in the G3-approved plan.
For CR-022, the approved plan covers M50–M52 and T-174–T-180. The estimate and iteration
sequence are not a delivery date or cost commitment.

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Legacy tracker states lack artifact hashes | Existing users could be blocked | Treat prior approved gates as legacy/unbound with warnings; test a v1.1.0 fixture |
| Requirements can change while tasks are underway | Work may implement unapproved scope | Require an approved CR, re-request G1, and block work linked to change-pending requirements |
| Snapshot or approval metadata can drift | Audit may not identify what was approved | Hash normalized content, store exact copies and manifest, and test tamper detection |
| CLI approver names are not identity proof | A typed name could be misattributed | Keep approvals interactive; use repository branch protection and GitHub reviewers for hosted identity |
| Text search misses indirect CR impact | Affected artifacts may be overlooked | Label impact results as candidates and require stakeholder review |
| Historical CRs appear to have tracker approval | Audit confidence could be overstated | Use a separate historical status, preserve source-document hashes, and show that approval occurred outside the tracker |
| A release is linked to an incorrect baseline | Release traceability becomes misleading | Capture only the latest approved baseline at deployment request; leave legacy releases explicitly unlinked |
| Estimates or costs are interpreted as commitments | Budget/schedule expectations could be misleading | Keep unknown values as `[Input needed]`; re-estimate and obtain stakeholder input at G3 |
| A change is assigned too low a verification tier | Affected behavior may not receive enough review | Use objective tier rules, record rationale, require owner risk acceptance for a downgrade, and retain G3 for lifecycle or approval changes |
| Synthetic fixture decisions are mistaken for human approvals | A walkthrough could appear to bypass governance | Mark all fixture decisions synthetic, label them in `status` and `validate`, and prohibit fixture writes inside existing projects |
| Tracker changes are not published to GitHub | Project boards and issue reports become stale | Require a dry-run and explicit confirmation in lifecycle workflows, and warn about missing issue numbers when sync is configured |
| Discovery guesses at undocumented product conventions | Generated guidance could contradict the codebase | Require source paths for findings, mark unobserved facts as open questions, and have the owner review the adoption artifacts at G1 |
| Installer integration changes existing instruction content | Product guidance could be lost or altered | Replace only marker-delimited framework content; test idempotency, outside-marker preservation, and dry-run behavior |
| Configured verification commands have side effects or vary by platform | Tests may alter data or produce inconsistent evidence | Use named validated entries, disclose execution context, require owner authorization before first execution, and define platform/time-limit safeguards in design |
| Code impact matches are mistaken for confirmed blast radius | Affected code or regression coverage could be missed | Report candidates with evidence and uncertainty; require owner confirmation and preserve unresolved impacts as open |
| Existing pipeline or issue integration changes adopter systems unexpectedly | Delivery may be disrupted or external backlog records modified | Link evidence and preview selected issue mappings before import; do not modify pipeline configuration or external issues |
| Parallel tracker reconciliation overwrites records or approvals | Traceability and human decisions could be lost | Detect conflicts before acceptance, preserve audit history and approval records, and require human resolution for ambiguity |
| Handover misclassifies framework or product files | Product content may be omitted or internal tooling may be transferred | Use a versioned ownership receipt as evidence; require explicit owner classification for missing or changed receipts; bind export to reviewed paths and hashes |
| A handover plan becomes stale or writes to an unsafe destination | Delivered files may differ from reviewed scope or overwrite content | Recheck source revision and hashes, require a new destination, stage and verify before publishing, and require explicit confirmation |
| Static checks miss an excluded framework dependency or restricted content | Client delivery may be incomplete or disclose material | Block known build/CI/operational references, flag uncertain matches, and require owner confidentiality and rights review; do not claim automated completeness |
| An upgrade overwrites customized files or drops legacy tracker data | Product guidance or lifecycle records may be lost | Compare against installation fingerprints, preserve modified or ambiguous files, preview obsolete-file handling and any versioned migration, and require explicit owner action |
| Documentation is stale, incomplete, or unsafe for client operations | Users may follow incorrect procedures or sensitive details may be exposed | Ground drafts in approved sources, mark unknowns as input needed, prohibit secrets, and require human review |
| Opting in requires substantial backfill for historical tasks | Adoption may be delayed or validation may remain blocked | Preview the non-cancelled code-task inventory with `docs status`; record updated paths or reasoned no-update outcomes before enabling |

## 8. Assumptions and dependencies

- The repository remains the source of truth, with Git history and review protections available.
- G1 BL-001, G2, and G3 are approved for CR-007. The prior G3 approval for CR-005/006 was not
  reused.
- G1 BL-002, G2, and the revised G3 plan are approved for CR-008. Implementation follows the
  approved T-072–T-077 backlog; approval does not authorize release or deployment.
- CR-009 REQ-038 is baselined in BL-003 and its delivery plan has G3 approval. Work proceeds
  against the approved T-078–T-082 backlog; release remains subject to G4 and deployment approval.
- Approval names remain human-entered and no allow-list is introduced.
- The user selected approval-based scheduling and the standard definition of done. Iteration
  cadence follows each approved delivery plan; no fixed calendar dates or additional team
  capacity are assumed.
- Costs, target dates, rates, and budget have not been supplied.
- The prior v1.1.0 and v1.2.0 releases remain unlinked to a requirement baseline because none
  was recorded at release time.
- CR-013 REQ-046 to REQ-048 are baselined in BL-006. Phase 1 does not include Azure DevOps
  integration or multi-developer tracker state.
- CR-014 requirements REQ-049 to REQ-052 are baselined in BL-007; its affected G2/G3 reviews
  are approved and its release was published as v1.8.0.
- CR-015 requirements REQ-053 to REQ-055 were baselined in BL-008; Q-017 (evidence formats)
  and Q-018 (parallel tracker reconciliation) were answered by
  [ADR-012](../adr/ADR-012-brownfield-impact-integrations-and-parallel-delivery.md).
- CR-016 follows up on candidate review findings. The REQ-055 clarification retains every
  appended audit event occurrence even when records have identical content. The follow-up
  affects G1 (requirements evidence), G2 (reconciliation design), and G3 (fix and regression plan);
  re-request them in that order.
- CR-018 REQ-057–REQ-064 are baselined in BL-011, and the G2 design and G3 plan are approved.
  Implementation progress and evidence remain in the tracker; G4 and deployment decisions are
  separate human approvals. The plan assumes one framework maintainer and the existing
  BA/product owner and reviewer availability as supplied; no fixed date or extra capacity is
  assumed.
- CR-019 REQ-065–REQ-067 are baselined in BL-012, with G2 and G3 approvals recorded.
  The selected delivery context is one developer, three one-week iterations,
  no committed date, and the repository's standard definition of done.
- CR-022 REQ-069 is baselined in BL-015 and its affected G2/G3 decisions are recorded in the
  tracker. No release date is committed.
- Changes to the proposal after design and planning will be marked with the applicable baseline
  and refreshed inputs.

## 9. Approval

G1, G2, and G3 are approved for CR-007. Implementation proceeds under the approved plan and
tracker task evidence; this proposal does not authorize a release or deployment. Proposal sign-off
is optional and does not replace G1, G2, or G3. CR-008 G1 is approved in BL-002, and its G2 and
revised G3 plan are approved. Current CR-009 gate decisions and task progress are recorded in the
tracker. CR-013 requirements are baselined in BL-006 and its release was published as v1.7.0.
CR-018 requirements are baselined in BL-011, and its G1, G2, and G3 approvals are recorded.
Implementation progress remains in the tracker; this proposal does not authorize a release or
deployment.
CR-014 requirements are baselined in BL-007; its affected G2/G3 reviews are approved and its
release was published as v1.8.0. The tracker recorded G1, G2, and G3 approvals for CR-015
before this revision. Those decisions do not cover CR-016. This proposal does not authorize
a release or deployment.
CR-019 requirements are baselined in BL-012 and its G1, G2, and G3 approvals are recorded.
This proposal does not authorize release or deployment.
CR-022 REQ-069 is baselined in BL-015; G2 and fresh G3 approval are recorded. The proposal does
not authorize release or deployment.
CR-023 REQ-070 is baselined in BL-016, and its G2 design and affected G3 plan are approved.
An owner can retire an unused approval after a later deployment of the same version to the
same environment succeeds, without changing the published release. The
[delivery plan](../plan/delivery-plan.md) records the estimate and verification scope. G4 and
deployment approval remain separate.
