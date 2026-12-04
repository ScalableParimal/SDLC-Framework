# Agentic SDLC Framework

A repository-native toolkit that guides you, together with an AI assistant, from a
**requirements document in an empty repo** through the full software development lifecycle:

**requirements → design → planning → development → testing → review → deployment → operations**

It also covers changes, fixes, project management and business documents. The AI does the
analysis, drafting, coding and verification. You answer questions and approve every gate.

- **Copilot first.** The toolkit provides `/sdlc-*` prompt files, an **SDLC** agent, and repository
  instructions for GitHub Copilot in VS Code.
- **Portable core.** Plain-Markdown rules and workflows live in [AGENTS.md](AGENTS.md) and
  [sdlc/](sdlc/), so any AI tool that can read files can follow them.
- **Enforced human gates.** A zero-dependency Python tracker ([sdlc/tools/sdlc.py](sdlc/tools/sdlc.py))
  stores phase, requirements, tasks, approvals and deployments in `.sdlc/`. Approvals need a human
  in an interactive terminal.

## Quick start

Prerequisites: VS Code with GitHub Copilot Chat (agent mode), Python 3.10+, and git. Optional:
the GitHub CLI (`gh`) for Issues sync.

1. Install the framework into your new (or existing) repo with your requirement document:

   ```
   python sdlc/tools/install.py C:\path\to\my-app --requirements C:\docs\requirements.md --name "My App" --git-init
   ```

   Only framework files are copied. Running it again is safe: files you changed are skipped
   unless you pass `--force`, which upgrades them. Use `--dry-run` to preview. Your `docs/`,
   `.sdlc/` and requirement documents are never touched.
2. (Without the installer: copy the framework files and put your document in [requirements/](requirements/).)
3. Open the repo in VS Code. In Copilot Chat, run **`/sdlc-start`**, or pick the **SDLC** agent and say "start".
4. Answer the clarifying questions. The AI writes the SRS and registers requirements.
5. When asked, review the artifacts and approve the gate **in your own terminal**:

   ```
   python sdlc/tools/sdlc.py gate approve G1 --by "Your Name"
   ```

6. Repeat for design (G2), plan (G3), development and testing, review (G4), and deployment.

Run `python sdlc/tools/sdlc.py status` at any time to see where you are and what comes next.

## Workflows (Copilot slash commands)

<!-- sdlc-framework:command-table (sdlc/tools/test_docs.py checks every .github/prompts file has a row) -->
| Command | Use it to |
|---|---|
| `/sdlc-start` | Resume, see status, or choose what to do |
| `/sdlc-intake` | Analyse requirements, clarify them, and baseline them (G1) |
| `/sdlc-design` | Design the architecture and record ADRs (G2) |
| `/sdlc-plan` | Create the task backlog, milestones, risks and traceability (G3) |
| `/sdlc-implement` | Develop the next task with tests and evidence |
| `/sdlc-test` | Write the test plan, close gaps, run tests and write the report |
| `/sdlc-review` | Review code or design, or assess release readiness (G4) |
| `/sdlc-deploy` | Plan a deployment, get it approved, run it and record the outcome |
| `/sdlc-change` | Handle a change request with impact analysis and re-baselining |
| `/sdlc-fix` | Report, reproduce, fix and regression-test a defect |
| `/sdlc-status` | Write status reports, update the backlog, review risks |
| `/sdlc-docs` | Create a BRD, business case, user guide or stakeholder update |
| `/sdlc-security` | Review the security profile and, only if you opt in, run security scans |

Phases, gates and artifacts are described in [sdlc/core/lifecycle.md](sdlc/core/lifecycle.md).
What changed in each version is recorded in [CHANGELOG.md](CHANGELOG.md).

## Optional security scanning

Security scanning is **off by default** and **advisory** when enabled. It covers static
analysis (Semgrep), dependency and container scanning with an SBOM (Trivy), secret detection
(Gitleaks), and passive DAST (ZAP baseline) against an explicitly authorized non-production
target only. Results are normalized SARIF and Markdown reports with CycloneDX SBOMs.

1. Enable it in [security/security-profile.yml](security/security-profile.yml) (`security.enabled: true`).
2. Validate the profile: `python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml --preflight`
3. Run `/sdlc-security`, or scan explicitly with `--opt-in` locally or through the manually
   dispatched [Optional security scan](.github/workflows/security-scan.yml) workflow.

Enforcement mode, risk acceptance and DAST rules are in [security/README.md](security/README.md)
and [ADR-002](docs/adr/ADR-002-opt-in-advisory-security-policy.md). A clean scan is limited
evidence, not a security certification.

## Tracker CLI

```
python sdlc/tools/sdlc.py init --name "My Project"          # once (the AI does this in /sdlc-start)
python sdlc/tools/sdlc.py status                            # phase, gates, counts, next step
python sdlc/tools/sdlc.py req add|update|list ...           # requirements register
python sdlc/tools/sdlc.py task add|update|list ...          # backlog; "done" requires --evidence
python sdlc/tools/sdlc.py gate request|check G1..G4         # AI prepares, humans decide
python sdlc/tools/sdlc.py gate approve|reject G1 --by NAME  # HUMAN ONLY (interactive)
python sdlc/tools/sdlc.py deploy request|approve|check|record|list
python sdlc/tools/sdlc.py trace --out docs/pm/traceability.md
python sdlc/tools/sdlc.py validate                          # also checks approvals against history.jsonl
python sdlc/tools/sdlc.py issues sync [--dry-run] [--repo OWNER/REPO]   # mirror tasks to GitHub Issues
```

Commit `.sdlc/` with your code. `history.jsonl` is the audit trail of every decision.

## CI and GitHub integration

- **Governance workflow.** [.github/workflows/sdlc-governance.yml](.github/workflows/sdlc-governance.yml)
  runs on every push and pull request. It runs the tracker self-tests and `sdlc validate`, and adds
  status and traceability to the run summary. `validate` fails if:
  - a gate or deployment was approved by editing `.sdlc/*.json` instead of a recorded human decision
  - a task is marked done without evidence
  - a must-have requirement has no task
- **Security workflow.** [.github/workflows/security-scan.yml](.github/workflows/security-scan.yml)
  runs only on manual dispatch, and only when the profile is enabled. See
  [Optional security scanning](#optional-security-scanning).
- **Project CI templates.** [sdlc/templates/ci/](sdlc/templates/ci/README.md) has Python, Node, .NET and
  Java/Maven pipelines. The planning workflow uses one of them for the first "Scaffold + CI" task.
- **GitHub Issues.** `issues sync` creates one issue per open task, labelled `sdlc` and `sdlc:<type>`.
  Each issue lists its requirements, acceptance criteria as checkboxes, dependencies and evidence.
  The sync updates issues when tasks change, closes them when tasks are done or cancelled, and reopens
  issues closed on GitHub while the task is still open. The tracker is the source of truth. It uses
  your `gh` login; run `gh auth login` first.

## Layout

```
AGENTS.md                 portable operating rules for any AI assistant
.github/                  Copilot adapters (copilot-instructions.md, prompts/, agents/) + governance and security workflows
security/                 opt-in security profile, schemas and scanner documentation
sdlc/core/                lifecycle, gates, evidence policy
sdlc/workflows/           one interactive workflow per SDLC activity
sdlc/templates/           SRS, ADR, architecture, plan, test, review, deployment, CR, bug, BRD, CI pipelines, ...
sdlc/tools/               tracker CLI (sdlc.py), installer (install.py), security tools + tests
requirements/             your input documents
docs/, .sdlc/             created by `init`: generated artifacts and tracker state
```

## Using other AI tools

Point the tool at `AGENTS.md` (many tools read it automatically) and ask it to "follow
`sdlc/workflows/start.md`". The workflows only rely on reading and writing files and running the
Python tracker.

## Limits of this version

- Approval enforcement relies on an interactive terminal check, the agent rules, and the CI
  history check. Together they catch accidental or hand-edited approvals, but not a deliberately
  malicious actor who forges history too. Protect your main branch and require pull request reviews.
- Issues sync is one-way (tracker → GitHub). It doesn't yet cover Azure Boards or Jira, and it
  doesn't sync milestones or Projects boards.
- Deployment targets are chosen per project during design. The framework provides the approval
  flow and plan templates, not cloud-specific scripts.

## Developing the framework

```
python -m pip install -r security/requirements.txt -r security/test-requirements.txt
python -m unittest discover -s sdlc/tools -v
```

When a change adds or changes a user-facing feature (a command, workflow, CLI option or
behaviour), update this README and [CHANGELOG.md](CHANGELOG.md) in the same change.
`sdlc/tools/test_docs.py` fails if a file in `.github/prompts/` has no row in the command table
above.
