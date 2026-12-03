# ADR-003: Keep security artifacts private and use repository retention

Status: Accepted · Date: 2026-12-03 · Requirements: REQ-005, REQ-006, REQ-008, NFR-003, NFR-004

## Context

SARIF, SBOMs, and security reports can reveal dependency inventory, file paths, vulnerability
details, and operational information. The user wants artifacts private to repository
collaborators and to follow the repository's configured artifact retention.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Commit all generated reports to the repository | Easy to version and review | May expose sensitive findings broadly and create noisy diffs |
| Upload as private CI artifacts using repository retention | Access-controlled through the repository; avoids generated-file commits | Availability and retention depend on GitHub settings |
| Store only a short summary | Lower disclosure risk | Insufficient evidence for remediation and audit |

## Decision

- Generate detailed scan output under an ignored local report directory and upload the
  sanitized report, SARIF, and CycloneDX SBOM as private GitHub Actions artifacts.
- Do not commit generated findings by default and do not place detailed vulnerability data in
  a public workflow summary. The summary contains only status, counts, and a private artifact
  reference.
- Use the repository or organization artifact retention policy rather than hard-coding a
  retention duration. Confirm that policy during project setup.
- Redact secret values before writing any report or artifact. Preserve enough location and rule
  context for remediation without including the credential itself.

## Consequences

- Local and CI report paths and access behavior must be documented.
- The workflow must fail visibly if it cannot redact or safely package output.
- Repository owners are responsible for configuring appropriate artifact access and retention.
