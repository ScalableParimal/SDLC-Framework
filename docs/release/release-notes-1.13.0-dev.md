# Development release notes - v1.13.0-dev

Historical development notes for CR-021 and REQ-068 from baseline BL-014. These notes were
superseded when the owner selected the v1.13.0 final release candidate. See the current
[v1.13.0 release notes](release-notes-1.13.0.md).

## Development changes

- Existing installations upgrade through a read-only preview and a matching plan hash.
- New receipt entries record a readable source release alongside existing SHA-256 fingerprints.
  Older receipts remain readable; missing release information is reported as unknown.
- Locally modified and ambiguous files are preserved unless the owner explicitly selects
  replaceable paths. Optional pruning removes only unchanged, receipt-verified obsolete
  content and preserves product text around managed instruction sections.
- File and receipt writes are individually atomic. Partial progress and the separate result
  of trusted offline validation are reported explicitly.
