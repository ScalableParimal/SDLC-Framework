# Infrastructure and operations guide - Agentic SDLC Framework

Release/revision: v1.19.0 candidate (unreleased) | Document owner:
[Input needed] | Review: candidate pending fresh release review

> **Draft for owner review.** The framework is a repository toolkit, not a hosted service. Its
> "infrastructure" is the GitHub repository, GitHub Actions, GitHub Releases, and the GitHub
> Project board. The procedures below come from the approved architecture (section 8), the
> governance workflow, and the recorded release plans, for example
> [deployment-plan-1.13.0.md](../release/deployment-plan-1.13.0.md). Missing operational facts are
> marked **[Input needed]**. No secret values appear in this document.

## Environments and infrastructure

| Environment / service | Purpose | Location | Owner |
|---|---|---|---|
| Source repository | Versioned source of record for code, docs, and `.sdlc/` state | `https://github.com/ScalableParimal/SDLC-Framework` | ScalableParimal (as recorded in the release plans); confirm the backup owner [Input needed] |
| GitHub Actions: SDLC governance | Tests and `validate` on PRs and pushes to `main`; optional non-failing APICM freshness advisory when enabled | [.github/workflows/sdlc-governance.yml](../../.github/workflows/sdlc-governance.yml) | [Input needed] |
| GitHub Actions: Optional security scan | Manual dispatch only. Runs only when the profile is enabled. | [.github/workflows/security-scan.yml](../../.github/workflows/security-scan.yml) | [Input needed] |
| GitHub Releases (`github-release`) | The only deployment target, for publishing versioned releases | Repository Releases page | ScalableParimal (D-016) |
| GitHub Issues and Project v2 | One-way projection of tracker state | Project `ScalableParimal/5` | [Input needed] |
| Adopting product repositories | Consumers that install or upgrade the framework | Each product's own repository | Each product owner |

There is no runtime service, database, feature flag, application endpoint, or cloud resource. No
infrastructure-as-code exists in this repository. This matches the approved deployment view
(architecture section 8) and the release plans.

### Configuration ownership

| Configuration | Location | Changed by |
|---|---|---|
| Release identity | [sdlc/VERSION](../../sdlc/VERSION) | Release preparer, matching the release version |
| Tracker state | `.sdlc/` | Only through `python sdlc/tools/sdlc.py` |
| GitHub Project target | `project set` / `project show` | Project owner |
| Security profile | [security/security-profile.yml](../../security/security-profile.yml) (disabled by default) | Security owner [Input needed] |
| Pinned test dependencies | [security/requirements.txt](../../security/requirements.txt), [security/test-requirements.txt](../../security/test-requirements.txt) | Maintainers, through change control |

### Access boundaries and credentials

- Repository write, release, and Project permissions are managed in GitHub. Access list:
  [Input needed].
- `gh` authentication belongs to the operator. Run `gh auth login`, and add the scope with
  `gh auth refresh -s project` for Project sync. Never copy tokens into plans, chat, issues, or logs.
- The governance workflow uses read-only `contents: read` permissions.
- Branch protection and required reviews on `main` are recommended (README, *Limits of this
  version*). Current settings: [Input needed].

### Optional QA toolkit (unreleased)

Use `python sdlc/tools/sdlc.py qa status` to see the integration setting and recorded skips.
The CLI manages `.sdlc/qa.json` and appends changes to `.sdlc/history.jsonl`; don't edit either
file to change QA settings. If a QA write reports a lock, let the other writer finish and
retry. If a writer was interrupted, verify that no QA write is active before removing only
the stale `.sdlc/qa.lock.tmp`. If the QA file was saved but the audit append failed, check
history file permissions and inspect the saved state before retrying to avoid duplicate skips.
When QA Project fields need separate review, include `--skip-qa` in both the current sync
preview and the confirmed run. This leaves existing QA values in place without disabling
the QA toolkit for the repository.

`qa run execute` uses the existing named verification command and its authorization rules.
If execution is reported but QA recording does not finish, inspect `qa run list` and the
verification audit evidence before retrying. A retry may execute the command again; the
command result alone is not an individual case pass.

At G4 and deployment requests, QA is advisory unless the owner explicitly selected a strict
check for that boundary. Inspect `qa status` for selections and rerun `qa readiness` for the
same build, QA evidence environment and plan when a request reports a finding. Do not waive a
strict check by editing tracker files. The owner can disable the individual check with a
recorded reason and typed confirmation. Request checks do not replace human approval or apply
to approval or execution commands.
If settings are unreadable and the audit history identifies selected checks for that request,
the request reports them as unavailable and refuses to proceed. Have the owner review the
tracker error and restore valid, reviewed state before retrying; do not treat unreadable
settings or missing acceptance audit evidence as passing checks.

### Optional product intelligence (APICM; unreleased)

APICM is disabled by default and has no hosted service or external index. The product owner
explicitly enables it for a repository; the configured owner or delegate reviews knowledge-update
proposals. Use the local CLI:

```powershell
python sdlc/tools/sdlc.py apicm status
python sdlc/tools/sdlc.py apicm enable --by "Owner name" --exclude docs/drafts
python sdlc/tools/sdlc.py apicm discover
python sdlc/tools/sdlc.py apicm validate
python sdlc/tools/sdlc.py apicm refresh
python sdlc/tools/sdlc.py apicm report
python sdlc/tools/sdlc.py apicm context --task "task-specific brief and acceptance criteria"
python sdlc/tools/sdlc.py apicm proposal list
python sdlc/tools/sdlc.py apicm proposal list --status pending
python sdlc/tools/sdlc.py apicm proposal defer AP-0123456789ABCDEF0123 --by "Owner name" --reason "Revisit after review"
python sdlc/tools/sdlc.py apicm proposal create --record docs/drafts/new-record.json --by "Owner name"
python sdlc/tools/sdlc.py apicm proposal repair AP-0123456789ABCDEF0123 --record docs/drafts/repair.json --by "Owner name"
python sdlc/tools/sdlc.py apicm proposal review-batch --by "Owner name"
python sdlc/tools/sdlc.py apicm disable --by "Owner name" --reason "Reason"
```

Enabling and disabling require typed interactive confirmation. Discovery and retrieval are local;
they do not execute product code or make network requests. Review the exclusion list before
enabling and never put secrets or private source values in product-knowledge records. Accepted,
versioned records under `docs/product-knowledge/records/` are the persistent source of knowledge.
The ignored SQLite cache under `.sdlc/cache/apicm/` is isolated by worktree and rebuildable from
accepted records; it stores record text and metadata, not cited source contents. FTS5 is used
when available, with deterministic standard-library search as a fallback.

After code changes at an APICM-enabled workflow checkpoint, refresh the index and inspect any
proposals. A changed citation can make a record stale; stale records are excluded from retrieval
until revised and accepted by the configured owner or delegate. Explicit Python symbol and
Markdown section anchors are fingerprinted independently of surrounding file edits; legacy
unanchored citations continue to use whole-file fingerprints. Do not treat a path-only fallback,
omitted context, or an empty impact seed as proof of no impact. Continue the normal investigation
path when APICM is unavailable or insufficient. Context-size figures are approximate UTF-8
estimates, not model-token measurements. No cache retention or backup schedule is configured
**[Input needed]**.

`apicm refresh` reports first-seen, added, or changed eligible source/test paths and active
requirements that lack accepted citations or requirement links. Its ignored per-worktree
inventory stores paths and fingerprints, not source content. The first refresh reports all
eligible uncited paths and unlinked active requirements. `proposal list --status pending` shows
the pending items with a count-by-kind summary. A configured owner or delegate may defer a
pending item with a rationale and typed `DEFER APICM PROPOSAL <id>` confirmation; this records
the named reviewer and rationale locally without changing accepted knowledge.

Run `apicm report` to refresh local freshness and coverage information. It lists pending proposal
counts by kind and active, agreed, non-deferred requirements without accepted records. The report
is informational, creates no proposals, and exits zero when it completes.

When APICM is enabled, code-task review, `status`, and G4 evidence surface the same informational
summary. If the local report is unavailable, the limitation is shown but does not block task
transitions, gate requests, or deployment requests; disabled mode adds no summary output. The
GitHub Actions freshness step runs the report only when APICM is enabled and is configured as a
non-failing advisory.

The batch command is limited to citation-refresh proposals. Review the displayed records and
citation metadata, and repeat `--exclude AP-...` to defer specific items. Only the configured
owner or delegate may type `ACCEPT APICM CITATION BATCH <batch_id>` after reviewing that exact
preview. Each record and evidence fingerprint is rechecked before its write; stale/excluded items
remain pending. If a record update succeeds but proposal finalization is interrupted, rerun as the
same reviewer to resume. Never automate or supply the human confirmation.

For knowledge authoring, place a JSON draft inside the repository with no `review` field. Use
`proposal create` for a new ID, or `proposal repair <invalidation-id>` to correct an invalidated
record while preserving its ID and path. Review the displayed proposal, then accept it with the
configured owner or delegate using typed interactive confirmation. Acceptance rechecks evidence,
writes review provenance, and refreshes the index; repair acceptance also supersedes the
invalidation. Rejection and proposal creation do not alter accepted records. If a write is
interrupted, only the same reviewer may resume it.

### Local MCP server and Spec Kit files (unreleased)

- `sdlc/tools/sdlc_mcp.py` runs only as a local stdio process started by the user's agent host.
  It opens no ports, makes no network calls, needs no credentials and stores nothing. The host
  configuration (for example `.vscode/mcp.json`) belongs to the user or product team; the
  installer does not create it.
- What the agent can change through MCP follows the owner's autonomy profile (`autonomy status`).
  To withdraw the state-changing tools, the owner sets the profile back to Assisted; the next
  `tools/list` or `tools/call` reflects it. Stop the host's server process to withdraw access
  entirely.
- A tool failure reports the CLI's exit code and message to the agent; reproduce it by running
  the same `python sdlc/tools/sdlc.py …` command in a terminal.
- `speckit import` previews live in the ignored `.sdlc/cache/speckit/` folder. They can be deleted
  at any time and are rebuilt by the next preview. Do not commit them.
- `speckit export` writes only to a new folder you name; delete or archive it like any other
  generated output. Check `sdlc-export.json` for omitted G3 artifacts before sharing an export.

## Deployment and rollback

A deployment is the publication of a GitHub Release. Each one needs a fresh G4 for its scope and
a separate human deployment approval.

### Preconditions

1. All tasks in scope are `done` or `cancelled`. If documentation tracking is enabled, every code
   task has a documentation outcome.
2. A release-readiness review (`docs/review/review-<ver>.md`) and release notes
   (`docs/release/release-notes-<ver>.md`) are prepared. `sdlc/VERSION` and the CHANGELOG
   heading match the version.
3. **A fresh G4 for the change scope** has been approved by a human, and
   `python -X utf8 sdlc\tools\sdlc.py gate check G4` exits 0. Don't reuse an earlier G4 that
   predates the change. The current G4 predates CR-023.
5. Run `issues pending verify` for supported pending actions, then confirm
   `issues pending list --status pending` has no unresolved outcomes. Verification makes no GitHub
   writes and resolves only actions whose exact intended postconditions are confirmed; action-ID
   overlap or a clean dry run alone is not proof. Legacy or unverifiable actions remain pending.
   The GitHub sync preview has been reviewed and applied after confirmation, and a fresh dry run
   reports no outstanding changes.

Batch completion or stop emits one read-only, complete sync preview when a GitHub target or managed
issue mappings are configured. Review it and apply only as a separate, explicitly authorized run.
Do not reuse that preview at release checkpoints: use a fresh `--checkpoint G4` preview before the
G4 request and a separate `--checkpoint deployment` preview before `deploy request`.

### Procedure (authorized role: owner approves; operator executes)

| # | Step | Verify | Who |
|---|---|---|---|
| 1 | Draft `docs/release/deployment-plan-<ver>.md` from the [template](../../sdlc/templates/deployment-plan.md) | Plan reviewed | Operator |
| 2 | `python -X utf8 sdlc\tools\sdlc.py issues pending verify`, then `issues sync --dry-run --checkpoint deployment` and, after confirmation, `issues sync --checkpoint deployment` | Inspect `issues pending list --status pending`; follow-up dry run shows 0 changes. Unverifiable pending actions remain unresolved and block deployment. | Operator / Owner |
| 3 | `python -X utf8 sdlc\tools\sdlc.py deploy request --env github-release --version <ver> --plan docs/release/deployment-plan-<ver>.md` | `deploy list` shows the request and its baseline | Operator |
| 4 | Owner runs `deploy approve D-<n> --by "Name"` in an interactive terminal | `deploy check D-<n>` exits 0 | Owner, then operator |
| 5 | Confirm hosted governance CI passed on the exact release commit. Create an annotated tag `v<ver>` on it and a draft release from the release notes. | Tag and draft target the CI-verified commit | Operator |
| 6 | Publish only after separate, explicit owner authorization | `gh release view v<ver> --repo ScalableParimal/SDLC-Framework --json tagName,isDraft,targetCommitish,url,body` | Operator |
| 7 | `deploy record D-<n> --result succeeded --evidence "<release URL and checks>"` | `deploy list` shows `succeeded` | Operator |

Verified history: D-001 to D-014 and D-016 (v1.1.0 to v1.14.0) are recorded as succeeded.
D-015 is superseded by D-016. D-001 and D-002 predate baseline recording and remain unlinked.

### Retire an unused approval

If a later deployment for the same version and environment has succeeded, use the
[supersession procedure](../../sdlc/workflows/deploy.md#retire-an-unused-approval-after-a-replacement-succeeds-req-070).
The owner reviews the IDs, provides a reason, and confirms the tracker-only decision in an
interactive terminal. Check that `deploy list` shows the replacement, `deploy check` refuses the
old request, and `validate` reports no audit inconsistency. If validation or the audit write
fails, stop and involve the maintainer; don't edit the tracker by hand, deploy again, or touch
the tag or release.

### Requirement-neutral changes

An approved requirement-neutral CR is a tracker change-control decision, not release
authorization. Confirm with `cr list` that a named human recorded the classification, then require
G1 approval before treating the CR as baselined or releasing its task hold. Run `validate` to
confirm the live CR, audit record, and approved baseline snapshot agree. Reassess affected gates
and obtain separate G4, publication, and deployment approvals as required. Classification or G1
approval alone must not change published release notes, tags, deployment outcomes, or
supersession records.

### Risk-routed changes

A combined change review (`change-review approve`) is a G1–G3 decision only. Before a release,
confirm with `status` or `change-review list` that each review was approved by a named human,
and run `validate` to confirm reviews and their gate events agree. G4, publication and each
deployment still need their own human approvals, whatever the change's risk class.

### GitHub approval evidence (optional)

When `github-approvals status` reports the mode on:

- `deploy request` records the HEAD commit as the candidate revision. Run it from the exact
  release commit, and refuse to continue if HEAD is unavailable.
- Before step 4, the owner approves the mapped GitHub environment for a workflow run of that
  commit. They then run `deploy approve D-<n> --by "Name" --github-run <run-id>`.
- The operator's `gh` authentication must be able to read pull requests, contents and Actions
  runs. Any `gh` failure refuses the approval; do not disable the mode to work around it without
  the owner's explicit decision.
- Environment protection rules and CODEOWNERS are managed in GitHub by the owner; the framework
  only reads them. Current settings: [Input needed].

### Post-deployment checks

- The tag peels to the intended commit, `isDraft=false`, and the body matches the release notes.
- The governance run on that commit has passed.

### Rollback decision points

| Trigger | Action |
|---|---|
| G4, deployment approval, CI, tag, or draft metadata is missing or mismatched | Stop. Don't create or publish the release. Report the mismatch and wait for the owner. |
| Published release content or target is wrong | Stop further release actions. Don't delete, retarget, or withdraw a release or tag without separate explicit owner authorization. Propose a corrected patch release through change control. |

There's no runtime rollback. Adopting products roll back by keeping or restoring their own
committed files. The installer has no automatic rollback and reports applied and unapplied paths
on a partial failure.

### Supporting adopting products during upgrades

Product owners upgrade from a trusted checkout of the new release with the reviewed plan
workflow: preview with `--dry-run`, review the plan hash, then apply with `--apply-plan`. See the
[user guide](../business/user-guide.md), task 20, and the README. The upgrade runs only offline
validation from the trusted source. It never runs product scripts, verification commands, network
access, GitHub sync, or approval commands.

## Monitoring and support

| Signal | Where | Severity guidance | Owner |
|---|---|---|---|
| Governance workflow failure on `main` or a PR | GitHub Actions run summary | High on `main`: blocks releases | [Input needed] |
| `validate` errors | Local run or CI step | High: indicates inconsistent or hand-edited state | Maintainers |
| `validate` warnings (legacy deployments, missing issue mappings, stale instructions) | Local run or CI | Low: review during release preparation | Maintainers |
| Issues reported by adopters | GitHub Issues [Input needed — confirm the channel] | Triage via `/sdlc-fix` or `/sdlc-change` | [Input needed] |
| Deprecation notices (for example Node.js 20 for `actions/checkout@v4`, `actions/setup-python@v5`) | CI annotations | Low until a removal date is announced | [Input needed] |

Alerting and dashboards: [Input needed — confirm what is configured].
Escalation channel: [Input needed].

### Collecting safe diagnostics

Ask for: `sdlc/VERSION`, OS and Python version, the exact command, the error text, and the output
of `status` and `validate`. Never request or store tokens, `.env` contents, private security
reports, or customer data. Security scan artifacts are private CI artifacts; public summaries
show only status and counts.

## Backup, recovery and maintenance

### Backup and recovery

| Item | Backup | Restore check | Owner |
|---|---|---|---|
| Source, docs, and `.sdlc/` state | The GitHub remote plus every clone. `.sdlc/` and `docs/requirements/baselines/` are committed with each change. | `git clone`, then `status` and `validate` exit 0 | [Input needed] |
| Release tags and notes | GitHub Releases; notes also in `docs/release/` | `gh release view v<ver>` | [Input needed] |
| GitHub Issues/Project | Managed fields can be reconciled from the tracker; sync does not restore comments or board configuration | A dry run shows the expected changes; confirm any live sync separately | [Input needed] |

Retention, recovery targets (RPO/RTO), and disaster recovery drills: [Input needed]. No restore
drill evidence has been recorded.

### Routine maintenance

| Activity | Suggested trigger | Owner |
|---|---|---|
| Review pinned `PyYAML` and `jsonschema` versions | When a security advisory or new release appears [Input needed — agree cadence] | Maintainers |
| Update GitHub Action versions (`checkout`, `setup-python`) | Before the Node.js 20 removal date | Maintainers |
| Review scanner versions and pinned ZAP image in the security workflow | [Input needed — agree cadence] | Security owner |
| Bump `sdlc/VERSION` and the CHANGELOG heading | Every release | Release preparer |
| Run `validate` and resolve new warnings | Before each G4 request | Maintainers |
| Confirm the Issues/Project sync dry run shows no outstanding changes | Before G4 and deployment requests | Operator |

All maintenance changes go through `/sdlc-change` or `/sdlc-fix` with the normal gates.
