# Workflow: test

1. **Verification tier for framework changes.** For a CR, use
   [`verification-tiers.md`](../core/verification-tiers.md) and its approved CR decision to
   identify the required evidence. Record the tier, rationale, and evidence in the test plan
   and report. Do not use a tier below its rule without the owner's explicit, recorded risk
   acceptance.
2. **Test plan** (once, then kept up to date). Create or update `docs/test/test-plan.md` from
   [`templates/test-plan.md`](../templates/test-plan.md). It covers:
   - scope
   - the levels: unit, integration, end-to-end, and non-functional (performance, security, accessibility)
   - environments and test data
   - entry and exit criteria
   - a mapping of each REQ ID to test cases
   - for changes and fixes, applicable existing suites, their repository paths, proposed
     commands, and the exact requirement and tracker task IDs each suite can verify

   Use the [shared APICM context procedure](apicm-context.md) to find relevant behavior and
   existing test references. Verify each candidate in repository evidence; do not treat missing
   APICM matches as proof that no regression tests are needed.
   Use repository evidence and `cr impact` candidate tests where applicable. Confirm
   coverage from test cases, not file-name or reference matches alone. Leave product test
   files in place and record unmapped requirements or tasks as gaps.
   Confirm the exit criteria with the user. The default is that all *must* acceptance tests pass,
   there are no open critical or high defects, and coverage is at least the agreed threshold.
3. **Gap analysis.** Find every requirement without a test (`trace`). Propose test tasks
   (`task add --type test --req REQ-x`) and ask before adding them.
   If sync is configured or issue mappings exist, preview these tracker changes with
   `issues sync --dry-run`, show the full plan, and run `issues sync` only after explicit user
   confirmation. If declined, record the sync as pending.
4. **Execute.** For product commands, present the exact arguments, directory, platform,
   and effects. Run only at the owner's explicit request and with the applicable current
   session authorization. For a configured command, use `verify run <name>` in the
   owner's terminal. A matching owner grant may avoid a new prompt only when the isolated
   Windows Sandbox and trusted-input checks succeed; otherwise the CLI requires per-run
   authorization. Commands with effects or unknown scope still require fresh authorization.
   Use approved focused checks during implementation, associating them with the active task using
   `verify run <name> --stage focused --task T-00x`. Run the approved release regression only
   once for the completed candidate, outside a task batch and without `--task`, using
   `verify run <name> --stage release`. Release results bind the configured command, candidate
   revision, and relevant inputs; rerun them when any bound input changes. Focused results are
   implementation feedback, not release-regression evidence. Never discover or execute product
   commands automatically. For manual tests, give the user step-by-step
   scripts and record their results. Record existing CI/CD results as external references
   with `evidence add`, including source revision and observed or unverified provenance.
   Links and source-reported results do not count as framework-verified test passes; do not
   fetch raw logs or artifacts.
5. **Report.** Write `docs/test/test-report-<version>.md` from
   [`templates/test-report.md`](../templates/test-report.md). Use real counts and list every failure,
   skip, and defect. Report unrun and unsupported suites separately; do not claim they
   passed. Credit results only to mapped cases and record partial coverage when cases
   fail or are skipped. For each failure, ask whether to open a defect through [fix.md](fix.md).
6. Update the evidence on test tasks. Regenerate `docs/pm/traceability.md`. After tracker
   changes, run `issues sync --dry-run` and show the preview; run `issues sync` only after
   explicit user confirmation. If declined, record the sync as pending.
7. Say clearly whether the exit criteria are met. That decision feeds G4 through [review.md](review.md).
   Keep failed, skipped, unsupported, unrun, stale, and uncovered evidence distinct; do not
   treat a generated gate packet or a focused check as proof that release criteria passed.

## Optional QA toolkit

Offer these steps when they help the tester. Run them on demand in any phase, including when
automatic QA integration is off. To skip a step now, record `qa skip "<step>" --by "<name>"`
and run it later if needed. A skip is not a pass and does not change approved exit criteria.

| Need | On-demand CLI | Evidence boundary |
|---|---|---|
| Design coverage | `qa review`, `qa case`, `qa coverage` | Register criterion IDs explicitly. Full/partial coverage describes case design, not execution. |
| Targets and test data | `qa plan` | Record targets, build, environment, configuration labels, and synthetic or masked data. Leave missing inputs visible. |
| Regression selection | `qa regression plan`, `qa regression list` | Choose smoke, sanity, or full and explain the selection against CR or bug impact candidates. Confirm scope; candidate files are not proof of coverage. |
| Run evidence | `qa run record`, `qa run execute`, `qa run list` | Scope to build, environment, and suites/cases. Manual declarations do not execute tests. Automated runs use existing named verification authorization and are not individual case outcomes. |
| Manual sessions | `qa uat`, `qa explore` | An accepted UAT script is a business declaration, not G4. A completed charter is not a test pass. Keep skipped and later results in the history. |
| Follow-up | `qa quarantine`, `qa metrics`, `qa readiness` | Review expiry and ownership. Quarantined results never count as passes. Use actual counts; show unavailable denominators and evidence separately. |
