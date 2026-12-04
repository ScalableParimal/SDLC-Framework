# Gap analysis - requirement lifecycle (notes → SRS → proposal → approval → change control)

Date: 2026-12-04 · Framework version assessed: v1.1.0 (`d496944`) · Status: Decisions recorded in [CR-005](../requirements/changes/CR-005-requirement-lifecycle-governance.md)

## 1. Scope and method

This analysis assesses whether the framework can take a repository with only incomplete
requirement notes and manage the full requirement lifecycle:

1. requirement elicitation and SRS generation
2. project proposal generation
3. formal requirement approval before implementation planning
4. controlled requirement change after approval

Sources inspected: `AGENTS.md`, `sdlc/core/*`, `sdlc/workflows/*`, `sdlc/templates/*`,
`sdlc/tools/sdlc.py`, `.github/agents/sdlc.agent.md`, `.github/prompts/*` and this repository's
own `docs/` and `.sdlc/` state.

Reference standards (alignment only, no certification claim):

- ISO/IEC/IEEE 29148:2018 - SRS content, requirement characteristics (necessary, unambiguous,
  complete, singular, feasible, verifiable, correct, conforming) and attributes (ID, version,
  owner, priority, rationale, risk, verification method).
- ISO/IEC/IEEE 12207 and CMMI REQM - baselines, change control, bidirectional traceability.
- PMBOK integrated change control - impact analysis, change control decision before change,
  configuration (version) records.

Legend: ✅ implemented · 🟡 partial · ❌ missing.

## 2. Verified behaviour (probes run on 2026-12-04)

Probes used a disposable temporary project with the current `sdlc/tools/sdlc.py`.

| Probe | Result |
|---|---|
| `milestone add`, `task add --type feature`, and `task update T-002 --status in-progress` (chore) with G1 `not-requested` | All exited 0. Planning artifacts and non-code work can start before the requirements are approved. |
| `phase planning` with G1/G2 not approved | Refused (exit 2). Phase changes are gate-checked. |
| G1-G3 approved, then `req update REQ-001 --title ...`, `gate request G1`, then `task update T-001 --status in-progress` for a feature task linked to REQ-001 | Exited 0. Implementation of a changed requirement can continue while its change is unapproved. |
| `history.jsonl` after `req update` | Records `fields: ["title"]` only; the old and new values are lost. |
| This repository's `docs/requirements/srs.md` header | Still reads `Version: 0.1 · Status: Draft` after four approved G1 baselines; document versioning is manual and drifted. |

## 3. Capability assessment

### 3.1 Requirement document generation

| Capability | Status | Evidence / gap |
|---|---|---|
| Read raw notes without modifying them | ✅ | `intake.md` §1; sources never edited |
| Extract goals, users, functional/NFR, constraints, data, integrations | ✅ | `intake.md` §1 |
| Detect gaps, ambiguities, contradictions, unmeasurable terms | 🟡 | Instruction exists but has no checklist; analysis is not recorded for review |
| Interactive clarification (3-5 questions, defaults, logged answers) | ✅ | `intake.md` §2, `open-questions.md` |
| SRS structure aligned with IEEE 29148 | 🟡 | `templates/srs.md` lacks document control (version, revision history, approvals), references, product perspective, operating environment, interface categories, quality-attribute categories, verification method, traceability, rationale |
| Requirement quality checks (unambiguous, singular, verifiable) | 🟡 | `validate` only warns on missing acceptance criteria |
| Requirement attributes (rationale, verification method, owner) | ❌ | Register stores ID, title, type, priority, source, acceptance only |

### 3.2 Proposal document generation

| Capability | Status | Evidence / gap |
|---|---|---|
| Proposal template (scope, solution, architecture, technology, deliverables, timeline, effort, risks, cost) | ❌ | Only `business-case.md` (costs/benefits) and `brd.md` exist |
| Workflow step that produces a proposal after requirements are final | ❌ | `docs.md` lists BRD, business case, user guide, updates |
| Consistency with the SRS (REQ IDs in scope exist, are active, and all *must* REQs are covered) | ❌ | No check |
| No invented figures | ✅ | `docs.md` step 2 (`[Assumption]`, `[Input needed]`) |

### 3.3 Requirement approval gate before implementation planning

| Capability | Status | Evidence / gap |
|---|---|---|
| Formal human-only approval (interactive, typed confirmation, audit log) | ✅ | `gate approve` + `confirm_human`; `validate` audits history |
| Phase order enforced (`design` needs G1, `planning` needs G2) | ✅ | `PHASE_GATE`, verified |
| Planning activities blocked until G1 | 🟡 | `task add`, `milestone add` and non-code task starts are not gate-checked (verified) |
| Authorised stakeholder | 🟡 | `--by` is free text and not shown in approved documents; no approver register per gate (register not adopted; REQ-028 makes the name mandatory and visible in manifests and CR records) |
| Approval bound to the exact reviewed document version | ❌ | No content hash at request/approval; artifacts can change unnoticed |
| Structured requirement review record | 🟡 | Only a rejection note; no review checklist |

### 3.4 Requirement change management

| Capability | Status | Evidence / gap |
|---|---|---|
| CR document with impact analysis and options | ✅ | `change.md`, `templates/change-request.md` |
| Automatic identification of affected requirements, tasks, tests, documents, ADRs, deployments | ❌ | Impact analysis is manual |
| CR register with status in the tracker | ❌ | CRs exist only as Markdown |
| Approval **before** applying the change | 🟡 | Decision is captured in chat and the CR file; it is not a recorded human-only decision; requirement edits are applied (as `change-pending`) before any recorded approval |
| Work on changed requirements paused until re-approval | ❌ | Verified: code task started while G1 was pending |
| Requirement revision history (old → new, revision number, CR link) | ❌ | Verified: only field names logged |
| Previously approved versions available for audit | 🟡 | Only through git history; no named baseline versions or snapshots |
| Removed requirements retained | ✅ | `removed` status |
| Re-approval of affected gates | ✅ | `change.md` step 5 |

## 4. Remediation plan (proposed)

All items extend the existing tracker, workflows, templates and the single **SDLC** agent. No
new agent is needed.

| # | Proposed requirement | Change | Closes |
|---|---|---|---|
| 1 | REQ-019 IEEE 29148-aligned SRS and elicitation checklist | Expand `templates/srs.md` (document control, revision history, approvals, references, product perspective, interfaces, quality attributes, verification method, traceability). Add a gap-analysis checklist and a requirements-analysis record to `intake.md` and `templates/open-questions.md`. | 3.1 |
| 2 | REQ-020 Requirement quality checks | `validate` warns on vague terms (fast, user-friendly, etc., TBD, and/or, as appropriate) in titles and acceptance criteria. Optional `--rationale` and `--verification {test,inspection,analysis,demonstration}` attributes. | 3.1 |
| 3 | REQ-021 Project proposal | New `templates/proposal.md`; proposal step in `intake.md`/`docs.md`; `validate` checks that the proposal references only active REQ IDs and covers every *must* requirement. | 3.2 |
| 4 | REQ-022 No planning before requirement approval | `task add`, `milestone add` and any task start require an approved G1 baseline; while a requirement change is pending, tasks linked to `change-pending` requirements cannot start or complete. | 3.3, 3.4 |
| 5 | REQ-023 Approval bound to content, with baseline snapshots | Record SHA-256 of each artifact at `gate request`; `gate approve` refuses if any artifact changed since the request. On G1 approval, write an immutable baseline snapshot (artifacts + requirement register + manifest) and assign baseline version `BL-n`. `baseline list/show/diff`; `validate` errors if a snapshot was modified. | 3.3, 3.4 |
| 6 | REQ-024 Change request register with approval before change | `cr add`, `cr impact` (requirements, tasks, tests, ADRs, documents that mention the REQ IDs, deployments), human-only `cr approve`/`cr reject`. After the first baseline, `req add`/`req update` require `--cr CR-xxx` that is approved. G1 approval closes approved CRs as `baselined`. | 3.4 |
| 7 | REQ-025 Requirement revision history | Each requirement keeps a revision number and `history` of old → new values with CR ID and time; `req history REQ-xxx`. | 3.4 |
| 8 | REQ-026 Documentation and migration | Update `README.md`, workflows, `lifecycle.md`, `CHANGELOG.md`; existing projects keep working (pre-existing approvals without hashes are reported as legacy). | all |
| 9 | REQ-028 Named approver on every approval | Keep the current model chosen by the user: human-only interactive approval with `--by "<ApproverName>"`. Make the name mandatory and non-blank for gate, CR and deployment decisions; show approver and time in baseline manifests and CR records; `validate` errors on approval records without a name. Do not edit the approved SRS after G1. **No approver register or allow-list.** REQ-027 was retired because the tracker cannot replace an existing acceptance criterion. | 3.3 |

Validation: unit tests in `sdlc/tools/test_sdlc.py` for each rule (including the three probes
above as regressions), `test_docs.py`, `sdlc.py validate`, and the governance CI workflow.

Delivery: through this repository's own lifecycle as **CR-005** (G1 → G2 → G3 → implement →
test → review → G4), targeted at v1.2.0. Estimated effort: about 3-4 days.

## 5. Are the missing items worth having?

| Item | Recommendation | Reason |
|---|---|---|
| Block planning before G1 (REQ-022) | **Must** | It is your explicit rule and the probe shows it is not enforced. |
| Pause work on changed requirements (REQ-022) | **Must** | Otherwise unapproved scope can be built and shipped. |
| Approval bound to content + baseline snapshots (REQ-023) | **Must** | An approval is meaningless if the document can change afterwards; auditors need the exact approved version. |
| Recorded CR approval before change + CR register (REQ-024) | **Must** | Standard change control; the current decision lives only in chat. |
| Requirement revision history (REQ-025) | **Should** | Needed for complete change records; git diff alone is hard for non-developers. |
| Proposal template + consistency check (REQ-021) | **Should** | Common commercial need; cheap to add. Keep estimates as `[Input needed]` unless provided. |
| IEEE 29148 SRS template + elicitation checklist (REQ-019) | **Should** | Improves completeness at low cost. |
| Vague-term lint (REQ-020) | **Should** | Cheap and catches common defects; warnings only. |
| Mandatory named approver on every approval (REQ-028; REQ-027 superseded) | **Must** | Cheap; makes every approval attributable in the audit trail and baselines without an identity system. |
| Authorised approver register | **Could** (not adopted) | Useful governance hint, but a local CLI cannot prove identity. Real enforcement belongs in GitHub (CODEOWNERS, protected branches, environment reviewers). |
| A separate proposal approval gate | **Not recommended** | Adds ceremony; record proposal sign-off as an optional decision instead. |
| New specialised agents (BA agent, PM agent) | **Not recommended** | The single SDLC agent already routes by workflow; more agents add drift without new capability. |
| Built-in Word/PDF generation, e-signatures | **Not recommended** | Keep Markdown as source; optional pandoc export already documented; signatures belong in an external system. |
| Full IEEE attribute set (stability, difficulty, owner per requirement) | **Not recommended now** | High data-entry cost with little benefit for small teams; rationale and verification method cover most value. |
