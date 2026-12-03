# Agentic SDLC Framework

A repository-native toolkit that guides you, together with an AI assistant, from a
**requirements document in an empty repo** through the full software development lifecycle:

**requirements → design → planning → development → testing → review → deployment → operations**

It also covers changes, fixes, project management and business documents. The AI does the
analysis, drafting, coding and verification. You answer questions and approve every gate.

- **Copilot first.** The toolkit provides `/sdlc-*` prompt files, an **SDLC** agent, and repository
  instructions for GitHub Copilot in VS Code.
- **Portable core.** Plain-Markdown rules and workflows live in [AGENTS.md](AGENTS.md) and
  [sdlc/](sdlc/), so any AI tool that can read files can follow them.
- **Enforced human gates.** A zero-dependency Python tracker ([sdlc/tools/sdlc.py](sdlc/tools/sdlc.py))
  stores phase, requirements, tasks, approvals and deployments in `.sdlc/`. Approvals need a human
  in an interactive terminal.

## Quick start

Prerequisites: VS Code with GitHub Copilot Chat (agent mode), Python 3.10+, and git.

1. Copy this framework into your new repo (or use this repo as a template).
2. Put your requirement document in [requirements/](requirements/). Markdown or plain text works best.
3. In Copilot Chat, run **`/sdlc-start`**, or pick the **SDLC** agent and say "start".
4. Answer the clarifying questions. The AI writes the SRS and registers requirements.
5. When asked, review the artifacts and approve the gate **in your own terminal**:

   ```
   python sdlc/tools/sdlc.py gate approve G1 --by "Your Name"
   ```

6. Repeat for design (G2), plan (G3), development and testing, review (G4), and deployment.

Run `python sdlc/tools/sdlc.py status` at any time to see where you are and what comes next.

## Workflows (Copilot slash commands)

| Command | Use it to |
|---|---|
| `/sdlc-start` | Resume, see status, or choose what to do |
| `/sdlc-intake` | Analyse requirements, clarify them, and baseline them (G1) |
| `/sdlc-design` | Design the architecture and record ADRs (G2) |
| `/sdlc-plan` | Create the task backlog, milestones, risks and traceability (G3) |
| `/sdlc-implement` | Develop the next task with tests and evidence |
| `/sdlc-test` | Write the test plan, close gaps, run tests and write the report |
| `/sdlc-review` | Review code or design, or assess release readiness (G4) |
| `/sdlc-deploy` | Plan a deployment, get it approved, run it and record the outcome |
| `/sdlc-change` | Handle a change request with impact analysis and re-baselining |
| `/sdlc-fix` | Report, reproduce, fix and regression-test a defect |
| `/sdlc-status` | Write status reports, update the backlog, review risks |
| `/sdlc-docs` | Create a BRD, business case, user guide or stakeholder update |

Phases, gates and artifacts are described in [sdlc/core/lifecycle.md](sdlc/core/lifecycle.md).

## Tracker CLI

```
python sdlc/tools/sdlc.py init --name "My Project"          # once (the AI does this in /sdlc-start)
python sdlc/tools/sdlc.py status                            # phase, gates, counts, next step
python sdlc/tools/sdlc.py req add|update|list ...           # requirements register
python sdlc/tools/sdlc.py task add|update|list ...          # backlog; "done" requires --evidence
python sdlc/tools/sdlc.py gate request|check G1..G4         # AI prepares, humans decide
python sdlc/tools/sdlc.py gate approve|reject G1 --by NAME  # HUMAN ONLY (interactive)
python sdlc/tools/sdlc.py deploy request|approve|check|record|list
python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md
python sdlc/tools/sdlc.py validate
```

Commit `.sdlc/` with your code. `history.jsonl` is the audit trail of every decision.

## Layout

```
AGENTS.md                 portable operating rules for any AI assistant
.github/                  Copilot adapters: copilot-instructions.md, prompts/, agents/
sdlc/core/                lifecycle, gates, evidence policy
sdlc/workflows/           one interactive workflow per SDLC activity
sdlc/templates/           SRS, ADR, architecture, plan, test, review, deployment, CR, bug, BRD, ...
sdlc/tools/               tracker CLI + tests
requirements/             your input documents
docs/, .sdlc/             created by `init`: generated artifacts and tracker state
```

## Using other AI tools

Point the tool at `AGENTS.md` (many tools read it automatically) and ask it to "follow
`sdlc/workflows/start.md`". The workflows only rely on reading and writing files and running the
Python tracker.

## Limits of this version

- Approval enforcement relies on an interactive terminal check and on the agent rules. It
  prevents accidental self-approval, not a deliberately malicious agent. Review `.sdlc/history.jsonl`
  and protect your main branch.
- There are no built-in integrations yet: issue trackers, CI templates and cloud deployment targets
  are chosen per project during design. These are planned next increments.

## Developing the framework

```
python -m unittest discover -s sdlc/tools -v
```
