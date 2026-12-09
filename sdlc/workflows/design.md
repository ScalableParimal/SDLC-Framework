# Workflow: design (G2)

For opted-in UI surfaces, coordinate with the [UX workflow](ux.md). Record the chosen
frontend stack and design-system constraints in the architecture evidence. The brief
may start after G1, but review the stack alignment before requesting UX after G2.

Precondition: `python sdlc/tools/sdlc.py gate check G1` exits 0.

1. **Constraints first.** Confirm with the user, offering recommended defaults:
   - the language or framework
   - hosting or deployment target (local, container, cloud provider)
   - the data store
   - authentication
   - CI system
   - team skills

   Ask only about what the SRS does not already fix.
2. **Options.** For each significant decision, present 2–3 options. Give the trade-offs
   (cost, complexity, fit to non-functional requirements) and a recommendation. Let the user choose.
3. **ADRs.** Record each decision in `docs/adr/ADR-NNN-<slug>.md` using
   [`templates/adr.md`](../templates/adr.md).
4. **Architecture.** Write `docs/design/architecture.md` from
   [`templates/architecture.md`](../templates/architecture.md). Include:
   - context and container diagrams (Mermaid)
   - components mapped to REQ IDs
   - the data model
   - the API or interface outline
   - the security and threat notes
   - how each non-functional requirement is met
   - the test strategy outline
5. **Self-check.** Make sure every *must* requirement maps to at least one component. List any
   requirement the design cannot meet as a risk.
6. **Gate.** Summarize the design and ask before requesting the gate:

   ```
   python sdlc/tools/sdlc.py gate request G2 --artifact docs/design/architecture.md --summary "<style>, <stack>, <n> ADRs"
   ```

   The human approves with `gate approve G2 --by "<name>"`. Then run `phase planning` and continue
   with [plan.md](plan.md).
7. **Product-specific Copilot instructions (REQ-044).** After G2 is approved and before requesting
   G3, draft `.github/instructions/product.instructions.md` from
   [`product-instructions.md`](../templates/product-instructions.md). Include only concise rules
   grounded in the approved SRS, architecture, and ADRs; cite each rule's REQ, ADR, or architecture
   section. Do not copy entire source documents or infer decisions. Record unresolved choices in
   `docs/requirements/open-questions.md`. Keep the `Verified commands` section empty until a
   command has succeeded and its exact invocation is recorded in task evidence. Ask the owner to
   review the file and record that review in the G3 request evidence. Do not generate the file at
   onboarding.
