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
        for rel in ("AGENTS.md", ".github/prompts/sdlc-start.prompt.md", ".github/workflows/sdlc-governance.yml",
                    "sdlc/tools/sdlc.py", "sdlc/workflows/intake.md", "requirements/spec.md", ".sdlc/project.json"):
            self.assertTrue((self.target / rel).is_file(), rel)
        self.assertFalse(list(self.target.rglob("__pycache__")))
        self.assertIn("requirements/spec.md", (self.target / ".sdlc" / "project.json").read_text())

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

        self.assertEqual(self.run_install("--force"), 0, self.out)
        self.assertNotEqual(agents.read_text(encoding="utf-8"), "my rules\n")

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.run_install("--dry-run"), 0, self.out)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
