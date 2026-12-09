import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import install  # noqa: E402


class InstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.target = Path(self.tmp.name) / "new-repo"

    def tearDown(self):
        self.tmp.cleanup()

    def run_install(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(out):
            code = install.main([str(self.target), *argv])
        self.out = out.getvalue()
        return code

    def test_installs_into_empty_repo_with_requirements_and_init(self):
        spec = Path(self.tmp.name) / "spec.md"
        spec.write_text("# Spec\n", encoding="utf-8")
        self.assertEqual(self.run_install("--requirements", str(spec), "--name", "Demo"), 0, self.out)
        for rel in (
            "AGENTS.md",
            ".github/prompts/sdlc-start.prompt.md",
            ".github/prompts/sdlc-security.prompt.md",
            ".github/workflows/sdlc-governance.yml",
            ".github/workflows/security-scan.yml",
            "security/README.md",
            "security/security-profile.yml",
            "security/requirements.txt",
            "security/test-requirements.txt",
            "security/fixtures/scanner-outputs.json",
            "security/schemas/README.md",
            "security/schemas/LICENSE-APACHE-2.0",
            "security/schemas/sarif-schema-2.1.0.json",
            "security/schemas/bom-1.6.schema.json",
            "security/schemas/spdx.schema.json",
            "security/schemas/jsf-0.82.schema.json",
            "sdlc/tools/sdlc.py",
            "sdlc/workflows/intake.md",
            "requirements/spec.md",
            ".sdlc/project.json",
        ):
            self.assertTrue((self.target / rel).is_file(), rel)
        self.assertFalse(list(self.target.rglob("__pycache__")))
        self.assertIn("requirements/spec.md", (self.target / ".sdlc" / "project.json").read_text())

    def test_req_044_installs_template_without_activating_product_instructions(self):
        self.assertEqual(self.run_install(), 0, self.out)
        self.assertTrue((self.target / "sdlc/templates/product-instructions.md").is_file())
        self.assertFalse((self.target / ".github/instructions").exists())

    def test_req_044_force_upgrade_preserves_product_instructions(self):
        self.assertEqual(self.run_install(), 0, self.out)
        instructions = self.target / ".github" / "instructions"
        instructions.mkdir(parents=True)
        product = instructions / "product.instructions.md"
        frontend = instructions / "frontend.instructions.md"
        product.write_text("Project-owned product rules\n", encoding="utf-8")
        frontend.write_text("Project-owned frontend rules\n", encoding="utf-8")

        template = self.target / "sdlc" / "templates" / "product-instructions.md"
        template.write_text("Outdated framework template\n", encoding="utf-8")
        self.assertEqual(self.run_install("--force"), 0, self.out)

        self.assertIn("updated  sdlc/templates/product-instructions.md", self.out)
        self.assertEqual(product.read_text(encoding="utf-8"), "Project-owned product rules\n")
        self.assertEqual(frontend.read_text(encoding="utf-8"), "Project-owned frontend rules\n")
        self.assertEqual(
            template.read_bytes(),
            (install.SOURCE / "sdlc" / "templates" / "product-instructions.md").read_bytes(),
        )

    def test_rerun_preserves_local_edits_unless_forced(self):
        self.assertEqual(self.run_install(), 0, self.out)
        (self.target / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
        agents = self.target / "AGENTS.md"
        agents.write_text("my rules\n", encoding="utf-8")

        self.assertEqual(self.run_install(), 1)
        self.assertIn("skipped  AGENTS.md", self.out)
        self.assertEqual(agents.read_text(encoding="utf-8"), "my rules\n")
        gitignore = (self.target / ".gitignore").read_text(encoding="utf-8")
        self.assertTrue(gitignore.startswith("node_modules/\n"))
        self.assertIn("__pycache__/", gitignore)
        self.assertIn("security-output/", gitignore)

        self.assertEqual(self.run_install("--force"), 0, self.out)
        self.assertNotEqual(agents.read_text(encoding="utf-8"), "my rules\n")

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.run_install("--dry-run"), 0, self.out)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
