# ADR-018: Opt-in product documentation lifecycle

Status: Proposed for G2 review | Date: 2026-12-15 | Requirements: REQ-069

## Context

The existing business-docs workflow can draft a basic user guide, and implementation guidance
asks for README/changelog updates for user-facing work. Technical, infrastructure/operations,
and client-handover documents have no consistent templates or lifecycle. Documentation outcomes
are not structured in task state, so the CLI cannot enforce the review expectation.

REQ-069 requires an optional documentation capability with four deliverables, a documented
outcome for product changes, CLI enforcement before review, validation and release checks, and
compatibility when disabled.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Enablement | Default-on for all projects | No setup step | Breaks existing project expectations and can block unrelated work |
| Enablement | Human-confirmed project opt-in, off by default | Preserves legacy behavior and makes owner intent explicit | Requires an enablement step |
| Task outcome | Free-form verification evidence only | Reuses the existing evidence field | Cannot reliably distinguish updated document paths from a reasoned no-update decision |
| Task outcome | Structured task metadata through `task update` | CLI can validate mutually exclusive paths/reason and enforce status transitions | Requires an additive task-state field and CLI options |
| Document locations | Move every deliverable under a new `docs/product/` root | One discoverable product-doc location | Relocates existing user guides and may collide with established repository structure |
| Document locations | Preserve established paths and add focused subfolders | Compatible with current docs and user-guide location | The deliverables are in more than one folder |
| Existing task coverage | Exempt tasks completed before opt-in | Low initial adoption cost | Leaves historical delivered features without traceable documentation decisions |
| Existing task coverage | Require outcomes for all non-cancelled code tasks before enablement | Ensures a complete opt-in baseline, including completed work | Backfilling can be substantial for older repositories |
| Document authoring | Generate documentation automatically from source code | Reduces initial authoring effort | Code alone cannot establish user intent, deployment ownership, recovery procedures, or safe operations |
| Document authoring | Draft from approved sources and require human review | Grounded and suitable for client handover | Requires owner input and ongoing review |

## Decision

1. Keep documentation disabled by default. Add named, interactive `docs enable` and
   `docs disable` CLI decisions stored in `.sdlc/project.json` and recorded in
   `.sdlc/history.jsonl`. Provide `docs status` to show enabled state and missing outcomes.
2. Before enablement, list and require documentation outcomes for every non-cancelled feature,
   change, or bug task, including tasks already marked done. Owners can backfill while disabled.
   Cancelled tasks are excluded because they did not deliver product changes.
3. Store structured outcomes on each task. `task update --docs-updated <repo-relative-path>`
   is repeatable; the alternative is `--docs-not-needed <reason>`. The options are mutually
   exclusive. Require an outcome before moving an opted-in code task to `review` or `done`.
4. When enabled, `validate` reports any non-cancelled code task without an outcome, and release
   review blocks readiness until those outcomes are resolved. Validate path containment and
   repository documentation paths; do not claim that a path proves semantic correctness.
5. Preserve `docs/business/user-guide.md`. Add templates and default outputs at
   `docs/technical/developer-guide.md`, `docs/operations/operations-guide.md`, and
   `docs/business/client-handover.md`. The owner may select which documents their product needs.
6. Draft documents from approved requirements, architecture/ADRs, implementation evidence and
   owner-supplied operational information. Mark missing facts as input needed, prohibit secrets,
   and require human review. Do not generate operational truth from code alone.
7. Keep this additive: no new phase or gate, no network behavior, no tracker migration, and no
   documentation blocker when the capability is disabled or absent from legacy state.

## Consequences

- Owners can opt in explicitly, inspect the existing-task backfill list, and record a structured
  reason when a change does not affect documentation.
- A repository with many historical code tasks must backfill all non-cancelled tasks before
  enablement. `docs status` makes that cost visible; enablement cannot silently create a
  partially compliant state.
- `validate` and release review can reliably check outcome presence, but humans must still check
  accuracy, completeness, security, and client suitability.
- Existing user-guide paths and projects that do not enable the capability remain compatible.
- The T2 sample walkthrough must demonstrate enablement, backfill, documentation outcome
  recording, and enforcement without approving any project gate.
