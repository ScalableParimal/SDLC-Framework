# Architecture & design — Agentic SDLC Framework security capability

Version: 0.1 · Status: Approved (G2, 2026-12-03) · ADRs: ADR-001, ADR-002, ADR-003

## 1. Overview and architectural style

Add an opt-in security-testing layer to the existing Python tracker and GitHub Actions
framework. Projects choose whether to enable it. A common runner invokes portable,
category-specific scanner adapters, normalizes their outputs, creates a human-readable report,
SARIF 2.1.0 and a CycloneDX SBOM where dependency inventory is available.

The feature is off by default. Advisory mode does not block ordinary SDLC progression. Projects
may opt into enforcement; a human can record a time-bounded risk decision through the terminal
CLI to proceed past an accepted finding. No scan or report claims that software is secure.

## 2. Context diagram

```mermaid
flowchart LR
  dev[Developer / security reviewer] -->|explicit opt-in| cli[SDLC security CLI and workflow]
  profile[Project security profile] --> cli
  source[Source, lockfiles, IaC, container image] --> scanners[Scanner adapters]
  cli --> scanners
  target[Authorized non-production URL] -->|optional passive or approved active DAST| zap[OWASP ZAP]
  cli -->|one-time explicit authorization| zap
  scanners --> normalize[Finding normalizer and policy evaluator]
  zap --> normalize
  normalize --> report[Markdown report and SARIF]
  normalize --> sbom[CycloneDX SBOM]
  report --> artifact[Private local / CI artifacts]
  sbom --> artifact
  human[Human risk decision] -->|terminal CLI, explicit record| tracker[.sdlc tracker and audit history]
  normalize --> tracker
  artifact --> reviewer[Human review / G4]
```

## 3. Containers / components

| Component | Responsibility | Proposed technology | Requirements |
|---|---|---|---|
| Project security profile | Opt-in, stack detection, scanner choices, advisory/enforcement mode, DAST scope | `security/security-profile.yml`; default `enabled: false`, `mode: advisory` | REQ-001, REQ-002, REQ-003, REQ-010 |
| Security workflow entry point | Run scans only when explicitly selected; explain status and ask for review | `/sdlc-security`; `python sdlc/tools/security_ci.py` | REQ-001, REQ-010 |
| SAST adapter | Scan source for code-level findings | Semgrep CE for Python/JS/TS; pluggable .NET provider; optional CodeQL only after terms/availability review | REQ-002, REQ-003, REQ-006 |
| SCA / IaC / container adapter | Detect known vulnerable dependencies, IaC misconfiguration, and image risks | Trivy filesystem/image scanners with explicit scanner selection | REQ-002, REQ-005, REQ-006 |
| Secret adapter | Scan current source and Git history with redaction | Gitleaks | REQ-002, REQ-008 |
| DAST adapter | Scan only the configured non-production target | Pinned ZAP Docker image; passive baseline by default; active scan requires a target-bound typed authorization | REQ-004 |
| Finding normalizer | Convert supported scanner formats to one finding model; calculate new vs baseline findings; map references | Python standard-library module; schema-versioned JSON internally | REQ-004, REQ-005, REQ-006, REQ-009, REQ-010 |
| Report and SBOM generator | Produce human report, SARIF and dependency inventory | Markdown + SARIF 2.1.0; Trivy CycloneDX output | REQ-005, REQ-006, REQ-008, REQ-009 |
| Policy and risk-decision CLI | Enforce optional profile, record accepted finding IDs and incomplete-scan acknowledgements | `security policy`, `security decision record`; interactive typed human confirmation | REQ-010 |
| Private artifact publisher | Store scan evidence without committing it by default | Ignored local output; GitHub Actions artifacts following repo retention/access policy | REQ-005, REQ-008, NFR-003, NFR-004 |
| G4 review integration | Summarize findings or an explicit not-run state for human release review | Existing review workflow; no automatic G4 block solely from advisory findings | REQ-001, REQ-009, REQ-010 |

## 4. Data model

| Record | Key fields | Storage |
|---|---|---|
| Security profile | enabled, mode, stack profile, selected scanners, DAST mode and authorized target policy | `security/security-profile.yml` |
| Scan run | run ID, commit, start/end timestamps, status (`disabled`, `not_run`, `complete`, `findings`, `incomplete`), scope, scanner/ruleset/database versions, artifact paths | Generated report and tracker history via CLI |
| Finding | stable tool/rule ID, fingerprint, source location or dependency, normalized/source severity, CWE/CVSS when available, safe title and remediation | Normalized scan output; source snippets and scanner messages are omitted |
| ASVS coverage | standard, control ID, status (`verified`, `failed`, `not_tested`, `not_applicable`), evidence references, reviewer, rationale | Explicit JSON evidence input and Markdown/SARIF reports |
| Risk decision | finding IDs or incomplete check, decision, owner, approver, rationale, compensating control, recorded time, expiry | `.sdlc` state through CLI only; append-only history event |
| SBOM | CycloneDX document, project/component identity, dependency inventory, generation tool/version, commit | Private scan artifact |

Raw secret values are never stored. A risk decision does not change a finding to fixed and does
not convert an incomplete scan into a successful scan.

The manual coverage input is JSON with `schema_version: 1` and a `controls` array. Each entry
contains exactly `standard`, `control_id`, `status`, `evidence`, `reviewer`, and `rationale`;
`standard` is `ASVS-v5-L2` or `WSTG`. `verified` and `failed` entries require evidence,
reviewer, and rationale; `not_applicable` requires reviewer and rationale. Missing evidence
creates `not_tested` coverage summaries for both standards. A scanner result never changes a
coverage status.

## 5. Interfaces / API outline

### Project configuration

```yaml
security:
  enabled: false
  mode: advisory
  stacks: auto
  scanners:
    sast: semgrep-ce
    sca_iac_container: trivy
    secrets: gitleaks
    dast: zap
  dast:
    enabled: false
    mode: passive
    environment: non-production
    target: null
```

Active DAST must require a target explicitly configured as non-production plus a typed human
authorization command bound to that target. Configuration alone is not authorization.

### Security commands and Copilot workflow

```text
python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml --preflight
python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml \
  --output security-output --opt-in
python sdlc/tools/sdlc.py security policy check --profile security/security-profile.yml \
  --report security-output/report.sarif
python sdlc/tools/sdlc.py security decision record \
  --profile security/security-profile.yml --report security-output/report.sarif \
  --finding <id> --owner <name> --rationale "<reason>" \
  --mitigation "<control>" --expires YYYY-MM-DD --by "<name>"
python sdlc/tools/sdlc.py security decision acknowledge-incomplete \
  --profile security/security-profile.yml --report security-output/report.sarif \
  --owner <name> --rationale "<reason>" --by "<name>"
```

Use `/sdlc-security` for the interactive Copilot workflow and [security/README.md](../../security/README.md)
for setup and operating instructions. The scan command requires both `--opt-in` and
`security.enabled: true`; otherwise it does not run scanners. Findings in advisory mode do not
fail the SDLC workflow. In enforcement mode, a human may record a finding-specific, expiring
decision in the interactive CLI. Risk decisions are accepted only when the profile is enabled
in enforcement mode, the finding is present in the supplied SARIF, and its severity is High or
Critical. Critical decisions may last at most 30 days; High decisions at most 90 days. Findings
remain visible with the decision rationale and expiry. Incomplete scanner execution stays
incomplete; a separate human acknowledgement is bound to the run ID and SHA-256 of the exact
report and does not convert it to passed. Decisions are stored in
`.sdlc/security-decisions.json` and matched to typed human events in `.sdlc/history.jsonl`;
`sdlc validate` detects missing or altered records. Enforcement evaluates every High/Critical
finding in the supplied report; this CLI does not yet compare reports against a separate baseline.

### CI and outputs

The normalizer accepts Semgrep JSON, Trivy JSON, and redacted Gitleaks SARIF. It preserves
scanner/rule identifiers, derives opaque stable fingerprints, and retains locations, source
severity, and available CWE/CVSS or remediation data while omitting source snippets and scanner
result messages. ZAP traditional JSON is a sensitive transient input: its request evidence and
query values must not be copied to Markdown/SARIF or uploaded as a raw artifact. Semgrep
`ERROR`/`WARNING`/`INFO` are presented as High/Medium/Low normalized severities, with the
original severity retained; Gitleaks SARIF levels use the same presentation mapping. Unknown
severity remains `unknown`. A scan-level error or unsuccessful invocation makes the combined
report `incomplete`, even when findings were emitted.

Markdown and SARIF reports record commit, time, scope, tool/ruleset/database versions, coverage
gaps, and CycloneDX artifact paths. Trivy's vulnerability database is time-varying; when its
version is unavailable, the report explicitly says it was not recorded. CycloneDX output is
checked for its format, specification version, and component structure before being retained.
Only explicit manual evidence can produce a control-level `verified`, `failed`, or
`not_applicable` status; absent and unlisted controls remain `not_tested`.

- Keep the security workflow separate from the ordinary build/test workflow.
- Do not run scans on every product by default. Project owners may enable it in the profile or
  invoke the workflow manually.
- The GitHub security workflow is `workflow_dispatch`-only, requires a separate boolean opt-in,
  and runs only when `security.enabled` is also true. It has read-only repository permissions,
  does not add a required check, uploads only normalized reports and validated SBOMs as workflow
  artifacts using repository/organization retention defaults, and limits the public summary to
  status and finding counts. Raw scanner output is kept in a temporary directory and discarded.
- The CI runner executes passive ZAP baseline scans only when DAST is enabled in the profile with
  an explicit non-production target. Active DAST is not run in CI because it cannot obtain the
  required typed human authorization; the report remains incomplete rather than implying success.
- In advisory mode, scanner findings and execution failures are surfaced as report states and
  warnings, not silent success or automatic lifecycle blocks. The CI step is soft-fail in this
  mode while preserving its warning and incomplete status in the run summary and artifacts.
- In enforcement mode, High/Critical findings in the supplied report fail the security check
  unless a valid recorded decision covers them. Invalid/expired decisions do not suppress a finding.
- Scanner execution failures remain incomplete even when acknowledged. In advisory mode they
  do not block unrelated work; in enforcement mode a separately recorded human
  `acknowledge-incomplete` decision is required to continue, and the report retains the gap.
- Upload SARIF, Markdown, and SBOM privately as CI artifacts. The public job summary only shows
  status and counts. Use repository/organization retention settings.
- `docs/review` and G4 summaries reference the run ID/report without copying sensitive finding
  details into public-facing artifacts.

## 6. Non-functional design

| NFR | Approach | Verification |
|---|---|---|
| NFR-001 Reproducibility | Record commit, scan time, scanner and rule/database versions, and profile | Report schema tests using fixture scan outputs |
| NFR-002 Safe operation | DAST off by default; exact authorized non-production target and typed approval for active mode | Negative tests prove missing/mismatched authorization invokes no DAST |
| NFR-003 Privacy | Full secret redaction, restricted CI artifact access, no generated reports committed by default | Seeded-secret tests inspect logs and all generated files |
| NFR-004 Interoperability | Validate SARIF 2.1.0 and CycloneDX output against published schemas | Schema-validation tests in CI |
| NFR-005 Honest reporting | Separate disabled, complete, findings, incomplete, not-tested and not-applicable states | Fixture tests cover each state and ensure none is mislabeled passed |

## 7. Security (authorization, secrets, threats + mitigations)

| Threat | Mitigation |
|---|---|
| DAST used against an unauthorized or production system | DAST opt-in; non-production target allowlist; active mode requires separate typed CLI authorization; no target inferred from repository URLs |
| A scanner emits a discovered credential into SARIF or logs | Gitleaks full redaction; normalize and redact before output; seeded-secret tests; do not upload raw scanner output unless verified safe |
| Malformed scanner output injects content into Markdown/SARIF | Parse as data, escape Markdown/HTML fields, validate schemas, do not execute report content |
| Optional mode falsely appears secure | Disabled and incomplete states are explicit; no "clean" result without completed checks; ASVS controls not automatically passed |
| Risk exception hides a permanent vulnerability | Finding-specific decision, owner, rationale, mitigation, expiry (Critical 30 days / High 90 days), audit log; expired decisions stop suppressing |
| Tool or vulnerability database is stale or compromised | Pin tool versions/actions; record database versions; update through reviewed dependency changes; report stale/unavailable data |
| Sensitive report leaks through public workflows or commits | Private CI artifacts, repository retention, no detailed findings in public summaries, ignored local output |

## 8. Deployment view (environments, hosting, CI/CD)

- Run locally with explicitly installed scanner CLIs or pinned containers.
- For GitHub Actions, use a separate manually invoked or explicitly enabled workflow. Do not
  make it a required check for new adopters.
- Use pinned action/container versions and read-only workflow permissions except where SARIF
  upload specifically requires additional repository permissions.
- Restrict artifacts to repository collaborators and follow repository/organization retention.
- DAST targets are test/staging only. Production is excluded from this design.

## 9. Test strategy outline

- Unit tests for profile validation, stack detection, normalization, severity mapping,
  new-vs-existing fingerprinting, exception expiry, and nonblocking advisory behavior.
- Fixture tests for Semgrep, Trivy, Gitleaks, and ZAP output. Do not use real credentials or
  run active probes against external systems.
- Integration tests with local fixture projects for Python, JavaScript/TypeScript, and .NET;
  assert unsupported scanner coverage is reported rather than silently passed.
- Safety tests: disabled means no scanner subprocess; DAST without a matching authorization
  means no target request; active DAST requires a separate human confirmation.
- Report tests: SARIF and CycloneDX schema validation, Markdown escaping, redaction, and
  `not tested`/`incomplete` status preservation.
- Policy tests: advisory findings do not block; enforcement fails only for configured
  thresholds; valid human decisions permit continuation without hiding the finding.

## 10. Risks and open issues

- Semgrep CE's C# profile is community-supported and limited to C# 7.0/single-function
  analysis. An adequate modern-.NET SAST provider must be selected or the report must call out
  the coverage gap.
- ASVS Level 2 has controls that cannot be verified by automated scanners. The first release
  needs an evidence-based manual coverage input and must report untested controls.
- Exact scanner versions, advisory sources, false-positive confirmation rules, and report
  artifact settings must be validated during implementation.
- GitHub Actions artifact access and retention depend on repository/organization settings.
- A human override is an explicit risk decision, not a security pass; the report must retain
  the finding and its expiry.
