# BUG-015: APICM cannot retarget a record whose cited symbol moved behind a re-export

Severity: low (proposed; owner confirmation pending) | Found in: v1.25.0, Windows/Python 3.14 | Task: T-298 | REQ: REQ-071

## Steps to reproduce

1. Accept a record that cites a source symbol by whole-file fingerprint, for example
   `PK-UX-REFERENCES-OFFLINE`, which cites `cmd_ux_reference_add` in `sdlc/tools/sdlc.py`.
2. Move the implementation to another module and keep a re-export of the name in the original
   file. This happened in the CR-038 M1 CLI split, where the code moved to
   `sdlc/tools/sdlc_cli/ux_workflow.py`.
3. Run `python sdlc/tools/sdlc.py apicm refresh`. Refresh creates a `citation-refresh` proposal
   because the symbol name still appears exactly once in the original file.
4. Write a draft record that keeps the record ID and claim, and cites the new module with a symbol
   anchor.
5. Run `apicm proposal repair <citation-refresh-id> --record <draft> --by "<owner>"`.
6. Run `apicm proposal create --record <draft> --by "<owner>"`.

## Expected vs actual

- **Expected:** the owner or a delegate can propose corrected citations for an existing record,
  for example retargeting it to the module that now implements the behavior, and review them
  through the normal accept path.
- **Actual, step 5:** `error: APICM repair requires a pending invalidation proposal.`
- **Actual, step 6:** `error: APICM record ID already exists: PK-UX-REFERENCES-OFFLINE.`
- **Actual, refresh:** never creates an untyped invalidation for such a record. A citation-refresh
  candidate marks the record as handled before the deferred and existing-proposal checks, so the
  invalidation path skips it even after a deferral or rejection.

## Evidence (logs, screenshots)

- Both refusals were observed on 2026-12-24 against HEAD `417eaa1`. Neither refused command
  created a proposal, and the pending proposal count stayed at 26.
- `sdlc/tools/apicm_index.py`:
  - `create_repair_proposal` requires `status == "pending"` and no `type` on the source proposal.
  - `_create_invalidation_proposals` adds the record to `citation_record_ids` before the
    deferred-match and existing-ID checks, and the invalidation loop skips those records.

## Root cause

Confirmed with a failing test (`ApicmRepositoryTest.test_req_071_bug_015_repair_retargets_record_with_pending_citation_refresh`,
which failed with `error: APICM repair requires a pending invalidation proposal.`).

1. `create_repair_proposal` and the repair acceptance path in `sdlc/tools/apicm_index.py` only
   accepted an untyped invalidation as the source proposal. REQ-071 FR-06 allows a repair for any
   invalidated record, and a record with a pending `citation-refresh` proposal is invalidated
   (`apicm report` shows it as invalid). ADR-029 also expects repair proposals for records that
   cite moved `sdlc.py` symbols.
2. Found during the fix: `_create_invalidation_proposals` treated a pending repair as a duplicate
   of its own source proposal, so any later `apicm refresh` (including the one run when a code
   task moves to review) superseded the repair before it could be accepted. This affected
   invalidation-sourced repairs too.
3. Found during the fix: the CR-038 split guard
   `CliSplitRegressionTest.test_req_079_existing_test_changes_are_patch_targets_only` bounded its
   diff with tag `v1.22.0`, which was never created (v1.22.0–v1.24.0 shipped inside v1.25.0). It
   therefore compared against the working tree and refused any later edit to an existing test file.

## Impact and gate review

- **Affected:** REQ-071 (APICM review workflow) and REQ-079 (split guard test only). One component
  (`apicm_index.py`) plus test code. No requirement, ADR or plan change: the fix implements the
  approved FR-06 repair behaviour and the ADR-029 expectation.
- **Workaround used before the fix:** the owner accepted the citation refresh for
  `PK-UX-REFERENCES-OFFLINE`; it still cites the `sdlc.py` re-export. Because that record is now
  current, it can only be retargeted after its next invalidation or citation refresh.
- **Gates:** no gate re-request is needed for the fix itself; it ships through the normal G4 and
  deployment path.

## Fix and regression test

- `apicm_index.py`: `REPAIR_SOURCE_TYPES` allows a pending invalidation or citation-refresh
  proposal as a repair source on creation and acceptance; `_repairs_source` keeps a pending repair
  when refresh keeps its source proposal.
- `test_cli_split.py`: the guard uses the M1 split commit `b940b43` as its end bound when the
  `v1.22.0` tag is absent, and skips if that commit is not in the clone.
- Regression tests: `ApicmRepositoryTest.test_req_071_bug_015_repair_retargets_record_with_pending_citation_refresh`
  (new), and a refresh-survival assertion added to
  `ApicmRepositoryTest.test_req_071_repair_acceptance_refuses_changed_accepted_record`.
