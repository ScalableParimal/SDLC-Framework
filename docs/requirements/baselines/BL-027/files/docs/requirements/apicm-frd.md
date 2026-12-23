# Functional Requirements — AI Product Intelligence & Context Management

| Version | Status at submission | Date | Change request |
|---|---|---|---|
| 0.1 | Draft for stakeholder review | 2026-12-17 | [CR-028](changes/CR-028.md) |
| 0.2 | Draft for stakeholder review | 2026-12-17 | Incorporated four stakeholder decisions on pilot scope, data handling, refresh, and evaluation. |
| 0.3 | Draft for owner review | 2026-12-17 | Mapped the 13 Must criteria to REQ-071, recorded Parimal Shere as owner, and kept NFR-05/06 outside the G1 scope. |
| 0.4 | Draft for G1 submission | 2026-12-17 | Recorded owner endorsement and the Windows/Linux, Python 3.10+ pilot matrix. |
| 0.5 | Draft for owner review | 2026-12-19 | [CR-029](changes/CR-029.md): defer NFR-04 from initial release acceptance; retain its thresholds for follow-up. |
| 0.6 | Draft for G1 submission | 2026-12-22 | [CR-032](changes/CR-032.md): extend FR-06 with cache reconciliation, per-record proposal deduplication, and owner/delegate batch review for citation-only refreshes. |
| 0.7 | Draft for G1 submission | 2026-12-23 | [CR-033](changes/CR-033.md): add freshness/coverage reporting, authoring and repair proposals, anchored-citation invalidation, and informational lifecycle visibility. |

This is a requirements review draft, not a design or implementation plan. The revised initial
release scope retains FR-01 through FR-09 and NFR-01 through NFR-03 under Must requirement
REQ-071. FR/NFR labels are traceability keys, not separate tracker IDs. CR-029 defers NFR-04
to follow-up verification (T-211) without a token-savings claim for the initial release.
NFR-05 and NFR-06 remain Should-level candidates outside the scope. BL-021 remains
authoritative until the revised requirements receive G1 approval.

## 1. Purpose, users, and scope

Reduce repeated product discovery in feature, change, defect, and maintenance work while
preserving evidence quality. Product owners and domain experts review reconstructed behavior;
analysts, engineers, testers, reviewers, and their SDLC agents retrieve targeted context.
Maintainers configure eligibility, check freshness, and review proposed knowledge updates.

APICM is a capability of the existing framework, not a separate application. It must support
existing products without an SRS. The initial pilot covers brownfield adoption, change/fix,
implementation, and test/review through a common interface reusable by other workflows.
Discovery provides a portable repository inventory, with deeper analysis for Python in the
pilot. Existing projects must continue to work without APICM.

Excluded from this draft's recommended first release: mandatory hosted storage, vendor-specific
model services, automatic approval or modification of baseline requirements, exhaustive static
analysis promises, and autonomous execution of product commands.

## 2. Framework investigation

| Existing behavior inspected | Reuse and gap |
|---|---|
| [Brownfield adoption](../../sdlc/workflows/adopt.md) discovers source and produces a cited current-state report; [architecture §18](../design/architecture.md#18-cr-013-brownfield-adoption-on-existing-product-repositories) anchors review to a clean Git revision. | Use the same evidence boundary and seed reviewed knowledge from the current-state report where available. Adoption is a snapshot, not an incremental knowledge service. |
| [Change workflow](../../sdlc/workflows/change.md), [fix workflow](../../sdlc/workflows/fix.md), and [ADR-012](../adr/ADR-012-brownfield-impact-integrations-and-parallel-delivery.md) already use candidate impact and regression links. | Extend candidate evidence, not the approval model. Static reference matching does not establish transitive completeness. |
| The [SDLC agent](../../.github/agents/sdlc.agent.md) and [implementation prompt](../../.github/prompts/sdlc-implement.prompt.md) route through shared workflows. | Provide a common, bounded retrieval contract instead of duplicating knowledge inside prompts or creating another orchestrator. |
| [Tracker source](../../sdlc/tools/sdlc.py) uses local JSON and a JSONL audit log; product instruction freshness uses source-derived timestamps. | Reuse path containment, traceability, and governance conventions. Timestamp warnings are not sufficient for per-record evidence invalidation across branches. No persistent indexed product retrieval was identified in the inspected framework. |
| [Evidence policy](../../sdlc/core/evidence-policy.md) and [documentation lifecycle](../adr/ADR-018-product-documentation-lifecycle.md) separate verified results from claims and record documentation outcomes. | Link to existing evidence and review checkpoints; don't equate documentation outcomes with verification or use product knowledge as a second requirements register. |

## 3. Proposed functional requirements

The nine functional Must criteria for REQ-071 retain the scope captured in the numbered
APICM request ([CR-028](changes/CR-028.md)); FR-06 is extended under [CR-032](changes/CR-032.md)
and [CR-033](changes/CR-033.md), which also adds acceptance to FR-07 and FR-08.

| Key | Priority / source | Requirement | Acceptance criterion and verification |
|---|---|---|---|
| FR-01 | Must / 1 | Discover eligible repository evidence: stack, modules, dependencies, APIs, schema and migrations, integrations, tests, and architecture signals. | **Test:** Given a fixture with known items, unsupported syntax and excluded paths, report observed items with source references, and explicitly identify exclusions or unknowns. Execute no product scripts. |
| FR-02 | Must / 2 | Derive candidate capabilities, workflows, and business rules without requiring formal specifications. Keep direct observations, inferences, and unknowns distinct from business intent and approved requirements. | **Demonstration:** On a repository without an SRS, surface an observed workflow, an inferred rule, and a code/test conflict with separate citations. A referenced but unrun test never sets verified status. No requirement or gate changes. |
| FR-03 | Must / 3 | Persist version-controlled, structured knowledge with stable IDs, relationships, and source provenance. Include technical decisions as links to existing ADRs where available. | **Test:** Commit sample reviewed records and open a fresh checkout with no cache or session history. Rebuild retrieval data locally and recover the same records, evidence references, and review status. |
| FR-04 | Must / 4 | Retrieve ranked, task-specific knowledge and relevant source/test references by task brief, module, symbol, or requirement link. Show the source revision, freshness, match rationale, and omissions. | **Test:** A task spanning two modules returns the reviewer-labelled relevant records and source locations within the requested budget. An empty, truncated, or stale result is explicit. |
| FR-05 | Must / 5 | Supply evidence-linked direct and indirect impact candidates for modules, rules, APIs, schema, integrations, and regression areas. | **Test:** A known schema-to-API-to-test relationship yields a cited candidate chain. Unsupported or unresolved relationships are flagged and zero candidates is not reported as zero impact. |
| FR-06 | Must / 6 | At the existing review checkpoint for approved changes, detect changes in eligible source since the last reviewed revision and propose focused knowledge changes. Reconcile recovered evidence and duplicate proposals without changing accepted knowledge. Offer citation-only refreshes for unchanged claims as proposals. Only the product owner or their delegate may accept proposals, individually or in a batch. | **Test:** Change a linked API and delete a linked test. The next checkpoint flags affected records and shows a reviewable diff. Rejection leaves reviewed knowledge unchanged and stale evidence labelled; acceptance records reviewer and revision. Repeated refreshes keep at most one pending proposal per record. When evidence again matches the accepted record, refresh clears the cache invalidation and supersedes obsolete proposals without changing accepted records. Citation-only refreshes show updated fingerprint and line; a single owner/delegate batch confirmation applies included items after rechecking record and evidence hashes, leaves excluded items pending, and refuses changed items with a report. |
| FR-07 | Must / 7 | Validate missing, stale, conflicting and unsupported evidence and report freshness separately from confidence, verification and human review. | **Test:** Delete one citation, alter another, and introduce conflicting claims. The report distinguishes all three, and retrieval does not present them as current verified knowledge. |
| FR-08 | Must / 8 | Offer one reusable retrieval interface for relevant SDLC workflows. Fall back to existing repository investigation when disabled, unavailable, or insufficient. | **Demonstration:** Two separate SDLC sessions use the same interface against the same revision. An opted-out legacy project follows its unchanged workflow and creates no knowledge artifacts. |
| FR-09 | Must / 9 | Update incrementally across additions, modifications, renames, deletions, revision changes, and indexing configuration changes. | **Test:** Instrument a delta refresh: unchanged evidence is not re-extracted, removed results disappear, linked records are invalidated, and retrieval matches a clean rebuild for the same revision and configuration. No cross-worktree cache contamination. |

## 4. Proposed non-functional requirements

| Key | Priority | Requirement | Acceptance criterion and verification |
|---|---|---|---|
| NFR-01 | Must | Keep processing local by default. Index only eligible repository content and prevent excluded data from entering the index, proposed records, logs, or returned context. Treat source and documentation as untrusted data. | **Test:** Fixtures include ignored and tracked secret-bearing files, an outside-root link, and embedded instructions. Excluded fixture values never appear in outputs or persisted data, no out-of-root source is read, and inputs cause no product execution, uploads, or approval changes. |
| NFR-02 | Must | Preserve tracker authority and existing approval semantics. | **Test:** Discovery, retrieval, refresh, validation and knowledge review neither mutate approved artifacts nor grant approvals; a reconstructed requirement can enter the baseline only through the existing human-reviewed pathway. |
| NFR-03 | Must | Be portable and model-independent; report optional dependency or parser coverage gaps. | **Demonstration:** The Windows and Linux pilot matrix on Python 3.10+ processes the same sample with equivalent evidence and stable IDs, with no external model or account needed for core retrieval. |
| NFR-04 | Must for follow-up; deferred from initial release acceptance | Bound context and measure usefulness against the existing workflow. | **Analysis (T-211):** Use a fixed corpus of 10 reviewer-labelled change/fix tasks, measuring context input and mean retrieval recall with the same model and comparable task inputs. Require median context tokens at least 30% below baseline, mean recall@10 at least 80%, and no missing items labelled critical anywhere in the corpus. If exact tokens are unavailable, label estimates and do not claim measured token savings. |
| NFR-05 | Should | Degrade safely after cache corruption, interruption, or a revision mismatch. | **Test:** Inject corruption and an interrupted refresh. Reviewed records remain intact, retrieval flags the failure rather than serving mismatched results as current, and a rebuild restores equivalent results. |
| NFR-06 | Should | Quantify incremental maintenance cost and responsiveness on the agreed pilot repository and hardware. | **Analysis:** Proposed targets: median warm retrieval at most 2 seconds and median refresh for a 1% in-scope file delta at most 25% of a full rebuild. Compare five runs per scenario on the same machine and report setup, full indexing and refresh costs separately. |

NFR-05 and NFR-06 are recorded as future candidates only; they are not acceptance criteria for
REQ-071 and are not proposed for this G1 baseline.

## 5. Data and integration requirements

- **Knowledge record:** stable ID, category, claim, relationships and optional requirement or ADR
  links; evidence paths and optional symbol or location, revision or fingerprint, and evidence
  type; independent certainty, freshness, and review states; reviewer and date when applicable.
- **Context response:** requested scope and budget, ranked records and rationale, provenance,
  relevant source/test pointers, warnings, and truncation/coverage indicators. Do not copy entire
  repositories into knowledge records or default context responses.
- **Update proposal:** affected record IDs, evidence differences and source revisions, proposed
  edits/invalidations, and review outcome. Processing stays local. Version reviewed records and
  citations, not raw code or derived index data. Keep the index rebuildable and isolated from
  approved lifecycle artifacts. Define cache retention and treatment of dirty worktrees at design.
- **Integration boundary:** start with the shared SDLC workflows and a model-independent local
  interface. Do not add a gate or change the responsibilities of the requirement tracker.
  Detection may be automated; publishing proposed updates is a distinct action.

## 6. Technical options for later design

| Option | Value | Limit / decision criterion |
|---|---|---|
| Versioned structured records with local lexical and relationship lookup | Auditable, Git-friendly, low operational cost; strong exact ID/symbol matching. | Recommended baseline for evaluation. Compare with plain repository search; vocabulary mismatch may require curated terms. Avoid separately maintained copies of the same claim. |
| Rebuildable SQLite/FTS5 index | Ranked full-text search and structured filters without a server; see [FTS5](https://www.sqlite.org/fts5.html). | Candidate if plain lookup misses quality or latency targets. Confirm FTS5 support on the required runtime matrix and specify a fallback. |
| Git inventory/deltas plus evidence fingerprints | Distinguishes revisions and supports selective refresh; see [Git file inventory](https://git-scm.com/docs/git-ls-files). | Revision identity alone does not model working-tree changes, file eligibility or semantic impact. Compare refresh against clean rebuilds, including policy/version invalidation. |
| Language-specific parsing on top of portable discovery | Better symbol, dependency and rule evidence for supported stacks. | Prefer declared coverage and an unsupported-language fallback over claims of complete call-graph coverage. |
| Local embeddings or a separate graph/vector store | May help synonym-heavy queries or complex traversals. | Not a first-release dependency. Consider only after a measured gap; assess operational overhead, repeatability, privacy and model coupling separately. |

Dependencies: eligible Git source, a representative pilot repository and labelled tasks,
owner/SME availability, and existing controlled verification. Key risks are stale or misleading
facts, leakage of sensitive material, missed indirect impact, branch mismatch, and recurring
review cost. The acceptance criteria target these risks; no performance results have been
measured, and latency/refresh targets remain provisional. The CR proposes T2 walkthrough
evidence; revisit if approval semantics or gates change.

## 7. Review and traceability

FR-01 through FR-09 trace to the nine requested scope items. The non-functional requirements
trace to the requested portability, version control, efficiency, and governance outcomes.
See the [APICM questions](open-questions.md#apicm-cr-028-discussion) and their linked tracker
records for the stakeholder answers incorporated in this draft. All seven requirements
questions from CR-028 are answered. The revised REQ-071 has 12 initial-release Must criteria;
budgeted retrieval remains required under FR-04. The NFR-04 follow-up milestone and initial
release version are tracked in the [open questions](open-questions.md#apicm-cr-028-discussion).
Review the working SRS and revised requirement before seeking human G1 approval. Architecture
selection, delivery planning, and development are out of this review.

## 8. CR-033 proposed REQ-071 additions

These owner-endorsed additions are recorded in the working REQ-071 revision for G1 review.
They do not change the existing FR-01 through FR-09 or NFR-01 through NFR-03 wording.

**FR-07 freshness and coverage reporting**

One command reports accepted records as current or invalid with a reason for each, pending
proposals by kind, and active requirements without accepted knowledge. The report is
informational and exits zero when it completes. Hosted CI can run the same report as an
advisory job that never fails the build.

**FR-06 authoring and repair**

At the review checkpoint, refresh lists changed or added eligible source and test paths, and
changed requirements, that no accepted record cites. The owner or delegate can create a draft
new-record proposal, or a repair proposal for an invalidated record with a corrected claim and
citations. Drafts are validated and published only through owner or delegate acceptance.
Pending proposals can be listed by status with a summary, and can be deferred with a named
owner and rationale.

**FR-06 precise invalidation**

Citations can be anchored to a named symbol or section, and only a change to the anchored
content invalidates the record. Unanchored citations keep the whole-file behaviour.
Invalidation proposals name the changed anchor or line range and whether the anchor still
exists. They contain no source text.

**FR-08 lifecycle visibility**

When APICM is enabled, moving a code task to review runs a refresh or reminds the user to run
one, and reports the resulting freshness and pending-proposal summary. `status` and G4
release-readiness evidence show the same summary. These signals are informational only: they
never refuse or block a task transition, gate request, or deployment, and proposal decisions
remain human-only.
