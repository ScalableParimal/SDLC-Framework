# Current-state report: <product>

> Discovery date: <YYYY-MM-DD>
> Repository: <repository name or local path>
> Project mode: brownfield
> Documentation root: <configured docs root>
> Owner review: Pending

## Purpose and discovery scope

Describe the purpose of this report and the repository areas inspected. State any exclusions,
access limitations, or unavailable evidence. Discovery is read-only; do not include secret values
or copy sensitive configuration into this report.

| Area inspected | Paths reviewed | Scope or limitation |
|---|---|---|
| | | |

## Executive summary

Summarize only observations supported by the evidence below. Keep unknowns visible; do not infer
product intent or claim completeness.

## Languages, frameworks, and versions

Distinguish declared versions in manifests from versions observed in runtime or CI configuration.
If a version cannot be established, record it as unknown.

| Language or framework | Version / constraint | Evidence paths | Notes |
|---|---|---|---|
| | | | |

## Repository structure

Describe the observed top-level layout and relevant modules. Cite representative files or
directories; omit generated, vendored, and irrelevant content.

| Path or module | Observed responsibility | Evidence paths |
|---|---|---|
| | | |

## Architecture and conventions observed

Record implementation patterns that are visible in the source. These are observations, not
approved architecture decisions or instructions.

| Observation | Evidence paths | Confidence / limitations |
|---|---|---|
| | | |

## Tests and verification

List test projects, suites, and verification configuration found in the repository. Presence of
tests or CI configuration does not mean they have been run or pass.

| Test or verification area | Location / configuration | Evidence paths | Execution result |
|---|---|---|---|
| | | Not run |

## CI/CD and hosting

Record only what repository files or other explicitly reviewed evidence establish. Distinguish
configured deployment targets from a live hosting environment; record unknowns as open questions.

| Area | Observed configuration | Evidence paths | Unknowns / limitations |
|---|---|---|---|
| CI | | | |
| CD / release | | | |
| Hosting / runtime | | | |

## Build, test, and lint commands

Commands discovered from project files are **proposed** until an owner authorizes the exact
command and it succeeds in this session. Do not execute repository scripts as part of read-only
discovery. If a command is needed, propose it first, obtain authorization, then run it as a
separate step. Record the exact invocation, working directory, date, and result. Preserve failures
explicitly; never present a failed or unrun command as verified.

| Purpose | Exact command | Working directory | Status (proposed / verified / failed / unavailable) | Date and result / evidence |
|---|---|---|---|---|
| Build | | | Proposed | |
| Test | | | Proposed | |
| Lint / format | | | Proposed | |

## Open questions

Record unobserved, ambiguous, or conflicting facts as questions. Include a recommended default
and rationale where one is safe; otherwise recommend leaving the decision open. Do not convert an
unanswered question into an assumption.

| ID | Question | Evidence gap | Recommended default / rationale | Owner answer and date |
|---|---|---|---|---|
| Q-001 | | | | |

## Owner-confirmed capabilities

List only capabilities the owner confirms belong in the initial requirements baseline. Observed
code behavior is not by itself a requirement. Use the intake workflow to write and register the
confirmed requirements.

| Capability / outcome | Owner confirmation and date | Source or rationale | Requirement ID |
|---|---|---|---|
| | | | |

## Owner review

- Reviewed by:
- Review date:
- Decision: Pending / Accepted / Changes requested
- Notes:

Do not mark this report Accepted or use it as an approved source for product instructions until the
owner has reviewed it.
