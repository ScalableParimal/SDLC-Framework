# Changelog

Notable changes to the Agentic SDLC Framework are recorded here.

## R1.0 - Candidate (not released)

### Added

- Optional, profile-driven security scanning for SAST, dependency and container analysis, and
  secret detection, with passive DAST available only for explicitly authorized non-production
  targets.
- Normalized SARIF and Markdown reports, CycloneDX SBOM generation, advisory policy evaluation,
  redaction, and fixture-backed schema and integration tests.
- A manually dispatched GitHub Actions security workflow with gated opt-in, private report
  artifacts, and a summary that avoids exposing finding details.
- Security workflow documentation, a Copilot `/sdlc-security` prompt, and installer support.

### Security and release notes

- Security scanning remains disabled by default and advisory by default. Enabling scans requires
  an explicit opt-in; enforcement requires a separately recorded human decision.
- Automated and fixture-based checks are not a security certification. Live scanner execution
  and DAST against an external target were not part of this candidate's local test run.
