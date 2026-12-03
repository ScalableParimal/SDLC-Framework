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

- `/sdlc-status`: project management, status report, risks and next steps.
- `/sdlc-docs`: business documents such as the BRD, business case, user guide and stakeholder update.
- `/sdlc-change`: change request impact analysis and re-baselining.
- `/sdlc-fix`: defect triage, root cause analysis, a regression test and the fix.

## Gate rules (enforced by the tracker)

| Rule | Enforcement |
|---|---|
| Gates are approved in order G1 → G4 | `gate request` refuses out of order |
| Entering design/planning/implementation/release needs G1/G2/G3/G4 | `phase` refuses |
| G1 needs registered requirements, G3 needs planned tasks | `gate request` refuses |
| G4 needs every task to be done or cancelled | `gate request` refuses |
| Code tasks (feature/change/bug) start only after G3 | `task update --status in-progress` refuses |
| A task is done only with evidence | `task update --status done` refuses |
| Deployments need G4 and a per-deployment human approval | `deploy request` / `deploy approve` |
| Approvals need an interactive human with typed confirmation | `gate approve`, `deploy approve` |
| Requirement edits after the baseline become `change-pending` until G1 is re-approved | `req add` / `req update` |
| Every approved or rejected gate and every approved deployment matches a human decision in `history.jsonl` | `validate` (also run in CI by `.github/workflows/sdlc-governance.yml`) |

## Re-baselining after a change

1. `/sdlc-change` writes `docs/requirements/changes/CR-xxx.md` and updates the register. Edited
   requirements become `change-pending`.
2. The AI updates the affected documents and re-requests the affected gates. G1 is always
   re-requested. G2 and G3 are re-requested only if the design or plan changed. The human
   then approves them again.

## Project layout

```
requirements/          # your original requirement document(s) (input, never edited by AI)
docs/requirements/     # SRS, open questions, change requests
docs/design/  docs/adr/
docs/plan/   docs/test/   docs/review/   docs/release/
docs/business/         # BRD, business case, user guide, stakeholder updates
docs/pm/               # status reports, risk register, traceability matrix
.sdlc/                 # tracker state (json) + history.jsonl audit log — commit it
```
