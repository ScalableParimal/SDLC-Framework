# Workflow: change request

Use this workflow for new features, or for changes to requirements that are already baselined.

1. **Capture.** Ask what is changing, why, who requested it, and how urgent it is. Register it
   with `cr add --title "<title>" --requester "<name>" --reason "<why>" --req REQ-xxx` (repeat
   `--req` for each requirement, including a planned ID for an addition). Create the Markdown
   document at the path printed by the tracker from [`templates/change-request.md`](../templates/change-request.md).
2. **Impact analysis.** Identify everything the change touches:
   - affected REQ IDs
   - design components and ADRs
   - tasks (done and open)
   - tests
   - deployed environments
   - effort, schedule, and risk impact

   For framework changes, select a proposed verification tier using
   [`verification-tiers.md`](../core/verification-tiers.md). Record the tier, trigger,
   rationale, and required evidence in the CR. Do not propose a tier below its rule unless the
   owner explicitly accepts and records the risk.

   Start with `cr impact CR-xxx`. Treat reference matches as candidates, check for indirect
   impacts, and present options, effort, and risks in the CR.
3. **Decision.** Pause before edits. In their terminal, the stakeholder runs
   `python sdlc/tools/sdlc.py cr approve CR-xxx --by "<name>"` or
   `python sdlc/tools/sdlc.py cr reject CR-xxx --by "<name>" --note "<why>"`.
   If rejected or deferred, stop. Do not edit the approved CR document; its hash is checked
   when applying changes. Read the decision and approver from the tracker. The owner reviews
   the proposed verification tier and any risk acceptance as part of the CR decision.
4. **Update the baseline:**
   - Use `req add --id REQ-xxx --cr CR-xxx` or `req update REQ-xxx --cr CR-xxx` with the
     actual changes, then update the SRS. Use `--status removed` for retirement and
     `--replace-acceptance` to replace acceptance criteria. Use `--area "<area>"` to set or
     change a subject area under the same CR authorization rules. `req history REQ-xxx` shows changes.
   - Do not put current approval or pending status in the SRS header. Record status at
     submission in revision history and use the tracker/baseline manifest for decisions.
   - Update `architecture.md` and add an ADR if the design changes.
   - If the approved change alters the stack, architecture boundaries, or coding conventions,
     include an update to `.github/instructions/product.instructions.md` in the delivery plan.
     Apply it only from the approved baseline and G2 design; keep source citations current and do
     not add commands that have not been verified. When an approved UX change alters frontend
     rules, update `frontend.instructions.md` only for an enabled, approved UX scope.
   - Identify affected delivery, test, and proposal artifacts without starting implementation
     planning. If planning is needed, do it only after the updated G1 is approved.
   - A CR imported with `cr import` is historical traceability only; it never authorizes these
     edits. Use a currently approved CR for requirement changes.
   - If a GitHub Project target is configured or issue mappings exist, run
     `issues sync --dry-run` after tracker changes and show the full preview. Run `issues sync`
     only after explicit user confirmation. If declined, record the sync as pending. Reconcile
     the approved G1 status change the same way after the gate is approved.
5. **Re-approve.** Request G1 again with the revised SRS and related evidence. The tracker
   includes the registers and fully applied CR documents. Partially applied CRs prevent
   re-baselining. Linked tasks pause until the CR is baselined. After G1, re-request any affected
   G2/G3 gates in order and create or adjust the new plan. The human approves each gate.
6. Continue with [implement.md](implement.md) for the new tasks. Re-run [test.md](test.md) and
   [review.md](review.md) before the next release.
