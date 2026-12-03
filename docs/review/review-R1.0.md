# Review - Agentic SDLC Framework security capability (R1.0 candidate, 2026-12-03)

Type: Release readiness

Reviewer: AI (proposed); human review pending

## Findings

| # | Severity | Location | Finding | Suggested fix | Status |
|---|---|---|---|---|---|
| 1 | High | [CHANGELOG.md](../../CHANGELOG.md); [release-notes-R1.0.md](../release-notes-R1.0.md) | The R1.0 version label, changelog entry, and candidate release notes are now defined. This resolves the release-metadata gap; this candidate is not yet released. | Keep the candidate status until release readiness is approved. | Resolved |
| 2 | Medium | [test-report-R1.0.md](../test/test-report-R1.0.md); [sdlc-governance.yml](../../.github/workflows/sdlc-governance.yml) | The full suite and tracker validation pass locally on Python 3.12.10 and Python 3.14.7, but hosted CI has not run against this candidate. This working tree has no configured Git remote and contains uncommitted changes; dispatching against the remote default branch would test different code. | Publish the candidate to an authorized remote branch, then dispatch and review the governance workflow on that branch. | Open |

## Release checklist

- [x] All must requirements covered and verified in [traceability.md](../pm/traceability.md)
- [x] Agreed local test exit criteria met in [test-report-R1.0.md](../test/test-report-R1.0.md)
- [x] No open critical or high defects or findings - Finding 1 is resolved; no open high findings remain
- [x] Docs, changelog and version updated - candidate metadata is recorded in [CHANGELOG.md](../../CHANGELOG.md) and [release-notes-R1.0.md](../release-notes-R1.0.md)
- [x] Deployment and rollback plan - Not applicable to this framework-only change; no deployment is planned

## Evidence reviewed

- `python sdlc/tools/sdlc.py validate` returned `OK`.
- `py -3.12 sdlc/tools/sdlc.py validate` returned `OK`.
- `python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md` generated a matrix showing all 9 active must requirements covered.
- `python -m unittest discover -s sdlc/tools -v` and `py -3.12 -m unittest discover -s sdlc/tools -v` each reported 95 passed, 0 failed, and 0 skipped.
- The first Python 3.12 run had 13 import/setup errors because test dependencies were absent; installing declared requirements resolved them before the successful rerun.
- The test report explicitly limits its claims to fixture-based automated tests. No scanner binaries or external DAST target were run.
- All 28 tasks are done or cancelled. No separate critical/high defect is recorded in the task tracker.
- The user selected the `R1.0` candidate label. The changelog and release notes are prepared, but the candidate has not been released.
- `gh workflow list --repo ScalableParimal/SDLC-Framework` lists the hosted governance workflow. The local checkout has no Git remote and the candidate changes are uncommitted, so no workflow was dispatched against unrelated remote code.

## Recommendation: No-go

Do not request G4 yet. The R1.0 candidate metadata is prepared and local fixture-based test exit
criteria are met on both configured Python versions, but the hosted governance workflow has not
run against this candidate. The workflow run is authorized, but publishing the uncommitted
candidate to a remote branch requires separate approval.

Known limitations and risks remain documented in the
[delivery plan](../plan/delivery-plan.md), [architecture](../design/architecture.md), and
[ADRs](../adr/). In particular, fixture tests do not establish live scanner behavior, and
automated results are not a security certification. The product owner should review those
residual risks before any later Go recommendation. No risk acceptance is inferred here.
