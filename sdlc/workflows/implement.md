# Workflow: implement (develop)

Precondition: `gate check G3` exits 0.

Assisted is the default profile; only the owner may select Balanced or Autonomous or issue/revoke
grants. VS Code auto-approval is limited to these exact workspace-scoped local read-only commands:
`python sdlc/tools/sdlc.py status`, `python sdlc/tools/sdlc.py task list`,
`python sdlc/tools/sdlc.py trace`, `python sdlc/tools/sdlc.py validate`, and `git status`.
Do not allow shell chains, wildcards, product commands or networked GitHub previews. These controls
do not bypass CR decisions, G1–G4, release review or deployment approval.

If a requirement addition or change is raised during implementation, do not edit an approved
requirement or start work on the proposed scope directly. Follow [change.md](change.md): obtain
BA triage and human CR approval before requirement edits, preserve the current approved baseline
until G1 is approved, and keep affected or unresolved work paused. Continue unrelated work only
when the tracker permits it under already-approved artifacts.

For opted-in projects, confirm explicit UI scope for code tasks. Start UI tasks only
after `gate check UX` succeeds. Implement against the approved screen, design system,
components and tokens; do not introduce a separate theme. Check the brief's responsive
breakpoints, applicable accessibility criteria, adopted practices and the
[Anti-AI-Slop checklist](../templates/ux-validation.md). When UX is off, use these
principles as guidance for UI work, not as a start gate.

1. Pick the task. Use the one the user names, or else the first `todo` task whose dependencies
   are done (`task list`). State which task you picked, its requirement IDs, and its acceptance criteria.
   Before editing, use the [shared APICM context procedure](apicm-context.md) with that task's
   brief and acceptance criteria.
2. Mark it started with `python sdlc/tools/sdlc.py task update T-00x --status in-progress`.
   If sync is configured or tracker issue mappings exist, run the required sync checkpoint after
   this status change: preview with `issues sync --dry-run`, show the result, and write only
   after explicit user confirmation. If declined, record the sync as pending. During an active
   authorized batch, use the batch completion/stop checkpoint below instead of a per-task preview.
   In Autonomous, the task-start snapshot is captured only when the current G3 eligibility
   artifact includes the task and the product worktree is clean. Otherwise use the human-review
   path. Required checks are never run by `--autonomous`; they must have current recorded results.
3. Propose a short plan: the files to touch, the tests to add, and the risks. Wait for an OK if the
   change is large (more than about 5 files, a new dependency, or a schema change). For small
   changes, proceed.
4. Write the tests first or alongside the code. Name the tests or tag them with the REQ ID, for
   example `test_req_001_sign_in_success`.
5. Implement following the architecture and ADRs. If you must deviate, stop and propose a new ADR.
   Keep `.github/instructions/product.instructions.md` aligned with approved decisions. Add a
   build, test, or lint command to its `Verified commands` section only after that exact command
   succeeds in this session; record the command and result in the task evidence. Do not turn an
   example or an unrun command into project guidance.
   When merging work from another branch/worktree that changed `.sdlc/`, run
   `python sdlc/tools/sdlc.py state reconcile` during the active Git merge and review its
   complete preview. Apply only a conflict-free, validated plan with `--apply`, then review and
   stage the `.sdlc/` files and run `validate`. If it reports a conflict, stop for explicit
   resolution; never renumber records, synthesize approvals, or treat reconciliation as a
   GitHub sync.
6. **Verify.** Run the build, the linter, and the relevant tests. Fix any failures. Quote the
   commands and results.
7. **Update user-facing docs.** If the task adds or changes something users see (a feature,
   command, CLI option, configuration, API, or behaviour), update the project's `README.md`
   (and the user guide, if one exists) and add an entry under the unreleased version in
   `CHANGELOG.md` (create it if missing). If no update is needed, say why. A task that adds
   or changes a user-facing feature is not ready for review until this is done.
8. Record the verification evidence. Check `docs status`: if product documentation is enabled,
   review the relevant user, developer, operations, and handover documents for this task.
   Update the applicable documents using [docs.md](docs.md), then add `--docs-updated <path>`
   (repeat for each file) to the review transition, or add `--docs-not-needed "<reason>"` if
   the change does not affect those documents. Include the outcome in the evidence. When
   disabled, keep the existing documentation checks without requiring a structured outcome.

   ```
   python sdlc/tools/sdlc.py task update T-00x --status review --evidence "pytest -q: 24 passed; ruff: clean; docs: README + CHANGELOG updated"
   ```

9. Show the diff summary. In Autonomous, use
   `task update T-00x --status done --autonomous` only when the exact G3 eligibility binding,
   changed paths, links, documentation outcome, evidence and required passing check records all
   validate. Otherwise ask the user to review; when accepted, run `task update T-00x --status done`.
   Suggest a commit message that references the task and
   REQ IDs, plus `Closes #<issue>` if the task has a GitHub issue (`task list` shows it). Commit only if asked.
   If sync is configured or tracker issue mappings exist, run `issues sync --dry-run` after
   tracker status changes and show the full preview. Run `issues sync` only after explicit user
   confirmation. If declined, record the sync as pending. Sync is one-way from the tracker to
   GitHub.
10. Recommend the next task.

If the user wants a different approach mid-task, update the plan and continue. Do not discard
work without asking.

When the host connects through the local MCP server (`sdlc/tools/sdlc_mcp.py`), use its tools
for the same tracker steps. The `task_start`, `task_submit_for_review`, `task_add_evidence` and
`task_record_documentation_outcome` tools exist only under the owner's Balanced or Autonomous
profile; otherwise use the CLI commands above. The steps, evidence rules and owner
review above are unchanged.

## Optional batch execution (CR-034)

Batching is opt-in for each run. Use it only when the owner explicitly requests it, and select
exact task IDs already present in the approved G3 plan. Check dependencies and propose the exact
repository-relative path scopes before asking the owner to authorize the plan in the interactive
CLI. Never issue or simulate the authorization on the owner's behalf.

`task batch run` starts at most one next task; it does not implement, verify, review, or complete
tasks. Complete each task through its normal evidence, documentation-outcome, and review steps.
During the batch, associate a named verification command with the active task using
`verify run NAME --task T-00x`. Stop on dependency or scope drift, missing evidence, or failed
required checks. A stopped batch cannot be replayed; review its status and create a fresh plan
and authorization for remaining work.

At batch completion or stop, run one fresh complete `issues sync --dry-run --checkpoint batch`
preview when sync is configured or issue mappings exist. Show it and apply only after explicit
per-run confirmation; record declined, failed, or unapplied actions as pending. Keep separate
fresh previews for G4 and deployment. The batch preview does not replace those checkpoints.
