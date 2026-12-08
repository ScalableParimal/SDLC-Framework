# UX brief: synthetic SDLC sample task tracker

This is a test fixture, not a product requirement or production design. The sample source
requirements are in `sdlc/samples/requirements.md`.

## Product and people

- Domain and goal: a short SDLC walkthrough; show sample tasks and allow the facilitator to
  mark one complete.
- Synthetic persona: session facilitator, checking a small task list while guiding a
  participant through a sample workflow.
- UX objective: identify each task and its status quickly, then complete a task without
  ambiguity.
- UI surface: responsive web page; breakpoints: narrow screens below 40rem and wider screens.
- Accessibility target: WCAG 2.2 AA contrast; keyboard-operable native checkboxes and visible
  focus. Screen-reader and zoom review remain part of the owner walkthrough.
- Level: Lite. Key journey: scan two task rows and mark one complete.
- Frontend stack: static HTML and CSS only for this fixture; no build or network dependency.
- Design system: custom "Action Queue" fixture built solely from the tokens in
  `design-tokens.json`; components are task rows, status labels and native checkboxes.
- References: none; no generic dashboard layout is used.

## Journey scope

| Journey and step | Screen | Sample requirement | Persona | UX objective |
| --- | --- | --- | --- | --- |
| Check task status; mark a task complete | `prototype/index.html` | REQ-SAMPLE-001, REQ-SAMPLE-002 | Session facilitator | See task name and status; complete a task clearly |

## Directions and selection

- A, Session ledger: warm paper-like ruled rows and a serif heading, emphasizing a small
  workshop record.
- B, Action queue: compact, strongly bounded rows and a high-contrast blue-green palette,
  emphasizing repeated status checks and the completion action.
- The project owner selected direction B on 2026-12-08 for this synthetic sample only.
  The selected UI is not a product decision or a G4/release approval.

## Practice decisions

The project owner approved these sample-only decisions on 2026-12-08. Defaults are P1, P2,
P7, P10 and P14. Non-default practices are not adopted for the stated sample-specific reasons.

| ID | Decision | Reason |
| --- | --- | --- |
| P1 | Adopted | The documented token-based Action Queue fixture system is the established system for this static sample. |
| P2 | Adopted | Use concrete sample task labels instead of placeholder copy. |
| P3 | Not adopted | The sample walkthrough is not a formal heuristic evaluation. |
| P4 | Not adopted | The synthetic fixture has no representative user cohort. |
| P5 | Not adopted | The single task list has no navigation hierarchy to test. |
| P6 | Not adopted | Responsive layouts are checked, but a mobile-first process is not in this sample's scope. |
| P7 | Adopted | Open and complete task states are essential to both sample requirements. |
| P8 | Not adopted | This screen has no form. |
| P9 | Not adopted | There are no pricing, advertising, or persuasion flows. |
| P10 | Adopted | Native keyboard-operable controls and contrast are included; broader checks remain pending. |
| P11 | Not adopted | The fixture is English-only. |
| P12 | Not adopted | Theme variants are outside the two-task sample scope. |
| P13 | Not adopted | The small static token object is sufficient for the fixture. |
| P14 | Adopted | The journey objective is to identify and complete a task; no production metric is claimed. |
| P15 | Not adopted | The prototype has no external assets, build, or runtime to budget. |
| P16 | Not adopted | Two task-row components do not warrant a separate catalogue. |
