# Release-readiness review - v1.2.0 candidate

Date: 2026-12-04. Scope: CR-005/006. Reviewer: AI evidence preparation; human G4 review pending.

## Findings and follow-ups

| Severity | Finding | Follow-up |
|---|---|---|
| Medium | Legacy gate approvals are not retroactively bound to artifact hashes. | Preserve v1.1.0 compatibility; this G4 request reviews the new candidate only. |
| Medium | CR impact matching identifies explicit references, not all indirect impacts. | Require stakeholder review of candidate impacts before approving each CR. |
| Medium | Hosted CI and a live stakeholder intake walkthrough were not run for this uncommitted candidate. | Complete both before publishing; local test results do not substitute for hosted CI or stakeholder acceptance. |

## Release checklist

- [x] All 14 CR-005/006 implementation tasks (T-047–T-060) are done; tracker validation succeeds with four legacy warnings.
- [x] All 24 active must requirements have completed tracker trace coverage.
- [x] Local automated verification and documented workflow inspection are recorded in the
  [test report](../test/test-report-1.2.0.md): 135 tests passed on Python 3.12 and 3.14.
- [x] The [README](../../README.md) and [changelog](../../CHANGELOG.md) document the user-facing changes.
- [ ] Hosted governance CI and a live stakeholder walkthrough are not yet verified.
- [ ] An environment-specific deployment and rollback plan is not prepared; confirm target,
  method, maintenance window, and rollback expectations after G4 and before any deployment.

## Recommendation

**Go to G4 for human release-readiness decision; No-go to publish or deploy at this time.**
The local evidence satisfies the implementation/test evidence prepared in this session, while
hosted CI and live stakeholder acceptance remain open. Obtain and record G4 only after human
review of these limitations. Before publishing, run hosted governance CI and a notes-to-G1
walkthrough. Before deploying, prepare and obtain approval for an environment-specific plan.
This review authorizes neither publication nor deployment.
