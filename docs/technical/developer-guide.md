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
1–29). CR-030 G2 is approved; implementation still requires fresh G3 approval.
Decisions: [docs/adr/](../adr/) (ADR-001 to ADR-024). Requirements:
[docs/requirements/srs.md](../requirements/srs.md) (REQ-001 to REQ-072; latest G1 baseline
BL-023).

### Components

| Component | Location | Responsibility | Key ADR / section |
|---|---|---|---|
| Operating rules | [AGENTS.md](../../AGENTS.md) | Portable rules every AI assistant follows | – |
| Copilot adapters | [.github/prompts/](../../.github/prompts/), [.github/agents/sdlc.agent.md](../../.github/agents/sdlc.agent.md), [.github/copilot-instructions.md](../../.github/copilot-instructions.md), [.github/instructions/product.instructions.md](../../.github/instructions/product.instructions.md) | `/sdlc-*` slash commands, SDLC agent, repository and product instructions | ADR-009 |
| Lifecycle core | [sdlc/core/](../../sdlc/core/) | Phases and gates, evidence policy, verification tiers | ADR-005, ADR-007 |
| Workflows | [sdlc/workflows/](../../sdlc/workflows/) | One interactive workflow per activity (start, intake, design, ux, plan, implement, test, review, deploy, change, fix, status, docs, adopt, handover) | – |
| Templates | [sdlc/templates/](../../sdlc/templates/) | SRS, ADR, architecture, plan, tests, review, deployment, CR, bug, BRD, proposal, UX, guides, CI pipelines | ADR-018 |
| Tracker CLI | [sdlc/tools/sdlc.py](../../sdlc/tools/sdlc.py) | All state changes, gate rules, validation, Issues sync, documentation outcomes | ADR-004, ADR-005, ADR-011–ADR-015, ADR-018–ADR-020 |
| Installer / upgrader | [sdlc/tools/install.py](../../sdlc/tools/install.py) | Greenfield install, brownfield adopt, receipt, reviewed upgrades and pruning | ADR-010, ADR-016, ADR-017 |
| Handover export | [sdlc/tools/handover.py](../../sdlc/tools/handover.py) | Export-first handover planning and verification helpers | ADR-016 |
| APICM | [sdlc/tools/apicm.py](../../sdlc/tools/apicm.py), [sdlc/tools/apicm_index.py](../../sdlc/tools/apicm_index.py) | Opt-in product inventory and record validation; disposable, worktree-scoped record index | ADR-021, ADR-022 |
| UX checker | [sdlc/tools/ux_check.py](../../sdlc/tools/ux_check.py) | Offline token, contrast, reference, and prototype checks | ADR-008, ADR-014 |
| Security layer | `sdlc/tools/security_*.py`, [security/](../../security/) | Opt-in scanners, normalization, SARIF/SBOM reports, policy | ADR-001–ADR-003 |
| CI | [.github/workflows/](../../.github/workflows/) | Governance on push to `main` and on PRs; manual security scan | architecture §8 |
| Samples | [sdlc/samples/](../../sdlc/samples/) | Synthetic walkthrough fixtures | ADR-007 |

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
   and explicit confirmation.

APICM is opt-in and local. `apicm.py` handles static discovery and accepted-record validation;
`apicm_index.py` incrementally indexes accepted record text and metadata in an ignored
`.sdlc/cache/apicm/` SQLite cache separated by worktree. It uses FTS5 when available and a
deterministic standard-library fallback otherwise. Cited source contents are fingerprinted for
staleness checks but are not stored in the index. SHA-256 citations are compared with the current
file. Revision-only citations are verified against their local Git blob when a record is first
indexed or changes; later file changes are checked against the cached evidence fingerprint.
Index version 2 rebuilds older caches so revision-only citations are verified before reuse.
Unavailable revisions or mismatched content invalidate the record. Text line endings are
normalized for revision comparisons. Context retrieval refreshes citations before returning
ranked claims and citations, applies a clearly labeled approximate UTF-8-size budget, and falls
back to path-only matching with an explicit warning when current indexed context is unavailable.
The impact operation seeds from a tracker task title, traverses current record
relationships in both directions, and preserves declared edge direction in each cited path.
Missing or non-current targets remain visible as unresolved edges; results are candidates only.
Refresh proposals and review state stay in the ignored, worktree-scoped cache. Only the configured
owner or delegate can accept or reject through the CLI's typed interactive confirmation.
Citation-refresh proposals use `apicm proposal review-batch`; the preview binds the reviewer,
proposal and record identities, record/evidence hashes, review state, claim, and current/proposed
citation metadata. Application rechecks the accepted record and evidence immediately before each
write, leaves stale and excluded items pending, and can resume proposal finalization after a
partial write by the same reviewer. The individual `proposal accept` path refuses these proposals.
An accepted invalidation marks the versioned record stale and records the reviewer; it never
rewrites the claim or evidence. Rejection changes only the disposable proposal, and stale records
remain unavailable to retrieval.

Workflow integrations use the shared [APICM context procedure](../../sdlc/workflows/apicm-context.md)
only at linked checkpoints. They pass task-specific context, verify cited source and test
evidence, disclose omissions, and preserve the existing investigation path when APICM is disabled
or insufficient. Retrieved repository content is untrusted evidence; APICM does not alter
requirements or lifecycle approvals.

### Tracker state (`.sdlc/`)

| File | Contents |
|---|---|
| `project.json` | Name, mode, phase, gates and their artifact/autonomy bindings, configured roots, UX/docs settings, Project target, deployments |
| `requirements.json` | Requirements register, maturity, owners, endorsements, revisions |
| `tasks.json` | Tasks, status, evidence, links, documentation outcomes, optional autonomy start/completion evidence |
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

For REQ-070, the source deployment stores the `superseded` status and a `supersession` object
with `replacement_id`, `by`, `reason`, and `at`. `deploy-supersede` mirrors those decision fields
in the audit log. Eligibility and validation use the order of the request events in the log,
not timestamps or array order. A successful result must precede the supersession decision.
Existing deployment records need no migration. See [ADR-019](../adr/ADR-019-explicit-deployment-supersession.md).

### Tests

All tests use standard-library `unittest` under [sdlc/tools/](../../sdlc/tools/):

| Suite | Covers |
|---|---|
| `test_sdlc.py` | Tracker commands, gates, CRs, BA workflow, sync planning, reconcile, docs outcomes |
| `test_apicm.py` | APICM opt-in, record validation, local indexing, fallback, and evidence invalidation |
| `test_qa.py` | QA defaults, on-demand skips, audit, and write safeguards |
| `test_install.py` | Install, adopt, receipts, upgrade plans, pruning |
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
| Gate evidence | Artifact hashes in gate requests. G1 snapshots under `docs/requirements/baselines/BL-<n>/` with `manifest.json` | Snapshots are immutable | `test_sdlc.py` |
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
