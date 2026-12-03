# Security testing and reporting — intake brief

## Context

The Agentic SDLC Framework should help teams test software for security vulnerabilities
throughout development and produce useful, reviewable security reports. This work is the
next framework improvement. GitHub Issues sync improvements are deferred until after it.

## Confirmed scope

- Support Static Application Security Testing (SAST).
- Support Software Composition Analysis (SCA), including dependency vulnerability checks.
- Support secret scanning.
- Support infrastructure-as-code and container scanning when those assets are present.
- Support opt-in Dynamic Application Security Testing (DAST). Run it only against a
  user-owned or explicitly authorized test target; do not assume production is in scope.
- Produce machine-readable SARIF, a human-readable Markdown report, and a CycloneDX SBOM.
- Map findings to CWE and CVSS where the tool provides these identifiers, and to OWASP ASVS
  controls where applicable. These mappings are references, not a certification claim.
- Fail CI for confirmed High/Critical findings or scanner failures; report lower-severity
  findings for review.

## Initial acceptance expectations

1. A security workflow can be run locally and in CI without exposing credentials in logs or
   reports.
2. The workflow runs applicable checks for the detected project stack and clearly marks
   checks that are not applicable or were not run.
3. Findings are available as SARIF for compatible code-hosting security views and as a
   Markdown report suitable for human review.
4. The report identifies the scanned commit, scan time, scope, tool and ruleset versions,
   result counts, severity, available CWE/CVSS references, and remediation guidance.
5. A CycloneDX SBOM is produced when dependency inventory can be generated.
6. CI blocks on scanner execution failures and confirmed High/Critical findings. Lower
   severities remain visible in reports.
7. DAST requires an explicit target and authorization confirmation and is opt-in.
8. The framework documents that automated scans do not replace threat modeling, secure
   code review, or authorized penetration testing, and does not claim that a clean scan
   proves the application is secure.

## Open decisions for intake

- Supported languages, build systems, and deployment types for the first implementation.
- Scanner/tool selection and whether any checks require paid products or hosted services.
- Definition of "confirmed" finding, false-positive triage, and time-bounded risk exceptions.
- Whether CI blocks on newly introduced findings only or all in-scope findings.
- Report retention, artifact access, and treatment of sensitive finding details.
- Security framework/control baseline version and whether project-specific profiles are needed.
