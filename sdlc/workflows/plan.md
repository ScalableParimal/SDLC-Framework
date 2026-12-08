# Workflow: planning (G3) — project management baseline

If UX is enabled, verify `gate check UX` before requesting a new G3. Classify code
tasks explicitly with `--ui` or `--no-ui`; ask the owner rather than inferring scope.
For UI tasks, link the specific approved prototype screens in the delivery plan and
trace them to their requirement IDs and UX acceptance criteria. With UX off, no UX
approval is required.

Preconditions: `gate check G1` and `gate check G2` both exit 0. If either is not approved,
stop before drafting a plan or creating tasks or milestones.

1. Ask about the delivery context:
   - target date or milestones
   - team size and roles
   - iteration length (default: 1-week iterations)
   - the definition of done (propose the default below)
2. Break the design into tasks of half a day to two days each, in dependency order. The first
   tasks are always:
   - project scaffold, build, and lint
   - a test harness with one passing test
   - a CI pipeline, started from a template in [`templates/ci/`](../templates/ci/README.md) that matches
     the stack in the ADRs and copied to `.github/workflows/ci.yml`. Keep
     `.github/workflows/sdlc-governance.yml` alongside it.
   - a walking skeleton deployable to a dev environment
3. Register each task:

   ```
   python sdlc/tools/sdlc.py task add --title "Scaffold API project + CI" --type chore
   python sdlc/tools/sdlc.py task add --title "Sign-in endpoint" --type feature --req REQ-001 --depends T-001 --estimate 1d
   python sdlc/tools/sdlc.py task add --title "Acceptance tests REQ-001" --type test --req REQ-001 --depends T-002
   ```

   If a GitHub Project target is configured or tracker issue mappings exist, reconcile these
   tracker changes before continuing: run `issues sync --dry-run` and show the full preview.
   Run `issues sync` only after explicit user confirmation. If declined, record the sync as
   pending and include the outstanding work in the plan status.

4. Write `docs/plan/delivery-plan.md` from [`templates/delivery-plan.md`](../templates/delivery-plan.md).
   Include milestones, iterations, the risk register (top 5, with mitigations), and the definition of done.
5. Run `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md` and
   `python sdlc/tools/sdlc.py validate`. Every *must* requirement needs a task.
6. Summarize the plan (task count, milestones, critical path, top risks) and ask before
   requesting the gate:

   ```
   python sdlc/tools/sdlc.py gate request G3 --artifact docs/plan/delivery-plan.md --artifact docs/pm/traceability.md --summary "<n> tasks over <k> iterations"
   ```

   After human approval, run `phase implementation` and continue with [implement.md](implement.md).
7. **GitHub project management.** If no Project target or issue mappings exist, ask whether the
   team wants the backlog mirrored as Epic (milestone), Feature (active requirement), and Task
   (tracker task) issues, and separately whether to add those issues to a GitHub Project v2 board.
   Configure a selected board with `python sdlc/tools/sdlc.py project set OWNER/NUMBER`. Once a
   target or issue mappings exist, sync is required after tracker changes: run
   `issues sync --dry-run`, show the full preview, and run `issues sync` only after explicit
   user confirmation. If declined, record the sync as pending. The tracker remains authoritative.

**Default definition of done:**
- The code is merged and peer-reviewed.
- Tests are written and pass locally and in CI.
- Acceptance criteria are verified.
- The docs are updated. If the task adds or changes a user-facing feature, `README.md` (and the
  user guide, if one exists) and `CHANGELOG.md` describe it, or the evidence says why no update
  is needed.
- There are no new lint or security warnings.
- The task has evidence recorded.
