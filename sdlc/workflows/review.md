# Workflow: review (code, design, release readiness → G4)

Ask which kind of review the user wants. The default is **release readiness**.

For framework changes, check the tier and rationale recorded in the approved CR against
[`verification-tiers.md`](../core/verification-tiers.md). Confirm the required evidence is
present. A lower tier is acceptable only when the owner explicitly recorded risk acceptance;
the assistant must not downgrade the tier on its own.

## Code review (any time)

For enabled UX, compare implemented UI with approved prototype screens, tokens and
components. Check the brief's breakpoints, keyboard/focus and contrast, the Anti-AI-Slop
checklist and evidence for adopted practices. Record discrepancies and verification in
the [review report](../templates/review-report.md). When UX is off, apply these rules as
non-blocking UI review guidance, without asking for a UX gate decision.

- Scope: the diff the user names, or `git diff` against the main branch.
- Use the [shared APICM context procedure](apicm-context.md) for the changed behavior and
  acceptance criteria. Confirm cited behavior against the diff and source; after code changes,
  refresh and surface local proposals without accepting or rejecting them for the owner.
- Check:
  - correctness against the acceptance criteria
  - security (input validation, authentication, secrets, injection, dependency CVEs)
  - error handling
  - when product instruction files exist, verify rules cite approved requirements, architecture
    or ADRs and that `Verified commands` have successful task evidence; report unsupported or
    stale guidance rather than treating it as approved
  - tests (present, meaningful, passing)
  - performance hot spots
  - consistency with the ADRs
- Report only substantive findings, each with a severity (critical, high, medium, low),
  a location, and a suggested fix. Do not report style nitpicks unless asked.
- Write `docs/review/code-review-<date>.md` from [`templates/review-report.md`](../templates/review-report.md).

## Release readiness (G4)

Preconditions: every task is done or cancelled (`task list`), and a current test report exists.

1. Run `validate` and `trace --out docs/pm/traceability.md`. Check `docs status`. For
   opted-in projects, any missing documentation outcome reported by validation is **No-go**;
   record the task IDs and do not request G4 until each is resolved.
   Generate the read-only evidence packet with `python sdlc/tools/sdlc.py gate evidence G4`,
   review its contents and SHA-256, and attach the returned packet path to the request with the
   other reviewed artifacts. Regenerate it if its inputs change. The packet organizes evidence;
   it does not establish that criteria passed or request/approve the gate.
   Before requesting G4, run `issues sync --dry-run` when sync is configured or issue mappings
   exist. List non-zero `created`, `updated`, `closed`, `reopened`, and `linked` counts as
   outstanding in the readiness evidence. Show the full preview and run `issues sync` only after
   explicit user confirmation. If declined or sync fails, record the sync as pending; outstanding
   sync does not by itself block the gate request. This is a fresh G4 checkpoint, separate from
   any batch preview.
2. Check:
   - every *must* requirement is covered and verified
   - the test exit criteria are met
   - there are no open critical or high review findings
   - the docs are updated: for each user-facing change in this release, check `README.md`
     (and the user guide, if one exists) and `CHANGELOG.md` directly. If task evidence says
     no update was needed, verify the reason against the change and the existing docs.
     Any unexplained gap means **No-go** until it is fixed.
   - for opted-in projects, inspect the recorded outcomes for this release. Open each updated
     document and check it against the applicable approved requirements, implementation, and
     owner-supplied operational facts. Review no-update reasons against the change. Verify
     completeness, accuracy and safe handling of sensitive information with the reviewer;
     a recorded outcome does not prove that the document is correct.
   - the approved verification tier is met and its evidence and any owner-accepted risk are
     recorded in the test and review reports.
   - the version and changelog are ready
   - if the owner wants the optional QA checklist, run `qa readiness --qa-build <build>
     --qa-environment <test-env> --qa-plan <RP-id>` on demand. Record each pass, fail, skip,
     or unavailable result separately. UAT and deferral acceptance are not G4 approval.
3. Write `docs/review/review-<version>.md` with a clear recommendation of **Go** or **No-go**,
   giving the reasons and any accepted risks.
   If a CR timing report is useful, generate it with
   `python sdlc/tools/sdlc.py cr timing CR-ID`; report only structured recorded intervals,
   preserve missing or ambiguous timestamps and overlaps, and do not claim improvement without
   a comparable measured baseline.
4. If the recommendation is Go and the user agrees:

   ```
   python sdlc/tools/sdlc.py gate request G4 --artifact docs/review/review-<version>.md --artifact docs/test/test-report-<version>.md --artifact <packet-path> --summary "v<version> release readiness: Go"
   ```

   If QA integration is enabled, include the same `--qa-build`, `--qa-environment`, and
   `--qa-plan` used to review the candidate when applicable. Only explicitly selected strict
   checks for the `g4` boundary can refuse the request. When none are selected for G4,
   `--skip-qa --qa-by "<name>"` can omit the advisory QA checks for this request. A skip is
   not a pass; run `qa readiness` later if needed.

   The human approves with `gate approve G4 --by "<name>"`. Then run `phase release` and
   continue with [deploy.md](deploy.md).

## GitHub approval evidence (optional)

When `github-approvals status` reports the mode on, every gate approval needs
`--github-pr <number>`. Before asking the human to approve, make sure:

- the requested artifacts are committed and pushed in that PR, unchanged since the request;
- the approver's mapped GitHub login is an individual (not team-only) CODEOWNER of every
  artifact, including tracker files such as `.sdlc/requirements.json` for G1;
- the approver's latest review on the PR is APPROVED (a later comment replaces it).

Never create, dismiss or edit reviews, CODEOWNERS or branch protection. If verification refuses,
report the reason; there is no tracker-only fallback while the mode is on.
