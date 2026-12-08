# Workflow: status (project management)

When UX is enabled, include its level, scoped surfaces, approval status and any
unclassified code tasks from `status` or `validate`. Ask the owner to classify ambiguous
tasks; never infer their scope. When UX is off, do not report it as a blocker.

1. Gather facts. Do not estimate from memory. Run:
   - `python sdlc/tools/sdlc.py status`
   - `task list`
   - `deploy list`
   - `validate`
   - `trace --out docs/pm/traceability.md`

   Include the GitHub Project target reported by `status`; if sync is pending, name it in the
   status summary and keep that work distinct from verified completion.

   Also read the last entries of `.sdlc/history.jsonl` and `git log --oneline -20` if git is available.
   When the status request concerns requirement provenance, use
   `python sdlc/tools/sdlc.py req report` and `python sdlc/tools/sdlc.py baseline list` as the
   source for baseline, CR, and release history. Keep historical imports and releases without a
   recorded baseline clearly labelled; do not infer tracker approvals.
2. Ask what the user needs:
   - (a) a quick status
   - (b) a status report document
   - (c) a plan or backlog update (re-prioritize, re-estimate, split tasks)
   - (d) a risk review
   - (e) sync the backlog to GitHub Issues
3. For (b), write `docs/pm/status-<date>.md` from [`templates/status-report.md`](../templates/status-report.md).
   Include an RAG rating with its rationale, progress against milestones (tasks done out of total),
   gate status, blockers, risks, decisions needed, and the next steps.
4. For (c), propose the changes as a table and apply them through `task add` and `task update` only
   after the user confirms. If scope changes, use [change.md](change.md) instead.
5. For (d), update the risk register in `docs/plan/delivery-plan.md`. For each risk, record the
   likelihood, impact, owner, and mitigation.
6. For (e), publish the tracker backlog to GitHub Issues and optionally a GitHub Project v2 board.
   The hierarchy is Epic per milestone → Feature per active requirement → Task per tracker task.
   The tracker is authoritative: sync may overwrite GitHub edits and never imports board status
   or completion into tracker state.
   1. Check that `gh auth status` succeeds. If it fails, ask the user to run `gh auth login`.
   2. If the team wants Project v2 tracking, inspect `python sdlc/tools/sdlc.py project show`.
      If no target is configured, ask for the Project `OWNER/NUMBER` and save it with
      `python sdlc/tools/sdlc.py project set OWNER/NUMBER`. The sync checks for the `project`
      scope and reports `gh auth refresh -s project` if it is missing.
   3. Run `python sdlc/tools/sdlc.py issues sync --dry-run` (add `--repo OWNER/REPO` if there
      is no GitHub remote, or `--project OWNER/NUMBER` to override the saved target). The preview
      includes issues, labels, milestones, sub-issue links, and Project items/fields when selected.
   4. Show the complete preview and obtain the user's explicit confirmation before any GitHub
      writes. Never run the write command based only on the fact that a dry run completed.
   5. After explicit user confirmation, run the same command without `--dry-run` and quote its summary line.
   6. If issues were closed on GitHub while tracker tasks remain open, sync reopens them. Point
      these out; if the work is actually done, update the tracker with verification evidence.
   7. If the user declines or a sync fails, record the sync as pending; do not describe the
      tracker as synchronized.
