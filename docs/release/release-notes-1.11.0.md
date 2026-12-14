# Release notes - v1.11.0

Requirement baseline: BL-011 (deployment D-011).

## Highlights

Support Business Analysts in refining requirements through multiple documented discussion
rounds, preserving stakeholder endorsements, and managing requirement changes after the initial
baseline.

## New features

- Track requirement maturity, deferrals, owners, and stakeholder endorsements separately from
  formal G1 approval (REQ-058, REQ-061).
- Record requirement-linked questions and decisions, and capture immutable discussion rounds
  with reviewable comparisons (REQ-059, REQ-060).
- Triage change requests and keep the current approved baseline effective while affected work is
  paused; allow confirmed unrelated work to continue (REQ-057, REQ-062).
- Record behavior-preserving wording clarifications as auditable addenda without replacing the
  approved baseline (REQ-063).
- Generate deterministic, business-readable summaries between approved requirement baselines,
  separating wording clarifications from normative changes (REQ-064).

## Changes

- G1 requires in-scope requirements to be agreed or explicitly deferred and blocks while a
  blocking question remains unresolved.
- Requirement-owner endorsements inform agreement but do not replace the human G1 decision.
- Requirement edits after G1 require an approved change request and record field-level history.

## Fixes

No separate bug fixes are included in this release scope.

## Known issues

- No product issues were identified in local or hosted verification. Hosted governance run
  49250340942 reported a non-blocking Node.js 20 deprecation notice for
  `actions/checkout@v4` and `actions/setup-python@v5`.
- Synthetic walkthrough confirmations are test fixtures and do not represent approvals in a
  real project.

## Upgrade / migration notes

No runtime migration or new external runtime dependency is required. Existing tracker records
remain readable; project teams should follow the updated intake and change workflows when
adopting the new requirement maturity, discussion, and clarification capabilities.
