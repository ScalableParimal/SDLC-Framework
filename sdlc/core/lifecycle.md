# Lifecycle, gates and artifacts

The lifecycle is a sequence of phases separated by **human approval gates**. The state
tracker (`sdlc/tools/sdlc.py`) enforces the gate order. AI assistants prepare evidence, and
humans make the decisions.

```
intake ─► requirements ─[G1]─► design ─[G2]─► planning ─[G3]─► implementation ⇄ testing ⇄ review ─[G4]─► release ─[deploy approval]─► operations
                                                                     ▲                                                                   │
                                                                     └──────────── change requests (/sdlc-change) · defects (/sdlc-fix) ◄─┘
```

| Phase | Workflow (Copilot prompt) | Main artifacts | Exit gate |
|---|---|---|---|
| Intake & requirements | `/sdlc-intake` | `docs/requirements/srs.md`, `open-questions.md`, requirements register | **G1 Requirements baseline** |
| Design | `/sdlc-design` | `docs/design/architecture.md`, ADRs in `docs/adr/` | **G2 Architecture & design** |
| Planning | `/sdlc-plan` | `docs/plan/delivery-plan.md`, tasks in the tracker | **G3 Delivery plan** |
| Implementation | `/sdlc-implement` | code + tests, task evidence | – |
| Testing | `/sdlc-test` | `docs/test/test-plan.md`, `docs/test/test-report-<ver>.md` | – |
| Review | `/sdlc-review` | `docs/review/review-<ver>.md` | **G4 Release readiness** |
| Release & deploy | `/sdlc-deploy` | `docs/release/deployment-plan-<ver>.md`, `release-notes-<ver>.md` | **Deployment approval** for each environment |
| Operations | `/sdlc-fix`, `/sdlc-change` | bug reports, change requests | loops back |

Cross-cutting workflows can run in any phase:

- [`/sdlc-ux`](../workflows/ux.md): optional UX work starts after G1, with approval after G2.
  If enabled, UX approval for the current baseline is required before a new G3 request and
  before starting a task marked UI. Enabling after G3 does not revoke the approved G3.
- `/sdlc-status`: project management, status report, risks and next steps; requirement provenance
  is available through `req report`.
- `/sdlc-docs`: business documents such as the BRD, business case, user guide and stakeholder update.
- `/sdlc-change`: change request impact analysis and re-baselining.
- `/sdlc-fix`: defect triage, root cause analysis, a regression test and the fix.

## Gate rules (enforced by the tracker)

| Rule | Enforcement |
|---|---|
| Gates are approved in order G1 → G4 | `gate request` refuses out of order |
| Entering design/planning/implementation/release needs G1/G2/G3/G4 | `phase` refuses |
| G1 needs registered requirements, G3 needs planned tasks | `gate request` refuses |
| Planning entries and work status transitions require G1 | `task add`, `milestone add`, and `task update` refuse |
| G4 needs every task to be done or cancelled | `gate request` refuses |
| Code tasks (feature/change/bug) start only after G3 | `task update --status in-progress` refuses |
| Enabled UX requires explicit code-task classification and approval before starting UI work | `task add/update --ui` or `--no-ui`; `task update --status in-progress` checks scope and approval |
| A task is done only with evidence | `task update --status done` refuses |
| Deployments need G4 and a per-deployment human approval | `deploy request` / `deploy approve` |
| New deployment requests record the latest approved requirement baseline; unresolved requirement changes are reported and legacy releases stay unlinked | `deploy request`, `deploy list`, `trace` |
| An unused deployment approval can be superseded only by a named human after a later matching deployment succeeds; supersession cannot authorize execution | `deploy supersede`, `deploy check`, `validate` |
| Approvals need a named human with typed confirmation | `gate approve`, `cr approve`, `deploy approve` |
| New gate approvals verify reviewed evidence; G1 records a versioned snapshot | `gate request`, `gate approve`, `baseline list/show/diff`, `validate` |
| Post-baseline requirement edits need an approved CR and record field-level revisions | `req add --cr`, `req update --cr`, `req history` |
| Work linked to pending requirement changes pauses until G1 baselines them | `task update` refuses |
| Gate and CR decisions and deployment approvals must match human decisions in `history.jsonl` | `validate` (also run in CI by `.github/workflows/sdlc-governance.yml`) |
| Optional risk routing: only a named human enables it or assigns Minor/Standard/Major; unassigned, uncertain or stale classes route as Major | `risk-routing enable`, `cr risk`, `bug risk`, `validate` |
| A combined change review approves only affected G1–G3 gates, rechecks artifact hashes, and never covers G4 or deployment | `change-review request/approve/reject`, `validate` |
| Optional GitHub approval evidence: when a named human enables it, approvals also need a verified GitHub PR review (CODEOWNER, reviewed-commit digests) or environment approval; refuses with no tracker-only fallback | `github-approvals enable`, `approvers map`, `--github-pr`, `--github-run`, `validate` |

## Requirement history and release evidence

- `baseline list`, `baseline show`, and `baseline diff` inspect approved snapshots;
  `baseline edition BL-n` generates a standalone approved SRS from an integrity-verified snapshot.
- `req report` generates a deterministic history of source documents, approved baselines, CRs,
  revisions, historical imports, deployments, and current requirements. Use
  `req report --out <path>` for another project-relative output.
- A deployment record links to the baseline captured by the tracker. Never infer a baseline for
  a release that predates this recording; it remains unlinked.
- Supersession preserves the source approval and baseline and records the later successful
  replacement in the tracker. It is not a deployment outcome or a change to an environment.

## Re-baselining after a change

1. `/sdlc-change` registers the request and identifies the impacts. A stakeholder approves the
   proposed change in the tracker before requirements or impacted documents are edited.
2. The AI applies authorized requirement changes and updates only the affected documentation.
   Re-request G1 when requirements change. Approved requirement changes that are only partly
   applied cannot be baselined.
3. G1 approval saves the reviewed SRS, CR evidence, and exact register copies in a new
   snapshot. Live requirements advance to `baselined` (retired requirements remain `removed`),
   and the included CRs close. Re-request affected gates in G1–G3 order. For brownfield changes,
   reuse a gate only when its reviewed artifacts and relevant risks are unchanged; treat unknown
   impact as affected. G4 and deployment retain separate human decisions.
4. When the owner has enabled risk routing, a human-assigned Minor or Standard change may take
   its affected G1–G3 gates through one combined, hash-bound `change-review` instead of
   sequential gate requests. A G1-affecting review still creates a new immutable baseline. Major,
   unassigned or stale changes use the sequential route above. See
   [risk-classes.md](risk-classes.md).

## Project layout

```
requirements/          # your original requirement document(s) (input, never edited by AI)
docs/requirements/     # SRS, analysis, questions, change requests, and approved baselines
docs/design/  docs/adr/
docs/plan/   docs/test/   docs/review/   docs/release/
docs/business/         # project proposal, BRD, business case, user guide, stakeholder updates
docs/pm/               # status reports, risk register, traceability matrix
.sdlc/                 # tracker state (json) + history.jsonl audit log — commit it
```
