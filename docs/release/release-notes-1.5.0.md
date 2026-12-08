# Release notes - v1.5.0 (2026-12-08)

Status: Candidate; fresh G4 review and deployment approval pending
Requirement baseline: BL-004 is the latest approved baseline; verify the baseline captured on
the deployment record

## Highlights

- Add an optional, requirement-led UX design and prototype workflow for products with a UI.
- Keep UX off by default; projects that do not opt in retain the existing gate and task behavior.
- Add Anti-AI-Slop guidance and a product-selectable UX best-practice catalogue.

## New features (REQ IDs)

- **REQ-039:** Provide `/sdlc-ux` to gather product and user context, compare design directions,
  record the selected design, and create a tokenized, clickable static prototype.
- **REQ-040:** Let an owner enable the UX gate for named UI surfaces and a Lite or Standard level.
  When enabled, UX approval is required before new G3 requests and before marked UI tasks start;
  when disabled, neither path is blocked.
- **REQ-041:** Add offline `ux check` for design tokens, declared WCAG contrast pairs, and
  traceability/style warnings. Add prototype-alignment, responsive, and accessibility review
  guidance.
- **REQ-042:** Apply the Anti-AI-Slop principle: derive layouts from approved requirements,
  personas, journeys and objectives; use an established design system; prioritize usability,
  accessibility and responsive behavior.
- **REQ-043:** Offer the P1–P16 UX best-practice catalogue, with P1, P2, P7, P10 and P14 as
  defaults and owner decisions recorded per product.

## Changes

- Add UX brief, specification, validation, design-token and static HTML/CSS prototype templates.
- Add explicit `--ui` / `--no-ui` task classification when UX is enabled, plus audited owner-only
  configuration and approval decisions.
- Integrate prototype references, approved tokens, accessibility and Anti-AI-Slop checks into
  planning, implementation and review guidance.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Known issues

- Automated contrast and offline prototype checks do not establish full WCAG conformance or
  usability for an adopter's product. The owner must review the rendered design and applicable
  accessibility criteria.
- Static prototypes do not verify production data, performance, or integrations. External design
  tools and automated visual regression are not included.
- `validate` continues to report legacy baseline-link warnings for D-001 and D-002.
- Hosted governance CI passed in run
  [48047899511](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48047899511)
  on review-package commit `5a1ef4c220508f53ee1984f71fd0d5fcbe13f892`. Rerun CI if the final
  reviewed release content changes before requesting G4.
- This is a GitHub Release only; it includes no runtime service deployment. Publication requires
  deployment approval and a separate explicit confirmation after the draft is reviewed.

## Upgrade / migration notes

- No runtime service or database migration is included.
- UX is off by default. Existing projects do not acquire a UX gate unless an owner enables it.
- If enabling UX, classify open code tasks with `--ui` or `--no-ui`, follow `/sdlc-ux`, and
  request UX approval after G2. Do not use the prior G4 decision for this release.
- This candidate is unpublished. These notes do not authorize a G4 approval, deployment request,
  tag, draft creation, or publication.
