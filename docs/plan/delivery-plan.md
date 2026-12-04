# Delivery plan — Agentic SDLC Framework security capability

Status: Approved (G3, CR-004, 2026-12-04) · Schedule: approval-based; no fixed ship date

## Milestones

| Milestone | Scope (REQ IDs) | Target date | Exit criteria |
|---|---|---|---|
| M0 — Framework foundation | Existing framework | Complete before this change | Python tracker, tests, governance workflow and Copilot workflows already exist; verify them again before implementation |
| M1 — Opt-in scan skeleton | REQ-001, REQ-002, REQ-003, REQ-010 | After G3, Iteration 1 | Disabled-by-default profile validated; CLI can run a local fixture profile; no scanner runs when disabled |
| M2 — Scanner adapters and report | REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-008, REQ-009 | After M1, Iteration 2 | Scanner results normalized; SARIF/Markdown and CycloneDX artifacts validated; secrets redacted; unsupported coverage visible |
| M3 — Human decisions and CI integration | REQ-001, REQ-004, REQ-008, REQ-010 | After M2, Iterations 3–5 | Advisory mode is non-blocking; optional enforcement has auditable human override; DAST is opt-in and authorized; private artifacts work |
| M4 — Release readiness | All active REQs and NFRs | After M3 | Focused tests and schema checks pass; security report and traceability are reviewed; no unsupported assurance claims; G4 requested |
| M5 — Framework guide currency ([CR-003](../requirements/changes/CR-003-framework-docs-currency.md)) | REQ-011, REQ-012, REQ-013 | After G1 and G3 re-approval, Iteration 6 | README lists every command and security scanning; drift check runs in CI; implement and review workflows require docs updates; test and review re-run for R1.0 |
| M6 — Tracker milestone model ([CR-004](../requirements/changes/CR-004-github-project-management-sync.md)) | REQ-014 | After G3, Iteration 7 | Milestones can be added/listed; tasks can be assigned; unknown milestone IDs fail validation; status counts are available |
| M7 — GitHub issue hierarchy and classification ([CR-004](../requirements/changes/CR-004-github-project-management-sync.md)) | REQ-015, REQ-016 | After M6, Iterations 7–8 | Epic/Feature/Task issues are idempotently reconciled; sub-issues and status roll-up work; type/priority labels and GitHub milestones are synced |
| M8 — GitHub Project v2 integration ([CR-004](../requirements/changes/CR-004-github-project-management-sync.md)) | REQ-017, REQ-018 | After M7 foundation, Iterations 8–9 | Configured Project receives all issues and fields; missing scope and incompatible fields fail explicitly; simulated-gh tests prove dry-run purity and migration safety |
| M9 — Documentation and release readiness ([CR-004](../requirements/changes/CR-004-github-project-management-sync.md)) | REQ-018 and all CR-004 requirements | After M8, Iterations 9–10 | README, changelog and workflows explain the PM view; full tests, traceability and review evidence are refreshed; G4 requested |

## Iterations

Estimates are provisional, in person-days, and will be re-estimated as work is learned.
One iteration is one week; dates are intentionally not invented.

| Iteration | Provisional effort | Tasks | Exit criteria |
|---|---:|---|---|
| 1 — Profile and scan skeleton | 4 days | T-015, T-016, T-017 | Opt-in config and runner work; supported stack detection; initial SAST adapter and explicit .NET coverage status |
| 2 — Scan and report | 5 days | T-018, T-019, T-020 | SCA/IaC/container, secret scanning, normalized reports, SBOM, redaction, and ASVS evidence statuses |
| 3 — Safe DAST and decisions | 5 days | T-021, T-022, T-025 | DAST authorization boundary, optional enforcement, expiring human risk records, and policy tests |
| 4 — CI, docs, and report validation | 5 days | T-023, T-024, T-026 | Optional private CI artifacts, user docs, scanner/report integration fixtures, schema validation, and redaction tests |
| 5 — Safety and end-to-end validation | 2 days | T-027, T-028 | DAST boundary and CI behavior tests, end-to-end fixture run, and release review evidence |
| 6 — Framework guide currency | 0.5 day | T-029, T-030, T-031 | README complete; drift test passes locally and in CI; workflow rule added |
| 7 — Tracker milestone model and issue identity | 4 days | T-032, T-033 | Tracker milestone CRUD/assignment/validation and stable Epic, Feature and task issue identities |
| 8 — Hierarchy, labels and Project configuration | 5 days | T-034, T-035, T-036 | Sub-issues and roll-up; standard labels and GitHub milestones; optional saved Project target and scope checks |
| 9 — Project sync, tests and user docs | 5 days | T-037, T-038, T-039 | Project items and fields reconcile; simulated-gh tests cover migration and dry run; user-facing docs updated |
| 10 — CR-004 full verification | 2 days | T-040 | Full suite passes; CR-004 test report, traceability and review evidence refreshed; G4 requested |

## Team and roles

- Product owner and final approver: user.
- Implementation, test drafting, documentation and evidence collection: AI assistant, after G3
  approval and one task at a time.
- Security reviewer: product owner or a qualified reviewer for ASVS Level 2 controls and
  accepted risks. Automated scans do not replace this role.
- Cadence: one-week iterations; no committed deadline.

## Definition of done

- The code and tests are reviewed; requirements have test evidence.
- The relevant tests, build, lint, and schema validators are run and their commands/results
  recorded.
- Documentation and scanner coverage limitations are updated.
- A task that adds or changes a user-facing framework feature updates `README.md` and
  `CHANGELOG.md`, or records why no update is needed (REQ-013).
- When security is enabled, findings and incomplete checks are reported and reviewed.
  Findings do not block completion in advisory mode; enforcement and human risk decisions
  follow the approved policy.
- GitHub Issues and Projects are a project-management view, not an alternate source of truth.
  The tracker keeps enforcing completion evidence; dry-run output is reviewed before any real
  GitHub write.
- Accepted risks have an owner, rationale, mitigation, approver, and expiry.
- A task has concrete verification evidence. No claim of ASVS certification or "secure because
  the scan is clean" is made.

## Backlog

| Task | Type | Requirement links | Estimate | Dependencies |
|---|---|---|---:|---|
| T-015 Security profile schema and opt-in validation | feature | REQ-001, REQ-010 | 1d | — |
| T-016 Scanner adapter interface and stack detection | feature | REQ-002, REQ-003 | 1d | T-015 |
| T-017 SAST profiles and .NET coverage handling | feature | REQ-002, REQ-003, REQ-006 | 2d | T-016 |
| T-018 Trivy SCA, IaC, container and CycloneDX integration | feature | REQ-002, REQ-005, REQ-006 | 2d | T-016 |
| T-019 Gitleaks secret scanning and redaction | feature | REQ-002, REQ-008 | 1d | T-016 |
| T-020 Normalized findings, SARIF, Markdown and ASVS coverage | feature | REQ-004, REQ-005, REQ-006, REQ-009 | 2d | T-017, T-018, T-019 |
| T-021 Safe OWASP ZAP DAST modes | feature | REQ-004 | 2d | T-015, T-016, T-020 |
| T-022 Optional enforcement and human risk-decision CLI | feature | REQ-010 | 2d | T-015, T-020 |
| T-023 Optional CI workflow and private artifact handling | feature | REQ-001, REQ-004, REQ-005, REQ-008, REQ-010 | 2d | T-020, T-022 |
| T-024 Copilot security workflow and project documentation | doc | REQ-001, REQ-006, REQ-009 | 1d | T-023 |
| T-025 Profile, advisory policy and risk-decision tests | test | REQ-001, REQ-010 | 1d | T-015, T-022 |
| T-026 Scanner fixtures, format schemas and redaction tests | test | REQ-002, REQ-005, REQ-006, REQ-008, REQ-009 | 2d | T-017, T-018, T-019, T-020 |
| T-027 DAST boundary and CI behavior tests | test | REQ-004, REQ-010 | 1d | T-021, T-023 |
| T-028 End-to-end fixture run and release evidence | test | REQ-001, REQ-009, REQ-010 | 1d | T-024, T-025, T-026, T-027 |
| T-029 Update README with /sdlc-security, security scanning section and changelog link | doc | REQ-011 | 1h | — |
| T-030 Add README/prompt drift check to the framework test suite | test | REQ-012 | 1h | T-029 |
| T-031 Add README and changelog update rule to implement and review workflows | change | REQ-013 | 1h | — |
| T-032 Add tracker milestone records, task assignment, validation and status counts | change | REQ-014 | 2d | — |
| T-033 Reconcile Epic, Feature and task issues using stable markers | change | REQ-015 | 2d | T-032 |
| T-034 Link GitHub sub-issues and roll up parent status | change | REQ-015 | 2d | T-033 |
| T-035 Apply type and priority labels and mirror GitHub milestones | change | REQ-016, REQ-018 | 2d | T-033 |
| T-036 Configure Project v2 target and validate authorization scope | change | REQ-017 | 1d | T-033 |
| T-037 Sync issue items and fields to GitHub Project v2 | change | REQ-017 | 2d | T-035, T-036 |
| T-038 Test migration, hierarchy, Project sync, failures and dry-run purity | test | REQ-015, REQ-016, REQ-017, REQ-018 | 2d | T-034, T-035, T-037 |
| T-039 Document GitHub PM view in README, changelog and workflows | doc | REQ-018 | 1d | T-037 |
| T-040 Run full verification and refresh CR-004 test and review evidence | test | REQ-018 | 2d | T-038, T-039 |

## Risk register

| ID | Risk | Likelihood | Impact | Owner | Mitigation |
|---|---|---|---|---|---|
| R-001 | Semgrep CE's modern .NET coverage is inadequate | High | High | Product owner + implementer | Keep SAST pluggable; select and validate a .NET-capable provider or clearly report the limitation; do not imply ASVS coverage |
| R-002 | ASVS Level 2 controls cannot all be automatically tested | High | High | Security reviewer | Provide evidence-based manual coverage statuses; mark unsupported controls not tested; require human review |
| R-003 | Scanner noise or unstable advisory databases overwhelm teams | Medium | High | Implementer | Pin tool versions, record advisory DB versions, retain raw severity/context, test fixtures and provide human triage |
| R-004 | Findings or scanner output leak secrets or sensitive source details | Medium | High | Implementer | Redact before output, keep artifacts private, test with seeded secrets, avoid committing generated reports |
| R-005 | An opt-in security step accidentally becomes mandatory or active DAST hits an unsafe target | Low | Critical | Product owner | Default profile disabled/advisory; separate workflow; require target allowlisting and typed approval for active DAST; add negative safety tests |
| R-006 | GitHub Projects API fields or option IDs differ from the expected schema | Medium | High | Implementer | Discover fields/options at runtime; fail explicitly on incompatible fields; cover existing and missing-field cases with simulated-gh tests |
| R-007 | Repeated sync or legacy flat issues create duplicates or incorrect parent links | Medium | High | Implementer | Use stable markers and stored issue numbers; reconcile before create; enforce one-parent mapping; test migration and idempotent second runs |
| R-008 | Missing `project` scope or an incorrect board target causes partial or unintended writes | Medium | High | Product owner + implementer | Read-only discovery/dry run; explicit project target or saved default; scope preflight; show planned writes and require user confirmation before live sync |

## Dependencies and assumptions

- G1, G2, and G3 were approved after CR-002. Implementation proceeds one task at a time with
  verification evidence recorded in the tracker.
- Framework repo already has a Python test harness, governance CI and project scaffold. Reuse
  them; do not duplicate them. This is a framework/tooling project, not a deployed product
  service, so the walking skeleton is a local fixture scan rather than a cloud deployment.
- The security workflow is optional and disabled by default; existing CI remains independent.
- Selected portable tools and formats are in the proposed design ADRs; versions and terms are
  validated and pinned during implementation.
- DAST is restricted to explicitly authorized non-production targets. No external target is
  scanned as part of this plan.
- CR-004 tests use a simulated `gh`; any live GitHub write is a separate operation requiring a
  dry-run review and explicit user approval. The optional `project` scope is granted by the user
  only when Project v2 synchronization is ready to test.
