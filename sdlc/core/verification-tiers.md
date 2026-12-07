# Risk-based verification tiers

Select verification effort according to the framework change's impact. The tier supplements
the normal lifecycle gates; it never replaces G1–G4 or deployment approval.

## T1 — Automated

Use T1 when the change does not alter assistant-facing instructions and automated tests and
`validate` cover the affected behavior.

Required evidence:

- Relevant unit, integration, and documentation tests.
- `python sdlc/tools/sdlc.py validate`.
- Hosted governance CI on the reviewed commit.

## T2 — Targeted walkthrough

Use T2 when the change edits assistant-facing instructions, including `AGENTS.md`,
`sdlc/core/`, `sdlc/workflows/`, prompt files, agent instructions, or equivalent guidance.

Required evidence:

- All T1 evidence.
- A walkthrough of only the affected workflow steps using a sample project.
- Stop at the first gate after the changed step; do not approve a real project's gate as part
  of the walkthrough.

## T3 — Full walkthrough

Use T3 when a change adds, removes, or reorders a lifecycle phase or gate, changes approval
semantics, or when the owner elects a full walkthrough.

Required evidence:

- All T1 evidence.
- An intake-to-release walkthrough with the required human decisions represented honestly.

## Selection and recording

Choose the highest tier triggered by the change. Record the tier, trigger, rationale, and
required and completed evidence in the change request and the corresponding test and review
reports. The owner may choose a higher tier at any time. A lower tier than the rules require
needs the owner's explicit risk acceptance recorded with its rationale; the assistant must not
silently downgrade the tier.

A synthetic sample project's gate decisions are test data, not human approvals. They must be
labelled synthetic and cannot satisfy a gate in another project.
