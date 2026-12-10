# Workflow: start (orchestrator)

Use this workflow when the user opens the project, says "start", or is unsure what to do next.

## Steps

For projects with a user interface, offer the optional [UX workflow](ux.md) after G1.
Do not enable it without the owner's choice or block the normal lifecycle when it is off.

1. Run `python sdlc/tools/sdlc.py status`.
2. **If no project exists:**
   1. List the files in `requirements/`. If it is empty, ask the user to add their requirement
      document (any text, Markdown, or exported Word/PDF text). You may also offer to capture
      the requirements conversationally into `requirements/brief.md`.
   2. Ask for the project name. Suggest one based on the document.
   3. Run `python sdlc/tools/sdlc.py init --name "<name>"`. It auto-detects files in `requirements/`.
   4. Continue with [intake.md](intake.md).
3. **If a project exists:** show a summary covering the phase, mode, gates, open tasks,
   pending approvals, and the **Next** recommendation.
   - If the mode is `brownfield` and the initial G1 has not been approved, do not show the normal
     menu yet. If G1 is pending, tell the owner the exact human approval command from **Next** and
     stop; never run it. Otherwise load and follow [adopt.md](adopt.md) to prepare the adoption
     report and initial G1 package.
   - If the mode is `greenfield` (including legacy projects with no stored mode), or the
     brownfield project's initial G1 is approved, offer the menu below and wait for a choice:

```
What would you like to do?
 1. Continue: <Next recommendation>
 2. Develop   – implement the next planned task         (/sdlc-implement)
 3. Change    – new or changed requirement              (/sdlc-change)
 4. Fix       – report or fix a defect                  (/sdlc-fix)
 5. Test      – plan or run tests, produce a report     (/sdlc-test)
 6. Review    – code/design/release review              (/sdlc-review)
 7. Deploy    – prepare and run an approved deployment  (/sdlc-deploy)
 8. Manage    – status report, risks, plan update       (/sdlc-status)
 9. Documents – BRD, business case, user guide, etc.    (/sdlc-docs)
```

4. Load the chosen workflow file and follow it.
