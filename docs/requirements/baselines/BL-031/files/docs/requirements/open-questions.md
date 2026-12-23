# Open questions & assumptions — Agentic SDLC Framework

| ID | Question | Why it matters | Recommended default | Status | Answer / decision | Date |
|---|---|---|---|---|---|---|
| Q-001 | Which scanner tools and advisory sources are acceptable, including licensing and hosted services? | Affects privacy, cost, supported ecosystems, and CI setup | Portable, pluggable CLI tools; record version and coverage limits | In design | User selected portable open-source strategy and pluggable per-stack SAST; proposed defaults are in ADR-001 | 2026-12-03 |
| Q-002 | How should configured enforcement and human risk decisions be represented and audited? | Findings must not block by default, but teams may opt into stronger policies | Store an explicit decision with finding IDs, owner, rationale, mitigation, approver, timestamp, and expiry | In design | User selected advisory-by-default, optional enforcement, and a human continuation path; proposed terminal CLI record is in ADR-002 | 2026-12-03 |
| Q-003 | What artifact access and retention period apply to SARIF, reports, and SBOMs? | Security findings can reveal sensitive implementation details | Restrict artifacts to repository collaborators and use the repository's configured retention policy | Answered | Private to repository collaborators; follow configured repository/organization artifact retention | 2026-12-03 |
| Q-004 | How should ASVS Level 2 controls be marked when no automated check can verify them? | Prevents false claims of complete coverage | Mark as not tested and identify evidence or manual review needed; never infer pass from missing findings | Proposed | Architecture proposes verified, failed, not tested, or not applicable with rationale; review in G2 | 2026-12-03 |
| Q-005 | Should SCA prioritize exploitable/runtime-reachable vulnerabilities or all known vulnerable dependencies? | Changes the balance between actionable risk and broad dependency hygiene | Report all; use reachability as context, not as the only severity signal | Proposed | Report all findings; only optional enforcement policy applies thresholds, with human risk acceptance | 2026-12-03 |
| Q-006 | When is the Project Proposal generated, and does it need its own gate? (CR-005) | Proposal must stay consistent with approved requirements without adding process | After G1 (preliminary), refreshed after G2/G3; no new gate | Answered | As recommended; proposal sign-off is optional | 2026-12-04 |
| Q-007 | How are post-baseline requirement changes approved? (CR-005) | Unapproved scope must not be applied or built | Human-only `cr approve` before edits, then G1 re-approval of the updated baseline | Answered | Two-step model as recommended | 2026-12-04 |
| Q-008 | Should the tracker restrict who may approve gates (approver register)? (CR-005) | A local CLI cannot prove identity | Keep human-only interactive approval with free-text `--by` | Answered | No approver register; keep `--by "<ApproverName>"` (made mandatory and shown in baselines by REQ-028); use GitHub controls for identity | 2026-12-04 |
| Q-009 | Where are approved requirement baselines stored? (CR-005) | Auditors need the exact approved version | `docs/requirements/baselines/BL-<n>/` | Answered | As recommended | 2026-12-04 |
| Q-010 | How should G1 approval metadata coexist with exact artifact hashes? (CR-006) | Updating the SRS after approval would change the reviewed content | Preserve exact hashes; record approver and time in the baseline manifest and CR record, without post-approval SRS edits | Answered | CR-006 approved by ScalableParimal; exact-hash/manifest-only approach; REQ-028 replaces baselined REQ-027 because the tracker cannot replace acceptance criteria | 2026-12-04 |
| Q-011 | How should small brownfield changes reuse gate approvals? (CR-014) | Scope reduction must not bypass a gate whose artifacts or risk are affected | Reuse unchanged approvals; reopen affected gates in order; keep G4 and deployment approval human-only | Answered | Confirmed in approved CR-014; the tracker records the formal decision | 2026-12-10 |
| Q-012 | How should incremental requirement changes be baselined? (CR-014) | Requirements need provenance without forcing a complete SRS rewrite | Update only affected requirements and create an immutable G1 baseline for each approved requirement change | Answered | Confirmed in approved CR-014; the tracker records the formal decision | 2026-12-10 |
| Q-013 | When may assistants run discovered or configured product commands? (CR-014) | Existing commands may modify data or access external systems | Require owner review and authorization before first run; record the exact command and result | Answered | Confirmed in approved CR-014; the tracker records the formal decision | 2026-12-10 |
| Q-014 | What objective criteria define a small change that can reuse approvals? (CR-014) | Ambiguous size rules could under-scope review and evidence | Reuse only when approved artifacts and relevant risks are unchanged; reopen affected gates in order; unknown impact escalates | In design | Requester selected artifact-and-risk mapping: G1 for requirement/SRS changes, G2 for architecture/interface/security/command-model changes, G3 for plan/task/milestone/effort changes; G2 approval pending | 2026-12-10 |
| Q-015 | What command configuration and execution safeguards should Phase 2 use? (CR-014) | Command execution creates safety and portability risks | Use dedicated CLI-managed JSON with argument arrays; no shell or automatic execution; session-bound first-run consent and fresh scope authorization for side effects | In design | Requester selected `.sdlc/verification-commands.json`, per-platform argv, 600-second default/3600-second maximum, session-scoped authorization, per-run scope approval for write/network/credential/unknown effects, and concise redacted evidence; G2 approval pending | 2026-12-10 |
| Q-016 | Should all four Phase 2 requirements be `must` and delivered together? (CR-014) | Priority and sequencing affect scope, plan and schedule | Deliver the cohesive four-capability scope together | Answered | All four are `must` and delivered together in approved CR-014; the tracker records the formal decision | 2026-12-10 |
| Q-017 | Which existing CI/CD evidence formats should CR-015 support first? | Format selection affects portability, effort and whether framework tooling must access external systems | Start with explicit links and structured source/revision/status metadata; do not fetch logs or artifacts automatically | Answered | [ADR-012](../adr/ADR-012-brownfield-impact-integrations-and-parallel-delivery.md) selects provider-neutral CI/CD references with structured provenance and no automated retrieval of logs or artifacts. | 2026-12-11 |
| Q-018 | How should parallel tracker changes be reconciled when files or IDs conflict? | Unsafe reconciliation could lose records or invalidate audit history and approvals | Keep Git as the transport, detect conflicts before accepting combined tracker state, preserve event history, and require human resolution for ambiguity | Answered | [ADR-012](../adr/ADR-012-brownfield-impact-integrations-and-parallel-delivery.md) selects preview-first Git-aware three-way reconciliation that blocks conflicts and preserves append-only history. [CR-016](changes/CR-016.md) clarifies preservation of repeated events. | 2026-12-11 |
| Q-019 | For CR-017, how should `ux check` decide which approved requirements are UI requirements when reporting prototype coverage gaps? | Without a reliable UI marker, coverage warnings could be noisy or miss requirements | Use requirements linked to `ui` tasks, plus any REQ IDs listed in the UX brief scope; warn only, never error | Answered | Owner accepted the recommended default on 2026-12-13; recorded in REQ-041 under CR-017. | 2026-12-13 |
| Q-020 | For CR-017, should large reference assets (screenshots, template archives) have a size limit or Git LFS guidance? | Binary references can bloat product repositories | Warn above 5 MB per reference folder and recommend Git LFS or external storage with a recorded link; no hard limit | Answered | Owner accepted the recommended default on 2026-12-13; recorded in REQ-056 under CR-017. | 2026-12-13 |
| Q-021 | Which requirement maturity states are eligible for the active G1 baseline under CR-018? | G1 must represent requirements stakeholders have agreed to, not unfinished discovery | Only agreed requirements enter G1; proposed and in-discussion items remain visible outside the baseline; deferred items stay excluded | Answered | Owner selected agreed-only G1 eligibility; unresolved blocking questions prevent G1. | 2026-12-13 |
| Q-022 | How can a behavior-preserving wording clarification avoid a new G1 without changing an immutable approved baseline? | Approved SRS snapshots and registers must remain exact and auditable | Require an approved CR and human review; record a separate clarification addendum linked to the baseline, leaving the approved SRS and register unchanged | Answered | Owner selected a separate linked addendum; any normative SRS wording change requires the full G1 process. | 2026-12-13 |
| Q-023 | How should CR-018 requirements be prioritized and sequenced? | Priority determines delivery scope and planning | Treat all eight capabilities as Must and deliver them together | Answered | Owner selected all eight as Must and one cohesive delivery. | 2026-12-13 |
| Q-024 | What owner input is required before a requirement can be marked agreed? | Agreement needs accountable stakeholder confirmation without creating another formal gate | Assign one or more owners; record each endorsement; require all assigned owners to endorse before marking agreed; retain human G1 as the formal approval | Answered | Owner selected required endorsements from all assigned owners; endorsements do not replace G1. | 2026-12-13 |
| Q-025 | Who performs change triage and who makes the formal decision? | Triage should organize requests without weakening change approval | BA records triage; a named human approves or rejects; defer/withdraw decisions require a rationale | Answered | Owner selected BA-led triage and human formal approval; deferred requests may return to triage with a new decision record. | 2026-12-13 |
| Q-026 | Which repository content needs export support in the first release beyond ordinary tracked files (submodules, Git LFS objects, symlinks)? | A committed snapshot can otherwise contain pointers or omit required assets | Report unsupported entries and require an explicit resolution; do not fetch dependencies or follow links silently | Answered | Parimal Shere selected blocking export until these entries are explicitly excluded or resolved offline and reviewed; see REQ-066 under [CR-019](changes/CR-019.md). | 2026-12-14 |
| Q-027 | Which product CI, instructions and documentation references must block an export rather than be reported for review? | Static inspection cannot reliably resolve every indirect product dependency | Block known unresolved references needed to build or operate the product; flag uncertain cases and require owner review | Answered | Parimal Shere selected blocking known build, CI or operational dependencies and requiring review of uncertain references; see REQ-067 under [CR-019](changes/CR-019.md). | 2026-12-14 |

## Assumptions

| ID | Assumption | Source | Risk if wrong |
|---|---|---|---|
| A-001 | Initial profiles cover Python, JavaScript/TypeScript (including React and jQuery), and .NET | User decision in intake | Other stacks will need follow-up profiles |
| A-002 | Security baseline is OWASP ASVS v5 Level 2, with WSTG testing references and NIST SSDF process mapping | User decision in intake | Level 2 may exceed the team's initial implementation capacity |
| A-003 | DAST is opt-in and limited to explicitly authorized non-production targets | User decision in intake | Production testing requires a separate approval and plan |
| A-004 | Security testing is opt-in and advisory by default; a project may explicitly enable enforcement, with a human risk-decision path to continue | User decision in CR-001 | Poor exception handling could either block delivery or hide risk |
| A-005 | Outputs include SARIF, Markdown, and CycloneDX SBOM where inventory is available | User decision in intake | Some projects may need additional report formats |
| A-006 | Proposal cost and effort figures are rough estimates supplied or confirmed by humans; missing values are marked `[Input needed]` | CR-005 decision | Stakeholders could read AI estimates as commitments |
| A-007 | Artifact hashes use line-ending-normalised text so Windows and Linux checkouts match | CR-005 impact analysis | Spurious "artifact changed" refusals across platforms |

## APICM (CR-028) discussion

Parimal Shere answered tracker questions Q-001 through Q-007 on 2026-12-17. See discussion
snapshots [RD-001](discussions/RD-001/manifest.json) and
[RD-002](discussions/RD-002/manifest.json).
These APICM questions are linked to REQ-071 and are distinct from the legacy questions above.
The answers inform the [APICM FRD](apicm-frd.md); they are not endorsement of the full
requirement or G1 approval.

| Question | Decision topic | Recorded answer | Status |
|---|---|---|---|
| APICM/Q-001 | Initial stacks and workflow coverage | Portable inventory, deeper Python support, and brownfield adoption/change-fix/implementation/test-review pilot. | Answered |
| APICM/Q-002 | Persistence and data boundary | Local-only; version reviewed records and citations, not raw source or the rebuildable index; exclude sensitive paths/content even if tracked. | Answered |
| APICM/Q-003 | Refresh and update acceptance | Detect approved-change evidence at the existing review checkpoint; product owner or delegate accepts proposed updates. | Answered |
| APICM/Q-004 | Pilot success measures | Ten labelled change/fix tasks, at least 30% median token reduction, at least 80% recall@10, and no critical misses; latency targets provisional. | Answered |
| APICM/Q-005 | Mapping to approved CR scope | Use REQ-071 for the 13 Must criteria; keep NFR-05/06 as non-baseline candidates until a later approved CR. | Answered |
| APICM/Q-006 | Requirement owner and endorsement | Parimal Shere owns and endorsed REQ-071 after reviewing the SRS and FRD; G1 approval remains separate. | Answered |
| APICM/Q-007 | Pilot platform matrix | Windows and Linux, Python 3.10+ for the pilot verification matrix. | Answered |
| CR-029/Q-008 | Follow-up milestone | Which future milestone or release and target date will complete deferred NFR-04 verification? | Answered by Parimal Shere on 2026-12-19: retain the benchmark in M66 with no date or release commitment until local tooling is authorized. Retire T-211 without verification and link a replacement to it when follow-up planning begins. |
| CR-029/Q-009 | APICM release version | Which new release version will include APICM, given v1.16.0 is already published at a different baseline and commit? | Answered by Parimal Shere on 2026-12-19: target v1.17.0 under BL-022, subject to fresh G4 and deployment approval. Do not reuse v1.16.0. |

## Risk-based SDLC autonomy (CR-030) discussion

Parimal Shere answered the CR-030 tracker questions on 2026-12-21. The requirements were
separately endorsed and baselined in BL-023; these G2 design decisions inform the proposed
architecture and do not authorize implementation before G2/G3 re-approval.

| Tracker question / decision | Topic | Recorded answer |
|---|---|---|
| Q-010 / D-003 | Profiles | Assisted preserves current confirmations by default. Balanced reuses individually granted approvals; Autonomous also allows eligible low-risk task completion. |
| Q-011 / D-004 | GitHub sync | Standing grants cover managed issue creation and updates to existing approved fields only. Closing, reopening, unlinking and Project schema changes require per-run confirmation. |
| Q-012 / D-005 | Verification | Use revocable, time-limited grants only in isolation with no network or credentials. Invalidate reuse when trusted execution inputs change; otherwise require fresh authorization. |
| Q-013 / D-006 | Review and test exit criteria | Only preclassified low-risk tasks with complete evidence may skip individual review. Reuse approved exit criteria while scope is unchanged; log and propose test tasks for gaps. |

Parimal Shere selected **Should** priority for REQ-072 and endorsed the current criteria for
REQ-017, REQ-018, REQ-024, REQ-036, REQ-038, REQ-051, REQ-052 and REQ-072. The tracker records
the endorsements and agreed maturity; G1 approval was separately recorded in BL-023.

The following non-blocking G2 design questions are answered and captured in
[RD-005](discussions/RD-005/manifest.json). The `CR-030/` prefix distinguishes these tracker
questions from legacy questions with the same numeric IDs in earlier CR sections.

| ID / decision | Question / topic | Answer / design decision | Status | Date |
|---|---|---|---|---|
| CR-030/Q-014 · D-007 | Verification-grant scope and fallback | One work session; bind to exact command and trusted-input fingerprints. If isolation or input verification is unavailable, require per-run consent. | Answered | 2026-12-21 |
| CR-030/Q-015 · D-008 | Low-risk task classification | Preclassify in the approved G3 plan with strict task-type/path allowlists. Exclude security, auth, dependencies, schemas, interfaces, UI, infrastructure, network, credentials, production and cross-component work; fail closed on scope drift. | Answered | 2026-12-21 |
| CR-030/Q-016 · D-009 | VS Code auto-approval scope | Exact local read-only commands only: `sdlc status`, `task list`, `trace`, `validate` and `git status`; all others require review. The design limits these to workspace scope. | Answered | 2026-12-21 |
| CR-030/Q-017 · D-010 | Test exit-criteria invalidation | Bind to approved G3 scope, requirements, test mapping and command configuration; any change requires owner reapproval. | Answered | 2026-12-21 |
| CR-030/Q-018 · D-011 | GitHub standing-grant lifetime | 30 days, bound to the exact repository and Project; revoke on owner, target, authorization-scope or policy change. | Answered | 2026-12-21 |

These G2 design decisions were accepted by the owner on 2026-12-21. They do not authorize
implementation; a fresh human G3 approval is still required.

## CR-034 (G2 design questions)

The following non-blocking questions are tracked in the SDLC discussion register and remain
open for G2. The recommended defaults are proposals, not accepted decisions.

| Tracker question | Topic | Recommended default | Status | Answer / decision |
|---|---|---|---|---|
| CR-034/Q-019 | Batch eligibility and maximum size | Batch only owner-named task IDs already included in the approved G3 plan; the finite task list bounds the run. Do not start tasks with unmet dependencies or continue after CR-034 stop conditions. | Answered | Parimal Shere selected the finite G3 task list with no extra numeric cap; D-012 proposes a CLI-managed, single-use authorization bound to the approved plan and task IDs. (2026-12-22) |
| CR-034/Q-020 | Project sync batch checkpoints | Produce one fresh complete preview after each bounded owner-authorized batch of tracker transitions; retain separate previews before G4 and deployment requests. | Answered | Parimal Shere selected one complete fresh preview per bounded batch at completion, plus separate G4/deployment previews; see D-013. (2026-12-22) |
| CR-034/Q-021 | Timing pilot baseline and target | Compare a representative 7–10-task pilot with a comparable measured baseline; agree any target only after measuring the baseline and make no savings claim before comparison. | Answered | Parimal Shere selected prospective timing of a comparable 7–10-task CR under the current workflow and deferring the target until measurement; see D-014. (2026-12-22) |
| CR-034/Q-022 | Pending Project sync tracking | Persist the pending preview fingerprint, checkpoint and outcome in CLI-managed tracker state, show it in status and gate evidence, and resolve it only when a later successful sync covers the same pending plan. | Answered | Parimal Shere selected persistent CLI-managed pending status and resolution by a later successful sync covering that plan; see D-016. (2026-12-22) |

Additional owner-selected G2 design decisions: D-015 proposes a deterministic Markdown
gate-evidence packet under `docs/review`, included by hash in its gate request. Generation
remains read-only with respect to source artifacts and cannot request or approve a gate. The
decisions are proposals for G2 review and take effect only after G2 approval.

## CR-033 (G2 design question)

| Tracker question | Topic | Recommended default | Status | Answer / decision |
|---|---|---|---|---|
| CR-033/Q-023 | Anchor fingerprinting ADR | Prefer a new ADR if anchor fingerprinting introduces a distinct evidence-identity model; otherwise revise ADR-021 and ADR-022 with the rationale. | Answered | Parimal Shere selected a dedicated ADR-026 because anchor fingerprinting introduces a distinct evidence-identity model; D-017 records stable symbol/section locators plus anchored-text hashing, with line ranges diagnostic and whole-file behavior retained for unanchored citations. (2026-12-23) |

## CR-036 (post-release timing follow-up)

This non-blocking question is recorded in the SDLC discussion register. It does not block the
initial release under approved CR-036; resolve it before using the CR-033 cohort in a future
cycle-time comparison.

| Tracker question | Topic | Recommended default | Status | Answer / decision |
|---|---|---|---|---|
| CR-036/Q-024 | CR-033 baseline comparability | Do not use the cohort as a comparator unless a post-release review verifies comparable scope, workflow, and sufficient structured timing evidence; show missing intervals and overlaps. | Answered | Parimal Shere decided not to use the CR-033 cohort as the measured comparator and to retain it as historical context. A comparable 7–10-task current-workflow baseline will be measured prospectively before the CR-034 batch pilot. No improvement target is set before that baseline exists, and no savings claim is made before the comparison. (2026-12-23) |

## CR-038 (G1-blocking design questions)

These questions are recorded in the SDLC discussion register. They block G1 for CR-038 until
answered. Each links to an existing affected requirement because the planned IDs (REQ-077 to
REQ-081) do not exist until the CR is approved. Q-026 builds on Q-008, which kept the
free-text `--by` approver and left identity to GitHub controls.

| Tracker question | Topic | Recommended default | Status | Answer / decision |
|---|---|---|---|---|
| CR-038/Q-025 | Change-risk classes and lower-risk review (planned REQ-077) | Minor/Standard/Major, aligned with T1–T3. A named human assigns the class; agents only propose. Major keeps G1→G2→G3. Minor and Standard use one combined, hash-bound human review of the affected artifacts. If uncertain, use Major. G4 and deployment are unchanged. Opt-in. | Answered | Parimal Shere accepted the recommended default; recorded in the tracker. (2026-12-23) |
| CR-038/Q-026 | GitHub evidence for approvals (planned REQ-078) | Opt-in. Gates and CRs need an approving PR review by a required reviewer on the commit with the reviewed hashes. Deployments need the GitHub environment approval. Evidence is checked read-only; if it is missing, mismatched or unverifiable, the approval is refused. | Answered | Parimal Shere accepted the recommended default; recorded in the tracker. (2026-12-23) |
| CR-038/Q-027 | Module split structure and compatibility (planned REQ-079) | A standard-library package split by domain, with `sdlc.py` kept as the entry point. No module over 2,500 lines. The CLI surface and state formats are unchanged. The existing suite passes without assertion edits, and a synthetic installed-project upgrade succeeds. | Answered | Parimal Shere accepted the recommended default; recorded in the tracker. (2026-12-23) |
| CR-038/Q-028 | MCP tool exposure (planned REQ-080) | A local stdio server. Read-only tools come first. State changes are allowed only as the autonomy profile permits. Approvals, typed confirmations, grant/profile changes and sync apply are never exposed. | Answered | Parimal Shere accepted the recommended default; recorded in the tracker. (2026-12-23) |
| CR-038/Q-029 | Spec Kit interoperability scope (planned REQ-081) | The `spec.md`/`plan.md`/`tasks.md` layout. Import is preview-first into proposed items only. Export writes to a new destination. The Spec Kit version is pinned at G2. | Answered | Parimal Shere accepted the recommended default; recorded in the tracker. (2026-12-23) |
