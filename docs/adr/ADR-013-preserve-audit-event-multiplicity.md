# ADR-013: Preserve audit-event multiplicity during reconciliation

Status: Proposed for G2 review · Date: 2026-12-11 · Requirements: REQ-055

## Context

The CR-015 reconciliation implementation deduplicates history records by serialized JSON
content. A focused BUG-008 regression test shows that this can discard repeated event
occurrences from a branch. CR-016 is approved, and its REQ-055 clarification is captured in
BL-009. The design must preserve the append-only audit log without changing its existing
record schema or inferring that equal payloads represent the same occurrence.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Deduplicate records by content fingerprint | Compact output; coalesces identical payloads from parallel worktrees | Silently drops repeated occurrences within a branch and can lose audit history |
| Add stable event IDs and deduplicate only matching IDs | Gives new events explicit identity | Changes the history schema; legacy events have no reliable identity and require compatibility coverage |
| Preserve every appended occurrence and do not deduplicate by content | Avoids data loss; preserves the existing record format and legacy history | Identical records independently present in both worktrees may remain duplicated |

## Decision

For CR-016, preserve the common history prefix once, then retain every appended event occurrence
from both worktrees. Do not deduplicate by payload or serialized content. Keep each worktree's
append order; interleave tails by their recorded timestamp and use local-then-incoming order for
equal timestamps. If the same event bytes occur in both tails, retain both occurrences.

Existing checks for conflicting human decisions remain in force. Reconciliation must not
synthesize or infer approvals, and a conflicting decision scope continues to block apply.
No event ID or history-schema migration is introduced.

## Consequences

- Audit multiplicity remains intact even when repeated entries have equal content.
- A merged history can contain duplicate-looking records; this is intentional evidence of
  distinct appended occurrences and is safer than silently losing one.
- Repeated-event behavior must be covered within one worktree and across both worktrees in
  focused unit and real two-worktree tests.
- This proposal does not authorize implementation before G3 approval.
