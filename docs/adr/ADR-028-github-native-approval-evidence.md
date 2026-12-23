# ADR-028: GitHub-native approval evidence

Status: Proposed for G2 review under approved CR-038 · Date: 2026-12-23 · Requirements: REQ-078, REQ-028, REQ-023, REQ-026

## Context

The tracker enforces human-only approvals with an interactive terminal and typed confirmation
(`confirm_human`). The `--by` name is declared, not authenticated. CR-038 (answer to Q-026) adds
an opt-in mode in which a gate, CR or change-review approval must match an approving
pull-request review by a mapped CODEOWNERS reviewer on a commit that contains the reviewed
artifacts. A deployment approval must match the GitHub environment approval for the release run.
Evidence is read-only and fails closed. The framework stores no tokens and never changes GitHub
review or protection settings.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| GitHub access | Existing `gh` CLI through `run_gh`, using the user's own authentication | No token storage; already used by issue sync; testable through one seam | Requires `gh` installed and authenticated |
| GitHub access | Direct REST with a configured token via `urllib` | No CLI dependency | The framework would handle and protect credentials |
| Reviewer authority | CODEOWNERS file at the reviewed commit | Read-only and deterministic; needs only repository read access | Team owners cannot be resolved without organization read access |
| Reviewer authority | Branch-protection required-reviewer settings | Reflects enforced repository policy | Often needs administrator access, so frequent unverifiable refusals |

## Decision

1. **Opt-in.** `github-approvals enable|disable` and `approvers map|unmap --name "<name>" --login
   <login>` change state only after an interactive typed confirmation. The mapping lives in
   CLI-managed `.sdlc/github-approvers.json`. Changing mode or mapping is recorded in the audit
   history. With the mode off, approval behavior is unchanged.
2. **Approval commands** (`gate approve`, `cr approve`, `change-review approve`) keep the
   interactive typed confirmation. When the mode is on, they also require `--github-pr <number>`.
   The CLI then verifies read-only, through `run_gh`:
   - **Repository.** The PR belongs to the configured repository.
   - **Review.** The latest non-dismissed review by the login mapped to `--by` is `APPROVED`.
     Its `commit_id` becomes the reviewed commit.
   - **Reviewer authority.** For every reviewed artifact path, the last matching rule in
     CODEOWNERS at the reviewed commit names that login. CODEOWNERS locations follow GitHub's
     precedence. A missing CODEOWNERS file, a team-only owner, or an unmatched path refuses.
   - **Artifacts.** Each reviewed artifact is read at the reviewed commit and hashed with the
     existing `artifact_digest`. Its digest must equal the hash recorded in the gate or review
     request.
3. **Deployment approval** requires `--github-run <run-id>` when the mode is on. The run's
   environment approval must:
   - be in state `approved`;
   - come from the mapped login;
   - name the deployment's configured environment;
   - belong to a run whose head SHA equals the deployment's candidate revision.
4. **Fail closed.** Missing, mismatched, stale, ambiguous or unverifiable evidence refuses with a
   specific reason, as does `gh` being unavailable or unauthenticated. There is no fallback to a
   tracker-only approval while the mode is on.
5. **Recorded evidence** is limited to the GitHub login, the review or approval ID and URL, the
   reviewed commit SHA, the verification time and the method. No tokens, review bodies or
   personal data beyond the login are stored.
6. **No GitHub writes.** The framework never creates, dismisses or edits reviews, CODEOWNERS,
   branch protection or environment settings.
7. **Scope of REQ-028.** This mode is an owner-approved exception that allows GitHub logins as
   approver identifiers. The `--by` named approver remains the decision record.

The owner selected these options for G2 review. This ADR is not accepted until G2 approval.

## Consequences

- The review workflow changes when the mode is on: request the gate, commit the artifacts, open
  a PR, get a CODEOWNERS review, then approve with `--github-pr`.
- Organizations that use only team owners in CODEOWNERS must add individual owners for reviewed
  paths, or keep the mode off.
- Offline approval is impossible while the mode is on. That is intentional fail-closed behavior.
- Tests use the `run_gh` seam with recorded fixtures. They cover each refusal reason, the
  CODEOWNERS last-match and precedence rules, digest normalization, environment-approval
  matching, disabled-mode compatibility and no write calls. T3 applies because approval
  semantics change.
