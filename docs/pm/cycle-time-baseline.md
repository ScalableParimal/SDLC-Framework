# CR-034 prospective cycle-time baseline status

Status: Deferred; CR-033 is nominated as a prospective candidate but is not yet qualified.

## Candidate assessment

The approved CR-034 plan contains 13 tasks (T-244 through T-256) and introduces the batch
workflow being evaluated. It is not a comparable 7–10-task current-workflow baseline.
CR-033 is the only current candidate. Its draft estimates 8–10 tasks, and the owner selected it
for prospective measurement on 2026-12-23. The tracker still marks it triaged, not approved or
baselined, and it has no approved G3 task count. It is therefore a nominated candidate, not an
approved baseline.

Although the tracker contains structured CR-034 events, they do not form the required
pre-pilot baseline for a comparable 7–10-task change. Do not treat CR-034 elapsed time as a
baseline or infer cycle-time savings from it.

## Required follow-up

Before any live batch pilot, CR-033 must pass its normal owner decision and G1–G3 approvals, and
its approved G3 plan must contain 7–10 tasks. Capture its current-workflow events prospectively
while those tasks are delivered, before using the batch workflow for a pilot. If the approved
plan falls outside that range or proves unsuitable for comparison, keep this baseline deferred
and identify another candidate. Once eligible, generate its structured report with
`python sdlc\tools\sdlc.py cr timing CR-033` and review missing or ambiguous timestamps and
overlaps. This timing command has not yet been run for CR-033.

No improvement target or savings claim is approved by this status report.
