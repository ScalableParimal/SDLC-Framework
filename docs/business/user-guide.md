# User guide - Agentic SDLC Framework

Release/revision: v1.18.0 candidate (unreleased) | Document owner:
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

### 6. Test and review for release (G4)

**Start:** `/sdlc-test`, then `/sdlc-review`.

1. The AI writes `docs/test/test-plan.md`, closes gaps, runs the tests, and writes
   `docs/test/test-report-<ver>.md`. Failures, skips, and unrun tests are reported separately.
2. The release-readiness review is written to `docs/review/review-<ver>.md`.
3. The AI runs `gate request G4`. Review and run `gate approve G4 --by "Your Name"`.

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
python sdlc/tools/sdlc.py issues sync --dry-run
python sdlc/tools/sdlc.py issues sync                   # only after you confirm the preview
```

- The tracker is authoritative. Edits on GitHub never flow back.
- If the preview reports a missing `project` scope, run `gh auth refresh -s project`.
- To import one GitHub issue as a local task (read-only preview first), use `issues import`.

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
```

Configuring a command doesn't run it. The runner uses no shell (on Windows choose an `.exe` or
`.com`), discards output, and records only a fingerprint, platform, directory, duration, and exit code.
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
python sdlc/tools/sdlc.py apicm context --task "billing invoice workflow" --budget 2000
python sdlc/tools/sdlc.py apicm impact --task T-123
python sdlc/tools/sdlc.py apicm proposal list
python sdlc/tools/sdlc.py apicm proposal show AP-0123456789ABCDEF0123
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
current records. Use `apicm proposal list` and `show` to inspect them. Only the configured owner
or a delegate can accept or reject; the command requires a typed interactive confirmation, and
rejection requires a reason. Acceptance marks the record stale and records the reviewer without
rewriting its claim or citations. Rejected proposals leave the accepted record unchanged. Stale
records are excluded from context retrieval until revised and accepted as a new current record.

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
| `gate` | `request`, `check`, `approve`*, `reject`* | Human approval gates |
| `baseline` | `list`, `show`, `edition`, `diff` | Approved G1 snapshots |
| `req` | `add`, `update`, `maturity`, `owner`, `endorse`, `list`, `history`, `report`, `round` | Requirements register |
| `discussion` | `question`, `decision` | BA questions and decisions |
| `clarification` | `add`, `list` | Wording-only addenda |
| `cr` | `add`, `import`, `list`, `triage`, `defer`, `withdraw`, `impact`, `approve`*, `reject`* | Change requests |
| `milestone` | `add`, `list` | Delivery milestones |
| `task` | `add`, `update`, `impact`, `list` | Backlog and documentation outcomes |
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
