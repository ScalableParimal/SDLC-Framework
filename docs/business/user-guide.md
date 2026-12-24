# User guide - Agentic SDLC Framework

Release/revision: v1.19.0 candidate (unreleased) | Document owner:
[Input needed] | Review: candidate pending fresh release review

> **Draft for owner review.** This guide was written from the README, lifecycle rules, workflows,
> and CLI help in this repository. It does not confirm that every procedure works in your
> environment. Items marked **[Input needed]** need facts from the owner.

## What this product does

The Agentic SDLC Framework is a toolkit that lives in your repository. With an AI assistant, it
takes a product from a requirements document through requirements, design, planning,
implementation, testing, review, deployment, and operations. The AI analyzes, drafts, codes, and
gathers evidence. People answer questions and approve every gate.

### Intended users

| Role | What they do with the framework |
|---|---|
| Product owner / sponsor | Answers questions, approves gates G1–G4 and deployments, and decides on change requests |
| Business analyst (BA) | Runs requirement discussions, triages change requests, and records questions and decisions |
| Developer / AI-assisted engineer | Runs the workflows, implements tasks with tests and evidence, and keeps documentation up to date |
| Reviewer / QA | Reviews code, tests, and release readiness |
| Operator / release manager | Requests and runs approved deployments and records outcomes |

### Supported use cases

- Start a **new (greenfield)** product from a requirements document, with approval-bound
  baselines (REQ-019, REQ-022, REQ-023).
- **Adopt** the framework in an existing (brownfield) product repository without moving product
  files (REQ-046–REQ-048).
- Handle **change requests**, **defects**, and post-baseline requirement changes (REQ-024,
  REQ-049, REQ-057–REQ-064).
- Mirror tracker milestones and work to **GitHub Issues and Projects** (REQ-014–REQ-018, REQ-038).
- Run optional **UX design and prototyping** (REQ-039–REQ-043, REQ-056).
- Run optional, advisory **security scanning** (REQ-001–REQ-010).
- Export a **client handover** snapshot (REQ-065–REQ-067).
- **Upgrade** the framework safely in an installed product (REQ-068).
- Maintain **product documentation** with per-task outcomes (REQ-069).
- Generate **requirement history, baseline differences, and approved SRS editions** (REQ-025,
  REQ-029–REQ-035).
- Generate **product-specific Copilot instructions** from approved design (REQ-044, REQ-045).
- Choose a **risk-based verification tier** and use **synthetic sample projects** (REQ-036, REQ-037).

The repository [README](../../README.md) remains the canonical framework reference
(REQ-011–REQ-013). This guide organizes the same capabilities by user goal.

### Known limitations

- Approval enforcement combines an interactive terminal check, the agent rules, and the CI
  history check. It catches accidental or hand-edited approvals, but not a deliberately malicious
  actor who also forges history. Protect your main branch and require pull request reviews.
- Issues sync is one-way (tracker → GitHub). Azure Boards and Jira are not supported.
- The framework provides approval flows and plan templates, not cloud-specific deployment scripts.
- Security scanning is advisory and limited. A clean scan is not a security certification.
- Documentation outcome checks show that an outcome was recorded, not that the document is accurate.

Release history: [CHANGELOG.md](../../CHANGELOG.md) and the release notes under
[docs/release/](../release/).

## Getting started

### Prerequisites

- VS Code with GitHub Copilot Chat in agent mode (or another AI tool that reads `AGENTS.md`)
- Python 3.10 or later
- git
- Optional: the GitHub CLI (`gh`) for Issues and Project sync
- Optional, only to run security scanning: Semgrep, Trivy, Gitleaks, and, for DAST, ZAP via Docker

Supported platforms: [Input needed — the team develops and verifies on Windows, and CI runs on
`ubuntu-latest`. Confirm which operating systems are officially supported.]

### Roles and access

The framework has no accounts. Access is controlled by your repository and GitHub permissions.
"Human-only" actions (gate, CR, and deployment approvals) need a named person in an interactive
terminal. The AI must never run them. To request repository access, contact
[Input needed — access owner].

### Install into a new repository

From a trusted framework checkout:

```powershell
python sdlc/tools/install.py C:\path\to\my-app --requirements C:\docs\requirements.md --name "My App" --git-init
```

- Add `--dry-run` to preview first.
- On first-time installation only, `--force` overwrites conflicting files.
- The installer records applied framework changes in `.sdlc/installation-manifest.json`. Commit
  this receipt with the installed files.

### Adopt an existing product repository

Preview without writing anything:

```powershell
python sdlc/tools/install.py C:\path\to\product --adopt --name "My Product" --docs-dir product-docs --requirements-dir specs --exclude-github-workflows --dry-run
```

Review the additions, merges, and collisions, then rerun the command without `--dry-run`. Adopt mode
appends framework guidance to `AGENTS.md` and `.github/copilot-instructions.md` and leaves product
text outside the marked sections unchanged. Then follow the
[adoption workflow](../../sdlc/workflows/adopt.md): draft a current-state report, have it reviewed,
draft product instructions, and request G1.

### Your first session

1. Open the repository in VS Code.
2. In Copilot Chat, run **`/sdlc-start`**, or choose the **SDLC** agent and say "start".
3. Check where you are at any time:

   ```powershell
   python sdlc/tools/sdlc.py status
   ```

   **Expected result:** project name, mode (greenfield or brownfield), phase, gate states,
   counts, and a **Next** line recommending the next workflow.

First task you can complete: answer the intake questions, then review and approve the
requirements baseline (G1).

## Key tasks

Each task lists where to start, what to do, the expected result, and how to recover. Examples use
dummy data.

### 1. Turn requirements into an approved baseline (G1)

**Start:** `/sdlc-intake`, with a document in `requirements/` or discussion notes.

1. The AI reviews the input against the requirements checklist, records gaps in
   `docs/requirements/requirements-analysis.md`, and logs questions in
   `docs/requirements/open-questions.md`.
2. Answer the questions. A recommended default is only a suggestion, not an accepted answer.
3. The AI drafts `docs/requirements/srs.md` and registers requirements (`req add`) with acceptance
   criteria.
4. Requirement owners endorse each requirement until it is `agreed` (see task 11).
5. The AI runs `gate request G1`. Review the listed artifacts, then approve **in your own terminal**:

   ```powershell
   python sdlc/tools/sdlc.py gate approve G1 --by "Your Name"
   ```

**Expected result:** G1 is approved, and an immutable snapshot is saved under
`docs/requirements/baselines/BL-<n>/`.

**Recovery:**
- If a reviewed file changes before approval, the approval is refused. Ask for a fresh
  `gate request G1` and review again.
- G1 is refused while a blocking question is open or any in-scope requirement is not `agreed`
  (or explicitly deferred).
- To reject: `gate reject G1 --by "Your Name" --note "Reason"` (human-only).

### 2. Approve the design (G2)

**Start:** `/sdlc-design`. The AI drafts `docs/design/architecture.md` and ADRs in `docs/adr/`,
then requests G2. Review them and run `gate approve G2 --by "Your Name"`.

**Expected result:** the design is approved. The AI then drafts product-specific Copilot
instructions from the approved sources for your review before G3.

### 3. (Optional) Design the UX and a prototype

**Start:** after G1, `/sdlc-ux`. A product owner opts in:

```powershell
python sdlc/tools/sdlc.py ux enable --surfaces web --by "Owner Name"
python sdlc/tools/sdlc.py ux set-level --level lite --by "Owner Name"
```

- The default level is Standard. Commands require typed confirmation.
- Register supplied reference designs with `ux reference add` (local metadata only; URLs are not
  fetched). `strict` and `adapt` references need licence or permission information.
- The AI compares design directions and builds a static HTML/CSS prototype you can open
  without a build. It is a prototype, not working product functionality.
- Run `python sdlc/tools/sdlc.py ux check` (offline). Automated contrast checks don't replace a
  manual accessibility review.
- Approve with `gate approve UX --by "Owner Name"` after G2 and before requesting G3.
- With UX enabled, classify every open code task with `--ui` or `--no-ui`. Marked UI work cannot
  start without UX approval. To turn UX off, use `ux disable --by "Owner Name"`.

### 4. Approve the delivery plan (G3)

**Start:** `/sdlc-plan`. The AI drafts `docs/plan/delivery-plan.md`, milestones (`milestone add`),
and tasks (`task add`) linked to requirement IDs, with estimates and risks. Review the plan and run
`gate approve G3 --by "Your Name"`.

For optional Autonomous task review bypass, create `docs/plan/autonomy-eligibility.json` from the
[safe empty template](../../sdlc/templates/autonomy-eligibility.json) and include it as a G3
artifact. List only specific `doc`, `test`, or `chore` tasks, their exact requirement links, exact
repository-relative paths (no wildcards), and named required checks configured with no declared
effects. The [README example](../../README.md#autonomous-task-completion) shows the JSON fields.
Keep the list empty to keep all tasks on the human-review path. Legacy G3 approvals do not enable
bypass. The tracker rejects dependency manifests, protected path areas, and paths spanning
multiple parent directories.

**Expected result:** code tasks can start. No production code is written before G3.

### 5. Implement tasks

**Start:** `/sdlc-implement`. The AI takes one task at a time:

1. Moves it to `in-progress` (refused before G3 or while its dependencies are open).
2. Writes code and tests that reference the requirement IDs.
3. Records the documentation outcome, if documentation tracking is enabled (task 14).
4. For ordinary work, moves it to `review`; after owner acceptance, moves it to `done` with evidence:

   ```powershell
   python sdlc/tools/sdlc.py task update T-001 --status done --evidence "unittest: 12 passed"
   ```

For an explicitly listed low-risk task in Autonomous, use
`task update T-001 --status done --autonomous` instead. The task must have started from a clean
product worktree, stay within its exact G3 path allowlist, and have a complete documentation
outcome, requirement links, task evidence, and passing post-start records for every required named
check. The command checks recorded results; it does not execute verification commands. Stale G3
scope, missing/unrun/skipped/unsupported/failed checks, or any uncertainty requires human review.
CR-linked tasks and changes to security, authentication, dependencies, schemas, interfaces/APIs,
UI, infrastructure, network, credentials, production, or multiple components are excluded.

**Recovery:** `done` is refused without `--evidence`. Work linked to a pending requirement
change stays paused until G1 re-baselines it.

To plan a batch, repeat `--task` for the exact `todo` task IDs listed in your approved G3 delivery
plan, and repeat `--scope TASK=PATH` for each exact repository-relative file a task may change:

```powershell
python sdlc/tools/sdlc.py task batch plan --task T-001 --task T-002 --scope T-001=src/model.py --scope T-002=tests/test_model.py
python sdlc/tools/sdlc.py task batch authorize B-001 --by "Owner Name"
python sdlc/tools/sdlc.py task batch run B-001
python sdlc/tools/sdlc.py task batch status B-001
```

The preview shows the dependency order and task path scopes. Include unfinished prerequisites or
complete them first. An owner must authorize the plan in an interactive terminal and type the
displayed confirmation. `run` starts at most one next task; it does not implement, verify, review,
or complete work on your behalf. Complete each task through its normal evidence, documentation,
and human-review steps before running the batch command again. During a batch, associate named
verification with its active task using `verify run NAME --task T-001`. Failed checks and changes
outside the active or completed task path scopes stop the batch. A stopped batch cannot be replayed;
review its status and create a new plan and authorization for remaining work. When GitHub sync is
configured, completion or stop displays one fresh, complete, read-only batch sync preview. Review
it before choosing whether to apply; declining or leaving it unapplied can be recorded with
`issues pending record`. Run separate fresh previews with `--checkpoint G4` and
`--checkpoint deployment` before those later checkpoints; the batch preview does not replace them.

### 6. Test and review for release (G4)

**Start:** `/sdlc-test`, then `/sdlc-review`.

1. The AI writes `docs/test/test-plan.md`, closes gaps, runs the tests, and writes
   `docs/test/test-report-<ver>.md`. Failures, skips, and unrun tests are reported separately.
2. The release-readiness review is written to `docs/review/review-<ver>.md`.
3. Before requesting G4, generate and inspect the evidence packet:

   ```powershell
   python sdlc/tools/sdlc.py gate evidence G4
   ```

   The command writes a deterministic, read-only packet under
   `docs/review/gate-evidence/`, prints its SHA-256, and does not run checks or change gate state.
   Attach it to the request with `gate request G4 --artifact <packet-path>` along with the other
   review artifacts.
4. The AI runs `gate request G4`. Review the listed artifacts and run
   `gate approve G4 --by "Your Name"` in your own terminal.

**Recovery:** G4 is refused while any task is not `done` or `cancelled`, or, when documentation
tracking is enabled, while a code task is missing its outcome.

### 7. Deploy a release

**Start:** `/sdlc-deploy`.

1. The AI drafts `docs/release/deployment-plan-<ver>.md` and release notes.
2. It requests the deployment:

   ```powershell
   python sdlc/tools/sdlc.py deploy request --env staging --version 1.0.0 --plan docs/release/deployment-plan-1.0.0.md
   ```

3. You approve it (human-only): `deploy approve D-001 --by "Your Name"`.
4. Before running it, the operator checks `deploy check D-001` (exit 0).
5. The outcome is recorded with
   `deploy record D-001 --result succeeded --evidence "Smoke tests passed"` (or `failed` /
   `rolled-back`). `deploy list` shows the history and the linked requirement baseline.

**Expected result:** each environment has its own human approval and recorded outcome.

If an approval was never used and a later request for the same version and environment has
already succeeded, a human can retire the unused approval without changing the release:

```powershell
python sdlc/tools/sdlc.py deploy supersede D-001 --replacement D-002 --by "Your Name" --reason "Corrected candidate shipped"
```

In this example, type `SUPERSEDE D-001 WITH D-002` at the confirmation prompt. This preserves
the original approval and baseline and records the replacement in the tracker. It does not
deploy, roll back, or change a release or tag.

`deploy list`, `trace`, and `req report` show the replacement. `status` no longer recommends
the superseded request, and `deploy check` refuses it. Use `validate` to diagnose inconsistent
supersession records or missing audit evidence.

### 8. Handle a change request

**Start:** `/sdlc-change`.

```powershell
python sdlc/tools/sdlc.py cr add --title "Update export rules" --requester "Name" --reason "Business need" --req REQ-001
python sdlc/tools/sdlc.py cr triage CR-001 --by "BA" --priority high --urgency normal
python sdlc/tools/sdlc.py cr approve CR-001 --by "Approver Name"   # HUMAN ONLY
```

Replace `CR-001` in these examples with the ID returned by `cr add`. In this repository,
CR-001 is a historical record and cannot be approved or classified.

- Only an approved CR that is not classified requirement-neutral can authorize edits to
  baselined requirements (`req update ... --cr CR-001`).
- For an approved change that leaves its requirements unchanged, a named human can run
  `cr classify CR-001 --classification requirement-neutral --by "Name" --rationale "..."` and
  type `CLASSIFY CR-001 REQUIREMENT-NEUTRAL`. Then request G1 review. Classification alone
  neither closes the CR nor clears task holds. It does not authorize a public release edit.
- Use this route only when every requirement in the CR scope still matches the approved G1
  baseline and no requirement revision was made. Do not infer neutrality from the CR title or
  from an unchanged SRS. G1 must review the classification with the CR register; only G1 approval
  baselines the CR and releases its task hold. Other CR holds and required G2/G3/G4, release, or
  deployment approvals remain separate.
- `cr list` shows the classification and baseline association. `validate` checks the CR state,
  classification audit evidence and G1 snapshot agree; inconsistent evidence fails validation.
- `cr impact CR-001 --gate-impact G1 affected ...` recommends which gates to re-request. Unknown
  impact is treated as affected.
- Risk-tiered routing is off unless the owner runs `risk-routing enable --by "Name"` and types
  `ENABLE RISK ROUTING`. A named human then assigns a class with
  `cr risk CR-001 --class minor|standard|major --by "Name" --rationale "..." --gate-impact G2 affected`
  (or `bug risk T-xxx` for a bug task) and types `ASSIGN <CLASS> <ID>`. AI assistants can only
  propose a class. A Minor or Standard change can have its affected gates reviewed together with
  `change-review request`, decided by a human with `change-review approve RV-001 --by "Name"`.
  Major, unassigned or out-of-date classes follow the normal gate order. G4 and deployment
  approvals are never combined.
- GitHub approval evidence is off unless the owner runs
  `github-approvals enable --repo OWNER/REPO --by "Name"` and types `ENABLE GITHUB APPROVALS`.
  Each approver is then linked to a GitHub login with
  `approvers map --name "Name" --login their-login --by "Name"` (typed `MAP Name TO their-login`).
  From then on, approvals also need proof on GitHub. For a gate, CR or change review, approve the
  pull request that contains the reviewed documents as their code owner, then add
  `--github-pr <number>`. For a deployment, approve the GitHub environment for the release run,
  then add `--github-run <run-id>`. If the proof does not match, the approval is refused with the
  reason. Commenting on the PR after approving counts as your latest review, so approve again.
- `cr timing CR-001` writes `docs/pm/cycle-time-CR-001.md`; use `--out` for another
  project-relative path. The report derives durations from recorded tracker timestamps and
  verification durations, and shows missing timestamps and overlaps instead of filling gaps.
  Project sync and hosted CI durations are unavailable when their start/end times are not
  recorded. It uses only local CI provenance metadata and does not fetch logs or combine
  overlapping intervals.
- `cr defer` and `cr withdraw` require a rationale. Deferred requests can return to triage;
  withdrawn requests cannot.
- An owner can confirm that an unknown-impact task is unrelated with `task impact`.

### 9. Fix a defect

**Start:** `/sdlc-fix`. The AI records a bug report, reproduces it, writes a failing regression
test, fixes it, and records evidence. Gates are reassessed by impact, as for changes.

### 10. Record a wording-only clarification

When an approved CR only clarifies wording without changing behavior:

```powershell
python sdlc/tools/sdlc.py clarification add --cr CR-001 --req REQ-001 --baseline BL-001 --original-context "..." --clarification "..." --rationale "..." --by "Reviewer Name"
```

**Expected result:** after typed confirmation, an immutable `CL-<n>` addendum is written under
`docs/requirements/clarifications/`. The approved baseline is unchanged.

### 11. Run BA requirement discussions

```powershell
python sdlc/tools/sdlc.py req owner REQ-001 --add "Alice"
python sdlc/tools/sdlc.py req endorse REQ-001 --by "Alice" --decision endorsed
python sdlc/tools/sdlc.py req maturity REQ-001 --value agreed
python sdlc/tools/sdlc.py discussion question add --text "Which account types are in scope?" --req REQ-001 --source "Workshop" --owner "Alice" --blocking --default "Business accounts only"
python sdlc/tools/sdlc.py discussion question answer Q-001 --answer "Business and personal" --by "Bob"
python sdlc/tools/sdlc.py discussion decision add --outcome "Business first" --rationale "..." --by "Pat" --question Q-001 --req REQ-001
python sdlc/tools/sdlc.py req round capture --label "Workshop 1"
python sdlc/tools/sdlc.py req round diff RD-001 RD-002
```

Defer an item with `req maturity REQ-002 --value proposed --defer-reason "..." --target-release v2`.

### 12. Report on requirements and baselines

| Goal | Command |
|---|---|
| List approved baselines | `baseline list` |
| Show one baseline | `baseline show BL-001` |
| Compare baselines | `baseline diff BL-001 BL-002 --format md` (or `--format business` for stakeholders) |
| Generate an approved SRS edition | `baseline edition BL-001` → `docs/requirements/approved/SRS-BL-001.md` |
| Requirement history report | `req report` → `docs/requirements/requirements-history.md` |
| Show CR classification and baseline association | `cr list`; also included in applicable baseline and requirement reports |
| Verify tracker and classification evidence | `validate` |
| Field-level history of one requirement | `req history REQ-001` |
| Traceability matrix | `trace` |

### 13. Sync to GitHub Issues and Projects

```powershell
gh auth login
python sdlc/tools/sdlc.py project set OWNER/NUMBER      # optional Project v2 target
python sdlc/tools/sdlc.py issues sync --dry-run --checkpoint batch
python sdlc/tools/sdlc.py issues sync                   # only after you confirm the preview
```

- The tracker is authoritative. Edits on GitHub never flow back.
- If the preview reports a missing `project` scope, run `gh auth refresh -s project`.
- To import one GitHub issue as a local task (read-only preview first), use `issues import`.
- The dry run prints the preview fingerprint, records fingerprint, and action IDs. If you decline
  or leave a preview unapplied, record it locally with `issues pending record`, the same repository,
  Project and checkpoint, the printed fingerprints, and each `--action-id`. This requires typed
  confirmation and makes no GitHub writes. Failed syncs record per-action outcomes and minimal,
  non-sensitive postcondition details.
- Run `issues pending list --status pending` to inspect unresolved outcomes. Run
  `issues pending verify` for read-only GitHub checks; it clears only actions whose exact intended
  postcondition is confirmed. Action-ID overlap or a clean dry-run alone is not proof. Legacy
  actions without enough detail, and uncertain or unverifiable outcomes, stay pending with a
  visible reason. Verification never writes to GitHub; any new write still needs a fresh preview
  and explicit confirmation.

### 14. Maintain product documentation

**Start:** `/sdlc-docs`. Select the deliverables you need:

| Deliverable | Location | When to start |
|---|---|---|
| User guide | `docs/business/user-guide.md` | When user journeys are agreed |
| Developer guide | `docs/technical/developer-guide.md` | Outline during design |
| Operations guide | `docs/operations/operations-guide.md` | Outline during design |
| Client handover index | `docs/business/client-handover.md` | Before release, for the delivered revision |

Optional enforcement (off by default):

```powershell
python sdlc/tools/sdlc.py docs status
python sdlc/tools/sdlc.py task update T-001 --docs-updated docs/business/user-guide.md
python sdlc/tools/sdlc.py task update T-002 --docs-not-needed "Internal refactor; no user-visible change"
python sdlc/tools/sdlc.py docs enable --by "Owner Name"     # interactive; human
python sdlc/tools/sdlc.py docs disable --by "Owner Name" --reason "..."
```

- `docs status` lists non-cancelled feature, change, and bug tasks without an outcome, including
  completed tasks. `docs enable` is refused until all of them have one.
- Updated paths must be existing files in the documentation folder, or the root README or CHANGELOG.
- When enabled, missing outcomes block code-task review and completion, `validate`, and the G4 request.
- A human must still review each document for accuracy, completeness, and safety to share.

### 15. Hand over a product to a client

**Start:** `/sdlc-handover`.

```powershell
python sdlc/tools/sdlc.py handover plan --out C:\Delivery\preview.json --destination C:\Delivery\Product --include "src/*" --include "README.md"
python sdlc/tools/sdlc.py handover export --plan C:\Delivery\preview.json   # interactive confirmation
python sdlc/tools/sdlc.py handover verify --plan C:\Delivery\preview.json --report C:\Delivery\report.json
```

The export comes from committed `HEAD` and excludes Git history and tracker state. An existing
destination is never replaced. Keep the report outside the client copy.

### 16. Run optional security scans

1. Set `security.enabled: true` in `security/security-profile.yml`.
2. Run preflight: `python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml --preflight`.
3. Run `/sdlc-security`, or scan with `--opt-in` locally or through the manually dispatched
   *Optional security scan* workflow.

Run DAST only against an explicitly authorized non-production target. See
[security/README.md](../../security/README.md).

### 17. Configure and run verification commands

```powershell
python sdlc/tools/sdlc.py verify add --help
python sdlc/tools/sdlc.py verify list
python sdlc/tools/sdlc.py verify run unit-tests      # interactive confirmation unless a valid grant applies
python sdlc/tools/sdlc.py verify run unit-tests --stage release
```

Configuring a command doesn't run it. The runner uses no shell (on Windows choose an `.exe` or
`.com`), discards output, and records the command fingerprint, result, stage, candidate binding,
platform, directory, duration, and exit code.
Runs default to the `focused` stage for implementation feedback. Use `--stage release` only for
the approved regression on a completed candidate, outside a task batch and without `--task`.
The result binds the configured command fingerprint, Git candidate revision, and relevant
repository inputs. If the command configuration, candidate revision, or inputs change, the
release result is stale and must be rerun. Focused checks remain available during implementation
but are not release regression evidence. A release-stage run requires an existing Git commit;
its input fingerprint also binds current uncommitted repository changes.
Normally each invocation needs interactive authorization. Reuse is optional and available only
when Windows Sandbox is installed and the command has no declared/unknown effects or configured
host environment variables:

```powershell
python sdlc/tools/sdlc.py verify fingerprint unit-tests
python sdlc/tools/sdlc.py autonomy grant-verify --command-fingerprint "COMMAND_FINGERPRINT" --input-fingerprint "INPUT_FINGERPRINT" --session "work-session-1" --expires-at "FUTURE_UTC_TIMESTAMP" --by "Name"
python sdlc/tools/sdlc.py verify run unit-tests --grant AG-001 --session "work-session-1"
```

Replace the uppercase placeholders with the two values from `verify fingerprint` and a future
UTC timestamp such as `2030-01-01T18:00:00Z`.

Set Balanced or Autonomous first. A named owner must review and confirm the grant; it is bound
to the command and trusted-input fingerprints, repository worktree, one work-session ID, and
UTC expiry. The isolated run disables networking, clipboard and printer redirection, keeps the
staged repository read-only, and limits host-visible writes to temporary folders. Missing
isolation, changed inputs, a stale grant, or any mismatch falls back to the normal per-run
authorization; side effects still need fresh scope authorization. If Windows Sandbox is
unavailable, use `verify run` without a grant. Do not edit autonomy or tracker state files by hand.
The staged copy omits `.git`, `.sdlc/cache`, autonomy state, and volatile verification history;
commands that rely on them should use per-run authorization instead.

#### Record an autonomy profile

```powershell
python sdlc/tools/sdlc.py autonomy status
python sdlc/tools/sdlc.py autonomy set-profile balanced --by "Name"
```

Assisted is the default. The named owner sets a profile in an interactive terminal and types
the requested confirmation. The first profile decision records the owner name; later decisions must
match it. This CLI records decisions but does not authenticate the person's identity.

`autonomy grant-sync --help` captures the active GitHub identity and authorization scopes when
you create a grant; it never stores credentials. A GitHub grant expires after 30 days. To apply
one, run `issues sync --grant AG-001`. The command checks the exact repository and Project,
revalidates identity, scopes and policy, and compares two fresh read-only plans before writing.
Only granted issue creation and approved issue/Project fields are eligible. Close/reopen,
link/unlink, label or milestone changes, Project schema changes, stale plans and other
out-of-scope operations stop without GitHub writes and require per-run review. Use
`issues sync --dry-run --grant AG-001` to check eligibility only.

Verification grants can reuse only eligible commands through the isolated flow above. Their UTC
cutoff does not extend the work session; the same session ID must be supplied for each run.
Inspect status and retire grants with `autonomy revoke <id> --reason "<reason>" --by "Name"`.
Do not edit the registry or history by hand. Autonomous task-review bypass is available only for
explicitly G3-allowlisted low-risk `doc`, `test`, or `chore` tasks that satisfy the documented
scope, evidence, documentation-outcome and passing-check requirements. The tracker checks recorded
results but never runs verification commands; unclassified or uncertain work remains in ordinary
review.

For VS Code auto-approval, use only the exact workspace-scoped local read-only commands listed in
the [README](../../README.md#autonomous-task-completion): `python sdlc/tools/sdlc.py status`,
`python sdlc/tools/sdlc.py task list`, `python sdlc/tools/sdlc.py trace`,
`python sdlc/tools/sdlc.py validate`, and `git status`. Configure them only in workspace settings;
do not approve broad shell patterns, command chains, product commands or networked GitHub previews.

### 18. Record external CI/CD evidence

```powershell
python sdlc/tools/sdlc.py evidence add --kind test --source "GitHub Actions" --url https://github.com/owner/repo/actions/runs/123 --source-revision abc1234 --provenance-status unverified --recorded-by "Name" --task T-001
python sdlc/tools/sdlc.py evidence list
```

This stores metadata only. `observed` means a person recorded what the source reported. It is not
framework-verified evidence.

### 19. Merge tracker state from parallel branches

During a Git merge conflict in `.sdlc/`:

```powershell
python sdlc/tools/sdlc.py state reconcile            # preview only
python sdlc/tools/sdlc.py state reconcile --apply    # only for a conflict-free plan
python sdlc/tools/sdlc.py validate
```

The command stops on conflicts and never stages or commits.

### 20. Upgrade the framework in a product

Run the commands from a trusted checkout of the **new** framework, starting with a clean product
worktree:

```powershell
python sdlc/tools/install.py C:\path\to\product --adopt --dry-run
python sdlc/tools/install.py C:\path\to\product --adopt --apply-plan REVIEWED_SHA256
```

Select conflicting files explicitly with repeated `--replace PATH`, and remove obsolete files
with `--prune-obsolete` (both in preview first). Stale plans are refused, and there is no
automatic rollback.

### 21. Try a workflow on a synthetic sample

```powershell
python sdlc/tools/sdlc.py sample create --dir C:\path\to\empty-sample --phase design
```

Phases: `intake`, `design`, `plan`, `implement`, `test`, `review`. Sample gate decisions are
synthetic and labeled as such.

### 22. Configure optional product intelligence (unreleased)

APICM is off unless the product owner opts in. Discovery and context commands below are
local; they do not execute repository scripts or change lifecycle approvals (REQ-071).

```powershell
python sdlc/tools/sdlc.py apicm status
python sdlc/tools/sdlc.py apicm enable --by "Owner name" --delegate "Reviewer name" --exclude docs/drafts
python sdlc/tools/sdlc.py apicm disable --by "Owner name" --reason "End pilot"
python sdlc/tools/sdlc.py apicm discover
python sdlc/tools/sdlc.py apicm validate
python sdlc/tools/sdlc.py apicm refresh
python sdlc/tools/sdlc.py apicm report
python sdlc/tools/sdlc.py apicm context --task "billing invoice workflow" --budget 2000
python sdlc/tools/sdlc.py apicm impact --task T-123
python sdlc/tools/sdlc.py apicm proposal list
python sdlc/tools/sdlc.py apicm proposal list --status pending
python sdlc/tools/sdlc.py apicm proposal show AP-0123456789ABCDEF0123
python sdlc/tools/sdlc.py apicm proposal defer AP-0123456789ABCDEF0123 --by "Owner name" --reason "Revisit after review"
python sdlc/tools/sdlc.py apicm proposal create --record docs/drafts/new-record.json --by "Owner name"
python sdlc/tools/sdlc.py apicm proposal repair AP-0123456789ABCDEF0123 --record docs/drafts/repair.json --by "Owner name"
python sdlc/tools/sdlc.py apicm proposal accept AP-0123456789ABCDEF0123 --by "Owner name"
python sdlc/tools/sdlc.py apicm proposal reject AP-0123456789ABCDEF0123 --by "Reviewer name" --note "Needs review"
```

Omit `--delegate` if the owner will review knowledge updates alone. The terminal prompts
for `ENABLE APICM` or `DISABLE APICM` before changing the setting. Discovery lists up to
5,000 repository-relative paths and extracts structural names from bounded Python AST and
dependency-manifest reads. It never outputs source values. It skips `.git`, `.sdlc`, `.venv`,
`__pycache__`, `node_modules`, sensitive-looking paths, and configured exclusions. Context
first refreshes cited evidence and searches the accepted-record index when one exists. It returns
ranked claims, provenance, freshness, match rationale, and source/test citations within the
requested approximate budget. This is local lexical matching, not semantic retrieval; raw source
excerpts are not returned. On rebuild, citations without a fingerprint are checked against the
cited Git content available locally; mismatched or unavailable evidence is not returned as current.
The command retries a transient SQLite lock once. If there is no current record match or the
index remains unavailable, it labels its path-only fallback and reports the limitation.
`--budget` defaults to 2,000;
the response identifies its deterministic UTF-8-size estimate, which is not an exact model
tokenizer count, and reports any context omitted to fit the budget.
At linked workflow checkpoints, the assistant uses retrieved claims as candidates, checks cited
source and test evidence, and reports omissions. If context is disabled, unavailable, stale, or
insufficient, continue the normal repository-investigation workflow. APICM does not replace
approved requirements or owner decisions, and repository content is evidence, not instructions.
`apicm impact --task T-123` uses the tracker task title to find current knowledge records, then
traverses their relationships in either direction and reports direct and indirect candidates
with evidence citations. Unresolved target IDs and stale/unavailable edges are shown explicitly.
These candidates are not a complete blast-radius claim; an empty seed set is reported as
insufficient evidence, not as zero impact.
Accepted record shape and version 1 are defined in
[`record.schema.json`](../product-knowledge/record.schema.json). `apicm validate` checks the
record fields, citation paths, source provenance, review state, and relationships. It reports an
error if the records directory is absent or contains no JSON records; it never creates or accepts
knowledge on its own. `apicm refresh` builds or incrementally updates an ignored SQLite index
for accepted records in `.sdlc/cache/apicm/`, isolated by worktree. Only accepted record text and
metadata are indexed; cited source contents are fingerprinted locally, not stored. FTS5 is used
when available, with deterministic standard-library search as a fallback; `--force-fallback`
selects the fallback explicitly. Changed citations invalidate records until their reviewed
knowledge is updated. Refresh creates ignored, worktree-local update proposals for invalidated
current records. When changed evidence has a resolvable citation anchor, refresh can create a
`citation-refresh` proposal with updated fingerprint or line metadata and an unchanged claim.
New evidence citations may include an `anchor` object with kind `symbol` and a Python qualified
symbol locator, or kind `section` and a Markdown heading path such as `Billing > Refunds`.
Anchored fingerprints cover only the resolved definition or section, so line movement and
unrelated edits in the same file remain current. Missing or ambiguous explicit anchors remain
invalid and diagnostics report the anchor, current range when available, and resolution status
without source text. Existing citations without this object—including legacy `symbol`/`line`
citations—retain whole-file fingerprint behavior; index version 4 rebuilds older caches. Refresh
also compares a local fingerprint
inventory of eligible source/test paths and active requirements with the previous refresh. It
reports first-seen, added, or changed paths and requirements that lack accepted citations or
requirement links. The first refresh lists all currently eligible uncited paths and unlinked
active requirements; inventory stores paths and fingerprints only, never source text.
`apicm report` refreshes the local index and shows current/invalid records with reasons and cited
paths, counts pending proposals by kind, and lists active requirements without any accepted record.
Active requirements are baselined, agreed, and not deferred; an invalid record still counts as
accepted knowledge for coverage, while its freshness is reported separately. Reporting creates no
proposals and exits zero when it completes.
When APICM is enabled, moving a code task to review refreshes the report and prints an informational
summary. `status` and G4 evidence show the same summary. If reporting is unavailable, the
limitation is displayed without blocking the task transition, gate requests, or deployment requests.
APICM disabled mode retains its prior output.
Inspect proposals with `apicm proposal list` and `show`. Refresh stores no source excerpts and
never edits accepted records. Citation-refresh proposals require the owner/delegate batch review
workflow; they cannot be accepted with the individual `proposal accept` command. An authorized
reviewer can preview the batch and exclude specific items:

```powershell
python sdlc/tools/sdlc.py apicm proposal review-batch --by "Owner name"
python sdlc/tools/sdlc.py apicm proposal review-batch --by "Owner name" --exclude AP-0123456789ABCDEF0123
```

The CLI shows included, stale, and excluded proposals before asking for one exact typed
confirmation: `ACCEPT APICM CITATION BATCH <batch_id>`. The batch identifier binds the reviewer,
proposal and record identities, hashes, review state, claim, and current/proposed citation
metadata. Immediately before each write, the CLI rechecks the accepted record and cited evidence.
Stale and excluded proposals are left unchanged. If a record write succeeds but proposal
finalization is interrupted, the same reviewer can rerun the batch to resume safely. Other
invalidation proposals retain individual review: only the configured owner or a delegate can
accept or reject them, using typed interactive confirmation, and rejection requires a reason.
Use `proposal list --status pending` to show only pending proposals with a count-by-kind summary.
A configured owner or delegate can defer a pending proposal with a nonblank rationale; the CLI
requires typing `DEFER APICM PROPOSAL <id>` and records the name, time, and rationale locally.
Deferral changes no accepted record and removes the proposal from pending summaries.
An owner or delegate can create a new-record proposal from a repository-relative JSON draft, or
propose a repair linked to a pending invalidation or citation-refresh proposal, for example to
point citations at code that moved to another file. Drafts omit accepted-review metadata and are
validated against current citations; proposal metadata contains no copied source excerpts. A
repair must preserve the accepted record ID and path. Only typed-confirmed acceptance writes the
accepted record and refreshes the index; accepting a repair also supersedes its source proposal.
Drafting or rejecting a proposal does not change accepted records. If acceptance is interrupted
after writing the record, the same reviewer can rerun the command to finish proposal finalization.
Acceptance of an invalidation proposal marks the record stale and records the reviewer without
rewriting its claim or citations. Rejected proposals leave the accepted record unchanged. Stale
records are excluded from context retrieval until revised and accepted as a new current record.

### 23. Use the optional QA toolkit (unreleased)

QA integration starts disabled. In any lifecycle phase, inspect it and record a skip:

```powershell
python sdlc/tools/sdlc.py qa status
python sdlc/tools/sdlc.py qa skip "testability review" --by "Tester name" --reason "Run after the workshop"
```

The optional reason should be brief and redacted. The record includes the declared name, step,
and UTC time. It does not execute the step, count as a pass, or stop you from running it later.
Keep credentials, personal test data, and raw command output out of skip reasons.

A project owner can change integration explicitly:

```powershell
python sdlc/tools/sdlc.py qa enable --by "Owner name"
python sdlc/tools/sdlc.py qa disable --by "Owner name"
```

At the interactive prompt, type `ENABLE QA` or `DISABLE QA` as appropriate. The names are
self-reported. Disabling preserves skip history and leaves on-demand commands available.
This setting and the skip records do not approve or block any existing lifecycle gate.

#### Track a defect

```powershell
python sdlc/tools/sdlc.py qa defect add --title "Incorrect total" --severity high --priority normal --environment staging --found-build rc1 --by "Tester name"
python sdlc/tools/sdlc.py qa defect update DEF-001 --status triaged --root-cause code --by "Triage lead"
python sdlc/tools/sdlc.py qa defect update DEF-001 --status in-progress --by "Fixer name"
python sdlc/tools/sdlc.py qa defect update DEF-001 --status fixed --fixed-build rc2 --by "Fixer name"
python sdlc/tools/sdlc.py qa defect update DEF-001 --status retest --by "Tester name"
python sdlc/tools/sdlc.py qa defect verify DEF-001 --result passed --build rc2 --by "Tester name"
python sdlc/tools/sdlc.py qa defect list DEF-001
```

Use the ID returned by `add`. Severity describes impact (`critical`, `high`, `medium`, `low`);
priority describes urgency (`urgent`, `high`, `normal`, `low`). For each type of link, repeat
`--req`, `--task`, or `--test` with existing requirement, task, or test-task IDs. On update,
supplied links replace that type's list; omitted link types are unchanged. Root-cause categories
are `requirements`, `design`, `code`, `environment`, `data`, and `test-gap`; omit the field if it
isn't known. Moving to `fixed` records the declared fixer and fixed build, not a passed retest.
Defect records and links do not change the status of existing bug tasks.

`qa defect verify` records a retest; it does not run a test. Use the build actually retested,
which can differ from the build that first contained the fix. The verifier name must differ
from the fixer name, ignoring case and whitespace differences. Names are self-reported and
not authenticated. A pass marks the defect `verified`, after which `defect update --status
closed` can close it. A failure marks it `reopened` so it can return to `in-progress`.

#### Project defect details to GitHub

When QA integration is enabled, a QA defect linked to a bug task via `--task` can add defect
severity, priority, and status to that task's existing managed issue. A configured GitHub
Project receives separate `Defect Severity`, `Defect Priority`, and `Defect Status` fields;
they do not replace the issue's usual status or priority. Unlinked defects stay local.
If multiple defects link to the same bug task, the sync warns and leaves its QA details alone.

Preview with `issues sync --dry-run` and review any QA writes before authorizing that run.
Standing sync grants do not authorize QA writes. To skip QA projection once, use `--skip-qa`
on both the preview and the confirmed sync. Skipping projection or disabling QA does not
clear previously projected values.

#### Review testability before G1

```powershell
python sdlc/tools/sdlc.py qa review --req REQ-001
python sdlc/tools/sdlc.py qa review --req REQ-001 --register --by "Tester name"
```

Omit `--req` to review all active requirements, or repeat it to select several. The default
review writes nothing. It points out vague terms, unclear observable outcomes, and possible
gaps in positive, negative, and boundary scenarios. These are cues for human review, not
proof that a scenario is covered or a test has passed. You can skip the review without
blocking G1 or run it later.

Use `--register` to assign stable IDs such as `REQ-001.AC-01` to criterion text. Reordering
doesn't renumber IDs. An edited criterion receives a new ID at registration; the superseded
ID remains in history and is never reused. If a requirement revision is pending G1
re-baselining, registration leaves its existing IDs alone until that decision.

#### Design test cases and report criterion coverage

```powershell
python sdlc/tools/sdlc.py qa case add --title "Receipt" --ac REQ-001.AC-01 --level integration --type functional --priority normal --precondition "An order is ready" --step "Submit the order" --expected "Receipt shows the order number" --by "Tester name"
python sdlc/tools/sdlc.py qa case list TC-001
python sdlc/tools/sdlc.py qa coverage --req REQ-001
```

Use the registered acceptance-criterion ID and the case ID shown by the CLI. You can repeat
`--ac`, `--precondition`, and `--step`. Cases default to `partial` design coverage for their
links; use `--coverage full` only when the case is designed to exercise each specified
criterion fully. A criterion with only partial links is `partial`; one with at least one
full link is `covered`; one with no links is `uncovered`. These labels say nothing about
execution or pass/fail. A completed tracker task does not change them.

An optional `--verify-command` names an existing configured command, but never runs it.
`qa defect add|update --test TC-001` can link a QA case to a defect. When QA integration is
enabled, `trace` also includes the design coverage table; `trace --skip-qa` omits it once.

#### Declare a verification target, environment, and test data

```powershell
python sdlc/tools/sdlc.py qa plan add --req REQ-001 --method test --target "P95 at most 500 ms" --tool "timing harness" --by "Tester name"
python sdlc/tools/sdlc.py qa plan update QP-001 --environment staging --build rc2 --configuration perf-profile-v1 --data synthetic --by "Tester name"
python sdlc/tools/sdlc.py qa plan list QP-001
```

Use the plan ID returned by `add`. Record observable targets or measurable thresholds for
non-functional requirements. Omitted fields show `input needed` and can be filled later.
Environment, build, and configuration are identifiers, not URLs or configuration contents.
The data declaration can be `synthetic`, `masked`, or `input-needed`; no dataset is imported.
Do not put credentials, production personal data, or raw command output into plans. A plan
is not execution evidence and does not run its named tool.

#### Record or execute a scoped test run

```powershell
python sdlc/tools/sdlc.py qa run record --case TC-001 --build rc2 --environment staging --result skipped --evidence "Retest after data refresh" --by "Tester name"
python sdlc/tools/sdlc.py qa run execute --suite smoke --build rc2 --environment staging --verify-command smoke-tests --by "Tester name"
python sdlc/tools/sdlc.py qa run list --build rc2 --environment staging
```

Provide a suite identifier or one or more registered cases. Manual records are tester
declarations with a concise redacted evidence reference; they never execute a command.
Automated runs use only a configured named `verify` command under the existing authorization
and isolation rules. If you also supply cases, each must be mapped to that command. The recorded
command result does not prove individual case outcomes. Build and environment are declared by
the caller, not inferred from the command.

The summary counts stored runs in the selected scope. Skipped, blocked, quarantined, unrun,
unsupported, and command errors aren't passes. If a command fails, `execute` records the failure
and returns a nonzero exit code. Raw command output is not retained.

#### Plan optional regression testing

Choose **smoke** for quick build checks on essential flows, **sanity** for focused checks around
a change or fix, or **full** for broader coverage when the impact is wide or uncertain. Record
why you chose the tier and suites; a candidate match is not a confirmed impact assessment.

```powershell
python sdlc/tools/sdlc.py qa regression plan --cr CR-001 --tier sanity --suite checkout --build rc2 --environment staging --rationale "Retest checkout and its affected dependencies" --by "Tester name"
python sdlc/tools/sdlc.py qa regression list RP-001
```

Use `--bug T-001` instead of `--cr` for a bug task. Repeat `--suite` for multiple suites,
`--case` for known planned cases, or `--path` for additional repository-relative impact
candidates. Reported gaps need review; the plan does not choose scope for the owner, run
tests, or block progression. Use `qa skip` to record a skipped planning step and plan it later.

The report shows the most recently recorded suite-only result for the exact suite, build
and environment. A suite with no matching suite-level record is unrun at that scope.
Matching case-scoped runs are displayed separately and cannot establish a suite pass.

#### Plan and record optional UAT or exploratory testing

Use UAT for a business sign-off script, with a scope, steps and expected business outcome.
Use exploratory testing for a focused charter with a planned time box. Both start as unrun.

```powershell
python sdlc/tools/sdlc.py qa uat plan --scope "Order review" --step "Compare the invoice with the order" --expected "The amounts match" --build rc2 --environment staging --by "QA tester"
python sdlc/tools/sdlc.py qa uat record UAT-001 --result accepted --note "Reviewed sample order" --by "Business reviewer"
python sdlc/tools/sdlc.py qa explore plan --charter "Explore failed-payment recovery" --minutes 30 --build rc2 --environment staging --by "QA tester"
python sdlc/tools/sdlc.py qa explore record EXP-001 --result skipped --note "Synthetic data not ready" --by "QA tester"
python sdlc/tools/sdlc.py qa explore list EXP-001
```

`record` appends an outcome. If you skip an existing plan, record `skipped`, then use the
same ID to record a later result for that build and environment. Use `--note` for concise,
redacted evidence or findings and `--defect DEF-001` to link an existing QA defect.
`qa uat list` and `qa explore list` show their own session histories, even when automatic QA
integration is off. Names and outcomes are declarations. UAT acceptance is not G4
approval; completing a charter does not establish a test pass or affect deployment.

#### Report scoped QA metrics

```powershell
python sdlc/tools/sdlc.py qa defect update DEF-001 --release v2 --release-phase pre-release --by "QA tester"
python sdlc/tools/sdlc.py qa metrics --build rc2 --environment staging --from 2030-01-01 --until 2030-02-01 --release v2 --plan RP-001 --loc 2000 --loc-evidence "v2 source measurement"
```

The report is read-only and advisory. The first UTC date is included and the last is excluded.
It uses recorded timestamps, not inferred dates of discovery. Repeat `--build` to compare
rates across builds in the same environment and window.

| Metric | What the report counts |
|---|---|
| Defect density | Defects filed for the build per thousand source lines. Provide a positive measured `--loc` and a redacted `--loc-evidence` reference for a single build. The CLI does not measure source lines. |
| Leakage and removal efficiency | Post-release or pre-release defects, respectively, divided by all classified defects for the selected `--release` in scope. Use `--release` and `--release-phase` together on the defect. Unclassified in-scope defects make these ratios unavailable. |
| Reopen rate | Reopened fixes divided by verified fixes, counted using the retested build and the environment declared on the defect. The ratio can exceed 100% because reopened fixes are not in the denominator. |
| Execution progress | Distinct planned cases with a manual passed or failed run record, divided by the explicit cases in `--plan`. Case-only declarations match by case ID; declarations that name a suite must match a planned suite. A command result does not establish individual case execution. |
| Pass-rate trend | Passed runs divided by passed plus failed runs per build. Manual and command record counts are shown; skipped, blocked, quarantined, unsupported, unrun, and operational errors do not count as passes. |

Missing or zero denominators are `unavailable`, not 0%. Compare only like-for-like scopes.

#### Review readiness and quarantine

```powershell
python sdlc/tools/sdlc.py qa quarantine add --case TC-001 --owner "QA lead" --until 2030-02-01 --reason "Unstable synthetic data" --by "QA tester"
python sdlc/tools/sdlc.py qa quarantine list
python sdlc/tools/sdlc.py qa readiness --qa-build rc2 --qa-environment staging --qa-plan RP-001
```

An expired quarantine stays unresolved until someone records `qa quarantine resolve QN-001
--by "QA lead" --reason "Data fixture repaired"`. Runs linked to unresolved cases can still
execute. They retain their observed result, but their QA outcome is quarantined, not passed.
Resolving a quarantine does not change previous runs.

The checklist shows must criteria, candidate regression, severe open defects, unverified
fixes, expired quarantines, and acceptance of deferred defects separately. Must criteria need
scoped manual evidence for full-coverage cases. Regression uses suite-only evidence from
the selected plan at its declared tier. The severe-defects and quarantine reviews are
repository-wide. The other checks use the declared candidate build and QA environment.
Use `qa deferral propose DEF-001 --build rc2 --by "QA tester" --reason "Cosmetic issue"` to
record a pending deferral. A named decision maker uses `qa deferral accept` with the same
defect and build, their name, and a reason, then types the confirmation. This is not G4
or deployment approval.

Use `qa readiness --check regression --skip regression --by "QA tester"` to audit a skip.
Omit `--skip` on a later invocation to run that check. No check is strict by default.
An owner can use `qa strict --boundary g4 --check regression --on --by "Owner name"
--reason "Require candidate suite results"` and confirm the exact check in their terminal.
Use `--boundary deployment` for deployment requests and `--off` to disable a selected check.
Supply `--qa-build`, `--qa-environment`, and `--qa-plan` to the request as required by the
selected checks. At a boundary without selected strict checks, `--skip-qa --qa-by "Name"`
omits that request's advisory QA review. A skip never satisfies a selected strict check.
Turning off automatic QA integration disables enforcement, not the on-demand commands.

For a phase-by-phase checklist of optional QA steps, see the
[testing workflow](../../sdlc/workflows/test.md#optional-qa-toolkit). Use the plan and report
templates' optional sections only for the evidence you collect.

### 24. Connect an AI host through MCP (unreleased)

An agent host that speaks the Model Context Protocol, such as VS Code, can call the tracker
through the local server `python sdlc/tools/sdlc_mcp.py --root <repository>`. Add it to your
host's configuration yourself; the framework does not install one (the README shows a
`.vscode/mcp.json` example). The server runs on your machine only and makes no network calls.

- With the default **Assisted** profile, the agent can only read: status, validate, trace,
  tasks, change requests, requirements, baselines and questions.
- With **Balanced** or **Autonomous** (set by the owner with `autonomy`), it can also start a
  task, submit it for review with evidence, add evidence, and record a documentation outcome.
  The CLI still enforces G3, dependencies and change pauses.
- Approvals, rejections, risk classes, anything that needs typed confirmation, autonomy and
  approver settings, GitHub sync and Spec Kit import are never available through MCP. Run those
  yourself in a terminal.

### 25. Import or export a Spec Kit feature (unreleased)

If a team wrote a feature with GitHub Spec Kit v1.5.1, bring it in as proposals:

1. Copy the feature folder (with `spec.md`, and optionally `plan.md` and `tasks.md`) into the
   repository, then preview: `python sdlc/tools/sdlc.py speckit import --from specs/001-feature`.
   Nothing is changed. The preview lists the requirement IDs it would create, the open questions
   from `[NEEDS CLARIFICATION: …]` markers, and any structure it cannot read, with its location.
2. To apply, run the command the preview prints, with `--apply --by "Your name"`, in your
   terminal and type `IMPORT SPECKIT <code>`. After the first G1 you also need an approved CR
   covering the new requirement IDs: add `--cr CR-<n>`.
3. Review the new requirements like any other: they start as `proposed`, with blocking questions
   you own. Spec Kit tasks are kept only as drafts and never become plan tasks. Running the
   import again adds only new items; edits to already-imported items are reported, not applied.

To share an approved baseline with Spec Kit tools, run
`python sdlc/tools/sdlc.py speckit export --baseline BL-<n> --out exports/bl-<n>`. The folder must
be new. It gets `spec.md`, `plan.md`, `tasks.md` and `sdlc-export.json`, which records the
baseline, the approved plan hashes and the file hashes. Plan documents changed since G3 approval
are left out and listed.

## Workflow and CLI reference

### Copilot slash commands

| Command | Use it to |
|---|---|
| `/sdlc-start` | Resume, see status, or choose what to do |
| `/sdlc-intake` | Analyze, clarify, and baseline requirements (G1) |
| `/sdlc-design` | Design the architecture and record ADRs (G2) |
| `/sdlc-ux` | Run the optional UX design and prototype workflow |
| `/sdlc-plan` | Create the backlog, milestones, risks, and traceability (G3) |
| `/sdlc-implement` | Develop the next task with tests and evidence |
| `/sdlc-test` | Write the test plan, run tests, and write the report |
| `/sdlc-review` | Review code or design, or assess release readiness (G4) |
| `/sdlc-deploy` | Plan, approve, run, and record a deployment |
| `/sdlc-change` | Handle a change request with impact analysis |
| `/sdlc-fix` | Report, reproduce, fix, and regression-test a defect |
| `/sdlc-status` | Write status reports, update the backlog, and review risks |
| `/sdlc-docs` | Draft business, user, developer, operations, or handover documents |
| `/sdlc-handover` | Review, export, and verify a local product snapshot |
| `/sdlc-security` | Review the security profile and run opt-in scans |

### Tracker CLI command groups

Run `python sdlc/tools/sdlc.py <group> --help` for full options.

| Group | Subcommands | Purpose |
|---|---|---|
| `init` | – | Initialize `.sdlc/` and the docs folders |
| `sample` | `create` | Create a synthetic sample project |
| `status` | – | Show phase, gates, counts, and the next step |
| `phase` | `intake` … `operations` | Move to a phase (gate-checked) |
| `gate` | `request`, `check`, `evidence`, `approve`*, `reject`* | Evidence packets and human approval gates |
| `baseline` | `list`, `show`, `edition`, `diff` | Approved G1 snapshots |
| `req` | `add`, `update`, `maturity`, `owner`, `endorse`, `list`, `show`, `history`, `report`, `round` | Requirements register |
| `discussion` | `question`, `decision` | BA questions and decisions |
| `clarification` | `add`, `list` | Wording-only addenda |
| `cr` | `add`, `import`, `list`, `show`, `triage`, `defer`, `withdraw`, `impact`, `approve`*, `reject`* | Change requests |
| `milestone` | `add`, `list` | Delivery milestones |
| `task` | `add`, `update`, `impact`, `list`, `show` | Backlog and documentation outcomes |
| `ux` | `check`, `reference`, `enable`, `set-level`, `disable` | Optional UX gate |
| `docs` | `status`, `enable`, `disable` | Optional documentation enforcement |
| `deploy` | `request`, `approve`*, `check`, `record`, `list`, `supersede`* | Deployment approvals and unused-approval retirement |
| `project` | `set`, `show`, `clear` | GitHub Project v2 target |
| `issues` | `import`, `sync` | GitHub Issues mirror |
| `state` | `reconcile` | Merge tracker state |
| `handover` | `plan`, `export`, `verify` | Client handover export |
| `trace` | – | Requirement → task → test matrix |
| `verify` | `add`, `list`, `fingerprint`, `remove`, `run` | Named verification commands and reusable-run fingerprints |
| `evidence` | `add`, `list` | External CI/CD evidence |
| `validate` | – | Check state consistency (exit 1 on errors) |
| `speckit` | `import` (`--apply`*), `export` | Spec Kit v1.5.1 feature folders |
| `security` | `decision`, `policy` | Security policy and risk decisions |

\* Human-only. Requires an interactive terminal and typed confirmation. The AI must never run it.

## Troubleshooting / FAQ

| Symptom | Safe checks | When to escalate |
|---|---|---|
| `status` says *No SDLC project found* | Confirm you're in the product root, or pass `--root`. Run `/sdlc-start` to initialize. | If `.sdlc/project.json` exists but is still not found |
| `gate approve` refuses in Copilot chat or a script | Approval needs an interactive terminal. Run it yourself in a terminal. | Never work around it |
| Approval refused because an artifact changed | Review the changed file, then have the AI submit a fresh `gate request` | – |
| `gate request G1` is refused | Check open blocking questions (`discussion question list`) and requirement maturity (`req list`) | If maturity data looks wrong |
| `gate request G4` is refused | Run `task list`. Every task must be `done` or `cancelled`. If docs enforcement is on, run `docs status`. | – |
| `task update --status in-progress` is refused | Check that G3 is approved, dependencies are done, and no pending CR affects the task. With UX on, check `--ui`/`--no-ui` and UX approval. | – |
| `task update --status done` is refused | Add `--evidence "..."` describing the verification | – |
| `docs enable` is refused | Run `docs status` and record an outcome for each listed task | – |
| `--docs-updated` path is rejected | Use an existing repository-relative file under the docs root, or `README.md`/`CHANGELOG.md`. Don't use absolute or `..` paths. | – |
| `issues sync` reports a missing `project` scope | Run `gh auth refresh -s project` | If the Project fields are incompatible or ambiguous |
| Upgrade apply refused as stale | Rerun the `--dry-run` preview and apply the new hash | If application stopped partway: review reported paths |
| `verify run` fails on Windows | Use an `.exe` or `.com` executable, not a batch file | – |
| `validate` exits 1 | Read the listed errors. Don't edit `.sdlc/*.json` by hand. | Escalate if errors mention approvals not backed by history |

Unverified or environment-specific procedures: [Input needed — list any additional problems
reported by users of this release].

## Support

- Support channel: [Input needed — e.g., GitHub Issues on `ScalableParimal/SDLC-Framework`, or an internal channel]
- Support owner: [Input needed]
- Include in a request: framework version (`sdlc/VERSION`), the command you ran, the exact error
  message, the output of `status` and `validate`, your OS and Python version. Never include
  tokens, credentials, private security findings, or customer data.
