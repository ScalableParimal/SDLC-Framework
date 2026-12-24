# Changelog

Notable changes to the Agentic SDLC Framework are recorded here.

## 1.25.1 - Candidate (unreleased)

- Fix BUG-016: tracker CLI commands no longer crash with `UnicodeEncodeError` when they print
  non-ASCII tracker text (for example a CR title containing `→`) to a console or redirected
  output that uses a legacy encoding such as Windows cp1252. Characters the stream cannot encode
  are printed as `?`; stored tracker data is unchanged (T-299, REQ-079).
- Fix BUG-015: `apicm proposal repair` now accepts a pending `citation-refresh` proposal as its
  source, so an owner can retarget a record whose cited symbol moved to another module and review
  the repair through the normal accept path. A pending repair also survives a refresh that keeps
  its source proposal. The CLI-split guard test no longer depends on the `v1.22.0` tag being
  present (T-298, REQ-071).

## 1.25.0 - Published (2026-12-24)

- Add a local, standard-library MCP server, `python sdlc/tools/sdlc_mcp.py [--root <repo>]`. It
  speaks newline-delimited JSON-RPC 2.0 over stdio and negotiates protocol revisions `2026-07-28`
  and `2025-11-25`. Requests other than `ping` are refused before `initialize`. Each tool runs
  the trusted CLI with a fixed argument array (no shell, no stdin, 120-second timeout, output
  capped). Arguments are checked against closed schemas and passed as `--name=value`. A CLI
  failure becomes a tool error with its message (CR-038, T-290, REQ-080, ADR-030).
- Read-only MCP tools: status, validate, trace, task/CR/requirement list and show, requirement
  history, baseline show and question list. New read-only CLI commands `task show`, `cr show` and
  `req show` print one record as JSON. `task_start`, `task_submit_for_review`,
  `task_add_evidence` and `task_record_documentation_outcome` are listed and callable only while
  the owner-set autonomy profile is Balanced or Autonomous. The profile is rechecked on every call
  and treated as Assisted when it cannot be read. An import-time check refuses any tool that maps
  to an excluded command: approvals and rejections, risk assignment, typed-confirmation commands,
  autonomy, GitHub-approval and approver settings, `issues` (sync and dry-run), project, security,
  handover, task batches, state reconcile and `speckit import` (CR-038, T-291, REQ-080, REQ-072).
- Add `speckit import --from <folder>` for GitHub Spec Kit v1.5.1 feature folders inside the
  repository. The preview is read-only. It reports user stories and `FR-nnn` lines as proposed
  requirements with source locators, and `[NEEDS CLARIFICATION]` markers as blocking questions.
  Unsupported structure is reported with its location and nothing is imported. Draft tasks are
  cached in ignored `.sdlc/cache/speckit/`. `--apply --by NAME` rechecks the source fingerprint
  and planned IDs, needs an approved CR (`--cr`) after G1 and the typed phrase
  `IMPORT SPECKIT <fingerprint>`, creates only `proposed` items, and never changes source files.
  Re-applying is idempotent, and changed items are reported, not updated (CR-038, T-292,
  REQ-081, ADR-030).
- Add `speckit export --baseline BL-n --out <new folder>`. It needs G3 approval and writes
  `spec.md`, `plan.md` and `tasks.md` in Spec Kit layout through a staging folder, plus an
  `sdlc-export.json` manifest with baseline and plan hashes, the pinned version and file hashes.
  G3 plan artifacts changed since approval are omitted and listed; export is refused if none still
  match. The destination must be new and outside `.sdlc/`. Tracker state, source files and Git
  history are unchanged (CR-038, T-293, REQ-081).
- Add `test_mcp.py` and `test_speckit.py`. They cover protocol negotiation, closed schemas,
  exclusions checked against the real parser, autonomy gating, path containment, failure mapping,
  a stdio round trip, import preview/apply/idempotency/refusals and export (CR-038, T-294, T-295).
- Document MCP host configuration (a `.vscode/mcp.json` example; not installed) and Spec Kit use
  in the README, the intake and implement workflows, and the user, developer and operations
  guides (CR-038, T-296).
- Add a synthetic T3 walkthrough covering Spec Kit import, MCP read-only calls over stdio, G1–G3
  and export, and the v1.25.0 candidate [test report](docs/test/test-report-1.25.0.md)
  (CR-038, T-297, REQ-080, REQ-081).

## 1.24.0 - Included in 1.25.0 (not published separately)

- Add opt-in GitHub-native approval evidence settings. `github-approvals enable --repo
  OWNER/REPO [--environment TRACKER_ENV=GITHUB_ENV]` and `disable` record the mode, and
  `approvers map|unmap --name <name> --login <login>` maps `--by` names to GitHub logins (one
  login per name). Every change needs a named human and an interactive typed confirmation, is
  recorded in history, and is stored in CLI-managed `.sdlc/github-approvers.json`, which
  `validate` replays against history. `status` reports the mode only while it is on; behavior is
  unchanged while off. `reconcile` deliberately stops on divergent settings (CR-038, T-284,
  REQ-078, REQ-028, ADR-028).
- While the mode is on, `gate approve`, `cr approve` and `change-review approve` require
  `--github-pr N`. Before the typed confirmation, the CLI verifies with read-only `gh api` calls
  that the approver's mapped login's latest non-dismissed review on that PR is APPROVED, that the
  login is a CODEOWNER (last matching rule, `.github/` then root then `docs/`) for every reviewed
  artifact at the reviewed commit, and that each artifact's digest at that commit matches the
  requested hash. Verified evidence (review ID, URL, reviewed commit) is stored on the decision
  and its history event. Any failure refuses with a reason; there is no tracker-only fallback
  while the mode is on (CR-038, T-285, REQ-078, ADR-028).
- While the mode is on, `deploy request` binds the deployment to the repository HEAD commit
  (`candidate_revision`; refused if HEAD is unavailable), and `deploy approve` requires
  `--github-run RUN_ID`. The CLI verifies that the run belongs to the configured repository and
  ran the candidate revision, and that the approver's mapped login approved the mapped GitHub
  environment (default: the tracker environment name) with no rejection for it. The evidence
  (run ID and URL, environment, login, head SHA) is stored on the deployment and its
  `deploy-approve` event (CR-038, T-286, REQ-078, ADR-028).
- Document the GitHub approval evidence mode in the README, lifecycle, review, change and deploy
  workflows, and the user, developer and operations guides, including the CODEOWNERS coverage
  needed for tracker artifacts and that a comment after approving replaces the approval
  (CR-038, T-288, REQ-078).
- Add a synthetic T3 walkthrough of G1–G4 and deployment approvals with GitHub evidence, and the
  v1.24.0 candidate [test report](docs/test/test-report-1.24.0.md) (CR-038, T-289, REQ-078).

## 1.23.0 - Included in 1.25.0 (not published separately)

- Add opt-in risk-tiered change routing. `risk-routing enable` (named human, typed confirmation)
  turns it on; it is off by default and existing routing is unchanged while off. A named human
  assigns Minor, Standard or Major with `cr risk` or `bug risk`, recording a gate-impact
  assessment and any Major triggers from `sdlc/core/risk-classes.md`; agents may only `--propose`.
  Unassigned, uncertain, trigger-bearing or stale classes route as Major, and each class sets a
  verification-tier floor (T1/T2/T3). `validate` audits settings, proposals and assignments
  against history (CR-038, T-278, REQ-077, ADR-027).
- Add `change-review request|approve|reject|list`: one combined, hash-bound human review of only
  the gates assessed as affected for a Minor or Standard CR or bug task. Unchanged gates must
  pass existing reuse checks, every artifact hash is rechecked at approval, and a stale or
  changed class refuses approval. Approval writes the normal gate request/approval audit pair
  tagged with the review ID, and a G1-affecting review creates a new immutable baseline. G4 and
  deployment approval are unchanged. Reviews live in `.sdlc/change_reviews.json` and are audited
  by `validate` (CR-038, T-279, REQ-077, ADR-027).
- Report risk routing once it is in use: `status` shows each CR or open bug's class, route and
  tier floor, pending change reviews, and gates approved through a review. `trace` and gate
  evidence packets add a deterministic Risk routing section. `validate` warns about stale classes
  and a CR's declared Verification tier below its class floor. Output is unchanged while routing
  has never been used (CR-038, T-280, REQ-077, REQ-049).
- Document risk-tiered routing in the change, fix and lifecycle workflows, the README and the
  user, developer and operations guides (CR-038, T-282). Add a synthetic T3 walkthrough
  (Minor through a combined review, Major through sequential gates) and the v1.23.0 test report;
  bump `sdlc/VERSION` to 1.23.0 (CR-038, T-283).
- `test_cli_split.py` declares commands added after the split and strips them before golden
  comparison, so all pre-existing CLI surface is still compared exactly (CR-038, T-278, REQ-079).

## 1.22.0 - Included in 1.25.0 (not published separately)

- Split the 17,000-line tracker CLI into the `sdlc/tools/sdlc_cli/` package of standard-library
  modules, each at most 2,500 lines. `sdlc/tools/sdlc.py` remains the entry point and a
  compatibility facade, so command names, options, help, output, exit codes and tracker state are
  unchanged (CR-038, T-271–T-274, REQ-079, ADR-029).
- Add the `test_cli_split.py` regression harness. It compares parser, help and command transcripts
  with goldens captured from the unsplit CLI, enforces module size and import rules, and allows
  only patch-target changes to existing tests (CR-038, T-270, REQ-079).
- Install, upgrade from v1.21.0, receipts and handover export handle the package files as
  framework-owned; `__pycache__` is never installed (CR-038, T-275, REQ-079, REQ-026).
- Governance CI checks out full history so the patch-target check can compare against the split
  base (CR-038, T-270).
- Document the package layout, seams, size limit and golden-regeneration rule in the developer
  guide, and update stale baseline and ADR references (CR-038, T-276).

## 1.21.0 - Published (2026-12-23)

- Add stable Python-symbol and Markdown-section citation anchors. Fingerprint only the anchored
  content so line movement and unrelated file edits do not invalidate citations; missing or
  ambiguous anchors remain explicitly invalid with source-free diagnostics (CR-033, T-257,
  REQ-071).
- Add an informational APICM report for accepted-record freshness, pending proposal counts by
  kind, and active requirements without accepted knowledge; it refreshes the local index, creates
  no proposals, and completes with exit code zero (CR-033, T-258, REQ-071).
- Report first-seen, added, or changed uncited source/test paths and unlinked active requirements
  during APICM refresh; add pending-only proposal summaries and owner/delegate deferral with a
  typed confirmation, without changing accepted records (CR-033, T-259, REQ-071).
- Add validated owner/delegate APICM proposals for new knowledge records and repairs to pending
  invalidations. Only typed-confirmed acceptance writes accepted records; repair preserves the
  record identity, rechecks hashes, supersedes its invalidation, and supports same-reviewer
  resumption after an interrupted write (CR-033, T-260, REQ-071).
- Surface APICM freshness and pending-proposal summaries at code-task review, `status`, and G4
  evidence when enabled; report failures informationally without blocking lifecycle transitions
  or changing disabled-mode output (CR-033, T-261, REQ-071).
- Run the APICM freshness report in the SDLC governance workflow only when enabled and keep it
  non-failing so advisory findings or errors do not change the job result (CR-033, T-262, REQ-071).
- Add dependency-ordered task batch plans and interactive, single-use authorization bound to
  exact task selections, per-task file scopes, and the approved G3 plan. Advance one task at a
  time through the standard task workflow; failed verification or scope drift stops the batch,
  without bypassing task review (CR-034, T-244–T-245, REQ-049, REQ-072).
- Persist declined, failed, and unapplied GitHub sync actions with target, checkpoint, preview
  fingerprints, and per-action outcomes. Resolve actions only after read-only verification of
  their intended GitHub postconditions; legacy or uncertain actions remain pending
  (CR-034, CR-035, T-246, T-267, REQ-038, REQ-072).
- Emit one fresh read-only sync preview when a configured batch completes or stops, while keeping
  separate G4 and deployment previews and per-run application decisions (CR-034, T-247,
  REQ-038, REQ-072).
- Separate focused verification from release regression runs; bind release results to the
  approved command, Git candidate revision, and relevant repository inputs, and require reruns
  when the binding becomes stale (CR-034, T-248, REQ-051).
- Generate deterministic, read-only gate evidence packets with tracker records, artifact hashes,
  traceability, validation, verification status, open questions, and pending Project sync
  actions (CR-034, T-249, REQ-049).
- Add `cr timing` reports from structured tracker events and local CI provenance, exposing
  missing timestamps and overlaps without inferring durations or combining intervals
  (CR-034, T-250, REQ-049, REQ-051).
- Keep the CR-034 timing comparison as post-release work while retaining structured timing and
  missing/overlap reporting; make no savings or target claim before comparable measurements
  (CR-036, T-268, REQ-049).

## 1.20.0 - Published (2026-12-22)

- Reconcile recovered APICM evidence and duplicate pending proposals without changing accepted
  records; changed evidence with a resolvable anchor produces a citation-only proposal
  (CR-032, T-238–T-239, REQ-071).
- Add owner/delegate batch review for citation-refresh proposals with a bound preview, typed
  confirmation, per-item record/evidence rechecks, and resumable finalization after interruption
  (CR-032, T-240–T-242, REQ-071).
- Keep APICM refresh from accepting or rejecting proposals, and prevent individual acceptance of
  citation-refresh proposals (CR-032, T-238–T-243, REQ-071).

## 1.19.0 - Published (2026-12-22)

- Add opt-in QA settings and audited, on-demand skips. Automatic QA integration defaults off;
  inspecting QA or recording a skip does not enable it, and a skip never counts as a pass
  (CR-031, T-221, REQ-073–REQ-076).
- Add on-demand QA defect records with their own severity, priority, root cause, linked work,
  builds, and status history, without changing existing bug tasks (CR-031, T-222, REQ-073).
- Record build-specific defect retests by a different declared actor from the fixer. Failed
  retests reopen the defect; actor names are self-reported (CR-031, T-223, REQ-049, REQ-073).
- Preview opted-in defect fields for linked GitHub bug issues and their Project items. Use
  `--skip-qa` to leave projected QA fields untouched for a sync run (CR-031, T-224,
  REQ-017, REQ-018, REQ-073).
- Add on-demand advisory testability review and explicit registration of stable acceptance
  criterion IDs without gating G1 (CR-031, T-226, REQ-020, REQ-074).
- Add a test case catalogue and criterion-level design coverage reports, distinct from
  execution outcomes and tracker task completion (CR-031, T-227, REQ-074, REQ-075).
- Record QA verification targets, environment and build labels, and synthetic or masked test
  data declarations; missing inputs remain visible (CR-031, T-228, REQ-074, REQ-076).
- Record build- and environment-scoped QA runs, distinguishing declared manual outcomes from
  actual results of authorized named commands (CR-031, T-230, REQ-051, REQ-052, REQ-075).
- Plan advisory smoke, sanity, or full regression from CR or bug impact candidates. Keep unrun
  suites visible and case-scoped evidence separate (CR-031, T-231, REQ-075).
- Plan and record optional UAT and time-boxed exploratory sessions independently. Preserve
  skipped and later outcomes without treating business sign-off as G4 (CR-031, T-232, REQ-075).
- Report QA metrics by named build, environment, and UTC observation window. Show source
  counts and unavailable denominators rather than estimating them (CR-031, T-234, REQ-076).
- Track owned, expiring case quarantines, scoped human acceptance of deferred defects, and
  optional strict QA checks at G4 and deployment request boundaries only
  (CR-031, T-235, REQ-073, REQ-076).
- Document opt-in QA in intake, testing, fixing, review, and deployment workflows and in
  the test-plan, test-report, and bug templates (CR-031, T-236, REQ-069, REQ-073–REQ-076).

## 1.18.0 - Candidate (unreleased)

- Add owner-confirmed autonomy profile and grant records, with Assisted as the default,
  expiry and revocation, and tracker audit checks. Reuse eligible verification commands only
  through one-session, fingerprint-bound Windows Sandbox grants with per-run fallback when
  isolation or trusted-input checks fail. Allow task review bypass only for explicitly
  G3-allowlisted low-risk work with complete passing evidence; all other work remains on review
  (CR-030, REQ-024, REQ-051, REQ-052, REQ-072).
- Allow explicitly selected GitHub sync grants to apply only fresh, target-bound issue creation
  and approved field updates; reject stale identity, policy, target or out-of-scope plans before
  GitHub writes (CR-030, REQ-017, REQ-018, REQ-038, REQ-072).
- Gate Autonomous task review bypass on an optional G3-hashed eligibility artifact, exact
  task/path scopes, unchanged task and verification criteria, and complete passing post-start
  evidence; legacy G3 approvals remain ineligible (CR-030, REQ-024, REQ-036, REQ-051, REQ-072).

## 1.17.0 - Candidate (unreleased)

- Add APICM as an opt-in, local product-intelligence capability for existing SDLC workflows
  (CR-028, CR-029, REQ-071).
- Add repository inventory, versioned evidence-cited knowledge, incremental worktree-scoped
  indexing, ranked task context, impact candidates, and owner-reviewed update proposals.
- Defer NFR-04 from initial-release acceptance under CR-029; preserve its original thresholds
  for M66 follow-up and make no initial-release token-savings claim.
- Fix stale revision-only APICM evidence after clean index rebuilds (BUG-012, REQ-071).
- Retry a transient SQLite lock once during APICM context retrieval before falling back to
  explicitly labelled path-only results (BUG-013, REQ-071).

## 1.16.0 - Candidate (unreleased)

- Let a named human classify an approved change as requirement-neutral and include it in a
  reviewed G1 baseline without inventing requirement revisions (CR-025, REQ-057, REQ-062).
- Validate neutral classification evidence across CR state, audit history and G1 snapshots, and
  surface its baseline association in CR and requirements reports (CR-025, REQ-057, REQ-062).
- Document the requirement-neutral classification and G1 workflow, its task-hold behavior, and
  the separate release and deployment approvals, and clarify the change-request ID examples
  (CR-025, REQ-057, REQ-062).

## 1.15.0 - Candidate (unreleased)

- Allow a named human to retire an unused deployment approval after a matching, later
  deployment succeeds, preserving the original approval and recording the reason and
  replacement in the tracker audit history (CR-023, REQ-070).
- Report the replacement, reject superseded approvals at execution checks, and validate the
  decision against the deployment audit trail (CR-023, REQ-070).

## 1.14.0 - Published (2026-12-16)

- Add human-confirmed product documentation opt-in with a missing-outcome inventory and
  preflight covering existing tasks, including completed work (CR-022, REQ-069).
- Record updated documentation paths or a reason for no update per task, and enforce outcomes
  for opted-in projects at review, completion, validation, and release readiness (CR-022, REQ-069).
- Provide user, developer, operations, and client handover templates and integrate their
  maintenance into implementation, fixes, and release review (CR-022, REQ-069).
- Draft the four guides for this repository as examples of the workflow. They are not approved
  for client handover.

## 1.13.0 - Published (2026-12-14)

- Record the readable framework release from `sdlc/VERSION` alongside SHA-256 fingerprints
  for applied installer changes, without rewriting legacy receipt entries (CR-021, REQ-068).
- Preview existing-install upgrades with ownership checks, release notes, a deterministic
  plan hash, and explicit per-path replacements instead of broad `--force` (CR-021, REQ-068).
- Apply reviewed upgrades with atomic per-file writes and receipt updates, reporting partial
  progress without automatic rollback (CR-021, REQ-068).
- Offer opt-in pruning for obsolete receipt-verified framework files and managed instruction
  sections without removing surrounding product text (CR-021, REQ-068).
- Run trusted offline tracker validation after upgrades and report the result separately from
  file application, without executing product verification commands (CR-021, REQ-068).

## 1.12.1 - Candidate (not released)

- Derive GitHub Epic and Feature delivery status from tracker task assignments and requirement
  links, independently of the single-parent issue hierarchy (CR-020, REQ-017).

## 1.12.0 - Published (2026-12-14)

- Record applied installer changes in a versioned ownership manifest with content
  fingerprints (CR-019, REQ-065).
- Preview a local handover from a committed Git snapshot, with explicit file
  classification and no source repository changes (CR-019, REQ-066).
- Export a reviewed snapshot to a new destination after interactive confirmation and
  staged integrity checks (CR-019, REQ-066).
- Check exported inventory and hashes, flag framework dependencies, and write a local
  verification report (CR-019, REQ-067).
- Add `/sdlc-handover` guidance and the client delivery checklist (CR-019, REQ-066/067).

## 1.11.0 - Published (2026-12-14)

- Add requirement maturity, owner assignment and endorsement commands, including deferral
  metadata and read-only legacy defaults (CR-018, REQ-058/061).
- Add BA change-request triage, deferred/withdrawn dispositions and legacy `proposed` state
  compatibility (CR-018, REQ-062).
- Preserve the effective G1 baseline during re-baselining and gate task work on requirement,
  CR-link and owner-recorded impact assessments (CR-018, REQ-057).
- Add CLI-managed requirement questions and decisions with stable IDs, requirement links,
  named owners/responders, validated audit history, and three-way reconciliation support
  (CR-018, REQ-059).
- Require agreed or explicitly deferred requirements at G1, block open blocking questions,
  and bind discussion records into G1 evidence (CR-018, REQ-058/059).
- Reopen agreement after approved-CR requirement edits by clearing old endorsements and
  requiring owners to endorse the revised content (CR-018, REQ-061).
- Add immutable, labeled `req round capture` snapshots and integrity-verified Markdown
  comparisons for requirement, question, and decision changes (CR-018, REQ-060).
- Add human-confirmed, immutable clarification addenda linked to approved CRs, baselines and
  requirements, with audit, hash validation and `clarified` CR closure (CR-018, REQ-063).
- Add deterministic `baseline diff --format business` summaries of approved requirement
  changes, linked CR rationale and scope, and separate wording-only clarification addenda
  without inferred impacts or estimates (CR-018, REQ-064).
- Document BA-led multi-round intake, owner endorsements, CR triage, affected-only work pauses,
  and the normative-change versus clarification routes across workflows, templates, README,
  and the refreshed proposal (CR-018, REQ-057–REQ-064).

## 1.10.0 - Published

- Add offline UX reference registration and listing with local asset paths, source, licence,
  fidelity, requirement and screen links; strict references may use one design direction and
  tokens derived from references require owner confirmation (CR-017, REQ-039/056).
- Extend offline `ux check` to validate reference metadata, licences and paths, detect network
  prototype resources, warn on oversized reference folders and uncovered UI requirements
  (CR-017, REQ-041/056).

## 1.9.0 - Candidate (not released)

- Extend read-only `cr impact` with evidence-linked source and test candidates, explicit
  repository-relative `--path` inputs, and missing-scope reporting (CR-015, REQ-053).
- Add a versioned external CI/CD evidence registry with provenance, source revisions, and
  related CR/task/deployment links; references are recorded without fetching source data
  (CR-015, REQ-054).
- Add read-only preview and explicit local import for selected GitHub issues, preserving a
  unique external source identity separately from managed issue mappings (CR-015, REQ-054).
- Add preview-first `state reconcile` for merging independent tracker records and append-only
  history, preserving every appended event occurrence including identical records, with conflict
  detection and validation before apply (CR-015/016, REQ-055).
- Make worktree merge-conflict tests independent of ambient Git identity and verify that the
  intended conflict state exists (BUG-009, REQ-055).

## 1.8.0 - Published (2026-12-10)

- Add read-only `cr impact` gate recommendations based on approved evidence and assessed
  risks. Unknown or affected gates are listed for re-review (CR-014, REQ-049).
- Require the revised SRS for incremental brownfield G1 snapshots (CR-014, REQ-050).
- Add a CLI-managed registry for platform-specific verification commands, with explicit
  validation and no execution on registration (CR-014, REQ-052).
- Run registered commands only after interactive, configuration-bound consent and
  record redacted pass, failure or timeout evidence (CR-014, REQ-051/052).
- Map existing test suites to requirements and tasks without relocating product
  tests; report unsupported and unrun suites separately (CR-014, REQ-051).

## 1.7.0 - Published (2026-12-10)

### Added

- Add safe adopt-mode installer preflight with marker-managed instruction merges, configurable
  docs/requirements roots, optional GitHub workflow exclusion, and dry-run reporting
  (CR-013, REQ-048).
- Add brownfield tracker initialization with configurable documentation and requirements roots;
  require a clean Git worktree to capture the existing-code commit for G1 (CR-013, REQ-046/048).
- Report project mode and route brownfield projects preparing their initial G1 through the
  adoption workflow, while preserving the pending human-approval step and legacy greenfield
  behavior (CR-013, REQ-046/048).
- Add a synthetic brownfield sample product and adoption walkthrough under
  `sdlc/samples/brownfield/`, with a regression test that adopts it end to end (CR-013, REQ-046–048).
- Document the complete existing-repository adoption flow, including safe install preview,
  brownfield initialization, evidence-based discovery, owner review and the existing-code G1
  baseline; link the synthetic walkthrough (CR-013, REQ-046–048).

### Fixed

- Installer `.gitignore` merges now append only and preserve existing bytes and CRLF line
  endings instead of normalizing product-owned lines (CR-013, REQ-046).
- Marker-managed instruction merges now use the product file's line endings for the framework
  section, so a rerun is byte-identical even when the framework checkout uses different line
  endings (CR-013, REQ-048).

## 1.6.0 - Published (2026-12-09)

Publication outcome: [GitHub Release](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.6.0).

### Added

- Document the post-G2 workflow for creating project-owned Copilot instructions from approved
  requirements, architecture and ADRs; keep UX-specific guidance conditional on UX approval
  (CR-012, REQ-044).
- Make `validate` warn, without blocking work, when product instructions are missing after G3/
  implementation start or are older than accepted architecture/ADR sources; check frontend
  instructions only for enabled and approved UX (CR-012, REQ-045).
- Add README examples for source-cited product rules, UX path-scoped instructions, and the
  non-blocking freshness warnings (CR-012, REQ-044/045).

## 1.5.0 - Published (2026-12-08)

Publication outcome: [v1.5.0 release record](docs/release/release-outcome-1.5.0.md).

- Add opt-in UX configuration after G1, with named UI surfaces, Lite and Standard levels,
  and interactive, audited owner decisions (CR-010, REQ-040).
- Require an artifact-backed UX approval before new G3 requests and UI-task starts only for
  projects that opt in; add explicit `--ui` / `--no-ui` task classification (CR-010, REQ-040).
- Add `/sdlc-ux`, design brief and specification templates, and a no-build prototype
  structure example for developing product-specific design directions (CR-010/CR-011, REQ-039/042).
- Add offline `ux check` for token validity, WCAG contrast, and prototype review warnings
  (CR-010, REQ-041).
- Add the P1-P16 practice catalogue, Lite and Standard scope guidance, and the
  Anti-AI-Slop and owner walkthrough validation template (CR-011, REQ-042/043).
- Integrate UX screen references, approved tokens and components, and accessibility
  review into planning, implementation and review (CR-010/CR-011, REQ-039–043).

## 1.4.0 - Candidate (not released)

### Added

- Required dry-run and explicit-confirmation sync checkpoints are now part of the plan,
  implement, change, fix, test, review and deploy workflows. Readiness guidance lists outstanding
  sync changes before G4 and deployment requests. `status` displays the saved GitHub Project;
  `validate` locally warns about unmapped milestones, active requirements and tasks when sync is
  in use. Real sync persists issue numbers for these records; dry runs remain tracker-read-only
  (CR-009, REQ-038).

## 1.3.0 - Published (2026-12-07)

### Added

- Define T1/T2/T3 risk-based verification for framework changes, including required rationale
  and evidence in change, test, and review artifacts; updated workflows require owner-recorded
  risk acceptance before using a lower tier (CR-008, REQ-036).
- `sample create --dir <path> --phase <intake|design|plan|implement|test|review>` generates
  an isolated synthetic walkthrough project without altering the calling project; destination
  safeguards protect existing SDLC projects and the framework repository. `status` and
  `validate` identify synthetic decisions as fixture data, not human approvals (CR-008, REQ-037).
- New CRs are marked for verification-tier review; `validate` warns when a newly registered
  change request lacks a `## Verification tier` section. Earlier and historical CRs are not
  warned (CR-008, REQ-036).
- `validate` warns when the SRS header contains current approval-state wording; the SRS
  template and intake/change guidance keep approval state in the tracker and baseline manifest.
  Functional and quality-attribute requirements are grouped under area subheadings
  (CR-007, REQ-032, REQ-035).
- `req report [--out <path>]` generates a deterministic requirements history covering source
  documents, initial and later approved baselines, included changes and their requirement
  effects, historical CR imports, linked deployments, and the current area-grouped register
  (CR-007, REQ-030).
- `baseline edition BL-n` generates a standalone approved SRS from an integrity-verified
  snapshot, including approval metadata, revision history, verbatim SRS content, and grouped
  requirement appendix; `validate` warns about edition drift without rewriting it
  (CR-007, REQ-031).
- `baseline diff --format md` shows added, removed, and field-by-field changed requirements,
  plus unified text diffs for changed snapshot artifacts; JSON remains the default
  (CR-007, REQ-033).
- `cr import` records pre-registry change requests as hash-verified historical entries with
  explicit external-approval provenance and per-import human confirmation; these entries do not
  authorize edits or enter approved baselines (CR-007, REQ-034).
- Requirements support an optional subject area via `req add/update --area`; `req list --area`
  filters case-insensitively, and area edits retain normal CR authorization and revision history
  (CR-007, REQ-035).
- Deployment requests now record the latest approved requirement baseline; `deploy list` and the
  traceability matrix show the link. Existing deployments remain unlinked, and pending G1
  requirement changes are reported without being treated as baselined (CR-007, REQ-029).

## 1.2.0 - Published (2026-12-04)

### Added

- Add an ISO/IEC/IEEE 29148-aligned checklist for reviewing incomplete notes and expand the SRS
  template with document control, verification methods, and traceability (CR-005, REQ-019).
- Intake now records cited findings and linked clarification questions before drafting the SRS,
  and includes the analysis and question log in the G1 review (CR-005, REQ-019).
- `req add` and `req update` accept optional rationale and verification method; `validate` warns
  about vague wording in active requirements without failing on those warnings (CR-005, REQ-020).
- `/sdlc-docs` supports project proposals after G1; `validate` warns about proposal references
  that are unknown, removed, or missing active must-have requirements (CR-005, REQ-021).
- Gate requests record SHA-256 hashes of reviewed UTF-8 artifacts and reject approval of changed
  or missing evidence. Previously approved gates without hashes remain valid (CR-005, REQ-023).
- G1 preserves byte-for-byte copies of reviewed files and the requirements register, with
  approver details in the manifest. The CLI lists, shows, and compares baselines, and validates
  snapshot integrity (CR-005/006, REQ-023, REQ-028).
- Planning entries and work status transitions require G1 approval (CR-005, REQ-022).
- Add a change-request register with impact previews and audited, human-only decisions
  (CR-005/006, REQ-024, REQ-028).
- Require an approved CR for post-G1 requirement edits and record old/new values in the
  requirement history and audit log (CR-005, REQ-024, REQ-025).
- Pause work linked to approved changes until G1 baselines them; archive the approved CR
  documents and both registers alongside the reviewed SRS (CR-005/006, REQ-022–REQ-024).

## 1.1.0 - Published (2026-12-04)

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
