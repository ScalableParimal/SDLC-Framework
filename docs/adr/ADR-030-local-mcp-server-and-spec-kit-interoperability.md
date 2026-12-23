# ADR-030: Local MCP server and Spec Kit interoperability

Status: Proposed for G2 review under approved CR-038 · Date: 2026-12-23 · Requirements: REQ-080, REQ-081, REQ-036, REQ-072

## Context

Agents currently reach the tracker through shell commands and prompts. Model Context Protocol
(MCP) tools give agent hosts a typed, discoverable interface. Spec Kit is the most widely adopted
specification format for AI-assisted development; at G2 its latest release is v1.5.1
(2026-12-15). That release ships `spec-template.md`, `plan-template.md` and `tasks-template.md`.
The task-line format is `- [ ] T001 [P] [US1] Description`, and functional requirements are
written as `**FR-001**: …`. The current MCP protocol revision is 2026-07-28; the previous revision
is 2025-11-25.

CR-038 (answers to Q-028 and Q-029) requires:
- a stdio server that uses only the standard library, makes no network calls and holds no
  credentials;
- read-only tools first;
- no approval, typed-confirmation, profile/grant or sync-apply tools;
- preview-first Spec Kit import into proposed items only;
- export of an approved baseline to a new destination.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| MCP implementation | Official MCP Python SDK | Full protocol coverage | Adds a runtime dependency, which the standard-library constraint forbids |
| MCP implementation | Hand-written JSON-RPC 2.0 over stdio using the standard library | No dependency; small and auditable surface | The framework must track protocol revisions |
| Tool execution | In-process calls to CLI functions | Fast | Shared mutable state; tool errors could escape as process failures; seams are patched in-process |
| Tool execution | Run the trusted CLI as a subprocess with an allowlisted argument array (no shell) | Identical checks, output and audit; process isolation | Process start-up cost per call |
| Spec Kit target | Track the latest Spec Kit format | Always current | Format drift is silently guessed |
| Spec Kit target | Pin v1.5.1 and report other structures as unsupported | Deterministic | Needs a CR to move the pin |

## Decision

1. Add `python sdlc/tools/sdlc_mcp.py`, a stdio JSON-RPC 2.0 MCP server using only the standard
   library.
   - It supports protocol revisions 2026-07-28 and 2025-11-25 and refuses others with the
     protocol's unsupported-version error.
   - It provides tools only: no resources, prompts, sampling or network transport.
2. Each tool maps to a fixed CLI argument template. The server validates inputs against the
   tool's JSON schema and builds the argument array. It runs the trusted
   `sdlc/tools/sdlc.py` from the same framework source as a subprocess with no shell, no TTY,
   the repository root as the working directory, and a bounded timeout.
   - A non-zero exit returns an MCP tool error with the CLI's message; it never reports success.
   - Path inputs must resolve inside the repository and are rejected otherwise.
   - Inputs are untrusted data.
3. **Read-only tools** (M4 first): status, task list, task show, trace, validate, CR list/show,
   requirement list/show/history, baseline show, and questions list.
4. **State-changing tools** are registered only when the active autonomy profile permits the
   underlying command (ADR-023). They run the same CLI command, so prerequisites and audit
   records are identical. The MCP server never exposes:
   - gate, CR, change-review or deployment approve/reject;
   - risk-class assignment;
   - autonomy profile or grant changes;
   - GitHub-approval mode or mapping changes;
   - applying `issues sync`;
   - any command that needs typed confirmation.

   `issues sync --dry-run` is also excluded because it uses the network.
5. **Spec Kit adapter**: `speckit import --from <feature-dir> [--apply]` and `speckit export
   --baseline BL-n --out <new-dir>`, in a focused `sdlc_cli/speckit.py` module, pinned to v1.5.1.
   The pin is a constant checked by structure rules, not a version string trusted from the
   files.
   - Import parses the required headings.
     - `**FR-nnn**` lines become proposed requirements, with `[NEEDS CLARIFICATION: …]` text
       becoming linked open questions.
     - User-story acceptance scenarios become proposed acceptance criteria.
     - `T0nn` lines become draft task proposals in ignored `.sdlc/cache/speckit/`, which never
       enter the approved plan.
     - Every item links to its source path and heading.
   - Import is preview-only by default. `--apply` writes only after typed owner confirmation.
     Items get maturity `proposed`; nothing is endorsed, agreed or baselined, and source files
     are not modified.
   - Unsupported or ambiguous structure is reported with its location, never guessed.
   - Export writes `spec.md`, `plan.md` and `tasks.md` from an approved baseline and the approved
     G3 plan to a destination that must not exist. A manifest records the baseline ID and source
     hashes. Export does not change tracker state, source files or Git history.

The owner selected these options for G2 review. This ADR is not accepted until G2 approval.

## Consequences

- Agent hosts can be configured with a local MCP server entry. The `.vscode/mcp.json` example is
  documentation only and is not installed automatically.
- The per-call subprocess cost is accepted; read-only status calls are expected to finish within
  CLI start-up time.
- Moving to a newer Spec Kit or MCP revision is a framework CR with updated structure fixtures.
- Tests cover protocol negotiation and errors, schema validation, path containment, excluded
  tools never being listed, autonomy-gated registration, failure mapping, no network access, and
  Spec Kit import preview, apply, idempotency and refusal plus export to a new destination.
  These tests use synthetic v1.5.1-shaped fixtures written for this framework, not copied
  templates.
