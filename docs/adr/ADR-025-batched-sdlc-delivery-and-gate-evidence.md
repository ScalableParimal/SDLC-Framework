# ADR-025: Bounded SDLC delivery batches and evidence automation

Status: Proposed for G2 review · Date: 2026-12-22 · Requirements: REQ-038, REQ-049, REQ-051, REQ-072

## Context

CR-034 reduces repeated coordination for 7–10-task changes without reducing required evidence or
human decisions. The design must preserve G1–G4 and deployment approvals, the approved G3 task
scope, existing verification authorization, and GitHub's one-way projection from the tracker.
The current 4–5-hour cycle-time estimate is an uninstrumented observation, not a verified
baseline.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Batch authorization | Session-only reviewed task list | Smallest implementation; no new tracker schema | Weak recovery and audit of the exact authorized scope |
| Batch authorization | CLI-managed single-use record bound to the approved G3 plan and exact task IDs | Auditable, finite scope; stale plans fail closed | Adds schema and validation |
| Sync cadence | Preview every eligible tracker transition | Each change reconciles immediately | Repeats previews and confirmations within one bounded run |
| Sync cadence | One fresh preview after each bounded batch, plus separate G4/deployment previews | Reduces repeated previews while retaining explicit external-write control | Pending outcomes need durable tracking |
| Gate evidence | Render a packet only in CLI output | No generated files | No durable, hash-bound review artifact |
| Gate evidence | Deterministic Markdown packet under `docs/review`, included by hash in the request | Reviewable and reproducible | Adds generated artifacts that must be regenerated when inputs change |
| Timing source | Manual start/stop markers for every stage | Can provide fine-grained intervals | Adds interactions and may distort the process being measured |
| Timing source | Derive from structured tracker, verification, sync, deployment, and CI-provenance events | Low overhead; auditable and privacy-bounded | Some intervals remain unavailable when source timestamps are missing |
| Verification cadence | Run the full regression set after every task | Immediate broad feedback | Repeats expensive checks and does not bind one result to a completed candidate |
| Verification cadence | Focused approved checks during implementation, then one current release regression on the completed candidate | Preserves early feedback while avoiding redundant full runs | Candidate changes invalidate and require reruns |

## Decision

1. Use a CLI-managed, single-use batch authorization bound to the approved G3 plan fingerprint
   and the exact owner-named task IDs already in that plan. The finite task list is the batch
   limit; do not add a numeric cap. Check dependencies and approved scope before each task,
   follow the planned dependency order, and stop on scope drift, out-of-scope changes, missing
   evidence, or failed required checks. A stopped batch requires fresh authorization to restart
   or continue its remaining tasks.
2. Keep task transitions and evidence individual. Batch authorization permits starting the named
   work but does not permit task completion without existing evidence, omit documentation
   outcomes, bypass human review, execute discovered commands, or extend standing grants.
3. Group eligible tracker changes into one fresh, complete Project preview at batch completion
   or stop. Apply only after explicit per-run confirmation. Keep separate previews before G4 and
   deployment requests. Persist declined, failed, or unapplied sync actions in CLI-managed
   tracker state with a preview fingerprint and checkpoint; resolve them only when a later
   successful sync covers those actions.
4. Run approved focused checks during implementation. Run the approved release regression set
   once for a completed candidate while its evidence is current. Bind verification results to
   the command/configuration fingerprint, candidate revision, and relevant-input fingerprint;
   rerun when those inputs change. Retain all required hosted CI and distinguish failures,
   skips, coverage gaps, unsupported checks, and unrun checks.
5. Generate a deterministic Markdown gate-evidence packet under `docs/review/gate-evidence/`
   and include its hash in the gate request. The packet assembles current tracker records,
   approved artifact hashes, traceability, local validation, verification results, open
   questions, and pending sync status. Generation is read-only with respect to source artifacts
   and cannot request or approve a gate or authorize deployment.
6. Derive cycle-time reports from structured tracker, verification, sync, deployment, and
   recorded CI-provenance events. Report the interval from CR approval to recorded
   release/deployment, stage intervals, missing timestamps, and overlaps; never invent or
   double-count durations. Prospectively measure a comparable 7–10-task CR under the current
   workflow and agree an improvement target only after measuring the baseline.

The owner selected these options for G2 review. This ADR is not accepted until G2 approval.
It extends, but does not replace, the existing controls in ADR-004, ADR-007, ADR-011, ADR-023,
and ADR-024.

## Consequences

- The tracker needs a versioned, CLI-managed batch record and durable pending-sync records.
- Gate packets and timing reports are generated artifacts; stale or missing inputs remain
  visible rather than being presented as verified.
- No extra runtime dependency, external identity service, raw CI log fetch, or automatic
  product-command execution is introduced.
- T3 remains required because CR-034 expands owner-authorized batch behavior under REQ-072.
  Verification must include focused boundary tests, hosted governance CI, and an intake-to-
  release synthetic walkthrough that never creates real approvals.
- G2 approval does not authorize implementation. Affected G3 planning must be approved before
  production code is written.
