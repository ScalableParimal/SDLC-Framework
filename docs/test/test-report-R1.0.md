# Test report - Agentic SDLC Framework security capability (R1.0 candidate)

Date: 2026-12-03

Candidate commit/build base: `8b5b03306b14a8ac2ab0bfadd27c13aec551735f`; candidate changes are uncommitted

Environment: Windows, Python 3.14.7 and Python 3.12.10

## Summary

| Suite | Total | Passed | Failed | Skipped | Command |
|---|---:|---:|---:|---:|---|
| SDLC tools unittest suite (Python 3.14.7) | 95 | 95 | 0 | 0 | `python -m unittest discover -s sdlc/tools -v` |
| SDLC tools unittest suite (Python 3.12.10) | 95 | 95 | 0 | 0 | `py -3.12 -m unittest discover -s sdlc/tools -v` |
| Initial Python 3.12.10 attempt before installing declared test dependencies | 54 | 41 | 13 | 0 | `py -3.12 -m unittest discover -s sdlc/tools -v` |

Additional local verification: `python sdlc/tools/sdlc.py validate` and
`py -3.12 sdlc/tools/sdlc.py validate` returned `OK`; `git diff --check` was clean.
The [GitHub-hosted governance run](https://github.com/ScalableParimal/SDLC-Framework/actions/runs/47167590203)
completed successfully on candidate commit
`54683373d526dd81fe825c623ac9b965b2bb330b`. The Ubuntu job used Python 3.12.16; its 95-test
tracker self-test, state validation, and traceability summary steps all succeeded.

The fixture-backed end-to-end case uses a fake command runner. No scanner binaries or external
DAST targets were invoked. Synthetic scanner data includes a canary value to verify that raw
evidence is not retained in generated reports or summaries.

## Failures and skips (all of them)

The initial Python 3.12.10 attempt errored because `PyYAML` and `jsonschema` were not installed
in that interpreter. The 13 import/setup errors were resolved by installing the declared
dependencies with `py -3.12 -m pip install -r security/requirements.txt -r security/test-requirements.txt`;
the complete 95-test suite then passed. The errors were in
`test_req_010_enforcement_needs_typed_finding_decision`,
`test_req_010_incomplete_ack_is_bound_to_exact_report`,
`test_req_010_risk_decision_expiry_is_bounded`,
`test_req_010_risk_decision_requires_enforcement_profile`,
`test_req_010_validate_detects_edited_security_decision`, and test-module imports for
`test_security_adapters`, `test_security_ci`, `test_security_dast`, `test_security_gitleaks`,
`test_security_profile`, `test_security_sast`, `test_security_schemas`, and `test_security_trivy`.
All shared the missing-dependency cause. No product defect was identified or opened.

## Defects

No defects were identified during this test run; none were opened.

| BUG | Severity | Status |
|---|---|---|
| None | - | No defects identified |

## Requirement coverage (from traceability.md)

All 9 active must requirements are marked covered in
[traceability.md](../pm/traceability.md). The test mappings and levels are documented in
[test-plan.md](test-plan.md).

## Exit criteria - met for the agreed test scope

- All must-requirement acceptance tests passed.
- All 9 active must requirements have test coverage in the traceability matrix.
- No open Critical or High defects are recorded in the SDLC tracker.
- No separate numeric line/branch coverage threshold applies to this initial release; code
  coverage instrumentation was not run.
- Final full-suite runs had 0 failed and 0 skipped; the initial dependency-missing attempt's
  13 import errors are recorded above and were resolved by installing the declared requirements.

This report documents automated and fixture-based evidence only. Live scanner execution,
external-target DAST, performance, and accessibility checks were not run. These results are not
a security certification and do not establish that the application is secure.
