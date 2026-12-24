# Developer guide - Agentic SDLC Framework

Release/revision: v1.19.0 candidate (unreleased) | Document owner:
[Input needed] | Review: candidate pending fresh release review

> **Draft for owner review.** Written for maintainers who change, test, or release the framework
> itself. Its sources are the approved architecture, ADRs, the README, product instructions, and
> the code layout. Procedures not verified in this repository are marked **[Input needed]**.

## Architecture and code layout

### Style and constraints

- A repository-native toolkit. Markdown rules and workflows are read by AI assistants, and a
  standard-library Python CLI enforces lifecycle state and human gates.
- Python 3.10+ with **no runtime dependencies** for the tracker and installer. The optional
  security layer and its tests use `PyYAML` and `jsonschema`.
- Markdown is the reviewed format, JSON in `.sdlc/` is the tracker state, and Git is the
  versioned record ([architecture.md](../design/architecture.md), sections 4, 12, 22).
- GitHub Issues and Projects are **one-way projections** of tracker state (REQ-038, ADR-004).

Approved design baseline: [docs/design/architecture.md](../design/architecture.md) (sections
1–31). CR-038 G2 and G3 are approved; T3 and hosted governance CI evidence remain required
before release readiness.
Decisions: [docs/adr/](../adr/) (ADR-001 to ADR-030). Requirements:
[docs/requirements/srs.md](../requirements/srs.md) (REQ-001 to REQ-081; latest G1 baseline
BL-031).

### Components

| Component | Location | Responsibility | Key ADR / section |
|---|---|---|---|
| Operating rules | [AGENTS.md](../../AGENTS.md) | Portable rules every AI assistant follows | – |
| Copilot adapters | [.github/prompts/](../../.github/prompts/), [.github/agents/sdlc.agent.md](../../.github/agents/sdlc.agent.md), [.github/copilot-instructions.md](../../.github/copilot-instructions.md), [.github/instructions/product.instructions.md](../../.github/instructions/product.instructions.md) | `/sdlc-*` slash commands, SDLC agent, repository and product instructions | ADR-009 |
| Lifecycle core | [sdlc/core/](../../sdlc/core/) | Phases and gates, evidence policy, verification tiers | ADR-005, ADR-007 |
| Workflows | [sdlc/workflows/](../../sdlc/workflows/) | One interactive workflow per activity (start, intake, design, ux, plan, implement, test, review, deploy, change, fix, status, docs, adopt, handover) | – |
| Templates | [sdlc/templates/](../../sdlc/templates/) | SRS, ADR, architecture, plan, tests, review, deployment, CR, bug, BRD, proposal, UX, guides, CI pipelines | ADR-018 |
| Tracker CLI | [sdlc/tools/sdlc.py](../../sdlc/tools/sdlc.py) (entry point and compatibility facade), [sdlc/tools/sdlc_cli/](../../sdlc/tools/sdlc_cli/) (implementation package) | All state changes, gate rules, validation, Issues sync, documentation outcomes | ADR-004, ADR-005, ADR-011–ADR-015, ADR-018–ADR-020, ADR-025–ADR-026, ADR-029 |
| Installer / upgrader | [sdlc/tools/install.py](../../sdlc/tools/install.py) | Greenfield install, brownfield adopt, receipt, reviewed upgrades and pruning | ADR-010, ADR-016, ADR-017 |
| Handover export | [sdlc/tools/handover.py](../../sdlc/tools/handover.py) | Export-first handover planning and verification helpers | ADR-016 |
| APICM | [sdlc/tools/apicm.py](../../sdlc/tools/apicm.py), [sdlc/tools/apicm_index.py](../../sdlc/tools/apicm_index.py) | Opt-in product inventory and record validation; disposable, worktree-scoped record index | ADR-021, ADR-022 |
| UX checker | [sdlc/tools/ux_check.py](../../sdlc/tools/ux_check.py) | Offline token, contrast, reference, and prototype checks | ADR-008, ADR-014 |
| Security layer | `sdlc/tools/security_*.py`, [security/](../../security/) | Opt-in scanners, normalization, SARIF/SBOM reports, policy | ADR-001–ADR-003 |
| CI | [.github/workflows/](../../.github/workflows/) | Governance on push to `main` and on PRs; manual security scan | architecture §8 |
| Samples | [sdlc/samples/](../../sdlc/samples/) | Synthetic walkthrough fixtures | ADR-007 |

### Tracker CLI package (ADR-029)

`sdlc/tools/sdlc.py` is a thin facade. It keeps the documented command
(`python sdlc/tools/sdlc.py …`), re-exports the names that callers and tests import, and delegates
to `sdlc_cli.cli.main`. The implementation lives in `sdlc/tools/sdlc_cli/`:

| Module group | Modules |
|---|---|
| Foundations | `core` (errors, constants, shared helpers), `seams` (patchable clock, `gh` and human-confirmation hooks), `state_store` (`Store`, atomic JSON) |
| Requirements and change | `requirement_register`, `requirement_discussion`, `baseline_records`, `change_control` |
| Delivery | `lifecycle`, `gates`, `task_tracking`, `task_batches`, `autonomy_policy`, `verification_runner`, `deployment_records`, `documentation` |
| GitHub projection | `github_project`, `github_sync`, `issue_projection`, `sync_state` |
| Reporting and checks | `reports`, `record_views`, `tracker_validation`, `reconcile`, `qa`, `ux_workflow`, `security_handover`, `apicm_cli` |
| Interoperability | `speckit` (Spec Kit v1.5.1 import and export) |
| Entry point | `cli` (argparse parser and dispatch) |

Rules for changing the package:

- Every module stays **under 2,500 lines** and imports only the standard library, sibling
  `sdlc_cli` modules, and existing `sdlc/tools` helpers. `test_cli_split.py` enforces both.
- Patch time, `gh` and confirmation through `sdlc_cli.seams` or the owning module
  (`mock.patch.object(sdlc_cli.<module>, "name")`). Patching a name re-exported by `sdlc.py`
  does not change the behavior of the package.
- Add new public names to the module that owns them; re-export them from `sdlc.py` only when an
  external caller needs the old import path.
- The golden files in `sdlc/tools/testdata/cli_split/` were captured from the unsplit CLI.
  Regenerate them only from that base revision (`python sdlc/tools/test_cli_split.py
  --write-golden`), never from split code. An intended behavior change needs an approved CR and
  an updated golden in the same change.
- The installer, upgrader, and handover export treat `sdlc_cli/*.py` as framework-owned files;
  `__pycache__` is never installed or exported.

### Data flow

1. A user invokes a workflow (for example `/sdlc-plan`). The assistant reads `AGENTS.md`, the
   workflow, and the templates, then drafts Markdown under `docs/`.
2. Every state change goes through `python sdlc/tools/sdlc.py <command>`. The CLI loads `.sdlc/`
   JSON, applies rules, writes atomically (`*.tmp` then replace), and appends an event to
   `.sdlc/history.jsonl`.
3. Human-only commands call `confirm_human()`. It refuses when stdin isn't a TTY and requires an
   exact typed phrase.
4. `validate` (locally and in CI) cross-checks state against history, so approvals that weren't
   recorded as human decisions are detected.
5. Optionally, `issues sync` projects the state to GitHub through `gh`, after a dry-run preview
   and explicit confirmation. Successful sync events bind the target and action fingerprints;
   locally recorded declined, failed, or unapplied actions remain pending until a successful
   matching sync covers them.

APICM is opt-in and local. `apicm.py` handles static discovery and accepted-record validation;
`apicm_index.py` incrementally indexes accepted record text and metadata in an ignored
`.sdlc/cache/apicm/` SQLite cache separated by worktree. It uses FTS5 when available and a
deterministic standard-library fallback otherwise. Cited source contents are fingerprinted for
staleness checks but are not stored in the index. SHA-256 citations are compared with the current
file, unless the citation has explicit anchor metadata. Python symbol and Markdown section
anchors resolve to stable source ranges and fingerprint only the selected definition or section;
their current diagnostic ranges are recomputed without persisting source text. Unanchored
citations, including legacy `symbol`/`line` metadata, retain whole-file behavior. Revision-only
citations are verified against their local Git blob when a record is first indexed or changes;
later file changes are checked against the cached evidence fingerprint. Index version 4 rebuilds
older caches so anchored fingerprints are recomputed. The first explicit refresh also initializes
the eligible-path/requirement inventory, which stores paths, requirement IDs, and hashes only.
Unavailable revisions or mismatched content invalidate the record. Text line endings are
normalized for revision comparisons. Context retrieval refreshes citations before returning
ranked claims and citations, applies a clearly labeled approximate UTF-8-size budget, and falls
back to path-only matching with an explicit warning when current indexed context is unavailable.
The impact operation seeds from a tracker task title, traverses current record
relationships in both directions, and preserves declared edge direction in each cited path.
Missing or non-current targets remain visible as unresolved edges; results are candidates only.
Refresh proposals and review state stay in the ignored, worktree-scoped cache. Only the configured
owner or delegate can accept or reject through the CLI's typed interactive confirmation.
`apicm refresh` compares eligible source/test path and active-requirement fingerprints with the
previous explicit refresh, listing first-seen, added, or changed items that lack accepted evidence
citations or requirement links. A first refresh reports all eligible uncited paths and unlinked
active requirements. `proposal list --status pending` returns pending proposals plus a count-by-kind
summary; the unfiltered list retains its existing JSON array shape. Deferral requires a configured
owner/delegate, a nonblank rationale, and typed confirmation, and records only proposal metadata.
Repeated refreshes do not recreate an unchanged deferred proposal.
Citation-refresh proposals use `apicm proposal review-batch`; the preview binds the reviewer,
proposal and record identities, record/evidence hashes, review state, claim, and current/proposed
citation metadata. Application rechecks the accepted record and evidence immediately before each
write, leaves stale and excluded items pending, and can resume proposal finalization after a
partial write by the same reviewer. The individual `proposal accept` path refuses these proposals.
An accepted invalidation marks the versioned record stale and records the reviewer; it never
rewrites the claim or evidence. Rejection changes only the disposable proposal, and stale records
remain unavailable to retrieval.
`apicm report` refreshes the same local index without creating proposals, lists record freshness
and reasons, counts pending proposals by kind, and compares accepted-record requirement links with
baselined, agreed, non-deferred requirements. A stale record still provides coverage, with its
invalid freshness shown separately.
Use `apicm proposal create --record <repo-relative-draft.json> --by <owner-or-delegate>` to create
a new-record proposal, and `apicm proposal repair <invalidation-or-citation-refresh-id> --record
<repo-relative-draft.json> --by <owner-or-delegate>` to propose a correction, for example to
retarget citations to code that moved. Refresh keeps a pending repair while its source proposal is
kept. Drafts must omit
review metadata and pass local record/citation validation. Repair proposals bind the accepted
record hash and preserve its ID and path. Acceptance rechecks proposal evidence and, for repairs,
the accepted-record hash before writing review metadata and refreshing the index. A repair's
source invalidation is superseded only after the accepted record is written. Interrupted
acceptance can be resumed by the same reviewer; rejection never writes an accepted record.

Workflow integrations use the shared [APICM context procedure](../../sdlc/workflows/apicm-context.md)
only at linked checkpoints. They pass task-specific context, verify cited source and test
evidence, disclose omissions, and preserve the existing investigation path when APICM is disabled
or insufficient. Retrieved repository content is untrusted evidence; APICM does not alter
requirements or lifecycle approvals.

When enabled, moving a code task to review refreshes and prints the informational freshness summary;
`status` and G4 evidence use the same summary. Report failures are surfaced as unavailable
information and do not block task transitions, gate requests, or deployment requests. Disabled
mode adds no lifecycle summary output.

### Tracker state (`.sdlc/`)

| File | Contents |
|---|---|
| `project.json` | Name, mode, phase, gates and their artifact/autonomy bindings, configured roots, UX/docs settings, Project target, deployments |
| `requirements.json` | Requirements register, maturity, owners, endorsements, revisions |
| `tasks.json` | Tasks, status, evidence, links, documentation outcomes, optional autonomy start/completion evidence |
| `batches.json` | Versioned one-use batch authorizations, task scopes, progress and stop outcomes (created when used) |
| `pending_sync.json` | Versioned pending Project sync outcomes and covered action fingerprints (created when used) |
| `milestones.json` | Delivery milestones |
| `change_requests.json` | CRs, triage, decisions, imports |
| `requirement_discussions.json` | Questions and decisions |
| `clarifications.json` | `CL-<n>` addenda registry (created when used) |
| `verification-commands.json` | Named verification commands (created when used) |
| `qa.json` | Versioned QA settings, skip records and defect register (created on first QA write; missing means disabled) |
| `external-evidence.json` | CI/CD evidence references |
| `security-decisions.json` | Security risk decisions (created when used) |
| `installation-manifest.json` | Installer receipt in product repositories |
| `history.jsonl` | Append-only audit log |

Never edit these files by hand. Legacy records must remain readable without rewriting them on
load (ADR-015, ADR-017).

Batch execution is an owner-opt-in, single-use authorization bound to the approved G3 plan and
exact named task IDs. The CLI checks dependencies and path scopes, starts at most one next task
per `task batch run`, and stops on scope drift, missing evidence, or failed required checks.
It does not implement tasks, run discovered commands, mark tasks complete, or bypass individual
documentation outcomes and reviews. A stopped batch needs a fresh plan and authorization to
continue. Batch completion or stop produces one fresh, complete Project sync preview; applying
it still requires per-run confirmation, and declined, failed, or unapplied actions remain pending.
G4 and deployment use their own separate fresh previews.

Verification-run history keeps focused implementation checks separate from release regression
evidence. Release-stage results bind the configured command fingerprint, Git candidate revision,
and a repository-input fingerprint that excludes mutable `.sdlc/` tracker state; consumers
recompute this binding and treat changed inputs as stale.

`gate evidence GATE [--out DIR]` renders a deterministic Markdown review packet from current
tracker records, gate artifact paths and hashes, traceability, local validation, verification
outcomes, open questions, and pending Project sync actions. Missing, stale, failed, skipped,
unsupported, and unrun evidence remain distinct. The default destination is
`docs/review/gate-evidence/`; the command writes only the packet and prints its SHA-256. It does
not execute product checks, mutate tracker or gate state, fetch CI logs, or make approval
decisions.

`cr timing CR-ID [--out PATH]` derives a Markdown cycle-time report from structured history,
verification-run durations, deployment records, sync events, and the local external-evidence
registry. The default path is `docs/pm/cycle-time-<CR-ID>.md`; an alternate path must remain
inside the repository and outside `.sdlc/`. A release is linked only when its deployment record
references an approved baseline containing the CR. Sync and hosted CI records expose provenance
and recorded timestamps but do not imply elapsed duration. Missing or ambiguous timestamps and
overlaps remain visible; no CI logs are fetched, and overlapping intervals are not summed.
Report generation writes only the selected Markdown file and does not update tracker state.

Pending sync state stores repository/Project targets, checkpoints, decision labels, preview and
action fingerprints, and timestamps; it does not retain issue content or credentials. A successful
sync can resolve only matching action fingerprints for the same target. Partial coverage leaves
uncovered actions pending. `state reconcile` merges these versioned records atomically and reports
conflicting edits rather than synthesizing a resolution.

When a GitHub Project target or managed issue mappings exist, batch completion and stop run one
full `issues sync --dry-run --checkpoint batch` through the normal projection code. It never applies
writes. The user may run a separate sync only after reviewing and explicitly confirming that run.
G4 and deployment retain their own fresh `--checkpoint G4` and `--checkpoint deployment` previews;
do not fold those into or reuse a batch preview.

QA mutations serialize read-modify-write with a local lock, atomically replace `qa.json`, then
append an event to `history.jsonl`. QA state errors are reported by explicit QA commands;
unrelated lifecycle operations do not require this file. See [ADR-024](../adr/ADR-024-opt-in-tester-qa-toolkit.md).
QA defects have separate `DEF-` IDs, status history, and links to tracker records. Editing a QA
defect does not edit its linked tracker tasks.
Retest decisions enter history only through `qa defect verify`; both the fixed and retested
builds and both declared actors are kept for each result.
Projection reuses the tracked bug issue and exposes only defect ID, severity, priority and
status. Optional QA fields are outside standing grants; the standard preview and per-run
review cover issue-body, Project schema and Project value changes.
Criterion IDs are allocated in the QA register on explicit registration. They identify
criterion text within a requirement, retain retired records, and do not change the
requirements register or replace G1 approval.
Cases link to current criterion IDs and declare partial or full design coverage. Historical
case links are preserved when a criterion retires; they cannot cover a replacement ID. The
optional QA trace section uses the same design report as `qa coverage`, not task completion.
`qa plan` records verification and test-data declarations against requirement IDs. It stores
only labels and the data classification, not datasets or executed command results.
`qa run execute` reuses the `verify run` authorization and executor. The QA record retains the
named command and fingerprint and keeps its outcome distinct from manual case declarations.
Regression planning reuses the local `cr impact` candidate scanner for CRs and bug tasks.
It stores the tester's selected scope and rationale with candidate paths and gaps, never
executes candidate files, and reports suite-only results separately from case-scoped runs.
UAT and exploratory results append to their session histories without changing run counters,
gate state, or deployment evidence. Exploratory completion means the session took place,
not that the behavior under test passed.
QA metrics read the existing defect, run and regression-plan records. Use explicit build,
environment and UTC date bounds; release classification and LOC measurements are caller
declarations, not inferred from deploy history or source files.
The readiness evaluator is shared by the explicit QA report and the G4/deployment request
paths. It never writes approvals. Advisory skips and all strict changes are audited; only
an active, individually selected strict check can refuse its matching request.

G3 task eligibility is a reviewed repository artifact, not grant state. The optional
`docs/plan/autonomy-eligibility.json` is hashed with G3 and bound to task/requirement scope and the
verification-command registry. The exact-path allowlist, task-start Git revision, and required
post-start verification events are checked by `task update --status done --autonomous`. That
command consumes recorded `verification-run` events and never executes product commands. Legacy
G3 records have no binding and cannot use the bypass.

Assisted remains the default; only the named owner changes profiles or issues/revokes grants.
For VS Code auto-approval, use only these exact workspace-scoped local read-only commands:
`python sdlc/tools/sdlc.py status`, `python sdlc/tools/sdlc.py task list`,
`python sdlc/tools/sdlc.py trace`, `python sdlc/tools/sdlc.py validate`, and `git status`.
Do not approve shell chains, wildcards, product commands or networked GitHub previews.

Verification command reuse is available only through the Windows Sandbox backend. A grant binds
the exact command and trusted-input fingerprints, session ID, worktree and expiry. The staged
repository is read-only; Windows Sandbox networking, clipboard and printer redirection are
disabled, and host-visible writes are limited to temporary scratch/control folders. Commands
with declared/unknown effects or configured host environment variables remain per-run authorized.
The `verify fingerprint` command reports the values required by the owner-only `autonomy
grant-verify` flow; if isolation or fingerprinting is unavailable, the caller must use ordinary
per-run authorization. Staging omits `.git`, `.sdlc/cache`, autonomy state, and volatile
verification history, so commands depending on those inputs should not use grant reuse.

### Requirement-neutral change requests

The approved CR record stores the explicit `requirement-neutral` classification, named decision
maker, timestamp, and rationale. A matching `cr-classify` event records the same classification,
scope, and approved document hash. G1 snapshots copy the classification into the baseline
manifest and retain the CR register used for review.

`validate` checks that classification evidence matches between live state and audit history,
that the G1 manifest agrees with its snapshotted CR register and approval event, and that the CR's
baseline association is consistent. Mismatches fail validation. Legacy baselines without
classification remain readable. The task guard continues to hold approved CR work until G1
baselines that CR; classifying one CR does not clear other CR or requirement-impact holds.

### Risk-tiered routing and combined change reviews

`sdlc_cli/risk_routing.py` holds the opt-in setting (`project.json` `risk_routing`), the
human-assigned `risk` object on a CR or bug task, and the reporting helpers. An assignment is
bound to a fingerprint of the linked requirements, the CR document hash and the gate-impact
assessment; any change makes it stale, and `risk_state` then fails closed to Major. `validate`
checks settings, proposals and assignments against `risk-routing-*`, `risk-propose` and `risk-assign` events,
warns about stale classes, and warns when a CR's Verification tier is below the class floor.

`sdlc_cli/change_review.py` stores reviews in `.sdlc/change_reviews.json` (registered for
`reconcile`). Approval rechecks the class, affected gates, unchanged-gate reuse and every artifact
hash, then writes the normal `gate-request`/`gate-approve` pair per affected gate, tagged with
`change_review`. G1 uses the shared `gates.g1_approval`/`promote_g1` helpers, so baselines stay
identical to a sequential G1. `status`, `trace` and gate evidence packets add risk sections only
once routing or a review exists, which keeps disabled-mode output byte-identical.

### GitHub-native approval evidence

`sdlc_cli/github_approvals.py` holds the opt-in settings in `.sdlc/github-approvers.json`
(repository, tracker-to-GitHub environment map, `--by` name to login map). Every change is a
typed-confirmed `github-approvals-*` or `approver-*` event, and `validate` replays them and fails on
drift. The file is deliberately not a `reconcile` state file, so divergent worktrees stop.
`require_pr_evidence` (gate, CR and change-review approval) and `require_run_evidence` (deployment
approval) return `None` while the mode is off, so behavior is unchanged. While it is on, they
verify through `seams.run_gh(["api", endpoint])` GETs only, before the typed confirmation:

- PR base repository; the mapped login's latest non-DISMISSED, non-PENDING review is APPROVED;
- CODEOWNERS from `.github/`, root, then `docs/` at the reviewed commit, using the last matching
  rule, with team or email owners refused as unverifiable;
- `gates.artifact_digest` of every artifact at the reviewed commit equals the requested hash;
- for deployments, the run's repository, `head_sha` against the request's `candidate_revision`,
  and an `approved` (and no other) decision by the login for the mapped environment.

The evidence dictionary is stored on the decision record and its history event. Tests replay
recorded fixtures through the `run_gh` seam in `test_github_approvals.py` and assert GET-only
calls.

For REQ-070, the source deployment stores the `superseded` status and a `supersession` object
with `replacement_id`, `by`, `reason`, and `at`. `deploy-supersede` mirrors those decision fields
in the audit log. Eligibility and validation use the order of the request events in the log,
not timestamps or array order. A successful result must precede the supersession decision.
Existing deployment records need no migration. See [ADR-019](../adr/ADR-019-explicit-deployment-supersession.md).

### Local MCP server and Spec Kit adapter (ADR-030)

`sdlc/tools/sdlc_mcp.py` is a standard-library, newline-delimited JSON-RPC 2.0 server over stdio.
It negotiates only `SUPPORTED_PROTOCOL_VERSIONS` (`2026-07-28`, `2025-11-25`), refuses everything
but `ping` before `initialize`, and maps each tool to a fixed CLI command tuple:

- `run_cli` starts `sys.executable sdlc/tools/sdlc.py --root <root> …` with an argument array,
  `shell=False`, `stdin=DEVNULL`, a 120-second timeout and a 200,000-character output cap. A
  non-zero exit becomes a tool result with `isError: true`; protocol faults are JSON-RPC errors.
- Arguments are checked against each tool's closed JSON schema (no extra properties, no control
  characters, ID patterns, enums). Untrusted values are passed as `--name=value` so they cannot
  become options, and documentation paths go through `contained_path`.
- `EXCLUDED_COMMAND_PREFIXES` lists commands that must never be exposed; `check_tool_table` runs at
  import and fails if a tool maps to one. To add a tool, add a `Tool` entry, keep it out of the
  excluded prefixes, and extend `test_mcp.py`.
- `STATE_CHANGING_TOOLS` are listed and callable only when `autonomy status` reports Balanced or
  Autonomous. The profile is read on every `tools/list` and `tools/call`; any failure counts as
  Assisted.

The read-only `task show`, `cr show` and `req show` commands (`sdlc_cli/record_views.py`) print one
record as JSON for the server and for scripts.

`sdlc_cli/speckit.py` pins `SPECKIT_VERSION = "1.5.1"` and parses fixed structure rules, never
version strings from the files. Front matter, HTML comments and fenced code are ignored. Import
writes `draft.json` (with a fingerprint over the parsed document and planned IDs) to
`.sdlc/cache/speckit/<hash of folder>/`; apply recomputes both and refuses on drift, checks
`authorize_requirement_edit` for each new ID, asks `seams.confirm_human`, then adds requirements
through `record_requirement_revision` and questions through the discussion store. The requirement
`source` (`<folder>/spec.md#US1` or `#FR-001`) is the idempotency key. Export reads the baseline
through `baseline_records.load_baseline`, includes only G3 artifacts whose `artifact_digest` still
matches, and renames a staged folder into the new destination.

### Tests

All tests use standard-library `unittest` under [sdlc/tools/](../../sdlc/tools/):

| Suite | Covers |
|---|---|
| `test_sdlc.py` | Tracker commands, gates, CRs, BA workflow, sync planning, reconcile, docs outcomes |
| `test_apicm.py` | APICM opt-in, record validation, local indexing, fallback, and evidence invalidation |
| `test_qa.py` | QA defaults, on-demand skips, audit, and write safeguards |
| `test_install.py` | Install, adopt, receipts, upgrade plans, pruning |
| `test_cli_split.py` | CLI split compatibility: parser/help/transcript goldens, module size and import rules, patch-target-only test changes, package install, upgrade and export (REQ-079) |
| `test_mcp.py` | MCP negotiation, schemas, excluded tools, autonomy gating, path containment, failure mapping and a stdio round trip (REQ-080) |
| `test_speckit.py` | Spec Kit import preview/apply/idempotency/refusals and export, with synthetic v1.5.1-shaped fixtures (REQ-081) |
| `test_docs.py` | README command table and documentation consistency |
| `test_security_*.py` | Security profile, adapters, normalization, reports, schemas, policy, DAST safety |

Name or tag new tests with the requirement ID they verify (for example `test_req069_...`).
Use temporary project roots, never this repository's live `.sdlc/`.

## Local development

### Toolchain

| Tool | Version | Notes |
|---|---|---|
| Python | 3.10+ (CI uses 3.12) | Required |
| git | Any recent version | Required |
| `PyYAML`, `jsonschema` | Pinned in [security/requirements.txt](../../security/requirements.txt) and [security/test-requirements.txt](../../security/test-requirements.txt) | Needed by the security tests |
| `gh` | Any recent version | Only for Issues/Project sync and releases |
| Semgrep, Trivy, Gitleaks, ZAP | See [security/README.md](../../security/README.md) | Only for real scans; the tests use fixtures |

### Setup

```powershell
git clone https://github.com/ScalableParimal/SDLC-Framework.git
cd SDLC-Framework
python -m pip install -r security/requirements.txt -r security/test-requirements.txt
```

No sample configuration or secrets are needed. Don't add `.env` files; they are git-ignored.

### Build, run, lint and test

There is no build step. Run the CLI directly:

```powershell
python sdlc/tools/sdlc.py status
python sdlc/tools/sdlc.py validate
```

Verified commands (run on Windows during CR-022 in this repository):

| Command | Expected result | Evidence |
|---|---|---|
| `python -X utf8 -m unittest discover -s sdlc\tools -v` | All tests pass | 301 passed, 0 failed, 0 skipped ([test report](../test/test-report-CR-022.md)) |
| `python -X utf8 sdlc\tools\test_sdlc.py` | Tracker suite passes | 177 passed |
| `python -X utf8 sdlc\tools\test_docs.py` | Docs suite passes | 17 passed |
| `python sdlc\tools\sdlc.py validate` | Exit 0 | Warnings remain for legacy deployments D-001/D-002 without linked baselines |
| `git diff --check` | No whitespace errors | Exit 0 |

On Windows, use `-X utf8` so that Unicode output in reports doesn't fail on the console code page.

Linting: [Input needed — no linter is configured in this repository. Confirm whether one should be adopted.]

### Try changes safely

- Create a synthetic project outside this repository:
  `python sdlc/tools/sdlc.py sample create --dir C:\temp\sample --phase implement`.
- Or run `python sdlc/tools/sdlc.py --root C:\temp\scratch init --name "Scratch"` in an empty folder.
- Never run state-changing commands against the framework's own `.sdlc/` for experiments.

## Interfaces and data

| Interface | Contract | Compatibility rule | Tests |
|---|---|---|---|
| Tracker CLI | `python sdlc/tools/sdlc.py --help` and each `<group> --help` | Change existing options or behavior only under an approved CR. Errors raise `SdlcError` with a non-zero exit. | `test_sdlc.py` |
| Installer CLI | `python sdlc/tools/install.py --help` | Upgrade plans are bound by SHA-256 hash. `--force` only applies to first installs. | `test_install.py` |
| `.sdlc/` JSON | See *Tracker state* above | Legacy records stay readable. Migrations need a versioned preview/apply command and an approved CR. | `test_sdlc.py`, `validate` |
| Audit log | `history.jsonl`, one JSON object per line with `at` and `event` | Append-only. Reconcile preserves every occurrence (ADR-013). | `test_sdlc.py` |
| Gate evidence | Deterministic packets under `docs/review/gate-evidence/`; artifact hashes in gate requests; G1 snapshots under `docs/requirements/baselines/BL-<n>/` | Packet generation is read-only and snapshots are immutable | `test_sdlc.py` |
| Installer receipt | `.sdlc/installation-manifest.json` with SHA-256 fingerprints and the release from `sdlc/VERSION` | Missing release metadata stays unknown | `test_install.py` |
| UX references | `docs/ux/references.json` | Local metadata only, no fetching | `test_sdlc.py` |
| Security profile | [security/security-profile.yml](../../security/security-profile.yml) and [security/schemas/](../../security/schemas/) | Disabled and advisory by default | `test_security_*.py` |
| Security outputs | SARIF 2.1.0, CycloneDX, Markdown | Schema-validated. No secrets or snippets. | `test_security_schemas.py`, `test_security_reporting.py` |
| GitHub | `gh` CLI (issues, milestones, Projects v2) | One-way. Dry run first. | `test_sdlc.py` (planning logic, no network) |

## Change and troubleshoot the code

### Making a framework change

1. Use `/sdlc-change` or `/sdlc-fix`. Assess which approved artifacts and risks are affected.
   Re-request affected gates in G1–G3 order; reuse a gate only if its reviewed scope and risks
   are unchanged. Release readiness and deployment still need separate human decisions.
2. Choose the verification tier ([verification-tiers.md](../../sdlc/core/verification-tiers.md)).
   Use T1 when assistant instructions don't change, T2 when they do, and T3 when phases, gates, or
   approval semantics change.
3. Follow the [product instructions](../../.github/instructions/product.instructions.md):
   standard library only, `pathlib.Path`, type annotations, argparse entry points, `SdlcError` for
   expected failures, and boundaries between `sdlc.py`, `install.py`, and the workflows.
4. When a user-facing command, option, workflow, or behavior changes, update
   [README.md](../../README.md) and [CHANGELOG.md](../../CHANGELOG.md) in the same change.
   `test_docs.py` fails if a prompt file has no row in the README command table.
5. Record a documentation outcome on each code task (`--docs-updated` or `--docs-not-needed`).
6. Run the full suite and `validate`, then push. The governance workflow runs on pull requests and
   on pushes to `main`.

### CI

[.github/workflows/sdlc-governance.yml](../../.github/workflows/sdlc-governance.yml) installs the
security test dependencies, runs `unittest discover -s sdlc/tools`, runs `status` and `validate`,
and writes `status` and `trace` to the run summary. Its permissions are read-only (`contents: read`).

Known notice: GitHub reports that Node.js 20 is deprecated for `actions/checkout@v4` and
`actions/setup-python@v5`. This doesn't block the run. [Input needed — owner to decide when to
update the action versions.]

### Diagnostics

- `python sdlc/tools/sdlc.py status`, `validate`, and `trace` are the main diagnostics.
- `validate` exit 1 lists each error. Common causes are hand-edited approvals, done tasks without
  evidence, must-have requirements without tasks, and (when docs tracking is enabled) missing
  documentation outcomes.
- To inspect history, read `.sdlc/history.jsonl`. Never rewrite it.
- To reproduce a fault, create a sample or scratch project, then add a failing test in the matching
  `test_*.py`.

### Escalation

Unresolved defects: raise a bug through `/sdlc-fix`, which creates a tracker task and, after a
confirmed sync, a GitHub issue. Maintainer contact: [Input needed].

For releasing and production procedures, see the
[operations guide](../operations/operations-guide.md). Never include tokens, credentials, private
security findings, or customer data in issues, logs, or documents.
