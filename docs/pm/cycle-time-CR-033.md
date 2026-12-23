# Cycle-time report - CR-033

Change request: **APICM knowledge freshness, coverage and repair workflow** (baselined)
CR approval timestamp: 2026-12-23T04:01:12+00:00
First linked successful deployment: unavailable

All durations come from structured timestamps or recorded verification durations. Overlapping intervals are shown separately and are never added together.

## End-to-end

| Interval | Start (UTC) | End (UTC) | Duration (seconds) | Status |
|---|---|---|---:|---|
| CR-033 approval to first linked successful deployment | 2026-12-23T04:01:12+00:00 | - | - | unavailable |

## Human decision waits

| Interval | Start (UTC) | End (UTC) | Duration (seconds) | Status |
|---|---|---|---:|---|
| CR-033 submission to approval | 2026-12-22T12:45:00+00:00 | 2026-12-23T04:01:12+00:00 | 54972.000 | measured |
| G1 request to approval | 2026-12-23T04:12:11+00:00 | 2026-12-23T04:56:18+00:00 | 2647.000 | measured |
| G2 request to approval | 2026-12-23T05:03:51+00:00 | 2026-12-23T05:04:36+00:00 | 45.000 | measured |
| G3 request to approval | 2026-12-23T05:17:15+00:00 | 2026-12-23T05:18:56+00:00 | 101.000 | measured |
| T-257 review to completion | 2026-12-23T05:28:17+00:00 | 2026-12-23T05:29:48+00:00 | 91.000 | measured |
| T-258 review to completion | 2026-12-23T05:36:58+00:00 | 2026-12-23T05:37:59+00:00 | 61.000 | measured |
| T-259 review to completion | 2026-12-23T05:50:20+00:00 | 2026-12-23T05:55:52+00:00 | 332.000 | measured |
| T-260 review to completion | 2026-12-23T06:07:30+00:00 | 2026-12-23T06:15:45+00:00 | 495.000 | measured |
| T-261 review to completion | 2026-12-23T06:30:00+00:00 | 2026-12-23T06:30:51+00:00 | 51.000 | measured |
| T-262 review to completion | 2026-12-23T06:33:15+00:00 | 2026-12-23T06:34:02+00:00 | 47.000 | measured |
| T-263 review to completion | 2026-12-23T06:35:49+00:00 | 2026-12-23T06:36:20+00:00 | 31.000 | measured |
| T-264 review to completion | 2026-12-23T06:43:31+00:00 | 2026-12-23T06:45:36+00:00 | 125.000 | measured |
| T-265 review to completion | 2026-12-23T06:47:35+00:00 | 2026-12-23T06:49:02+00:00 | 87.000 | measured |
| T-266 review to completion | 2026-12-23T06:58:49+00:00 | - | - | unavailable |

## Implementation

| Interval | Start (UTC) | End (UTC) | Duration (seconds) | Status |
|---|---|---|---:|---|
| T-257 implementation | 2026-12-23T05:20:06+00:00 | 2026-12-23T05:28:17+00:00 | 491.000 | measured |
| T-258 implementation | 2026-12-23T05:30:44+00:00 | 2026-12-23T05:36:58+00:00 | 374.000 | measured |
| T-259 implementation | 2026-12-23T05:38:58+00:00 | 2026-12-23T05:50:20+00:00 | 682.000 | measured |
| T-260 implementation | 2026-12-23T05:56:45+00:00 | 2026-12-23T06:07:30+00:00 | 645.000 | measured |
| T-261 implementation | 2026-12-23T06:17:06+00:00 | 2026-12-23T06:30:00+00:00 | 774.000 | measured |
| T-262 implementation | 2026-12-23T06:31:38+00:00 | 2026-12-23T06:33:15+00:00 | 97.000 | measured |
| T-263 implementation | 2026-12-23T06:34:49+00:00 | 2026-12-23T06:35:49+00:00 | 60.000 | measured |
| T-264 implementation | 2026-12-23T06:37:08+00:00 | 2026-12-23T06:43:31+00:00 | 383.000 | measured |
| T-265 implementation | 2026-12-23T06:46:18+00:00 | 2026-12-23T06:47:35+00:00 | 77.000 | measured |
| T-266 implementation | 2026-12-23T06:49:46+00:00 | 2026-12-23T06:58:49+00:00 | 543.000 | measured |

## Verification

| Interval | Start (UTC) | End (UTC) | Duration (seconds) | Status |
|---|---|---|---:|---|
| - | - | - | - | unavailable |

| Verification result | Freshness | Duration (ms) |
|---|---|---:|
| - | - | - |

## Hosted CI provenance

No linked hosted CI provenance is recorded.

## Project sync events

No successful sync event is recorded in the observed CR window.

## Release

| Interval | Start (UTC) | End (UTC) | Duration (seconds) | Status |
|---|---|---|---:|---|
| G4 approval to successful deployment | - | - | - | unavailable |

## Overlapping intervals

No overlapping measured stage intervals were found.

## Missing timestamps and evidence gaps

- CR-033: no successful deployment with an approved baseline containing the CR is recorded.
- T-266 review to completion: end event is unavailable.
- G4 approval to successful deployment: start event is unavailable.
- G4 approval to successful deployment: end event is unavailable.
- CR-033 approval to first linked successful deployment: end event is unavailable.

## Notes

- Only recorded tracker events and local CI provenance metadata are used; no CI logs are fetched.
- Interval durations are reported individually. Overlapping intervals are listed and are not summed.
- Project gate and sync events without a CR link are shown only as events in the observed CR window.
- D-001: deployment has no recorded requirement baseline and cannot be linked to CR-033.
- D-002: deployment has no recorded requirement baseline and cannot be linked to CR-033.
- No task-linked verification-run events are recorded for CR-033.
- No successful Project sync event is recorded in the observed CR window.
- No external CI provenance is linked to CR-033 or its tasks/deployment.
