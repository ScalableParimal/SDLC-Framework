# UX specification: synthetic Action Queue sample

- Direction: B, Action queue; owner-selected for this fixture on 2026-12-08.
- Stack: static HTML and CSS, no build step or external resources.
- System: token-based Action Queue fixture; all colors, type and spacing are in
  `design-tokens.json`.
- Surface: responsive web; wider list layout and narrow-screen single-column flow.
- Accessibility target: WCAG 2.2 AA contrast for the declared text pairs. Native checkboxes
  support keyboard operation; focus must remain visible.

| Screen / prototype | Sample requirements | Persona | Workflow step | UX objective |
| --- | --- | --- | --- | --- |
| Task list / `prototype/index.html` | REQ-SAMPLE-001, REQ-SAMPLE-002 | Session facilitator | Scan task names/status, then complete one task | Identify and update status without ambiguity |

## Components and states

- Task row: task name, native checkbox and status label. Unchecked is Open; checked is
  Complete. The checkbox label includes the task name.
- Responsive behavior: rows wrap without horizontal scrolling; on narrow viewports they
  remain one readable list.
- Focus and keyboard: use native checkboxes and visible `:focus-visible` indication.
- No charts, navigation rail, decorative cards, placeholder content, external font, or image.
