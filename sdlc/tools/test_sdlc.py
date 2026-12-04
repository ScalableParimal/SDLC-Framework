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
        self.assertIsNone(project["github_project"])

    def test_req_017_project_target_configuration(self):
        self.assertEqual(self.run_cli("project", "set", "octocat/42"), 0, self.err)
        project_path = self.root / ".sdlc" / "project.json"
        project = json.loads(project_path.read_text())
        self.assertEqual(project["github_project"], "octocat/42")
        self.assertEqual(self.run_cli("project", "show"), 0, self.err)
        self.assertIn("octocat/42", self.out)

        self.assertEqual(self.run_cli("project", "set", "invalid"), 2)
        self.assertIn("OWNER/NUMBER", self.err)
        self.assertEqual(json.loads(project_path.read_text())["github_project"], "octocat/42")

        self.assertEqual(self.run_cli("project", "clear"), 0, self.err)
        self.assertIsNone(json.loads(project_path.read_text())["github_project"])
        self.assertEqual(self.run_cli("project", "show"), 0, self.err)
        self.assertIn("not configured", self.out)

    def test_req_017_project_setting_is_backward_compatible(self):
        path = self.root / ".sdlc" / "project.json"
        project = json.loads(path.read_text())
        project.pop("github_project")
        path.write_text(json.dumps(project))
        self.assertEqual(self.run_cli("project", "show"), 0, self.err)
        self.assertIn("not configured", self.out)

        project["github_project"] = "invalid"
        path.write_text(json.dumps(project))
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("Configured GitHub Project must use OWNER/NUMBER format", self.out)

    def test_req_014_milestones_track_task_assignments_and_status_counts(self):
        self.assertEqual(
            self.run_cli("milestone", "add", "--id", "m6", "--title", "Tracker foundation", "--due", "2026-12-10"),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("task", "add", "--type", "chore", "--title", "Todo task", "--milestone", "M6"),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("task", "add", "--type", "chore", "--title", "Active task"),
            0,
            self.err,
        )
        self.assertEqual(self.run_cli("task", "update", "T-002", "--milestone", "M6"), 0, self.err)
        self.assertEqual(self.run_cli("task", "update", "T-002", "--status", "in-progress"), 0, self.err)

        self.assertEqual(self.run_cli("milestone", "list"), 0, self.err)
        self.assertIn("M6", self.out)
        self.assertIn("due 2026-12-10", self.out)
        self.assertIn("todo=1", self.out)
        self.assertIn("in-progress=1", self.out)
        for status in sdlc.TASK_STATUSES:
            self.assertIn(f"{status}=", self.out)
        self.assertEqual(self.run_cli("task", "list"), 0, self.err)
        self.assertIn("M6", self.out)

    def test_req_014_milestone_input_is_validated(self):
        self.assertEqual(
            self.run_cli("milestone", "add", "--id", "bad", "--title", "Invalid ID"),
            2,
        )
        self.assertIn("M<number>", self.err)
        self.assertEqual(
            self.run_cli("milestone", "add", "--id", "M6", "--title", "Milestone", "--due", "2026-02-30"),
            2,
        )
        self.assertIn("valid calendar date", self.err)
        self.assertEqual(self.run_cli("milestone", "add", "--id", "M6", "--title", "Milestone"), 0, self.err)
        self.assertEqual(self.run_cli("milestone", "add", "--id", "m6", "--title", "Duplicate"), 2)
        self.assertIn("already exists", self.err)
        self.assertEqual(
            self.run_cli("task", "add", "--type", "chore", "--title", "Unknown milestone task", "--milestone", "M99"),
            2,
        )
        self.assertIn("Unknown milestone M99", self.err)

    def test_req_014_validate_rejects_unknown_task_milestone(self):
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Milestone")
        self.run_cli("task", "add", "--type", "chore", "--title", "Assigned task", "--milestone", "M6")
        path = self.root / ".sdlc" / "tasks.json"
        tasks = json.loads(path.read_text())
        tasks[0]["milestone"] = "M99"
        path.write_text(json.dumps(tasks))

        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("T-001 references unknown milestone M99", self.out)

    def test_req_014_existing_project_without_milestones_file_loads(self):
        path = self.root / ".sdlc" / "milestones.json"
        path.unlink()
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertEqual(self.run_cli("milestone", "list"), 0, self.err)
        self.assertIn("No milestones defined", self.out)
        self.assertEqual(self.run_cli("milestone", "add", "--id", "M6", "--title", "New milestone"), 0, self.err)
        self.assertTrue(path.exists())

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

    def __init__(self, issues=None, auth_scopes=None):
        self.issues = issues or []
        self.labels = set()
        self.milestones = []
        self.auth_scopes = auth_scopes if auth_scopes is not None else ["repo", "project"]
        self.calls = []
        self.graphql_write_indices = set()
        self.project = {"id": "PROJECT_42", "fields": [], "items": []}
        self.project_field_sequence = 1
        self.project_item_sequence = 1
        self.project_option_sequence = 1
        self.project_error = None
        self.project_owner_type = "Organization"

    def __call__(self, args, stdin=None):
        self.calls.append(args)
        if args[:2] == ["issue", "list"]:
            for issue in self.issues:
                issue.setdefault("id", f"NODE_{issue['number']}")
                issue.setdefault("parent", None)
                issue.setdefault("labels", [])
                issue.setdefault("milestone", None)
            return json.dumps(self.issues)
        if args[:2] == ["label", "list"]:
            return json.dumps([{"name": name} for name in sorted(self.labels)])
        if args[:2] == ["label", "create"]:
            self.labels.add(args[2])
            return ""
        if args[:2] == ["auth", "status"]:
            return json.dumps(self.auth_scopes)
        if args[:2] == ["issue", "create"]:
            number = len(self.issues) + 1
            title = args[args.index("--title") + 1]
            labels = []
            if "--label" in args:
                labels = [
                    args[index + 1]
                    for index, value in enumerate(args[:-1])
                    if value == "--label"
                ]
            milestone = None
            if "--milestone" in args:
                milestone_title = args[args.index("--milestone") + 1]
                milestone = next(
                    (item for item in self.milestones if item["title"] == milestone_title),
                    None,
                )
            self.issues.append({
                "id": f"NODE_{number}", "number": number, "parent": None,
                "state": "OPEN", "title": title, "body": stdin,
                "labels": [{"name": label} for label in labels],
                "milestone": {"title": milestone_title} if milestone else None,
            })
            return f"https://github.com/o/r/issues/{number}\n"
        if args[:2] == ["api", "graphql"]:
            if stdin is not None:
                payload = json.loads(stdin)
                query = payload["query"]
                variables = payload.get("variables", {})
            else:
                variables = {}
                for index, value in enumerate(args[:-1]):
                    if value in ("-f", "-F") and "=" in args[index + 1]:
                        key, content = args[index + 1].split("=", 1)
                        variables[key] = content
                query = variables.get("query", "")
            if query.lstrip().startswith("mutation"):
                self.graphql_write_indices.add(len(self.calls) - 1)
            if self.project_error and "projectV2(number:" in query:
                return json.dumps({"errors": [{"message": self.project_error}]})

            if "items(first:" in query:
                return json.dumps({"data": {"node": {
                    "items": {
                        "nodes": [self._project_item_response(item) for item in self.project["items"]],
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                    }
                }}})
            if "projectV2(number:" in query:
                if self.project_owner_type == "User" and "organization(login:" in query:
                    return json.dumps({"errors": [{
                        "message": "Could not resolve to an Organization with the given login.",
                    }]})
                project = {
                    "id": self.project["id"],
                    "fields": {"nodes": self.project["fields"]},
                }
                if "repositoryOwner(login:" in query:
                    return json.dumps({"data": {"repositoryOwner": {
                        "projectV2": project if f"... on {self.project_owner_type}" in query else None,
                    }}})
                return json.dumps({"data": {"organization": {"projectV2": project}}})
            if "createProjectV2Field" in query:
                field_type = variables["dataType"]
                field = {
                    "id": f"PROJECT_FIELD_{self.project_field_sequence}",
                    "name": variables["name"],
                    "__typename": (
                        "ProjectV2SingleSelectField"
                        if field_type == "SINGLE_SELECT" else "ProjectV2Field"
                    ),
                    "dataType": field_type,
                }
                self.project_field_sequence += 1
                if field_type == "SINGLE_SELECT":
                    field["options"] = [
                        self._new_project_option(option)
                        for option in variables.get("options") or []
                    ]
                self.project["fields"].append(field)
                return json.dumps({"data": {"createProjectV2Field": {"projectV2Field": field}}})
            if "updateProjectV2Field" in query:
                field = next(
                    item for item in self.project["fields"]
                    if item["id"] == variables["fieldId"]
                )
                previous = {option["id"]: option for option in field["options"]}
                field["options"] = [
                    previous[option["id"]]
                    if option.get("id") in previous
                    else self._new_project_option(option)
                    for option in variables.get("options") or []
                ]
                return json.dumps({"data": {"updateProjectV2Field": {"projectV2Field": field}}})
            if "addProjectV2ItemById" in query:
                item = next(
                    (entry for entry in self.project["items"]
                     if entry["content_id"] == variables["contentId"]),
                    None,
                )
                if item is None:
                    item = {
                        "id": f"PROJECT_ITEM_{self.project_item_sequence}",
                        "content_id": variables["contentId"],
                        "field_values": {},
                    }
                    self.project_item_sequence += 1
                    self.project["items"].append(item)
                return json.dumps({"data": {"addProjectV2ItemById": {"item": {"id": item["id"]}}}})
            if "updateProjectV2ItemFieldValue" in query:
                item = next(
                    entry for entry in self.project["items"]
                    if entry["id"] == variables["itemId"]
                )
                field = next(
                    entry for entry in self.project["fields"]
                    if entry["id"] == variables["fieldId"]
                )
                item["field_values"][field["name"]] = (
                    {"singleSelectOptionId": variables["optionId"]}
                    if "singleSelectOptionId" in query
                    else {"text": variables["text"]}
                )
                return json.dumps({"data": {"updateProjectV2ItemFieldValue": {"projectV2Item": {"id": item["id"]}}}})
            if "clearProjectV2ItemFieldValue" in query:
                item = next(
                    entry for entry in self.project["items"]
                    if entry["id"] == variables["itemId"]
                )
                field = next(
                    entry for entry in self.project["fields"]
                    if entry["id"] == variables["fieldId"]
                )
                item["field_values"].pop(field["name"], None)
                return json.dumps({"data": {"clearProjectV2ItemFieldValue": {"projectV2Item": {"id": item["id"]}}}})
            if "addSubIssue" in query:
                child = next(issue for issue in self.issues if issue["id"] == variables["subIssueId"])
                parent = next(issue for issue in self.issues if issue["id"] == variables["parentId"])
                child["parent"] = {"id": parent["id"], "number": parent["number"]}
                return "{}"
            if "removeSubIssue" in query:
                child = next(issue for issue in self.issues if issue["id"] == variables["subIssueId"])
                child["parent"] = None
                return "{}"
            return "{}"

        if args[:1] == ["api"]:
            endpoint = args[1]
            method = args[args.index("--method") + 1] if "--method" in args else "GET"
            fields = {}
            for index, value in enumerate(args[:-1]):
                if value in ("-f", "-F") and "=" in args[index + 1]:
                    key, content = args[index + 1].split("=", 1)
                    fields[key] = None if value == "-F" and content == "null" else content
            if method == "POST":
                milestone = {"number": len(self.milestones) + 1, **fields}
                self.milestones.append(milestone)
                return json.dumps(milestone)
            if method == "PATCH":
                number = int(endpoint.rsplit("/", 1)[1])
                milestone = next(item for item in self.milestones if item["number"] == number)
                milestone.update(fields)
                return json.dumps(milestone)
            return json.dumps(self.milestones)
        issue = next((i for i in self.issues if str(i["number"]) == args[2]), None) if len(args) > 2 else None
        if args[:2] == ["issue", "edit"]:
            if "--title" in args:
                issue["title"] = args[args.index("--title") + 1]
            if "--body-file" in args:
                issue["body"] = stdin
            for index, value in enumerate(args[:-1]):
                if value == "--add-label":
                    label = args[index + 1]
                    if label not in [item["name"] for item in issue["labels"]]:
                        issue["labels"].append({"name": label})
                elif value == "--remove-label":
                    label = args[index + 1]
                    issue["labels"] = [
                        item for item in issue["labels"] if item["name"] != label
                    ]
            if "--milestone" in args:
                title = args[args.index("--milestone") + 1]
                issue["milestone"] = {"title": title}
            elif "--remove-milestone" in args:
                issue["milestone"] = None
        elif args[:2] == ["issue", "close"]:
            issue["state"] = "CLOSED"
        elif args[:2] == ["issue", "reopen"]:
            issue["state"] = "OPEN"
        return ""

    def mutations(self):
        return [
            call[:2]
            for index, call in enumerate(self.calls)
            if call[:2] not in (["issue", "list"], ["auth", "status"])
            and call[0] != "label"
            and not (call[0] == "api" and call[1] == "graphql"
                     and index not in self.graphql_write_indices)
            and not (call[0] == "api" and call[1] != "graphql"
                     and "--method" not in call)
        ]

    def _new_project_option(self, option):
        created = {
            "id": f"PROJECT_OPTION_{self.project_option_sequence}",
            "name": option["name"],
            "color": option.get("color", "GRAY"),
            "description": option.get("description"),
        }
        self.project_option_sequence += 1
        return created

    def _project_item_response(self, item):
        issue = next(
            (entry for entry in self.issues if entry["id"] == item["content_id"]),
            None,
        )
        field_values = []
        for field_name, value in item["field_values"].items():
            field = next(
                entry for entry in self.project["fields"]
                if entry["name"] == field_name
            )
            response = {"field": {"id": field["id"], "name": field_name}}
            if "singleSelectOptionId" in value:
                option = next(
                    entry for entry in field["options"]
                    if entry["id"] == value["singleSelectOptionId"]
                )
                response.update(name=option["name"], optionId=option["id"])
            else:
                response["text"] = value["text"]
            field_values.append(response)
        return {
            "id": item["id"],
            "isArchived": False,
            "content": {
                "id": item["content_id"],
                "url": f"https://github.com/o/r/issues/{issue['number']}" if issue else "",
            },
            "fieldValues": {"nodes": field_values},
        }


class IssuesSyncTest(TrackerCase):
    def sync(self, gh, *extra):
        with mock.patch.object(sdlc, "run_gh", gh):
            return self.run_cli("issues", "sync", *extra)

    def test_req_018_dry_run_counts_close_after_creating_cancelled_issue(self):
        self.run_cli("task", "add", "--type", "chore", "--title", "Cancelled work")
        self.run_cli("task", "update", "T-001", "--status", "cancelled")
        gh = FakeGh()

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("[dry-run] create issue for T-001", self.out)
        self.assertIn("[dry-run] close new issue for T-001", self.out)
        self.assertIn("Dry run: created=1, updated=0, closed=1", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(gh.issues, [])

    def tracker_snapshot(self):
        state_dir = self.root / ".sdlc"
        return {
            path.name: path.read_bytes()
            for path in state_dir.iterdir()
            if path.is_file()
        }

    def test_sync_creates_updates_and_closes(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "user can sign in")
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        self.run_cli("task", "add", "--title", "Old chore", "--type", "chore")
        self.run_cli("task", "update", "T-002", "--status", "cancelled")
        gh = FakeGh()

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertEqual(gh.mutations(), [])

        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(
            gh.mutations(),
            [
                ["issue", "create"], ["issue", "create"], ["issue", "create"],
                ["issue", "close"], ["api", "graphql"],
            ],
        )
        self.assertIn("user can sign in", gh.issues[0]["body"])
        tasks = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertEqual(tasks[0]["issue"], 2)

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0)
        self.assertEqual(gh.mutations(), [])

        for gate in ("G1", "G2", "G3"):
            self.approve(gate)
        self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "pytest: 3 passed")
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0)
        self.assertEqual(
            gh.mutations(),
            [["issue", "edit"], ["issue", "close"], ["issue", "edit"], ["issue", "close"]],
        )
        self.assertIn("pytest: 3 passed", gh.issues[1]["body"])

    def test_req_015_sync_creates_and_reconciles_milestone_requirement_and_task_issues(self):
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation")
        self.run_cli("req", "add", "--title", "Track work", "--acceptance", "milestones are visible")
        self.run_cli(
            "task", "add", "--title", "Implement milestone tracking", "--req", "REQ-001",
            "--milestone", "M6",
        )
        self.run_cli("task", "add", "--type", "chore", "--title", "Unlinked task", "--milestone", "M6")
        gh = FakeGh()

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("create issue for M6", self.out)
        self.assertIn("create issue for REQ-001", self.out)
        self.assertIn("link REQ-001 under M6", self.out)
        self.assertIn("link T-001 under REQ-001", self.out)
        self.assertEqual(gh.mutations(), [])
        task_state = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertTrue(all("issue" not in task for task in task_state))

        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(len(gh.issues), 4)
        bodies = "\n".join(issue["body"] for issue in gh.issues)
        for marker in ("sdlc:M6", "sdlc:REQ-001", "sdlc:T-001", "sdlc:T-002"):
            self.assertIn(marker, bodies)
        self.assertIn("milestones are visible", gh.issues[1]["body"])
        self.assertIn("Implement milestone tracking", gh.issues[1]["body"])
        self.assertEqual(gh.issues[1]["parent"]["id"], gh.issues[0]["id"])
        self.assertEqual(gh.issues[2]["parent"]["id"], gh.issues[1]["id"])
        self.assertEqual(gh.issues[3]["parent"]["id"], gh.issues[0]["id"])

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_015_parent_status_rollup_and_reopen(self):
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation")
        self.run_cli("req", "add", "--title", "Track work")
        self.run_cli(
            "task", "add", "--type", "chore", "--title", "Deliver tracker",
            "--req", "REQ-001", "--milestone", "M6",
        )
        self.run_cli("task", "update", "T-001", "--status", "blocked")
        gh = FakeGh()

        self.assertEqual(self.sync(gh), 0, self.err)
        epic, feature = gh.issues[0], gh.issues[1]
        self.assertIn("status: **Blocked**", epic["body"])
        self.assertIn("delivery: **Blocked**", feature["body"])
        self.assertEqual(epic["state"], "OPEN")
        self.assertEqual(feature["state"], "OPEN")

        for task_status, parent_status in (
            ("in-progress", "In progress"),
            ("review", "In review"),
            ("blocked", "Blocked"),
        ):
            self.run_cli("task", "update", "T-001", "--status", task_status)
            self.assertEqual(self.sync(gh), 0, self.err)
            self.assertIn(f"status: **{parent_status}**", epic["body"])
            self.assertIn(f"delivery: **{parent_status}**", feature["body"])

        self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "tests pass")
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertIn("status: **Done**", epic["body"])
        self.assertIn("delivery: **Done**", feature["body"])
        self.assertEqual(epic["state"], "CLOSED")
        self.assertEqual(feature["state"], "CLOSED")

        self.run_cli("task", "update", "T-001", "--status", "todo")
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(epic["state"], "OPEN")
        self.assertEqual(feature["state"], "OPEN")

    def test_req_015_sync_moves_feature_to_earliest_assigned_milestone(self):
        self.run_cli("milestone", "add", "--id", "M6", "--title", "First milestone")
        self.run_cli("milestone", "add", "--id", "M7", "--title", "Second milestone")
        self.run_cli("req", "add", "--title", "Track work")
        self.run_cli(
            "task", "add", "--title", "First task", "--req", "REQ-001", "--milestone", "M6",
        )
        self.run_cli(
            "task", "add", "--title", "Second task", "--req", "REQ-001", "--milestone", "M7",
        )
        gh = FakeGh()
        self.assertEqual(self.sync(gh), 0, self.err)
        epic_m6, epic_m7, feature = gh.issues[0], gh.issues[1], gh.issues[2]
        self.assertEqual(feature["parent"]["id"], epic_m6["id"])

        self.run_cli("task", "update", "T-001", "--milestone", "M7")
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(feature["parent"]["id"], epic_m7["id"])
        self.assertIn(["api", "graphql"], gh.mutations())

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_016_syncs_type_priority_labels_and_github_milestones(self):
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation", "--due", "2026-12-10")
        self.run_cli("req", "add", "--title", "Critical work", "--priority", "must")
        self.run_cli("req", "add", "--title", "Important work", "--priority", "should")
        self.run_cli(
            "task", "add", "--type", "change", "--title", "Mixed priority",
            "--req", "REQ-001", "--req", "REQ-002", "--milestone", "M6",
        )
        self.run_cli(
            "task", "add", "--type", "bug", "--title", "Fix defect",
            "--req", "REQ-002", "--milestone", "M6",
        )
        gh = FakeGh()

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("create GitHub milestone M6", self.out)
        self.assertIn("create label type:epic", self.out)
        self.assertIn("type:task", self.out)
        self.assertIn("priority:must", self.out)
        self.assertIn("milestone Tracker foundation", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(gh.labels, set())
        self.assertEqual(gh.milestones, [])
        task_state = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertTrue(all("issue" not in item for item in task_state))

        self.assertEqual(self.sync(gh), 0, self.err)
        milestone = gh.milestones[0]
        self.assertEqual(milestone["title"], "Tracker foundation")
        self.assertIn("sdlc:M6", milestone["description"])
        self.assertEqual(milestone["due_on"], "2026-12-10T00:00:00Z")
        epic, feature, second_feature, task, bug = gh.issues
        self.assertEqual(
            {label["name"] for label in epic["labels"]},
            {"sdlc", "type:epic"},
        )
        self.assertEqual(
            {label["name"] for label in feature["labels"]},
            {"sdlc", "type:feature", "priority:must"},
        )
        self.assertEqual(
            {label["name"] for label in task["labels"]},
            {"sdlc", "type:task", "priority:must"},
        )
        self.assertEqual(
            {label["name"] for label in bug["labels"]},
            {"sdlc", "type:bug", "priority:should"},
        )
        self.assertIsNone(epic["milestone"])
        self.assertEqual(feature["milestone"]["title"], "Tracker foundation")
        self.assertEqual(task["milestone"]["title"], "Tracker foundation")
        self.assertEqual(bug["milestone"]["title"], "Tracker foundation")

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

        milestone_path = self.root / ".sdlc" / "milestones.json"
        milestones = json.loads(milestone_path.read_text())
        milestones[0]["title"] = "Updated tracker foundation"
        milestones[0]["due_date"] = "2026-12-20"
        milestone_path.write_text(json.dumps(milestones))
        requirement_path = self.root / ".sdlc" / "requirements.json"
        requirements = json.loads(requirement_path.read_text())
        requirements[0]["priority"] = "could"
        requirement_path.write_text(json.dumps(requirements))

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(len(gh.milestones), 1)
        self.assertEqual(gh.milestones[0]["title"], "Updated tracker foundation")
        self.assertEqual(gh.milestones[0]["due_on"], "2026-12-20T00:00:00Z")
        self.assertIn(["api", "repos/{owner}/{repo}/milestones/1"], gh.mutations())
        self.assertIn("priority:could", {label["name"] for label in feature["labels"]})
        self.assertIn("priority:should", {label["name"] for label in task["labels"]})
        self.assertEqual(feature["milestone"]["title"], "Updated tracker foundation")
        self.assertEqual(task["milestone"]["title"], "Updated tracker foundation")
        for issue in gh.issues:
            names = {label["name"] for label in issue["labels"]}
            self.assertIn("sdlc", names)
            self.assertEqual(sum(name.startswith("type:") for name in names), 1)

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_016_migrates_legacy_type_label_and_clears_stale_milestone(self):
        self.run_cli("req", "add", "--title", "Requirement")
        self.run_cli("task", "add", "--type", "feature", "--title", "Old task", "--req", "REQ-001")
        legacy = {
            "number": 7,
            "state": "OPEN",
            "title": "[T-001] Old task",
            "body": "<!-- sdlc:T-001 -->\nold",
            "labels": [
                {"name": "sdlc"}, {"name": "sdlc:feature"},
                {"name": "priority:could"}, {"name": "team:backend"},
            ],
            "milestone": {"title": "Removed milestone"},
        }
        gh = FakeGh([legacy])

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("remove label sdlc:feature from #7", self.out)
        self.assertIn("remove label priority:could from #7", self.out)
        self.assertIn("add label type:task to #7", self.out)
        self.assertIn("add label priority:must to #7", self.out)
        self.assertIn("remove milestone from #7", self.out)
        self.assertEqual(gh.mutations(), [])

        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(
            {label["name"] for label in legacy["labels"]},
            {"sdlc", "type:task", "priority:must", "team:backend"},
        )
        self.assertIsNone(legacy["milestone"])

    def test_sync_relinks_existing_issue_instead_of_duplicating(self):
        self.run_cli("task", "add", "--title", "Scaffold", "--type", "chore")
        gh = FakeGh([{"number": 7, "state": "CLOSED", "title": "[T-001] Scaffold",
                      "body": "<!-- sdlc:T-001 -->\nold"}])
        before = self.tracker_snapshot()
        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("update #7 (T-001)", self.out)
        self.assertIn("reopen #7: T-001", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(self.tracker_snapshot(), before)

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [["issue", "edit"], ["issue", "reopen"]])
        self.assertEqual(len(gh.issues), 1)
        tasks = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertEqual(tasks[0]["issue"], 7)

    def test_req_017_project_override_validates_scope_without_project_writes(self):
        self.run_cli("project", "set", "octocat/42")
        gh = FakeGh()

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("GitHub Project target octocat/42", self.out)
        self.assertTrue(any(call[:2] == ["auth", "status"] for call in gh.calls))
        self.assertEqual(gh.mutations(), [])

        gh.calls.clear()
        self.assertEqual(self.sync(gh, "--project", "other/7", "--dry-run"), 0, self.err)
        self.assertIn("GitHub Project target other/7", self.out)
        self.assertEqual(gh.mutations(), [])

    def test_req_017_project_sync_reports_missing_scope_before_issue_requests(self):
        self.run_cli("project", "set", "octocat/42")
        gh = FakeGh(auth_scopes=["repo", "read:org"])

        self.assertEqual(self.sync(gh, "--dry-run"), 2)
        self.assertIn("gh auth refresh -s project", self.err)
        self.assertEqual([call[:2] for call in gh.calls], [["auth", "status"]])

    def test_req_017_project_sync_parses_gh_scope_string(self):
        self.run_cli("project", "set", "octocat/42")
        gh = FakeGh()

        def gh_with_real_scope_output(args, stdin=None):
            if args[:2] == ["auth", "status"]:
                gh.calls.append(args)
                return "gist, read:org, repo\n"
            return gh(args, stdin)

        self.assertEqual(self.sync(gh_with_real_scope_output, "--dry-run"), 2)
        self.assertIn("gh auth refresh -s project", self.err)
        self.assertEqual([call[:2] for call in gh.calls], [["auth", "status"]])

    def test_req_017_syncs_project_items_and_fields_idempotently(self):
        self.run_cli("project", "set", "octocat/42")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Delivery")
        self.run_cli("req", "add", "--title", "Sign in", "--priority", "should")
        self.run_cli(
            "task", "add", "--type", "chore", "--title", "Build sign in", "--req", "REQ-001",
            "--milestone", "M6", "--estimate", "3d",
        )
        self.run_cli(
            "task", "add", "--type", "bug", "--title", "Cancelled issue",
            "--milestone", "M6",
        )
        self.run_cli("task", "update", "T-001", "--status", "in-progress")
        self.run_cli("task", "update", "T-002", "--status", "cancelled")
        gh = FakeGh()
        gh.project["fields"].append({
            "id": "CUSTOM_STATUS",
            "name": "Status",
            "__typename": "ProjectV2SingleSelectField",
            "dataType": "SINGLE_SELECT",
            "options": [
                {"id": "STATUS_TODO", "name": "Todo", "color": "GRAY", "description": None},
                {"id": "STATUS_CUSTOM", "name": "Custom", "color": "BLUE", "description": "Keep me"},
            ],
        })

        before = self.tracker_snapshot()
        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("add options to Project field Status", self.out)
        self.assertIn("create Project field Tracker Type (SINGLE_SELECT", self.out)
        self.assertNotIn("create Project field Type ", self.out)
        self.assertIn("create Project field Requirement (TEXT)", self.out)
        self.assertIn("set planned issue T-001 Project field Estimate=3d", self.out)
        self.assertIn("set planned issue T-002 Project field Status=Cancelled", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(len(gh.project["fields"]), 1)
        self.assertEqual(gh.project["items"], [])
        self.assertEqual(self.tracker_snapshot(), before)
        tasks = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertTrue(all("issue" not in task for task in tasks))

        self.assertEqual(self.sync(gh), 0, self.err)
        status = next(field for field in gh.project["fields"] if field["name"] == "Status")
        self.assertEqual(
            {option["id"] for option in status["options"] if option["name"] in ("Todo", "Custom")},
            {"STATUS_TODO", "STATUS_CUSTOM"},
        )
        self.assertEqual(len(gh.project["fields"]), 6)
        self.assertEqual(len(gh.project["items"]), 4)

        def project_item(task_id):
            issue = next(item for item in gh.issues if f"sdlc:{task_id}" in item["body"])
            return next(
                item for item in gh.project["items"]
                if item["content_id"] == issue["id"]
            )

        def project_value(item, field_name):
            value = item["field_values"].get(field_name)
            if value is None:
                return None
            if "singleSelectOptionId" in value:
                field = next(field for field in gh.project["fields"] if field["name"] == field_name)
                return next(
                    option["name"] for option in field["options"]
                    if option["id"] == value["singleSelectOptionId"]
                )
            return value["text"]

        feature_item = project_item("REQ-001")
        epic_item = project_item("M6")
        task_item = project_item("T-001")
        cancelled_item = project_item("T-002")
        self.assertEqual(project_value(epic_item, "Status"), "In progress")
        self.assertEqual(project_value(epic_item, "Tracker Type"), "epic")
        self.assertEqual(project_value(epic_item, "Milestone"), "M6")
        self.assertEqual(project_value(feature_item, "Priority"), "should")
        self.assertEqual(project_value(feature_item, "Requirement"), "REQ-001")
        self.assertEqual(project_value(task_item, "Tracker Type"), "chore")
        self.assertEqual(project_value(task_item, "Status"), "In progress")
        self.assertEqual(project_value(task_item, "Estimate"), "3d")
        self.assertEqual(project_value(task_item, "Requirement"), "REQ-001")
        self.assertEqual(project_value(cancelled_item, "Status"), "Cancelled")
        self.assertIsNone(project_value(cancelled_item, "Priority"))

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

        stale_status = next(
            option for option in status["options"] if option["name"] == "Todo"
        )
        task_item["field_values"]["Status"] = {
            "singleSelectOptionId": stale_status["id"]
        }
        task_item["field_values"]["Requirement"] = {"text": "REQ-999"}
        tracker_before_dry_run = self.tracker_snapshot()
        project_before_dry_run = json.dumps(gh.project, sort_keys=True)
        gh.calls.clear()
        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("Project field Status=In progress", self.out)
        self.assertIn("Project field Requirement=REQ-001", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(json.dumps(gh.project, sort_keys=True), project_before_dry_run)
        self.assertEqual(self.tracker_snapshot(), tracker_before_dry_run)

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertTrue(gh.mutations())
        self.assertEqual(project_value(task_item, "Status"), "In progress")
        self.assertEqual(project_value(task_item, "Requirement"), "REQ-001")
        persisted_tasks = json.loads(
            (self.root / ".sdlc" / "tasks.json").read_text()
        )
        self.assertEqual(persisted_tasks[0]["status"], "in-progress")

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

        tasks_path = self.root / ".sdlc" / "tasks.json"
        tasks = json.loads(tasks_path.read_text())
        tasks[0]["estimate"] = ""
        tasks[0]["requirements"] = []
        tasks[0]["milestone"] = None
        tasks_path.write_text(json.dumps(tasks))
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertIn(["api", "graphql"], gh.mutations())
        self.assertIsNone(project_value(task_item, "Estimate"))
        self.assertIsNone(project_value(task_item, "Priority"))
        self.assertIsNone(project_value(task_item, "Requirement"))
        self.assertIsNone(project_value(task_item, "Milestone"))

    def test_req_017_rejects_incompatible_project_field_before_project_writes(self):
        self.run_cli("project", "set", "octocat/42")
        gh = FakeGh()
        gh.project["fields"].append({
            "id": "STATUS_TEXT",
            "name": "Status",
            "__typename": "ProjectV2Field",
            "dataType": "TEXT",
        })

        self.assertEqual(self.sync(gh, "--dry-run"), 2)
        self.assertIn("field 'Status' has type 'TEXT'; expected SINGLE_SELECT", self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_017_preserves_builtin_project_milestone(self):
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Delivery")
        gh = FakeGh()
        builtin = {
            "id": "NATIVE_MILESTONE",
            "name": "Milestone",
            "__typename": "ProjectV2Field",
            "dataType": "MILESTONE",
        }
        gh.project["fields"].append(builtin)
        target = ("--project", "octocat/42")

        self.assertEqual(self.sync(gh, *target, "--dry-run"), 0, self.err)
        self.assertIn("create Project field Tracker Milestone (TEXT)", self.out)
        self.assertIn("Project field Tracker Milestone=M6", self.out)
        self.assertEqual(gh.mutations(), [])

        self.assertEqual(self.sync(gh, *target), 0, self.err)
        self.assertEqual(gh.project["fields"][0], builtin)
        values = gh.project["items"][0]["field_values"]
        self.assertEqual(values["Tracker Milestone"], {"text": "M6"})
        self.assertNotIn("Milestone", values)

        gh.calls.clear()
        self.assertEqual(self.sync(gh, *target), 0, self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_017_preserves_numeric_project_estimate(self):
        self.run_cli("task", "add", "--type", "chore", "--title", "Delivery", "--estimate", "3d")
        gh = FakeGh()
        numeric = {
            "id": "NUMERIC_ESTIMATE",
            "name": "Estimate",
            "__typename": "ProjectV2Field",
            "dataType": "NUMBER",
        }
        gh.project["fields"].append(numeric)
        target = ("--project", "octocat/42")

        self.assertEqual(self.sync(gh, *target, "--dry-run"), 0, self.err)
        self.assertIn("create Project field Tracker Estimate (TEXT)", self.out)
        self.assertIn("Project field Tracker Estimate=3d", self.out)
        self.assertEqual(gh.mutations(), [])

        self.assertEqual(self.sync(gh, *target), 0, self.err)
        self.assertEqual(gh.project["fields"][0], numeric)
        values = gh.project["items"][0]["field_values"]
        self.assertEqual(values["Tracker Estimate"], {"text": "3d"})
        self.assertNotIn("Estimate", values)

    def test_req_017_previews_user_owned_project_without_mutation(self):
        gh = FakeGh()
        gh.project_owner_type = "User"
        before = self.tracker_snapshot()

        self.assertEqual(self.sync(gh, "--project", "octocat/42", "--dry-run"), 0, self.err)
        self.assertIn("[dry-run] create Project field", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(self.tracker_snapshot(), before)

    def test_req_018_project_read_failure_is_reported_without_mutation(self):
        self.run_cli("project", "set", "octocat/42")
        self.run_cli("task", "add", "--title", "Existing work", "--type", "chore")
        gh = FakeGh()
        gh.project_error = "Project is inaccessible"
        before = self.tracker_snapshot()

        self.assertEqual(self.sync(gh, "--dry-run"), 2)
        self.assertIn("GitHub GraphQL request failed: Project is inaccessible", self.err)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(self.tracker_snapshot(), before)


if __name__ == "__main__":
    unittest.main()
