# Workflow: status (project management)

1. Gather facts. Do not estimate from memory. Run:
   - `python sdlc/tools/sdlc.py status`
   - `task list`
   - `deploy list`
   - `validate`
   - `trace --out docs/pm/traceability.md`

   Also read the last entries of `.sdlc/history.jsonl` and `git log --oneline -20` if git is available.
2. Ask what the user needs:
   - (a) a quick status
   - (b) a status report document
   - (c) a plan or backlog update (re-prioritize, re-estimate, split tasks)
   - (d) a risk review
3. For (b), write `docs/pm/status-<date>.md` from [`templates/status-report.md`](../templates/status-report.md).
   Include an RAG rating with its rationale, progress against milestones (tasks done out of total),
   gate status, blockers, risks, decisions needed, and the next steps.
4. For (c), propose the changes as a table and apply them through `task add` and `task update` only
   after the user confirms. If scope changes, use [change.md](change.md) instead.
5. For (d), update the risk register in `docs/plan/delivery-plan.md`. For each risk, record the
   likelihood, impact, owner, and mitigation.
