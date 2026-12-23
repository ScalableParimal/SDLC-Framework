import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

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

    def tree_snapshot(self):
        if not self.target.exists():
            return None
        return {
            path.relative_to(self.target).as_posix(): None if path.is_dir() else path.read_bytes()
            for path in self.target.rglob("*")
        }

    def test_req_068_reads_archive_version_and_keeps_legacy_receipt_entries(self):
        source = Path(self.tmp.name) / "framework-archive"
        version = source / install.VERSION_FILE
        version.parent.mkdir(parents=True)
        version.write_bytes(b"2.0.0-rc.1\r\n")
        (source / "AGENTS.md").write_bytes(b"Framework guidance\n")
        (source / "sdlc" / "workflow.md").write_bytes(b"New framework file\n")
        self.target.mkdir()
        (self.target / "AGENTS.md").write_bytes(b"Framework guidance\n")
        receipt_path = self.target / install.INSTALLATION_MANIFEST
        legacy = {
            "action": "added", "scope": "file", "installer_created": True,
            "framework_version": "sha256:" + "a" * 64,
            "installed_sha256": install.fingerprint(b"Framework guidance\n"),
            "prior_sha256": None,
        }
        install.write_installation_manifest(receipt_path, {
            "schema_version": 1, "entries": {"AGENTS.md": legacy},
        })
        before = self.tree_snapshot()
        with (
            patch.object(install, "SOURCE", source),
            patch.object(install, "MANIFEST", ["AGENTS.md", "sdlc"]),
        ):
            self.assertEqual(self.run_install("--dry-run"), 0, self.out)
            self.assertEqual(self.tree_snapshot(), before)
            install.apply_plan(self.target, install.plan_install(self.target))

        receipt = install.read_installation_manifest(receipt_path)
        self.assertEqual(receipt["schema_version"], 1)
        self.assertEqual(receipt["entries"]["AGENTS.md"], legacy)
        self.assertEqual((self.target / install.VERSION_FILE).read_bytes(), version.read_bytes())
        bundle = [
            (relative, install.fingerprint((source / relative).read_bytes()))
            for relative in ("AGENTS.md", "sdlc/VERSION", "sdlc/workflow.md")
        ]
        installed = receipt["entries"]["sdlc/workflow.md"]
        self.assertEqual(installed["framework_release"], "2.0.0-rc.1")
        self.assertEqual(installed["framework_version"], "sha256:" + install.fingerprint(
            json.dumps(bundle, separators=(",", ":")).encode("utf-8")
        ))

    def test_req_068_invalid_source_release_aborts_before_writes(self):
        source = Path(self.tmp.name) / "framework-archive"
        version = source / install.VERSION_FILE
        version.parent.mkdir(parents=True)
        with patch.object(install, "SOURCE", source):
            self.assertEqual(self.run_install(), 2, self.out)
            self.assertIn("Cannot read framework release", self.out)
            version.write_bytes(b"2.0.0\nnot a version\n")
            self.assertEqual(self.run_install("--dry-run"), 2, self.out)
            self.assertIn("Invalid framework release", self.out)
        self.assertFalse(self.target.exists())

    def test_req_068_upgrade_preview_preserves_conflicts_and_binds_inputs(self):
        source = Path(self.tmp.name) / "framework-archive"
        (source / "sdlc").mkdir(parents=True)
        (source / install.VERSION_FILE).write_bytes(b"2.0.0\n")
        for name in ("owned", "changed"):
            (source / "sdlc" / name).write_bytes(b"Original framework content\n")
        with patch.object(install, "SOURCE", source), patch.object(install, "MANIFEST", ["sdlc"]):
            notes = source / "docs" / "release"
            notes.mkdir(parents=True)
            (notes / "release-notes-2.0.0.md").write_bytes(b"Old upgrade notes\n")
            self.assertEqual(self.run_install(), 0, self.out)
            (source / install.VERSION_FILE).write_bytes(b"2.1.0\n")
            (notes / "release-notes-2.1.0.md").write_bytes(b"Current upgrade notes\n")
            for name in ("owned", "changed", "unowned"):
                (source / "sdlc" / name).write_bytes(b"New framework content\n")
            for name in ("changed", "unowned"):
                (self.target / "sdlc" / name).write_bytes(b"Product content\n")
            before = self.tree_snapshot()
            self.assertEqual(self.run_install("--dry-run"), 0, self.out)
            self.assertIn("updated   sdlc/owned", self.out)
            self.assertIn("conflict  sdlc/changed: installed content changed", self.out)
            self.assertIn("conflict  sdlc/unowned: ownership is unverified", self.out)
            self.assertIn("Previous release: 2.0.0 (from receipt)", self.out)
            self.assertIn("Current upgrade notes", self.out)
            self.assertNotIn("Old upgrade notes", self.out)
            self.assertEqual(self.tree_snapshot(), before)
            self.assertEqual(self.run_install("--dry-run", "--replace", "sdlc/owned"), 2, self.out)
            choices = ("--replace", "sdlc/changed")
            self.assertEqual(self.run_install("--dry-run", *choices), 0, self.out)
            self.assertIn("updated   sdlc/changed: explicit replacement of a conflict", self.out)
            digest = next(line.split()[-1] for line in self.out.splitlines() if line.startswith("Plan hash:"))
            self.assertEqual(self.run_install("--dry-run", *choices), 0, self.out)
            self.assertIn(f"Plan hash: {digest}", self.out)
            self.assertEqual(self.run_install("--force"), 2, self.out)
            self.assertIn("--force is not available", self.out)
            for path, changed in (
                (self.target / "sdlc" / "owned", b"Another product edit\n"),
                (source / "sdlc" / "owned", b"Another source edit\n"),
                (self.target / install.INSTALLATION_MANIFEST, before[install.INSTALLATION_MANIFEST] + b"\n"),
            ):
                with self.subTest(path=path):
                    original = path.read_bytes()
                    path.write_bytes(changed)
                    modified = self.tree_snapshot()
                    self.assertEqual(self.run_install("--apply-plan", digest, *choices), 2, self.out)
                    self.assertIn("Upgrade plan hash does not match", self.out)
                    self.assertEqual(self.tree_snapshot(), modified)
                    path.write_bytes(original)
            self.assertEqual(self.tree_snapshot(), before)
            with patch.object(install, "validate_upgrade", return_value=0):
                self.assertEqual(self.run_install("--apply-plan", digest, *choices), 0, self.out)
            for name in ("owned", "changed"):
                self.assertEqual((self.target / "sdlc" / name).read_bytes(), b"New framework content\n")
            self.assertEqual((self.target / "sdlc" / "unowned").read_bytes(), b"Product content\n")
            self.assertIn("Preserved conflict: sdlc/unowned", self.out)
            receipt = install.read_installation_manifest(self.target / install.INSTALLATION_MANIFEST)
            self.assertEqual(receipt["entries"]["sdlc/changed"]["framework_release"], "2.1.0")
            self.assertNotIn("sdlc/unowned", receipt["entries"])

    def test_req_068_partial_apply_reports_receipt_failure_and_remaining_paths(self):
        source = Path(self.tmp.name) / "framework-archive"
        (source / "sdlc").mkdir(parents=True)
        (source / install.VERSION_FILE).write_bytes(b"2.0.0\n")
        for name in ("x", "y"):
            (source / "sdlc" / name).write_bytes(b"Old file\n")
        with patch.object(install, "SOURCE", source), patch.object(install, "MANIFEST", ["sdlc"]):
            self.assertEqual(self.run_install(), 0, self.out)
            (source / install.VERSION_FILE).write_bytes(b"2.1.0\n")
            for name in ("x", "y"):
                (source / "sdlc" / name).write_bytes(b"New file\n")
            plan = install.plan_upgrade(self.target)
            write = install.atomic_write
            receipt_path = self.target / install.INSTALLATION_MANIFEST

            def failing_write(path, content, verify=None):
                if path == receipt_path and b'"framework_release": "2.1.0"' in content:
                    entries = json.loads(content)["entries"]
                    if entries["sdlc/x"]["framework_release"] == "2.1.0":
                        raise OSError("simulated receipt storage failure")
                write(path, content, verify)

            with (
                patch.object(install, "atomic_write", side_effect=failing_write),
                patch.object(install, "validate_upgrade") as validator,
            ):
                self.assertEqual(self.run_install("--apply-plan", plan.digest), 2, self.out)
                validator.assert_not_called()
        self.assertIn("Applied and recorded: sdlc/VERSION", self.out)
        self.assertIn("Applied without a receipt update (review required): sdlc/x", self.out)
        self.assertIn("Not applied: sdlc/y", self.out)
        self.assertIn("simulated receipt storage failure", self.out)
        self.assertEqual((self.target / "sdlc" / "x").read_bytes(), b"New file\n")
        self.assertEqual((self.target / "sdlc" / "y").read_bytes(), b"Old file\n")
        entries = install.read_installation_manifest(receipt_path)["entries"]
        self.assertEqual(entries[install.VERSION_FILE]["framework_release"], "2.1.0")
        self.assertEqual(entries["sdlc/x"]["framework_release"], "2.0.0")

    def test_req_068_explicit_upgrade_without_metadata_leaves_release_unknown(self):
        source = Path(self.tmp.name) / "framework-archive"
        (source / "sdlc").mkdir(parents=True)
        (source / install.VERSION_FILE).write_bytes(b"2.0.0\n")
        (source / "sdlc" / "workflow.md").write_bytes(b"New source file\n")
        (self.target / "sdlc").mkdir(parents=True)
        (self.target / "sdlc" / "workflow.md").write_bytes(b"Legacy file\n")
        before = self.tree_snapshot()
        with patch.object(install, "SOURCE", source), patch.object(install, "MANIFEST", ["sdlc"]):
            self.assertEqual(self.run_install("--upgrade", "--dry-run"), 0, self.out)
        self.assertIn("Previous release: unknown", self.out)
        self.assertIn("Release notes for 2.0.0: not available", self.out)
        self.assertIn("conflict  sdlc/workflow.md: ownership is unverified", self.out)
        self.assertEqual(self.tree_snapshot(), before)

    def test_req_068_prunes_only_verified_obsolete_content_with_opt_in(self):
        source = Path(self.tmp.name) / "framework-archive"
        (source / "sdlc").mkdir(parents=True)
        (source / install.VERSION_FILE).write_bytes(b"2.0.0\n")
        (source / "AGENTS.md").write_bytes(b"Framework instructions\n")
        for name in ("retired", "modified", "preexisting"):
            (source / "sdlc" / name).write_bytes(b"Framework file\n")
        (self.target / "sdlc").mkdir(parents=True)
        (self.target / "sdlc" / "preexisting").write_bytes(b"Original product file\n")
        (self.target / "sdlc" / "unowned").write_bytes(b"Unowned product file\n")
        agents = self.target / "AGENTS.md"
        agents.write_bytes(b"Product instruction\r\n")
        with patch.object(install, "SOURCE", source):
            with patch.object(install, "MANIFEST", ["AGENTS.md", "sdlc"]):
                self.assertEqual(self.run_install("--adopt", "--force"), 0, self.out)
            (self.target / "sdlc" / "modified").write_bytes(b"Local change\n")
            agents.write_bytes(agents.read_bytes() + b"Product suffix\n")
            original = self.tree_snapshot()
            with (
                patch.object(install, "MANIFEST", [install.VERSION_FILE]),
                patch.object(install, "validate_upgrade", return_value=0),
            ):
                default = install.plan_upgrade(self.target, adopt=True)
                self.assertEqual(self.run_install("--adopt", "--apply-plan", default.digest), 0, self.out)
                self.assertEqual(self.tree_snapshot(), original)
                selected = install.plan_upgrade(self.target, adopt=True, prune_obsolete=True)
                self.assertEqual(self.run_install("--adopt", "--prune-obsolete", "--dry-run"), 0, self.out)
                self.assertIn("removed   sdlc/retired", self.out)
                self.assertIn("pruned    AGENTS.md", self.out)
                self.assertIn("obsolete  sdlc/modified", self.out)
                self.assertIn("obsolete  sdlc/preexisting", self.out)
                self.assertEqual(self.tree_snapshot(), original)
                self.assertEqual(self.run_install("--adopt", "--apply-plan", selected.digest), 2, self.out)
                self.assertEqual(self.tree_snapshot(), original)
                self.assertEqual(self.run_install(
                    "--adopt", "--prune-obsolete", "--apply-plan", selected.digest,
                ), 0, self.out)
        self.assertFalse((self.target / "sdlc" / "retired").exists())
        self.assertEqual(agents.read_bytes(), b"Product instruction\r\n\r\nProduct suffix\n")
        for name in ("modified", "preexisting", "unowned"):
            relative = f"sdlc/{name}"
            self.assertEqual((self.target / relative).read_bytes(), original[relative])
        receipt = install.read_installation_manifest(self.target / install.INSTALLATION_MANIFEST)
        self.assertNotIn("sdlc/retired", receipt["entries"])
        self.assertNotIn("AGENTS.md", receipt["entries"])
        self.assertIn("sdlc/modified", receipt["entries"])

    def test_req_068_trusted_validation_does_not_run_target_scripts_or_roll_back(self):
        source = Path(self.tmp.name) / "framework-archive"
        tools = source / "sdlc" / "tools"
        tools.mkdir(parents=True)
        for name in ("sdlc.py", "security_policy.py", "security_profile.py"):
            shutil.copyfile(install.SOURCE / "sdlc" / "tools" / name, tools / name)
        package = install.SOURCE / "sdlc" / "tools" / "sdlc_cli"
        shutil.copytree(package, tools / "sdlc_cli", ignore=shutil.ignore_patterns("__pycache__"))
        (source / install.VERSION_FILE).write_bytes(b"2.0.0\n")
        command = [sys.executable, str(tools / "sdlc.py"), "--root", str(self.target)]
        subprocess.run([*command, "init", "--name", "Validation fixture"], check=True, capture_output=True)
        sentinel = self.target / "unexpected-execution"
        canary = f"from pathlib import Path\nPath({str(sentinel)!r}).touch()\n"
        platform = {"win32": "windows", "darwin": "darwin"}.get(sys.platform, "linux")
        subprocess.run([
            *command, "verify", "add", "canary", "--kind", "test",
            "--argv", platform, json.dumps([sys.executable, "-c", canary]), "--effect", "repository-write",
        ], check=True, capture_output=True)
        local_validator = self.target / "sdlc" / "tools" / "sdlc.py"
        local_validator.parent.mkdir(parents=True)
        local_validator.write_text(canary, encoding="utf-8")
        state = self.target / ".sdlc"

        with patch.object(install, "SOURCE", source), patch.object(install, "MANIFEST", [install.VERSION_FILE]):
            plan = install.plan_upgrade(self.target)
            self.assertEqual(self.run_install("--apply-plan", plan.digest), 0, self.out)
            self.assertIn("Post-upgrade validation finished (exit 0", self.out)
            (state / "verification-commands.json").write_bytes(b'{"schema_version": 999}')
            (source / install.VERSION_FILE).write_bytes(b"2.1.0\n")
            plan = install.plan_upgrade(self.target)
            self.assertEqual(self.run_install("--apply-plan", plan.digest), 1, self.out)
        self.assertIn("Applied and recorded 1 reviewed file change(s).", self.out)
        self.assertIn("Post-upgrade validation failed (exit 1)", self.out)
        self.assertIn("not rolled back", self.out)
        self.assertEqual((self.target / install.VERSION_FILE).read_bytes(), b"2.1.0\n")
        self.assertEqual((state / "verification-commands.json").read_bytes(), b'{"schema_version": 999}')
        self.assertEqual(local_validator.read_text(encoding="utf-8"), canary)
        self.assertFalse(sentinel.exists())

    def test_req_068_upgrade_rejects_unsafe_selections_and_preserves_ambiguous_paths(self):
        source = Path(self.tmp.name) / "framework-archive"
        (source / "sdlc").mkdir(parents=True)
        (source / install.VERSION_FILE).write_bytes(b"2.0.0\n")
        (source / "AGENTS.md").write_bytes(b"New framework guidance\n")
        (source / "sdlc" / "example").write_bytes(b"New framework file\n")
        (self.target / "sdlc" / "example").mkdir(parents=True)
        malformed = self.target / "AGENTS.md"
        malformed.write_text(f"Owner rules\n{install.MARKER_BEGIN}\nNo closing marker\n", encoding="utf-8")
        before = self.tree_snapshot()
        options = ("--upgrade", "--adopt", "--dry-run")
        with patch.object(install, "SOURCE", source), patch.object(install, "MANIFEST", ["AGENTS.md", "sdlc"]):
            self.assertEqual(self.run_install(*options), 0, self.out)
            self.assertIn("conflict  AGENTS.md", self.out)
            self.assertIn("conflict  sdlc/example: destination is not a regular file", self.out)
            for path in ("../outside", "sdlc/../AGENTS.md", ".sdlc/project.json", "AGENTS.md", "sdlc/example"):
                with self.subTest(path=path):
                    self.assertEqual(self.run_install(*options, "--replace", path), 2, self.out)
                    self.assertIn("--replace", self.out)
            self.assertEqual(self.tree_snapshot(), before)

    def test_req_065_receipt_records_only_applied_framework_changes(self):
        workflows = self.target / ".github" / "workflows"
        workflows.mkdir(parents=True)
        identical = workflows / "sdlc-governance.yml"
        identical.write_bytes((install.SOURCE / ".github" / "workflows" / identical.name).read_bytes())
        collision = workflows / "security-scan.yml"
        collision.write_bytes(b"Product workflow\n")
        document = Path(self.tmp.name) / "product.md"
        document.write_bytes(b"Product requirements\n")

        self.assertEqual(self.run_install("--requirements", str(document)), 1, self.out)
        path = self.target / install.INSTALLATION_MANIFEST
        receipt = json.loads(path.read_bytes())
        self.assertEqual(receipt["schema_version"], 1)
        entries = receipt["entries"]
        for relative in (
            ".github/workflows/sdlc-governance.yml",
            ".github/workflows/security-scan.yml",
            "requirements/product.md",
        ):
            self.assertNotIn(relative, entries)
        installed = entries["AGENTS.md"]
        self.assertEqual(installed["action"], "added")
        self.assertTrue(installed["installer_created"])
        self.assertIsNone(installed["prior_sha256"])
        self.assertEqual(installed["installed_sha256"], install.fingerprint(
            (self.target / "AGENTS.md").read_bytes()
        ))
        self.assertRegex(installed["framework_version"], r"^sha256:[0-9a-f]{64}$")

        before = self.tree_snapshot()
        self.assertEqual(self.run_install("--dry-run", "--replace", ".github/workflows/security-scan.yml"), 0, self.out)
        self.assertEqual(self.tree_snapshot(), before)
        self.target = self.target.with_name("first-install-with-force")
        collision = self.target / ".github" / "workflows" / "security-scan.yml"
        collision.parent.mkdir(parents=True)
        collision.write_bytes(b"Product workflow\n")
        self.assertEqual(self.run_install("--force"), 0, self.out)
        replacement = install.read_installation_manifest(self.target / install.INSTALLATION_MANIFEST)["entries"][
            ".github/workflows/security-scan.yml"
        ]
        self.assertEqual(replacement["action"], "updated")
        self.assertFalse(replacement["installer_created"])
        self.assertEqual(replacement["prior_sha256"], install.fingerprint(b"Product workflow\n"))

    def test_req_065_adoption_receipt_fingerprints_only_managed_instructions(self):
        self.target.mkdir()
        agents = self.target / "AGENTS.md"
        agents.write_bytes(b"Product guidance\r\n")
        self.assertEqual(self.run_install("--adopt"), 0, self.out)
        path = self.target / install.INSTALLATION_MANIFEST
        original = path.read_bytes()
        entry = json.loads(original)["entries"]["AGENTS.md"]
        self.assertEqual(entry["scope"], "managed-section")
        self.assertEqual(entry["action"], "merged")
        self.assertFalse(entry["installer_created"])
        self.assertIsNone(entry["prior_sha256"])
        text = agents.read_text(encoding="utf-8")
        section = text[text.index(install.MARKER_BEGIN):]
        self.assertEqual(entry["installed_sha256"], install.fingerprint(section.encode("utf-8")))
        agents.write_bytes(agents.read_bytes().replace(b"Product guidance", b"Updated product guidance"))
        self.assertEqual(self.run_install("--adopt", "--dry-run"), 0, self.out)
        self.assertEqual(path.read_bytes(), original)

    def test_req_065_invalid_receipt_stops_before_installer_writes(self):
        path = self.target / install.INSTALLATION_MANIFEST
        path.parent.mkdir(parents=True)
        path.write_bytes(b'{"schema_version": 2, "entries": {}}')
        before = self.tree_snapshot()
        self.assertEqual(self.run_install("--dry-run"), 2, self.out)
        self.assertIn("invalid installation manifest", self.out)
        self.assertEqual(self.tree_snapshot(), before)

    def test_req_065_classifies_changed_and_legacy_files_for_review(self):
        self.assertEqual(self.run_install(), 0, self.out)
        receipt = install.read_installation_manifest(self.target / install.INSTALLATION_MANIFEST)
        content = (self.target / "AGENTS.md").read_bytes()
        entry = receipt["entries"]["AGENTS.md"]
        self.assertEqual(install.classify_ownership("AGENTS.md", content, entry)[0], "exclude")
        self.assertEqual(install.classify_ownership("AGENTS.md", content + b"Product edit", entry)[0],
                         "review")
        self.assertEqual(install.classify_ownership("AGENTS.md", content, None)[0], "review")

    def test_req_065_mixed_instruction_ownership_preserves_product_bytes(self):
        self.target.mkdir()
        agents = self.target / "AGENTS.md"
        agents.write_bytes(b"Product prefix\r\n")
        self.assertEqual(self.run_install("--adopt"), 0, self.out)
        receipt = install.read_installation_manifest(self.target / install.INSTALLATION_MANIFEST)
        entry = receipt["entries"]["AGENTS.md"]
        content = agents.read_bytes() + b"Product suffix\n"
        action, output, _ = install.classify_ownership("AGENTS.md", content, entry)
        self.assertEqual(action, "transform")
        self.assertEqual(output, b"Product prefix\r\n\r\nProduct suffix\n")
        self.assertEqual(install.classify_ownership(
            "AGENTS.md", content.replace(install.MARKER_END.encode(), b""), entry,
        )[0], "review")

    def test_req_065_receipt_rejects_noncanonical_entries(self):
        entry = {"action": "added", "scope": "file", "installer_created": True,
                 "framework_version": "sha256:" + "a" * 64, "installed_sha256": "b" * 64,
                 "prior_sha256": None}
        cases = (
            {"../outside": entry},
            {".sdlc/tasks.json": entry},
            {"other/CON.txt": entry},
            {"AGENTS.md": entry, "agents.md": entry},
            {"AGENTS.md": {**entry, "installed_sha256": "not-a-hash"}},
            {"AGENTS.md": {**entry, "framework_release": "../../not-a-release"}},
        )
        for entries in cases:
            with self.subTest(entries=entries), self.assertRaises(install.InstallerError):
                install.parse_installation_manifest(
                    json.dumps({"schema_version": 1, "entries": entries}).encode(), "test",
                )

    def test_req_048_adopt_merges_instruction_markers_and_is_idempotent(self):
        self.target.mkdir()
        agents = self.target / "AGENTS.md"
        copilot = self.target / ".github" / "copilot-instructions.md"
        agents.write_text("Product rules before.\n\nProduct rules after.\n", encoding="utf-8")
        copilot.parent.mkdir(parents=True)
        copilot.write_text("Copilot-owned guidance.\n", encoding="utf-8")

        self.assertEqual(self.run_install("--adopt"), 0, self.out)
        self.assertIn("merged   AGENTS.md", self.out)
        self.assertIn("merged   .github/copilot-instructions.md", self.out)
        for path, before, after in (
            (agents, "Product rules before.", "Product rules after."),
            (copilot, "Copilot-owned guidance.", None),
        ):
            content = path.read_text(encoding="utf-8")
            self.assertIn(before, content)
            if after:
                self.assertIn(after, content)
            self.assertEqual(content.count(install.MARKER_BEGIN), 1)
            self.assertEqual(content.count(install.MARKER_END), 1)
        first = self.tree_snapshot()

        self.assertEqual(self.run_install("--adopt", "--dry-run"), 0, self.out)
        self.assertIn("unchanged", self.out)
        self.assertEqual(self.tree_snapshot(), first)

    def test_req_048_adopt_replaces_only_marked_instruction_content(self):
        self.target.mkdir()
        agents = self.target / "AGENTS.md"
        agents.write_text(
            "Owner prefix.\n"
            f"{install.MARKER_BEGIN}\nOld framework instructions.\n{install.MARKER_END}\n"
            "Owner suffix.\n",
            encoding="utf-8",
        )

        self.assertEqual(self.run_install("--adopt", "--dry-run"), 0, self.out)
        self.assertIn("conflict  AGENTS.md", self.out)
        plan = install.plan_upgrade(self.target, ("AGENTS.md",), adopt=True)
        action = next(action for action in plan.actions if action.path == "AGENTS.md")
        self.assertEqual(action.status, "merged")
        self.assertIsNotNone(action.content)
        previous = agents.read_bytes()
        self.assertTrue(action.content.startswith(previous.split(install.MARKER_BEGIN.encode())[0]))
        self.assertTrue(action.content.endswith(previous.split(install.MARKER_END.encode())[-1]))
        content = action.content.decode("utf-8").replace("\r\n", "\n")
        source = (install.SOURCE / "AGENTS.md").read_text(encoding="utf-8").rstrip()
        self.assertEqual(content.count(install.MARKER_BEGIN), 1)
        self.assertEqual(content.count(install.MARKER_END), 1)
        self.assertTrue(content.startswith("Owner prefix.\n"))
        self.assertTrue(content.endswith("Owner suffix.\n"))
        self.assertIn(source, content)
        self.assertNotIn("Old framework instructions.", content)

    def test_req_048_malformed_markers_abort_before_any_installer_writes(self):
        malformed = (
            f"{install.MARKER_BEGIN}\nMissing end.\n",
            f"{install.MARKER_END}\n{install.MARKER_BEGIN}\nReversed.\n",
            f"{install.MARKER_BEGIN}\nOne.\n{install.MARKER_END}\n"
            f"{install.MARKER_BEGIN}\nTwo.\n{install.MARKER_END}\n",
        )
        for content in malformed:
            with self.subTest(content=content), tempfile.TemporaryDirectory() as temporary:
                self.target = Path(temporary) / "product"
                self.target.mkdir()
                (self.target / "AGENTS.md").write_text(content, encoding="utf-8")
                (self.target / ".gitignore").write_text("product-rule\n", encoding="utf-8")
                before = self.tree_snapshot()

                self.assertEqual(self.run_install("--adopt"), 2)
                self.assertIn("AGENTS.md", self.out)
                self.assertIn("marker", self.out.lower())
                self.assertEqual(self.tree_snapshot(), before)
                self.assertFalse((self.target / "sdlc").exists())
        self.target = Path(self.tmp.name) / "new-repo"

    def test_req_048_adopt_dry_run_reports_actions_without_writes(self):
        self.target.mkdir()
        (self.target / "AGENTS.md").write_text("Product-owned guidance.\n", encoding="utf-8")
        (self.target / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
        (self.target / "specs").mkdir()
        (self.target / "specs" / "spec.md").write_text("Existing requirement\n", encoding="utf-8")
        source = Path(self.tmp.name) / "spec.md"
        source.write_text("Conflicting requirement\n", encoding="utf-8")
        before = self.tree_snapshot()

        self.assertEqual(
            self.run_install(
                "--adopt", "--dry-run", "--requirements", str(source),
                "--requirements-dir", "specs", "--exclude-github-workflows",
            ),
            0,
            self.out,
        )
        self.assertIn("[dry-run] merged   AGENTS.md", self.out)
        self.assertIn("[dry-run] collision specs/spec.md", self.out)
        self.assertIn(
            "excluded .github/workflows/sdlc-governance.yml (--exclude-github-workflows)",
            self.out,
        )
        self.assertIn(
            "excluded .github/workflows/security-scan.yml (--exclude-github-workflows)",
            self.out,
        )
        self.assertIn("Hosting: unknown", self.out)
        self.assertIn("nothing was written", self.out.lower())
        self.assertEqual(self.tree_snapshot(), before)

    def test_req_048_adopt_records_custom_paths_and_excludes_github_workflows(self):
        self.target.mkdir()
        self.assertEqual(
            self.run_install(
                "--adopt", "--name", "Existing Product", "--docs-dir", "product-docs",
                "--requirements-dir", "specs", "--exclude-github-workflows",
            ),
            0,
            self.out,
        )
        project = json.loads((self.target / ".sdlc" / "project.json").read_text(encoding="utf-8"))
        self.assertEqual(project["mode"], "brownfield")
        self.assertEqual(project["paths"], {"docs": "product-docs", "requirements": "specs"})
        self.assertTrue((self.target / "specs" / "README.md").is_file())
        self.assertFalse((self.target / ".github" / "workflows" / "sdlc-governance.yml").exists())
        self.assertFalse((self.target / ".github" / "workflows" / "security-scan.yml").exists())
        self.assertIn("Installed Agentic SDLC framework", self.out)

    def test_req_046_adopt_preserves_existing_product_files(self):
        product_files = {
            "src/app.py": b"def main():\n    return 'existing'\n",
            "package.json": b'{"name": "existing-product"}\n',
            "README.md": b"# Existing product\n",
            "docs/architecture.md": b"Product-owned architecture notes.\n",
            ".github/workflows/ci.yml": b"name: product-ci\n",
            "AGENTS.md": b"Owner agent rules.\n",
            ".gitignore": b"node_modules/\n",
        }
        for relative, content in product_files.items():
            path = self.target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)

        self.assertEqual(self.run_install("--adopt", "--name", "Existing Product"), 0, self.out)

        for relative, content in product_files.items():
            current = (self.target / relative).read_bytes()
            if relative in ("AGENTS.md", ".gitignore"):
                self.assertTrue(current.startswith(content), relative)
            else:
                self.assertEqual(current, content, relative)
        self.assertIn(install.MARKER_BEGIN, (self.target / "AGENTS.md").read_text(encoding="utf-8"))
        self.assertTrue((self.target / ".sdlc" / "project.json").is_file())

    def test_req_048_installer_rejects_unsafe_paths_before_writes(self):
        outside = str(Path(self.tmp.name) / "outside")
        for option, value in (
            ("--docs-dir", "../outside"),
            ("--docs-dir", outside),
            ("--requirements-dir", "specs/../../outside"),
        ):
            with self.subTest(option=option, value=value):
                self.assertEqual(self.run_install("--adopt", option, value), 2)
                self.assertIn("relative", self.out)
                self.assertFalse(self.target.exists())
                self.assertFalse(Path(outside).exists())

    def test_req_048_adopt_dry_run_reports_github_and_non_github_hosting(self):
        if shutil.which("git") is None:
            self.skipTest("git is unavailable")
        for remote, expected in (
            ("https://github.com/example/product.git", "Hosting: GitHub remote detected."),
            ("git@github.com:example/product.git", "Hosting: GitHub remote detected."),
            ("https://dev.azure.com/example/_git/product", "Hosting: not GitHub"),
        ):
            with self.subTest(remote=remote), tempfile.TemporaryDirectory() as temporary:
                self.target = Path(temporary) / "product"
                self.target.mkdir()
                for command in (["git", "init", "-q"], ["git", "remote", "add", "origin", remote]):
                    subprocess.run(command, cwd=self.target, check=True, capture_output=True, text=True)
                before = self.tree_snapshot()

                self.assertEqual(self.run_install("--adopt", "--dry-run"), 0, self.out)
                self.assertIn(expected, self.out)
                self.assertEqual(self.tree_snapshot(), before)
        self.target = Path(self.tmp.name) / "new-repo"

    def test_req_048_marker_merge_is_idempotent_across_line_endings(self):
        for product_newline in ("\n", "\r\n"):
            for framework_newline in ("\n", "\r\n"):
                with self.subTest(product=repr(product_newline), framework=repr(framework_newline)):
                    original = f"Owner rule one.{product_newline}Owner rule two.{product_newline}".encode()
                    framework = f"# Framework{framework_newline}Rule.{framework_newline}".encode()
                    first = install.managed_instruction_content("AGENTS.md", original, framework)
                    second = install.managed_instruction_content("AGENTS.md", first, framework)
                    self.assertEqual(second, first)
                    self.assertTrue(first.startswith(original))
                    text = first.decode("utf-8")
                    if product_newline == "\r\n":
                        self.assertNotRegex(text, r"(?<!\r)\n")
                    else:
                        self.assertNotIn("\r", text)

    def test_req_046_gitignore_merge_preserves_existing_bytes_and_line_endings(self):
        for original in (b"build/\r\ndist/\r\n", b"build/\ndist", b""):
            with self.subTest(original=original), tempfile.TemporaryDirectory() as temporary:
                self.target = Path(temporary) / "product"
                self.target.mkdir()
                (self.target / ".gitignore").write_bytes(original)
                self.assertEqual(self.run_install("--adopt"), 0, self.out)
                merged = (self.target / ".gitignore").read_bytes()
                self.assertTrue(merged.startswith(original), merged)
                if b"\r\n" in original:
                    self.assertNotIn(b"\n", merged.replace(b"\r\n", b""))
                for line in install.GITIGNORE_LINES:
                    self.assertIn(line.encode("utf-8"), merged)
        self.target = Path(self.tmp.name) / "new-repo"

    def test_req_046_048_synthetic_brownfield_sample_adopts_without_changing_product(self):
        if shutil.which("git") is None:
            self.skipTest("git is unavailable")
        fixture = install.SOURCE / "sdlc" / "samples" / "brownfield" / "product"
        shutil.copytree(fixture, self.target, ignore=shutil.ignore_patterns("__pycache__"))
        product = {
            path.relative_to(self.target).as_posix(): path.read_bytes()
            for path in self.target.rglob("*") if path.is_file()
        }
        sample_tests = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
            cwd=self.target, capture_output=True, text=True, check=False,
        )
        self.assertEqual(sample_tests.returncode, 0, sample_tests.stderr)
        git = ["git", "-c", "user.name=Sample", "-c", "user.email=sample@example.invalid"]
        for command in (["git", "init", "-q"], ["git", "add", "-A"], [*git, "commit", "-qm", "Existing code"]):
            subprocess.run(command, cwd=self.target, check=True, capture_output=True, text=True)
        before = self.tree_snapshot()

        self.assertEqual(self.run_install("--adopt", "--dry-run"), 0, self.out)
        self.assertIn("[dry-run] merged   AGENTS.md", self.out)
        self.assertEqual(self.tree_snapshot(), before)

        self.assertEqual(self.run_install("--adopt", "--name", "Stockroom"), 0, self.out)
        for relative, content in product.items():
            current = (self.target / relative).read_bytes()
            if relative in ("AGENTS.md", ".gitignore"):
                self.assertTrue(current.startswith(content), relative)
            else:
                self.assertEqual(current, content, relative)
        status = subprocess.run(
            [sys.executable, "-B", "sdlc/tools/sdlc.py", "status"],
            cwd=self.target, capture_output=True, text=True, check=False,
        )
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertIn("Mode    : brownfield", status.stdout)
        self.assertIn("sdlc/workflows/adopt.md", status.stdout)
        self.assertTrue((self.target / "sdlc" / "samples" / "brownfield" / "WALKTHROUGH.md").is_file())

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
            "sdlc/workflows/adopt.md",
            "sdlc/templates/current-state.md",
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

    def test_req_044_upgrade_preview_excludes_product_instructions(self):
        self.assertEqual(self.run_install(), 0, self.out)
        instructions = self.target / ".github" / "instructions"
        instructions.mkdir(parents=True)
        product = instructions / "product.instructions.md"
        frontend = instructions / "frontend.instructions.md"
        product.write_text("Project-owned product rules\n", encoding="utf-8")
        frontend.write_text("Project-owned frontend rules\n", encoding="utf-8")

        template = self.target / "sdlc" / "templates" / "product-instructions.md"
        template.write_text("Outdated framework template\n", encoding="utf-8")
        self.assertEqual(self.run_install(
            "--dry-run", "--replace", "sdlc/templates/product-instructions.md"
        ), 0, self.out)

        self.assertIn("updated   sdlc/templates/product-instructions.md", self.out)
        self.assertNotIn(".github/instructions/", self.out)
        self.assertEqual(product.read_text(encoding="utf-8"), "Project-owned product rules\n")
        self.assertEqual(frontend.read_text(encoding="utf-8"), "Project-owned frontend rules\n")
        self.assertEqual(template.read_text(encoding="utf-8"), "Outdated framework template\n")

    def test_existing_install_requires_a_reviewed_plan_and_rejects_force(self):
        self.assertEqual(self.run_install(), 0, self.out)
        (self.target / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
        agents = self.target / "AGENTS.md"
        agents.write_text("my rules\n", encoding="utf-8")

        before = self.tree_snapshot()
        self.assertEqual(self.run_install(), 2, self.out)
        self.assertIn("use --dry-run", self.out)
        self.assertEqual(self.run_install("--force"), 2, self.out)
        self.assertIn("--force is not available", self.out)
        self.assertEqual(self.tree_snapshot(), before)

    def test_dry_run_writes_nothing(self):
        self.assertEqual(self.run_install("--dry-run"), 0, self.out)
        self.assertFalse(self.target.exists())


if __name__ == "__main__":
    unittest.main()
