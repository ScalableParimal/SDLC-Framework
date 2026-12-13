# ADR-014: Reference design intake for UX prototypes

Status: Proposed · Date: 2026-12-13 · Requirements: REQ-039, REQ-041, REQ-042, REQ-056

## Context

Product owners may already have HTML templates, a reference website, screenshots, or design-tool
exports that should inform a prototype derived from approved requirements. CR-017 adds reference
intake, local provenance, licence and fidelity records, a CLI registration command, and offline
validation. The framework needs a consistent, inspectable way to represent references without
turning imported content into executable instructions or introducing an integration dependency.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Central JSON index plus per-reference asset folders | Easy offline listing and validation; one machine-readable register; assets remain isolated by reference | Updating one index can create merge conflicts when multiple contributors add references |
| One JSON manifest per reference folder | Self-contained entries; fewer shared-file edits | Listing and validation must scan directories and handle malformed or missing manifests |
| UX brief only | Human-readable and minimal | CLI cannot reliably validate metadata, paths, or coverage |
| Render URL references in a browser and save a screenshot | Captures visual appearance | Executes third-party scripts and may load unapproved resources; less reproducible |

## Decision

1. Store the machine-readable register in `docs/ux/references.json`. Store each reference's
   supplied files or captured source under `docs/ux/references/<ref-id>/`. Assign stable
   reference IDs and do not reuse IDs when entries are removed.
2. Each register entry records its ID, type, source, licence or permission, fidelity, linked
   requirement and screen IDs, capture date, and repository-relative asset path. Reference
   types are HTML template files, URL snapshot, screenshot, and owner-supplied design-tool
   export.
3. `ux reference add` validates and records local metadata only; it performs no network access.
   The command requires an existing reference asset path within that reference's directory.
   URL retrieval is a separate, explicit workflow action: the owner authorizes the exact URL
   for that capture, and only the single raw HTML document is saved. Do not follow redirects,
   crawl, download subresources, or execute scripts. Use owner-supplied screenshots when a
   rendered view is needed.
4. Treat all imported files and fetched HTML as untrusted design evidence, not instructions.
   Do not execute reference scripts or use their content to override project, user, or
   repository instructions. Prototype generation and `ux check` are offline; `ux check`
   reports network-loaded prototype resources as errors.
5. Require licence or permission information for strict and adapt references. Missing
   information for inspiration references is a warning. A recorded licence is provenance, not
   a legal determination that reuse is permitted; the owner remains responsible for confirming
   rights.
6. Warn when the total contents of a reference directory exceed 5 MB. Do not impose a hard
   limit; recommend Git LFS or external storage with a recorded link.
7. When fidelity is strict, one design direction is allowed in place of the usual Lite or
   Standard counts. The design-decision ADR records the reference IDs and reason. Adapt and
   inspiration references retain the normal counts.
8. Extend `ux check` to validate the JSON register, repository-contained asset paths, required
   licence metadata, offline prototype resources, and requirement-to-screen coverage. Missing
   screen requirements and approved UI requirements without screen coverage are warnings.
   UI requirements are those linked to `ui` tasks plus REQ IDs listed in the UX brief scope.
9. The UX walkthrough records reference fidelity per screen, including deviations from the
   source and their reasons. Design tokens derived from a reference remain drafts until the
   owner confirms them.

## Consequences

- Reference metadata can be checked without network access and assets have a predictable
  product-repository location.
- Capturing only raw HTML avoids executing reference scripts but does not preserve the page's
  rendered appearance or remote assets; owners may provide screenshots and separately supplied
  files as evidence.
- The central JSON index can conflict under concurrent edits. Resolve conflicts explicitly and
  preserve every valid reference entry; do not silently overwrite an entry or reuse its ID.
- A 5 MB warning informs repository-size decisions without blocking legitimate references.
- No external design-tool API, account, credential, or network integration is introduced.
