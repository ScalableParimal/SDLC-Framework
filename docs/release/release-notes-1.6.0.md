# Release notes - v1.6.0 (2026-12-09)

Status: Published 2026-12-09 — [GitHub Release](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.6.0)
Requirement baseline: BL-005 is the latest approved baseline; verify the baseline captured
on the deployment record

## Highlights

- Add project-owned Copilot instructions grounded in approved requirements, architecture and ADRs.
- Warn when product instructions are missing or stale without blocking validation or lifecycle work.
- Preserve product-owned instruction files when installing or upgrading the framework.

## New features (REQ IDs)

- **REQ-044:** Draft `.github/instructions/product.instructions.md` after G2 and before G3,
  citing approved sources and leaving unsupported decisions as open questions. Add verified
  commands only after successful runs. When UX is enabled and approved, use a separate
  path-scoped frontend instruction file.
- **REQ-045:** `validate` warns about missing instructions after implementation starts or G3 is
  approved, and about instructions older than approved architecture or ADR sources. UX-specific
  checks apply only when UX is enabled and approved. Warnings do not change the exit code or
  block work.

## Changes

- Add the product instruction template and lifecycle guidance for design, implementation, UX,
  change, fix and review workflows.
- Add regression coverage for missing/stale warnings and installer `--force` preservation.

## Fixes (BUG IDs)

No separate BUG IDs are included in this candidate.

## Known issues

- The framework repository itself has no project-owned `.github/instructions/product.instructions.md`;
  `validate` reports the designed warning. Adopting product repositories should draft instructions
  from their own approved design.
- `validate` continues to report legacy baseline-link warnings for D-001 and D-002.
- The freshness check identifies newer source files by repository commit time when available and
  file modification time as a fallback; it does not prove semantic consistency.
- Hosted governance CI passed in run
  [48260217677](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/48260217677)
  on commit `a0ed04833ed5c6833425bad022b3b85dcee61acf`. Repeat it if the final reviewed
  release content changes.
- This is a GitHub Release only; it includes no runtime service deployment. Publication requires
  a deployment approval and a separate explicit confirmation after the draft is reviewed.

## Upgrade / migration notes

- No runtime service or database migration is included.
- Framework upgrades do not manage or overwrite files under `.github/instructions/`.
- UX remains optional; frontend instructions are relevant only when UX is enabled and approved.
- This published release record does not authorize a deployment for any later version.
