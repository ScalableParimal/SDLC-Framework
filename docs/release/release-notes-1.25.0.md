# Release notes - v1.25.0

Draft release-candidate notes. Publication requires G4 approval and a separate deployment approval.

Requirement baseline: [BL-031](../requirements/baselines/BL-031/manifest.json).

Scope: all of [CR-038](../requirements/changes/CR-038.md), milestones M1–M4 (M84–M87,
T-270–T-297). These are cumulative notes for upgrading from the published v1.21.0. The held
candidates v1.22.0, v1.23.0 and v1.24.0 were not published separately; this release includes them.
M1 is described in detail in the [v1.22.0 notes](release-notes-1.22.0.md).

## Highlights

- **Modular tracker CLI (v1.22.0).** `sdlc/tools/sdlc.py` is now a facade over the
  `sdlc/tools/sdlc_cli/` package. User-visible behavior is unchanged (REQ-079, REQ-026;
  [ADR-029](../adr/ADR-029-modular-tracker-cli.md)).
- **Opt-in risk-tiered change routing (v1.23.0).** A named human classifies each CR or bug as
  Minor, Standard or Major. Minor and Standard changes can use one combined, hash-bound change
  review of only the affected gates. G4 and deployment approval are unchanged (REQ-077;
  [ADR-027](../adr/ADR-027-risk-tiered-change-routing.md)).
- **Opt-in GitHub-native approval evidence (v1.24.0).** While enabled, gate, CR, change-review
  and deployment approvals require read-only verified evidence: a GitHub PR review with
  CODEOWNERS authority, or an environment approval. Verification fails closed (REQ-078, REQ-028;
  [ADR-028](../adr/ADR-028-github-native-approval-evidence.md)).
- **Local MCP server and Spec Kit v1.5.1 interoperability (v1.25.0).**
  - `sdlc_mcp.py` exposes allowlisted tracker tools to agents over stdio.
  - `speckit import` brings feature folders in as proposed items only.
  - `speckit export` writes an approved baseline in Spec Kit layout (REQ-080, REQ-081, REQ-072;
    [ADR-030](../adr/ADR-030-local-mcp-server-and-spec-kit-interoperability.md)).

Every new capability is off by default or only runs when invoked. Without opting in, existing
projects behave as they did on v1.21.0.

## Changes

See the [CHANGELOG](../../CHANGELOG.md) sections 1.22.0–1.25.0 for the full list. In summary:

- New commands:
  - `risk-routing`, `cr risk`, `bug risk` and `change-review` (v1.23.0)
  - `github-approvals` and `approvers` (v1.24.0)
  - `task show`, `cr show`, `req show` and `speckit import|export` (v1.25.0)
- New approval options while GitHub evidence is enabled: `--github-pr` on `gate approve`,
  `cr approve` and `change-review approve`, and `--github-run` on `deploy approve`.
- New CLI-managed state files, created only when the matching feature is used:
  `.sdlc/change_reviews.json` and `.sdlc/github-approvers.json`. The ignored cache folder
  `.sdlc/cache/speckit/` holds import drafts.
- New framework files:
  - `sdlc/core/risk-classes.md`
  - `sdlc/tools/sdlc_mcp.py`
  - the `sdlc/tools/sdlc_cli/` package
- Documentation updated in the README, workflows and the user, developer and operations guides.

## Upgrade / migration notes

- Run the usual reviewed upgrade, `python sdlc/tools/install.py <target>`, then
  `--apply-plan <digest>`. The upgrade adds the `sdlc_cli` package, `sdlc_mcp.py` and
  `risk-classes.md`, and updates `sdlc.py` and the workflows. No tracker state is migrated.
- Code that **patches** tracker internals through `sdlc.<name>` must now patch
  `sdlc_cli.seams` or the owning module (see the v1.22.0 notes).
- To use the MCP server, add a host entry yourself (see the `.vscode/mcp.json` example in the
  user guide). The installer does not register one.
- Enabling risk routing or GitHub approval evidence is an owner decision. Each needs a named
  human and a typed confirmation.

## Known limitations

- GitHub approval evidence and Spec Kit import/export were tested only with synthetic fixtures.
  No live PR, CODEOWNERS file, environment approval or real Spec Kit CLI output was exercised.
- MCP was tested over stdio with the framework's own client code only. No third-party MCP host
  (for example VS Code) was connected.
- Team-only and email CODEOWNERS entries are refused because membership cannot be verified.
- Requirements imported from Spec Kit `FR-nnn` lines have no acceptance criteria until a BA adds
  them.
- The exact help-text golden comparison runs only on Python 3.14.
- APICM reports 20 invalid citations to moved tracker code. This is informational.
- `cr list` can fail on a cp1252 Windows console because of a `→` character. This defect
  predates CR-038 and is tracked for a separate fix.
