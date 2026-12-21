# ADR-011: Brownfield change workflows and verification commands

Status: Proposed for G2 review · Date: 2026-12-10 · Requirements: REQ-049–REQ-052

## Context

CR-014 extends brownfield adoption with change-sized workflows, incremental requirement
baselines, existing-test evidence, and product-specific verification commands. The design must
reuse approvals only when their evidence and risks remain unchanged, preserve human G4 and
deployment decisions, and prevent configured commands from executing without owner control.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Gate reuse | Re-run the full lifecycle for every change | Simple and conservative | Does not provide a proportionate workflow |
| Gate reuse | Reuse only gates whose approved artifacts and relevant risks are unchanged | Keeps unaffected approvals while reopening impacted gates in order | Requires explicit impact analysis and hash checks |
| Command representation | Shell command strings | Flexible for pipelines and shell-specific syntax | Higher injection and portability risk; shell behavior varies |
| Command representation | Structured JSON argument arrays with platform variants | Portable validation; avoids shell interpretation | Pipelines require separate named steps |
| Authorization | Persist first-run approval indefinitely for an unchanged command | Fewer prompts | Stale consent can outlive context and risk |
| Authorization | Session-bound first-run approval; fresh scope approval for side-effectful or unknown commands | Consent is short-lived and tied to exact configuration and repository | More owner prompts across sessions and for higher-risk commands |

## Decision

1. Classify changes by affected requirements, architecture/design, delivery plan, operational
   impact, and risk—not by diff size. Reuse a gate only after confirming its approved artifacts
   and relevant risks are unchanged. Re-request affected gates in G1, G2, G3 order; treat
   uncertain impact as affected. G4 and per-deployment approval remain human decisions.
2. Store named verification commands in `.sdlc/verification-commands.json`, managed through the
   SDLC CLI. Use structured JSON entries with argument arrays, platform variants, a repository-
   relative working directory, a bounded timeout, environment-variable names, and declared
   effects (`repository-write`, `external-write`, `network`, `credentials`, or `unknown`). Invoke
   arguments without a shell. Require a timeout from 1 to 3600 seconds; the CLI defaults it to
   600 seconds when adding an entry.
3. Never execute commands automatically. A user must initiate each verification run. First-run
   authorization is bound to the exact command/configuration fingerprint and repository for the
   current session; a new session or modified entry requires authorization again. Commands
   declared as writing data, using a network, or requiring credentials, as well as commands with
   unknown effects, require fresh scope authorization for each run.
4. Record the command/configuration fingerprint, repository-relative working directory, platform,
   duration, exit code, and concise redacted result. Do not retain raw stdout/stderr or secret
   environment values by default.
5. Map existing test suites to requirements and tasks without moving or rewriting product test
   files. Report failures, skips, unsupported tests, and unrun commands distinctly; a result only
   verifies requirements mapped to that test.

## Consequences

- Small changes may reuse G1/G2/G3 only when their reviewed evidence and risks are unchanged.
  Changes to requirements, architecture, or plan reopen their corresponding gates in order.
- Verification configuration is version-controlled and validated, while command execution
  remains explicitly user-initiated and authorization-bound.
- Shell pipelines and compound commands are not represented in one entry; owners must split them
  into separately named commands or use a platform-specific executable without shell expansion.
- Side effects cannot be inferred reliably from command text. Unknown effects therefore require
  fresh scope authorization, and command output is not retained by default.
- The design does not add Phase 3 code-impact automation, CI/backlog integrations, or
  multi-developer tracker state.

## CR-030 accepted G2 decision addendum (2026-12-21)

A configured verification command may run without fresh per-run confirmation only when an
owner grant is active for the current work session and both the exact command/configuration and
trusted-input fingerprints match. Reuse is limited to an isolated runner that denies network
and credential access and confines writes to a scratch area. If isolation or trusted-input
verification is unavailable, require explicit consent for that run; retain existing fresh-scope
authorization for side effects and unknown effects. A changed input, command, scope or policy
invalidates reuse. The agent may not discover or substitute a command.

Approved test exit criteria may be reused only while the approved G3 scope, requirement set,
test mapping and command configuration remain unchanged. Any change requires owner reapproval.
Failures, skips, unsupported or unrun tests, and coverage gaps remain explicit and cannot be
treated as passed. These additions modify authorization semantics under CR-030 and were
accepted at G2 on 2026-12-21; implementation still requires fresh G3 approval.
