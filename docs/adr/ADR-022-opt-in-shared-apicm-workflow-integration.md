# ADR-022: Opt-in shared APICM workflow integration

Status: Proposed for CR-033 G2 | Date: 2026-12-23 | Requirements: REQ-071

## Context

REQ-071 requires one reusable retrieval interface for brownfield adoption, change/fix,
implementation, and test/review workflows, while preserving existing behavior when APICM is
disabled, unavailable, or insufficient. The framework already routes agent work through shared
workflow documents and an argparse CLI. Duplicating retrieval logic inside individual agent
prompts would create inconsistent context and maintenance paths. CR-033's anchored-citation
identity rules are defined in [ADR-026](./ADR-026-anchored-citation-fingerprints.md).

## Options considered

| Option | Pros | Cons |
|---|---|---|
| One shared Python interface and CLI, explicitly integrated at agreed workflow checkpoints; opt-in per repository | Reuses the existing CLI/workflow boundary, centralizes policy and retrieval, and preserves disabled behavior | Adds a CLI surface and requires careful checkpoint placement |
| Separate retrieval instructions or scripts per agent | Allows agent-specific customization | Duplicates eligibility, ranking, provenance, and safety rules; results can diverge |
| Automatic retrieval for all projects and every agent turn | Lowest invocation friction | Violates opt-in compatibility, adds implicit context and token use, and can retrieve unrelated or sensitive material |

## Decision

1. Implement one reusable Python interface and expose human/workflow operations through an
   `apicm` subcommand family on the existing `sdlc.py` argparse entry point. Keep repository
   analysis and indexing logic in a focused APICM module rather than duplicating it in prompts
   or expanding tracker logic.
2. Keep APICM disabled unless explicitly enabled for a repository through a CLI-managed
   project setting. An absent setting is disabled and remains backward-compatible with existing
   projects.
3. When enabled, call the shared interface at defined checkpoints in the agreed adoption,
   change/fix, implementation, and test/review workflows. Retrieval accepts a task brief and
   context budget and returns ranked records, relevant source/test references, provenance,
   match rationale, freshness, coverage gaps, and truncation state.
4. At the existing review checkpoint, detect eligible evidence changes and present a focused
   knowledge proposal. Refresh reconciles evidence that again matches an accepted record and
   supersedes obsolete or duplicate pending proposals in the disposable local cache, without
   modifying accepted records. Keep at most one pending proposal per record.
5. Present citation-only updates for unchanged claims as proposals containing the changed
   citation metadata, not copied source excerpts. A configured owner or delegate may include
   multiple citation-only proposals in one batch review, exclude items, and confirm the batch
   once. Recheck each included record hash and evidence fingerprint before writing; refuse and
   report stale items. Record reviewer and source revision for each accepted update. Rejection
   leaves accepted records unchanged. This is a knowledge-review action, not a lifecycle gate.
6. Continue the existing repository-investigation path when APICM is disabled, unavailable,
   stale, or insufficient. Report the limitation explicitly; do not silently substitute empty
   or stale context.
7. Reuse the framework's local human-review convention for configured reviewer names and
   explicit CLI acceptance. This records the actor's assertion but does not claim cryptographic
   identity verification.
8. Do not add a separate orchestrator, hosted service, automatic all-project enablement, or
   product-command execution.
9. At the review checkpoint, expose the freshness and pending-proposal summary required by
   CR-033 when APICM is enabled. Show the same informational summary in `status` and G4
   release-readiness evidence; it never blocks task transitions, gate requests, or deployments.
   Resolve citations using the anchor identity rules in ADR-026.

## Consequences

- Agent workflows share one source of retrieval and safety behavior, and legacy projects retain
  their current flow until an owner opts in.
- Workflow changes must be reviewed together with the common interface; a prompt-only
  integration is insufficient.
- Owner/delegate configuration and named acceptance provide an auditable decision trail but
  rely on the existing human-controlled terminal, not an identity provider.
- Repeated refreshes do not grow the pending queue for the same record; evidence recovery can
  clear only local invalidation/proposal state. Batch review reduces confirmation overhead, but
  stale included items are refused and do not alter accepted records.
- The G2 design must be followed by an updated G3 plan before implementation; this ADR does not
  authorize tasks or code.
