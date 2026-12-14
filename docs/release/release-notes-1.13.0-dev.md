# Release notes - v1.13.0-dev

Unreleased development version. CR-021 implements REQ-068 from baseline BL-014. These notes
do not establish release readiness or deployment approval.

## What changed

- Existing installations upgrade through a read-only preview and a matching plan hash.
- New receipt entries record a readable source release alongside existing SHA-256 fingerprints.
  Older receipts remain readable; missing release information is reported as unknown.
- Locally modified and ambiguous files are preserved unless the owner explicitly selects
  replaceable paths. Optional pruning removes only unchanged, receipt-verified obsolete
  content and preserves product text around managed instruction sections.
- File and receipt writes are individually atomic. Partial progress and the separate result
  of trusted offline validation are reported explicitly.

## Upgrade and migration

Follow the [reviewed upgrade workflow](../../README.md#upgrade-an-installed-framework).
Replace blanket `--force` with a reviewed `--replace` selection for each conflicting path
you want to update. No tracker migration or new runtime dependency is required.
