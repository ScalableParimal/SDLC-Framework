# Workflow: business documents

1. Ask which document is needed, who the audience is, and the tone, length, and format:

| Document | Template | Output |
|---|---|---|
| Business Requirements Document (BRD) | [`brd.md`](../templates/brd.md) | `docs/business/brd.md` |
| Business case / ROI | [`business-case.md`](../templates/business-case.md) | `docs/business/business-case.md` |
| User guide | [`user-guide.md`](../templates/user-guide.md) | `docs/business/user-guide.md` |
| Stakeholder update | [`status-report.md`](../templates/status-report.md) (executive tone) | `docs/business/update-<date>.md` |
| Release notes | [`release-notes.md`](../templates/release-notes.md) | `docs/release/release-notes-<ver>.md` |
| Other (SOW, runbook, training material, etc.) | Agree on an outline with the user first | `docs/business/<name>.md` |

2. Build the document only from project sources: the SRS, ADRs, plan, test and review reports,
   and tracker state. Mark anything not found in those sources as **[Assumption]**, or as
   **[Input needed]** for figures such as costs and benefits. Never invent numbers.
3. Draft, then ask for feedback on structure and key messages before polishing.
4. If the user needs Word or PDF output, keep Markdown as the source and suggest an
   export command (for example, `pandoc docs/business/brd.md -o brd.docx`). Run it only if pandoc
   is installed and the user agrees.
