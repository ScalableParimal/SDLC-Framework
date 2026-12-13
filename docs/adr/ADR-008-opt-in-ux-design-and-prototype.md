# ADR-008: Opt-in UX design and prototype

Status: Proposed (G2 re-approval pending) · Date: 2026-12-08 · Requirements: REQ-039–REQ-043, REQ-056

## Context

The framework currently has no UX workflow, approved design reference, or prototype step.
Interfaces have been styled during implementation, encouraging generic layouts that are not
consistently derived from product domain, approved requirements, personas, workflows or
usability objectives. CR-010 and companion CR-011 introduce an optional UX process and
Anti-AI-Slop rules.

The owner requires a clickable prototype before implementation when the UX gate is chosen,
but also requires that projects which do not opt in retain the existing workflow and are not
blocked from starting frontend tasks.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Mandatory UX gate for every product | Consistent prototype and validation before frontend work | Adds overhead to CLI, API, library and small UI work; conflicts with the owner's opt-in decision |
| Optional, tracker-enforced UX gate with non-blocking guidance when off | Enforces validation for opted-in products while preserving current behavior for others | UI scope must be explicitly classified when the gate is enabled |
| Advisory workflow only | Minimal tracker changes | Cannot prevent G3 or opted-in frontend work from bypassing UX approval |
| External design tool as the required prototype | Enables collaboration with common design platforms | Requires accounts, network integration and additional tool-specific setup |

## Decision

1. Keep UX off by default. The owner explicitly enables it for one or more UI surfaces and
   chooses a UX level. No UX-specific task or G3 transition is blocked when the gate is off.
2. Allow enabling and starting the brief after G1. Require G2 approval before requesting UX
   approval so that the prototype follows the selected frontend technology. If enabled before
   G3, require UX approval before G3. Enabling after G3 does not reopen G3.
3. Use two levels: Lite (two design directions and key journeys) and Standard (at least three
   directions and all screens in scope). Standard is the default. When an owner supplies a
   reference with strict fidelity, allow one direction and record the reason and reference IDs
   in the design-decision ADR; adapt and inspiration references retain the normal counts.
4. Produce a clickable, responsive static HTML/CSS prototype with no build step, JSON design
   tokens, a UX specification and an owner-reviewed validation record. Record the selected
   design direction in an ADR. Keep external design tools optional; accept their owner-supplied
   exports as references, but do not integrate with their services or credentials.
5. Mark frontend tasks with a stored `ui` boolean. If the gate is enabled, require explicit
   owner classification for existing open code tasks; do not infer UI scope. Block marked UI
   tasks from starting while the enabled UX gate is unapproved. Keep the same principle as
   non-blocking implementation and review guidance when the gate is off.
6. Require design derivation from approved requirements, personas, workflows and UX objectives;
   use an established or documented custom design system and approved tokens. Avoid generic
   dashboard patterns unless the UX specification justifies them. Prioritize usability,
   accessibility and responsive behavior over decoration.
7. Make malformed tokens and WCAG contrast failures blocking UX-check errors. Report missing
   requirement/persona traceability and hard-coded visual values as review warnings, excluding
   neutral CSS values.
8. Default the optional practice set to P1, P2, P7, P10 and P14. Let the owner adopt additional
   practices from the REQ-043 catalogue and record a reason for each practice not adopted.
9. Accept reference designs under REQ-056. Store reference metadata in a central
   `docs/ux/references.json` index and supplied assets under
   `docs/ux/references/<ref-id>/`. Record source, licence or permission, fidelity, linked
   requirements/screens and local path. Keep registration and checks offline.

## Consequences

- Products can choose a lightweight or fuller UX effort, and non-UI projects keep their existing
  lifecycle.
- Opted-in frontend tasks cannot start before the owner validates and approves the prototype.
- The framework can check tokens and contrast mechanically, but cannot determine whether a
  direction is genuinely usable or sufficiently domain-specific. The owner walkthrough and
  review remain necessary.
- Static prototypes communicate interaction and responsive intent but do not prove runtime
  performance, data behavior, or implementation fidelity.
- Reference assets remain product-owned evidence with recorded provenance and licence. Strict
  and adapt references require licence or permission information; inspiration-only references
  without that information are review warnings.
- URL capture is limited to one exact owner-authorized page. Save its raw HTML without following
  redirects or downloading subresources, and never execute its scripts. The snapshot is source
  evidence, not an executable prototype; use owner-supplied screenshots when rendered appearance
  is needed. The generated prototype and `ux check` remain offline.
- The reference registry and `ux check` do not establish that a source licence grants reuse
  rights. The owner confirms permission and reviews reference fidelity during the walkthrough.
- CR-010 and CR-011 must be baselined together. This ADR and the architecture update require G2
  re-approval after the revised G1 is approved. Implementation planning follows the updated G2
  and G3 approvals.
