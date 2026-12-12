# Release notes - v1.9.0 (candidate; not released)

Requirement baseline: BL-009 includes the approved CR-016 clarification; no deployment record
exists, so no deployment baseline is linked.

## Highlights

- Add evidence-linked code-impact candidates and explicit-path analysis for brownfield changes.
- Record existing CI/CD references with source revision and observed/unverified provenance,
  without fetching source logs or artifacts.
- Preview selected GitHub issue imports and reconcile parallel tracker changes while preserving
  source identities, stable IDs, every append-only audit-event occurrence, and human decisions.

## New features (REQ IDs)

- **REQ-053:** Extend read-only `cr impact` with evidence-linked code and test candidates,
  explicit repository-relative paths, and missing-scope reporting.
- **REQ-054:** Add metadata-only external CI/CD evidence references and preview-first,
  idempotent imports of explicitly selected GitHub issues.
- **REQ-055:** Add preview-first `state reconcile` for conflict-safe three-way Git tracker
  reconciliation, preserving the common history prefix once and every appended event occurrence,
  including identical records, while blocking ambiguous decisions.

## Changes

- Update change, fix, implementation, and test workflows with CR-015 integration and
  reconciliation safeguards.
- Keep adopter product files, CI pipelines, and lifecycle approval semantics unchanged.

## Fixes (BUG IDs)

- **BUG-008:** Preserve repeated identical audit-event occurrences during reconciliation across
  branches; keep the shared prefix once and retain existing approval-conflict safeguards.
- **BUG-009:** Make merge-conflict tests independent of developer Git identity and assert that
  the expected conflicted merge state was created.

## Verification and known issues

- Post-CR-016 tracker suite: 128 tests passed; focused reconciliation suites: 8 passed; adopted-
  product/two-worktree walkthrough: 1 passed; documentation suite: 14 passed.
- `validate` exits 0 with the existing D-001/D-002 legacy baseline-link warnings; traceability was
  regenerated and `git diff --check` was clean.
- The GitHub Project sync dry run is clean. Hosted governance passed on candidate commit
  `5c2cad2c932240fa459bb6349d50657eef127d00` (run 48976535202, EV-003); a fresh G4 decision
  remains outstanding. Later readiness documentation/evidence edits are not hosted-tested.
- GitHub Actions attempts 2 and 3 on candidate commit
  `37870805a2aec02a8e1d0d9169d535bf06114038` reported a Tracker self-test failure. BUG-009
  identified and fixed the local Git-identity dependency; all 235 CI discovery tests pass locally
  under Windows Python 3.12 with Git identity unset. Hosted run 48822858758 passed on the fix
  commit; EV-002 records the observed result. Raw logs from the earlier failed run were not
  fetched, so its exact error is not independently confirmed. This candidate is not G4-approved
  or released.
- The recorded older G4 approval does not cover CR-016; obtain a fresh G4 decision after hosted
  governance CI passes on the final reviewed commit.
- No live GitHub issue request, configured product command, or product test suite was run for
  the isolated walkthrough.

## Upgrade / migration notes

- The changes are additive; no database, adopter runtime service, or product source migration is
  introduced.
- Existing tracker IDs and append-only history remain the source of truth.
- This candidate does not authorize G4 approval, a deployment request, tag creation, or
  publication.
