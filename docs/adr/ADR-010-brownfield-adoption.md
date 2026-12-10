# ADR-010: Safe adoption of existing product repositories

Status: Proposed for G2 review · Date: 2026-12-09 · Requirements: REQ-046–REQ-048

## Context

The framework's current entry path assumes a new project with requirements documents and
framework-owned instruction files. Existing product repositories need an adoption path that
records their current code as the starting point, grounds new guidance in observed evidence, and
does not alter product source structure or overwrite product-owned instructions.

CR-013 selects G1 as the approval point for the adoption artifacts. No additional gate is added.
The framework must remain backward compatible with existing projects and avoid path escapes or
partial instruction-file writes.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Explicit brownfield mode, reviewed at G1, with marker-managed instruction sections | Keeps existing lifecycle gates; makes framework ownership identifiable; supports safe upgrades | Adds mode and path settings to tracker and installer |
| Treat all existing repositories as brownfield automatically | No explicit setup choice | Can silently change workflows for initialized greenfield projects |
| Write a separate framework-only instruction file and leave existing instructions unchanged | Avoids editing existing instructions | Framework rules may not load when an existing instructions file takes precedence |
| Replace the existing instruction files | Simple install and upgrade behavior | Risks destroying product rules |

## Decision

1. Provide explicit `--adopt` options for the installer and `sdlc init`. They set the project mode
   to `brownfield`; projects without a stored mode continue to behave as `greenfield`. Adoption
   and discovery are additive and read-only with respect to product source files.
2. The adopt workflow gathers repository evidence, creates an owner-reviewed current-state
   report, and drafts product instructions from that report. Claims cite repository paths;
   unobserved facts are open questions. Build, test and lint commands remain proposed until run
   successfully and recorded.
3. G1 reviews the SRS, current-state report, requirements register and change-request evidence.
   The G1 request captures the existing-code commit SHA. Capture is permitted only with a clean
   Git working tree; otherwise the request is blocked until the owner commits or otherwise
   resolves the changes. The G1 baseline records the captured SHA. G1 remains human-approved;
   no new gate is introduced.
4. Merge framework instructions between `<!-- sdlc-framework:begin -->` and
   `<!-- sdlc-framework:end -->`. With no markers, append one section. With exactly one valid
   ordered pair, replace only the marked section. Missing counterpart, reversed or duplicate
   markers cause a clear error before any installer writes. Content outside the markers is
   preserved, and rerunning the same install is idempotent.
5. Store document and requirements roots in tracker state. Defaults remain `docs/` and
   `requirements/`. Configured paths must be relative to and contained within the repository;
   reject absolute paths, traversal, and symlink resolution outside the repository.
6. Installer dry-run reports every add, merge, skip and collision without writing. In adopt
   mode, GitHub Actions workflow installation can be excluded; GitHub Project synchronization
   remains opt-in. No Azure DevOps integration is added by this decision.

## Consequences

- Existing products can enter the framework without a complete up-front SRS or source-tree
  migration. Their initial capabilities are documented only when confirmed by the owner.
- The recorded commit provides a clear boundary between existing code and future framework-led
  changes. A clean-tree requirement prevents uncommitted work from being mistaken for that
  baseline.
- Marker validation and path containment make installer behavior more conservative. Invalid
  markers or unsafe paths require owner correction rather than best-effort writes.
- Existing greenfield tracker files remain valid through default values; no automatic migration
  occurs.
- GitHub-specific files and synchronization are not required for non-GitHub repositories.
- G1 evidence does not itself produce implementation tasks; planning follows G1 and affected G2/G3
  approvals.
