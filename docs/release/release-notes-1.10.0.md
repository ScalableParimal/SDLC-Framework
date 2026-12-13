# Release notes - v1.10.0 (draft)

Requirement baseline: Expected BL-010; confirm from the approved deployment record.
These notes cover CR-017. Confirm the complete release scope against the final candidate.

## Highlights

Use an existing design to guide a product prototype built from approved requirements. Supply HTML
template files, a screenshot, a raw HTML page snapshot, or a design-tool export.

## New features

- `ux reference add` and `ux reference list` register local assets and record provenance,
  licence, fidelity, and linked requirements or screens without making network requests (REQ-056).
- `ux check` validates reference metadata and local paths, checks for remote HTML/CSS resources,
  and reports oversized reference folders and gaps in screen coverage (REQ-041, REQ-056).

## Changes

- A `strict` reference permits one design direction with the reason and reference IDs recorded
  in the design ADR. `adapt` and `inspiration` retain the usual direction counts (REQ-039).
- Reference-derived tokens require owner confirmation. Record deviations and their reasons
  per screen and continue to use the approved design system (REQ-042).

## Known limitations

- Registration does not fetch pages or execute imported content. Capture only the raw HTML of
  an explicitly authorized URL; use an owner-supplied screenshot for rendered appearance.
- Static checks do not replace a manual review for accessibility, responsiveness, or fidelity.

## Upgrade / migration notes

No runtime migration is required for CR-017. For projects using the optional UX workflow, see
the [reference intake workflow](../../sdlc/workflows/ux.md) for registration and review steps.
