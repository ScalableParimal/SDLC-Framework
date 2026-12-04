# CR-006: Preserve exact approval hashes without editing the approved SRS

Requested by: ScalableParimal · Date: 2026-12-04 · Urgency: Medium · Status: Approved

## Description and rationale

During CR-005 design, a conflict was identified between:

- REQ-023, which requires G1 to bind approval to the exact line-ending-normalised content of
  every reviewed artifact; and
- REQ-027, which requires the G1 approver and approval time to appear in the SRS approvals table.

Writing the G1 approval into the SRS after approval changes the artifact that G1 approved. This
change request preserves exact content binding and records approval identity in the baseline
manifest and audit history instead of modifying the reviewed SRS.

Decision on the design direction: ScalableParimal selected exact artifact hashes with
manifest/audit-only G1 approval metadata on 2026-12-04. ScalableParimal formally approved this
change request on 2026-12-04.

## Impact analysis

| Area | Impact |
|---|---|
| Requirements (REQ IDs) | REQ-027 was already baselined with the conflicting SRS-table criterion. Retire REQ-027 and add REQ-028 as its replacement, preserving the mandatory named approver while removing the SRS-table requirement. Keep approver and time in audit history, the baseline manifest, and CR records. REQ-023 remains unchanged: gate hashes cover exact line-ending-normalised artifact content. |
| Design / ADRs | G1 approval must not rewrite a hashed artifact. The baseline manifest records the reviewer, approval time, and hashes of the exact reviewed files. No design decision to exclude SRS sections from content hashes. |
| Tasks | No implementation task is authorized by this change. After approval and G1 re-baselining, update design and delivery planning as required. |
| Tests | Test that G1 approval does not change any reviewed artifact and that the manifest and audit history include the approver and approval time. |
| Deployed environments | No effect on v1.1.0 or any deployed environment. |
| Effort / schedule / risk | Small requirement/documentation adjustment; requires an approved CR and G1 re-baseline before G2. Without it, implementation risks either invalidating the content hash or weakening the approval guarantee. |

## Options

| Option | Pros | Cons |
|---|---|---|
| Exact hashes; keep G1 approver/time in manifest and audit only (selected direction) | Preserves the exact reviewed content and a verifiable approval record | SRS does not repeat G1 approval metadata in its own table |
| Exclude generated approval metadata from the content hash and record a second snapshot hash | Keeps the metadata in the SRS | Weakens the exact-artifact hash requirement and adds special hash rules |

## Decision (by whom, when)

ScalableParimal approved the exact-hash/manifest-only direction on 2026-12-04 and approved this
tracker-compatible amendment on 2026-12-04: retain REQ-027 as removed and add REQ-028 as its
replacement. Update the SRS and CR-005, then request G1 again. Do not request G2 until that G1
re-baseline is approved.
