# BUG-012: Detect revision-only evidence changes after a clean index rebuild

Severity: high | Found in: PR #346, commit `e160c96594f2109c30907a1f97dfc80955fbcbbc`, Windows/Python 3.14 | Task: T-210 | REQ: REQ-071

## Steps to reproduce

1. Create an accepted APICM record whose evidence citation has a `revision` value but no `fingerprint`.
2. Index the record and its cited source file.
3. Change the cited source file, remove the local APICM index to simulate a fresh checkout, and rebuild the index.
4. Search for the record's claim.

## Expected vs actual

Expected: revision-only evidence is verified against the current source revision, or the record is explicitly marked stale/unknown when that verification is not possible. It must not be presented as current without provenance validation.

Actual: the clean rebuild reports zero invalidated records and search returns the record with `freshness: current`, although the cited source changed.

## Evidence (logs, screenshots)

An isolated temporary fixture on Windows/Python 3.14 reproduced the behavior: `fresh_rebuild_invalidated=0`, `retrieved=1`, and `freshness=current`. No repository source excerpts or sensitive values were used in the fixture.

## Root cause

`apicm.validate_record` accepts either a non-empty evidence `revision` or `fingerprint`. `apicm_index._evidence_snapshot` computed the current file hash, but compared it only when the citation contained a `sha256:` fingerprint. A new local index had no prior hash to compare, and the revision value was not checked against the current checkout or evidence content.

## Impact and gate review

- Affected requirement: REQ-071, especially FR-07 freshness validation and FR-03 evidence provenance.
- Affected design: ADR-021, versioned product knowledge and local retrieval.
- Affected code and tests: `sdlc/tools/apicm.py`, `sdlc/tools/apicm_index.py`, and `sdlc/tools/test_apicm.py`.
- Environment: local, clean-cache/rebuild path; observed in an isolated test fixture. No production deployment impact is known.
- Effort and risk: bounded APICM indexing fix plus a revision-only clean-rebuild regression test. Risk is stale product knowledge being surfaced as current after cloning or cache loss.
- Gate review: G1-G3 artifacts and G4 approval predate this discovered defect. This fix does not intentionally change approved requirement or architecture semantics; assess affected risk before reusing approvals. Keep the existing PR draft until the finding is resolved and verification is recorded.

## Fix and regression test

Implemented locally in `sdlc/tools/apicm_index.py`: on first indexing or when the accepted record changes, revision-only citations are resolved against the local Git blob and compared with current file content. Missing revisions, unavailable blobs, or mismatches invalidate the index record; raw source content is not persisted. Text line endings are normalized for this comparison so a Windows checkout does not appear changed solely due to CRLF conversion.

Regression test: `ApicmRepositoryTest.test_req_071_revision_only_evidence_is_not_current_after_clean_rebuild` verifies matching content is retrievable, then changes the cited file, removes the cache, rebuilds, and confirms the record is invalidated and no longer searchable. Focused test and APICM suite passed locally; hosted checks and final task acceptance remain pending.
