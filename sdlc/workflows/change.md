# Workflow: change request

Use this workflow for new features, or for changes to requirements that are already baselined.

1. **Capture.** Ask what is changing, why, who requested it, and how urgent it is. Create
   `docs/requirements/changes/CR-NNN-<slug>.md` from
   [`templates/change-request.md`](../templates/change-request.md).
2. **Impact analysis.** Identify everything the change touches:
   - affected REQ IDs
   - design components and ADRs
   - tasks (done and open)
   - tests
   - deployed environments
   - effort, schedule, and risk impact

   Present the analysis with options, for example: do it now, defer it, or do a reduced scope.
3. **Decision.** The user decides. Record the decision in the CR.
   - If the change is rejected or deferred, stop here.
4. **Update the baseline:**
   - Use `req add` or `req update` (these become `change-pending`), and update `srs.md`.
   - Update `architecture.md` and add an ADR if the design changes.
   - Add or adjust tasks (`task add --type change --req REQ-x`).
5. **Re-approve.** Request G1 again with the CR as an artifact. If the design or plan changed,
   request G2 and G3 again after G1 is approved. The human approves each gate.
6. Continue with [implement.md](implement.md) for the new tasks. Re-run [test.md](test.md) and
   [review.md](review.md) before the next release.
