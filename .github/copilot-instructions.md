# Copilot instructions

This repository uses the Agentic SDLC framework. Always follow [AGENTS.md](../AGENTS.md). Key points:

- Before doing SDLC work, run `python sdlc/tools/sdlc.py status` and follow the matching workflow in `sdlc/workflows/`.
- Never run `gate approve`, `gate reject` or `deploy approve`, and never edit `.sdlc/*.json` by hand. Humans approve gates.
- Separate proposed work from verified results ([evidence-policy.md](../sdlc/core/evidence-policy.md)).
- Ask focused questions with recommended defaults, and wait for answers on decisions.

Entry points: `/sdlc-start` (guided), or `/sdlc-intake`, `/sdlc-design`, `/sdlc-ux`, `/sdlc-plan`, `/sdlc-implement`, `/sdlc-test`,
`/sdlc-review`, `/sdlc-deploy`, `/sdlc-change`, `/sdlc-fix`, `/sdlc-status`, `/sdlc-docs`, or the **SDLC** agent.
