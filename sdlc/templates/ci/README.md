# CI pipeline templates

These are starting points for the project's own build and test pipeline. During `/sdlc-plan`, the
first task ("Scaffold + CI") copies one of them to `.github/workflows/ci.yml` and adapts it to the
stack chosen in the design ADRs.

| Template | Stack | Runs |
|---|---|---|
| [python.yml](python.yml) | Python (pip or pyproject) | ruff lint, pytest with coverage |
| [node.yml](node.yml) | Node.js / TypeScript (npm) | `npm ci`, lint, build, test |
| [dotnet.yml](dotnet.yml) | .NET | restore, build, test with coverage |
| [java-maven.yml](java-maven.yml) | Java (Maven) | `mvn verify` |

All templates:
- run on pushes to `main` and on pull requests
- use read-only permissions
- upload test results so they can be quoted as evidence in the test report

The framework's own [sdlc-governance.yml](../../../.github/workflows/sdlc-governance.yml) runs
alongside them and validates the SDLC state. Keep both workflows.

For deployment pipelines, generate a workflow during `/sdlc-deploy` from the approved deployment
plan. Protect production with a GitHub **environment** that has required reviewers, so the
deployment approval in the tracker is matched by an approval in GitHub.
