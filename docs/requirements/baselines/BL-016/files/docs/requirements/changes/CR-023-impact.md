# CR-023 impact assessment

Date: 2026-12-16. CR status: approved. This assessment is evidence for re-baselining;
it does not alter the approved CR or approve a gate.

## Assessment inputs and findings

The tracker impact command was run for CR-023 with explicit candidates
`sdlc/tools/sdlc.py`, `sdlc/tools/test_sdlc.py`, and `sdlc/tools/test_docs.py`.
The generated candidates were:

- Code: `sdlc/tools/sdlc.py`
- Tests: `sdlc/tools/test_sdlc.py`, `sdlc/tools/test_docs.py`
- Requirements documents: `docs/requirements/srs.md` and the approved
  `docs/requirements/changes/CR-023.md`
- Existing linked tasks: none; REQ-070 has no delivery tasks yet.
- Relevant deployment history includes D-015 (approved, not executed) and
  D-016 (succeeded) for v1.14.0 to `github-release`.
- No ADR candidate was identified by static reference matching. G2 design
  work should still add an ADR for the new state transition and audit semantics.

The static matches are candidates, not a complete blast-radius claim. Indirect
dependencies and operational consequences require owner review.

## Gate impact and rationale

| Gate | Assessment | Rationale |
|---|---|---|
| G1 | Request review | REQ-070 changes normative acceptance behavior and adds a new requirement to the approved baseline. |
| G2 | Request review | Deployment state, human decision, audit validation, and status/report behavior need a reviewed design and ADR. |
| G3 | Request review | Delivery tasks, test mappings, and implementation sequencing must be approved for the new behavior. |

Request affected gates in G1-to-G2-to-G3 order. G4 and each deployment approval
remain separate human decisions.

## Risks and controls

- Incorrect matching could supersede a deployment that is still actionable.
  Require the same version and environment, a later successful replacement,
  explicit human confirmation, and a reason.
- Invalid or hand-edited linkage could conceal an approval or corrupt history.
  Preserve the source approval, audit each decision, validate state against
  history, and test legacy records without migration.
- Supersession must not mutate GitHub releases, tags, or runtime environments.
  Keep the operation tracker-only and verify no external side effects.

Parimal Shere confirmed the candidate components, regression scope, and affected
G1/G2/G3 gates on 2026-12-16. No implementation or test result is claimed here.

## G1 readiness observations

- Parimal Shere endorsed REQ-070; the tracker records maturity `agreed`. The
  requirement remains `change-pending` until G1 is approved.
- No discussion questions are registered for REQ-070.
- `python sdlc/tools/sdlc.py validate` exits 1 because the must-have REQ-070
  has no task yet; it also warns that the proposal omits REQ-070. Task planning
  is deferred until after G1, as required by the change workflow. Existing D-001
  and D-002 legacy baseline-link warnings remain.
- GitHub Project dry run reports one planned REQ-070 issue and one Project item
  addition (with four field values), 294 unchanged, and no other planned changes.
  Live sync is deferred until the end of the CR work, per the owner's request.
