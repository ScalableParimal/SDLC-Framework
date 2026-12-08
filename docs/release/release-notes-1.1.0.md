# Release notes - v1.1.0 (2026-12-04)

Status: Published 2026-12-04

## Highlights

- Adds a GitHub-centered project management view to the Agentic SDLC Framework, with milestones
  as Epics, requirements as Features, tracker tasks as Tasks, and optional GitHub Project v2
  status tracking.
- Keeps the local SDLC tracker authoritative and synchronizes changes to GitHub through an
  explicit, preview-first workflow.

## New features (REQ IDs)

- **REQ-014:** Track delivery milestones and task assignments in the local tracker.
- **REQ-015:** Create stable-marker GitHub issues for milestones, active requirements, and
  tasks; link them as sub-issues and roll up parent status.
- **REQ-016:** Apply issue type and requirement-priority labels and mirror tracker milestones
  to GitHub Milestones.
- **REQ-017:** Configure a personal or organization-owned GitHub Project v2 target and populate
  status, tracker type, priority, milestone, estimate, and requirement fields.
- **REQ-018:** Preview issue and Project changes with `issues sync --dry-run`; the sync is
  one-way, and a human must explicitly authorize live writes.

## Changes

- Existing issues are updated in place using stable SDLC markers; completed or cancelled work is
  closed, and issues are reopened when the tracker says work is active.
- Missing Project fields and select options are added without removing existing options.
- GitHub's built-in Milestone and numeric Estimate fields are preserved; separate tracker fields
  are used when those built-ins cannot hold the tracker's text values.
- Issue bodies include requirements, acceptance criteria, dependencies, and verification
  evidence.

## Fixes (BUG IDs)

- **BUG-001:** Parse GitHub CLI authorization scopes and identify a missing `project` scope.
- **BUG-002:** Resolve personal and organization-owned GitHub Projects correctly.
- **BUG-003:** Preserve the built-in Project Milestone field and use `Tracker Milestone` for
  tracker IDs when needed.
- **BUG-004:** Preserve numeric Project Estimate fields and use `Tracker Estimate` for text
  estimates when needed.
- **BUG-005:** Include newly created completed/cancelled issues in dry-run close counts.
- **BUG-006:** Use the non-reserved Project field name `Tracker Type`.

## Known issues

- Sync requires the GitHub CLI and the `project` authorization scope when targeting a Project
  board.
- Synchronization is one-way from the tracker to GitHub; board edits do not update tracker
  state.
- For personal-account repositories, issue classifications use labels and sub-issue links
  rather than GitHub organization issue types.
- Live integration was verified against personal Project #5. Other repositories and Project
  configurations may have different permissions or built-in field layouts.

## Upgrade / migration notes

- Run `python sdlc/tools/sdlc.py issues sync --dry-run --repo OWNER/REPO` and review the full
  plan before any live sync.
- Existing issues are matched by stable SDLC markers to avoid duplicate creation.
- Set a Project target with `python sdlc/tools/sdlc.py project set OWNER/NUMBER`; confirm the
  `gh` account and scope before syncing.
- Published at https://github.com/ScalableParimal/SDLC-Framework/releases/tag/v1.1.0.
  Tag `v1.1.0` resolves to `6d2828ee40923c7a44c4d658a4137a100fc1a49f`; hosted governance
  CI run 47313908344 succeeded on that commit. GitHub Release only; no runtime deployment.
