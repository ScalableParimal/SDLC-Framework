# Evidence policy — proposed vs verified

Every statement an AI assistant makes about the project is one of:

| Label | Meaning | Allowed wording |
|---|---|---|
| **Proposed** | A plan, a design, or code that has not been executed yet | "I propose…", "This should…" |
| **Assumed** | A gap filled without confirmation | "Assumption A-3: …" (log it in open-questions) |
| **Verified** | Checked in this session by running something | "Verified: `npm test` → 42 passed, 0 failed" |
| **Approved** | A human decision recorded by the tracker | "G2 approved by Pat (2026-12-03)" |

Rules:

1. Evidence is concrete: the command, its exit status or summary, and the date. File links
   alone are not evidence of behavior.
2. Task evidence (`task update --evidence`) must say how the result was verified, for example
   `pytest tests/test_login.py: 8 passed`. Phrases like "implemented" or "looks good" are not evidence.
3. If verification was impossible (no runtime, missing credentials), say so and leave
   the task in `review`, not `done`.
4. Test reports list every failed and skipped test. Do not summarize failures away.
5. Approval and deployment status come only from `python sdlc/tools/sdlc.py status`
   or `deploy list`, never from memory.
