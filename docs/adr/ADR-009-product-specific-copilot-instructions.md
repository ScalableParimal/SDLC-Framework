# ADR-009: Product-specific Copilot instructions

Decision status: Governed by G2 approval history in the SDLC tracker · Date: 2026-12-08 · Requirements: REQ-044–REQ-045

## Context

Copilot does not consistently load architecture documents or ADRs for inline edits, quick chats,
pull-request reviews or coding-agent work outside the SDLC workflows. The generic
`.github/copilot-instructions.md` installed by the framework contains process rules, not a
product's approved stack, architecture boundaries, coding conventions or design system.
Generating product rules during onboarding would be premature because those decisions are not yet
approved. Putting them in the framework-owned file would also make upgrades unsafe.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Separate project-owned `.github/instructions/*.instructions.md` files, generated after G2 | Path scoping; safe from framework upgrades; grounded in approved decisions | Adds a concise artifact that can drift |
| Add a managed product section to `.github/copilot-instructions.md` | Single file | Mixes ownership and risks overwriting product content on upgrade |
| Generate instructions during onboarding | Available immediately | Stack and architecture are unknown; encourages invented conventions |
| Rely on Copilot's built-in generation | No framework change | Guesses from source code, which may be absent in an empty repository; no requirement or ADR traceability |

## Decision

1. Keep framework-owned Copilot process instructions separate from product-owned guidance in
   `.github/instructions/`. The framework installer never copies, overwrites or deletes files in
   that directory, including during forced upgrades.
2. Draft `product.instructions.md` after G2 approval and before G3. Derive each rule from an
   approved requirement, architecture decision or ADR, and record owner review with G3 evidence.
   Record unresolved choices as open questions rather than inventing rules.
3. Keep the product file concise (about 100 rules maximum). Add build, test and lint commands only
   after they have been run successfully and recorded.
4. When UX is enabled and approved, create a separate `frontend.instructions.md` with `applyTo`
   limited to the UI source paths and content derived from the approved UX specification. UX is
   optional; projects with UX disabled do not require this file.
5. Update these files when an approved change alters the stack or conventions. `validate` warns
   when files are missing after G3 or older than their source documents. Warnings do not change
   the command's exit code and never block task starts, gates or deployments.

## Consequences

- Copilot sessions outside SDLC workflows can receive concise, approved product-specific guidance.
- Empty-repository onboarding does not invent stack conventions before G2.
- Product-owned files are safe from framework installer upgrades.
- The instruction files summarize rather than replace the SRS, architecture or ADRs. Citations
  and freshness warnings help manage drift, but semantic consistency still requires human review.
- Use the SDLC tracker gate history as the source for current G2 approval status. Any design
  change to this ADR requires a new G2 review.
