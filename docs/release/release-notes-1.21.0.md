# Release notes - v1.21.0 (Draft; release date not set)

Status: Draft for review; not approved for publication.

Requirement baseline: [BL-030](../requirements/baselines/BL-030/manifest.json) is the current
approved baseline. G4 was approved for the pre-alignment candidate; a fresh G4 decision is
required for the version-aligned v1.21.0 candidate. No deployment record or deployment approval
exists.

Scope: [CR-033](../requirements/changes/CR-033.md), [CR-034](../requirements/changes/CR-034.md),
[CR-035](../requirements/changes/CR-035.md), and
[CR-036](../requirements/changes/CR-036.md).

## Highlights

- Improve APICM knowledge maintenance and visibility while keeping knowledge acceptance under
  owner/delegate control.
- Add opt-in bounded SDLC task batches, grouped Project sync checkpoints, staged verification,
  deterministic gate evidence, and transparent timing reports.
- Preserve partial-sync action history until the intended GitHub postcondition is verified.

## New features

### APICM freshness, coverage, and repair (CR-033; REQ-071)

APICM can report accepted-record freshness and active-requirement coverage, identify eligible
uncited sources, and prepare new-record or repair proposals. Anchored citations distinguish
changes to cited content from unrelated file edits. Lifecycle freshness and proposal summaries
remain informational; only an owner or delegate accepts knowledge proposals.

### Bounded delivery and evidence (CR-034; REQ-038, REQ-049, REQ-051, REQ-072)

Owners can opt into bounded, single-use task batches after G3. The workflow retains task-level
dependencies, evidence, and review; groups eligible Project sync previews at approved
checkpoints; and supports staged verification bound to the reviewed candidate and relevant
inputs. Generated gate packets report artifact hashes and distinguish stale, missing, failed,
skipped, and unrun evidence.

### Partial Project sync recovery (CR-035; REQ-038, REQ-072)

Failed or partially applied sync actions remain visible until read-only verification confirms
their intended postconditions. A clean preview or overlapping action ID alone does not resolve
pending work.

## Changes

### Timing and comparison (CR-034, CR-036; REQ-049)

Structured timing reports expose missing timestamps and overlapping intervals without inventing
durations or adding overlaps together. The representative timing comparison is post-release
work; no cycle-time savings claim or improvement target is supported before a comparable baseline
and measured pilot exist.

## Known limitations and deferred work

- The APICM NFR-04 benchmark remains deferred; no token-savings claim is made.
- CR-034's representative timing comparison remains deferred under CR-036. Q-024 about baseline
  comparability is open and non-blocking; the CR-033 cohort must not be used as a comparator
  without the required post-release review.
- These notes are not a release approval. A fresh G4 decision and separate deployment approval
  are required before publication or deployment.

## Upgrade / migration notes

No release-specific migration instructions are asserted in this draft. Confirm any required
steps as part of deployment planning before publication.