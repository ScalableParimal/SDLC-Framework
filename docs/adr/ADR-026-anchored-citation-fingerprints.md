# ADR-026: Anchored citation fingerprints

Status: Proposed for CR-033 G2 | Date: 2026-12-23 | Requirements: REQ-071

## Context

CR-033 extends REQ-071 so a citation may identify a named symbol or section and only a
change to that anchored content invalidates the citation. Unanchored citations retain
whole-file behavior. Invalidation proposals identify the changed anchor or line range and
whether the anchor still exists, without including source text. The owner selected a dedicated
ADR because this introduces a distinct evidence-identity model (D-017).

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Stable symbol/section locator plus a hash of the anchored text | A line move alone does not invalidate unchanged content; diagnostics can report the current range | Requires deterministic anchor resolution and explicit handling of missing or ambiguous anchors |
| Line-range locator plus a hash of the selected text | Simple to implement and explain | Inserting or moving lines changes identity even when the anchored content is unchanged |
| Parser-normalized syntax fingerprint | Can ignore some formatting-only edits | Depends on language-specific parsers and normalization rules; may omit meaningful comments or documentation |

## Decision

1. An anchored citation identifies a repository-relative path, anchor kind (`symbol` or
   `section`), and stable locator such as a qualified symbol name or section path. Its line
   range is diagnostic metadata and is not part of the locator.
2. Fingerprint the resolved anchored text, not the containing file. Resolve an anchor by its
   stable locator; when it moves without a content change, update its diagnostic line range
   without invalidating the citation.
3. If the anchored text changes, invalidate that citation and report the changed anchor and
   line range. If the anchor is missing or ambiguous, invalidate it and report whether it still
   exists or could be resolved uniquely; do not silently downgrade an explicitly anchored
   citation to whole-file behavior.
4. Citations without an anchor continue to use the existing whole-file fingerprint behavior.
   Create an anchored citation only when a deterministic resolver is available. If an existing
   anchored citation later becomes unsupported, missing, or ambiguous, keep it explicitly
   invalid rather than downgrading it to whole-file behavior.
5. Invalidation proposals contain anchor/line-range diagnostics and existence status, never
   copied source text. Accepted records remain unchanged until an owner or delegate accepts a
   proposal under the existing review workflow.

This design is proposed for G2 review. It does not authorize implementation; an updated G3
plan and human G3 approval are required first.

## Consequences

- Anchor extraction and resolution must be deterministic and distinguish missing from ambiguous
  anchors. A citation created without a supported anchor remains unanchored and retains
  whole-file behavior; an existing unresolved anchor is not silently downgraded.
- Tests must show that line movement alone preserves an unchanged anchored citation, content
  changes invalidate only the relevant citation, and missing or ambiguous anchors remain
  explicitly invalid rather than appearing current.
- Existing citations without anchor metadata require no migration and retain whole-file
  invalidation semantics.
- The ADR defines identity and invalidation boundaries; [ADR-021](./ADR-021-versioned-product-knowledge-and-local-retrieval.md)
  remains responsible for accepted records and the local retrieval index, while
  [ADR-022](./ADR-022-opt-in-shared-apicm-workflow-integration.md) covers workflow integration.
