"""REQ-012: the framework README command table must list every Copilot prompt file."""
from __future__ import annotations

import json
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE_MARKER = "<!-- sdlc-framework:command-table"
ROW = re.compile(r"^\|\s*`(/[\w-]+)`\s*\|")


def prompt_commands(root: Path) -> set[str]:
    return {"/" + p.name[: -len(".prompt.md")] for p in (root / ".github" / "prompts").glob("*.prompt.md")}


def readme_commands(readme_text: str) -> set[str] | None:
    """Commands in the table after the marker, or None if this is not the framework README."""
    lines = readme_text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.lstrip().startswith(TABLE_MARKER)), None)
    if start is None:
        return None
    commands: set[str] = set()
    for line in lines[start + 1:]:
        if not line.startswith("|"):
            break
        match = ROW.match(line)
        if match:
            commands.add(match.group(1))
    return commands


def missing_commands(root: Path) -> list[str] | None:
    readme = root / "README.md"
    if not readme.is_file():
        return None
    listed = readme_commands(readme.read_text(encoding="utf-8"))
    if listed is None:
        return None
    return sorted(prompt_commands(root) - listed)


class ReadmeCommandTableTests(unittest.TestCase):
    def test_req_012_every_prompt_has_readme_row(self):
        missing = missing_commands(ROOT)
        if missing is None:
            # Installed product repos get sdlc/ but keep their own README.
            self.skipTest("README.md has no framework command-table marker")
        self.assertEqual(
            missing, [],
            f"README.md command table is missing: {', '.join(missing)}. "
            "Add a row for each command (see 'Developing the framework').",
        )

    def test_req_012_missing_row_is_reported_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prompts = root / ".github" / "prompts"
            prompts.mkdir(parents=True)
            for name in ("sdlc-start", "sdlc-security"):
                (prompts / f"{name}.prompt.md").write_text("x", encoding="utf-8")
            (root / "README.md").write_text(
                f"{TABLE_MARKER} -->\n| Command | Use it to |\n|---|---|\n| `/sdlc-start` | Start |\n\n"
                "Later prose mentioning `/sdlc-security` does not count.\n",
                encoding="utf-8",
            )
            self.assertEqual(missing_commands(root), ["/sdlc-security"])


class ProductDocumentationReferenceTests(unittest.TestCase):
    def test_req_069_current_baseline_and_adr_references(self):
        sys.path.insert(0, str(ROOT / "sdlc" / "tools"))
        from sdlc import Store, latest_baseline_id

        store = Store(ROOT)
        store.load_all()
        baseline = latest_baseline_id(store)
        self.assertIsNotNone(baseline)
        decisions = (ROOT / "docs" / "adr").glob("ADR-*-*.md")
        latest_adr = max(
            (path.stem.split("-", 2)[1] for path in decisions), key=int
        )
        handover = (ROOT / "docs" / "business" / "client-handover.md").read_text(
            encoding="utf-8"
        )
        developer = (ROOT / "docs" / "technical" / "developer-guide.md").read_text(
            encoding="utf-8"
        )
        for document, prefix, reference in (
            (handover, "| Requirements and approved baselines |", f"(latest {baseline})"),
            (handover, "| Requirements and approved baselines |", f"G1 approved ({baseline})"),
            (handover, "| Architecture and decisions |", f"–ADR-{latest_adr})"),
            (developer, "Decisions:", f" to ADR-{latest_adr})"),
            (developer, "| Tracker CLI |", "ADR-020"),
        ):
            with self.subTest(section=prefix, reference=reference):
                line = next((line for line in document.splitlines() if line.startswith(prefix)), "")
                self.assertIn(reference, line)


class AutonomyDocumentationTests(unittest.TestCase):
    def test_req_072_auto_approval_guidance_uses_exact_workspace_allowlist(self):
        expected = [
            "python sdlc/tools/sdlc.py status",
            "python sdlc/tools/sdlc.py task list",
            "python sdlc/tools/sdlc.py trace",
            "python sdlc/tools/sdlc.py validate",
            "git status",
        ]
        instructions = (ROOT / ".github" / "instructions" / "product.instructions.md").read_text(
            encoding="utf-8"
        )
        section = instructions.split("- Limit VS Code auto-approval guidance to ", 1)[1].split(
            "\n- ", 1
        )[0]
        self.assertEqual(re.findall(r"`([^`]+)`", section), expected)
        self.assertIn("workspace scope is enforceable", section)
        self.assertIn("shell chains", section)
        for relative in (
            "README.md",
            "sdlc/workflows/implement.md",
            "docs/business/user-guide.md",
            "docs/technical/developer-guide.md",
        ):
            content = (ROOT / relative).read_text(encoding="utf-8")
            with self.subTest(path=relative):
                for command in expected:
                    self.assertIn(f"`{command}`", content)


class BrownfieldStartWorkflowTests(unittest.TestCase):
    def test_req_046_start_routes_brownfield_initial_g1_before_normal_menu(self):
        workflow = (ROOT / "sdlc" / "workflows" / "start.md").read_text(encoding="utf-8")
        self.assertIn("mode is `brownfield`", workflow)
        self.assertIn("initial G1 has not been approved", workflow)
        self.assertIn("[adopt.md](adopt.md)", workflow)
        self.assertIn("If G1 is pending", workflow)
        self.assertIn("never run it", workflow)


class SupersessionWorkflowTests(unittest.TestCase):
    def test_req_070_workflow_supersession_example_matches_cli(self):
        sys.path.insert(0, str(ROOT / "sdlc" / "tools"))
        from sdlc import build_parser, cmd_deploy_supersede

        workflow = (ROOT / "sdlc" / "workflows" / "deploy.md").read_text(encoding="utf-8")
        example = next(line for line in workflow.splitlines()
                       if line.startswith("python sdlc/tools/sdlc.py deploy supersede "))
        args = build_parser().parse_args(shlex.split(example)[2:])
        self.assertIs(args.func, cmd_deploy_supersede)
        self.assertEqual((args.id, args.replacement, args.by, args.reason),
                         ("<source-id>", "<replacement-id>", "<name>", "<reason>"))


class UxPrototypeTests(unittest.TestCase):
    def test_req_043_ux_brief_offers_the_owner_the_approved_practice_set(self):
        brief = (ROOT / "sdlc" / "templates" / "ux-brief.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| P(\d+) \| [^|\n]+ \| (Default|Opt-in) \|", brief, re.MULTILINE)
        self.assertEqual([int(index) for index, _ in rows], list(range(1, 17)))
        self.assertEqual({int(index) for index, choice in rows if choice == "Default"},
                         {1, 2, 7, 10, 14})

    def test_req_056_ux_workflow_and_templates_cover_reference_intake(self):
        workflow = (ROOT / "sdlc" / "workflows" / "ux.md").read_text(encoding="utf-8")
        brief = (ROOT / "sdlc" / "templates" / "ux-brief.md").read_text(encoding="utf-8")
        specification = (ROOT / "sdlc" / "templates" / "ux-spec.md").read_text(encoding="utf-8")
        validation = (ROOT / "sdlc" / "templates" / "ux-validation.md").read_text(encoding="utf-8")

        self.assertIn("authorizes that exact URL", workflow)
        self.assertIn("do not follow redirects, crawl, fetch subresources or execute scripts", workflow)
        self.assertIn("a single direction may be used instead", workflow)
        self.assertIn("draft tokens until the owner confirms them", workflow)
        self.assertIn("Reference designs", brief)
        self.assertIn("python sdlc/tools/sdlc.py ux reference add", brief)
        self.assertIn("Reference IDs / fidelity", specification)
        self.assertIn("## Reference fidelity", validation)
        self.assertIn("deviations from the source", validation)

    def test_req_056_product_instructions_capture_reference_design_constraints(self):
        instructions = (ROOT / ".github" / "instructions" / "product.instructions.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("one design direction is allowed", instructions)
        self.assertRegex(instructions, r"Derived tokens\s+remain drafts until owner confirmation")
        self.assertIn("per-screen fidelity", instructions)
        self.assertIn("owner authorizes that exact URL", instructions)
        self.assertIn("folders over 5 MB", instructions)

    def test_req_056_readme_and_changelog_document_reference_workflow(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("ux reference add", readme)
        self.assertIn("only the authorized page's raw HTML", readme)
        self.assertIn("one design direction", readme)
        self.assertIn("Tokens derived from references remain drafts", readme)
        self.assertIn("strict references may use one design direction", changelog)

    def test_req_039_sample_prototype_passes_local_ux_checks(self):
        sys.path.insert(0, str(ROOT / "sdlc" / "tools"))
        from ux_check import check_ux

        errors, warnings = check_ux(ROOT / "docs" / "test" / "fixtures" / "ux-lite")
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_req_041_ux_check_accepts_fixture_root_without_tracker_state(self):
        fixture = ROOT / "docs" / "test" / "fixtures" / "ux-lite"
        result = subprocess.run(
            [sys.executable, str(ROOT / "sdlc" / "tools" / "sdlc.py"),
             "--root", str(fixture), "ux", "check"],
            check=False, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("0 error(s), 0 warning(s)", result.stdout)

    def test_req_039_starter_journey_links_work_without_a_server(self):
        class PrototypeLinks(HTMLParser):
            def __init__(self):
                super().__init__()
                self.ids = set()
                self.links = []

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if "id" in attrs:
                    self.ids.add(attrs["id"])
                if tag in ("a", "link") and "href" in attrs:
                    self.links.append(attrs["href"])

        starter = ROOT / "sdlc" / "templates" / "ux"
        parser = PrototypeLinks()
        parser.feed((starter / "index.html").read_text(encoding="utf-8"))
        self.assertGreaterEqual(sum(url.startswith("#") for url in parser.links), 2)
        for url in parser.links:
            with self.subTest(url=url):
                if url.startswith("#"):
                    self.assertIn(url[1:], parser.ids)
                else:
                    self.assertTrue((starter / url).is_file())
        tokens = json.loads((starter / "design-tokens.json").read_text(encoding="utf-8"))
        for pair in tokens["contrast"]:
            self.assertIn(pair["foreground"], tokens["colors"])
            self.assertIn(pair["background"], tokens["colors"])


class SrsDocumentGuidanceTests(unittest.TestCase):
    def test_req_032_template_and_workflows_keep_gate_status_out_of_srs_header(self):
        template = (ROOT / "sdlc" / "templates" / "srs.md").read_text(encoding="utf-8")
        header = template.split("##", 1)[0]
        self.assertNotRegex(header, re.compile(r"\b(?:approved|pending|baselined)\b", re.IGNORECASE))
        self.assertIn("Status at submission", template)

        for workflow_name in ("intake.md", "change.md"):
            workflow = (ROOT / "sdlc" / "workflows" / workflow_name).read_text(encoding="utf-8")
            self.assertIn("SRS header", workflow)
            self.assertIn("approval", workflow.casefold())
            self.assertIn("status", workflow.casefold())

    def test_req_035_srs_template_groups_both_requirement_tables_by_area(self):
        template = (ROOT / "sdlc" / "templates" / "srs.md").read_text(encoding="utf-8")
        functional = template.split("## 6. Functional requirements", 1)[1].split(
            "## 7. Quality attributes", 1
        )[0]
        quality = template.split("## 7. Quality attributes", 1)[1].split("## 8. Constraints", 1)[0]
        self.assertIn("### <Area>", functional)
        self.assertIn("### <Area>", quality)
        self.assertIn("General", functional)
        self.assertIn("General", quality)


class VerificationTierGuidanceTests(unittest.TestCase):
    def test_req_036_policy_and_reporting_templates_define_verification_tiers(self):
        policy = (ROOT / "sdlc" / "core" / "verification-tiers.md").read_text(encoding="utf-8")
        for tier in ("T1 — Automated", "T2 — Targeted walkthrough", "T3 — Full walkthrough"):
            self.assertIn(tier, policy)
        self.assertIn("does not alter assistant-facing instructions", policy)
        self.assertIn("adds, removes, or reorders a lifecycle phase or gate", policy)
        self.assertIn("explicit risk acceptance", policy)

        for template_name in ("change-request.md", "test-plan.md", "review-report.md"):
            with self.subTest(template=template_name):
                template = (ROOT / "sdlc" / "templates" / template_name).read_text(encoding="utf-8")
                self.assertIn("Verification tier", template)

    def test_req_036_workflows_require_tier_rationale_and_owner_risk_acceptance(self):
        expectations = {
            "change.md": ("select a proposed verification tier", "owner explicitly accepts and records the risk"),
            "test.md": ("Record the tier, rationale, and evidence", "owner's explicit, recorded risk"),
            "review.md": ("check the tier and rationale", "owner explicitly recorded risk acceptance"),
        }
        for workflow_name, phrases in expectations.items():
            with self.subTest(workflow=workflow_name):
                workflow = (ROOT / "sdlc" / "workflows" / workflow_name).read_text(encoding="utf-8")
                for phrase in phrases:
                    self.assertIn(phrase, workflow)


class ApicmWorkflowIntegrationTests(unittest.TestCase):
    WORKFLOWS = (
        "adopt.md",
        "change.md",
        "fix.md",
        "implement.md",
        "test.md",
        "review.md",
    )

    def test_req_071_workflows_share_opt_in_context_and_fallback_guidance(self):
        for workflow_name in self.WORKFLOWS:
            with self.subTest(workflow=workflow_name):
                workflow = (ROOT / "sdlc" / "workflows" / workflow_name).read_text(
                       encoding="utf-8"
                )
                self.assertIn("[shared APICM context procedure](apicm-context.md)", workflow)

        procedure = (ROOT / "sdlc" / "workflows" / "apicm-context.md").read_text(
            encoding="utf-8"
        )
        procedure = " ".join(procedure.split())
        for phrase in (
            "apicm status",
            "apicm context --task",
            "apicm impact --task T-123",
            "apicm refresh",
            "proposal list",
            "If APICM is disabled",
            "empty result is never proof of zero impact",
            "Do not accept or reject proposals for the owner",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, procedure)

    def test_req_071_hosted_freshness_report_is_opt_in_and_non_failing(self):
        workflow = (ROOT / ".github" / "workflows" / "sdlc-governance.yml").read_text(
            encoding="utf-8"
        )
        advisory = workflow.split("      - name: APICM freshness advisory\n", 1)[1]
        advisory = advisory.split("\n      - name:", 1)[0]
        self.assertIn("continue-on-error: true", advisory)
        self.assertIn("if: always() && hashFiles('.sdlc/project.json') != ''", advisory)
        self.assertIn('if [ "$apicm_status" = "APICM: enabled" ]; then', advisory)
        self.assertIn("python sdlc/tools/sdlc.py apicm report", advisory)
        self.assertLess(
            advisory.index('if [ "$apicm_status" = "APICM: enabled" ]; then'),
            advisory.index("python sdlc/tools/sdlc.py apicm report"),
        )


class RequiredProjectSyncGuidanceTests(unittest.TestCase):
    WORKFLOWS = (
        "plan.md",
        "implement.md",
        "change.md",
        "fix.md",
        "test.md",
        "review.md",
        "deploy.md",
        "status.md",
    )

    def test_req_038_workflows_require_confirmed_sync_and_track_pending_work(self):
        for workflow_name in self.WORKFLOWS:
            with self.subTest(workflow=workflow_name):
                workflow = (ROOT / "sdlc" / "workflows" / workflow_name).read_text(encoding="utf-8")
                self.assertIn("issues sync --dry-run", workflow)
                self.assertIn("explicit user confirmation", workflow.casefold())
                self.assertIn("record the sync as pending", workflow.casefold())

    def test_req_038_readiness_workflows_list_sync_changes_before_gate_or_deploy(self):
        for workflow_name, checkpoint in (
            ("review.md", "before requesting G4"),
            ("deploy.md", "before `deploy request`"),
        ):
            with self.subTest(workflow=workflow_name):
                workflow = (ROOT / "sdlc" / "workflows" / workflow_name).read_text(encoding="utf-8").casefold()
                self.assertIn(checkpoint.casefold(), workflow)
                self.assertIn("outstanding", workflow)
                for change in ("created", "updated", "closed", "reopened", "linked"):
                    self.assertIn(change, workflow)

    def test_req_038_agent_rules_require_sync_and_surface_pending_state(self):
        guidance = (ROOT / "AGENTS.md").read_text(encoding="utf-8").casefold()
        self.assertIn("issues sync --dry-run", guidance)
        self.assertIn("explicit user confirmation", guidance)
        self.assertIn("record the sync as pending", guidance)


if __name__ == "__main__":
    unittest.main()
