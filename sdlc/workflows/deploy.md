# Workflow: deploy

Precondition: `gate check G4` exits 0. Deployment is always human-approved, once per environment.

1. **Confirm the target.** Ask for the environment (dev, staging, or production), the version, the
   deployment method (from the ADRs), the required credentials (never ask the user to paste
   secrets into chat), the maintenance window, and the rollback expectations.
2. **Plan.** Write `docs/release/deployment-plan-<version>.md` from
   [`templates/deployment-plan.md`](../templates/deployment-plan.md). Include:
   - prerequisites
   - requirements covered and the baseline to be verified from the tracker
   - exact commands or pipeline steps
   - the smoke tests
   - monitoring checks
   - the rollback steps
   - the communication plan

   Also write `docs/release/release-notes-<version>.md` from
   [`templates/release-notes.md`](../templates/release-notes.md).
   Before `deploy request`, run `issues sync --dry-run` when sync is configured or issue mappings
   exist. List non-zero `created`, `updated`, `closed`, `reopened`, and `linked` counts as
   outstanding in deployment readiness. Show the full preview and run `issues sync` only after
   explicit user confirmation. If declined or sync fails, record the sync as pending; outstanding
   sync does not by itself block the deployment request.
3. **Request approval:**

   ```
   python sdlc/tools/sdlc.py deploy request --env <env> --version <version> --plan docs/release/deployment-plan-<version>.md
   ```

   Optional QA readiness uses `--qa-build`, `--qa-environment`, and `--qa-plan` for the
   evidence scope; the QA environment need not be the deployment target. Only owner-selected
   strict checks for the `deployment` boundary can refuse this request. Where none are
   selected for deployment, `--skip-qa --qa-by "<name>"` omits advisory QA for this request.
   Record skips as skips and review evidence later with `qa readiness`. These checks do not
   approve a deployment or change `deploy check`.

   The tracker records the latest approved requirement baseline on the deployment request and
   reports pending requirement changes. Review those warnings and confirm the recorded baseline
   with `deploy list` before execution. Do not infer a baseline for an older, unlinked release.
   After deployment tracker records change, run `issues sync --dry-run` and show the preview.
   Run `issues sync` only after explicit user confirmation. If declined, record the sync as pending.

   Ask the user to review the plan and run
   `python sdlc/tools/sdlc.py deploy approve D-00x --by "<name>"` themselves.
   If GitHub approval evidence is on (`github-approvals status`), the request records the HEAD
   commit as the candidate revision (and is refused without one). The approver first approves the
   GitHub environment for a workflow run of that exact commit, then adds `--github-run <run-id>`.
   Approval is refused if the run, commit, environment or approver login does not match.
4. **Execute** only after `python sdlc/tools/sdlc.py deploy check D-00x` exits 0. Run the steps
   exactly as planned and stop at the first failure. When a step fails, report it, propose a
   rollback or fix, and wait for the user's decision.
5. **Verify** by running the smoke tests and health checks, then record the outcome:

   ```
   python sdlc/tools/sdlc.py deploy record D-00x --result succeeded --evidence "smoke tests 6/6 passed; /health 200"
   ```

6. For production, after success, run `phase operations` and suggest a stakeholder update
   through [docs.md](docs.md).

Promote one environment at a time: dev → staging → production. Each environment gets its own
deployment request and approval.

### Retire an unused approval after a replacement succeeds (REQ-070)

Use `deploy list` to identify an unused approved source and a later successful replacement for
the same version and environment. Do not execute the old request or record a failure or
rollback to clear it. Ask the human decision maker to run this command themselves:

```text
python sdlc/tools/sdlc.py deploy supersede <source-id> --replacement <replacement-id> --by "<name>" --reason "<reason>"
```

The human reviews both records and types `SUPERSEDE <source-id> WITH <replacement-id>`.
Supersession records a local tracker decision, not a deployment; it must not change a release,
tag, or environment. Afterward, use `deploy list` to confirm the replacement link,
`deploy check <source-id>` to confirm refusal, and `validate` to check the audit trail.
If the tracker cannot establish request order or reports an audit error, stop and report it.
Do not edit tracker state or repeat a deployment to clear a warning.

### GitHub Actions

If deployment runs through GitHub Actions, generate the workflow from the approved plan, and
protect staging and production with GitHub **environments** that have required reviewers. That
way the tracker approval is matched by an approval inside GitHub. See
[`templates/ci/README.md`](../templates/ci/README.md).
