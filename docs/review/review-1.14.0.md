# Agentic SDLC Framework corrected release-readiness review - v1.14.0

Date: 2026-12-16. Type: Corrected release readiness. Reviewer: AI evidence preparation.
The prior G4 decision applies to earlier artifact hashes; this corrected evidence requires a
fresh human G4 decision.

## Scope and candidate identity

This review covers CR-022 / REQ-069 against approved baseline BL-015. Candidate version:
`1.14.0`. The existing annotated tag currently targets
`69adeeb925b962e2e20e4b22784658e6e80baa6e`; the corrected release materials will require a new
candidate commit and hosted governance run before that tag can be updated. The owner
selected a framework release with four draft example guides. No client
handover, support commitment, or licence determination is included. The implementation and
task completion were previously verified on `314a47982c48426afb75315cb779638fe87e7b48`;
the release candidate also includes the four guides, backfill, and documentation enablement.

Evidence reviewed: [CR-022 test report](../test/test-report-CR-022.md),
[traceability](../pm/traceability.md), [BL-015](../requirements/baselines/BL-015/manifest.json),
[ADR-018](../adr/ADR-018-product-documentation-lifecycle.md), the four generated guides,
`docs status`, `validate`, and the GitHub Issues sync dry-run. The corrected notes and test report
now distinguish the successful CI run on the existing tag target from verification still required
for the corrected candidate.

## Verification tier evidence

| CR | Required tier | Rationale | Evidence reviewed | Owner risk acceptance (if any) |
|---|---|---|---|---|
| CR-022 | T2 | CLI behavior and assistant-facing workflows changed. | 301 tests passed in the prior local verification; T-180 completed the targeted walkthrough. The existing tag target `69adeeb925b962e2e20e4b22784658e6e80baa6e` passed hosted governance [run 49755634153](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/49755634153). A new run on the corrected candidate is still required. | None recorded. |

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | Candidate revision | Hosted CI passed on the existing tag target, before correction of the release evidence. | Verify hosted CI on the corrected candidate SHA before any tag update or publication. | Pending |
| 2 | Release gate | G4 approval | The prior G4 approval is bound to the earlier artifact hashes and does not cover these corrected materials. | Request fresh G4 for CR-022 / BL-015 and obtain the human decision before release. | Pending |
| 3 | Medium | `docs status` | Documentation is enabled, with no missing outcomes. With tracking enabled, `validate` exits 0 with the known D-001/D-002 legacy warnings. | Keep documentation and outcomes current. | Resolved |
| 4 | Medium | Four product guides | The owner reviewed these as drafts and confirmed that document owners, support, platform support, licence terms, and operations facts are not established. | Keep `[Input needed]` fields. Confirm these facts and obtain acceptance before any separate client handover. | Outside approved framework release scope; handover not ready |
| 5 | Deployment | Deployment approval | D-015 is approved for the original candidate. The CLI does not allow re-approving an approved deployment record. | After fresh G4, create a new deployment request for the corrected candidate and obtain human approval. | Pending |
| 6 | Release control | Existing tag | The unpublished `v1.14.0` tag points to the original candidate SHA. | Do not retarget until the corrected SHA has passed CI and the owner explicitly approves the exact tag update. | Pending |

The previous `issues sync --dry-run` reported 0 creates, updates, closes, reopens, or links;
294 items unchanged. No live sync was run. Refresh the preview before the new deployment request.
D-015 was approved for the original candidate, but no deployment was executed. A new deployment
request and approval are required for the corrected candidate.

## Release checklist

- [x] CR-022 / REQ-069 is covered in the generated traceability matrix.
- [x] Local framework and documentation test exit criteria pass.
- [ ] Hosted governance CI passes on the corrected v1.14.0 candidate revision.
- [x] No open high-severity readiness findings for the framework release scope.
- [x] Documentation enforcement is enabled as the owner selected.
- [x] The four guides are labeled as draft examples; client handover is outside release scope.
- [ ] Fresh CR-022 G4 decision is recorded for the corrected artifact hashes.
- [x] Candidate notes, changelog, and `sdlc/VERSION` identify v1.14.0; publication is not claimed.
- [x] Previous GitHub Issues sync preview showed no outstanding changes.

## Recommendation: **No-go until corrected candidate evidence is complete**

The corrected materials are not yet ready for G4 approval: hosted governance must pass on the
corrected candidate first. This review does not approve publication or client handover. After
the fresh G4 decision, a new deployment request and approval are required. Publication still
requires separate explicit owner authorization.
