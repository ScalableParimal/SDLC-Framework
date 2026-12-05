# Project Proposal — Requirement Lifecycle Governance

| Document control | Value |
|---|---|
| Status | G1, G2, and G3 approved for CR-007; implementation in progress |
| Version | 0.4 |
| Date | 2026-12-05 |
| Source baseline | BL-001; CR-007 requirements and G2-approved ADR-006 |
| Decision authority | ScalableParimal |

## 1. Executive summary

Extend the existing Agentic SDLC Framework so teams can identify the initial and latest approved
requirements, see the change requests applied between baselines, and obtain a complete standalone
SRS edition tied to the release that implemented it. CR-007 adds release-to-baseline links,
deterministic history reports, approved SRS editions, readable baseline diffs, explicitly
historical imports for older CRs, and optional requirement areas. The implementation extends the
current tracker and workflows rather than introducing a new agent, external requirements service,
or database.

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
- Retain the existing security-testing and GitHub project-management capabilities; this proposal
  does not redesign them.

Traceability for this change: REQ-029, REQ-030, REQ-031, REQ-032, REQ-033, REQ-034, and REQ-035.
The complete active must-have set is REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006,
REQ-008, REQ-009, REQ-010, REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017,
REQ-018, REQ-019, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, REQ-028, REQ-029, REQ-030,
REQ-031, and REQ-034. Should-priority requirements are REQ-020, REQ-021, REQ-032, REQ-033, and
REQ-035. See [CR-005](../requirements/changes/CR-005-requirement-lifecycle-governance.md),
[CR-006](../requirements/changes/CR-006-exact-approval-hash.md), and
[CR-007](../requirements/changes/CR-007.md) for requirement evolution and decisions.

### Out of scope

- A new specialized AI agent or an external requirements service.
- An approver registry or identity provider; `--by` remains a human-entered name.
- Automatic Word/PDF generation, electronic signatures, or certification claims.
- Runtime deployment or changes to the published v1.1.0 release.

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

## 6. Proposed delivery plan

| Item | Preliminary estimate |
|---|---|
| Target release | v1.3.0, subject to G4 readiness and deployment approval |
| Schedule and target dates | Three one-week iterations as approved at G3; approval-based, no fixed calendar date |
| Effort | 14.5 provisional person-days across 10 tasks; excludes approval/review wait time |
| Team and roles | Product owner/final approver: ScalableParimal; AI assistant supports implementation, tests, documentation and evidence after G3; additional capacity unknown |
| Cost | [Input needed — no rates, budget, or billable team capacity were provided] |

The effort covers the CR-007 backlog T-061–T-070 in
[delivery-plan.md](../plan/delivery-plan.md); it is provisional, not a schedule or cost
commitment. The three iterations are a planning cadence, not fixed dates.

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

## 8. Assumptions and dependencies

- The repository remains the source of truth, with Git history and review protections available.
- G1 BL-001, G2, and G3 are approved for CR-007. The prior G3 approval for CR-005/006 was not
  reused.
- Approval names remain human-entered and no allow-list is introduced.
- The user selected approval-based scheduling, one-week iterations, and the standard definition
  of done. ScalableParimal is the final approver; no additional team capacity is assumed.
- Costs, target dates, rates, and budget have not been supplied.
- The prior v1.1.0 and v1.2.0 releases remain unlinked to a requirement baseline because none
  was recorded at release time.
- Changes to the proposal after design and planning will be marked with the applicable baseline
  and refreshed inputs.

## 9. Approval

G1, G2, and G3 are approved for CR-007. Implementation proceeds under the approved plan and
tracker task evidence; this proposal does not authorize a release or deployment. Proposal sign-off
is optional and does not replace G1, G2, or G3.
