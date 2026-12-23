# Test plan ? <project>

## Verification tier
| CR | Tier | Rationale / trigger | Required evidence | Evidence location / result |
|---|---|---|---|---|

## Scope and objectives
## Test levels
| Level | Tools | Owner | Runs in |
|---|---|---|---|
| Unit | | | CI |
| Integration | | | CI |
| End-to-end / acceptance | | | CI / staging |
| Non-functional (performance, security, accessibility) | | | staging |

## Environments and test data
## Entry / exit criteria
## Requirement ? test mapping
| REQ | Test cases | Level | Automated? |
|---|---|---|---|

## Existing product suites
| Suite and repository path | Mapped REQ IDs | Mapped task IDs | Covered cases / limits | Proposed command and platform |
|---|---|---|---|---|

Unmapped requirements or tasks:

## Verification stages and evidence

Use focused checks for implementation feedback and associate task-specific runs with the active
task. Run the approved release regression on the completed candidate, outside a task batch and
without a task association. Record the named command/configuration, candidate revision, relevant
input binding, and requirement/task mapping. A changed binding makes the release result stale and
requires a rerun. Do not execute discovered product commands.

| Stage | Named command | REQ IDs | Task IDs | Candidate/input binding | Required evidence |
|---|---|---|---|---|---|
| Focused | | | | | |
| Release | | | | | |

## Optional QA planning (omit if unused)

| REQ / criterion ID | Case ID and design coverage | Observable target and method | Build / environment / configuration | Data classification |
|---|---|---|---|---|

Use synthetic or masked data declarations, or mark inputs needed. Do not copy data or credentials.

| CR or bug task | Regression plan ID and tier | Selected suites / cases | Impact candidates, gaps and selection rationale |
|---|---|---|---|

Optional UAT script or exploratory charter and planned time box:

Skipped steps and follow-up (skipped is not passed):
