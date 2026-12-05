# ADR-006: Link releases to baselines and generate auditable requirement editions

Status: Proposed (G2 pending) · Date: 2026-12-05 · Requirements: REQ-029–REQ-035

## Context

The framework now creates content-bound G1 snapshots and tracks approved requirement changes,
but a reader cannot identify which snapshot a release implemented or assemble baseline, CR,
revision, and release history in one place. A current SRS also cannot safely be labelled
"approved" after the gate because that would change the hashed artifact. Older projects have
change documents but no tracker records, and requirements lack an explicit subject-area field.

CR-007 was approved by ScalableParimal on 2026-12-05. This ADR records the design needed to
implement REQ-029–REQ-035 while preserving the existing Python CLI, JSON tracker, Markdown
artifacts, and content-bound approval model.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Release traceability | Record the latest approved baseline at deployment request | Simple, auditable, directly answers which approved requirements the release was based on | Legacy releases remain unlinked; a deployment does not prove every requirement was implemented |
| Release traceability | Infer a baseline later from release timestamps or Git commits | Avoids changing deployment records | Ambiguous, not tied to approval evidence, risks inventing history |
| Requirement history | Generate a deterministic report from tracker state, snapshots, and audit events | One authoritative view; no duplicate manually maintained history | Requires consistent historical records and explicit limitations |
| Requirement history | Maintain a manually edited consolidated history document | Human-readable | Duplicates tracker facts and can drift |
| Approved SRS | Generate an edition from an integrity-verified baseline | Approval metadata and exact approved text are together without modifying the snapshot | Generated outputs need drift checks |
| Approved SRS | Add mutable approval status to the working SRS | Familiar single file | Violates CR-006's exact-content approval invariant |
| Legacy CRs | Import as `historical` with explicit external-approval provenance | Preserves audit context without granting edit authority | Cannot claim those decisions are tracker-verified |
| Legacy CRs | Backdate them as tracker-approved CRs | Appears consistent with current registry | Falsifies the approval mechanism and can authorize edits incorrectly |
| Requirement areas | Store optional, explicit area values | User-controlled grouping; backward-compatible defaults | Existing requirements need a separate approved CR to assign areas |
| Requirement areas | Infer area from titles or source documents | Avoids manual tagging | Classification is ambiguous and can silently change over time |

## Decision

1. On `deploy request`, record the latest approved baseline ID in the deployment and audit
   event. Do not infer a baseline for existing deployments; display no linked baseline and
   report the limitation.
2. Provide a read-only deterministic `req report` command that derives initial and later
   approved requirements, CRs and field changes, deployments, and current state from tracker
   history and integrity-verified snapshots.
3. Provide `baseline edition BL-n` to generate a standalone edition using manifest metadata,
   revision history through that baseline, the snapshotted SRS verbatim, and a grouped appendix
   from the snapshotted requirements register. Never mutate the snapshot or working SRS.
4. Keep current gate status out of the working SRS header. Record status at submission in
   revision history; use the tracker and manifest for decisions. Validation warns when mutable
   approval status appears in the header.
5. Preserve JSON output as the default for `baseline diff`; add an explicit Markdown format
   with register differences and unified text diffs for changed snapshot artifacts.
6. Import older CR documents only as `historical` records with document hash and explicit
   external-approval provenance. They cannot authorize requirement changes or count as
   approved CRs in a G1 baseline.
7. Add optional explicit `area` metadata to requirements. Render missing values as `General`.
   Assigning areas to pre-existing requirement IDs requires a separate CR; do not infer them.
8. Use the existing Python standard library and tracker state. Do not introduce a database,
   third-party requirements service, background synchronization, or new agent.

## Consequences

- Deployment requests and reports become traceable to a baseline, but historical releases
  remain explicitly unlinked.
- Approved editions are reproducible derived artifacts. A changed output is reported as drift
  and is not silently rewritten by validation.
- Historical imports preserve context but make no claim that the tracker approved them. User
  confirmation is required before importing CR-001–CR-006.
- Existing projects remain readable without `area` or deployment `baseline_id`; missing areas
  display as `General`.
- The existing G1→G2→G3 governance order remains in force. Implementation planning and code
  work for these requirements follow G2 approval and the subsequent G3 plan approval.
