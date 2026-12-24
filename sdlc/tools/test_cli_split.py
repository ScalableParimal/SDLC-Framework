"""Regression harness for the CR-038 tracker CLI split (REQ-079, ADR-029).

The golden files under ``testdata/cli_split/`` were captured from the unsplit ``sdlc.py`` at
``SPLIT_BASE``. Regenerate them only from that revision, never from split code:

    python sdlc/tools/test_cli_split.py --write-golden
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parents[1]
sys.path.insert(0, str(TOOLS))

import sdlc  # noqa: E402
import sdlc_cli.cli  # noqa: E402

GOLDEN = TOOLS / "testdata" / "cli_split"
PACKAGE = TOOLS / "sdlc_cli"
SPLIT_BASE = "7d3431e278f2844a5b2cb085d3d71ba8c9a8a5e4"
SPLIT_END_TAG = "v1.22.0"
# v1.22.0 shipped inside v1.25.0 and was never tagged, so the M1 split commit bounds the diff.
SPLIT_END = "b940b439c7dfe99240af193c241af605931a98f5"
MODULE_LINE_LIMIT = 2500
# Modules allowed to exceed the limit while the split is in progress (none once T-274 completes).
TRANSITIONAL_MODULES: frozenset[str] = frozenset()
HELP_GOLDEN_PYTHON = "3.14"
HELP_ENV = {"COLUMNS": "100", "LINES": "50", "NO_COLOR": "1", "PYTHON_COLORS": "0"}
# Commands added after the split by approved CRs. They are stripped before golden comparison so
# every pre-existing command, help text and transcript step is still compared exactly.
POST_SPLIT_COMMANDS = (
    ("bug",),  # CR-038 T-278 (REQ-077)
    ("risk-routing",),  # CR-038 T-278 (REQ-077)
    ("cr", "risk"),  # CR-038 T-278 (REQ-077)
    ("change-review",),  # CR-038 T-279 (REQ-077)
    ("github-approvals",),  # CR-038 T-284 (REQ-078)
    ("approvers",),  # CR-038 T-284 (REQ-078)
    ("task", "show"),  # CR-038 T-290 (REQ-080)
    ("cr", "show"),  # CR-038 T-290 (REQ-080)
    ("req", "show"),  # CR-038 T-290 (REQ-080)
    ("speckit",),  # CR-038 T-292 (REQ-081)
)
# Options added to pre-existing commands after the split; stripped the same way.
POST_SPLIT_OPTIONS = (
    (("gate", "approve"), "--github-pr"),  # CR-038 T-285 (REQ-078)
    (("cr", "approve"), "--github-pr"),  # CR-038 T-285 (REQ-078)
    (("deploy", "approve"), "--github-run"),  # CR-038 T-286 (REQ-078)
)

TRANSCRIPT = (
    ("init", "--name", "Golden"),
    ("status",),
    ("req", "add", "--title", "Users can sign in", "--priority", "must",
     "--source", "requirements/spec.md", "--acceptance", "Valid credentials sign the user in"),
    ("req", "add", "--title", "Search is fast", "--type", "non-functional", "--priority", "should"),
    ("req", "list"),
    ("discussion", "question", "add", "--text", "Which identity provider?", "--req", "REQ-001",
     "--source", "workshop", "--owner", "Owner", "--blocking", "--default", "Entra ID"),
    ("discussion", "question", "list"),
    ("milestone", "add", "--id", "M1", "--title", "MVP"),
    ("milestone", "list"),
    ("task", "add", "--title", "Implement sign-in", "--type", "feature", "--req", "REQ-001",
     "--milestone", "M1", "--no-ui"),
    ("task", "list"),
    ("task", "update", "T-001", "--status", "in-progress"),
    ("task", "update", "T-999", "--status", "done"),
    ("cr", "add", "--title", "Add MFA", "--requester", "Owner", "--reason", "Security",
     "--req", "REQ-001"),
    ("cr", "list"),
    ("gate", "check", "G1"),
    ("gate", "request", "G1", "--artifact", "requirements/spec.md", "--summary", "Golden"),
    ("gate", "approve", "G1", "--by", "Owner"),
    ("baseline", "list"),
    ("trace",),
    ("trace", "--out", "docs/pm/traceability.md"),
    ("validate",),
    ("deploy", "list"),
    ("qa", "status"),
    ("docs", "status"),
    ("apicm", "status"),
    ("autonomy", "status"),
    ("verify", "list"),
    ("evidence", "list"),
    ("issues", "pending", "list"),
    ("sample", "create", "--dir", "<TMP>/sample", "--phase", "design"),
    ("no-such-command",),
    ("status",),
    ("sample", "create", "--dir", "<TMP>/review", "--phase", "review"),
    ("--root", "<TMP>/review", "status"),
    ("--root", "<TMP>/review", "req", "list"),
    ("--root", "<TMP>/review", "req", "add", "--title", "Users can sign in", "--priority", "must",
     "--acceptance", "Valid credentials sign the user in"),
    ("--root", "<TMP>/review", "milestone", "add", "--id", "M1", "--title", "MVP"),
    ("--root", "<TMP>/review", "task", "add", "--title", "Build login", "--type", "feature",
     "--req", "REQ-001", "--milestone", "M1", "--no-ui"),
    ("--root", "<TMP>/review", "task", "add", "--title", "Tidy build", "--type", "chore",
     "--milestone", "M1"),
    ("--root", "<TMP>/review", "task", "add", "--title", "Document build", "--type", "doc",
     "--depends", "T-001", "--milestone", "M1"),
    ("--root", "<TMP>/review", "task", "update", "T-002", "--status", "in-progress"),
    ("--root", "<TMP>/review", "task", "update", "T-001", "--status", "in-progress"),
    ("--root", "<TMP>/review", "task", "update", "T-001", "--status", "review",
     "--evidence", "unit tests: 3 passed"),
    ("--root", "<TMP>/review", "task", "update", "T-001", "--status", "done"),
    ("--root", "<TMP>/review", "task", "update", "T-002", "--status", "in-progress"),
    ("--root", "<TMP>/review", "task", "update", "T-002", "--status", "blocked"),
    ("--root", "<TMP>/review", "task", "list"),
    ("--root", "<TMP>/review", "milestone", "list"),
    ("--root", "<TMP>/review", "cr", "add", "--title", "Add export", "--requester", "Owner",
     "--reason", "Customer request", "--req", "REQ-001"),
    ("--root", "<TMP>/review", "cr", "list"),
    ("--root", "<TMP>/review", "gate", "check", "G3"),
    ("--root", "<TMP>/review", "gate", "check", "G4"),
    ("--root", "<TMP>/review", "gate", "evidence", "G3", "--out", "docs/review/evidence"),
    ("--root", "<TMP>/review", "deploy", "request", "--env", "staging", "--version", "1.0.0",
     "--plan", "docs/release/deploy-plan.md"),
    ("--root", "<TMP>/review", "deploy", "list"),
    ("--root", "<TMP>/review", "trace"),
    ("--root", "<TMP>/review", "validate"),
    ("--root", "<TMP>/review", "status"),
)

PATCH_TARGET = re.compile(r"\bsdlc_cli\.[A-Za-z_][A-Za-z0-9_]*(?=\s*,\s*(?:[\"']|$))")
PATCH_STRING = re.compile(r"([\"'])sdlc_cli\.[A-Za-z_][A-Za-z0-9_]*\.")
PACKAGE_IMPORT = re.compile(r"^\s*(?:import sdlc_cli(?:\.\w+)*|from sdlc_cli(?:\.\w+)* import [\w, ]+)\s*(?:#.*)?$")
# Owner-reviewed additions that are fixture setup, not assertions (T-270 review, 2026-12-23):
# the trusted-validation fixture must copy the package that `sdlc.py` now imports.
REVIEWED_FIXTURE_ADDITIONS = frozenset({
    ("sdlc/tools/test_install.py",
     '        package = install.SOURCE / "sdlc" / "tools" / "sdlc_cli"'),
    ("sdlc/tools/test_install.py",
     '        shutil.copytree(package, tools / "sdlc_cli", ignore=shutil.ignore_patterns("__pycache__"))'),
})


def cli_modules() -> list[Path]:
    return sorted(PACKAGE.glob("*.py")) if PACKAGE.is_dir() else []


def subparsers_of(parser: argparse.ArgumentParser) -> argparse._SubParsersAction:
    return next(action for action in parser._actions if isinstance(action, argparse._SubParsersAction))


def split_parser(build=None) -> argparse.ArgumentParser:
    """The current parser without POST_SPLIT_COMMANDS, i.e. the surface the goldens describe."""
    parser = (build or sdlc.build_parser)()
    for path in POST_SPLIT_COMMANDS:
        owner = parser
        for name in path[:-1]:
            owner = subparsers_of(owner).choices[name]
        action = subparsers_of(owner)
        if path[-1] not in action.choices:
            raise AssertionError(f"declared post-split command not found: {' '.join(path)}")
        del action.choices[path[-1]]
        action._choices_actions = [item for item in action._choices_actions if item.dest != path[-1]]
    for path, option in POST_SPLIT_OPTIONS:
        owner = parser
        for name in path:
            owner = subparsers_of(owner).choices[name]
        found = owner._option_string_actions.get(option)
        if found is None:
            raise AssertionError(f"declared post-split option not found: {' '.join(path)} {option}")
        owner._remove_action(found)
        for group in owner._action_groups:
            if found in group._group_actions:
                group._group_actions.remove(found)
        for string in found.option_strings:
            del owner._option_string_actions[string]
    return parser


def value_name(value: object) -> object:
    if callable(value) and hasattr(value, "__name__"):
        return value.__name__
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return repr(value)


def parser_tree(parser: argparse.ArgumentParser) -> dict:
    actions, subcommands = [], {}
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            actions.append({
                "kind": "subparsers", "dest": action.dest, "required": action.required,
                "metavar": action.metavar,
                "choices": [[choice.dest, choice.help] for choice in action._choices_actions],
            })
            subcommands.update({name: parser_tree(child) for name, child in action.choices.items()})
            continue
        actions.append({
            "kind": type(action).__name__,
            "option_strings": list(action.option_strings),
            "dest": action.dest,
            "nargs": value_name(action.nargs),
            "const": value_name(action.const),
            "default": value_name(action.default),
            "type": value_name(action.type),
            "choices": None if action.choices is None else [value_name(item) for item in action.choices],
            "required": action.required,
            "help": action.help,
            "metavar": value_name(action.metavar),
        })
    return {
        "prog": parser.prog,
        "description": parser.description,
        "epilog": parser.epilog,
        "defaults": {key: value_name(value) for key, value in sorted(parser._defaults.items())},
        "mutually_exclusive": [
            {"required": group.required, "dests": [action.dest for action in group._group_actions]}
            for group in parser._mutually_exclusive_groups
        ],
        "actions": actions,
        "subcommands": subcommands,
    }


def help_texts() -> dict[str, str]:
    texts: dict[str, str] = {}

    def walk(parser: argparse.ArgumentParser, path: str) -> None:
        texts[path] = parser.format_help()
        for action in parser._actions:
            if isinstance(action, argparse._SubParsersAction):
                for name, child in action.choices.items():
                    walk(child, f"{path} {name}")

    with mock.patch.dict(os.environ, HELP_ENV):
        walk(split_parser(), "sdlc")
    return texts


def normalize(text: str, replacements: dict[str, str]) -> str:
    for original, token in replacements.items():
        text = text.replace(original, token)
    text = text.replace("\r\n", "\n").replace("\\\\", "/").replace("\\", "/")
    text = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:[+-]\d{2}:\d{2}|Z)?", "<TIME>", text)
    text = re.sub(r"\b[0-9a-f]{64}\b", "<SHA256>", text)
    text = re.sub(r"\b[0-9a-f]{40}\b", "<SHA1>", text)
    return re.sub(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", "<UUID>", text)


def path_replacements(tmp: Path) -> dict[str, str]:
    forms: dict[str, str] = {}
    for base in {tmp, tmp.resolve()}:
        for text in (str(base), base.as_posix()):
            forms[text.replace("\\", "\\\\")] = "<TMP>"
            forms[text] = "<TMP>"
    return dict(sorted(forms.items(), key=lambda item: -len(item[0])))


def run_transcript() -> dict:
    with tempfile.TemporaryDirectory() as raw:
        tmp = Path(raw)
        root = tmp / "project"
        (root / "requirements").mkdir(parents=True)
        (root / "requirements" / "spec.md").write_text("# Spec\n", encoding="utf-8")
        replacements = path_replacements(tmp)
        steps = []
        original = sdlc_cli.cli.build_parser
        for argv in TRANSCRIPT:
            resolved = [item.replace("<TMP>", str(tmp)) for item in argv]
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err), mock.patch.dict(os.environ, HELP_ENV), \
                    mock.patch.object(sys.stdin, "isatty", return_value=False), \
                    mock.patch.object(sdlc_cli.cli, "build_parser", lambda: split_parser(original)):
                try:
                    code = sdlc.main(["--root", str(root), *resolved])
                except SystemExit as exc:
                    code = exc.code
            steps.append({
                "argv": list(argv),
                "code": code,
                "stdout": normalize(out.getvalue(), replacements),
                "stderr": normalize(err.getvalue(), replacements),
            })
        files = {}
        for path in sorted(tmp.rglob("*")):
            if path.is_file():
                relative = normalize(path.relative_to(tmp).as_posix(), replacements)
                project = relative.split("/", 1)[0]
                inner = relative.split("/", 1)[1]
                captured = inner.startswith((".sdlc/", "docs/pm/", "docs/review/evidence/"))
                if project != "sample" and captured:
                    files[relative] = normalize(path.read_text(encoding="utf-8"), replacements)
                else:
                    files[relative] = None
        return {"steps": steps, "files": files}


def golden_help_path() -> Path:
    return GOLDEN / f"help-{HELP_GOLDEN_PYTHON}.json"


def write_golden() -> None:
    GOLDEN.mkdir(parents=True, exist_ok=True)
    dump = {"parser": parser_tree(sdlc.build_parser())}
    (GOLDEN / "parser.json").write_text(json.dumps(dump, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (GOLDEN / "transcript.json").write_text(
        json.dumps(run_transcript(), indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    if f"{sys.version_info.major}.{sys.version_info.minor}" == HELP_GOLDEN_PYTHON:
        golden_help_path().write_text(json.dumps(help_texts(), indent=1, sort_keys=True) + "\n", encoding="utf-8")


def load_golden(name: str) -> object:
    return json.loads((GOLDEN / name).read_text(encoding="utf-8"))


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(REPO), *args], capture_output=True, text=True, encoding="utf-8"
    )


def patch_target_violations(diff: str) -> list[str]:
    """Return changed test lines that are not patch-target retargets or package imports."""
    violations: list[str] = []
    removed: Counter = Counter()
    added: Counter = Counter()
    current = ""

    def settle() -> None:
        for line, count in (removed - added).items():
            violations.extend(f"{current}: removed or changed: {line.strip()}" for _ in range(count))
        for line, count in (added - removed).items():
            violations.extend(f"{current}: added: {line.strip()}" for _ in range(count))
        removed.clear()
        added.clear()

    for line in diff.splitlines():
        if line.startswith("diff --git"):
            settle()
            current = line.split(" b/", 1)[-1]
        elif line.startswith(("---", "+++", "@@", "index ")):
            continue
        elif line.startswith("-"):
            removed[line[1:]] += 1
        elif line.startswith("+"):
            text = line[1:]
            if PACKAGE_IMPORT.match(text) or (current, text) in REVIEWED_FIXTURE_ADDITIONS:
                continue
            added[PATCH_STRING.sub(r"\1sdlc.", PATCH_TARGET.sub("sdlc", text))] += 1
    settle()
    return violations


class CliSplitRegressionTest(unittest.TestCase):
    maxDiff = None

    def test_req_079_parser_structure_matches_unsplit_golden(self):
        self.assertEqual(parser_tree(split_parser()), load_golden("parser.json")["parser"])

    def test_req_079_help_text_matches_unsplit_golden(self):
        version = f"{sys.version_info.major}.{sys.version_info.minor}"
        if version != HELP_GOLDEN_PYTHON:
            self.skipTest(f"help golden captured on Python {HELP_GOLDEN_PYTHON}; running {version}")
        golden = json.loads(golden_help_path().read_text(encoding="utf-8"))
        current = help_texts()
        self.assertEqual(sorted(current), sorted(golden))
        for path in golden:
            self.assertEqual(current[path], golden[path], path)

    def test_req_079_representative_transcript_matches_unsplit_golden(self):
        golden = load_golden("transcript.json")
        current = run_transcript()
        same_python = f"{sys.version_info.major}.{sys.version_info.minor}" == HELP_GOLDEN_PYTHON
        self.assertEqual([step["argv"] for step in current["steps"]], [step["argv"] for step in golden["steps"]])
        for actual, expected in zip(current["steps"], golden["steps"]):
            if not same_python and expected["code"] == 2 and expected["stderr"].startswith("usage: "):
                # argparse wraps usage and quotes choices differently across Python versions.
                actual, expected = dict(actual), dict(expected)
                for step in (actual, expected):
                    step["stderr"] = re.sub(r"\s+", " ", step["stderr"].replace("'", "")).strip()
            self.assertEqual(actual, expected, " ".join(expected["argv"]))
        self.assertEqual(sorted(current["files"]), sorted(golden["files"]))
        for path, content in golden["files"].items():
            self.assertEqual(current["files"][path], content, path)

    def test_req_079_cli_modules_stay_within_line_limit(self):
        oversized = [
            f"{path.name}: {len(path.read_text(encoding='utf-8').splitlines())} lines"
            for path in cli_modules()
            if path.name not in TRANSITIONAL_MODULES
            and len(path.read_text(encoding="utf-8").splitlines()) > MODULE_LINE_LIMIT
        ]
        if PACKAGE.is_dir() and not TRANSITIONAL_MODULES:
            facade = TOOLS / "sdlc.py"
            lines = len(facade.read_text(encoding="utf-8").splitlines())
            if lines > MODULE_LINE_LIMIT:
                oversized.append(f"sdlc.py: {lines} lines")
        self.assertEqual(oversized, [])

    def test_req_079_cli_imports_standard_library_only(self):
        local = {path.stem for path in TOOLS.glob("*.py")} | {"sdlc_cli"}
        allowed = set(sys.stdlib_module_names) | local
        offenders = []
        for path in [TOOLS / "sdlc.py", *cli_modules()]:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module]
                else:
                    continue
                offenders.extend(
                    f"{path.name}: {name}" for name in names if name.split(".")[0] not in allowed
                )
        self.assertEqual(offenders, [])

    def test_req_079_existing_test_changes_are_patch_targets_only(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available")
        if git("cat-file", "-e", f"{SPLIT_BASE}^{{commit}}").returncode != 0:
            self.skipTest(f"split base {SPLIT_BASE[:7]} is not in this clone (shallow checkout?)")
        if git("rev-parse", "-q", "--verify", f"refs/tags/{SPLIT_END_TAG}").returncode == 0:
            end = SPLIT_END_TAG
        elif git("cat-file", "-e", f"{SPLIT_END}^{{commit}}").returncode == 0:
            end = SPLIT_END
        else:
            self.skipTest(f"split end {SPLIT_END[:7]} is not in this clone (shallow checkout?)")
        listed = git("ls-tree", "--name-only", SPLIT_BASE, "sdlc/tools/")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        existing = [
            name for name in listed.stdout.splitlines()
            if re.fullmatch(r"sdlc/tools/test_[\w]+\.py", name)
        ]
        diff = git("diff", "--no-color", "--no-ext-diff", "-U0", SPLIT_BASE, end, "--", *existing)
        self.assertEqual(diff.returncode, 0, diff.stderr)
        self.assertEqual(patch_target_violations(diff.stdout), [])

    def test_req_079_patch_target_check_rejects_assertion_changes(self):
        diff = (
            "diff --git a/sdlc/tools/test_x.py b/sdlc/tools/test_x.py\n"
            "@@ -1,2 +1,3 @@\n"
            '-        with mock.patch.object(sdlc, "now", return_value=T):\n'
            "-            sdlc,\n"
            "-            self.assertEqual(code, 0)\n"
            "+import sdlc_cli.seams  # noqa: E402\n"
            '+        with mock.patch.object(sdlc_cli.seams, "now", return_value=T):\n'
            "+            sdlc_cli.seams,\n"
            "+            self.assertEqual(code, 1)\n"
        )
        self.assertEqual(patch_target_violations(diff), [
            "sdlc/tools/test_x.py: removed or changed: self.assertEqual(code, 0)",
            "sdlc/tools/test_x.py: added: self.assertEqual(code, 1)",
        ])


PREVIOUS_RELEASE_TAG = "v1.21.0"


class CliPackageInstallTest(unittest.TestCase):
    """Install, upgrade and export handle the `sdlc_cli` package (REQ-079, REQ-026, REQ-065–REQ-068)."""

    def setUp(self):
        import install
        self.install = install
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.workspace = Path(self.tmp.name).resolve()
        self.target = self.workspace / "product"
        self.package_files = sorted(
            path.relative_to(REPO).as_posix() for path in PACKAGE.glob("*.py")
        )
        self.assertIn("sdlc/tools/sdlc_cli/seams.py", self.package_files)

    def run_install(self, *argv: str, source: Path | None = None) -> tuple[int, str]:
        out = io.StringIO()
        with mock.patch.object(self.install, "SOURCE", source or self.install.SOURCE):
            with redirect_stdout(out), redirect_stderr(out):
                code = self.install.main([str(self.target), *argv])
        return code, out.getvalue()

    def run_target_cli(self, *argv: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(self.target / "sdlc" / "tools" / "sdlc.py"), *argv],
            cwd=self.target, capture_output=True, encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"}, check=False,
        )

    def assert_receipt_records_package(self) -> None:
        receipt = self.install.read_installation_manifest(self.target / self.install.INSTALLATION_MANIFEST)
        for relative in [*self.package_files, "sdlc/tools/sdlc.py"]:
            with self.subTest(path=relative):
                entry = receipt["entries"][relative]
                self.assertEqual(
                    entry["installed_sha256"],
                    self.install.fingerprint((self.target / relative).read_bytes()),
                )
                self.assertEqual((self.target / relative).read_bytes(), (REPO / relative).read_bytes())

    def test_req_079_upgrade_from_previous_release_adds_package_and_validates(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available")
        if git("rev-parse", "-q", "--verify", f"refs/tags/{PREVIOUS_RELEASE_TAG}").returncode != 0:
            self.skipTest(f"{PREVIOUS_RELEASE_TAG} is not in this clone (shallow checkout?)")
        archive = subprocess.run(
            ["git", "archive", "--format=zip", PREVIOUS_RELEASE_TAG],
            cwd=REPO, capture_output=True, check=True,
        ).stdout
        previous = self.workspace / "previous-release"
        import zipfile
        zipfile.ZipFile(io.BytesIO(archive)).extractall(previous)
        self.assertFalse((previous / "sdlc" / "tools" / "sdlc_cli").exists())
        code, out = self.run_install("--name", "Upgrade fixture", source=previous)
        self.assertEqual(code, 0, out)

        plan = self.install.plan_upgrade(self.target)
        statuses = {action.path: action.status for action in plan.actions}
        for relative in self.package_files:
            self.assertEqual(statuses.get(relative), "added", relative)
        self.assertEqual(statuses.get("sdlc/tools/sdlc.py"), "updated")
        pruning = self.install.plan_upgrade(self.target, prune_obsolete=True)
        self.assertEqual(
            [action.path for action in pruning.actions if action.path.startswith("sdlc/tools/sdlc")
             and action.status not in ("added", "updated", "unchanged")],
            [],
        )

        code, out = self.run_install("--apply-plan", plan.digest)
        self.assertEqual(code, 0, out)
        self.assertIn("Post-upgrade validation finished (exit 0", out)
        self.assert_receipt_records_package()
        for argv in (("status",), ("validate",)):
            with self.subTest(command=argv):
                result = self.run_target_cli(*argv)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn("ERROR", result.stdout)
        self.assertEqual(list(self.target.rglob("__pycache__")), [])

    def test_req_079_handover_export_plan_classifies_package_as_framework_owned(self):
        if shutil.which("git") is None:
            self.skipTest("git is not available")
        code, out = self.run_install("--name", "Export fixture")
        self.assertEqual(code, 0, out)
        self.assert_receipt_records_package()
        for args in (("init", "-q"), ("config", "core.autocrlf", "false"), ("add", "-A"), ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                                     "commit", "-q", "-m", "Install framework")):
            subprocess.run(["git", *args], cwd=self.target, check=True, capture_output=True)
        import handover
        plan = handover.create_plan(self.target, self.workspace / "delivery", [], [])
        files = {item["path"]: item for item in plan["files"]}
        for relative in [*self.package_files, "sdlc/tools/sdlc.py"]:
            with self.subTest(path=relative):
                self.assertEqual(files[relative]["decision"], "exclude")
                self.assertEqual(files[relative]["reason"], "unchanged installer-created file")


if __name__ == "__main__":
    if sys.argv[1:] == ["--write-golden"]:
        write_golden()
    else:
        unittest.main()
