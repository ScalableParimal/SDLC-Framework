import datetime as dt
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import sdlc  # noqa: E402
from security_policy import confirmation_phrase  # noqa: E402


class TrackerCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "requirements").mkdir()
        (self.root / "requirements" / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.assertEqual(self.run_cli("init", "--name", "Demo"), 0)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sdlc.main(["--root", str(self.root), *argv])
        self.out, self.err = out.getvalue(), err.getvalue()
        return code

    def human(self, *argv, typed):
        with mock.patch.object(sys.stdin, "isatty", return_value=True), mock.patch(
            "builtins.input", return_value=typed
        ):
            return self.run_cli(*argv)

    def approve(self, gate):
        doc = self.root / "docs" / f"{gate}.md"
        doc.write_text("evidence\n", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", gate, "--artifact", str(doc), "--summary", "s"), 0, self.err)
        self.assertEqual(self.human("gate", "approve", gate, "--by", "Pat", typed=f"APPROVE {gate}"), 0, self.err)


class SdlcCliTest(TrackerCase):
    def test_init_detects_requirement_document(self):
        project = json.loads((self.root / ".sdlc" / "project.json").read_text())
        self.assertEqual(project["requirement_sources"], ["requirements/spec.md"])

    def test_approval_refused_without_interactive_human(self):
        self.run_cli("req", "add", "--title", "Login")
        (self.root / "docs" / "srs.md").write_text("x", encoding="utf-8")
        self.run_cli("gate", "request", "G1", "--artifact", "docs/srs.md", "--summary", "s")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("gate", "approve", "G1", "--by", "bot"), 2)
        self.assertIn("human", self.err)
        self.assertEqual(self.human("gate", "approve", "G1", "--by", "Pat", typed="yes"), 2)
        self.assertEqual(self.run_cli("gate", "check", "G1"), 1)

    def test_phase_and_gates_follow_order(self):
        self.run_cli("req", "add", "--title", "Login")
        self.assertEqual(self.run_cli("phase", "design"), 2)
        doc = self.root / "docs" / "d.md"
        doc.write_text("x", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", "G2", "--artifact", str(doc), "--summary", "s"), 2)
        self.approve("G1")
        self.assertEqual(self.run_cli("phase", "design"), 0)
        reqs = json.loads((self.root / ".sdlc" / "requirements.json").read_text())
        self.assertEqual(reqs[0]["status"], "baselined")

    def test_requirement_change_after_baseline_is_flagged(self):
        self.run_cli("req", "add", "--title", "Login")
        self.approve("G1")
        self.run_cli("req", "add", "--title", "Export")
        self.run_cli("req", "update", "REQ-001", "--priority", "should")
        statuses = [r["status"] for r in json.loads((self.root / ".sdlc" / "requirements.json").read_text())]
        self.assertEqual(statuses, ["change-pending", "change-pending"])

    def test_code_task_needs_plan_approval_and_evidence(self):
        self.run_cli("req", "add", "--title", "Login")
        self.assertEqual(self.run_cli("task", "add", "--title", "No trace"), 2)
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 2)
        self.approve("G1")
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 0)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "done"), 2)
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "pytest: 12 passed"), 0
        )

    def test_deployment_requires_release_gate_and_human_approval(self):
        self.run_cli("req", "add", "--title", "Login")
        plan = self.root / "docs" / "release" / "deploy.md"
        plan.write_text("plan", encoding="utf-8")
        self.assertEqual(self.run_cli("deploy", "request", "--env", "prod", "--version", "1.0", "--plan", str(plan)), 2)
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        for gate in ("G1", "G2", "G3"):
            self.approve(gate)
        self.assertEqual(self.run_cli("gate", "request", "G4", "--artifact", str(plan), "--summary", "s"), 2)
        self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "tests pass")
        self.approve("G4")
        self.assertEqual(self.run_cli("deploy", "request", "--env", "prod", "--version", "1.0", "--plan", str(plan)), 0)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 1)
        self.assertEqual(self.run_cli("deploy", "record", "D-001", "--result", "succeeded", "--evidence", "x"), 2)
        self.assertEqual(self.human("deploy", "approve", "D-001", "--by", "Pat", typed="DEPLOY D-001 TO prod"), 0)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 0)

    def test_validate_flags_must_requirement_without_task(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "user can sign in")
        self.run_cli("req", "add", "--title", "Audit", "--acceptance", "events logged")
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        for gate in ("G1", "G2", "G3"):
            self.approve(gate)
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("REQ-002", self.out)

    def test_validate_detects_hand_edited_approval(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "user can sign in")
        self.approve("G1")
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        path = self.root / ".sdlc" / "project.json"
        project = json.loads(path.read_text())
        project["gates"]["G2"]["status"] = "approved"
        path.write_text(json.dumps(project))
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("G2 is approved but history.jsonl has no matching human decision", self.out)

    def write_security_profile(self, mode="enforcement"):
        profile = self.root / "security-profile.yml"
        profile.write_text(
            "\n".join(
                [
                    "security:",
                    "  enabled: true",
                    f"  mode: {mode}",
                    "  stacks: auto",
                    "  scanners:",
                    "    sast: semgrep-ce",
                    "    sca_iac_container: trivy",
                    "    secrets: gitleaks",
                    "    dast: zap",
                    "  dast:",
                    "    enabled: false",
                    "    mode: passive",
                    "    environment: non-production",
                    "    target: null",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        return profile

    def write_security_report(self, status="findings", run_id="run-001"):
        report = self.root / "security.sarif"
        results = []
        if status == "findings":
            results.append(
                {
                    "partialFingerprints": {"agenticSdlc/v1": "semgrep:" + "a" * 64},
                    "properties": {"severity": "critical"},
                }
            )
        report.write_text(
            json.dumps(
                {
                    "version": "2.1.0",
                    "runs": [
                        {
                            "properties": {"scanStatus": status, "runId": run_id},
                            "results": results,
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        return report

    def test_req_010_enforcement_needs_typed_finding_decision(self):
        profile = self.write_security_profile()
        report = self.write_security_report()
        finding_id = "semgrep:" + "a" * 64
        args = (
            "security",
            "decision",
            "record",
            "--profile",
            str(profile),
            "--report",
            str(report),
            "--finding",
            finding_id,
            "--owner",
            "service team",
            "--rationale",
            "Temporary exception while upgrading the dependency.",
            "--mitigation",
            "Restrict the affected endpoint.",
            "--expires",
            (dt.datetime.now(dt.timezone.utc).date() + dt.timedelta(days=30)).isoformat(),
            "--by",
            "Pat",
        )

        self.assertEqual(
            self.run_cli("security", "policy", "check", "--profile", str(profile), "--report", str(report)),
            1,
        )
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*args), 2)
        self.assertFalse((self.root / ".sdlc" / "security-decisions.json").exists())

        phrase = confirmation_phrase("risk", finding_id)
        self.assertEqual(
            self.human(*args, typed="wrong confirmation"),
            2,
        )
        self.assertEqual(
            self.human(*args, typed=phrase),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("security", "policy", "check", "--profile", str(profile), "--report", str(report)),
            0,
            self.out,
        )
        self.assertIn("accepted", self.out.lower())

    def test_req_010_risk_decision_expiry_is_bounded(self):
        profile = self.write_security_profile()
        report = self.write_security_report()
        finding_id = "semgrep:" + "a" * 64
        expiry = (
            dt.datetime.now(dt.timezone.utc).date()
            + dt.timedelta(days=31)
        ).isoformat()
        self.assertEqual(
            self.run_cli(
                "security",
                "decision",
                "record",
                "--profile",
                str(profile),
                "--report",
                str(report),
                "--finding",
                finding_id,
                "--owner",
                "service team",
                "--rationale",
                "Temporary exception.",
                "--mitigation",
                "Restrict access.",
                "--expires",
                expiry,
                "--by",
                "Pat",
            ),
            2,
        )
        self.assertIn("30 days", self.err)
        self.assertFalse((self.root / ".sdlc" / "security-decisions.json").exists())

    def test_req_010_risk_decision_requires_enforcement_profile(self):
        profile = self.write_security_profile(mode="advisory")
        report = self.write_security_report()
        self.assertEqual(
            self.run_cli(
                "security",
                "decision",
                "record",
                "--profile",
                str(profile),
                "--report",
                str(report),
                "--finding",
                "semgrep:" + "a" * 64,
                "--owner",
                "service team",
                "--rationale",
                "Temporary exception.",
                "--mitigation",
                "Restrict access.",
                "--expires",
                (dt.datetime.now(dt.timezone.utc).date() + dt.timedelta(days=1)).isoformat(),
                "--by",
                "Pat",
            ),
            2,
        )
        self.assertIn("enabled profile", self.err)
        self.assertFalse((self.root / ".sdlc" / "security-decisions.json").exists())

    def test_req_010_incomplete_ack_is_bound_to_exact_report(self):
        profile = self.write_security_profile()
        report = self.write_security_report(status="incomplete")
        command = (
            "security",
            "decision",
            "acknowledge-incomplete",
            "--profile",
            str(profile),
            "--report",
            str(report),
            "--owner",
            "service team",
            "--rationale",
            "Continue unrelated work while the scanner is restored.",
            "--by",
            "Pat",
        )
        self.assertEqual(
            self.run_cli("security", "policy", "check", "--profile", str(profile), "--report", str(report)),
            1,
        )
        self.assertEqual(
            self.human(
                *command,
                typed=confirmation_phrase("incomplete", "run-001"),
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("security", "policy", "check", "--profile", str(profile), "--report", str(report)),
            0,
            self.out,
        )
        self.assertIn("incomplete", self.out.lower())

        data = json.loads(report.read_text(encoding="utf-8"))
        data["runs"][0]["properties"]["incompleteReasons"] = ["scanner timed out"]
        report.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(
            self.run_cli("security", "policy", "check", "--profile", str(profile), "--report", str(report)),
            1,
            self.out,
        )
        self.assertIn("acknowledgement", self.out.lower())

    def test_req_010_validate_detects_edited_security_decision(self):
        profile = self.write_security_profile()
        report = self.write_security_report()
        finding_id = "semgrep:" + "a" * 64
        expiry = (
            dt.datetime.now(dt.timezone.utc).date()
            + dt.timedelta(days=30)
        ).isoformat()
        command = (
            "security",
            "decision",
            "record",
            "--profile",
            str(profile),
            "--report",
            str(report),
            "--finding",
            finding_id,
            "--owner",
            "service team",
            "--rationale",
            "Temporary exception.",
            "--mitigation",
            "Restrict access.",
            "--expires",
            expiry,
            "--by",
            "Pat",
        )
        self.assertEqual(
            self.human(*command, typed=confirmation_phrase("risk", finding_id)),
            0,
            self.err,
        )
        state_path = self.root / ".sdlc" / "security-decisions.json"
        state = json.loads(state_path.read_text(encoding="utf-8"))
        state["decisions"][0]["rationale"] = "Edited without a human decision."
        state_path.write_text(json.dumps(state), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("security decision", self.out.lower())


class FakeGh:
    """Minimal in-memory stand-in for the gh CLI."""

    def __init__(self, issues=None):
        self.issues = issues or []
        self.calls = []

    def __call__(self, args, stdin=None):
        self.calls.append(args)
        if args[:2] == ["issue", "list"]:
            return json.dumps(self.issues)
        if args[:2] == ["issue", "create"]:
            number = len(self.issues) + 1
            title = args[args.index("--title") + 1]
            self.issues.append({"number": number, "state": "OPEN", "title": title, "body": stdin})
            return f"https://github.com/o/r/issues/{number}\n"
        issue = next((i for i in self.issues if str(i["number"]) == args[2]), None) if len(args) > 2 else None
        if args[:2] == ["issue", "edit"]:
            issue.update(title=args[args.index("--title") + 1], body=stdin)
        elif args[:2] == ["issue", "close"]:
            issue["state"] = "CLOSED"
        elif args[:2] == ["issue", "reopen"]:
            issue["state"] = "OPEN"
        return ""

    def mutations(self):
        return [c[:2] for c in self.calls if c[:2] != ["issue", "list"] and c[0] != "label"]


class IssuesSyncTest(TrackerCase):
    def sync(self, gh, *extra):
        with mock.patch.object(sdlc, "run_gh", gh):
            return self.run_cli("issues", "sync", *extra)

    def test_sync_creates_updates_and_closes(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "user can sign in")
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        self.run_cli("task", "add", "--title", "Old chore", "--type", "chore")
        self.run_cli("task", "update", "T-002", "--status", "cancelled")
        gh = FakeGh()

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertEqual(gh.mutations(), [])

        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [["issue", "create"]])
        self.assertIn("user can sign in", gh.issues[0]["body"])
        tasks = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertEqual(tasks[0]["issue"], 1)

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0)
        self.assertEqual(gh.mutations(), [])

        for gate in ("G1", "G2", "G3"):
            self.approve(gate)
        self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "pytest: 3 passed")
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0)
        self.assertEqual(gh.mutations(), [["issue", "edit"], ["issue", "close"]])
        self.assertIn("pytest: 3 passed", gh.issues[0]["body"])

    def test_sync_relinks_existing_issue_instead_of_duplicating(self):
        self.run_cli("task", "add", "--title", "Scaffold", "--type", "chore")
        gh = FakeGh([{"number": 7, "state": "CLOSED", "title": "[T-001] Scaffold",
                      "body": "<!-- sdlc:T-001 -->\nold"}])
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [["issue", "edit"], ["issue", "reopen"]])
        tasks = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertEqual(tasks[0]["issue"], 7)


if __name__ == "__main__":
    unittest.main()
