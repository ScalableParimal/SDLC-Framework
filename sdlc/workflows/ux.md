# Workflow: opt-in UX design and prototype

Start after G1. If UX is off, explain that the UX workflow is optional and does not
block planning or frontend work. If the owner opts in, ask them to configure the gate
in an interactive terminal: `python sdlc/tools/sdlc.py ux enable --surfaces web --by <name>`.
Confirm the actual surfaces and level; Standard is the default.

1. Create `docs/ux/ux-brief.md` from the [UX brief](../templates/ux-brief.md). Confirm the
   business domain, personas, jobs, UX objectives, screens, devices and design system.
   Confirm each practice decision with the owner; start with P1, P2, P7, P10 and P14. If G2
   is still open, mark the frontend stack provisional and reconcile it against the approved ADR.
2. Present two directions for Lite or at least three for Standard. For each, explain the
   requirements, personas, workflow steps and UX objectives driving the palette, typography,
   layout, density and components. Do not propose generic dashboard or scaffold themes
   without a documented product reason. Wait for the owner's choice; record it in a
   [decision record](../templates/adr.md).
3. Create `docs/ux/ux-spec.md` using the [UX specification](../templates/ux-spec.md). Define
   `docs/ux/design-tokens.json` using the [token example](../templates/ux/design-tokens.json).
   Build `docs/ux/prototype/` from the selected design; the
   [HTML starter](../templates/ux/index.html) and [CSS starter](../templates/ux/styles.css)
   demonstrate structure, not a product theme. Open `index.html` directly with no build
   or network dependency. Cover key journeys in Lite and all scoped screens in Standard.
4. Run `python sdlc/tools/sdlc.py ux check` offline; fix errors and record warnings for review.
   Match `contrast_target` in the tokens (`AA` by default, or `AAA`) to the brief. Declare
   the foreground/background token pairs and whether each is used for normal or large text.
   Mark each prototype screen with `data-req` and `data-persona`. Use token variables
   for color, font and spacing values. Automated checks do not cover all WCAG criteria.
   Walk through the prototype with the owner and record the results, including accessibility,
   responsive behavior, the Anti-AI-Slop checklist and adopted practices, using the
   [UX validation template](../templates/ux-validation.md) for `docs/ux/ux-validation.md`.
   Do not claim usability or implementation fidelity based on static assets alone.
5. After G2, confirm the prototype follows the approved frontend stack. Ask the owner before
   requesting UX with the four required artifacts and include the brief as evidence;
   the owner alone runs `gate approve UX`. If adopted practices change after approval,
   update the brief and validation record and re-request UX before using the changed design.
   When enabled, finish approval before a new G3 request or starting UI implementation. After UX
   is approved, create `.github/instructions/frontend.instructions.md` from the approved
   `ux-spec.md`, using `applyTo` patterns limited to the approved UI source paths. Capture only
   approved design-system, token, component, accessibility, responsive and Anti-AI-Slop rules.
   When UX is disabled, do not require or generate this frontend-specific file.
