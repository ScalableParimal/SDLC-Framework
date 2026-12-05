# Workflow: intake → requirements baseline (G1)

Goal: turn incomplete discussion notes or a requirements document into a clarified, testable
baseline that a human approves.

If G1 is already approved, use [change.md](change.md) to propose edits instead of overwriting
the approved SRS or changing the requirements register in intake.

## 1. Analyse (no questions yet)

- Read every file listed under `Sources` in `status`. Never modify those files. If sources
  are missing or unreadable, tell the user and obtain usable notes before proceeding.
- Create `docs/requirements/requirements-analysis.md` from
  [`templates/requirements-review.md`](../templates/requirements-review.md). Record the
  result for every completeness topic and flag gaps, ambiguities, contradictions, and
  unmeasurable statements using the requirement quality checklist. Cite file and section
  references for findings, or record that the source does not address the topic.

## 2. Clarify interactively

- Create `docs/requirements/open-questions.md` from
  [`templates/open-questions.md`](../templates/open-questions.md). Turn each unresolved
  finding into a question with a recommended default and link its question ID from the
  analysis. If there is no safe default, recommend leaving the decision open.
- Ask the user the **3–5 highest-impact questions** at a time. Number them, and give a
  recommended default and the reason for it. Prioritize scope, users, technology
  constraints, and deployment target.
- Record each answer and date in the question log. If the user says "use your default",
  record it as an *assumption accepted by the user*. Update the analysis with the outcome
  or a reference to the logged decision.
- Repeat until no blocking questions remain. Keep unresolved non-blocking questions
  visible as open items; do not turn an unanswered question into an accepted assumption
  or a requirement.

## 3. Write the baseline

- Write `docs/requirements/srs.md` from [`templates/srs.md`](../templates/srs.md).
- Keep current approval or pending status out of the SRS header. Record status at submission
  only in revision history; use `status` and the baseline manifest for approval decisions.
- Use the cited notes and confirmed answers. Link accepted assumptions and unresolved
  non-blocking questions rather than filling gaps with invented details.
- Give each functional and non-functional requirement a unique `REQ-xxx` ID, a MoSCoW
  priority, a traceable source, at least one observable acceptance criterion, and a
  verification method (test, inspection, analysis, or demonstration). Record why the
  requirement is needed when known. Given/When/Then is preferred for acceptance criteria.
- Add an optional subject area when it helps organize the requirements. Use
  `req add --area "<area>"` to set it and `req list --area "<area>"` to filter; requirements
  without an area remain valid and appear under "General" in generated documents.
- Register each requirement in the tracker, matching the SRS IDs:

  ```
  python sdlc/tools/sdlc.py req add --id REQ-001 --title "User can sign in with email" --priority must --type functional --source "requirements/spec.md#2.1" --rationale "Restrict the dashboard to registered users" --verification test --acceptance "Given a registered user When valid credentials are entered Then the dashboard is shown"
  ```

- Run `python sdlc/tools/sdlc.py validate`. Fix missing acceptance criteria and review vague-term
  warnings with the stakeholder; the wording check is advisory.
- Run `python sdlc/tools/sdlc.py phase requirements`.

## 4. Request the gate

- Present a summary to the user that includes:
  - the requirement count by priority
  - the key assumptions
  - the risks
  - the remaining open questions
- Ask: "Shall I submit the requirements baseline for G1 approval?" On yes, run:

  ```
  python sdlc/tools/sdlc.py gate request G1 --artifact docs/requirements/srs.md --artifact docs/requirements/requirements-analysis.md --artifact docs/requirements/open-questions.md --summary "<n> requirements (<m> must) proposed for baseline"
  ```

- Tell the user to review the files, then run
  `python sdlc/tools/sdlc.py gate approve G1 --by "<name>"` in their own terminal,
  or `gate reject G1 --by "<name>" --note "<why>"`.
- After approval, run `phase design` and continue with [design.md](design.md). After a
  rejection, address the note and request the gate again.
