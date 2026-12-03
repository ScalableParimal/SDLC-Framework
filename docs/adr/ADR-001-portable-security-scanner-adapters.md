# ADR-001: Use portable, pluggable security scanner adapters

Status: Accepted · Date: 2026-12-03 · Requirements: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006

## Context

The framework needs opt-in security checks for Python, JavaScript/TypeScript (including React
and jQuery), and .NET. It should work locally and in CI without requiring one hosted vendor.
Different scanners emit different formats and have uneven stack coverage, so reports must
identify exactly what was and was not checked.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| One hosted application-security platform | Unified findings, policies, and reporting | Potential cost, account/plan requirements, and vendor coupling |
| One open-source scanner for all checks | Simple installation and configuration | No single scanner provides deep SAST, SCA, secrets, IaC, containers, and DAST coverage |
| Pluggable portable tools with a normalized report layer | Per-category tools; local/CI use; can surface per-stack gaps | More adapters and version maintenance; findings require normalization |

## Decision

Use pluggable portable scanner adapters, with these proposed defaults:

- **SAST:** Semgrep CE for Python and JavaScript/TypeScript. Its official support matrix
  identifies C# as community-supported and limited to C# 7.0/single-function analysis. Do not
  present this as deep modern-.NET coverage. Permit a .NET-capable provider such as CodeQL
  only after its terms, GitHub-plan requirements, and local/CI usage are reviewed. If no
  suitable provider is configured, report that .NET SAST is not fully covered.
- **SCA, IaC, containers, SBOM:** Trivy for filesystem dependency/misconfiguration scans and
  container image scans; generate CycloneDX SBOM output. Keep its scanner selection explicit.
- **Secrets:** Gitleaks for source and Git-history scanning, with full redaction in outputs.
- **DAST:** OWASP ZAP in pinned image `zaproxy/zap-stable:2.17.1`. Use
  `zap-baseline.py` for passive mode. Use `zap-full-scan.py` only in active mode after a
  target-bound typed confirmation. The CLI must display the exact configured URL beside the
  challenge and require the challenge verbatim: `ACTIVE DAST ` followed by the first 16
  uppercase hexadecimal characters of the SHA-256 hash of that URL (REQ-004). ZAP's traditional
  JSON output is a sensitive transient input because it can contain request evidence and query
  values; never publish or upload it as a raw artifact.
- **Normalization:** Convert scanner outputs to a common finding model and SARIF 2.1.0.
  Omit source snippets and scanner result messages from normalized outputs; keep only
  scanner/rule provenance and safe finding metadata. Retain the Trivy CycloneDX output as a
  separate private artifact after format validation.

The user explicitly selected the portable/open-source strategy and a pluggable SAST profile.
Tool versions and individual rulesets are pinned and tested during implementation, not assumed
to be current merely because an adapter exists.

The initial Semgrep CE profile pins CLI `1.188.0` and the
[`semgrep-rules` repository](https://github.com/semgrep/semgrep-rules/commit/a5ad1714f00c9f7fde980cab0ea1d6dc6d414fd2)
at commit `a5ad1714f00c9f7fde980cab0ea1d6dc6d414fd2`. It fetches only the Python and
JavaScript/TypeScript security rule directories (including jQuery and React rules) into a local
scan cache rather than bundling the rules: the [Semgrep Rules License v1.0](https://semgrep.dev/legal/rules-license)
limits use to internal business purposes and prohibits redistribution. Users must review that
license before enabling this profile.

The initial Trivy profile pins CLI `0.76.2`. Filesystem checks explicitly enable vulnerability
and misconfiguration scanners while leaving secret scanning to Gitleaks. Image scans run only for
image references explicitly supplied by the caller; missing references produce a coverage gap.
Trivy's vulnerability database remains time-varying, so normalized reports must capture its
available database metadata.

The Gitleaks profile pins CLI `8.30.1` and scans both the working tree and Git history. It writes
SARIF reports with full `--redact=100` redaction and uses a zero findings exit code so advisory
findings do not masquerade as scanner failures; command errors still remain failures.

## Consequences

- The report must show scanner versions, ruleset/database versions where available, selected
  stack profile, and omitted or unsupported checks.
- ASVS Level 2 is a control coverage target, not a result inferred from a clean scanner run.
  Control statuses come only from explicit manual evidence; absent and unlisted controls remain
  `not_tested`, and incomplete scanner output remains `incomplete`.
- Semgrep CE's documented C# limitations need to be visible until a suitable .NET adapter is
  configured.
- Trivy and Gitleaks overlap on secret scanning; configure the pipeline deliberately to avoid
  duplicate findings and to ensure secrets are redacted before artifacts are uploaded.

## References

- [Semgrep CE supported languages](https://docs.semgrep.dev/semgrep-ce-languages)
- [Trivy filesystem scanning](https://trivy.dev/docs/latest/guide/target/filesystem/)
- [Trivy SBOM generation](https://trivy.dev/docs/latest/guide/supply-chain/sbom/)
- [Gitleaks](https://github.com/gitleaks/gitleaks)
- [OWASP ZAP Docker scans](https://www.zaproxy.org/docs/docker/)
