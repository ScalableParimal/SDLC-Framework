# Client handover index - Agentic SDLC Framework

Release/revision: v1.15.0. Published release:
[v1.15.0](https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.15.0) (D-017) |
Document owner: [Input needed] | Reviewed: Draft reviewed for readiness preparation; handover not accepted

> **Draft for owner review.** This index lists what would be handed over. It doesn't record
> acceptance. CR-023 is included in published v1.15.0 and D-017 is recorded as succeeded. The
> published release body still says it is a candidate and not published; any correction requires
> a separate owner decision. Handover acceptance remains pending.

## Delivered assets and documentation

| Asset | Location and revision | Relevant requirements | Receiving owner | Review status |
|---|---|---|---|---|
| Source code (tracker, installer, handover, UX, security and APICM tools) | [sdlc/tools/](../../sdlc/tools/) | REQ-001–REQ-071 | [Input needed] | Code reviewed per task; CR-023 release review pending |
| Workflows, lifecycle rules, templates | [sdlc/](../../sdlc/), [AGENTS.md](../../AGENTS.md), [.github/](../../.github/) | REQ-011–REQ-013, REQ-069–REQ-070 | [Input needed] | Reviewed per CR |
| Build artifacts | None. The framework is distributed as source; releases are GitHub tags and notes. | – | – | – |
| Framework reference (README) | [README.md](../../README.md) | REQ-011–REQ-013 | [Input needed] | Maintained per change |
| User guide | [docs/business/user-guide.md](user-guide.md) | REQ-069 | [Input needed] | **Draft reviewed for readiness; not accepted for handover** |
| Developer guide | [docs/technical/developer-guide.md](../technical/developer-guide.md) | REQ-069–REQ-070 | [Input needed] | **Draft reviewed for readiness; not accepted for handover** |
| Operations guide and infrastructure definitions | [docs/operations/operations-guide.md](../operations/operations-guide.md). No infrastructure-as-code exists; CI is defined in [.github/workflows/](../../.github/workflows/) | REQ-069–REQ-070 | [Input needed] | **Draft reviewed for readiness; not accepted for handover** |
| Requirements and approved baselines | [docs/requirements/srs.md](../requirements/srs.md), [baselines/](../requirements/baselines/) (latest BL-029) | REQ-001–REQ-076 | [Input needed] | G1 approved (BL-029); CR-034 and CR-035 are not part of published v1.15.0 |
| Architecture and decisions | [docs/design/architecture.md](../design/architecture.md), [docs/adr/](../adr/) (ADR-001–ADR-026) | All | [Input needed] | G2 and G3 are approved for unreleased CR-034; these approvals are not part of published v1.15.0 |
| Delivery plan and traceability | [docs/plan/delivery-plan.md](../plan/delivery-plan.md), [docs/pm/traceability.md](../pm/traceability.md) | All | [Input needed] | G3 approved |
| Published release notes and verification evidence | [CHANGELOG.md](../../CHANGELOG.md), [v1.15.0 release notes](../release/release-notes-1.15.0.md), [CR-023 test report](../test/test-report-1.15.0.md) | REQ-070 | [Input needed] | G4 approved; D-017 succeeded; public notes require owner review because they retain candidate wording |
| Tracker state and audit history | `.sdlc/` (committed) | All | [Input needed] | `validate` exit 0, with legacy warnings for D-001/D-002; D-015 superseded by D-016 |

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
| Published v1.15.0 release body has stale candidate wording | The body says the release is not published, although it is public | Owner | Decide whether to pursue a corrected release through change control |
| Documentation tracking is enabled in this repository | `docs status` reports no missing outcomes; this does not verify guide accuracy | Maintainers | Keep outcomes current as work changes |
| Guides contain `[Input needed]` items | They aren't ready for client use until completed | Document owner | Supply the facts and review |
| No licence file | Reuse rights are unclear | Owner | Add or confirm the licence |
| Approval enforcement limits | A deliberately malicious actor who forges history isn't detected | Client | Protect `main` and require PR reviews |
| Issues sync is one-way; no Azure Boards or Jira | Board edits don't flow back | Client | Use the tracker as the source of truth |
| Node.js 20 deprecation notices in CI | Future workflow breakage | Maintainers | Update the action versions |

Acceptance review: [Input needed — name the reviewer and date]. Confirmed acceptance is recorded
separately from this proposed handover and is not yet recorded.
