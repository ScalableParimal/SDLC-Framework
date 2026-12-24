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

To be confirmed in the fix workflow, with a failing test first. Initial reading: the repair
route only accepts invalidations, and a record whose symbol is still uniquely present cannot
reach an invalidation.

## Impact and gate review

- **Affected:** REQ-071 (APICM review workflow); ADR-021 and ADR-026. Accepted records whose
  source symbols moved behind re-exports during the CR-038 split.
- **Current workaround:** the owner accepts the citation refresh. The claim stays true and the
  cited symbol still exists, but the record keeps citing the facade rather than the
  implementing module.
- **Gates:** to be assessed with the fix proposal. A change to the accepted repair route may
  affect the G2 design (ADR-021) and needs owner review before coding.

## Fix and regression test

Pending.
