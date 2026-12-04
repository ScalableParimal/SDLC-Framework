# Release notes - R1.0 candidate (2026-12-03)

Status: R1.0 has not been released. The prior G4 approval predates CR-003; refreshed local tests
pass, but hosted governance CI must be rerun before a new Go recommendation.

## Highlights

Adds optional, advisory-by-default security testing to the Agentic SDLC Framework while keeping
scan execution and DAST scope explicit and human-controlled.

## New features (REQ IDs)

- Opt-in security profiles and scanner orchestration for SAST, dependency/container analysis,
  and secret scanning (REQ-001 through REQ-004, REQ-006).
- Normalized findings, SARIF and Markdown reports, CycloneDX SBOM output, redaction, and policy
  evaluation (REQ-005, REQ-008, REQ-009, REQ-010).
- A manual GitHub Actions security workflow with gated execution and private report artifacts.
- A `/sdlc-security` Copilot prompt, security guidance, installer integration, and checked-in
  format schemas and synthetic fixtures.

## Changes

- Security checks are opt-in and advisory by default; enforcement requires a typed human decision.
- The governance workflow includes the declared security test dependencies and runs the framework
  tool suite.

## Fixes (BUG IDs)

No release-specific bug fixes were recorded.

## Known issues

- The [hosted governance run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/47167590203)
  passed on candidate commit `5468337` before CR-003 and does not cover the current candidate.
  See the [test report](test/test-report-R1.0.md) for current local evidence.
- Local test coverage uses synthetic scanner fixtures and fake command runners. No live scanner
  binaries or external DAST target were exercised; automated results are not a security
  certification.

## Upgrade / migration notes

No migration is required. Security scanning remains disabled unless the profile is enabled and
the runner is explicitly invoked with `--opt-in`. Review [security/README.md](../security/README.md)
before enabling scanners or configuring a DAST target.
