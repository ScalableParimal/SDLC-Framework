# Post-G4 release evidence - v1.2.0

Date: 2026-12-04
Deployment: D-002, GitHub Release only

## Hosted governance CI

- Workflow: `SDLC governance`
- Run: [47361134709](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/47361134709)
- Result: success
- Verified head SHA: `c5e3ba141c4bf501dc357b8d02209a90b848abd2`

The run passed on the committed candidate before this evidence-only documentation update. The
final release commit must also pass hosted governance CI before tagging.

## Local checks

On commit `c5e3ba1`:

- `python -m unittest discover -s sdlc/tools -v`: 135 tests passed.
- `py -3.12 -m unittest discover -s sdlc/tools -v`: 135 tests passed.
- `python sdlc/tools/test_docs.py`: 2 tests passed.
- `python sdlc/tools/sdlc.py validate`: exit 0 with three legacy, unbound G1-G3 warnings.
- `git diff --check`: passed.

## Interactive intake and proposal walkthrough

- Used only a synthetic clinic appointment note in an isolated temporary scratch project. No
  product repository, production data, or application code was involved.
- The stakeholder answered clarification questions. The scratch SRS contained nine traceable
  requirements (eight must, one should); retention, numeric service targets, and email-provider
  details remained explicitly open rather than being invented.
- Before G1, attempting to add an implementation task and entering planning both failed with
  messages requiring G1. The proposal workflow also explicitly requires `gate check G1`.
- The stakeholder approved scratch baseline BL-001. A preliminary proposal was generated after
  G1, listed each active must requirement, left unknown costs/timeline/technology as input
  needed, and passed tracker validation.
- The stakeholder accepted the proposal as consistent with the synthetic SRS. The scratch
  project remains outside the repository and is not an adopter's product specification.

## Evidence boundary

The approved G4 review and test reports remain unchanged; they record the evidence available at
G4. This document records verification completed afterward. The synthetic walkthrough
demonstrates the interactive flow, not domain completeness for future adopting projects.
