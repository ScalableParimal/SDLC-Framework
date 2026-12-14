# Release notes - v1.12.0 (candidate)

Requirement baseline: BL-012 (deployment record not yet requested).

## Highlights

Add an export-first workflow for handing a client a framework-free copy of a committed
product revision while leaving the source repository and its history intact.

## New features

- Record actual installer changes in a versioned ownership manifest so export decisions
  distinguish framework-applied files from pre-existing, skipped or customized content
  (REQ-065).
- Preview and explicitly confirm a framework-free product snapshot from committed Git
  content, with an external plan and a new destination (REQ-066).
- Verify exported paths and content against the plan, flag references to excluded framework
  assets, and produce a local verification report (REQ-067).
- Add `/sdlc-handover` guidance and a client review checklist.

## Changes

- The export workflow does not uninstall the framework in place, rewrite Git history, push
  a client copy or alter remotes.
- Unsupported repository content and unresolved ownership require review; the exporter
  does not run product build or test commands.

## Fixes

No separate bug fixes are included in this release scope.

## Known issues and verification limits

- Local Windows tests use synthetic repositories; hosted governance CI on the final candidate
  commit is not yet verified.
- Native Linux/macOS publication behavior and a real client delivery have not been tested.
- Inventory verification does not guarantee dependency completeness, confidentiality,
  licensing clearance or operational readiness. Review each export before sharing.

## Upgrade / migration notes

No new runtime dependency or lifecycle phase is introduced. Existing installations without
ownership evidence require explicit review rather than ownership inferred from paths.
