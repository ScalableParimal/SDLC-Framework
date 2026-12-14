# Workflow: export a product snapshot for client handover

This workflow applies to greenfield and adopted Git projects. It does not uninstall the
framework, change approvals, rewrite history, deploy, publish, or modify any remote resource.
Keep the original repository and its internal audit records intact.

1. **Agree on delivery scope.** Confirm the intended committed revision (`HEAD`), a new local
   destination outside the source repository, and the product code, build/CI files, tests,
   licences, notices, and documents the client should receive. Keep both plan and report
   outside the source and client copy. Do not copy uncommitted changes or create a commit
   without the owner's authorization.
2. **Preview.** Run `python sdlc/tools/sdlc.py handover plan --out <new-plan-file>
   --destination <new-export-directory>` with repeatable `--include` / `--exclude` rules for
   explicitly classified Git paths. Explain that globs are case-sensitive and `*` can match
   across directories. Treat the receipt as evidence, not proof: no receipt, unclear provenance,
   a fingerprint mismatch, or invalid instruction markers require an owner decision.
3. **Resolve before exporting.** Show the inventory, transformations, and all unresolved
   entries. Known build, CI, or operational references to excluded framework assets must be
   resolved before export. Use `--review-reference <id>` only for uncertainty the owner has
   explicitly reviewed. Do not fetch submodules or LFS objects or follow symlinks. Exclude
   those paths explicitly or have the owner resolve them offline, commit the corrected files,
   and generate a new plan. Never edit the generated plan by hand.
4. **Confirm in the owner's terminal.** After the owner reviews the final plan, have them run
   `python sdlc/tools/sdlc.py handover export --plan <reviewed-plan-file>` and type the displayed
   confirmation. Do not type it for them. If revision, content, plan, or destination changes,
   stop and review a new plan. Never overwrite or merge with an existing delivery directory.
5. **Verify and record.** Run `python sdlc/tools/sdlc.py handover verify --plan <reviewed-plan-file>
   --report <new-report-file>`. Report integrity failures and missing evidence explicitly.
   The verifier never runs product commands. If the owner separately authorizes an exact build
   or test command and its effects, run it against the exported copy, record the command and
   outcome separately, and rerun inventory verification if delivery files may have changed.
6. **Before sharing, have the owner check:**
   - Confidential files, credentials, personal information, and internal references.
   - Licences, reuse and redistribution rights, notices, and contractual deliverables.
   - Client CI, required checks, and externally managed access or service ownership.
   - The reviewed inventory and report match the intended final copy. Do not share the
     internal plan or report by default. A verified inventory is not a security, licensing,
     or build-readiness guarantee.
