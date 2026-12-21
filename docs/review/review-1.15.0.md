# Release readiness review - v1.15.0

Date: 2026-12-16. Type: Release readiness. Reviewer: AI evidence preparation; human decision
pending.

## Scope and candidate identity

This review covers CR-023 / REQ-070 against approved baseline BL-016. Candidate version:
`1.15.0`. The implementation commit is
`df547c72cb0ded198cb197aa4e29ceddd43e4d66` on
`cr-023-deployment-supersession`; hosted governance run 49817886788 passed on that exact
commit. The current G4 materials include the v1.15.0 version, changelog, release notes,
deployment and rollback plan, updated documentation, and verified D-015 supersession state.

No new deployment request, tag, release draft, or publication is made or authorized by this
review. D-016 is the previously published v1.14.0 release; D-015 was retired in tracker state
after its replacement succeeded.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-023 | T3 | Deployment supersession changes whether an existing deployment approval can be used. | 309 local tests passed; the synthetic intake-to-release walkthrough passed; hosted governance run 49817886788 passed on the implementation commit; `validate` exits 0 with only legacy baseline warnings. | None recorded. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | Low | Legacy deployments D-001 and D-002 | Their requirement baselines are unlinked; validation reports warnings only. | Preserve legacy evidence as-is; do not infer baselines. | Accepted as known legacy warning; not a CR-023 blocker. |
| 2 | Low | GitHub governance workflow | The hosted run reports Node.js 20 deprecation warnings for checkout/setup-python. | Update action versions through normal change control. | Outside CR-023 scope; non-blocking. |
| 3 | Informational | User, developer, operations, and handover guides | Draft guides retain `[Input needed]` owner and operational details. | Complete and separately review before client handover. | Client handover is outside this release scope. |
| 4 | Low | `docs/release/release-notes-1.14.0.md` | The published v1.14.0 notes still say the candidate is not published. `gh release view` confirms the remote release is published and its body matches this file. | Correct the local and remote publication wording together through a separate owner-approved update; do not alter the published release in CR-023. | Pre-existing historical inconsistency; disclosed and outside this release scope. |

No open Critical or High findings were identified in the reviewed CR-023 scope.

## Release checklist

- [x] All tasks are done or cancelled; traceability covers REQ-070 with T-181–T-185.
- [x] T3 test exit criteria are met; see [test report](../test/test-report-1.15.0.md) and detailed
  [CR-023 evidence](../test/test-report-CR-023.md).
- [x] No open Critical or High findings.
- [x] README, user guide, developer guide, operations guide, CHANGELOG, and release notes cover
  the release scope. Draft guides are not represented as client-approved.
- [x] Documentation tracking is enabled and `docs status` reports no missing outcomes.
- [x] `validate` exits 0; the D-001/D-002 legacy baseline warnings are disclosed.
- [x] Candidate version and CHANGELOG identify v1.15.0.
- [x] Draft deployment and rollback plan is prepared.
- [x] GitHub Project dry run reports 0 planned writes and 303 unchanged.
- [x] D-015 is superseded by succeeded D-016; no deployment action was performed.
- [ ] Fresh human G4 decision for CR-023 / BL-016.

## Recommendation: **Go to fresh G4 review**

The CR-023 evidence is ready for human G4 review. This recommendation is not a G4 approval,
deployment approval, or authorization to create a tag, release draft, or publication. The
published v1.14.0 release remains unchanged.
