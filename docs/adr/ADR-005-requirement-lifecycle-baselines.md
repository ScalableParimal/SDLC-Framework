# ADR-005: Govern requirements with content-bound baselines and tracked change requests

Status: Accepted (G2, 2026-12-04) · Date: 2026-12-04 · Requirements: REQ-019–REQ-026, REQ-028

## Context

The framework already uses a Python standard-library CLI, JSON state under `.sdlc/`, Markdown
artifacts, interactive human gates, and GitHub Actions. Its intake workflow can clarify source
notes, but requirement quality is weakly checked; the tracker permits planning before G1,
approvals are not bound to artifact content, approved snapshots are absent, and post-baseline
change requests and field-level requirement history are not tracked.

The user requires an IEEE 29148-aligned requirement lifecycle without replacing the existing
framework architecture or introducing new agents. CR-006 also requires exact content hashes:
approval metadata must not be written into an already approved SRS.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Workflow instructions and Markdown records only | Minimal code and familiar documents | Does not enforce the verified G1, change-approval, or work-pause gaps |
| Extend the existing tracker and workflows; store CRs and baselines in repository state/artifacts | Reuses the source of truth, is testable offline, and produces auditable history | Requires migration-aware validation and careful file integrity checks |
| Adopt an external requirements-management service | Rich review and identity features | Adds service credentials/dependency, splits the source of truth, and is outside the approved scope |
| Store CRs inside `.sdlc/project.json` | Fewer state files | Mixes CR lifecycle with project/gate metadata |
| Store CRs in `.sdlc/change_requests.json` | Follows the existing per-entity JSON pattern; simple legacy default to an empty list | Adds one state file and migration test |

## Decision

Extend `sdlc/tools/sdlc.py` and the existing intake, change, docs, planning, and lifecycle
workflows. Reuse the current SDLC agent; do not add a specialized agent or an external service.

- Use the existing G1 gate as the formal requirements approval. Hash each explicitly requested
  artifact using UTF-8 text with normalized line endings and SHA-256. Verify hashes immediately
  before and after the human confirmation; fail closed on changed or missing artifacts.
- On approved G1, create a numbered `docs/requirements/baselines/BL-<n>/` snapshot containing
  exact copies of reviewed artifacts and the requirement register. A manifest records the
  baseline ID, approver/time, CR IDs, source paths, and content hashes. Approval metadata is
  recorded in the manifest and audit history, not appended to the SRS after approval.
- Store change requests in the separate `.sdlc/change_requests.json`, selected by the user to
  match the tracker's existing per-entity JSON files. Markdown CR documents remain reviewable
  artifacts. Store all state changes through the tracker CLI and audit decisions in
  `.sdlc/history.jsonl`.
- The G1 request includes the exact hashes of the user-selected evidence, the requirements
  register, and the CR register. The SRS has a static document-control note directing reviewers
  to the baseline manifest and audit history for approval identity/time; the approved SRS is not
  edited to fill an approval table.
- Require human-only, interactive CR approval before a requirement edit. After the first G1,
  `req add/update` must reference an approved CR and an affected requirement ID. Subsequent G1
  approval commits the approved CR and changed requirements into a new baseline.
- Require G1 before creating tasks or milestones; require G1 for all work-state transitions and
  G3 for code work. Pause tasks linked to change-pending requirements until G1 is approved again.
- Store requirement revision numbers and old/new field values, CR ID, and time. Support replacing
  acceptance criteria explicitly as well as appending them.
- Treat legacy approved gates without hashes as unbound legacy approvals with warnings, not
  errors. Do not require old projects to recreate their prior baselines.
- Keep quality analysis advisory: deterministic vague-term checks warn and identify the
  requirement; human stakeholders decide wording and acceptance.
- Generate a preliminary Project Proposal after G1 and refresh it after G2/G3. Do not invent
  estimates, prices, target dates, or business inputs; use `[Input needed]` where unknown.
- Require non-blank `--by` for new gate, CR, and deployment decisions. Do not add an approver
  register; a local CLI cannot authenticate the name.

## Consequences

- Existing JSON formats remain readable; optional files/fields receive safe legacy defaults.
- Gate approvals must compare normalized content and preserve exact snapshot copies; tests must
  cover content drift, line endings, missing artifacts, and tampering.
- Requirement edits need explicit CR linkage and auditable old/new values. The tracker must
  provide a supported acceptance-replacement operation; direct `.sdlc/` edits remain prohibited.
- `validate` gains proposal checks and snapshot/approval integrity checks. Existing approved
  states without content hashes are surfaced as legacy rather than invalid.
- Reference-based impact analysis is advisory and must be reviewed by stakeholders.
- The architecture does not claim IEEE/ISO certification; it aligns the SRS structure and
  traceability practices with IEEE 29148 and lifecycle controls with ISO/IEC/IEEE 12207.
