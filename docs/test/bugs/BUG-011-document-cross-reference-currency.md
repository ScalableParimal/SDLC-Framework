# BUG-011: Current documentation references lag approved baseline and ADRs

Severity: low | Found in: v1.15.0 documentation, BL-020 / ADR-020 | Task: T-193 | REQ: REQ-069

## Steps to reproduce

1. Run `python -X utf8 sdlc/tools/sdlc.py baseline list` and note the latest approved
   baseline.
2. Check the current ADR files under `docs/adr/`.
3. Compare those results with the baseline and ADR references in the client handover and
   developer guide.

## Expected vs actual

Expected: The draft client handover identifies the current approved baseline and includes
ADR-020 in its decisions index. The developer guide's ADR index and tracker CLI key-decision
range include ADR-020.

Actual: The handover still identifies BL-016 as the latest baseline and shows G1 approved for
BL-016; its architecture row stops at ADR-019. The developer guide's decision index stops at
ADR-019, and its tracker CLI key-decision range also stops at ADR-019.

## Evidence

The tracker reports BL-020 as approved, and `docs/adr/ADR-020-requirement-neutral-change-request-baselining.md`
exists. `docs/business/client-handover.md` still cites BL-016 and ADR-019, while
`docs/technical/developer-guide.md` lists ADR-001 to ADR-019. The documents remain drafts;
the mismatch does not change application behavior or deployment state.

## Root cause

The handover and developer-guide indexes were prepared against earlier project state and were
not refreshed when BL-020 and ADR-020 were added. The existing documentation test suite does
not check that these current-state references match the tracker and available ADR files.

## Impact and gate review

- Requirement: REQ-069; no requirement wording or acceptance criteria change.
- Design / ADRs: No design change; this defect concerns documentation references to the
  approved baseline and existing decisions.
- Tasks: T-193 is the focused documentation-defect task in M60. T-192 remains complete and
  unchanged.
- Tests: Add a regression check to `sdlc/tools/test_docs.py` for current baseline and latest
  ADR references, then run the documentation suite.
- Environments: None; no application or infrastructure impact.
- Gate impact: G1 unchanged and G2 unchanged, subject to recheck. G3 is affected because the
  approved plan did not include this defect. G4 must review the corrected references before
  requesting release readiness.
- Effort / risk: Small documentation and test change. Incorrect handover metadata could
  mislead a client; keep the handover marked as draft and unaccepted.

## Fix and regression test

After G3 approval, T-193 updated the two current-baseline references in the client handover
to BL-020 and extended the decision indexes and developer guide's Tracker CLI range to ADR-020.
Both guides retain their draft notices. The public v1.15.0 release body, deployment records,
tag, and assets were not changed.

Regression: `test_req_069_current_baseline_and_adr_references` checks the current G1 baseline,
the latest ADR in both indexes, and ADR-020 in the Tracker CLI row.
Before the fix, `python -X utf8 sdlc/tools/test_docs.py ProductDocumentationReferenceTests`
failed all five subchecks on BL-016 or ADR-019. After the fix,
`python -X utf8 sdlc/tools/test_docs.py` passed all 19 tests. Tracker validation exited 0
with 15 warnings: 13 unmapped GitHub items and two legacy deployments without linked
baselines. The owner accepted the correction, not the draft guides for handover.
