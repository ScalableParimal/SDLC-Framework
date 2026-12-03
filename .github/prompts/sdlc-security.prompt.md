---
description: "Review and optionally run the repository's opt-in security checks"
agent: agent
---
Follow [AGENTS.md](../../AGENTS.md), the approved security policy in
[ADR-002](../../docs/adr/ADR-002-opt-in-advisory-security-policy.md), and the instructions in
[security/README.md](../../security/README.md).

Start with `python sdlc/tools/sdlc.py status`. Inspect the security profile and explain whether
security checks are disabled, advisory, or enforcement before proposing any scan.

Do not run scanners unless the user explicitly asks to run them and the profile has
`security.enabled: true`. Do not change the profile or DAST target without explaining the
change and getting the user's confirmation. The local scan command requires `--opt-in`.

Safety boundaries:

- DAST is opt-in and limited to an explicitly configured non-production target. Never infer a
  target from repository URLs or run against production.
- CI may run only passive ZAP baseline DAST. Active DAST is not run by the CI runner; it must
  remain incomplete rather than being described as passed.
- Never run DAST against a target unless the user confirms that they own it or are authorized
  to test it. Do not claim active DAST is available through the current CI workflow.
- Do not upload, commit, or print raw scanner output. Review only normalized SARIF/Markdown and
  validated CycloneDX artifacts. Keep detailed CI artifacts private.
- Findings in advisory mode do not block unrelated work. Enforcement and human risk decisions
  follow the CLI and expiry rules in the ADR. An incomplete report never becomes passed.

After an explicitly authorized run, report the exact command, status, counts, output paths, and
any incomplete coverage. Ask the user to review findings and do not claim that a clean scan
proves the application secure.
