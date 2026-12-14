# ADR-015: Keep iterative business-analysis state in the local SDLC tracker

Status: Proposed for G2 review · Date: 2026-12-13 · Requirements: REQ-057–REQ-064

## Context

CR-018 adds multi-round elicitation, requirement maturity and ownership, linked questions and
decisions, change triage, immutable clarification addenda, and stakeholder-readable baseline
differences. The design must preserve content-bound G1 approvals, local Git-versioned state,
human-only decisions, backward compatibility, and the ability for unrelated existing work to
continue during a re-baseline.

The requester selected local JSON state, named draft-round snapshots, one addendum per
clarification, and a business format on `baseline diff`. Existing approved architecture uses the
Python standard library, `.sdlc/` JSON state, Markdown review artifacts, and the CLI as the state
writer.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Structured question/decision state | Dedicated CLI-managed `.sdlc/requirement_discussions.json`; maturity and ownership extend requirement records | Clear source of truth, stable IDs and validation, compatible with the existing tracker model | Adds a state file and requires migration tests |
| Structured question/decision state | Markdown-only records | Familiar and immediately readable | Weak ID allocation and state validation; difficult to enforce G1 blocking questions |
| Structured question/decision state | External requirements service | Rich collaboration features | Adds service, credentials and a second source of truth; outside the approved architecture |
| Discussion history | Immutable named bundles under `docs/requirements/discussions/` | BA-friendly, reviewable, comparable, and distinct from approved baselines | Uses repository storage and needs safe ID allocation |
| Discussion history | Git commits only | No additional artifacts or commands | Requires commit-oriented habits and is difficult to compare by discussion round |
| Clarification record | One immutable CL addendum per clarification plus a CLI-managed index | Preserves approved artifacts and gives each clarification direct baseline/REQ links | Adds a controlled record type and command |
| Clarification record | One append-only Markdown log | Fewer files | Less self-contained review and higher conflict risk |
| Business summary | Extend `baseline diff` with a business format | Reuses the authoritative baseline comparison and CR evidence | Adds another output format to the existing command |
| Business summary | Separate summary command or manual template | Separates concerns or offers more author control | Duplicates comparison logic or risks unsupported manual claims |

## Decision

1. Keep the existing standard-library CLI and local tracker as the sole writer of structured
   state. Extend requirement records with maturity, owners, endorsements and deferral metadata.
   Store questions, decisions and discussion-round metadata in
   `.sdlc/requirement_discussions.json`; store clarification index records in
   `.sdlc/clarifications.json`. Missing files and fields receive safe legacy defaults.
2. Keep requirement maturity (`proposed`, `in-discussion`, `agreed`) separate from the existing
   approval status. A deferred item remains visible with rationale and target release but is
   excluded from the active G1 baseline. Previously baselined requirements without owner fields
   remain agreed under their approved baseline; new or materially changed requirements need
   owner endorsements before becoming agreed.
3. Allocate stable Q/D IDs and link each record to sources and affected REQs. A blocking open
   question prevents G1; non-blocking questions remain visible. A decision that changes an
   approved requirement cannot bypass an approved CR or required re-baseline.
4. Capture each discussion round as an immutable bundle under
   `docs/requirements/discussions/RD-<n>/`, including the working SRS, register, Q/D export and
   a manifest. Round diffs are human-readable. These draft bundles are not approved baselines
   and do not satisfy a gate.
5. Add triage states to the existing CR registry. New CRs start `submitted`; BA triage records
   scope, priority and urgency before human approval/rejection. Deferred dispositions require a
   rationale and may return to triage with a new decision; withdrawn requests are terminal.
   Preserve existing states and legacy `proposed` records without rewriting them on load.
   Behavioral CRs become `baselined` through G1. A clarification-only CR becomes `clarified`
   only after its approved addendum is recorded.
6. Require an approved CR and explicit human no-behavior-change review for a clarification.
   Write one immutable CL-xxx Markdown addendum per clarification, linked to the approved
   baseline, REQ and CR. Do not modify the approved SRS, requirement register, baseline
   snapshot or baseline ID. Any normative wording, acceptance, priority, scope or ambiguous
   change follows the full G1 re-baseline path.
7. Preserve the last approved baseline separately from a pending G1 request. Pause tasks linked
   to affected REQs/CRs and tasks with unresolved impact; permit unrelated existing work under
   already-approved G1–G3 artifacts. Require owner confirmation before treating unknown impact
   as unrelated. Block new change-scope tasks and affected G2/G3 requests until the required
   approvals are complete.
8. Add `baseline diff --format business` as a deterministic summary derived only from approved
   baselines, linked CRs and recorded rationale. Keep JSON as the default output and Markdown
   output unchanged.
9. Keep GitHub Issues/Projects as a one-way projection. Do not sync Q/D, round or clarification
   records independently. Existing issue sync retains its dry-run and explicit-confirmation
   requirement.

## Consequences

- Business analysts gain repeatable, reviewable discussion history without changing the
  immutable-baseline model or relying on commit messages as the only meeting record.
- New state files and optional requirement fields require backward-compatibility and
  malformed-state tests. Existing approved requirements are not rewritten to add owners.
- A clarification addendum explains interpretation but does not replace normative approved
  requirement text. If that text must change, G1 is required.
- Task pausing depends on explicit REQ/CR links and owner-confirmed impact. Unknown impact
  remains paused; static `cr impact` matches are not treated as complete.
- The architecture adds no external service, database, credentials, background synchronization,
  or runtime dependency. G1–G4 and deployment approvals remain human decisions.
