# UX validation: <product and baseline>

- Level, UI surfaces, design ADR and frontend stack:
- UX brief and adopted practice decisions:
- Owner/reviewer, date, prototype revision, WCAG target and tested breakpoints:
- Reference registry entries used and their recorded fidelity:

## Owner walkthrough

| Journey, screen and viewport | REQ IDs / persona / UX objective | Expectations | Actual result and follow-up | Evidence |
| --- | --- | --- | --- | --- |

## Reference fidelity

For each prototype screen informed by a reference, record the source reference IDs, expected
fidelity, deviations from the source and the reason for each deviation. A reference does not
replace the approved design system, tokens or Anti-AI-Slop checks.

| Screen | Reference IDs | Fidelity | Deviations from reference | Reason |
| --- | --- | --- | --- | --- |

## Anti-AI-Slop checklist

Record the result, evidence and any correction for each item. Check every key screen
in Lite and all scoped screens in Standard.

| Check | Result and evidence |
| --- | --- |
| Each direction and screen derives from approved requirements, persona, workflow step and UX objective | |
| Generic dashboard layout, if used, is justified by the relevant requirement and persona workflow | |
| Components come from the named design system; visual values use approved tokens | |
| Decorative treatments, placeholder content and stock layouts without a user purpose are removed | |
| Keyboard, focus, contrast and other applicable accessibility checks meet the brief's target | |
| Responsive behavior is checked at the defined breakpoints; content remains usable | |

## Offline checks

Record `ux check` output or link to it. Resolve blocking errors, including missing licence or
permission for strict/adapt references, missing or unsafe reference assets, and prototype
network resources. Record how each warning was fixed or accepted, including inspiration
references without licence information, folders over 5 MB, missing screen requirement links
and uncovered UI requirements. Record manual checks separately; passing contrast is not WCAG
conformance.

## Adopted practices

| Practice ID | Evidence and result | Follow-up or limitation |
| --- | --- | --- |

Include one row for each adopted practice. If a metric or performance check depends on
production behavior, record the objective now and the follow-up verification, not a pass.
