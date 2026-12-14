# ADR-016: Export a reviewed product snapshot for client handover

Status: Proposed for G2 review · Date: 2026-12-14 · Requirements: REQ-065–REQ-067

## Context

CR-019 adds a local handover workflow for new and adopted product repositories. The product
owner wants a client-ready copy without framework tooling, private tracker state, or Git
history, while retaining the source repository and its audit trail. The installer currently
does not retain per-installation ownership evidence, and removing files by path can delete
product content or leave broken CI references.

G1 approved an export-only scope. In-place uninstall, Git-history rewriting/preservation,
remote publishing or cleanup, and changes to lifecycle approval semantics are excluded.
The framework remains standard-library Python with local Git and human review.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Installation ownership | Version-controlled `.sdlc/installation-manifest.json` with actions and fingerprints, no file-content copies | Survives clones and upgrades; auditable and inspectable; can detect changed framework content | Requires safe migration behavior for existing installs without a receipt |
| Installation ownership | Local-only receipt | Does not add internal metadata to repository history | Lost across machines and clones; cannot reliably identify framework-owned files for handover |
| Export review | Save a reviewable plan outside the source repository, then separately export against it | Clear review boundary; source remains untouched; exact input and output choices are repeatable | Two commands and plan-file lifecycle |
| Export review | Preview and export in one interactive command | Fewer steps | Harder to review large selections separately or preserve a reviewable plan |
| Ambiguous ownership | Require explicit path/pattern choices in the plan | Avoids deleting or leaking files based on guesses | More owner effort on legacy or customized repositories |
| Ambiguous ownership | Best-effort classification with warnings | Faster for common cases | Warnings can conceal destructive omissions or internal-file leakage |

## Decision

1. Record each applied installer addition, replacement or managed-section change in the
   version-controlled `.sdlc/installation-manifest.json`. Record schema/framework version,
   repository-relative path, action and fingerprints; do not retain file contents. Skipped
   collisions, dry runs and pre-existing identical files are not recorded as framework
   additions. Fingerprint only the managed section in marker-owned instruction files.
2. Do not infer ownership for installations with no manifest or for entries whose content no
   longer matches the receipt. Require explicit include/exclude classification in the reviewed
   handover plan. Do not use a directory name alone as proof of ownership.
3. Generate an owner-reviewed plan outside the source repository. Bind it to the committed
   Git revision, selected file list and modes, content hashes, ownership receipt, transformations,
   destination and a plan digest. A separate export command rechecks these inputs and the
   non-existent, repository-external destination before requiring typed confirmation of the
   displayed plan. A stale input requires a new plan.
4. Read the committed tree rather than working-tree state. Export only to a new destination,
   without Git metadata/history, while preserving the original repository. Stage and verify the
   output before publishing it to the destination.
5. Treat submodules, Git LFS pointers and symlinks as unsupported by default. Require explicit
   exclusion or a reviewed offline resolution recorded in the plan with resulting content
   hashes. Never fetch remote objects or follow links outside the source repository.
6. Verify exported inventory and hashes, and inspect selected CI, instruction and documentation
   files as untrusted text for references to excluded framework assets. Block known build, CI
   or operational dependencies; flag uncertain matches for owner review. Do not execute
   commands or fetch URLs.
7. Keep the report local. Provide a checklist for confidential material, reuse rights, client CI
   settings and external-service ownership. Do not push, transfer or mutate remote resources.
   Keep G1–G4 and deployment approvals unchanged.

## Consequences

- Developers can produce a repeatable, reviewable product copy while keeping the framework
  source and audit history intact.
- A committed manifest improves ownership continuity but is evidence, not cryptographic proof
  that a path was never modified by a person. Fingerprint mismatches and legacy installations
  deliberately require owner decisions.
- Requiring a new destination and staged verification avoids overwriting client or source files.
  Excluding Git metadata avoids transferring history, but does not scrub secrets from the
  selected committed snapshot; owner review remains mandatory.
- Static reference checks can miss dynamic or indirect dependencies. Known matches block;
  uncertain matches require review, and the report must state this limitation.
- Submodule, LFS and symlink cases need explicit, offline handling. No network, product command,
  GitHub Project, CI settings, deployment, or client account is modified by export.
- Implementation needs backward-compatible installer receipt handling, path and hash tests,
  export CLI tests, documentation checks, and synthetic greenfield and brownfield walkthroughs.
