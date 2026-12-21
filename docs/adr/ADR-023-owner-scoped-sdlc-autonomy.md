# ADR-023: Owner-scoped SDLC autonomy

Status: Accepted (G2, CR-030, 2026-12-21) · Requirements: REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052, REQ-072

## Context

Routine confirmations slow SDLC work, but broad or long-lived authority could weaken external
write controls, verification integrity, or human lifecycle decisions. CR-030 introduces
owner-controlled profiles and narrowly scoped grants while preserving required review and
evidence. The change alters approval semantics and requires T3 verification.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Keep per-step confirmations for every action | Minimal new authorization state | Does not address repeated prompts for bounded, routine work |
| Reuse owner grants with narrow scopes, expiry, fingerprint checks and fail-closed routing | Reduces repeated prompts while preserving explicit owner-defined boundaries and auditability | Requires grant lifecycle, fingerprint and isolation enforcement |
| Allow broad repository-wide or permanent agent autonomy | Fewest interruptions | Creates excessive, stale authority and obscures which actions were approved |

## Decision

1. Default each repository to Assisted. Balanced reuses individually granted actions; Autonomous
   additionally permits eligible low-risk task completion. A named owner must explicitly set or
   change a profile and grant. The agent cannot elevate its own authority.
2. Keep grants scoped to a single action class and trust boundary. Store grant metadata through
   CLI-managed local state, never credentials, and audit issuance, use, revocation and expiry.
   Deny use when state is missing, malformed, expired, stale or ambiguous.
3. Limit GitHub standing grants to 30 days and the exact repository and Project. Revoke them on
   owner, target, authorization-scope or policy changes. Require a fresh dry-run and allow only
   managed issue creation and updates to owner-approved existing fields. Close/reopen, unlink,
   Project schema changes and any unexpected operation require per-run review.
4. Limit reusable verification grants to one work session, bound to exact command/configuration
   and trusted-input fingerprints. Reuse only in an isolated runner that denies network and
   credential access and confines writes to scratch. If isolation or input verification is
   unavailable, require explicit consent for each run; preserve separate scope authorization
   for side effects and unknown effects.
5. In Autonomous, permit review bypass only for tasks preclassified in the approved G3 plan
   against strict type/path allowlists. Exclude security, authentication, dependencies, schemas,
   interfaces, UI, infrastructure, network, credentials, production and cross-component work.
   Any uncertainty or scope drift routes to human review. Require complete links, documentation
   outcome, passing required checks and task evidence before completion.
6. Bind reusable exit criteria to the approved G3 scope, requirement set, test mapping and
   command configuration. Any change requires owner reapproval; failures, skips, unsupported
   and unrun tests and coverage gaps remain visible.
7. Offer only an exact, workspace-scoped VS Code allowlist for local read-only commands:
   `python sdlc/tools/sdlc.py status`, `python sdlc/tools/sdlc.py task list`,
   `python sdlc/tools/sdlc.py trace`, `python sdlc/tools/sdlc.py validate`, and `git status`.
   Do not recommend global settings, broad executable patterns, shell chains, wildcards,
   product commands or networked previews.
8. Preserve human-only CR decisions, requirement changes, G1–G4, risk acceptance, release review
   and deployment approvals. No profile or grant substitutes for these decisions.

### T-217 implementation contract

The optional G3 artifact `docs/plan/autonomy-eligibility.json` uses version 1 and lists task IDs,
task types, complete requirement links, exact repository-relative paths, and required named checks.
The framework accepts only `doc`, `test`, and `chore` tasks without linked change requests or UI
scope; it rejects wildcard/prohibited paths, dependency manifests, and path sets spanning multiple
parent directories (root-level common files may accompany one parent). G3 binds this
artifact to the approved artifact hashes, task/requirement scope, and verification-command
configuration. Legacy G3 approvals and projects without this artifact authorize no review bypass.

`task update --status done --autonomous` is the explicit bypass route. It requires the Autonomous
profile, a current human-approved binding, an unchanged task classification, a clean product
worktree at task start, exact changed-path containment, complete links/documentation/evidence, and
passing post-start records for every required check with the current command fingerprint. It does
not execute checks. Failed, skipped, unsupported, unrun, stale or incomplete evidence fails closed
to the existing review path.

## Consequences

- The framework needs CLI-managed profile/grant state, integrity validation and audit events;
  profile/grant state must not be edited by hand or contain credential values.
- Grant use must be checked immediately before each external write or command execution. A
  fresh preview or matching hash is necessary but not sufficient if another boundary changed.
- The design requires focused negative tests and a T3 synthetic walkthrough of grant boundaries,
  profiles, invalidation, risk routing, evidence completeness and preserved human approvals.
- Failure to prove scope, isolation, freshness or evidence completeness returns to an explicit
  human decision; the framework must not silently fall back to a broader permission.
