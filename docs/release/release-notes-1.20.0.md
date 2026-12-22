# Release notes - v1.20.0 (draft)

Requirement baseline: BL-025 (recorded on deployment request D-023).

## Highlights

CR-032 adds review-oriented APICM maintenance automation while keeping accepted product knowledge
under configured owner/delegate control.

## New features (CR-032, REQ-071)

- Refresh reconciles recovered evidence and deduplicates pending proposals without changing
  accepted records.
- Changed evidence with a resolvable anchor can produce citation-only proposals that preserve the
  accepted claim.
- Configured owners and delegates can review citation-refresh proposals in one typed-confirmation
  batch. The preview binds proposal/record identity and citation metadata; each accepted record
  and evidence fingerprint is rechecked before writing. Stale and excluded items remain pending.
- Batch acceptance can resume proposal finalization after an interrupted write by the same
  reviewer.

## Changes

APICM remains opt-in and local. Refresh never accepts or rejects proposals. The individual
`proposal accept` command cannot accept citation-refresh proposals; a configured owner or delegate
must review the exact batch preview and type its confirmation.

## Fixes

No separate fixes are claimed.

## Known issues

Hosted governance CI and the Windows/Linux APICM matrix passed on the original candidate
`3923cc93226fb8f21cb2a9fe28135d42df236a28`, which still reported framework version 1.19.0.
The corrected candidate needs passing checks on its exact commit and owner review before
release execution. Nothing has been published under v1.20.0.

## Upgrade / migration notes

The approved plan expects no new runtime dependency or state migration. Confirm this against the
final candidate before publication.
