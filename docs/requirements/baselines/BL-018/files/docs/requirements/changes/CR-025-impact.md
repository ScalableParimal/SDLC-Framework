# CR-025 impact assessment and G1 review

[CR-025](CR-025.md) is approved in the tracker. This assessment records the G1 review scope; it
does not change the approved CR or approve a gate. The owner confirmed the criteria and endorsed
REQ-057, REQ-062, and REQ-070. The criteria are recorded in the tracker and working SRS; the
requirements remain change-pending until G1 approval.

## Acceptance criteria applied for G1 review

| Requirement | Additional criterion for G1 review |
|---|---|
| REQ-057 | A task linked to a requirement-neutral CR remains paused until a human-approved G1 baseline explicitly includes that CR and the task's applicable delivery approvals are in place. Baselining that CR removes only that CR's pause: other pending changes, unresolved impact, and normal task guards still apply. |
| REQ-062 | A named human explicitly confirms that an approved CR does not change requirement wording, scope, priority, or acceptance behavior. G1 review binds the unchanged requirement scope, the approved CR document, and the classification decision to the new baseline and audit history. No requirement revision is fabricated. If the classification is missing, ambiguous, or contradicted by a requirement revision under that CR, the neutral route is refused; requirement-changing CRs still require revisions covering their full approved scope. Existing CRs are not automatically classified or baselined. |
| REQ-070 | Reviewing or baselining a requirement-neutral correction to published release notes leaves recorded deployment outcomes, approval eligibility, supersession links, tags, and assets unchanged. It neither edits the public release nor authorizes such an edit; applicable release and deployment approvals and separate owner authorization still apply. |

## Gate impact and constraints

- **G1:** Review the three applied additions. The CLI requires a real revision to every
  requirement in the approved CR scope. Preserve the existing criteria and immutable baselines.
- **G2:** Review the evidence binding, classification and refusal rules, and audit/legacy behavior
  against ADR-015. Review REQ-070's deployment invariant without redesigning supersession.
- **G3:** Plan the tracker work against REQ-057 and REQ-062 and verify the REQ-070 invariant.
  CR-024 remains approved but unbaselined. Framework tasks must not be linked to CR-024 or
  REQ-070 if they are to be considered unrelated to CR-024; this must reflect their real scope,
  not a workaround. Each such task still needs a recorded owner impact decision before it starts.
  If a task is directly affected, stop rather than override the guard.
- **G4:** T3 remains proposed in the approved CR. A future release review must verify the
  nominal and refusal paths without engineering or publishing the CR-024 correction itself.
  Resolve the release-readiness sequencing at G3: the current G4 guard refuses any open task,
  including T-186, even if it is outside the CR-025 release scope.

T-186 and the local and public v1.15.0 release notes are outside this G1 package.

## Evidence prepared for G1

- `cr list` reports CR-025 approved. `cr impact CR-025` with all three gates marked affected
  recommended G1, G2, then G3 and verified the approved CR evidence.
- The latest `validate` exited 0 and reported CR-025's three unapproved requirement changes,
  unsynced M56/T-186, and legacy D-001/D-002 baseline links.
- `issues sync --dry-run` reported 2 creates, 14 updates, 1 reopen, 1 link, and 289 unchanged.
  Live sync remains pending; no writes were made to GitHub.
