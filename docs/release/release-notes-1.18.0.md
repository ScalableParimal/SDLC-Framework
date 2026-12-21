# Release notes - v1.18.0

Requirement baseline: BL-023.

## Highlights

CR-030 adds owner-controlled, risk-based autonomy to reduce repeated confirmations for eligible
routine SDLC work while retaining human-only lifecycle gates, deployment approval, and per-run
authorization whenever an approved scope or isolation boundary is unavailable.

## New features (CR-030, REQ-072)

- Keep Assisted as the default; only the named owner can select Balanced or Autonomous and issue
  or revoke scoped grants.
- Apply GitHub sync grants only to fresh previews for the approved repository, Project, identity,
  policy, and operation scope. Unexpected operations stop before writes and require per-run review.
- Reuse verification authorization only for eligible commands with unchanged fingerprints through
  the isolated Windows Sandbox runner. When isolation or trusted-input checks fail, use per-run
  authorization instead.
- Allow Autonomous task completion without an individual review only for explicitly G3-allowlisted
  low-risk work with complete passing verification, documentation outcomes, and requirement links.

## Changes (CR-030)

Update GitHub sync, verification, test-evidence, and task-review workflows under REQ-017, REQ-018,
REQ-024, REQ-036, REQ-038, REQ-051, and REQ-052. G1-G4, CR decisions, and deployment approvals
remain separate human decisions.

## Fixes

- Correct cross-platform REQ-052 test fixtures for Windows-platform checks and host-native paths.
- Preserve the exact bytes of approved RD-003 through RD-005 discussion snapshots across Git
  checkouts so their manifest integrity checks remain valid.

## Known issues and limitations

- A successful Windows Sandbox runtime session was not verified on the available host. For the
  approved restricted pilot, keep verification on per-run consent and do not issue reusable
  verification grants.
- The active VS Code harness/settings scope was not verified. Do not enable custom VS Code
  auto-approval for the pilot.
- Validation continues to report legacy baseline-link warnings for D-001 and D-002.

## Upgrade / migration notes

No database migration or runtime dependency is planned. Existing installations should follow the
framework upgrade workflow and let the CLI manage tracker state. Grant reuse and custom terminal
auto-approval remain disabled for the restricted pilot.
