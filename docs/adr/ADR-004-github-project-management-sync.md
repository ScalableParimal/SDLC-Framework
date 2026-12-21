# ADR-004: Represent SDLC delivery hierarchy in GitHub Issues and Projects

Status: Accepted (G2, 2026-12-04) · Requirements: REQ-014, REQ-015, REQ-016, REQ-017, REQ-018

## Context

The existing `issues sync` publishes tasks only, with `sdlc` and `sdlc:<type>` labels. Project
managers need an at-a-glance GitHub view of delivery progress without consulting repository
evidence or the traceability matrix. The tracker must remain authoritative because it enforces
gates and requires evidence before a task can be marked done.

The target repository is owned by a personal account. GitHub's native issue types are not
available there. GitHub Projects v2 can be owned by a user or organization, but access requires
the `project` token scope. GitHub sub-issues permit one parent per issue.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Keep flat task issues and add labels | Small change; compatible with existing sync | No parent/child roll-up or board |
| Epic per milestone → Feature per requirement → Task per tracker task; labels and sub-issues | PM hierarchy and familiar board view; works for personal repos | Requires milestone state, more API operations and careful idempotency |
| Organization-native issue types and Projects | Native issue classification | Not available in the current personal-account repository; organization migration would be required |
| Two-way status synchronization | PM can update tracker progress from GitHub | GitHub edits could bypass evidence and gate rules; conflict handling is complex |

## Decision

Use the existing Python tracker and `gh` CLI/API as the integration boundary. Keep the tracker
as the single source of truth; never import status or completion from GitHub.

- Add tracker milestones with stable IDs, titles and optional due dates. Tasks may reference one
  milestone. Unknown milestone references fail validation.
- Create one GitHub Epic issue per tracker milestone, one Feature issue per active requirement,
  and one issue per task. Use HTML body markers (`sdlc:M-...`, `sdlc:REQ-...` and `sdlc:T-...`)
  as stable identities so repeated runs find and update the same issues.
- Use `type:epic`, `type:feature`, and task-type labels (`type:task`, `type:bug`, `type:test`,
  `type:doc`, `type:chore`, `type:deploy`). Retain the umbrella `sdlc` label. Use GitHub
  sub-issues: a Feature belongs to the Epic of the milestone of its earliest assigned task; a
  task belongs to the Feature for its first linked requirement, or to its milestone Epic if it
  has no requirements. Other requirement links remain in the task body. An unassigned Feature
  or task remains unparented rather than being linked to an unrelated Epic.
- Reconcile parent links with GitHub's GraphQL `addSubIssue` and `removeSubIssue` mutations,
  using issue node IDs returned by `gh issue list`. A changed parent is replaced in one
  `addSubIssue` call; unchanged relationships produce no write.
- Map tracker task types `feature` and `change` to `type:task`; map `bug`, `test`, `doc`,
  `chore`, and `deploy` to the corresponding `type:` label.
- Derive the priority label from the linked requirement priority (`priority:must`,
  `priority:should`, `priority:could`, or `priority:wont`). For a task linked to several
  requirements, use the highest priority in that order. A task without requirements has no
  priority label.
- Mirror tracker milestones as GitHub milestones. Keep milestone IDs in descriptions for
  stable lookup. Put Features and tasks in their assigned GitHub milestone; Epics represent
  the milestone itself and are not assigned to a separate GitHub milestone.
- Support Project v2 via `issues sync --project OWNER/NUMBER`; also allow a tracker command to
  save an optional default. The command-line value overrides the saved default. Never edit
  tracker JSON by hand. Add synced issues to the selected Project and populate Status, Tracker
  Type, Priority, Milestone, Estimate and Requirement fields. Use single-select fields for
  Status, Tracker Type and Priority, and text fields for Milestone, Estimate and Requirement so tracker values
  are preserved without lossy duration parsing. Status maps `todo` → `Todo`, `in-progress` →
  `In progress`, `review` → `In review`, `blocked` → `Blocked`, and `done` → `Done`; `cancelled`
  remains represented by the closed issue state. Estimate preserves the tracker text. A task
  with multiple requirements lists their IDs in the Requirement field.
- Existing task issues are matched by stored issue number or marker, relabeled and parented in
  place. Remove stale `sdlc:<type>` labels when replacing them with `type:` labels. Do not
  create a duplicate if an issue's saved number is absent but its marker is present.
- A dry run performs read-only discovery and prints each planned create, update, close/reopen,
  label, milestone, parent/child and Project-field action. It must not create labels/fields or
  mutate the tracker. If `gh` lacks `project` scope, report the exact `gh auth refresh -s project`
  command and stop the Project write path explicitly.
- Roll up Feature and Epic status from their descendant task statuses. With no assigned tasks,
  leave the parent open as `Todo`. If all assigned tasks are `done` or `cancelled` and at least
  one is `done`, mark the parent `Done` and close it. Otherwise choose `Blocked` if any task is
  blocked, then `In progress` if any is in-progress, then `In review` if any is in review,
  otherwise `Todo`. Reopen a parent if its derived status is no longer `Done`. A cancelled task
  has Project status `Cancelled`, distinct from `Done`.

For PM visibility, GitHub issue bodies and board fields carry titles, requirement acceptance
criteria, task descriptions, dependencies, type, priority, estimate and status. Repository
evidence and the traceability matrix are not prerequisites for using the board. The tracker
continues to require task evidence before completion and sync reflects that verified state.

## Consequences

- The tracker schema and CLI gain milestone records, task milestone assignment and a saved
  optional Project identifier.
- `issues sync` becomes a multi-entity, idempotent reconciliation; tests must cover GitHub
  responses and partial failures with a simulated `gh`.
- Project field creation and option matching must handle existing user-defined fields without
  silently replacing them. Ambiguous or incompatible fields are an explicit error.
- Project v2 sync is opt-in per invocation/configuration. It requires the user to grant the
  `project` scope; ordinary issue sync does not.
- Live integration testing is separate from simulated tests. A real GitHub write requires an
  approved dry run and explicit user confirmation.

## CR-009 proposed decision addendum (G2 re-approval required)

For REQ-038, make the existing sync part of lifecycle completion and readiness rather than an
optional offer. When sync is configured or issue mappings already exist, the plan, implement,
change, fix, test, review and deploy workflows run `issues sync --dry-run` after tracker changes,
show the preview, and run the write command only after explicit user confirmation. If the user
declines, the workflow records sync as pending. Before G4 and deployment requests, the dry-run
summary is included in readiness evidence.

`status` displays the configured Project target or that no Project is configured. `validate`
uses only local tracker state to warn about milestones, active requirements and tasks lacking
issue mappings when GitHub sync is in use; it does not call GitHub and does not block gates.
Real sync persists issue numbers on milestone, active requirement and task records; legacy
records without mappings remain valid, and dry runs do not persist mappings. Issue and Project
state remains a one-way projection from the tracker. This addendum is proposed under CR-009 and
takes effect only after G2 approval.

## CR-020 proposed decision addendum (G2 re-approval required)

REQ-017 changes Feature and Epic delivery roll-ups to use tracker relationships rather than
GitHub's single-parent sub-issue hierarchy. The hierarchy remains unchanged: a task has one
GitHub parent, a Feature remains under the Epic for its earliest assigned milestone, and task
issues remain linked according to the existing first-requirement rule. These links are a
presentation hierarchy and do not determine roll-up membership.

- An Epic's applicable task set is every tracker task assigned to its milestone.
- An active requirement Feature's applicable task set is every tracker task linked to that
  requirement, including when it is a task's secondary requirement link.
- No applicable tasks or a cancelled-only set derives `Todo`. If all applicable tasks are
  terminal (`done` or `cancelled`) and at least one is `done`, derive `Done`. Otherwise use
  `Blocked`, `In progress`, `In review`, then `Todo`, in that precedence.
- Use the derived status consistently in the parent issue body, Project Status field, and
  parent close/reopen decision. Task-level status and the one-way tracker-to-GitHub sync remain
  unchanged.

The implementation must cover cross-milestone task assignments and secondary requirement links,
including parent status, body and Project field consistency, close/reopen behavior, and
idempotency. This addendum takes effect only after G2 approval.

## CR-030 accepted G2 decision addendum (2026-12-21)

An owner may authorize a revocable GitHub standing grant for no more than 30 days, bound to the
exact repository and Project and to an explicit permitted-operation set. Recheck the grant and
the current dry-run plan before every application. Only managed issue creation and updates to
owner-approved existing fields are eligible for unattended application. Close/reopen, unlink,
Project schema changes, unexpected operations, stale or ambiguous plans, target mismatch, or
changed owner, authorization scope or policy require per-run review; do not partially apply the
eligible subset. Record grant use and outcomes without storing credentials or sensitive payloads.
The grant changes neither tracker authority nor the one-way projection. This addendum was
accepted at G2 on 2026-12-21; implementation still requires fresh G3 approval.
