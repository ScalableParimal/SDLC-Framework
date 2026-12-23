# ADR-021: Versioned product knowledge and local retrieval

Status: Proposed for CR-033 G2 | Date: 2026-12-23 | Requirements: REQ-071

## Context

REQ-071 requires persistent, structured product knowledge with evidence and revision
provenance, plus ranked task-specific retrieval and incremental refresh. The approved scope
requires local processing and versioned reviewed records/citations, but explicitly excludes
versioning raw source or the rebuildable index. Existing framework state is local JSON with an
append-only audit log; no product knowledge index was identified. CR-033's anchored-citation
identity and fingerprint rules are defined separately in [ADR-026](./ADR-026-anchored-citation-fingerprints.md);
this ADR continues to govern accepted records and the local retrieval index.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Versioned JSON records with a rebuildable local SQLite FTS5 index | Structured reviewable records, standard-library storage, local ranking, and no service dependency | FTS5 support varies by Python build; cache invalidation and fallback require tests |
| Versioned Markdown records with in-memory standard-library search | Human-readable and portable; minimal cache management | Weaker structured validation and ranking; may require repeated full scans |
| Hosted vector or graph service | Potentially stronger semantic retrieval and traversal | Adds hosting, credentials, network/data exposure, operational cost, and model/service coupling outside the approved local-first scope |

## Decision

1. Store accepted product-knowledge records as version-controlled JSON under
   `docs/product-knowledge/records/`. Records contain stable IDs, claims, relationships,
   requirement/ADR links, evidence citations, source revision/fingerprint, and distinct
   certainty, freshness, verification, and accepted-review metadata. Proposed updates remain
   local proposals until accepted; rejected and superseded proposal state never enters the
   accepted record.
2. Do not copy raw source code, source snippets, or a derived search index into version control.
   At retrieval time, read only bounded excerpts from eligible cited files when they are needed.
3. Use a disposable per-worktree SQLite FTS5 index under `.sdlc/cache/apicm/`, excluded from Git.
   Index accepted record text and metadata, not raw source. Bind it to the worktree, revision and
   dirty-file fingerprints, eligibility policy, schema, and index version.
4. Probe FTS5 availability. When unavailable, use deterministic standard-library lexical and
   relationship search, disclose the fallback mode, and return explicit errors for unusable or
   stale results rather than an empty success.
5. Invalidate citations and index entries for modified, renamed, deleted, excluded, or
   policy-affected evidence. Recompute the invalidation on refresh instead of carrying a prior
   error forward: when the evidence matches the accepted record again, clear the local cache
   invalidation and supersede its obsolete pending proposals with a reason. Do not modify the
   accepted record. If evidence remains changed, keep at most one current pending proposal per
   record; refresh updates the current candidate or supersedes older duplicates in the local
   cache. Anchored citation identity and anchor-level invalidation follow ADR-026. A clean
   rebuild and incremental refresh for the same revision and configuration must be equivalent.
6. Keep reconstructed observations and inferences separate from the authoritative requirement
   register. Accepted product knowledge does not alter approved requirements or lifecycle state.
7. Represent citation-only refresh as a proposal that changes citation metadata (path, symbol or
   line, source revision, and fingerprint) while leaving the claim unchanged. Do not persist
   source excerpts in proposals. The configured owner or delegate may review included
   citation-only proposals together through one batch confirmation; allow exclusions and
   recheck each record hash and current evidence fingerprint before applying. Refuse and report
   any item whose record or evidence changed after preview. Other proposal types retain the
   existing individual review path.

## Consequences

- Reviewed knowledge is portable, diffable, and available in a fresh checkout; the local index
  can be rebuilt without session history.
- The FTS5 path and fallback need Windows/Linux Python 3.10+ verification, and the fallback
  must meet retrieval acceptance criteria rather than silently degrading quality.
- Cache exclusion, per-worktree isolation, path containment, and sensitive-content filtering
  are required implementation and test concerns.
- Reconciliation and deduplication affect only disposable cache proposals. Citation-only batch
  review reduces repeated prompts without granting unattended authority to change accepted
  records; stale batch items remain visible as refused, not accepted.
- Hosted semantic search is not part of this design. Any later proposal requires measured
  evidence of a retrieval gap and separate review of privacy, cost, and operational impact.

## BUG-013 proposed amendment (pending G2 review)

A concurrent retrieval probe observed a transient SQLite `database is locked` error during
index refresh. The proposed mitigation is one bounded retry for that transient lock before using
the existing explicit path-only fallback. If retrieval remains unavailable, the result must
remain labelled as degraded and must not be presented as accepted-record context. This changes
the assessed concurrency risk, not the local-index architecture or requirement wording; no
implementation is authorized until the affected G2 and G3 reviews are approved.
