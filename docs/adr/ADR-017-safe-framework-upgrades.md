# ADR-017: Safe upgrades for adopted product repositories

Status: Proposed for G2 review | Date: 2026-12-14 | Requirements: REQ-068

## Context

CR-021 adds a reviewable upgrade path for product repositories that already use the framework.
The current installer records source-content fingerprints, skips differing files by default,
and lets `--force` overwrite all differing framework files. It does not identify a readable
framework release or remove obsolete framework files. Its writes are sequential, and
validation is currently separate.

Upgrades must preserve product-owned or locally modified content, distinguish framework
release identity from content integrity, and expose any partial apply or validation failure.
They must not silently change tracker approvals, baselines, deployments, or configured product
verification behavior.

## Options considered

| Decision | Option | Pros | Cons |
|---|---|---|---|
| Release identity | Derive the version from Git tags | No extra version file | Tags may be absent from source archives or local checkouts |
| Release identity | Parse the newest `CHANGELOG.md` heading | Uses existing documentation | Formatting and candidate/published labels are not a stable machine interface |
| Release identity | Canonical `sdlc/VERSION`, retaining the existing bundle fingerprint | Works offline and from source archives; separates human release from content integrity | Release process must keep the file current |
| Conflict handling | Keep broad `--force` replacement | Familiar and concise | A single flag can overwrite unrelated local edits |
| Conflict handling | Never replace local differences | Strong preservation | Owner must merge every file manually; no controlled resolution path |
| Conflict handling | Preserve by default and select exact paths for replacement | Precise and reviewable | Requires per-path CLI input |
| Preview binding | Recompute at apply without a binding token | Simplest CLI | The destination can change after the owner reviewed the preview |
| Preview binding | Save a persistent plan file | Easy to inspect and reuse | Adds plan-file ownership and cleanup; conflicts with no-write dry-run behavior |
| Preview binding | Print a canonical plan hash and require it for apply | No file writes; rejects stale source or target state | Owner must copy the hash and repeat the options |
| Obsolete files | Remove all obsolete files automatically | Lowest manual effort | Can delete product files or local edits |
| Obsolete files | Report obsolete paths only | Safest default | Leaves verified stale framework files behind |
| Obsolete files | Separate opt-in pruning for receipt-verified unchanged files | Removes known framework debris while preserving ambiguity | Requires an additional explicit option |
| Apply failures | Write files directly in sequence | Minimal implementation | Partial writes may be difficult to identify |
| Apply failures | Stage the whole tree and roll back all writes | Strong all-or-nothing intent | Multi-path rollback is complex and can itself fail |
| Apply failures | Stage and atomically replace each file; report partial completion | Limits per-file corruption and makes progress explicit | An interrupted run may need a new preview or owner review |
| Validation | Leave validation entirely manual | No automatic execution | Findings are easy to miss after an upgrade |
| Validation | Run the trusted framework validator after apply | Immediate, offline check without running product test commands | Existing unrelated validation errors may be reported |

## Decision

1. Use `sdlc/VERSION` as the canonical human-readable framework release. Show matching
   versioned release notes in the upgrade preview. Keep the existing SHA-256 bundle
   fingerprint and `framework_version` receipt field; add optional `framework_release` to
   applied entries. Continue reading existing schema-version-1 receipts that lack the field.
2. Update files with valid installer ownership and unchanged recorded content by default.
   Preserve modified, unowned, or ambiguous files and report them as conflicts. Replace the
   broad `--force` conflict override with repeatable `--replace <repo-relative-path>` choices.
   Do not accept a replacement path that was absent from the preview's conflict list.
3. Print a deterministic SHA-256 plan hash in dry-run output. Bind it to source release and
   fingerprints, target and receipt fingerprints, actions, and explicit options. Apply requires
   the same choices and `--apply-plan <sha256>`; recheck every input immediately before writes.
   A mismatch aborts without applying stale choices. Dry-run creates no plan file.
4. Provide separate `--prune-obsolete` behavior. Remove only paths recorded as
   installer-created whose current contents match the receipt. For marker-managed instruction
   files, remove only an intact, matching framework section and preserve surrounding product
   text. Retain and report all modified, unowned, pre-existing, or ambiguous files.
5. Stage each destination file in its own directory, atomically replace it, and update the
   ownership receipt after each completed action. On failure, return a nonzero result and list
   completed and remaining paths. Do not claim all-or-nothing behavior or hide partial progress.
6. After file application, run the trusted source framework's offline validator with an explicit
   target root. Do not execute target-local scripts or configured product commands. Report
   validation separately from apply status; validation findings do not trigger rollback.
7. Do not add a tracker migration for this change. If a future schema change requires one,
   add a named, versioned `migrate preview <id>` and separate explicit
   `migrate apply <id> --plan-hash <sha256>` with that change. Do not build a generic runner
   without a concrete migration or mutate legacy state during installer execution or tracker
   loading.
8. Keep GitHub synchronization, deployment, lifecycle gates, approvals, and baseline state
   outside the installer upgrade operation.

## Consequences

- Adopted repositories can inspect exact changes, resolve individual conflicts, and identify
  stale files before the installer writes or removes anything.
- Legacy receipts remain readable, but their installed release may be unknown. Content
  fingerprints remain the ownership evidence; a version string alone never proves ownership.
- A partial apply is visible and recoverable through a fresh preview, but is not rolled back
  automatically. A file applied without a matching receipt update must be reported as
  ambiguous and require review.
- `--force` no longer serves as a blanket conflict override. Upgrade documentation and focused
  compatibility tests must explain the per-file replacement path.
- The framework validator may report unrelated existing project errors; output must distinguish
  validation status from files successfully applied.
- Release metadata and migration support require tests for source archives, legacy receipts,
  stale plan hashes, path containment, marker preservation, and no-write previews.
- The T2 synthetic-adopter walkthrough exercises the upgrade workflow but cannot satisfy or
  approve a real project's gate.
