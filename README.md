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

Prerequisites: VS Code with GitHub Copilot Chat (agent mode), Python 3.10+, and git. Optional:
the GitHub CLI (`gh`) for Issues sync.

1. Install the framework into your new (or existing) repo with your requirement document:

   ```
   python sdlc/tools/install.py C:\path\to\my-app --requirements C:\docs\requirements.md --name "My App" --git-init
   ```

   Only framework files are copied unless you request requirement copies or project
   initialization. Use `--dry-run` to preview. On first-time installation only, `--force`
   overwrites conflicting files. Existing installations use the [reviewed upgrade workflow](#upgrade-an-installed-framework).
   The installer leaves existing lifecycle records and product documents alone. It records
   applied framework changes in `.sdlc/installation-manifest.json`, using SHA-256 fingerprints
   rather than retaining file contents. New receipt entries also record the readable framework release
   from [`sdlc/VERSION`](sdlc/VERSION); older entries without it remain readable and their release
   is unknown. The release identifies the source bundle, not ownership of a destination file.
   When preparing a framework release, update `sdlc/VERSION` to match the release version.
   Commit the receipt with the installed changes. A dry run does not update it, and identical
   pre-existing files and skipped collisions are not claimed as framework additions.
   A receipt is evidence only for matching content;
   missing records and modified or ambiguous entries need explicit ownership review.

2. (Without the installer: copy the framework files and put your document in [requirements/](requirements/).)
3. Open the repo in VS Code. In Copilot Chat, run **`/sdlc-start`**, or pick the **SDLC** agent and say "start".
4. Start with discussion notes or a requirements document. Intake uses the
   [requirements review checklist](sdlc/templates/requirements-review.md) to record
   gaps in `docs/requirements/requirements-analysis.md` and logs clarification questions in
   `docs/requirements/open-questions.md`. Once blocking questions are answered, the AI uses
   the [SRS template](sdlc/templates/srs.md) and registers the requirements for G1 review.
   `req add` and `req update` accept optional `--rationale` and `--verification`
   (`test`, `inspection`, `analysis`, or `demonstration`). `validate` flags vague wording in
   active requirement titles and acceptance criteria without blocking the workflow.
   After G3 approval or when implementation starts, `validate` also warns if product Copilot
   instructions are missing or older than accepted architecture/ADR sources. UX-specific
   instruction checks run only when UX is enabled and approved.
5. When asked, review the artifacts and approve the gate **in your own terminal**:

   ```
   python sdlc/tools/sdlc.py gate approve G1 --by "Your Name"
   ```

   New requests bind approval to the reviewed UTF-8 files, ignoring line-ending differences.
   If a file changes or goes missing before approval, submit a fresh request and review it
   again. Previously approved gates without hashes remain valid and are flagged as legacy.
   G1 also preserves a copy of the reviewed documents and requirements register in
   `docs/requirements/baselines/`. Use `baseline list`, `baseline show BL-001`, or
   `baseline diff BL-001 BL-002` to inspect approved versions without editing them. JSON is the
   default; add `--format md` for added, removed, and field-by-field requirement changes plus
   unified text diffs of changed snapshot artifacts, or `--format business` for a stakeholder
   summary of additions, changes, deferrals, removals, linked CR rationale, and wording-only
   clarification addenda. Run `baseline edition BL-001` to generate
   `docs/requirements/approved/SRS-BL-001.md` from the integrity-verified snapshot; validation
   warns if an existing edition has drifted and does not regenerate it automatically.
   Run `req report` to generate `docs/requirements/requirements-history.md`, combining source
   documents, approved baselines and their change requests, historical imports, linked
   deployments, and the current requirements grouped by area. Use `req report --out <path>` to
   choose another project-relative output path. `cr list` and the baseline reports show any
   explicit requirement-neutral classification and its approved baseline association; `validate`
   checks that classification against the CR audit record and G1 snapshot.
   During iterative BA discussions, use `req round capture --label "Workshop 1"` to save an
   immutable, hash-verified requirements register and question/decision snapshot under
   `docs/requirements/discussions/`. Compare snapshots with
   `req round diff RD-001 RD-002`; the Markdown report groups added, changed, deferred and
   removed requirements, and includes linked question and decision changes with rationale.
   `validate` checks round manifest paths and artifact hashes without changing snapshots.
   The tracker requires G1 to be approved before adding tasks or milestones or moving tasks
   into progress, review, or done.

6. Repeat for design (G2), plan (G3), development and testing, review (G4), and deployment.
   After G2, draft product-specific Copilot instructions from the approved architecture,
   requirements and ADRs before requesting G3. Start from the
   [product instructions template](sdlc/templates/product-instructions.md); review every rule
   against its cited source. Add only commands that have been run successfully. If UX is enabled
   and approved, add separate frontend instructions scoped to the approved UI paths.

### Adopt an existing product repository

Adoption adds framework-managed files without moving, renaming, reformatting or deleting
product files. Start with a read-only preview:

```
python sdlc/tools/install.py C:\path\to\product --adopt --name "My Product" --docs-dir product-docs --requirements-dir specs --exclude-github-workflows --dry-run
```

Review the listed additions, merges and collisions. For first-time adoption, remove `--dry-run`
to apply the installation. For an existing installation, use the [reviewed upgrade workflow](#upgrade-an-installed-framework).
In adopt mode, the installer appends framework guidance to `AGENTS.md` and
`.github/copilot-instructions.md`. Review later edits to the marked sections in the upgrade
preview; product guidance outside valid markers is preserved. `--docs-dir` and `--requirements-dir`
set repository-relative roots that
must remain inside the repository. `--exclude-github-workflows` leaves GitHub Actions workflow
files untouched, and the installer reports whether a GitHub remote was detected or could not be
determined. GitHub Project sync remains optional.

When you apply the install command with `--name`, the installer also initializes the tracker in
brownfield mode using the configured roots. If you apply without `--name`, initialize it separately
from the product repository root:

```
python sdlc/tools/sdlc.py init --name "My Product" --adopt --docs-dir product-docs --requirements-dir specs
python sdlc/tools/sdlc.py status
```

Run `status` after either path. The tracker records `brownfield` mode. Before initial G1 approval,
`status` routes you to the
[adoption workflow](sdlc/workflows/adopt.md); existing projects without an explicit mode remain
greenfield. That workflow guides you to:

1. Draft `<configured docs root>/architecture/current-state.md` from the
   [current-state template](sdlc/templates/current-state.md), citing repository evidence and
   recording unknowns as open questions. Discovery is read-only; candidate build, test and lint
   commands stay proposed until explicitly authorized and run.
2. Present the report for owner review. Only after it is accepted, draft product-specific
   instructions from the accepted evidence and present them for review. Register only capabilities
   the owner confirms; an initially empty requirements register is valid.
3. Commit the reviewed adoption artifacts so the worktree is clean, then request G1 through the
   normal workflow. The tracker records the existing-code commit SHA in the G1 baseline. G1
   approval remains a human decision; adoption does not add a gate.

The normal G1–G4 and deployment-approval process then applies to future work. The no-production-code
before G3 rule applies to changes made after adoption, not to source code at the recorded baseline.
For a synthetic end-to-end example, follow the
[brownfield adoption walkthrough](sdlc/samples/brownfield/WALKTHROUGH.md) in a temporary directory
outside the framework repository and any existing product repo.

### Upgrade an installed framework

Run the installer from a trusted checkout or archive of the **new** framework, not the
product repository's installed copy. Start from a clean product worktree or back up local changes.

1. Preview the upgrade. Omit first-time setup options such as `--name`, `--git-init` and
   `--requirements`. The upgrade reuses the configured requirements directory. If you previously
   excluded GitHub workflows, repeat `--exclude-github-workflows` in both preview and apply.

   ```powershell
   python sdlc/tools/install.py C:\path\to\product --adopt --dry-run
   ```

   Add `--upgrade` if a legacy installation isn't detected automatically. The preview writes
   nothing and shows the source release, release notes when available, file actions, conflicts and
   the plan hash. A missing or mixed receipt release is reported as unknown; a release label
   does not establish file ownership.

2. Leave locally changed or unowned files untouched, merge them manually, or explicitly select
   replaceable conflicts. For each selected path, repeat `--replace` with the exact path printed
   by the preview. Rerun the preview with those selections before applying. `--force` does
   not work on upgrades.

3. Optionally add `--prune-obsolete` to preview removals. A whole file is eligible only if it
   was installer-created and still matches its receipt. For an intact, matching managed
   instruction section, pruning preserves surrounding product text. Modified or ambiguous
   content is retained.

4. Repeat the reviewed options, replacing `--dry-run` with `--apply-plan` and the displayed
   SHA-256 hash. For example, with no explicit replacement or prune options:

   ```powershell
   python sdlc/tools/install.py C:\path\to\product --adopt --apply-plan REVIEWED_SHA256
   ```

   A stale plan is refused. File writes and receipt updates are atomic individually, not as a
   group. If application stops, review the recorded, unrecorded, and unapplied paths before
   generating a fresh plan. There is no automatic rollback.

5. Review the separate offline validation result. The trusted source validator reads the
   target's tracker state without running target scripts or configured verification commands.
   A validation failure returns nonzero but does not roll back file changes. An uninitialized
   legacy target may fail validation because it has no tracker state; the upgrade does not
   initialize or migrate it. Inspect the product diff and record the upgraded files and
   receipt together.

### Product instruction examples

These are format examples, not framework defaults. Include a rule only when its approved source
supports it. For instance, if the approved architecture defines an application-service layer:

```markdown
- Keep HTTP handlers focused on transport; delegate business operations to the application
  service layer. (docs/design/architecture.md, "<approved section>")
```

Replace the example citation with a link to the exact approved section or ADR. Record unsupported
choices as open questions rather than adopting the example rule.

When UX is enabled and approved, use a separate file and replace the example glob with the actual
UI paths in the approved UX specification:

```markdown
---
applyTo: "src/<approved-ui-path>/**/*.tsx"
---
```

`validate` reports missing or stale product instructions as warnings, not errors. For example,
an outdated file is reported with the newer architecture or accepted ADR named as its freshness
source. Frontend checks apply only while UX is enabled and approved.

Run `python sdlc/tools/sdlc.py status` at any time to see where you are and what comes next.

For a targeted workflow walkthrough, create an isolated synthetic project without building a
temporary product:

```
python sdlc/tools/sdlc.py sample create --dir C:\path\to\empty-sample --phase design
```

Supported phases are `intake`, `design`, `plan`, `implement`, `test`, and `review`. The command
accepts a new directory or an empty existing directory, and refuses destinations inside an
existing SDLC project or the framework repository. Its fixture gate decisions are synthetic,
not human approvals. In the generated project, `status` and `validate` label those decisions
explicitly and validation checks their synthetic audit records.

### Risk-based verification for framework changes

Use the highest verification tier triggered by a change: T1 automated checks when assistant
instructions are unchanged, T2 targeted walkthroughs when they change, and T3 full walkthroughs
when a phase or gate is added, removed, or reordered; approval semantics change; or the owner
elects one. Record the tier, rationale, and evidence in the change request and test/review
artifacts. Do not select a lower tier than required unless the owner explicitly records risk
acceptance. See the
[verification-tier policy](sdlc/core/verification-tiers.md).

## Workflows (Copilot slash commands)

<!-- sdlc-framework:command-table (sdlc/tools/test_docs.py checks every .github/prompts file has a row) -->
| Command | Use it to |
|---|---|
| `/sdlc-start` | Resume, see status, or choose what to do |
| `/sdlc-intake` | Analyse requirements, clarify them, and baseline them (G1) |
| `/sdlc-design` | Design the architecture and record ADRs (G2) |
| `/sdlc-ux` | Run the optional requirement-driven UX design and prototype workflow |
| `/sdlc-plan` | Create the task backlog, milestones, risks and traceability (G3) |
| `/sdlc-implement` | Develop the next task with tests and evidence |
| `/sdlc-test` | Write the test plan, close gaps, run tests and write the report |
| `/sdlc-review` | Review code or design, or assess release readiness (G4) |
| `/sdlc-deploy` | Plan a deployment, get it approved, run it and record the outcome |
| `/sdlc-change` | Handle a change request with impact analysis and re-baselining |
| `/sdlc-fix` | Report, reproduce, fix and regression-test a defect |
| `/sdlc-status` | Write status reports, update the backlog, review risks |
| `/sdlc-docs` | Draft business documents, user and developer guides, an operations guide, or a client handover index |
| `/sdlc-handover` | Review, export, and verify a local product snapshot without transferring Git history |
| `/sdlc-security` | Review the security profile and, only if you opt in, run security scans |

Phases, gates and artifacts are described in [sdlc/core/lifecycle.md](sdlc/core/lifecycle.md).
What changed in each version is recorded in [CHANGELOG.md](CHANGELOG.md).

## Optional security scanning

Security scanning is **off by default** and **advisory** when enabled. It covers static
analysis (Semgrep), dependency and container scanning with an SBOM (Trivy), secret detection
(Gitleaks), and passive DAST (ZAP baseline) against an explicitly authorized non-production
target only. Results are normalized SARIF and Markdown reports with CycloneDX SBOMs.

1. Enable it in [security/security-profile.yml](security/security-profile.yml) (`security.enabled: true`).
2. Validate the profile: `python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml --preflight`
3. Run `/sdlc-security`, or scan explicitly with `--opt-in` locally or through the manually
   dispatched [Optional security scan](.github/workflows/security-scan.yml) workflow.

Enforcement mode, risk acceptance and DAST rules are in [security/README.md](security/README.md)
and [ADR-002](docs/adr/ADR-002-opt-in-advisory-security-policy.md). A clean scan is limited
evidence, not a security certification.

## Client handover

Use `/sdlc-handover` for [guided review and the client checklist](sdlc/workflows/handover.md),
or run the CLI directly.

From the product repository, preview a handover from committed `HEAD` without modifying
the source or writing an export. Choose a new plan file and a new destination outside the
repository, both under existing directories.

```powershell
python sdlc/tools/sdlc.py handover plan --out C:\Delivery\preview.json --destination C:\Delivery\Product --include "src/*" --include "README.md"
```

Repeat `--include` and `--exclude` to classify paths. Quote glob patterns and use forward
slashes within Git paths. Files without matching ownership evidence require a choice;
framework-owned files and private tracker state are not included automatically. Selected
symlinks, submodules, and Git LFS pointers require explicit exclusion or offline
resolution in a new commit. A preview with unresolved entries is saved but exits
nonzero; review the reported paths and generate a new plan.

After reviewing the saved plan, run `python sdlc/tools/sdlc.py handover export --plan
C:\Delivery\preview.json` in an interactive terminal and type the displayed plan confirmation.
Changed or edited plans are refused, and an existing destination is never replaced.
Export uses a verified staging directory and does not include Git history or tracker state.

Known references to excluded framework files in build or CI inputs block export. For an
uncertain finding, inspect the cited file and regenerate the plan with
`--review-reference <finding-id>` only after reviewing it. Static inspection cannot
guarantee that indirect dependencies were found.

Run `python sdlc/tools/sdlc.py handover verify --plan C:\Delivery\preview.json --report
C:\Delivery\report.json` to check the delivered inventory and hashes. Keep the report
outside the client copy and review confidentiality, reuse rights, and external services
before sharing. The verifier does not run build or test commands.

## Tracker CLI

```
python sdlc/tools/sdlc.py init --name "My Project"          # once (the AI does this in /sdlc-start)
python sdlc/tools/sdlc.py sample create --dir PATH --phase design  # isolated walkthrough fixture
python sdlc/tools/sdlc.py status                            # mode, phase, GitHub Project, gates, counts, next step
python sdlc/tools/sdlc.py autonomy status                   # profile, owner and scoped grant dispositions
python sdlc/tools/sdlc.py docs status                       # documentation setting and missing task outcomes
python sdlc/tools/sdlc.py req add|update|list ...           # requirements register
python sdlc/tools/sdlc.py req history REQ-001              # field-level revisions
python sdlc/tools/sdlc.py req round capture --label LABEL   # immutable BA discussion snapshot
python sdlc/tools/sdlc.py req round diff RD-001 RD-002      # readable discussion-round comparison
python sdlc/tools/sdlc.py milestone add|list ...            # delivery milestones and status counts
python sdlc/tools/sdlc.py task add|update|list ...          # backlog; "done" requires --evidence
python sdlc/tools/sdlc.py task impact T-001 --cr CR-001 --decision unrelated --by NAME --rationale "..."
python sdlc/tools/sdlc.py gate request|check G1..G4         # AI prepares, humans decide
python sdlc/tools/sdlc.py gate evidence G1..G4              # deterministic review packet; no gate decision
python sdlc/tools/sdlc.py gate approve|reject G1 --by NAME  # HUMAN ONLY (interactive)
python sdlc/tools/sdlc.py cr list
python sdlc/tools/sdlc.py cr triage CR-001 --by NAME --priority high --urgency immediate
python sdlc/tools/sdlc.py cr defer CR-001 --by NAME --rationale "Awaiting stakeholder input"
python sdlc/tools/sdlc.py cr withdraw CR-001 --by NAME --rationale "No longer needed"
python sdlc/tools/sdlc.py cr impact CR-001
python sdlc/tools/sdlc.py cr timing CR-001 [--out docs/pm/cycle-time-CR-001.md]
python sdlc/tools/sdlc.py cr import CR-001 --requester NAME --decided-on YYYY-MM-DD --req REQ-001 [--commit SHA]
python sdlc/tools/sdlc.py cr approve CR-001 --by NAME       # HUMAN ONLY (interactive)
python sdlc/tools/sdlc.py cr classify CR-001 --classification requirement-neutral --by NAME --rationale "..."  # replace with an active approved CR ID; HUMAN ONLY
python sdlc/tools/sdlc.py risk-routing enable|disable|status [--by NAME]  # enable: HUMAN ONLY (interactive)
python sdlc/tools/sdlc.py cr risk CR-001 --propose minor --rationale "..."  # agent proposal; never routes
python sdlc/tools/sdlc.py cr risk CR-001 --class minor --by NAME --rationale "..." --gate-impact G2 affected  # HUMAN ONLY; also `bug risk T-xxx`
python sdlc/tools/sdlc.py change-review request CR-001 --artifact G2 docs/design/x.md --summary "..."
python sdlc/tools/sdlc.py change-review approve|reject RV-001 --by NAME  # HUMAN ONLY (interactive)
python sdlc/tools/sdlc.py github-approvals enable --repo OWNER/REPO [--environment TRACKER_ENV=GITHUB_ENV] --by NAME  # HUMAN ONLY; also disable|status
python sdlc/tools/sdlc.py approvers map --name NAME --login GITHUB_LOGIN --by NAME  # HUMAN ONLY; also unmap
python sdlc/tools/sdlc.py gate approve G2 --by NAME --github-pr 42  # while GitHub approval evidence is on; also cr/change-review approve
python sdlc/tools/sdlc.py clarification add --cr CR-001 --req REQ-001 --baseline BL-001 --original-context "..." --clarification "..." --rationale "..." --by NAME
python sdlc/tools/sdlc.py clarification list
python sdlc/tools/sdlc.py deploy request|approve|check|record|list  # approve takes --github-run RUN_ID while GitHub approval evidence is on
python sdlc/tools/sdlc.py deploy supersede D-001 --replacement D-002 --by NAME --reason "..."  # HUMAN ONLY
python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md
python sdlc/tools/sdlc.py task show T-001                   # also `cr show CR-001` and `req show REQ-001`: one record as JSON
python sdlc/tools/sdlc.py speckit import --from specs/001-feature [--apply --by NAME [--cr CR-001]]  # preview; --apply is HUMAN ONLY (typed)
python sdlc/tools/sdlc.py speckit export --baseline BL-001 --out exports/bl-001   # new folder only; no tracker changes
python sdlc/tools/sdlc.py validate                          # checks state and warns about unsynced items when GitHub sync is in use
python sdlc/tools/sdlc.py issues import --repo OWNER/REPO --number N [--apply --type TYPE --req REQ-001]
python sdlc/tools/sdlc.py issues sync [--dry-run] [--repo OWNER/REPO]   # mirror tracker work to GitHub Issues
python sdlc/tools/sdlc.py issues pending list                         # inspect pending sync actions
python sdlc/tools/sdlc.py issues pending verify                       # read-only verify pending actions
python sdlc/tools/sdlc.py state reconcile [--apply]         # preview/apply a safe tracker merge during git merge
```

### Optional QA toolkit (unreleased)

Automatic QA integration is off by default. You can inspect the setting or record a skipped
QA step in any phase without enabling it:

```bash
python sdlc/tools/sdlc.py qa status
python sdlc/tools/sdlc.py qa skip "testability review" --by "Tester name" --reason "Run after the workshop"
```

The skip is audited, does not count as a pass, and does not prevent running the step later.
A project owner can use `qa enable --by "Owner name"` or `qa disable --by "Owner name"` in
an interactive terminal. Neither command changes lifecycle approvals.
Use `qa defect add|update|list` to track defects without replacing existing bug tasks.
Use `qa defect verify` for build-specific retest results from a different declared actor.
Enabled QA can project defect details onto linked bug-task issues; use `issues sync --skip-qa`
to omit that projection for one run. Use `qa review --req REQ-001` for a read-only testability
review and add `--register --by "Name"` to record stable criterion IDs.
Use `qa case add|list` and `qa coverage` to design and inspect criterion coverage. See the
[user guide](docs/business/user-guide.md#23-use-the-optional-qa-toolkit-unreleased) for these
commands, `qa plan` for verification targets and data declarations, `qa run` for scoped test
run records, `qa regression plan|list` for advisory regression planning, `qa uat` or
`qa explore` for optional manual testing sessions, and `qa metrics` for scoped QA measures.
Use `qa quarantine` and `qa readiness` on demand. Only explicitly selected strict checks can
refuse a G4 or deployment request; none are selected by default.
The [testing workflow](sdlc/workflows/test.md#optional-qa-toolkit) and report templates show
where to record optional QA evidence without changing the normal lifecycle.

### Optional product intelligence (unreleased)

APICM is disabled by default. Run `python sdlc/tools/sdlc.py apicm status` to check
the current repository. The product owner can enable it in an interactive terminal:

```bash
python sdlc/tools/sdlc.py apicm enable --by "Owner name"
```

When enabled, `apicm discover` inventories repository-relative paths and extracts structural
signals from bounded Python AST and dependency-manifest reads; it never executes repository code
or returns source values. After accepted records are indexed, `apicm context --task "..."` returns
ranked record claims and evidence citations within an approximate context budget. Matching is
local lexical search, not semantic retrieval. If the index is missing or has no current match,
the command explicitly falls back to path-only references. On rebuild, citations without a
fingerprint must match their cited local Git content to be returned as current. Discovery skips
`.git`, `.sdlc`, `.venv`, `__pycache__`, `node_modules`, sensitive-looking paths, and any paths
explicitly excluded at opt-in. For example:

```bash
python sdlc/tools/sdlc.py apicm discover
python sdlc/tools/sdlc.py apicm enable --by "Owner name" --exclude private --exclude docs/drafts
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
python sdlc/tools/sdlc.py apicm proposal review-batch --by "Owner name"
```

`apicm refresh` also compares a worktree-local fingerprint inventory of eligible source and test
paths, plus active requirement fingerprints, with the previous refresh. It reports first-seen,
added, or changed paths and requirements that lack accepted citations or requirement links. The
first refresh lists all currently eligible uncited paths and unlinked active requirements.
Inventory data contains only repository-relative paths and fingerprints, never source text.

Refresh clears obsolete invalidations when cited evidence recovers. When changed evidence still
has a resolvable citation anchor, it can also create a `citation-refresh` proposal that preserves
the claim and shows updated citation metadata. Refresh never copies source excerpts or edits
accepted records; citation changes remain proposals until reviewed by the configured owner or
delegate. Citation-refresh proposals cannot be accepted through the individual `proposal accept`
command. Use `proposal review-batch` to preview citation-refresh proposals together; repeat
`--exclude AP-...` to omit items. The batch requires one typed confirmation,
`ACCEPT APICM CITATION BATCH <batch_id>`. The confirmation binds the selected proposal and citation
identity and metadata, and application rechecks each accepted-record and evidence fingerprint.
Stale and excluded items remain unchanged for later review. The same reviewer can rerun a batch
after an interrupted write to finish proposal finalization.
Use `proposal list --status pending` for pending proposals with a count-by-kind summary. A
configured owner or delegate can defer a pending proposal with `proposal defer <id> --by <name>
--reason <rationale>` after typing `DEFER APICM PROPOSAL <id>`. Deferral records the reviewer,
time, and rationale in the disposable cache; it does not edit accepted records.
An owner or delegate can create a pending new-record proposal from a repository-relative JSON
draft with `proposal create --record <path> --by <name>`, or propose a correction to a pending
invalidation or citation-refresh proposal with `proposal repair <proposal-id> --record <path> --by <name>`;
use this to retarget citations to code that moved. A later refresh keeps the repair pending. Drafts contain
no accepted-review metadata and are validated against current local citations; proposal files
store record metadata and fingerprints, not source excerpts. Repair preserves the accepted
record's ID and path. Only typed-confirmed owner/delegate acceptance writes the accepted record
and refreshes the index; repair acceptance also supersedes its invalidation. Rejections and drafts
leave accepted records unchanged. If acceptance is interrupted after the record write, the same
reviewer can rerun it to finish proposal finalization.

Accepted product knowledge uses format version 1 as defined in
[`record.schema.json`](docs/product-knowledge/record.schema.json). Records require evidence
citations and independent certainty, freshness, verification, and accepted-review metadata.
Validate existing records locally with:

```bash
python sdlc/tools/sdlc.py apicm validate
```

Validation checks record structure, citation paths, provenance, and relationship targets. It
does not create or accept records. `apicm refresh` incrementally indexes accepted records in an
ignored, per-worktree SQLite cache under `.sdlc/cache/apicm/`; it indexes record text and metadata,
not source contents. Cited source files are fingerprinted locally to invalidate stale records.
New citations may add an `anchor` with kind `symbol` and a Python qualified locator, or kind
`section` and a Markdown heading path such as `Billing > Refunds`. Anchored fingerprints cover
only the resolved definition or section, so line movement and unrelated edits in the same file do
not invalidate them. Missing or ambiguous explicit anchors remain invalid and report source-free
anchor/range diagnostics. Existing citations without anchor metadata, including legacy
`symbol`/`line` citations, keep whole-file fingerprint behavior; index version 4 rebuilds older
caches.
`apicm report` refreshes the local index and lists each accepted record's freshness and reason,
pending proposal counts by kind, and active requirements without accepted knowledge. Active
requirements are baselined, agreed, and not deferred. The report is informational, creates no
proposals, and exits zero when it completes. An invalid accepted record still counts toward
knowledge coverage; its freshness is reported separately.
When APICM is enabled, moving a code task to review refreshes this report and prints an
informational summary. `status` and G4 evidence include the same summary. A report failure is
shown as unavailable but never blocks task review or lifecycle progression; disabled APICM adds no
output.
SQLite FTS5 is used when available, with deterministic standard-library search as a fallback.
Use `--force-fallback` with `apicm refresh` to select the fallback explicitly. The context budget
uses a deterministic UTF-8-size estimate, not a model tokenizer; the response labels this estimate
and reports omitted context and stale-evidence warnings.
`apicm context` retries a transient SQLite lock once before reporting an explicit path-only
fallback if the index remains unavailable.
`apicm impact --task T-123` refreshes evidence, finds current records matching the tracker task
title, and follows recorded relationships in either direction to show direct and indirect
candidates with cited paths. It reports unresolved edges and explicitly warns that candidates
are not a complete blast-radius analysis; no matching seed is an insufficient result, not a
zero-impact conclusion. Refresh also creates ignored, worktree-local proposals when evidence for a
current record becomes invalid. Only the configured owner or a delegate can accept or reject a
proposal, with a typed interactive confirmation; rejection requires a reason. Accepting marks the
record stale and records who reviewed it, but does not rewrite its claim or citations. Stale records
are excluded from context retrieval until separately revised and accepted.

### Maintain product documentation

Use `/sdlc-docs` to draft the deliverables the owner selects. Start the user guide when user
journeys are agreed, and outline developer and operations guidance during design. Update
affected documents alongside implementation and fixes; review them before release and assemble
the handover index for the delivered revision.

| Deliverable | Default location |
|---|---|
| User guide | `docs/business/user-guide.md` |
| Technical and developer guide | `docs/technical/developer-guide.md` |
| Infrastructure and operations guide | `docs/operations/operations-guide.md` |
| Client handover index | `docs/business/client-handover.md` |

Use approved sources and owner-supplied operational information, mark missing facts
`[Input needed]`, and never include secret values. A human reviewer must confirm the content
is accurate, complete, and safe to share.

Documentation enforcement is off by default. `docs status` lists non-cancelled feature, change,
and bug tasks missing a documentation outcome, including completed tasks. A project owner can
run `docs enable --by NAME` once every listed task has an outcome. To turn the setting off
without deleting any outcomes, use `docs disable --by NAME --reason "..."`. Both commands
require interactive confirmation.

Use `task update T-001 --docs-updated docs/business/user-guide.md` (repeat the option for
multiple files), or use `--docs-not-needed "Reason"` instead. Updated paths must identify
existing files in the project's documentation folder, or the root README or CHANGELOG.
Owners can record outcomes without changing task status, including when backfilling completed
tasks. When enabled, missing outcomes block code-task review and completion, `validate`, and
the release-readiness request. A recorded outcome is not a review of the document's accuracy.

### Change requests

New change requests start as `submitted`. A BA must record triage owner, priority and urgency
before a request can be approved or rejected. Deferred requests can return to triage with an
updated decision; withdrawn requests are terminal. Legacy `proposed` requests remain readable
and retain their existing human decision path.

Link task work directly to a change request with `task add --cr CR-001` or
`task update T-001 --cr CR-001`. During a pending G1 re-baseline, the previous approved baseline
remains effective for existing work. Tasks linked to the change request or affected requirements
remain paused; other existing tasks require a recorded owner impact assessment before they can
resume. Confirm unrelated work explicitly with `task impact`; new task planning and requirement
edits remain gated until the new G1 is approved.

`issues import` fetches one explicitly selected GitHub issue and previews a local task mapping
without changing tracker or GitHub state. Review candidate requirement links, then apply with an
explicit `--type` and any owner-selected `--req` links. Feature and change imports require a
requirement link. Imported records keep `owner/repo#number` in `source_issue`, separate from the
managed `issue` mapping. Repeated imports return the existing local task. Import never writes to
GitHub; a later `issues sync --dry-run` previews any adoption or update, and live sync remains a
separate explicitly confirmed action.

During a Git merge, `state reconcile` previews a three-way merge of tracker records, including
requirement questions and decisions, and append-only audit events. It retains the shared history
prefix once and preserves every appended event occurrence, including identical records, while
keeping each branch's append order and ordering tails by timestamp (local before incoming on ties).
It retains independent records and disjoint field edits, but stops on ID collisions, conflicting
edits, approval-scope conflicts, unsupported state, or invalid references. Preview does not modify
the tracker or Git index. Use `--apply` only after reviewing a conflict-free plan; the command
validates all merged state before writing and does not stage or commit the result. Review and stage
the resulting `.sdlc/` files with Git, then run `validate`. The command has no GitHub or other
network writes.

After the first G1 approval, requirement additions, edits, and removals require `--cr CR-xxx`
for a human-approved change covering that requirement. Use `req update --replace-acceptance`
to replace criteria rather than appending to them.
Linked work pauses until G1 baselines the approved CR. A G1 snapshot preserves both registers
and the reviewed documents for included changes.
For incremental brownfield changes, include the revised SRS explicitly in the next G1
request (`--artifact docs/requirements/srs.md`, or the path under the configured docs
root). Only G1 approval can move an edited active requirement back to `baselined`.

For an approved change, extend the read-only `cr impact` report with an artifact and
risk assessment, for example:

```text
python sdlc/tools/sdlc.py cr impact CR-001 --gate-impact G1 unchanged --gate-impact G2 unchanged --gate-impact G3 affected --rationale "No requirement or design impact; delivery plan changes."
```

Use `unchanged`, `affected`, or `unknown` for G1–G3. Omitted impacts are unknown.
The report checks reviewed evidence before recommending reuse and lists gates to
request in order. It does not change approvals or replace human G4 or deployment review.
The [change workflow](sdlc/workflows/change.md) and [fix workflow](sdlc/workflows/fix.md)
explain when to reassess gates and how to handle unknown impact.

Risk-tiered routing is opt-in. After the owner runs `risk-routing enable`, a named human may
assign a CR or bug task Minor, Standard or Major ([criteria](sdlc/core/risk-classes.md)). Minor
and Standard changes can take their affected G1–G3 gates through one combined, hash-bound
`change-review`; Major, unassigned, uncertain or stale changes use sequential gates. Each class
sets a verification-tier floor, and `status`, `trace`, `validate` and gate evidence packets show
the class and any review that approved a gate. G4 and deployment approval are unchanged.

GitHub-native approval evidence is also opt-in. After a named human runs
`github-approvals enable --repo OWNER/REPO` and maps each approver with
`approvers map --name NAME --login LOGIN` (both with typed confirmation), `gate approve`,
`cr approve` and `change-review approve` need `--github-pr N`, and `deploy approve` needs
`--github-run RUN_ID`. Before the typed confirmation, the CLI checks through read-only `gh api`
calls that the approver's latest non-dismissed review on the PR is APPROVED, that the login is an
individual CODEOWNER of every reviewed artifact at the reviewed commit, and that each artifact's
digest there matches the request. For deployments it checks that the approver approved the
mapped GitHub environment for a run of the deployment's recorded candidate revision. Any failure
refuses; there is no tracker-only fallback while the mode is on. Only the login, review or run ID
and URL, commit SHA, method and time are stored. The framework never writes reviews, CODEOWNERS,
branch protection or environment settings. CODEOWNERS must cover tracker artifacts such as
`.sdlc/requirements.json` that G1 reviews, and a comment by the approver after approving makes
the latest review non-approving.

`cr impact` also reports evidence-linked candidate source files and regression tests.
Use repeatable `--path` options to include known repository-relative source or test files:

```text
python sdlc/tools/sdlc.py cr impact CR-001 --path src/auth.py --path tests/test_auth.py
```

Candidate evidence includes the matched requirement reference and repository line, or the
explicit path supplied. The report lists missing evidence and unresolved scope; candidates
are not owner-confirmed impact and do not claim a complete blast radius. The analysis is
read-only and never executes discovered product commands.

Use `evidence add` and `evidence list` to record provider-neutral CI/CD references in
`.sdlc/external-evidence.json`. Adding a record stores metadata only; it does not fetch a run,
log, or artifact:

```text
python sdlc/tools/sdlc.py evidence add --kind test --source "GitHub Actions" --url https://github.com/owner/repo/actions/runs/123 --source-revision abc1234 --provenance-status unverified --recorded-by NAME --cr CR-015 --task T-118
python sdlc/tools/sdlc.py evidence list
```

Each record preserves the source revision, optional run ID and source-reported result, provenance
status, recorder, timestamp, and related CR/task/deployment IDs. Use HTTPS links without
credentials. `observed` means a person recorded what the source reports; it is not framework-
verified evidence and does not replace local verification.

Generate a cycle-time report with `cr timing CR-001`. It uses recorded tracker, verification,
sync, deployment, and local CI-provenance metadata only. The default output is
`docs/pm/cycle-time-CR-001.md`; `--out` accepts another project-relative path. Missing timestamps
and overlapping intervals are shown explicitly. Sync and hosted CI durations remain unavailable
unless their start/end durations were recorded; the report never fetches logs, invents durations,
or adds overlapping intervals together.

Use `verify add`, `verify list`, and `verify remove` to manage named build, test,
and lint commands. Each `--argv PLATFORM JSON` specifies a platform-specific JSON
array, with one element per argument. Configuration does not run commands. Use
`--cwd` for an existing repository-relative directory, `--timeout` for 1–3600 seconds
(default 600), and `--env` for variable names only. Undeclared effects are `unknown`;
use `--effect` to declare known effects or `--no-effects` to declare none.
Run `verify add --help` for the CLI syntax.
To run a configured command, use `verify run NAME` in an interactive terminal.
Review the displayed arguments, repository, working directory and effects before
confirming. A separate invocation asks again unless the owner created a matching
one-session verification grant. Reusable grants require Windows Sandbox and can be
prepared with `verify fingerprint NAME`; create them with
`autonomy grant-verify --command-fingerprint ... --input-fingerprint ... --session ID
--expires-at UTC --by NAME`, then run `verify run NAME --grant AG-ID --session ID`.
The command and trusted-input fingerprints, repository worktree, session ID, policy,
and expiry must all match. Windows Sandbox disables networking, clipboard and printer
redirection, mounts the staged repository read-only, and exposes only temporary scratch
and control folders for writes. Commands with declared or unknown effects, configured
host environment variables, unavailable isolation, or changed inputs require ordinary
per-run authorization; this does not relax scope approval for side effects.
The staged inputs omit `.git`, `.sdlc/cache`, autonomy state, and volatile verification
history; commands that depend on those inputs should use per-run authorization.
`verify run NAME` is a focused implementation check by default. After the candidate is
complete, use `verify run NAME --stage release` for release regression evidence. Release
runs require a Git commit and bind its revision, the command fingerprint, and relevant
repository inputs (including uncommitted changes); changed bindings make the result stale
and require a rerun. Focused results remain distinct and do not substitute for release
regression evidence.
The runner does not use a shell;
on Windows select an `.exe` or `.com`, not a batch file. For per-run execution it passes
`PATH`, `SYSTEMROOT` when present, and only explicitly listed extra environment variables.
The result records the command fingerprint, result, stage, candidate binding, platform,
directory, duration and exit code; subprocess output is discarded. A failure or timeout
does not count as a pass.
Before a gate request, use `gate evidence GATE` to create a deterministic, read-only Markdown
packet under `docs/review/gate-evidence/`. It includes the current tracker, artifact hashes,
traceability, local validation, verification freshness, open questions, and pending Project sync
status. The command prints the packet hash; attach the generated file with `gate request GATE
--artifact <path>`. Generation does not run checks or request or approve a gate.
For changes and fixes, map existing suites to the requirement and task IDs they
verify in the [test plan template](sdlc/templates/test-plan.md), without moving
product test files. Report partial coverage, skipped, unsupported and unrun cases
separately in the [test report template](sdlc/templates/test-report.md).

### Plan and authorize a task batch

After G3 approval, select the exact task IDs from the approved delivery plan. Repeat `--task`
for each task and `--scope TASK=PATH` for each exact repository-relative file each task may
change. The preview binds the paths, selected tasks, and dependency order without starting work:

```powershell
python sdlc/tools/sdlc.py task batch plan --task T-042 --task T-043 --scope T-042=src/model.py --scope T-043=tests/test_model.py
python sdlc/tools/sdlc.py task batch authorize B-001 --by "Owner Name"
python sdlc/tools/sdlc.py task batch run B-001
python sdlc/tools/sdlc.py task batch status B-001
```

Use the batch ID returned by the first command. The owner runs `authorize` in an interactive
terminal and types the displayed confirmation. The authorization is for that plan only; it does
not complete tasks or replace their evidence, documentation, or human review. `run` starts at
most one next task, then waits for that task's ordinary implementation, verification, and review
workflow before advancing. During a batch, link named verification runs with `verify run NAME
--task T-042`; failed, timed-out, or otherwise unsuccessful results stop the batch. Worktree
changes outside completed-task and active-task path scopes also stop it. A stopped batch cannot
be replayed; review its status and create a fresh plan and authorization for remaining work. When
GitHub sync is configured, batch completion or stop emits one fresh, complete, read-only
`issues sync --dry-run --checkpoint batch` preview. Applying it remains a separate per-run action;
record declined or unapplied actions with `issues pending record`. This batch preview does not
replace the separate previews before G4 or deployment requests.

### Autonomous task completion

Autonomous is opt-in and does not approve lifecycle gates. To allow review bypass for a
specific low-risk task, include `docs/plan/autonomy-eligibility.json` in the G3 artifact request.
Start from the safe empty [template](sdlc/templates/autonomy-eligibility.json) and list only
explicit `doc`, `test`, or `chore` tasks, complete requirement links, exact repository-relative
paths (no wildcards), and named required checks configured with no declared effects. Security,
authentication, dependencies, schemas, interfaces/APIs, UI, infrastructure, network, credentials,
production, change-request-linked and cross-component scopes are not eligible. The tracker rejects
prohibited paths and task types.

G3 binds the eligibility artifact to task and requirement scope and verification-command
configuration. Any change makes the binding stale and requires owner reapproval. `--autonomous`
completion also requires a clean product worktree at task start, exact path containment, complete
task evidence and documentation outcome, and passing recorded results for each required check
after task start. The option checks evidence; it does not run commands. Legacy G3 approvals or
missing/stale evidence use the ordinary human-review path:

```json
{
  "version": 1,
  "tasks": [
    {
      "id": "T-042",
      "type": "doc",
      "requirements": ["REQ-042"],
      "allowed_paths": ["docs/business/user-guide.md"],
      "required_checks": ["unit-tests"]
    }
  ]
}
```

The required check must be registered with `verify add` and have no declared effects. Paths are
exact file paths, must stay in one parent directory (root-level common files may accompany them),
and cannot name dependency manifests or protected areas.

```powershell
python sdlc/tools/sdlc.py task update T-042 --status done --autonomous --evidence "unit-tests: 18 passed" --docs-updated docs/business/user-guide.md
```

Keep the human-review path for unclassified work, failures, skips, unsupported or unrun checks,
scope drift, or any uncertainty. G1–G4, change-request decisions, release review, and deployment
approval remain human-only.

Assisted is the default profile; only the named owner can select Balanced or Autonomous or issue
and revoke grants. GitHub grants are limited to 30 days and an exact repository/Project; verification
grants cover one work session in the isolated runner. If scope, identity, inputs or isolation do not
match, use the normal per-run authorization path.

If configuring VS Code auto-approval, use only these exact workspace-scoped local read-only
commands: `python sdlc/tools/sdlc.py status`, `python sdlc/tools/sdlc.py task list`,
`python sdlc/tools/sdlc.py trace`, `python sdlc/tools/sdlc.py validate`, and `git status`.
Do not allow shell chains, wildcards, product commands or networked GitHub previews.

Requirements may have an optional subject area, set with `req add --area "Security"` or
`req update REQ-001 --area "Security"`. Use `req list --area security` to filter by area
(case-insensitive); requirements without an area remain valid and can be grouped as General
in generated documents. Post-G1 area changes require an approved CR like other requirement edits.

### Requirement maturity and ownership

New requirements start as `proposed`. Assign owners and record each owner's position:

```
python sdlc/tools/sdlc.py req owner REQ-001 --add "Alice"
python sdlc/tools/sdlc.py req endorse REQ-001 --by "Alice" --decision endorsed
python sdlc/tools/sdlc.py req maturity REQ-001 --value agreed
```

Agreement requires at least one assigned owner and an endorsement from every current owner.
`changes-requested` returns the requirement to `in-discussion`. `req list` shows maturity, owners,
and any deferral target. A material requirement edit under an approved CR clears prior
endorsements and returns it to `in-discussion` until its owners endorse the revised content.
Defer and reactivate an item with:

```
python sdlc/tools/sdlc.py req maturity REQ-002 --value proposed --defer-reason "Outside this release" --target-release v2
python sdlc/tools/sdlc.py req maturity REQ-002 --value in-discussion --clear-deferral
```

Previously baselined requirements without owner fields remain effectively agreed and are not
rewritten on load. After G1, requirement metadata changes require an approved CR supplied with
`--cr CR-xxx`; owner endorsements do not replace human G1 approval.

### Requirement discussion questions and decisions

Record questions with a named owner, source, affected requirements, and an explicit blocking
classification. A recommended default is only a suggestion; it is not an accepted assumption.
Answers require a named responder, and reopening an answered question requires a rationale:

```
python sdlc/tools/sdlc.py discussion question add --text "Which account types are in scope?" --req REQ-001 --source "Stakeholder workshop" --owner "Alice" --blocking --default "Business accounts only"
python sdlc/tools/sdlc.py discussion question answer Q-001 --answer "Business and personal accounts" --by "Bob"
python sdlc/tools/sdlc.py discussion question reopen Q-001 --by "Alice" --rationale "A stakeholder challenged the answer"
python sdlc/tools/sdlc.py discussion question list
```

Decisions receive stable IDs and must link to at least one question or requirement. Their outcome,
rationale, decision maker, and update history are retained:

```
python sdlc/tools/sdlc.py discussion decision add --outcome "Support business accounts first" --rationale "The first release is limited to business customers" --by "Pat" --question Q-001 --req REQ-001
python sdlc/tools/sdlc.py discussion decision update D-001 --by "Pat" --rationale "Confirmed at the follow-up workshop"
python sdlc/tools/sdlc.py discussion decision list
```

Questions and decisions are stored in `.sdlc/requirement_discussions.json`; absent state is read
as empty without creating a file. `validate` checks IDs, requirement/question links, and the
append-only audit snapshots. Recording a decision does not edit an approved requirement or
bypass an approved CR and G1 re-baseline. Before G1, each non-removed requirement must be agreed
or explicitly deferred, and an open blocking question prevents the request. Open non-blocking
questions remain in the G1 evidence; changes to discussion records after a request require a new
G1 request.

### Behavior-preserving clarifications

A wording clarification still requires a human-approved CR. The reviewer must supply the original
wording/context, the clarification, a rationale, the approved baseline and the complete CR
requirement scope:

```
python sdlc/tools/sdlc.py clarification add --cr CR-001 --req REQ-001 --baseline BL-001 --original-context "Original wording and context" --clarification "Clarified wording" --rationale "Why intent, scope and acceptance behavior are unchanged" --by "Reviewer Name"
```

The command requires an interactive typed confirmation
(`CONFIRM NO BEHAVIOR CHANGE CR-001 REQ-001 BL-001`),
then writes an immutable `CL-<n>` addendum under `docs/requirements/clarifications/` and closes
the CR as `clarified`. The `.sdlc/clarifications.json` registry links the addendum to its CR,
baseline and requirements. `validate` checks the links, audit records, repository-contained
paths and document hash. The approved SRS, requirement register, baseline ID and baseline snapshot
remain unchanged. Any change to normative text, scope, priority, acceptance behavior, or unresolved
meaning must use the normal approved-CR and G1 re-baseline process.

### Change triage and post-baseline changes

New change requests start as `submitted`. The BA records priority, urgency, and scope through
triage before a named human decides whether to approve or reject:

```
python sdlc/tools/sdlc.py cr add --title "Update export rules" --requester "Name" --reason "Business need" --req REQ-001
python sdlc/tools/sdlc.py cr triage CR-001 --by "BA" --priority high --urgency normal
python sdlc/tools/sdlc.py cr approve CR-001 --by "Approver Name"  # HUMAN ONLY; interactive
```

Only an approved CR authorizes edits to baselined requirements. Use `req add` or `req update`
with `--cr CR-xxx`, then request G1 for normative changes. The last approved baseline remains
effective until G1 approval; affected or unresolved tasks stay paused. An owner may confirm an
unknown-impact task is unrelated with:

```
python sdlc/tools/sdlc.py task impact T-001 --cr CR-001 --decision unrelated --by "Owner Name" --rationale "Evidence that the task is unaffected"
```

A triaged request can be deferred or withdrawn with a recorded rationale; deferred requests may
return to triage, while withdrawn requests are terminal.

```
python sdlc/tools/sdlc.py cr defer CR-001 --by "BA" --rationale "Move to a later release"
python sdlc/tools/sdlc.py cr withdraw CR-002 --by "BA" --rationale "No longer needed"
```

After both approved baselines are available, use
`baseline diff BL-001 BL-002 --format business` for a deterministic stakeholder summary of
added, changed, deferred, and removed requirements, linked CR rationale and scope, and separate
wording-only clarification addenda. The report uses approved evidence and does not infer impacts
or estimates.

Each new deployment request records the latest approved G1 requirement baseline in the
deployment list and traceability matrix. Existing deployments without that link remain explicitly
unlinked; the framework does not infer a historical baseline.

Use `cr import` only for a pre-registry change request with a document under
`docs/requirements/changes/`. The command displays the supplied metadata and requires typed
confirmation. Imported entries are labelled historical, retain an external decision date and
document hash, and never authorize requirement edits or count toward a G1 baseline.

Add a milestone with `milestone add --id M6 --title "Tracker foundation" [--due YYYY-MM-DD]`,
then assign tasks with `task add ... --milestone M6` or
`task update T-001 --milestone M6`. `milestone list` shows task counts by status. Milestone
assignments are optional; `validate` reports tasks that reference an unknown milestone.

Commit `.sdlc/` and `docs/requirements/baselines/` with your project changes so the audit
log and reviewed copies remain available together. Older approvals are not retroactively
converted into snapshots; the next G1 approval creates the first one.

### Optional UX configuration

UX is off by default. After G1, a product owner can opt in for named UI surfaces:

```text
python sdlc/tools/sdlc.py ux enable --surfaces web,mobile --by <name>
python sdlc/tools/sdlc.py ux set-level --level lite --by <name>
python sdlc/tools/sdlc.py ux disable --by <name>
```

The default level is Standard; pass `--level lite` to enable Lite instead. These commands
require typed confirmation in an interactive terminal and are recorded in the audit history.
Run `status` to see the level and surfaces while UX is enabled.
Use [`/sdlc-ux`](sdlc/workflows/ux.md) to compare domain-specific design directions and
create a clickable, responsive prototype in static HTML/CSS.
The brief includes 16 optional practices with five defaults; the validation record captures
the owner's walkthrough, Anti-AI-Slop results and evidence for adopted practices.
Link planned UI work to the relevant prototype screens, implement using the approved tokens
and components, and compare the result to that reference during review.

#### Registering UX reference designs

The owner may supply an HTML template, URL snapshot, screenshot, or exported design-tool file
to inform the prototype. Put the asset under `docs/ux/references/<ref-id>/`, then register it
locally:

```text
python sdlc/tools/sdlc.py ux reference add --id REF-001 --type screenshot --source "owner-supplied" --fidelity strict --path docs/ux/references/REF-001/screen.png --license "owner permission" --req REQ-056 --screen home
python sdlc/tools/sdlc.py ux reference list
```

Supported `--type` values are `html`, `url`, `screenshot`, and `design-export`; `--license`,
`--req` and `--screen` may be repeated where applicable. The asset path must already exist
inside its reference folder. The command records local metadata only: it does not fetch URLs,
copy files, or execute imported content. Authorize each exact URL separately before saving a
raw HTML snapshot; URL source entries cannot contain credentials, query strings or fragments.
Capture only the authorized page's raw HTML, without redirects, crawling, subresources or script
execution; provide a screenshot when the rendered appearance matters. The UX brief's Reference
designs register records each reference's source, licence/permission, fidelity, linked screens or
requirements, capture date and asset path. Strict/adapt references need recorded licence or
permission information; the record does not itself establish reuse rights. A strict reference
allows one design direction instead of the usual Lite/Standard count, with the reason and
reference IDs recorded in the design ADR; adapt/inspiration references keep the usual count.
Map references into the approved design system. Tokens derived from references remain drafts
until the owner confirms them.

With UX enabled, request UX approval after G2 and before requesting G3. Include the UX
specification, design tokens, prototype entry page and UX validation record as `--artifact`
arguments. The human approval command is `gate approve UX --by <name>`.
Enabling UX after G3 does not revoke the existing G3 approval.

Run `python sdlc/tools/sdlc.py ux check` offline in the project, or add
`--root <prototype-project>` to check an isolated static fixture. Invalid tokens or failing
declared WCAG contrast pairs block a UX request; missing traceability and hard-coded visual
values are warnings. Reference checks enforce licence metadata and repository-contained assets,
warn on reference folders over 5 MB, reject network-loaded prototype resources, and report
uncovered UI requirements when scope is available from the tracker or UX brief. The checker
does not replace a manual review of the rendered prototype.

Use `task add --ui` or `task update <id> --ui` for UI work and `--no-ui` for non-UI work.
While UX is enabled, open code tasks need explicit classification and marked UI work cannot
start without UX approval for the current requirements baseline. When UX is off, these checks
do not apply.

### GitHub Issues sync

`issues sync --dry-run` previews reconciliation without writing to GitHub, including issues that
will be closed after creation when their tracker records are already complete or cancelled. A
normal sync creates or updates one issue per tracker milestone, active requirement, and task,
using stable SDLC markers to find existing issues and avoid duplicates. It saves the GitHub issue
number on each corresponding tracker record; older records without a saved number remain valid
and gain one on the next real sync. Dry runs never change tracker mappings. The issue bodies show
milestone/task status and requirement acceptance criteria. Tasks link under their first
requirement Feature or, when unlinked, their milestone Epic; Features link under the Epic of their earliest assigned
task. This single-parent hierarchy is for presentation: an Epic's delivery status uses every
tracker task assigned to its milestone, and an active Feature's status uses every task linked to
its requirement, including secondary links. No applicable tasks or cancelled-only tasks yields
`Todo`; all terminal tasks with at least one `done` task yields `Done`; otherwise precedence is
`Blocked`, `In progress`, `In review`, then `Todo`. The same result appears in the issue body and
Project Status and controls whether the parent issue is closed or reopened. Each issue receives
the `sdlc` label and one
`type:` label (`feature` and `change` tracker tasks map to `type:task`). Features and tasks linked
to active requirements receive a `priority:` label from the highest-priority linked requirement.
Tracker milestones are mirrored to GitHub Milestones, and Features/tasks are assigned to their
matching milestone. Existing issues are relabeled and reassigned in place. The tracker remains
authoritative.

To save a Project v2 target, run `python sdlc/tools/sdlc.py project set OWNER/NUMBER`;
the owner can be a personal account or a GitHub organization. `project show` displays it and
`project clear` removes it. `status` displays the saved target or `GitHub Project: not configured`.
When a target is configured or issue mappings already exist, `validate` warns about each milestone,
active requirement, and task without an issue number. These checks use only local state, do not
block gates, and do not call GitHub. `issues sync --project OWNER/NUMBER`
overrides the saved target. When a target is selected, sync checks the active `gh` account for
the `project` authorization scope and reports `gh auth refresh -s project` if it is missing.
For ordinary interactive writes, run `issues sync --dry-run` first to preview Project field
creation, missing select options, issue additions and field updates. Show the preview and obtain
explicit confirmation before running `issues sync` to apply writes.
Use `--checkpoint batch`, `--checkpoint G4`, or `--checkpoint deployment` to label the preview.
The dry run prints a preview fingerprint, records fingerprint, and one SHA-256 action ID per
planned action. If you decline or do not apply the preview, record that decision locally with
`issues pending record`, using those exact values and repeatable `--action-id` options; this
requires typed confirmation and does not write to GitHub. A failed apply automatically records
per-action outcomes and minimal, non-sensitive postcondition descriptors. `issues pending list`
shows unresolved and resolved outcomes. Run `issues pending verify` to compare supported pending
postconditions against current GitHub state without writing to GitHub; it resolves only exact,
verified matches. Action-ID overlap or a clean dry-run alone is not proof. Legacy actions without
enough detail, and any uncertain or unverifiable action, remain pending with a visible reason.
Pending records contain fingerprints, identifiers, and safe postcondition descriptors, not raw
issue content or credentials.
In Balanced or Autonomous, `issues sync --grant AG-001` can apply a fresh plan only when its
repository, Project, active GitHub identity/scopes, policy and operations match that grant.
The command runs and compares two read-only previews before writing. It permits granted issue
creation and updates only to approved issue or existing Project fields; close/reopen, link/unlink,
labels, milestones, Project membership changes outside a newly created issue, schema changes and
other operations stop before GitHub writes and require per-run review. Use
`issues sync --dry-run --grant AG-001` to check eligibility without applying. Sync-grant creation
captures the current GitHub identity/scope fingerprint; changing the account or scopes invalidates
the grant. Every application or review-required attempt is recorded without credentials.
When sync is in use, batch completion or stop emits one complete batch preview. The plan,
implement, change, fix, test, review and deploy workflows also require previews after tracker
changes. Before requesting G4 or running `deploy request`, run separate fresh previews using
`--checkpoint G4` and `--checkpoint deployment`; do not reuse the batch preview. If you decline
the write, record the sync as pending. Include any nonzero create, update, close, reopen or link
counts as outstanding work.
Sync adds each milestone, active requirement and task issue to the selected Project and
populates Status, Tracker Type, Priority, Milestone, Estimate and Requirement. Missing fields are
created; required single-select options are appended without removing existing options.
If the board has GitHub's built-in Milestone field, sync leaves it alone and uses a separate
`Tracker Milestone` text field for tracker IDs such as `M6`. If `Estimate` is numeric, sync
leaves it alone and uses `Tracker Estimate` for text values such as `3d`.
Incompatible or ambiguous fields stop the sync. Project edits never flow back into the tracker;
the board reflects tracker status and evidence, but is not a replacement for the tracker.

## CI and GitHub integration

- **Governance workflow.** [.github/workflows/sdlc-governance.yml](.github/workflows/sdlc-governance.yml)
  runs on every push and pull request. It runs the tracker self-tests and `sdlc validate`, and adds
  status and traceability to the run summary. When APICM is enabled, it also runs the freshness
  report as a non-failing advisory; disabled repositories skip the report. `validate` fails if:
  - a gate or deployment was approved by editing `.sdlc/*.json` instead of a recorded human decision
  - a task is marked done without evidence
  - a must-have requirement has no task
  `validate` also warns when a newly registered CR is missing its Verification tier section.
  Earlier CRs and historical imports are not subject to this warning.
- **Security workflow.** [.github/workflows/security-scan.yml](.github/workflows/security-scan.yml)
  runs only on manual dispatch, and only when the profile is enabled. See
  [Optional security scanning](#optional-security-scanning).
- **Project CI templates.** [sdlc/templates/ci/](sdlc/templates/ci/README.md) has Python, Node, .NET and
  Java/Maven pipelines. The planning workflow uses one of them for the first "Scaffold + CI" task.
- **GitHub Issues.** `issues sync` creates Epic, Feature and task issues, classifies them with
  `type:` and `priority:` labels, mirrors tracker milestones, and links sub-issues. Each task issue
  lists its requirements, acceptance criteria as checkboxes, dependencies and evidence. The sync
  updates and relabels issues in place, closes them when tracker work is done or cancelled, and
  reopens issues closed on GitHub while the tracker says they are open. Parent delivery status is
  derived from tracker milestone assignments and all active requirement links, not from GitHub's
  single-parent hierarchy. With a configured Project
  target, it also adds and updates Project v2 items and fields. The tracker is the source of truth.
  It uses your `gh` login; run `gh auth login` first.

## Layout

```
AGENTS.md                 portable operating rules for any AI assistant
.github/                  Copilot adapters (copilot-instructions.md, prompts/, agents/) + governance and security workflows
security/                 opt-in security profile, schemas and scanner documentation
sdlc/core/                lifecycle, gates, evidence policy
sdlc/workflows/           one interactive workflow per SDLC activity
sdlc/templates/           SRS, ADR, architecture, plan, test, review, deployment, CR, bug, BRD, CI pipelines, ...
sdlc/tools/               tracker CLI (sdlc.py facade + sdlc_cli/ package), local MCP server (sdlc_mcp.py), installer (install.py), security tools + tests
requirements/             your input documents
docs/, .sdlc/             created by `init`: generated artifacts and tracker state
```

## Using other AI tools

Point the tool at `AGENTS.md` (many tools read it automatically) and ask it to "follow
`sdlc/workflows/start.md`". The workflows only rely on reading and writing files and running the
Python tracker.

### Local MCP server (unreleased)

`python sdlc/tools/sdlc_mcp.py` is a local stdio [Model Context Protocol](https://modelcontextprotocol.io)
server for agent hosts. It supports protocol revisions `2026-07-28` and `2025-11-25`, uses no
network, and runs each tool as the trusted CLI with a fixed argument array. Read-only tools cover
status, validate, trace, task/CR/requirement lists and records, requirement history, baselines
and questions. `task_start`, `task_submit_for_review`, `task_add_evidence` and
`task_record_documentation_outcome` are listed only while the owner-set autonomy profile is
Balanced or Autonomous. Approvals, rejections, risk assignment, typed-confirmation commands,
autonomy and approver settings, `issues sync` (including `--dry-run`) and `speckit import` are
never exposed. The framework does not install a host configuration; a VS Code example for
`.vscode/mcp.json` is:

```json
{
  "servers": {
    "sdlc": {
      "type": "stdio",
      "command": "python",
      "args": ["${workspaceFolder}/sdlc/tools/sdlc_mcp.py", "--root", "${workspaceFolder}"]
    }
  }
}
```

### Spec Kit interoperability (unreleased)

`speckit import --from <feature-folder>` reads a GitHub Spec Kit v1.5.1 feature folder
(`spec.md`, optional `plan.md` and `tasks.md`) inside the repository and previews proposed
requirements: user stories with their acceptance scenarios, and `FR-nnn` lines. Each
`[NEEDS CLARIFICATION: …]` marker in a story or FR becomes a linked blocking question; other
markers are listed and not imported. Spec Kit tasks stay as draft proposals in ignored
`.sdlc/cache/speckit/` and never enter the approved plan. Unsupported structure is reported with
its location and nothing is imported. The owner applies the preview with
`--apply --by NAME` and the typed phrase `IMPORT SPECKIT <fingerprint>`; after the first G1, an
approved CR covering the new requirement IDs is also needed (`--cr`). Imported items are
`proposed` only, never endorsed, agreed or baselined, and source files are not changed.
Re-applying is idempotent, and items changed in the source since import are reported, not updated.

`speckit export --baseline BL-n --out <new-folder>` writes the approved baseline and the approved
G3 plan in Spec Kit layout with an `sdlc-export.json` manifest (baseline and plan hashes, pinned
version, file hashes). G3 artifacts that changed since approval are omitted and listed. The
destination must not exist, and export changes no tracker state, source files or Git history.

## Limits of this version

- Approval enforcement relies on an interactive terminal check, the agent rules, and the CI
  history check. Together they catch accidental or hand-edited approvals, but not a deliberately
  malicious actor who forges history too. Protect your main branch and require pull request reviews.
- Issues sync is one-way (tracker → GitHub). It creates and links Epic/Feature/task issues,
  applies type/priority labels, mirrors GitHub Milestones, and can populate a configured Projects
  v2 board. Azure Boards and Jira are not supported.
- Deployment targets are chosen per project during design. The framework provides the approval
  flow and plan templates, not cloud-specific scripts.

## Developing the framework

```
python -m pip install -r security/requirements.txt -r security/test-requirements.txt
python -m unittest discover -s sdlc/tools -v
```

When a change adds or changes a user-facing feature (a command, workflow, CLI option or
behaviour), update this README and [CHANGELOG.md](CHANGELOG.md) in the same change.
`sdlc/tools/test_docs.py` fails if a file in `.github/prompts/` has no row in the command table
above.
