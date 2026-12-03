# Workflow: test

1. **Test plan** (once, then kept up to date). Create or update `docs/test/test-plan.md` from
   [`templates/test-plan.md`](../templates/test-plan.md). It covers:
   - scope
   - the levels: unit, integration, end-to-end, and non-functional (performance, security, accessibility)
   - environments and test data
   - entry and exit criteria
   - a mapping of each REQ ID to test cases

   Confirm the exit criteria with the user. The default is that all *must* acceptance tests pass,
   there are no open critical or high defects, and coverage is at least the agreed threshold.
2. **Gap analysis.** Find every requirement without a test (`trace`). Propose test tasks
   (`task add --type test --req REQ-x`) and ask before adding them.
3. **Execute.** Run the full automated suite and any agreed non-functional checks. For manual
   tests, give the user step-by-step scripts and record their results.
4. **Report.** Write `docs/test/test-report-<version>.md` from
   [`templates/test-report.md`](../templates/test-report.md). Use real counts and list every failure,
   skip, and defect. For each failure, ask whether to open a defect through [fix.md](fix.md).
5. Update the evidence on test tasks. Regenerate `docs/pm/traceability.md`.
6. Say clearly whether the exit criteria are met. That decision feeds G4 through [review.md](review.md).
