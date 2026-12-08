# UX brief: <product and approved baseline>

## Product and people

- Domain, product goals, brand personality, and measures of UX success:
- Personas, jobs to be done, experience constraints and context of use:
- UI surfaces, devices, breakpoints, locales and accessibility target (default WCAG 2.2 AA):
- Chosen level (Lite or Standard), key journeys and screen scope:
- Approved frontend stack and ADR (provisional until G2):
- Established or documented custom design system, component inventory and rationale:
- Reference products and what to adopt or avoid:

## Journey scope

| Journey and step | Screen | Approved REQ IDs | Persona | UX objective |
| --- | --- | --- | --- | --- |

## Alternative design directions

Document two directions for Lite or at least three for Standard. For each, describe how the
persona, requirement, workflow step and UX objective shape the direction. Compare palette,
typography, layout, density, components and trade-offs. Record the owner's choice and ADR.

## Scope by level

| Level | Directions | Prototype and validation scope |
| --- | --- | --- |
| Lite | Two | Key journeys and their screens |
| Standard | At least three | All scoped screens and journeys |

Both levels use an approved design system, tokens, the Anti-AI-Slop checklist and evidence
for every adopted practice.

## Optional UX practices

Review each practice with the owner and record its final decision and reason (including
defaults that are not adopted). Use domain, user needs and risk to recommend additions.

| ID | Practice | Starting recommendation | Owner decision and reason |
| --- | --- | --- | --- |
| P1 | Adopt an existing design system; document a custom system only when needed | Default | |
| P2 | Content-first design with real domain content | Default | |
| P3 | Heuristic evaluation | Opt-in | |
| P4 | Moderated usability test or think-aloud session | Opt-in | |
| P5 | Information architecture validation (card sort or tree test) | Opt-in | |
| P6 | Mobile-first responsive design | Opt-in | |
| P7 | Complete UI states: empty, loading, error, success, disabled and offline | Default | |
| P8 | Form and error-message guidelines | Opt-in | |
| P9 | Dark-pattern check | Opt-in | |
| P10 | Inclusive design: reduced motion, keyboard, screen reader, 200% zoom and color-safe palettes | Default | |
| P11 | Internationalisation readiness: text expansion, RTL and locale formats | Opt-in | |
| P12 | Dark mode or theme variants defined as tokens | Opt-in | |
| P13 | W3C Design Tokens Community Group format for interoperability | Opt-in | |
| P14 | UX success metrics per journey | Default | |
| P15 | Frontend performance budget | Opt-in | |
| P16 | Component catalogue for implementation | Opt-in | |

If the adopted set changes after approval, update the brief and validation evidence and
request UX approval again before using the changed design for implementation.
