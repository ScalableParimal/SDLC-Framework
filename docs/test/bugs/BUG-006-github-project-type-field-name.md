# BUG-006: GitHub rejects the reserved Project field name `Type`

Severity: medium
Found during 1.1.0 live sync; Python 3.14.7, GitHub CLI 2.106.0; T-046; REQ-017

## Steps to reproduce

Run the authorized Project sync for `ScalableParimal/SDLC-Framework` and personal Project #5
after the other required field names and select options have been reconciled.

## Expected vs actual

Expected: Project sync creates a usable single-select field for the tracker record type.

Actual: GitHub rejects creation of the custom `Type` field with
`Name cannot have a reserved value, Name has already been taken`. A read-only field query shows
no custom `Type` field in the Project fields connection. The sync stopped before creating the
remaining custom fields or reconciling Project items.

## Evidence

The authorized sync partially applied issue/milestone/label/hierarchy changes and added missing
Status options, then failed at custom `Type` field creation. The retry error is recorded in
`CR-004-Project-5-sync-retry-result.txt`. No custom `Type`, `Tracker Milestone`, `Tracker
Estimate`, or `Requirement` fields were created by that attempt.

## Root cause

GitHub rejects creation of a custom Project field named `Type` as reserved, even though no
`Type` field appears in the Project's fields connection.

## Fix and regression test

The adapter now creates and reconciles the tracker type field as `Tracker Type`, using the
existing type options. `test_req_017_syncs_project_items_and_fields_idempotently` fails on the
previous `Type` name and verifies the preview and simulated sync use `Tracker Type`.
The complete suite passed: 118 tests on Python 3.14.7 and 3.12.10; documentation tests passed
2 tests. A read-only live preview with this mapping completed successfully. No write retry has
been made after the mapping change.
