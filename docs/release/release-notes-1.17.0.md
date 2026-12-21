# Release notes - v1.17.0

Requirement baseline: BL-022.

## Highlights

APICM adds optional, local product knowledge and task-specific context retrieval to existing
SDLC workflows. It is disabled by default and does not replace approved requirements, direct
source/test verification, or human decisions.

## New features (REQ-071)

- Add local repository inventory and versioned, evidence-cited product-knowledge records.
- Add incremental, per-worktree indexing using FTS5 or a deterministic standard-library fallback.
- Retrieve ranked, cited context for a task with explicit omissions, approximate size estimates,
  freshness indicators, and a path-only fallback when accepted records are unavailable.
- Identify relationship-based impact candidates and propose local knowledge updates for
  owner/delegate review.
- Preserve opt-in, local-only processing and avoid executing repository content.

## Changes (CR-029, REQ-071)

NFR-04 is deferred from initial-release acceptance under CR-029. Its original 10-task benchmark
and thresholds remain in M66 for follow-up. No token-savings claim is made for this release.

## Fixes (BUG-012, BUG-013)

- Invalidate revision-only APICM evidence when a clean index rebuild cannot verify it against
  the current local Git revision.
- Retry context retrieval once after a transient SQLite lock, then fall back to path-only
  results if the lock persists.

## Known issues

- Context retrieval was tested across CLI processes. Reuse across real Copilot agent sessions
  remains unverified and is planned for the first product-repository pilot.
- NFR-04 has not been measured with a model tokenizer. The historical byte-based estimate did
  not meet its target and is not evidence of token savings.
- Validation reports legacy baseline-link warnings for D-001 and D-002.

## Upgrade / migration notes

No runtime dependency or tracker migration is introduced. APICM remains disabled by default.
