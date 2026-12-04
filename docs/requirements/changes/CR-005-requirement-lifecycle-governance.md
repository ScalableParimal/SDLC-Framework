# CR-005: Requirement lifecycle governance (notes → SRS → proposal → approval → change control)

Requested by: ScalableParimal · Date: 2026-12-04 · Urgency: Medium · Status: CR approved; G1 re-baseline pending

## Description and rationale

The framework should manage the complete requirement lifecycle when a repository starts with
only basic, incomplete discussion notes:

1. analyse the notes, find gaps and ambiguities, ask clarification questions and generate an
   industry-standard SRS
2. generate a Project Proposal consistent with the finalised requirements
3. allow implementation planning only after the requirement document is formally approved
4. control post-approval requirement changes with impact analysis, approval before change,
   complete change records, version history and auditable previous baselines

The assessment in [gap-analysis-requirements-lifecycle.md](../../review/gap-analysis-requirements-lifecycle.md)
found that elicitation, clarification and the G1 gate exist, but verified that planning can
start before G1, that work on a changed requirement continues while its change is unapproved,
that approvals are not bound to the reviewed document content, that CR decisions are not recorded
as human approvals, that requirement history keeps no old/new values, and that no proposal
template exists.

## Impact analysis

| Area | Impact |
|---|---|
| Requirements (REQ IDs) | Adds requirement-lifecycle capabilities REQ-019 to REQ-026 and originally REQ-027. Approved CR-006 supersedes REQ-027 with REQ-028 to preserve exact approval hashes. REQ-001 to REQ-018 are unchanged. |
| Design / ADRs | Extends the tracker data model: artifact hashes on gates, baseline records and snapshots, a change-request register, requirement revision history and optional `rationale`/`verification` attributes. Adds gate checks to `task add`, `milestone add` and `task update`. Needs an ADR (baselines and change control) and G2 re-approval. |
| Workflows / templates | `intake.md`, `change.md`, `docs.md`, `plan.md`, `start.md`, `core/lifecycle.md`; `templates/srs.md`, `open-questions.md`, `change-request.md`; new `templates/proposal.md` and `templates/requirements-review.md`. The single SDLC agent is reused; no new agent. |
| Tasks | New change tasks after G2/G3. All 46 existing tasks are terminal and unaffected. |
| Tests | New regression tests in `sdlc/tools/test_sdlc.py`, including the three probes from the gap analysis. The existing 118 tests must still pass. |
| Existing projects (migration) | Projects that already approved G1 keep working. Requirement edits after a baseline need an approved CR from this release onward; pre-existing approvals have no hash and are reported as "unbound (legacy)" rather than failed. The new pre-G1 planning block only affects projects that have not yet approved G1. |
| Deployed environments | v1.1.0 GitHub Release is unaffected. This change targets v1.2.0. |
| Effort / schedule / risk | About 3-4 days. Risks: stricter checks could block existing users (mitigated by legacy handling and clear error messages); line-ending differences changing hashes on Windows/Linux checkouts (mitigated by hashing normalised text); snapshot growth (small Markdown/JSON files only). |

## Options

| Option | Pros | Cons |
|---|---|---|
| Workflow/template changes only | Small | Leaves verified enforcement gaps; relies on the AI following text |
| Tracker enforcement + workflow/template changes (recommended) | Closes the verified gaps; auditable | Medium effort; G2 re-approval |
| External requirements tool integration (Jira, Azure DevOps) | Rich UI | Out of scope; breaks the repository-as-source-of-truth model |

## Decision (by whom, when)

ScalableParimal decided on 2026-12-04:

1. **Proposal timing:** generate the proposal after G1 with a preliminary solution and rough
   estimates; refresh it after G2/G3 with the chosen architecture, technology and plan. No new
   gate; proposal sign-off is optional.
2. **Change approval:** two-step. A human-only `cr approve` is required before baselined
   requirements are edited; the updated baseline is then re-approved at G1.
3. **Approvers:** keep the current model. Approvals stay human-only and interactive, with the
   approver's name given as `--by "<ApproverName>"`. No approver register. Approval attribution,
   originally REQ-027, was superseded by REQ-028 under approved CR-006: the name is mandatory and
   non-blank for gate, CR and deployment decisions; approver and time appear in baseline manifests
   and CR records; G1 approval does not modify the reviewed SRS.
4. **Baseline snapshots:** stored under `docs/requirements/baselines/BL-<n>/`, visible to
   reviewers.
5. **Scope:** requirement-lifecycle capabilities REQ-019 to REQ-026 and approval attribution
   (originally REQ-027, superseded by REQ-028) as v1.2.0, delivered through G1, G2 and G3 before
   implementation.
