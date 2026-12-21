# ADR-007: Risk-based verification and synthetic sample projects

Status: Proposed (G2 pending) · Date: 2026-12-07 · Requirements: REQ-036–REQ-037

## Context

Requiring a full temporary product walkthrough for every framework change delays low-risk
changes that are adequately covered by automated checks. Assistant-facing workflow changes do
need interactive evidence, but can be tested against a small sample project at the relevant
phase. CR-008 was approved by ScalableParimal on 2026-12-07 and adds three verification tiers
and a reusable synthetic fixture.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Require a full walkthrough for every change | One consistent end-to-end scenario | Delays low-risk changes and repeats unrelated product work |
| Select a tier using objective impact rules and record the evidence | Matches verification effort to risk while preserving traceability | Requires explicit rationale and owner review |
| Reuse a synthetic sample project for targeted walkthroughs | Starts at the workflow phase under test and is repeatable | Synthetic state could be confused with real approvals without clear safeguards |

## Decision

1. Define T1 Automated for changes covered by automated checks that do not alter assistant-facing
   instructions; T2 Targeted walkthrough for assistant-facing instruction changes; and T3 Full
   walkthrough for lifecycle phase or gate changes, approval-semantics changes, or owner choice.
2. Record the proposed tier, rationale, and evidence in each new CR and in test and review
   reports. The owner accepts the tier. A tier below its rule requires explicit, recorded owner
   risk acceptance.
3. Generate targeted-walkthrough projects only in an empty destination outside the framework
   repository and any existing SDLC project. Do not modify the invoking project's tracker.
4. Mark fixture gate records `synthetic` and use `sample-fixture` as the fixture label. Display
   the synthetic status in `status` and `validate`; never present these records as human
   approvals or use them to satisfy gates in another project.
5. Keep existing human approval gates and evidence requirements unchanged. A fixture is test
   data, not a bypass around G1–G4.

## Consequences

- T1 changes can be verified without a product walkthrough; T2 walkthroughs are limited to
  affected workflows and their next gate.
- Full lifecycle walkthroughs remain available for major lifecycle changes or owner choice.
- Sample generation must have strict destination validation and tests for tracker isolation,
  synthetic labeling, and reproducibility.
- Implementation planning follows G1 and G2 re-approval, then G3 approval; no production code
  or fixture implementation is authorized by this decision alone.

## CR-030 accepted G2 decision addendum (2026-12-21)

In Autonomous, only tasks explicitly preclassified in the approved G3 plan under strict,
project-specific task-type and repository-path allowlists may skip individual review. Exclude
security, authentication, dependency, schema, interface, UI, infrastructure, network,
credential, production and cross-component work. Unknown classifications and any scope drift
fail closed to human review. Completion without an individual review prompt additionally
requires complete requirement links, a documentation outcome, all required checks passing and
task evidence. No task classification or evidence can bypass G1–G4, risk acceptance or
deployment approval. This CR-030 design addendum was accepted at G2 on 2026-12-21;
implementation still requires fresh G3 approval.
