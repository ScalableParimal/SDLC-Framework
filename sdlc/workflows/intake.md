# Workflow: intake → requirements baseline (G1)

Goal: turn the raw requirement document into a clarified and testable baseline that a human approves.

## 1. Analyse (no questions yet)

- Read every file listed under `Sources` in `status`. Never modify those files.
- Extract the following, citing the source section for each item:
  - goals and the business problem
  - users and personas
  - functional needs
  - non-functional needs (performance, security, availability, compliance, accessibility)
  - constraints (technology, budget, dates, hosting)
  - integrations
  - data
  - anything out of scope
- Find gaps, ambiguities, contradictions, and unmeasurable statements
  (for example "fast" or "secure").

## 2. Clarify interactively

- Create `docs/requirements/open-questions.md` from
  [`templates/open-questions.md`](../templates/open-questions.md) with every question.
- Ask the user the **3–5 highest-impact questions** at a time. Number them, and give a
  recommended default and the reason for it. Prioritize scope, users, technology
  constraints, and deployment target.
- Record each answer in the log as `Answered`, with the date. If the user says "use your default",
  record it as an *assumption accepted by the user*.
- Repeat until no blocking questions remain. Non-blocking questions may stay open as
  assumptions.

## 3. Write the baseline

- Write `docs/requirements/srs.md` from [`templates/srs.md`](../templates/srs.md).
- Give every requirement an ID, a MoSCoW priority, and at least one testable acceptance
  criterion (Given/When/Then is preferred).
- Register each requirement in the tracker, matching the SRS IDs:

  ```
  python sdlc/tools/sdlc.py req add --id REQ-001 --title "User can sign in with email" --priority must --type functional --source "requirements/spec.md#2.1" --acceptance "Given a registered user When valid credentials are entered Then the dashboard is shown"
  ```

- Run `python sdlc/tools/sdlc.py validate` and fix any warnings about missing acceptance criteria.
- Run `python sdlc/tools/sdlc.py phase requirements`.

## 4. Request the gate

- Present a summary to the user that includes:
  - the requirement count by priority
  - the key assumptions
  - the risks
  - the remaining open questions
- Ask: "Shall I submit the requirements baseline for G1 approval?" On yes, run:

  ```
  python sdlc/tools/sdlc.py gate request G1 --artifact docs/requirements/srs.md --artifact docs/requirements/open-questions.md --summary "<n> requirements (<m> must) baselined"
  ```

- Tell the user to review the files, then run
  `python sdlc/tools/sdlc.py gate approve G1 --by "<name>"` in their own terminal,
  or `gate reject G1 --by "<name>" --note "<why>"`.
- After approval, run `phase design` and continue with [design.md](design.md). After a
  rejection, address the note and request the gate again.
