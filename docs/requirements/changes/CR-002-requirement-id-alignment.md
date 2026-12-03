# CR-002: Align SRS requirement IDs with the approved tracker register

Requested by: Product owner · Date: 2026-12-03 · Urgency: High · Status: Accepted for correction

## Description and rationale

The G1-approved SRS used different meanings for REQ-003 through REQ-006 than the approved
tracker register. This caused `sdlc trace` to display task mappings under misleading
requirement titles. Correct the SRS and dependent design/plan references to match the
registered requirement IDs, then recreate the unstarted draft tasks with accurate links.

This is a traceability correction only. It does not change the user's approved feature scope,
priorities, security policy, or acceptance outcomes.

## Impact analysis

| Area | Impact |
|---|---|
| Requirements (REQ IDs) | Correct the SRS labels/criteria for REQ-003 through REQ-006 to match the tracker; no new requirement |
| Design / ADRs | Correct requirement references only; no architecture behavior change |
| Tasks | Cancel the 14 unstarted draft tasks and recreate them with corrected requirement links and dependencies |
| Tests | No product test scope change; traceability output is regenerated |
| Deployed environments | None |
| Effort / schedule / risk | Clerical correction before G3; adds an approval round. Leaving the mismatch would make G3 traceability misleading. |

## Options

| Option | Pros | Cons |
|---|---|---|
| Correct the SRS and draft task mappings now, then re-review G1/G2 | G3 receives consistent artifacts and traceability | Requires renewed human approvals |
| Proceed to G3 with the mismatched matrix | No approval delay | Review evidence is internally inconsistent and can mislead planning |

## Decision (by whom, when)

The user directed this correction on 2026-12-03. G1 and G2 were subsequently re-reviewed and
approved through the tracker on 2026-12-03. G3 approval was then recorded separately; this
correction did not itself approve any gate.
