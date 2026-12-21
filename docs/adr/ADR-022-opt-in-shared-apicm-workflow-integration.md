# ADR-022: Opt-in shared APICM workflow integration

Status: Proposed for CR-028 G2 | Date: 2026-12-17 | Requirements: REQ-071

## Context

REQ-071 requires one reusable retrieval interface for brownfield adoption, change/fix,
implementation, and test/review workflows, while preserving existing behavior when APICM is
disabled, unavailable, or insufficient. The framework already routes agent work through shared
workflow documents and an argparse CLI. Duplicating retrieval logic inside individual agent
prompts would create inconsistent context and maintenance paths.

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
   knowledge proposal. Only a configured owner or delegate may accept it. Record the named
   reviewer and source revision; rejection leaves accepted records unchanged. This is a
   knowledge-review action, not a lifecycle gate.
5. Continue the existing repository-investigation path when APICM is disabled, unavailable,
   stale, or insufficient. Report the limitation explicitly; do not silently substitute empty
   or stale context.
6. Reuse the framework's local human-review convention for configured reviewer names and
   explicit CLI acceptance. This records the actor's assertion but does not claim cryptographic
   identity verification.
7. Do not add a separate orchestrator, hosted service, automatic all-project enablement, or
   product-command execution.

## Consequences

- Agent workflows share one source of retrieval and safety behavior, and legacy projects retain
  their current flow until an owner opts in.
- Workflow changes must be reviewed together with the common interface; a prompt-only
  integration is insufficient.
- Owner/delegate configuration and named acceptance provide an auditable decision trail but
  rely on the existing human-controlled terminal, not an identity provider.
- The G2 design must be followed by an updated G3 plan before implementation; this ADR does not
  authorize tasks or code.
