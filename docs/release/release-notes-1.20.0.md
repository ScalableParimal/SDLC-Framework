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

Hosted governance CI and the Windows/Linux APICM matrix passed on candidate commit
`dad3de7341f836508ce2bc4caa6681f789f56c71`, which reports framework version 1.20.0.
The deployment request is approved and a draft release is authorized. Nothing has been
published under v1.20.0. The draft GitHub Release exists at
https://github.com/ScalableParimal/SDLC-Framework/releases/tag/untagged-8bf2a5e22ee646f0498c;
publishing it remains a separate owner decision.

## Upgrade / migration notes

The approved plan expects no new runtime dependency or state migration. Confirm this against the
final candidate before publication.
