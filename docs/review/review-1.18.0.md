# Release-readiness review - v1.18.0 (2026-12-21)

Scope: CR-030 against BL-023; reviewed tag candidate
`7c7e07e10e73008152f2ea43f2e7423fd9eea1d9`. Reviewer: AI (recommendation for human decision).

## Verification tier evidence

| CR | Tier | Rationale | Evidence reviewed | Owner risk acceptance |
|---|---|---|---|---|
| CR-030 | T3 | Scoped standing authorization and task-review bypass change approval behavior. | [Versioned test report](../test/test-report-1.18.0.md), CR-030 readiness evidence, APICM and governance runs on the exact code candidate, current traceability. | Restricted pilot approved: per-run verification consent; no reusable Sandbox grants or custom VS Code auto-approval. This is not acceptance of unverified isolation. |

## Findings

| Severity | Finding | Before G4 |
|---|---|---|
| Medium (restricted pilot limitation) | Windows Sandbox runtime isolation was unavailable for live verification. | Do not issue reusable verification grants; keep per-run consent. |
| Medium (restricted pilot limitation) | Active VS Code terminal approval settings and harness scope were not verified. | Keep custom VS Code auto-approval disabled. |

## Release checklist

- [x] All tracker tasks are done or cancelled; T-220 is complete.
- [x] Focused T3 walkthrough, documentation tests, and tracker validation passed.
- [x] APICM matrix and SDLC governance passed on the reviewed code candidate.
- [x] README and business/developer/operations guides describe CR-030; changelog and candidate version metadata identify v1.18.0.
- [x] Traceability was regenerated; documentation status reports no missing outcomes.
- [x] Pre-G4 GitHub Project dry run reported 355 unchanged items and zero changes; no live writes were needed.
- [x] Owner-selected restricted pilot limits are recorded; no grant reuse or custom VS Code auto-approval is enabled.
- [ ] Fresh human G4 approval for this exact review and candidate. The prior G4 approval predates the CR-030 G1-G3 decisions and the v1.18.0 review.
- [ ] Separate human approval for the deployment request, which is not yet created.

## Recommendation: Go for the restricted pilot, pending fresh G4

The CR-030 test evidence and hosted checks pass on the reviewed code candidate. The unverified
Windows Sandbox and VS Code paths remain disabled under the owner-approved restricted pilot.
Recommend a fresh human G4 review for v1.18.0 with those limits intact. This recommendation is
not G4 approval or deployment authorization. The GitHub Release must use the exact reviewed code
candidate, not the later commit that records the review; the approved baseline is BL-023.
