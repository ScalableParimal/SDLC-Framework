# Client handover index - Agentic SDLC Framework

Release/revision: v1.14.0 candidate. Current source commit `314a479` on branch
`cr-021-safe-framework-upgrades`, with local uncommitted drafts. Last published release:
[v1.13.0](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.13.0) (D-014) |
Document owner: [Input needed] | Reviewed: Draft reviewed for readiness preparation; handover not accepted

> **Draft for owner review.** This index lists what would be handed over. It doesn't record
> acceptance. The release containing CR-022 hasn't been reviewed for release readiness (G4) or
> deployed yet. Update the revision column to the released tag after publication.

## Delivered assets and documentation

| Asset | Location and revision | Relevant requirements | Receiving owner | Review status |
|---|---|---|---|---|
| Source code (tracker, installer, handover, UX and security tools) | [sdlc/tools/](../../sdlc/tools/) at `314a479` | REQ-001–REQ-069 | [Input needed] | Code reviewed per task; release review pending |
| Workflows, lifecycle rules, templates | [sdlc/](../../sdlc/), [AGENTS.md](../../AGENTS.md), [.github/](../../.github/) at `314a479` | REQ-011–REQ-013, REQ-069 | [Input needed] | Reviewed per CR |
| Build artifacts | None. The framework is distributed as source; releases are GitHub tags and notes. | – | – | – |
| Framework reference (README) | [README.md](../../README.md) | REQ-011–REQ-013 | [Input needed] | Maintained per change |
| User guide | [docs/business/user-guide.md](user-guide.md) | REQ-069 | [Input needed] | **Draft, awaiting review** |
| Developer guide | [docs/technical/developer-guide.md](../technical/developer-guide.md) | REQ-069 | [Input needed] | **Draft, awaiting review** |
| Operations guide and infrastructure definitions | [docs/operations/operations-guide.md](../operations/operations-guide.md). No infrastructure-as-code exists; CI is defined in [.github/workflows/](../../.github/workflows/) | REQ-069 | [Input needed] | **Draft, awaiting review** |
| Requirements and approved baselines | [docs/requirements/srs.md](../requirements/srs.md), [baselines/](../requirements/baselines/) (latest BL-015) | REQ-001–REQ-069 | [Input needed] | G1 approved (BL-015) |
| Architecture and decisions | [docs/design/architecture.md](../design/architecture.md), [docs/adr/](../adr/) (ADR-001–ADR-018) | All | [Input needed] | G2 approved |
| Delivery plan and traceability | [docs/plan/delivery-plan.md](../plan/delivery-plan.md), [docs/pm/traceability.md](../pm/traceability.md) | All | [Input needed] | G3 approved |
| Candidate release notes and verification evidence | [CHANGELOG.md](../../CHANGELOG.md), [v1.14.0 candidate notes](../release/release-notes-1.14.0.md), [CR-022 test report](../test/test-report-CR-022.md) | REQ-069 | [Input needed] | Candidate notes drafted; exact-candidate CI pending |
| Tracker state and audit history | `.sdlc/` (committed) | All | [Input needed] | `validate` exit 0, with legacy warnings for D-001/D-002 |

## Ownership and access

| Area | Owner after handover | Notes |
|---|---|---|
| Application (framework source) | [Input needed] | Publisher of record: ScalableParimal |
| Infrastructure (GitHub repository, Actions, Releases) | [Input needed] | Transfer or grant repository admin through GitHub settings; don't share credentials |
| Integrations (GitHub Issues, Project `ScalableParimal/5`) | [Input needed] | Sync uses the operator's own `gh` login |
| Licences | [Input needed — no licence file was found in the repository. Confirm the licence terms before handover.] | Third-party: `PyYAML`, `jsonschema`, and optional scanners under their own licences |
| Support | [Input needed] | See the support section of the user guide |

Access transfer and training arrangements: [Input needed]. Support escalation path: [Input needed].

## Limitations and client actions

| Item | Impact | Owner | Next step |
|---|---|---|---|
| CR-022 isn't released yet | The documentation lifecycle is available on the branch only | Owner | Prepare a CR-022 release-readiness review and a fresh G4 |
| Existing G4 (2026-12-14) predates CR-022 | It can't be reused for this release | Owner | Request a fresh G4 |
| Documentation tracking is enabled in this repository | `docs status` reports no missing outcomes; this does not verify guide accuracy | Maintainers | Keep outcomes current as work changes |
| Guides contain `[Input needed]` items | They aren't ready for client use until completed | Document owner | Supply the facts and review |
| No licence file | Reuse rights are unclear | Owner | Add or confirm the licence |
| Approval enforcement limits | A deliberately malicious actor who forges history isn't detected | Client | Protect `main` and require PR reviews |
| Issues sync is one-way; no Azure Boards or Jira | Board edits don't flow back | Client | Use the tracker as the source of truth |
| Node.js 20 deprecation notices in CI | Future workflow breakage | Maintainers | Update the action versions |

Acceptance review: [Input needed — name the reviewer and date]. Confirmed acceptance is recorded
separately from this proposed handover and is not yet recorded.
