# Open questions & assumptions — Agentic SDLC Framework

| ID | Question | Why it matters | Recommended default | Status | Answer / decision | Date |
|---|---|---|---|---|---|---|
| Q-001 | Which scanner tools and advisory sources are acceptable, including licensing and hosted services? | Affects privacy, cost, supported ecosystems, and CI setup | Portable, pluggable CLI tools; record version and coverage limits | In design | User selected portable open-source strategy and pluggable per-stack SAST; proposed defaults are in ADR-001 | 2026-12-03 |
| Q-002 | How should configured enforcement and human risk decisions be represented and audited? | Findings must not block by default, but teams may opt into stronger policies | Store an explicit decision with finding IDs, owner, rationale, mitigation, approver, timestamp, and expiry | In design | User selected advisory-by-default, optional enforcement, and a human continuation path; proposed terminal CLI record is in ADR-002 | 2026-12-03 |
| Q-003 | What artifact access and retention period apply to SARIF, reports, and SBOMs? | Security findings can reveal sensitive implementation details | Restrict artifacts to repository collaborators and use the repository's configured retention policy | Answered | Private to repository collaborators; follow configured repository/organization artifact retention | 2026-12-03 |
| Q-004 | How should ASVS Level 2 controls be marked when no automated check can verify them? | Prevents false claims of complete coverage | Mark as not tested and identify evidence or manual review needed; never infer pass from missing findings | Proposed | Architecture proposes verified, failed, not tested, or not applicable with rationale; review in G2 | 2026-12-03 |
| Q-005 | Should SCA prioritize exploitable/runtime-reachable vulnerabilities or all known vulnerable dependencies? | Changes the balance between actionable risk and broad dependency hygiene | Report all; use reachability as context, not as the only severity signal | Proposed | Report all findings; only optional enforcement policy applies thresholds, with human risk acceptance | 2026-12-03 |

## Assumptions

| ID | Assumption | Source | Risk if wrong |
|---|---|---|---|
| A-001 | Initial profiles cover Python, JavaScript/TypeScript (including React and jQuery), and .NET | User decision in intake | Other stacks will need follow-up profiles |
| A-002 | Security baseline is OWASP ASVS v5 Level 2, with WSTG testing references and NIST SSDF process mapping | User decision in intake | Level 2 may exceed the team's initial implementation capacity |
| A-003 | DAST is opt-in and limited to explicitly authorized non-production targets | User decision in intake | Production testing requires a separate approval and plan |
| A-004 | Security testing is opt-in and advisory by default; a project may explicitly enable enforcement, with a human risk-decision path to continue | User decision in CR-001 | Poor exception handling could either block delivery or hide risk |
| A-005 | Outputs include SARIF, Markdown, and CycloneDX SBOM where inventory is available | User decision in intake | Some projects may need additional report formats |
