# UX validation: synthetic Action Queue sample

- Level: Lite.
- Surface: responsive web.
- Direction: B, Action queue.
- Owner selection: the project owner selected B for this synthetic sample on 2026-12-08.
- Prototype: `prototype/index.html`.
- Target: WCAG 2.2 AA contrast for the declared text pairs; manual keyboard, screen-reader
  and zoom review is not yet complete.
- Breakpoint: narrow viewports below 40rem; wider viewports use the same compact list.

## Owner walkthrough

The project owner selected direction B and approved the sample practice decisions on
2026-12-08, then accepted the displayed sample after review with no requested revisions.
This is sample UX feedback only, not G4 or release approval.

| Journey, screen and viewport | Requirements / persona / objective | Expectations | Actual result and follow-up | Evidence |
| --- | --- | --- | --- | --- |
| Scan tasks and complete one; 1280px | REQ-SAMPLE-001/002; session facilitator; identify status and complete a task | See both names and Open states; checking one changes it to Complete | Verified; no horizontal overflow; both rows remain readable | Browser Playwright check and owner acceptance |
| Scan tasks and complete one; 360px | REQ-SAMPLE-001/002; session facilitator; identify status and complete a task | Responsive list; no horizontal scrolling | Verified; task row measured 328px with no horizontal overflow | Browser Playwright viewport check |
| Keyboard interaction; narrow viewport | REQ-SAMPLE-002; session facilitator; operate without a pointer | Tab reaches each checkbox, Space toggles completion and focus remains visible | Verified; second checkbox was `:focus-visible` and changed to Complete | Browser keyboard check |
| Screen-reader review | P10; session facilitator; understand status and control purpose | Announced task names and current state | Not manually verified; browser accessibility tree exposes named native checkboxes and checked state | Manual screen-reader follow-up remains open |
| 200% zoom review | P10; session facilitator; use the list at enlarged zoom | Task names and controls remain usable without horizontal clipping | Owner reports the prototype is correct at 200% zoom | Owner feedback, 2026-12-08 |

Contrast ratios calculated from the approved fixture tokens: ink/surface 14.28:1,
muted-ink/surface 7.18:1, and on-accent/accent 10.06:1. These declared pairs exceed WCAG
2.2 AA normal-text contrast, but do not establish full WCAG conformance.

## Anti-AI-Slop checklist

| Check | Result and evidence |
| --- | --- |
| Screen traces to sample requirements, persona and objective | Present as `data-req` and `data-persona`; automated check passes. |
| Generic dashboard pattern justified | Not used; this is a two-row task list. |
| Components and styles follow the token-based Action Queue system | Tokens and prototype exist; automated check passes. |
| Decorative treatments and placeholder content removed | No charts, images or decorative assets; concrete sample task labels. |
| Keyboard, focus and declared contrast reviewed | Keyboard checkbox operation verified; declared ratios pass; screen-reader/zoom review remains pending. |
| Responsive behavior checked | At 1280px and 360px; no horizontal overflow in either viewport. |

## Offline checks

`python sdlc/tools/sdlc.py --root docs/test/fixtures/ux-lite ux check`: 0 errors, 0 warnings.
Automated contrast checks are not a complete WCAG conformance assessment.

## Adopted practices

| Practice | Evidence and result | Follow-up or limitation |
| --- | --- | --- |
| P1 | Documented token-based Action Queue system | Fixture only; no external design library. |
| P2 | Two concrete task names | Synthetic sample content. |
| P7 | Open and Complete task states | Browser check verified both states. |
| P10 | Native keyboard-operable checkboxes and contrast tokens | Keyboard, declared contrast and owner-reported 200% zoom verified; manual screen-reader follow-up remains. |
| P14 | Objective is to identify and complete a task | No production success metric is claimed. |
