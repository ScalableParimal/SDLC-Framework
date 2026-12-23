# CR-034 cycle-time baseline and comparison status

Status: Comparison deferred to post-release improvement work under approved CR-036 and baseline
BL-029. This report does not qualify a baseline or authorize a savings claim.

## Candidate assessment

The approved CR-034 plan contains 13 tasks (T-244 through T-256) and introduces the batch
workflow being evaluated. It is not a comparable 7–10-task current-workflow baseline. Do not
treat CR-034 elapsed time as a baseline or infer cycle-time savings from it.

CR-033 is now baselined in BL-027, and its approved G3 plan contains ten tasks (T-257 through
T-266). Its structured report is available at [cycle-time-CR-033.md](cycle-time-CR-033.md).
However, that report has no task-linked verification-run intervals, unavailable task-review
timestamps for T-266, and a recorded 584-second overlap between implementation and review
intervals. These facts do not establish that the cohort is comparable to a future batch pilot.
Its use as a comparator remains unresolved under non-blocking question Q-024 in
[open-questions.md](../requirements/open-questions.md).

## Required follow-up

Resolve Q-024 before using CR-033 as a comparator. Confirm that the cohort's scope, workflow, and
recorded evidence support a fair comparison; do not infer missing verification or review time.
If it is unsuitable, identify and prospectively measure another comparable current-workflow
baseline before the post-release batch pilot. Generate or refresh the structured report with
`python sdlc\tools\sdlc.py cr timing CR-033` only when needed, and review missing or ambiguous
timestamps and overlaps.

Agree an improvement target only after a comparable baseline has been measured, and make no
savings claim before the comparison is complete.
