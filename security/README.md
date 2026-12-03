# Optional security scanning

Security scanning is opt-in and advisory by default. The profile starts disabled in
[`security-profile.yml`](security-profile.yml); no scanner runs until the profile is enabled and
the runner is invoked with `--opt-in`.

## Configure and run locally

Install the profile parser:

```powershell
python -m pip install -r security/requirements.txt
```

For local runs, have the pinned scanner tools on `PATH`: Semgrep 1.188.0, Trivy 0.76.2, and
Gitleaks 8.30.1. Passive ZAP DAST also requires Docker and uses the
`zaproxy/zap-stable:2.17.1` image. The GitHub workflow installs these pinned versions for you.

First validate the profile without running scanners:

```powershell
python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml --preflight
```

After reviewing the profile and explicitly deciding to scan, run:

```powershell
python sdlc/tools/security_ci.py --root . --profile security/security-profile.yml `
  --output security-output --opt-in
```

The profile must have `security.enabled: true`. Keep `security.mode: advisory` unless the
project has deliberately adopted enforcement. Container image scans run only for image
references supplied explicitly with `--image IMAGE`. Manual ASVS/WSTG evidence can be supplied
with `--coverage PATH`.

## DAST boundaries

DAST is disabled by default. Passive DAST requires `security.dast.enabled: true`, mode
`passive`, and an explicit non-production HTTP(S) target that the user is authorized to test.
The CI workflow runs only this passive ZAP baseline. Active DAST is not run by the CI runner;
an active profile produces an incomplete result because CI cannot obtain the required typed
human authorization. Do not treat an incomplete result as a pass or point scans at production.

## Outputs and CI

The local output directory contains normalized `report.sarif`, `report.md`, and validated
CycloneDX SBOM files. Raw scanner output is temporary and discarded; do not commit generated
reports. The framework installer ignores `security-output/` in Git.

The GitHub Actions workflow at
[`.github/workflows/security-scan.yml`](../.github/workflows/security-scan.yml) is
`workflow_dispatch`-only. A run requires both the manual `run_security` input and
`security.enabled: true`. It uploads normalized reports and SBOMs as workflow artifacts using
repository/organization retention settings; the public job summary contains status and counts
only. Verify repository artifact access and retention settings before enabling scans.

## Test the report formats

The security tool tests validate synthetic scanner fixtures and generated SARIF/CycloneDX
documents against the checked-in schemas in [`schemas/`](schemas/). Install the test-only
validator and run the suite with:

```powershell
python -m pip install -r security/requirements.txt -r security/test-requirements.txt
python -m unittest discover -s sdlc/tools -v
```

Schema sources, versions, and SHA-256 digests are recorded in
[`schemas/README.md`](schemas/README.md). Validation uses local copies and does not fetch schemas
at test time.

Advisory findings remain visible without blocking ordinary work. Enforcement may fail for
High/Critical findings unless a valid human decision is recorded. Scanner failures remain
incomplete in either mode, and a human acknowledgement never changes that status. Evaluate a
report against policy with:

```powershell
python sdlc/tools/sdlc.py security policy check `
  --profile security/security-profile.yml `
  --report security-output/report.sarif
```

Automated scans provide limited evidence, not certification. A clean result does not prove the
application is secure and does not replace threat modeling, secure code review, or authorized
penetration testing.
