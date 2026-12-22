# ADR-024: Opt-in tester and QA toolkit

Status: Proposed for G2 review · Date: 2026-12-21 · Requirements: REQ-017, REQ-018, REQ-020, REQ-049, REQ-051, REQ-052, REQ-073–REQ-076

## Context

CR-031 adds defect management, testability review, criterion-level coverage, case and run
records, regression planning, UAT, exploratory testing, metrics, quarantine, and test
environment/data declarations. The toolkit must improve tester outcomes without making QA a
mandatory lifecycle step. Existing behavior stays unchanged when integration is disabled;
explicit QA operations remain available on demand. No result may be inferred from task status or
reported as passed when skipped, unsupported, or unrun.

The approved framework architecture uses the Python standard library, CLI-managed local JSON in
`.sdlc/`, Markdown review artifacts, and the existing verification authorization path. The
decision therefore avoids new services, credentials, dependencies, and test runners.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| QA state | One versioned `.sdlc/qa.json` managed by the CLI | Simple atomic updates, one validation boundary, fewer cross-file consistency cases | File may grow as run history accumulates |
| QA state | Separate JSON files for configuration, defects, cases and runs | Smaller focused records and diffs | More files, cross-record references and partial-update cases |
| Automated test execution | Reuse existing named `verify` commands and authorization | Preserves established command review, isolation and evidence controls | Requires commands to be configured before automation |
| Automated test execution | Add a QA-specific runner | Tailored execution experience | Duplicates authorization and isolation policy; risks running discovered commands |
| Enforcement | One global strict switch applies every readiness check | Simple configuration | May block users on checks they did not intend to enforce |
| Enforcement | Owner selects named checks and enforcement points | Narrow, explainable, auditable and consistent with opt-in requirement | More explicit configuration |
| Verification identity | Record distinct named actors using the existing CLI convention | No new service; matches current audit model | Names are self-reported and are not authenticated identities |
| Verification identity | Require a new authenticated role/identity system | Stronger identity assurance | Adds credentials, infrastructure and a new authorization boundary not otherwise present |
| Metrics | Standard documented formulas with missing inputs marked unavailable | Comparable results when source data and scope are available | Requires clear denominators and observation windows |
| Metrics | Counts only | Lowest implementation complexity | Does not provide the requested defect density or derived rates |

## Decision

1. Store QA configuration and records in one versioned `.sdlc/qa.json`, written only by the
   SDLC CLI and audited through `.sdlc/history.jsonl`. Missing state means automatic integration
   is disabled. Keep reports under `docs/test/`; do not migrate legacy state on load.
2. Keep `qa.enabled` false by default. When false, do not add lifecycle prompts, warnings,
   strict checks, or GitHub Project QA fields. Explicit `qa` commands remain available on demand
   in any phase, including when automatic integration is disabled.
3. Use advisory behavior by default. Strict checks are individually selected by a named human
   owner. They may refuse only the configured G4 or deployment-readiness request. They do not
   block task transitions, test execution, `validate`, G1-G3, or ordinary progression. A skipped
   check is recorded as skipped, never passed, and can be run later.
4. Reuse the existing named `verify` command and authorization path for automated tests. The QA
   toolkit records manual results directly but does not discover, construct, or execute product
   commands. Existing command authorization, isolation, redaction and result-evidence rules
   remain authoritative.
5. Require a different declared actor name for fix verification than the recorded fixer. Use the
   existing CLI/audit convention and disclose that names are self-reported, not authenticated.
   Do not add a role service or credentials.
6. Define metrics with a named build/release scope and source counts: defect density is
   in-scope defects per thousand source lines when a reliable LOC denominator is available;
   leakage is post-release defects divided by all in-scope pre/post-release defects; removal
   efficiency is pre-release defects divided by that same total; reopen rate is reopened fixes
   divided by verified fixes; execution progress is executed cases divided by planned cases;
   pass rate is passed divided by passed-plus-failed runs. Report missing/zero denominators as
   unavailable and keep skipped, blocked, quarantined and unrun outcomes separate.
7. When QA is enabled, expose dedicated `Defect Severity`, `Defect Priority`, and `Defect Status`
   Project values through the existing preview-and-confirm sync path. Do not overload the
   existing requirement/task `Priority` or general `Status` fields. When QA is disabled, sync
   behavior and schema remain unchanged.

## Consequences

- Testers can explicitly invoke QA capabilities in any lifecycle phase without enabling
  automatic lifecycle integration.
- Project owners control whether checks are integrated and which named checks can block the
  G4/deployment-readiness request; human lifecycle and deployment approvals remain unchanged.
- Existing verification authorization remains the sole route to automated command execution.
- A single state file simplifies validation and atomic updates but requires a future reviewed
  schema change if run history growth makes partitioning necessary.
- Separate named actors improve traceability but do not prove identity. The framework must not
  represent this as authenticated independent verification.
- Metrics are only comparable when scope, observation window and denominators are available and
  consistent; reports must make those boundaries visible.
