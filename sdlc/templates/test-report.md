# Test report ? <project> v<version>

Date: ? Commit/build: ? Environment:

## Summary
| Suite | Stage | Total | Passed | Failed | Skipped | Command |
|---|---|---|---|---|---|---|

## Failures and skips (all of them)
## Defects
| BUG | Severity | Status |
|---|---|---|

## Requirement coverage (from traceability.md)
| Suite or case | Mapped REQ IDs | Mapped task IDs | Status | Redacted evidence / coverage limits |
|---|---|---|---|---|

Record unrun and unsupported suites separately from skipped, failed or timed-out runs.
Include the exact selected command or a reference to its configuration fingerprint without
copying secrets or raw subprocess output into evidence.

## Verification freshness
| Stage | Command/configuration fingerprint | Candidate revision | Relevant-input fingerprint | Current / stale | Mapped REQ/task IDs |
|---|---|---|---|---|---|

Keep missing, stale, failed, skipped, unsupported, and unrun evidence distinct. Focused checks
are implementation feedback and do not substitute for the release regression. A gate-evidence
packet is an index of evidence, not a pass result or approval.

Unverified requirements or tasks:

## Optional QA outcomes (omit if unused)

| Run ID | Suite / case | Build / environment | Provenance (manual / command) | Outcome | Redacted reference |
|---|---|---|---|---|---|

Report quarantined and blocked outcomes separately. Command results do not prove individual
case outcomes. Keep UAT acceptance and exploratory findings separate from technical readiness.

| Readiness check | Pass / fail / skipped / unavailable | Scope, evidence and follow-up |
|---|---|---|

For reported QA metrics, include named builds, environment, UTC window, source counts,
and denominator or unavailable reason. No QA result approves G4 or deployment.

## Exit criteria ? met / not met (with reasons)
