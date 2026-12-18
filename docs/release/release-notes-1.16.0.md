# Release notes - v1.16.0

Requirement baseline: BL-021.

## Highlights

Approved changes that leave requirement wording, scope, priority, and acceptance behavior
unchanged can now be explicitly classified as requirement-neutral and included in a human-reviewed
G1 baseline without inventing requirement revisions.

APICM adds optional, local product knowledge and task-specific context retrieval to the existing
SDLC workflows. It is disabled by default and does not replace approved requirements or human
decisions.

## New features (REQ-057, REQ-062)

- Add a human-confirmed `cr classify` route for approved requirement-neutral change requests.
- Bind classification details to audit history and G1 baseline snapshots.
- Validate the classification across the live CR, its audit evidence, and its approved baseline.
- Report the classification and baseline association in CR and requirements reports.
- Keep unclassified legacy CRs pending; do not infer neutrality or migrate existing tracker state.

## New features (REQ-071)

- Add local repository discovery and versioned, evidence-cited product-knowledge records.
- Add incremental, worktree-scoped indexing with FTS5 or a deterministic standard-library
  fallback; cited source contents are fingerprinted, not stored in the index.
- Add task-specific retrieval with ranked citations, explicit omissions, approximate context-size
  estimates, and a labeled path-only fallback when current records are unavailable.
- Add relationship-based impact candidates and local update proposals; only the configured owner
  or delegate can accept or reject proposals through typed confirmation.
- Keep APICM opt-in, local, and non-authoritative; repository content is not executed or treated
  as instructions, and APICM does not change lifecycle approvals.

## Changes (REQ-057, REQ-062, REQ-070)

The change workflow, README, architecture, user guide, developer guide, and operations guide
document classification, G1 closeout, task holds, and separate release/deployment approvals.
Change-request examples identify their IDs as placeholders for active tracker records.
Classification and G1 do not alter release notes, tags, assets, deployment outcomes, or
supersession links.

## Fixes (BUG IDs)

No separate BUG IDs are included.

## Known issues

- The 10-task APICM pilot's conservative estimated median token reduction was -47.5%, so NFR-04's
  30% target was not met. The estimate uses UTF-8 bytes divided by three, not a model tokenizer;
  token savings have not been verified.
- Validation still warns that legacy deployments D-001 and D-002 have no linked requirement
  baselines. It exits successfully.
- GitHub governance reports Node.js 20 deprecation warnings for the current checkout and
  setup-python actions.

## Upgrade / migration notes

No tracker migration or runtime dependency is required. Existing baseline manifests and CR
records remain readable without migration.
