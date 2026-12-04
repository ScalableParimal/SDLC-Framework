# Changelog

Notable changes to the Agentic SDLC Framework are recorded here.

## Unreleased

## 1.1.0 - Candidate (not released)

### Added

- Tracker milestone records and CLI commands to add/list milestones, assign tasks, validate
  milestone references, and view per-status task counts (CR-004, REQ-014).
- GitHub Issues sync now creates or updates stable-marker issues for milestones, active
  requirements and tasks, including milestone status and requirement acceptance criteria
  (CR-004, REQ-015).
- GitHub Issues sync now links tasks and Features as sub-issues and rolls up parent status from
  descendant task states (CR-004, REQ-015).
- GitHub Issues sync now applies `type:` and requirement-derived `priority:` labels, migrates
  legacy task labels, and mirrors tracker milestones to GitHub Milestones (CR-004, REQ-016,
  REQ-018).
- Add `project set/show/clear` to configure the optional GitHub Project v2 target. `issues sync`
  can override it with `--project` and checks the `project` authorization scope, with a specific
  `gh auth refresh -s project` instruction when the scope is missing (CR-004, REQ-017).
- `issues sync` now adds milestone, requirement and task issues to a selected GitHub Project v2
  board and synchronizes Status, Tracker Type, Priority, Milestone, Estimate and Requirement fields.
  Missing single-select options are appended without removing existing options; dry runs preview
  all Project field and item changes (CR-004, REQ-017, REQ-018).
- The README and planning, status, and implementation workflows now explain the Epic → Feature →
  Task GitHub view, optional Project v2 setup, and the dry-run plus explicit-confirmation process
  for GitHub writes (CR-004, REQ-018).

### Fixed

- Project sync now parses GitHub CLI's comma-separated authorization scopes and reports a missing
  `project` scope instead of failing with an invalid-status-data error (BUG-001, REQ-017).
- Project sync resolves personal and organization owners without querying the wrong account type
  (BUG-002, REQ-017).
- Project sync preserves GitHub's built-in Milestone field and stores tracker IDs in a separate
  `Tracker Milestone` text field when needed (BUG-003, REQ-017).
- Project sync preserves numeric Estimate fields and stores tracker estimates in a separate
  `Tracker Estimate` text field when needed (BUG-004, REQ-017).
- Dry-run summaries now count issues that will be closed immediately after creation for completed
  or cancelled tracker records (BUG-005, REQ-018).
- Project sync uses the non-reserved `Tracker Type` field for tracker issue classifications
  (BUG-006, REQ-017).

## R1.0 - Candidate (not released)

### Added

- README and changelog in the definition of done: the implement workflow updates `README.md`
  and `CHANGELOG.md` (or records why not) for any user-facing change, and the release review
  checks the docs directly instead of trusting task evidence (CR-003, REQ-013).
- `sdlc/tools/test_docs.py`, run by the SDLC governance CI, fails if a `.github/prompts` command
  has no row in the README command table (CR-003, REQ-012).
- Optional, profile-driven security scanning for SAST, dependency and container analysis, and
  secret detection, with passive DAST available only for explicitly authorized non-production
  targets.
- Normalized SARIF and Markdown reports, CycloneDX SBOM generation, advisory policy evaluation,
  redaction, and fixture-backed schema and integration tests.
- A manually dispatched GitHub Actions security workflow with gated opt-in, private report
  artifacts, and a summary that avoids exposing finding details.
- Security workflow documentation, a Copilot `/sdlc-security` prompt, and installer support.

### Fixed

- The README now lists `/sdlc-security`, describes optional security scanning and links to this
  changelog (CR-003, REQ-011).

### Security and release notes

- Security scanning remains disabled by default and advisory by default. Enabling scans requires
  an explicit opt-in; enforcement requires a separately recorded human decision.
- Automated and fixture-based checks are not a security certification. Live scanner execution
  and DAST against an external target were not part of this candidate's local test run.
