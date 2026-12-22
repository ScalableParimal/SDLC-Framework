# Release notes - v1.19.0

Requirement baseline: BL-024.

## Highlights

CR-031 adds an optional tester and QA toolkit. QA integration is disabled by default; testers
can run capabilities on demand, skip a step without treating it as passed, and use advisory
results without changing normal lifecycle behavior.

## New features (CR-031, REQ-073–REQ-076)

- Track defects with severity, priority, root cause, linked work, build context, and an
  independent, build-specific retest record.
- Review requirement testability, register stable acceptance-criterion IDs, and map criteria
  to test cases and levels.
- Record verification targets, test data declarations, build- and environment-scoped test
  runs, regression plans, UAT, and exploratory sessions.
- Report scoped QA metrics, maintain owned and expiring test quarantines, and record named
  acceptance of deferred defects.
- Select individual strict checks for G4 or deployment requests only when an owner explicitly
  enables them. No QA check is strict by default.

## Changes (CR-031)

The QA commands are available on demand in any lifecycle phase. Integration is opt-in and
defaults off; skips are audited and never count as passes. Existing bug tasks and lifecycle
approvals remain separate. G1–G4 and deployment decisions stay human-only.

## Fixes

No separate fixes are claimed in this release.

## Known issues and limitations

- QA run records distinguish declared manual outcomes from results returned by authorized
  named commands; neither substitutes for case-specific evidence.
- Some metrics report unavailable inputs when their denominator cannot be established.
- Actor names in QA records are self-reported.
- The toolkit has not been run against a real product build, environment, or regression plan
  for this release. Its integration remains disabled in this repository.

## Upgrade / migration notes

No runtime dependency or state migration is required. Existing bug tasks and projects without
QA configuration remain readable and retain their prior lifecycle behavior. Enabling QA or
selecting strict checks is an explicit owner decision.
