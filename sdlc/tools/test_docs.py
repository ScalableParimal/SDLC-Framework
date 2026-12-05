"""REQ-012: the framework README command table must list every Copilot prompt file."""
from __future__ import annotations

import re
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
