# BUG-002: Project sync fails when the owner is a personal account

Severity: medium
Found during 1.1.0 release validation; T-042; REQ-017

## Steps to reproduce

With `gh` authorized for Projects, run `python sdlc/tools/sdlc.py issues sync --dry-run --repo ScalableParimal/SDLC-Framework --project ScalableParimal/5`.

## Expected vs actual

Expected: Preview issue and Project changes for the accessible personal Project.
Actual: The preview exits 2 with `Could not resolve to an Organization with the login of 'ScalableParimal'` before planning Project changes. No GitHub writes occurred.

## Evidence

A direct read-only `user` query returned Project #5. A read-only `repositoryOwner` query with `User` and `Organization` fragments also returned Project #5.

## Root cause and fix

The original query resolved the same login as both an organization and a user.
GitHub returned an error for the organization lookup and `gh` failed the whole request.
The query now resolves one `repositoryOwner` and requests Project fields for its actual type.

## Regression test

`test_req_017_previews_user_owned_project_without_mutation` failed before the fix and passed afterward.
The 14 issue sync tests and all 115 SDLC tests passed. The live dry run now reads Project #5 but
stops on a separate built-in `Milestone` field type mismatch. No GitHub writes occurred.
