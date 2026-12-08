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

   Confirm the exit criteria with the user. The default is that all *must* acceptance tests pass,
   there are no open critical or high defects, and coverage is at least the agreed threshold.
3. **Gap analysis.** Find every requirement without a test (`trace`). Propose test tasks
   (`task add --type test --req REQ-x`) and ask before adding them.
   If sync is configured or issue mappings exist, preview these tracker changes with
   `issues sync --dry-run`, show the full plan, and run `issues sync` only after explicit user
   confirmation. If declined, record the sync as pending.
4. **Execute.** Run the full automated suite and any agreed non-functional checks. For manual
   tests, give the user step-by-step scripts and record their results.
5. **Report.** Write `docs/test/test-report-<version>.md` from
   [`templates/test-report.md`](../templates/test-report.md). Use real counts and list every failure,
   skip, and defect. For each failure, ask whether to open a defect through [fix.md](fix.md).
6. Update the evidence on test tasks. Regenerate `docs/pm/traceability.md`. After tracker
   changes, run `issues sync --dry-run` and show the preview; run `issues sync` only after
   explicit user confirmation. If declined, record the sync as pending.
7. Say clearly whether the exit criteria are met. That decision feeds G4 through [review.md](review.md).
