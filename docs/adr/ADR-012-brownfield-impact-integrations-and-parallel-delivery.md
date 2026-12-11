# ADR-012: Brownfield impact, integrations and parallel delivery

Status: Accepted for CR-015 G2; supplemented by ADR-013 for CR-016 G2 · Date: 2026-12-10 · Requirements: REQ-053–REQ-055

## Context

CR-015 adds code-impact analysis, links to existing CI/CD evidence, import of selected GitHub
issues, and safe parallel tracker work. The design must preserve source repositories and
pipelines, avoid overstating evidence, and protect existing tracker IDs, audit history and human
approvals. The original CR-015 G1 baseline was BL-008. CR-015's design was approved at G2; the
CR-016 REQ-055 clarification is captured in BL-009 and its event-multiplicity decision is
proposed separately in [ADR-013](ADR-013-preserve-audit-event-multiplicity.md).

The owner selected provider-neutral CI/CD evidence links, guarded tracker reconciliation, and
import of GitHub issues into local work items after preview and confirmation. Decisions address
open questions Q-017 and Q-018 without modifying the hash-bound G1 artifacts.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| CI/CD integration | Provider-neutral links and source metadata; do not fetch | Works with existing providers; no new API permissions or pipeline changes; source status can remain explicitly unverified | Requires a human to inspect and record evidence; link availability is not proof |
| CI/CD integration | Query GitHub Actions via `gh` | Can retrieve current workflow/run state | GitHub-specific; requires API access and freshness/error handling; does not cover other providers |
| Issue import | Import selected issues as local task/bug records after preview and explicit owner mapping | Enables SDLC traceability while preserving the original source identity | Requires an explicit type and optional REQ mapping; imported source is not rewritten automatically |
| Issue import | Store references only | No classification or task creation assumptions | Does not place selected work into the SDLC backlog |
| Parallel state | Replace tracker JSON with a database or central service | Central ID allocation and transactional writes | Adds runtime/service or migration dependencies; conflicts with the local, Git-versioned tracker model |
| Parallel state | Git-aware three-way reconciliation of existing tracker records | Keeps Git and JSON as the source of truth; independent records can merge locally; conflicts can fail closed | More merge and migration tests; some conflicts require explicit human resolution |
| Impact analysis | Automatically infer a complete dependency graph | May identify indirect code relationships | Stack-specific tooling and graph accuracy vary; may execute or require product build steps; risks false certainty |
| Impact analysis | Static, evidence-linked candidate analysis with explicit paths | Read-only, portable, auditable, and honest about uncertainty | Cannot prove complete blast radius; owner confirmation remains necessary |

## Decision

1. Extend `cr impact` with evidence-linked code and test candidates. Use registered requirement
   references, approved CR text, existing source/test references and explicitly supplied
   repository-relative paths. Reject paths outside the repository. Label results as candidates,
   distinguish owner-confirmed impact, report missing evidence, and never claim completeness or
   execute discovered product commands.
2. Store provider-neutral CI/CD references in a CLI-managed
   `.sdlc/external-evidence.json`. Record source/provider, URL, revision, optional run identifier,
   source-reported result, observed/unverified status, recorder/observer, timestamp and related
   CR/task/deployment IDs. Do not fetch logs or artifacts, store credentials, or treat a URL as
   proof. Keep these records distinct from commands run and verified in the current session.
3. Add a read-only-by-default importer for explicitly selected GitHub issues. Preview proposed
   local task/bug details and candidate REQ links; require the owner to confirm type and links
   before applying. Deduplicate using the immutable `owner/repo#number` source identity, stored
   separately from the framework-managed issue mapping. Import itself never writes the source
   issue. Any later adoption or update through `issues sync` requires its own dry-run and
   explicit confirmation.
4. Keep `.sdlc` JSON and `history.jsonl` as the source of truth. Add a Git-aware, three-way
   `state reconcile` operation that previews by default and applies only a fully validated,
   conflict-free result. Merge independent records and disjoint field edits; coalesce identical
   edits. Stop before writing on ID collisions, overlapping edits, deletion/edit conflicts,
   unsupported state, or conflicts in approval scope. Preserve the append-only history and do
   not synthesize, infer, drop, or automatically merge human decisions. Event multiplicity is
   clarified by ADR-013: content equality alone does not establish that two appended records
   are the same occurrence. No automatic ID
   renumbering or reference rewriting is allowed. Resolve ambiguity explicitly through tracker
   operations; leave the worktree untouched if resolution is not supported.
5. Continue using the existing outbound GitHub Project synchronization. Reconciliation and issue
   import make no network writes. Any downstream GitHub write remains a separate previewed,
   explicitly confirmed operation. Human G1–G4 and deployment approval semantics remain unchanged.

## Consequences

- The impact report improves traceability but remains advisory; owners confirm scope and risk.
- CI evidence may come from any provider but is only as trustworthy as its recorded provenance
  and observation. It is not framework-verified merely because a link or reported status exists.
- Import does not mutate external issues or pipelines. Import source identity is separate from
  the managed GitHub mapping so a later outbound sync is explicit and reviewable.
- Existing tracker schemas and IDs remain compatible. Git remains the collaboration mechanism;
  conflicting or unsupported edits block reconciliation rather than silently discarding data.
- Tests must include real temporary Git repositories with two worktrees, append-only history
  preservation including repeated identical event occurrences, approval conflict handling,
  duplicate import attempts, and proof that previews do not write to the tracker or GitHub.
- The design adds no database service, runtime dependency, CI provider integration, or lifecycle
  gate. Implementation and release require fresh G3 planning, tests, G4 review and deployment
  approval.
