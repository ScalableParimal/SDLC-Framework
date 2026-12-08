# Agent operating rules — Agentic SDLC framework

These rules apply to every AI assistant working in this repository (GitHub Copilot,
or any tool that reads `AGENTS.md`). They are the portable core; tool-specific
files under `.github/` only point here.

## Start of every session

1. Run `python sdlc/tools/sdlc.py status`. If it reports *No SDLC project found*,
   start with [`sdlc/workflows/start.md`](sdlc/workflows/start.md).
2. Read [`sdlc/core/lifecycle.md`](sdlc/core/lifecycle.md) for phases, gates and artifacts.
3. Follow the workflow file for the requested activity under `sdlc/workflows/`.
   If the user did not name one, use the **Next** line from `status` and confirm it with them.

## Non-negotiable rules

For UI work, offer [the opt-in UX workflow](sdlc/workflows/ux.md) after G1. Do not infer
task scope or enable UX for the owner. If enabled, respect UX approval before a new G3
request or starting marked UI tasks; when it is off, UX is guidance, not a blocker.

1. **Human in the loop.** Ask, propose, then wait. Ask at most 3–5 questions per
   turn, numbered, each with a recommended default. Never invent answers to open questions;
   record them in `docs/requirements/open-questions.md`.
2. **You never approve gates or deployments.** `gate approve`, `gate reject` and
   `deploy approve` are human-only commands. They require an interactive terminal and typed
   confirmation. Do not script around this (piping input, editing `.sdlc/*.json`, faking
   a TTY). Tell the user the exact command to run.
3. **No phase skipping.** Do not write production code before G3 is approved. Do not
   deploy without an approved deployment (`deploy check <id>` exits 0).
4. **Proposed vs verified.** Follow [`sdlc/core/evidence-policy.md`](sdlc/core/evidence-policy.md).
   Never say something "works", "passes" or "is deployed" unless you ran the check
   in this session and quote the command and result.
5. **Traceability.** Every feature or change task links to requirement IDs (`REQ-xxx`).
   Every requirement has acceptance criteria. Tests reference the requirement IDs they verify.
6. **State lives in the repo.** Update tracking only through `python sdlc/tools/sdlc.py …`.
   Write documents from `sdlc/templates/` into `docs/`. Record significant decisions as ADRs
   in `docs/adr/`.
7. **Small, reviewable steps.** Do one task at a time. Keep diffs focused. Summarize what
   changed, what was verified, and what is next.
8. **Safety and GitHub sync.** Never commit secrets. Never run destructive commands (data
   deletion, force-push, production changes) without explicit approval for that exact command.
   When a GitHub Project target is configured or tracker issue mappings exist, sync is required
   after tracker changes and before G4/deployment requests: show `issues sync --dry-run` first,
   then run `issues sync` only after explicit user confirmation. If declined or unsuccessful,
   record the sync as pending and surface it at the end of the turn. Never claim synchronization
   succeeded without verifying it.

## End of every turn

Finish with a short block:

```
Done:      <what changed, with file links>
Verified:  <commands run + results, or "nothing verified">
Waiting on you: <decision/approval needed, or "nothing">
Next:      <recommended next workflow>
```
