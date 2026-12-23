# BUG-014: Successful sync does not resolve prior failed-sync actions

Severity: medium (owner confirmed) | Found in: v1.20.0, Windows (Python version not recorded for the original sync) | Task: T-267 | REQ: REQ-038, REQ-072 | CR: CR-034 (origin), CR-035 (remediation)

## Steps to reproduce

1. Run an authorized GitHub Project sync that partially applies and records a failed sync with pending action IDs.
2. Run a later sync that successfully applies the remaining actions.
3. Inspect `python sdlc/tools/sdlc.py issues pending` and compare the pending record with the later sync's actions.

The original incident is recorded as PS-001. Reproduction against a clean temporary project is not yet confirmed.

## Expected vs actual

Expected: a successful later sync resolves the prior pending actions it actually covers, while leaving any uncovered actions pending.

Actual: the follow-up syncs were reported successful and a later dry-run showed no ordinary actions remaining, but PS-001 still reports 58 pending action IDs and zero resolved IDs.

## Evidence (logs, screenshots)

The local `.sdlc/pending_sync.json` record for PS-001 has `status: pending`, 58 `action_ids`, an empty `resolved_action_ids` list, and no `last_sync_sha256`. No credentials or raw command output are included here.

While creating this bug task, the explicitly approved sync attempt failed with `GitHub did not return issue IDs for T-267 or REQ-038` and recorded PS-002 with five pending action IDs. A subsequent dry-run found the created task issue as #429 and proposed linking it under #127 and setting five Project fields. After those actions were applied in an explicitly approved successful recovery sync, PS-002 still had five pending action IDs and zero resolved IDs, while a fresh dry-run showed no ordinary actions remaining. This reproduces the unresolved-pending behavior through the actual sync workflow. PS-001 also remains pending with 58 unresolved action IDs.

During G3 planning, the approved M81 sync also partially applied and failed with `Cannot sync M81 to GitHub Project: its issue ID is unavailable`, recording PS-003 with three action IDs. An explicitly approved recovery sync then applied the remaining three Project-field writes successfully; a fresh dry-run was clean, but PS-003 still has three unresolved action IDs. PS-001, PS-002, and PS-003 therefore remain pending.

## Root cause

Confirmed: when `cmd_issues_sync` catches a partial-apply error, it records IDs for every action attempted so far, including actions that may already have succeeded. A later successful sync contains only the actions still present in its fresh diff. `resolve_pending_syncs()` resolves only the intersection of those later action IDs with the pending IDs. Actions already applied before the failure disappear from the fresh diff, so their pending IDs can never intersect and remain pending indefinitely.

The BUG-014 incident reproduced this sequence: PS-002 recorded five actions before the sync failed; the approved recovery sync applied the remaining link and Project-field actions successfully; PS-002 still retained all five IDs, and a fresh dry-run had no actions. This matches the earlier PS-001 symptom.

## Impact and gate review

- Potentially affected requirements: REQ-038 and REQ-072, covering GitHub sync and pending-action governance.
- Affected design: ADR-025's pending-sync resolution decision.
- Observed impact: the audit record remains pending despite later successful syncs and a clean ordinary dry-run. This makes reconciliation status unclear; it does not establish that GitHub changes were lost or duplicated.
- G1 impact: affected because CR-035 is classified requirement-neutral and must be included in a human-approved G1 baseline without inventing requirement revisions.
- G2 impact: ADR-025's pending-sync resolution decision is implicated. Review whether the approved design needs revision before changing how partial-apply outcomes are recorded or reconciled.
- G3 impact: T-267 was added after the approved delivery plan. Add the scoped fix and regression test to the plan and obtain required gate approval before implementation.
- CR impact: `cr impact CR-034` refused to record the assessment because the approved CR document hash no longer matches; the CLI requires a new CR. The local CR-034 document has no uncommitted changes. A new CR has not been created.
- Proposed fix: record per-action outcomes and minimal action descriptors; resolve a pending action only after read-only verification that GitHub matches its intended postcondition. Failed, uncertain, or unverifiable actions remain pending with a reason. Do not auto-resolve legacy PS-001/PS-002 from action hashes alone; retain them pending if their intended state cannot be safely reconstructed. Writes still require a fresh preview and per-run authorization.
- Regression test: simulate an early successful action followed by a partial-apply failure; verify recovery resolves only an action whose remote postcondition is confirmed, leaves an unknown action pending, and performs no writes during verification.
- Effort and implementation risk: unestimated. The verification must be precise enough to avoid falsely resolving an action when external state or its intended postcondition is uncertain.

## Fix and regression test

Not implemented. The confirmed reproduction, proposed change, and regression-test scope require G2/G3 review before coding.
