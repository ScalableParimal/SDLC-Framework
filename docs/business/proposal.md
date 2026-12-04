# Project Proposal — Requirement Lifecycle Governance

| Document control | Value |
|---|---|
| Status | Updated against the G3-approved delivery plan; estimates remain provisional |
| Version | 0.3 |
| Date | 2026-12-04 |
| Source baseline | G1-approved CR-005/CR-006 requirements and G2-approved architecture |
| Decision authority | ScalableParimal |

## 1. Executive summary

Enhance the existing Agentic SDLC Framework so teams can progress from incomplete discussion
notes to a reviewed SRS, a consistent Project Proposal, controlled requirements approval, and
auditable requirement changes. The implementation will extend the current tracker and workflows
rather than introduce a new agent, external requirements service, or database.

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
- Retain the existing security-testing and GitHub project-management capabilities; this proposal
  does not redesign them.

Traceability: REQ-019, REQ-020, REQ-021, REQ-022, REQ-023, REQ-024, REQ-025, REQ-026, and REQ-028.
See [CR-006](../requirements/changes/CR-006-exact-approval-hash.md) for the supersession history.

The other active must requirements remain part of the product baseline and are retained without
scope change: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-008, REQ-009, REQ-010,
REQ-011, REQ-012, REQ-013, REQ-014, REQ-015, REQ-016, REQ-017, and REQ-018. REQ-019, REQ-022,
REQ-023, REQ-024, REQ-025, REQ-026, and REQ-028 are the in-scope must requirements for this
change. REQ-020 and REQ-021 are in-scope should requirements.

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
append-only audit log.

At G1 request, the tracker hashes each reviewed file using SHA-256 after line-ending
normalization. Approval verifies that those files still match, then snapshots the exact files
and requirement register with an approver/time manifest. Post-baseline edits require an
approved CR and produce a new G1 baseline. GitHub Actions and the existing Python unittest
suite validate the framework; no runtime service is added.

**Technology:** existing Python 3.10+ standard library, JSON state, Markdown, Git, and GitHub
Actions. No additional runtime dependency is proposed.

## 5. Deliverables

1. IEEE 29148-aligned SRS template and requirements-analysis checklist.
2. Proposal template and consistency checks integrated into `/sdlc-docs`.
3. Requirement quality warnings and optional rationale/verification attributes.
4. G1 hash verification and versioned, tamper-evident baseline snapshots.
5. Tracker-backed CR register, impact analysis, interactive approval/rejection, and CR-linked
   requirement updates.
6. Requirement field-level revision history and task/milestone/work-start guards.
7. Migration-aware validation, documentation, unit tests, and governance CI coverage.

## 6. Proposed delivery plan

| Item | Preliminary estimate |
|---|---|
| Target release | v1.2.0, subject to release readiness and deployment approval |
| Schedule and target dates | Four one-week iterations after G3 approval; no fixed calendar date |
| Effort | 18.5 provisional person-days across 14 tasks; excludes approval/review wait time |
| Team and roles | One human product owner/approver plus AI implementation, test, and documentation support; capacity beyond these roles is unknown |
| Cost | [Input needed — no rates, budget, or billable team capacity were provided] |

The effort replaces the earlier 3–4 day gap-analysis estimate, which preceded task
decomposition. The updated estimate is based on the registered T-047–T-060 backlog in
[delivery-plan.md](../plan/delivery-plan.md); it is not a schedule or cost commitment. The four
iterations are a planning cadence, not fixed dates.

## 7. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Legacy tracker states lack artifact hashes | Existing users could be blocked | Treat prior approved gates as legacy/unbound with warnings; test a v1.1.0 fixture |
| Requirements can change while tasks are underway | Work may implement unapproved scope | Require an approved CR, re-request G1, and block work linked to change-pending requirements |
| Snapshot or approval metadata can drift | Audit may not identify what was approved | Hash normalized content, store exact copies and manifest, and test tamper detection |
| CLI approver names are not identity proof | A typed name could be misattributed | Keep approvals interactive; use repository branch protection and GitHub reviewers for hosted identity |
| Text search misses indirect CR impact | Affected artifacts may be overlooked | Label impact results as candidates and require stakeholder review |
| Estimates or costs are interpreted as commitments | Budget/schedule expectations could be misleading | Keep unknown values as `[Input needed]`; re-estimate and obtain stakeholder input at G3 |

## 8. Assumptions and dependencies

- The repository remains the source of truth, with Git history and review protections available.
- G1, G2, and G3 approvals for CR-005/006 are recorded. G3 approves the delivery plan,
  not release or deployment.
- Approval names remain human-entered and no allow-list is introduced.
- Costs, target dates, team capacity, and budget have not been supplied.
- Changes to the proposal after design and planning will be marked with the applicable baseline
  and refreshed inputs.

## 9. Approval

This proposal reflects the approved delivery plan but does not itself authorize implementation.
Implementation planning starts after G2; implementation starts only after G3. Proposal
sign-off is optional and does not replace G1, G2, or G3.
