import datetime as dt
import io
import json
import sys
from contextlib import redirect_stderr
from unittest import mock

from test_sdlc import FakeGh, TrackerCase, sdlc
import sdlc_cli.qa  # noqa: E402
import sdlc_cli.seams  # noqa: E402
import sdlc_cli.verification_runner  # noqa: E402


class QaSettingsTest(TrackerCase):
    def test_req_073_through_076_missing_qa_state_is_disabled_and_read_only(self):
        state_dir = self.root / ".sdlc"
        before = {path.name: path.read_bytes() for path in state_dir.iterdir() if path.is_file()}
        self.assertEqual(self.run_cli("qa", "status"), 0, self.err)
        self.assertIn("QA integration: disabled", self.out)
        self.assertIn("Recorded skips: 0", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertEqual(
            {path.name: path.read_bytes() for path in state_dir.iterdir() if path.is_file()}, before
        )

    def test_req_073_through_076_skips_remain_visible_after_opt_in_and_opt_out(self):
        path = self.root / ".sdlc" / "qa.json"
        self.assertEqual(self.run_cli(
            "qa", "skip", "testability review", "--by", " Tester ", "--reason", "No test data"
        ), 0, self.err)
        self.assertIn("not a pass", self.out)
        skipped_state = json.loads(path.read_text(encoding="utf-8"))
        self.assertFalse(skipped_state["enabled"])
        self.assertEqual(self.human("qa", "enable", "--by", "Owner", typed="ENABLE QA"), 0, self.err)
        self.assertIn("enabled (advisory)", self.out)
        self.assertEqual(self.human("qa", "disable", "--by", "Owner", typed="DISABLE QA"), 0, self.err)
        self.assertEqual(self.run_cli("qa", "skip", "testability review", "--by", "Tester"), 0, self.err)
        self.assertEqual(self.run_cli("qa", "status"), 0, self.err)
        self.assertIn("QA integration: disabled", self.out)
        self.assertIn("Recorded skips: 2", self.out)
        self.assertEqual(self.out.count("'testability review': skipped by 'Tester'"), 2)

        first, second = json.loads(path.read_text(encoding="utf-8"))["skips"]
        self.assertEqual(first["reason"], "No test data")
        self.assertNotIn("reason", second)
        self.assertEqual(dt.datetime.fromisoformat(first["at"]).utcoffset(), dt.timedelta(0))
        events = [entry for entry in sdlc.Store(self.root).history() if entry["event"].startswith("qa-")]
        self.assertEqual([entry["event"] for entry in events], ["qa-skip", "qa-enable", "qa-disable", "qa-skip"])
        self.assertEqual(events[0], {"event": "qa-skip", **first})
        self.assertEqual((events[1]["enabled"], events[2]["enabled"]), (True, False))

    def test_req_073_through_076_enable_requires_confirmation_and_skip_requires_valid_input(self):
        history = sdlc.Store(self.root).history()
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("qa", "enable", "--by", "Owner"), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.human("qa", "enable", "--by", "Owner", typed="CANCEL"), 2)
        self.assertIn("nothing was changed", self.err)
        for args in ((" ", "--by", "Tester"), ("review", "--by", " "),
                     ("review", "--by", "Tester", "--reason", " ")):
            with self.subTest(args=args):
                self.assertEqual(self.run_cli("qa", "skip", *args), 2)
                self.assertIn("non-empty", self.err)
        self.assertFalse((self.root / ".sdlc" / "qa.json").exists())
        self.assertEqual(sdlc.Store(self.root).history(), history)

    def test_req_073_through_076_bad_qa_state_fails_on_explicit_use_without_affecting_validate(self):
        path = self.root / ".sdlc" / "qa.json"
        for contents, error in (
            ('{"version":', "Cannot read qa.json"),
            ('{"version":9,"enabled":false,"skips":[]}', "supported QA state version"),
            ('{"version":1,"enabled":false,"skips":[{"status":"passed"}]}', "skip record 1 is invalid"),
        ):
            with self.subTest(contents=contents):
                path.write_text(contents, encoding="utf-8")
                self.assertEqual(self.run_cli("qa", "status"), 2)
                self.assertIn(error, self.err)
                self.assertEqual(self.run_cli("qa", "skip", "review", "--by", "Tester"), 2)
                self.assertEqual(path.read_text(encoding="utf-8"), contents)
                self.assertFalse((path.parent / "qa.lock.tmp").exists())
                self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_073_through_076_concurrent_qa_writer_does_not_overwrite_state(self):
        state_dir = self.root / ".sdlc"
        lock = state_dir / "qa.lock.tmp"
        lock.touch()
        self.assertEqual(self.run_cli("qa", "skip", "coverage", "--by", "Tester"), 2)
        self.assertIn("QA state is locked", self.err)
        self.assertTrue(lock.is_file())
        self.assertFalse((state_dir / "qa.json").exists())

    def test_req_073_through_076_audit_failure_reports_saved_qa_state(self):
        with mock.patch.object(sdlc.Store, "log", side_effect=PermissionError("read-only history")):
            self.assertEqual(self.run_cli("qa", "skip", "review", "--by", "Tester"), 2)
        self.assertIn("qa.json was saved, but the audit event could not be written", self.err)
        self.assertEqual(self.run_cli("qa", "status"), 0, self.err)
        self.assertIn("Recorded skips: 1", self.out)
        self.assertFalse((self.root / ".sdlc" / "qa.lock.tmp").exists())


class QaDefectTest(TrackerCase):
    def add_defect(self, *args):
        return self.run_cli(
            "qa", "defect", "add", "--title", "Incorrect total", "--severity", "high",
            "--priority", "normal", "--environment", "staging", "--found-build", "rc1",
            "--by", "Tester", *args,
        )

    def test_req_073_defect_records_and_links_do_not_modify_legacy_tasks(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "bug", "--title", "Legacy bug report", "--req", "REQ-001"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "test", "--title", "Regression test", "--req", "REQ-001"
        ), 0, self.err)
        tasks = self.root / ".sdlc" / "tasks.json"
        before = tasks.read_bytes()
        self.assertEqual(self.run_cli("qa", "defect", "list"), 0, self.err)
        self.assertIn("QA defects: 0", self.out)
        path = tasks.with_name("qa.json")
        self.assertFalse(path.exists())
        self.assertEqual(self.add_defect("--req", "REQ-001", "--task", "T-001", "--test", "T-002"), 0, self.err)
        self.assertIn("DEF-001 -> new", self.out)
        self.assertEqual(self.add_defect("--priority", "urgent"), 0, self.err)
        self.assertIn("DEF-002 -> new", self.out)
        self.assertEqual(self.run_cli("qa", "defect", "list", "def-001"), 0, self.err)
        for expected in (
            "DEF-001 [new]", "severity=high, priority=normal", "'rc1' ('staging')",
            "requirements: REQ-001; tasks: T-001; tests: T-002", "new by 'Tester'",
        ):
            self.assertIn(expected, self.out)
        self.assertNotIn("DEF-002", self.out)
        self.assertFalse(json.loads(path.read_text(encoding="utf-8"))["enabled"])
        self.assertEqual(tasks.read_bytes(), before)
        self.assertEqual(self.run_cli("task", "list"), 0, self.err)
        self.assertIn("Legacy bug report", self.out)

    def test_req_073_defect_lifecycle_records_fixes_and_rejects_bypassed_retest(self):
        self.assertEqual(self.add_defect(), 0, self.err)
        base = ("qa", "defect", "update", "DEF-001", "--by", "Engineer")
        self.assertEqual(self.run_cli(*base, "--status", "fixed", "--fixed-build", "rc2"), 2)
        self.assertIn("cannot move from new to fixed", self.err)
        self.assertEqual(self.run_cli(*base, "--status", "triaged", "--root-cause", "code"), 0, self.err)
        self.assertEqual(self.run_cli(*base, "--status", "in-progress"), 0, self.err)
        self.assertEqual(self.run_cli(*base, "--status", "fixed"), 2)
        self.assertIn("Provide --fixed-build", self.err)
        self.assertEqual(self.run_cli(*base, "--status", "fixed", "--fixed-build", "rc2"), 0, self.err)
        self.assertEqual(self.run_cli(*base, "--status", "retest"), 0, self.err)
        self.assertEqual(self.run_cli(*base, "--status", "closed"), 2)
        self.assertIn("cannot move from retest to closed", self.err)

        defect = json.loads((self.root / ".sdlc" / "qa.json").read_text(encoding="utf-8"))["defects"][0]
        self.assertEqual((defect["status"], defect["fixed_build"], defect["fixer"]), ("retest", "rc2", "Engineer"))
        self.assertEqual([entry["status"] for entry in defect["history"]],
                         ["new", "triaged", "in-progress", "fixed", "retest"])
        self.assertEqual(defect["history"][3]["build"], "rc2")
        self.assertEqual(self.run_cli("qa", "defect", "list"), 0, self.err)
        self.assertIn("root cause=code", self.out)
        self.assertIn("Fixed in 'rc2' by 'Engineer' (declared)", self.out)
        events = [entry for entry in sdlc.Store(self.root).history() if entry["event"] == "qa-defect-update"]
        self.assertEqual([entry["status"] for entry in events], ["triaged", "in-progress", "fixed", "retest"])

    def test_req_073_unknown_defect_links_do_not_create_records(self):
        self.assertEqual(self.add_defect("--req", "REQ-999"), 2)
        self.assertIn("Unknown requirement REQ-999", self.err)
        self.assertEqual(self.add_defect("--test", "T-999"), 2)
        self.assertIn("Unknown test task T-999", self.err)
        self.assertFalse((self.root / ".sdlc" / "qa.json").exists())

    def prepare_defect_retest(self):
        self.assertEqual(self.add_defect(), 0, self.err)
        update = ("qa", "defect", "update", "DEF-001", "--by", "Casey Lee")
        for status in ("triaged", "in-progress", "fixed", "retest"):
            flags = ("--fixed-build", "rc2") if status == "fixed" else ()
            self.assertEqual(self.run_cli(*update, "--status", status, *flags), 0, self.err)
        return update

    def test_req_049_073_retest_rejects_self_verification_and_blank_build(self):
        self.prepare_defect_retest()
        path = self.root / ".sdlc" / "qa.json"
        before = path.read_bytes()
        command = ("qa", "defect", "verify", "DEF-001", "--result", "passed")
        self.assertEqual(self.run_cli(*command, "--build", "rc2", "--by", " CASEY   lee "), 2)
        self.assertIn("different person from the declared fixer", self.err)
        self.assertEqual(self.run_cli(*command, "--build", "  ", "--by", "Tester"), 2)
        self.assertIn("non-empty value for --build", self.err)
        self.assertEqual(path.read_bytes(), before)
        self.assertNotIn("qa-defect-verify", [entry["event"] for entry in sdlc.Store(self.root).history()])

    def test_req_049_073_failed_retest_reopens_and_later_pass_preserves_both_builds(self):
        update = self.prepare_defect_retest()
        verify = ("qa", "defect", "verify", "DEF-001", "--by", "Tester")
        self.assertEqual(self.run_cli(*verify, "--result", "failed", "--build", "rc3"), 0, self.err)
        self.assertIn("reopened: failed on 'rc3'", self.out)
        self.assertEqual(self.run_cli(*verify, "--result", "passed", "--build", "rc3"), 2)
        self.assertIn("must be in retest", self.err)
        self.assertEqual(self.run_cli(*update, "--status", "in-progress"), 0, self.err)
        self.assertEqual(self.run_cli(*update, "--status", "fixed", "--fixed-build", "rc4"), 0, self.err)
        self.assertEqual(self.run_cli(*update, "--status", "retest"), 0, self.err)
        self.assertEqual(self.run_cli(*verify, "--result", "passed", "--build", "rc5"), 0, self.err)
        self.assertIn("verified: passed on 'rc5'", self.out)
        self.assertIn("self-reported name", self.out)
        self.assertEqual(self.run_cli(*update, "--status", "closed"), 0, self.err)
        self.assertEqual(self.run_cli("qa", "defect", "list", "DEF-001"), 0, self.err)
        self.assertIn("reopened in 'rc3' by 'Tester' (failed retest; self-reported name)", self.out)
        self.assertIn("verified in 'rc5' by 'Tester' (passed retest; self-reported name)", self.out)
        audits = [entry for entry in sdlc.Store(self.root).history() if entry["event"] == "qa-defect-verify"]
        self.assertEqual(
            [(entry["fixed_build"], entry["build"], entry["result"], entry["fixer"], entry["by"])
             for entry in audits],
            [("rc2", "rc3", "failed", "Casey Lee", "Tester"), ("rc4", "rc5", "passed", "Casey Lee", "Tester")],
        )


class QaProjectionTest(TrackerCase):
    def setUp(self):
        super().setUp()
        self.gh = FakeGh()
        self.approve_planning_fixture()
        for task_type, title in (("bug", "Incorrect total"), ("chore", "Unrelated task")):
            self.assertEqual(self.run_cli(
                "task", "add", "--type", task_type, "--title", title, "--req", "REQ-001"
            ), 0, self.err)

    def add_defect(self, *args):
        self.assertEqual(self.run_cli(
            "qa", "defect", "add", "--title", "Incorrect total", "--severity", "high",
            "--priority", "normal", "--environment", "staging", "--found-build", "rc1",
            "--by", "Tester", *args,
        ), 0, self.err)

    def sync(self, *args):
        with mock.patch.object(sdlc_cli.seams, "run_gh", self.gh):
            return self.run_cli("issues", "sync", *args)

    def test_req_017_018_073_opt_in_projection_is_previewed_and_skippable(self):
        self.assertEqual(self.run_cli("project", "set", "octocat/42"), 0, self.err)
        self.add_defect("--task", "T-001", "--task", "T-002")
        self.assertEqual(self.sync(), 0, self.err)
        bug, chore = [
            next(issue for issue in self.gh.issues if f"sdlc:{task_id}" in issue["body"])
            for task_id in ("T-001", "T-002")
        ]
        self.assertNotIn("QA defect", bug["body"])
        self.assertFalse(any(field["name"].startswith("Defect ") for field in self.gh.project["fields"]))

        self.assertEqual(self.human("qa", "enable", "--by", "Owner", typed="ENABLE QA"), 0, self.err)
        self.gh.calls.clear()
        self.assertEqual(self.sync("--dry-run"), 0, self.err)
        self.assertIn("project QA defect DEF-001 on T-001", self.out)
        self.assertNotIn("on T-002: Defect", self.out)
        self.assertIn("create Project field Defect Severity", self.out)
        self.assertIn("Project field Defect Priority=normal", self.out)
        self.assertIn("Project field Defect Status=new", self.out)
        self.assertEqual(self.gh.mutations(), [])
        self.assertNotIn("QA defect", bug["body"])

        self.assertEqual(self.sync(), 0, self.err)
        self.assertIn("**Defect Severity:** high", bug["body"])
        self.assertNotIn("QA defect", chore["body"])
        project_item = next(item for item in self.gh.project["items"] if item["content_id"] == bug["id"])
        for field_name, option_name in (("Status", "Todo"), ("Priority", "should"),
                                    ("Defect Severity", "high"), ("Defect Status", "new")):
            field = next(field for field in self.gh.project["fields"] if field["name"] == field_name)
            option = next(option for option in field["options"] if option["name"] == option_name)
            self.assertEqual(project_item["field_values"][field_name]["singleSelectOptionId"], option["id"])
        self.assertEqual(self.sync("--dry-run"), 0, self.err)
        self.assertIn("updated=0", self.out)
        self.assertIn("project_fields_set=0", self.out)

        self.assertEqual(self.run_cli(
            "qa", "defect", "update", "DEF-001", "--status", "triaged", "--by", "Tester"
        ), 0, self.err)
        self.gh.calls.clear()
        self.assertEqual(self.sync("--skip-qa"), 0, self.err)
        self.assertIn("**Defect Status:** new", bug["body"])
        self.assertEqual(self.gh.mutations(), [])
        self.assertEqual(self.human("qa", "disable", "--by", "Owner", typed="DISABLE QA"), 0, self.err)
        self.assertEqual(self.sync(), 0, self.err)
        self.assertIn("**Defect Status:** new", bug["body"])
        self.assertEqual(self.gh.mutations(), [])

    def test_req_017_018_073_ambiguous_bug_links_do_not_project_but_other_issues_sync(self):
        self.add_defect("--task", "T-001")
        self.add_defect("--task", "T-001")
        self.assertEqual(self.human("qa", "enable", "--by", "Owner", typed="ENABLE QA"), 0, self.err)
        self.assertEqual(self.sync("--dry-run"), 0, self.err)
        self.assertIn("QA projection skipped for T-001: multiple linked defects (DEF-001, DEF-002)", self.err)
        self.assertNotIn("project QA defect", self.out)
        self.assertIn("create issue for T-002", self.out)
        self.assertEqual(self.gh.mutations(), [])

    def test_req_017_018_073_qa_details_in_repository_only_sync_require_per_run_review(self):
        self.add_defect("--task", "T-001")
        self.assertEqual(self.human("qa", "enable", "--by", "Owner", typed="ENABLE QA"), 0, self.err)
        self.assertEqual(self.sync("--dry-run"), 0, self.err)
        self.assertIn("project QA defect DEF-001 on T-001", self.out)
        self.assertNotIn("Project field", self.out)
        actions = [
            line.removeprefix("[dry-run] ") for line in self.out.splitlines()
            if line.startswith("[dry-run] project QA defect")
        ]
        actions.append("set #2 (T-001) Project field Defect Status=new")
        grant = {"scope": {"create_issues": True, "fields": ["issue:body", "project:Defect Status"]}}
        denials = sdlc.evaluate_github_sync_grant(actions, grant, "octocat/42")
        self.assertEqual(len(denials), 2)
        self.assertTrue(all("per-run review" in denial for denial in denials))
        self.assertEqual(self.gh.mutations(), [])


class QaMilestoneOneCompatibilityTest(TrackerCase):
    def test_req_049_073_qa_off_preserves_bug_workflow_and_skipped_retest_can_run_later(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "bug", "--title", "Fix incorrect total", "--req", "REQ-001"
        ), 0, self.err)
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(self.run_cli(
            "qa", "defect", "add", "--title", "Incorrect total", "--severity", "critical",
            "--priority", "urgent", "--environment", "staging", "--found-build", "rc1",
            "--by", "Tester", "--task", "T-001",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "skip", "DEF-001 retest", "--by", "Tester", "--reason", "Retest later"
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "defect", "list", "DEF-001"), 0, self.err)
        self.assertIn("DEF-001 [new]", self.out)

        for status in ("in-progress", "review", "done"):
            self.assertEqual(self.run_cli(
                "task", "update", "T-001", "--status", status, "--evidence", "Synthetic bug task test"
            ), 0, self.err)
        artifact = self.root / "docs" / "G4.md"
        artifact.write_text("Synthetic legacy release review\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "gate", "request", "G4", "--artifact", str(artifact), "--summary", "Legacy review fixture"
        ), 0, self.err)
        self.assertIn("G4 requested", self.out)
        self.assertNotIn("QA", self.out)

        for status in ("triaged", "in-progress", "fixed", "retest"):
            flags = ("--fixed-build", "rc2") if status == "fixed" else ()
            self.assertEqual(self.run_cli(
                "qa", "defect", "update", "DEF-001", "--status", status, "--by", "Fixer", *flags
            ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "defect", "verify", "DEF-001", "--result", "passed", "--build", "rc2", "--by", "Tester"
        ), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.tasks[0]["status"], "done")
        self.assertEqual(store.gate("G4")["status"], "pending")
        qa = sdlc.load_qa(store)
        self.assertFalse(qa["enabled"])
        self.assertEqual(qa["skips"][0]["status"], "skipped")
        self.assertEqual(qa["defects"][0]["status"], "verified")


class QaCriteriaTest(TrackerCase):
    def test_req_020_074_testability_review_is_read_only_before_g1(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Checkout", "--acceptance", "Checkout is fast",
        ), 0, self.err)
        store = sdlc.Store(self.root)
        history = store.history()
        self.assertEqual(self.run_cli("qa", "review", "--req", "REQ-001"), 0, self.err)
        self.assertIn("REQ-001 [draft]", self.out)
        self.assertIn("unregistered: Checkout is fast", self.out)
        self.assertIn("vague terms (fast)", self.out)
        self.assertIn("no clear observable outcome", self.out)
        for scenario in ("positive", "negative", "boundary"):
            self.assertIn(f"no {scenario} scenario evident", self.out)
        self.assertFalse((store.dir / "qa.json").exists())
        self.assertEqual(store.history(), history)
        self.approve("G1")

    def test_req_074_criterion_ids_survive_reordering_and_are_not_reused_after_retirement(self):
        first = "Accepts a valid order and returns a receipt."
        second = "Rejects invalid orders at the maximum size."
        changed = "Rejects invalid orders above the maximum size."
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Orders", "--acceptance", first, "--acceptance", second
        ), 0, self.err)
        review = ("qa", "review", "--req", "REQ-001", "--register", "--by", "QA")
        self.assertEqual(self.run_cli(*review), 0, self.err)
        self.assertIn(f"REQ-001.AC-01: {first}", self.out)
        self.assertIn(f"REQ-001.AC-02: {second}", self.out)
        self.assertNotIn("scenario evident", self.out)
        path = self.root / ".sdlc" / "qa.json"
        original = path.read_bytes()
        for reordered_second, expected_id in ((second, "AC-02"), (changed, "AC-03"), (second, "AC-04")):
            self.assertEqual(self.run_cli(
                "req", "update", "REQ-001", "--replace-acceptance", reordered_second,
                "--replace-acceptance", first,
            ), 0, self.err)
            self.assertEqual(self.run_cli(*review), 0, self.err)
            self.assertIn(f"REQ-001.AC-01: {first}", self.out)
            self.assertIn(f"REQ-001.{expected_id}: {reordered_second}", self.out)
            if expected_id == "AC-02":
                self.assertEqual(path.read_bytes(), original)
        records = json.loads(path.read_text(encoding="utf-8"))["criteria"]
        self.assertEqual(
            [record["id"] for record in records if "retired_at" in record],
            ["REQ-001.AC-02", "REQ-001.AC-03"],
        )

    def test_req_074_pending_requirement_revision_does_not_replace_registered_criteria(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Orders", "--acceptance", "Returns a receipt."
        ), 0, self.err)
        self.approve("G1")
        review = ("qa", "review", "--req", "REQ-001", "--register", "--by", "QA")
        self.assertEqual(self.run_cli(*review), 0, self.err)
        path = self.root / ".sdlc" / "qa.json"
        original = path.read_bytes()
        cr_id = self.approve_change("REQ-001")
        self.assertEqual(self.run_cli(
            "req", "update", "REQ-001", "--cr", cr_id, "--replace-acceptance", "Reports a confirmation code."
        ), 0, self.err)
        self.assertEqual(self.run_cli(*review), 0, self.err)
        self.assertIn("registration waits for G1 re-baselining", self.out)
        self.assertIn("unregistered: Reports a confirmation code.", self.out)
        self.assertEqual(path.read_bytes(), original)
        self.approve("G1")
        self.assertEqual(self.run_cli(*review), 0, self.err)
        self.assertIn("REQ-001.AC-02: Reports a confirmation code.", self.out)
        self.assertIn("retired: 1", self.out)


class QaCaseCoverageTest(TrackerCase):
    def setUp(self):
        super().setUp()
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Checkout", "--acceptance", "Returns a receipt.",
            "--acceptance", "Rejects invalid orders.", "--acceptance", "Shows order history.",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "QA"), 0, self.err)

    def add_case(self, criterion_id, *args):
        return self.run_cli(
            "qa", "case", "add", "--title", "Receipt check", "--ac", criterion_id,
            "--level", "integration", "--type", "functional", "--priority", "normal",
            "--precondition", "An order is ready", "--step", "Submit the order",
            "--expected", "Receipt shows the order number", "--by", "Tester", *args,
        )

    def test_req_074_075_case_design_covers_criteria_without_implying_execution(self):
        self.approve("G1")
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "test", "--title", "Checkout tests", "--req", "REQ-001"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", "T-001", "--status", "done", "--evidence", "Synthetic test task evidence"
        ), 0, self.err)
        self.assertEqual(self.add_case("REQ-001.AC-01", "--coverage", "full"), 0, self.err)
        self.assertEqual(self.add_case("REQ-001.AC-02"), 0, self.err)
        self.assertEqual(self.run_cli("qa", "case", "list", "tc-001"), 0, self.err)
        self.assertIn("1. Submit the order", self.out)
        self.assertIn("Expected: Receipt shows the order number", self.out)
        self.assertEqual(self.run_cli("qa", "coverage", "--req", "REQ-001"), 0, self.err)
        self.assertIn("AC-01 | Returns a receipt. | covered | TC-001 (integration)", self.out)
        self.assertIn("AC-02 | Rejects invalid orders. | partial | TC-002 (integration)", self.out)
        self.assertIn("AC-03 | Shows order history. | uncovered | -", self.out)
        self.assertIn("not execution results or tracker task completion", self.out)
        self.assertEqual(self.run_cli("trace"), 0, self.err)
        self.assertNotIn("QA criterion design coverage", self.out)
        self.assertEqual(self.human("qa", "enable", "--by", "Owner", typed="ENABLE QA"), 0, self.err)
        self.assertEqual(self.run_cli("trace"), 0, self.err)
        self.assertIn("AC-03 | Shows order history. | uncovered | -", self.out)
        self.assertEqual(self.run_cli("trace", "--skip-qa"), 0, self.err)
        self.assertNotIn("QA criterion design coverage", self.out)

    def test_req_074_075_retired_criterion_holds_historical_links_without_current_coverage(self):
        self.assertEqual(self.add_case("REQ-001.AC-01", "--coverage", "full"), 0, self.err)
        self.assertEqual(self.run_cli(
            "req", "update", "REQ-001", "--replace-acceptance", "Returns a signed receipt."
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "QA"), 0, self.err)
        self.assertEqual(self.add_case("REQ-001.AC-01"), 2)
        self.assertIn("not a current registered criterion", self.err)
        self.assertEqual(self.run_cli("qa", "coverage"), 0, self.err)
        self.assertIn("AC-04 | Returns a signed receipt. | uncovered | -", self.out)
        self.assertNotIn("TC-001", self.out)
        self.assertEqual(self.run_cli("qa", "case", "list", "TC-001"), 0, self.err)
        self.assertIn("Design coverage: full for REQ-001.AC-01", self.out)

    def test_req_075_verify_command_reference_is_validated_but_not_executed(self):
        self.assertEqual(self.add_case("REQ-001.AC-01", "--verify-command", "unknown"), 2)
        self.assertIn("Unknown verification command: unknown", self.err)
        platform = "windows" if sys.platform == "win32" else sys.platform
        sentinel = self.root / "executed.txt"
        args = json.dumps([sys.executable, "-c", f"open({str(sentinel)!r}, 'w').close()"])
        self.assertEqual(self.run_cli(
            "verify", "add", "receipt-check", "--kind", "test", "--argv", platform, args
        ), 0, self.err)
        self.assertEqual(self.add_case("REQ-001.AC-01", "--verify-command", "receipt-check"), 0, self.err)
        self.assertEqual(self.run_cli("qa", "case", "list"), 0, self.err)
        self.assertIn("Verification command: receipt-check", self.out)
        self.assertFalse(sentinel.exists())


class QaPlanTest(TrackerCase):
    def test_req_074_076_unknown_nfr_inputs_can_be_recorded_and_filled_later(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Latency target", "--type", "non-functional"
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "plan", "add", "--req", "REQ-001", "--by", "QA"), 0, self.err)
        self.assertIn("QP-001", self.out)
        self.assertEqual(self.run_cli("qa", "plan", "list", "QP-001"), 0, self.err)
        self.assertEqual(self.out.count("input needed"), 7)
        self.assertEqual(self.run_cli(
            "qa", "plan", "update", "QP-001", "--by", "QA", "--method", "test",
            "--target", "P95 at most 500 ms", "--tool", "timing harness", "--environment", "staging",
            "--build", "rc2", "--configuration", "perf-profile-v1", "--data", "masked",
        ), 0, self.err)
        self.assertIn("not execution evidence", self.out)
        self.assertEqual(self.run_cli("qa", "plan", "list"), 0, self.err)
        for value in ("QP-001 REQ-001", "method: test", "target: P95 at most 500 ms", "tool: timing harness",
                      "environment: staging", "build: rc2", "configuration: perf-profile-v1", "data: masked"):
            self.assertIn(value, self.out)
        self.assertNotIn("input needed", self.out)
        self.assertEqual(self.run_cli("qa", "status"), 0, self.err)
        self.assertIn("QA integration: disabled", self.out)

    def test_req_076_test_plan_rejects_production_data_and_raw_configuration_values(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Test data boundary"), 0, self.err)
        command = ("qa", "plan", "add", "--req", "REQ-001", "--by", "QA")
        with redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as caught:
            sdlc.main(["--root", str(self.root), *command, "--data", "production-personal"])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("invalid choice", err.getvalue())
        self.assertEqual(self.run_cli(*command, "--configuration", "setting=raw-value"), 2)
        self.assertIn("must be a short identifier", self.err)
        self.assertFalse((self.root / ".sdlc" / "qa.json").exists())


class QaMilestoneTwoCompatibilityTest(TrackerCase):
    def test_req_020_074_075_076_incomplete_qa_design_is_visible_but_does_not_block_g1(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Timing", "--type", "non-functional",
            "--acceptance", "Records a timing measurement.", "--acceptance", "Completes fast.",
        ), 0, self.err)
        self.assertEqual(self.human("qa", "enable", "--by", "Owner", typed="ENABLE QA"), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "Tester"), 0, self.err)
        self.assertIn("vague terms (fast)", self.out)
        self.assertEqual(self.run_cli(
            "qa", "case", "add", "--title", "Capture timing", "--ac", "REQ-001.AC-01",
            "--coverage", "full", "--level", "integration", "--type", "non-functional",
            "--priority", "normal", "--step", "Measure one operation",
            "--expected", "Measurement includes unit and timestamp", "--by", "Tester",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "defect", "add", "--title", "Timing missing", "--severity", "medium",
            "--priority", "normal", "--environment", "staging", "--found-build", "rc1",
            "--by", "Tester", "--test", "TC-001",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "plan", "add", "--req", "REQ-001", "--by", "Tester"), 0, self.err)

        self.approve("G1")
        self.assertEqual(self.run_cli("trace"), 0, self.err)
        self.assertIn("REQ-001 [baselined] | REQ-001.AC-01 | Records a timing measurement. | covered", self.out)
        self.assertIn("REQ-001 [baselined] | REQ-001.AC-02 | Completes fast. | uncovered", self.out)
        self.assertEqual(self.run_cli("qa", "plan", "list", "QP-001"), 0, self.err)
        self.assertIn("target: input needed", self.out)
        self.assertIn("data: input needed", self.out)
        self.assertEqual(self.run_cli("qa", "defect", "list", "DEF-001"), 0, self.err)
        self.assertIn("tests: TC-001", self.out)


class QaRunEvidenceTest(TrackerCase):
    def test_req_051_075_manual_run_counts_are_scoped_and_do_not_execute_commands(self):
        run = ("qa", "run", "record", "--by", "QA")
        with mock.patch.object(sdlc_cli.verification_runner, "run_named_verification") as runner:
            self.assertEqual(self.run_cli(
                *run, "--build", "rc1", "--environment", "staging", "--result", "passed", "--evidence", "QA note"
            ), 2)
            self.assertIn("at least one --case or a named --suite", self.err)
            for build, environment, result in (
                ("rc1", "staging", "passed"), ("rc1", "staging", "skipped"), ("rc1", "staging", "unrun"),
                ("rc2", "staging", "failed"), ("rc1", "sandbox", "blocked"),
            ):
                with self.subTest(build=build, environment=environment, result=result):
                    self.assertEqual(self.run_cli(
                        *run, "--suite", "checkout", "--build", build, "--environment", environment,
                        "--result", result, "--evidence", f"Review note: {result}"
                    ), 0, self.err)
                    self.assertIn("manual declaration; no test command executed", self.out)
            runner.assert_not_called()
        self.assertEqual(self.run_cli("qa", "run", "list", "--build", "rc1", "--environment", "staging"), 0, self.err)
        self.assertIn("QA test runs: 3", self.out)
        self.assertIn("passed=1, failed=0, skipped=1", self.out)
        self.assertIn("unrun=1", self.out)
        self.assertNotIn("RUN-004", self.out)
        self.assertNotIn("RUN-005", self.out)
        self.assertEqual(self.run_cli("qa", "run", "list", "--build", "rc2"), 0, self.err)
        self.assertIn("passed=0, failed=1, skipped=0", self.out)

    def test_req_051_052_075_only_authorized_command_outcomes_are_recorded(self):
        marker = "SYNTHETIC_QA_OUTPUT_NOT_PERSISTED"
        script = self.root / "qa_fixture.py"
        script.write_text(f"print({marker!r})\nraise SystemExit(4)\n", encoding="utf-8")
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "fixture", "--kind", "test", "--no-effects", "--argv", platform,
            json.dumps([sys.executable, script.name]),
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Timing", "--acceptance", "Records a timing measurement."
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "Tester"), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "case", "add", "--title", "Capture timing", "--ac", "REQ-001.AC-01",
            "--level", "integration", "--type", "non-functional", "--priority", "normal",
            "--step", "Measure one operation", "--expected", "Measurement includes unit",
            "--verify-command", "fixture", "--by", "Tester",
        ), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        fingerprint = sdlc.select_verification_command(store, "fixture")["fingerprint"]
        args = (
            "qa", "run", "execute", "--case", "TC-001", "--suite", "timing", "--build", "rc1",
            "--environment", "staging", "--by", "Tester",
        )
        with mock.patch.object(sdlc.subprocess, "run") as process:
            self.assertEqual(self.run_cli(*args, "--verify-command", "other"), 2)
            self.assertIn("not mapped to verification command", self.err)
            with mock.patch.object(sys.stdin, "isatty", return_value=False):
                self.assertEqual(self.run_cli(*args, "--verify-command", "fixture"), 2)
            process.assert_not_called()
        self.assertEqual(sdlc.qa_runs(sdlc.load_qa(store)), [])
        self.assertFalse(any(event["event"] == "verification-run" for event in store.history()))
        self.assertEqual(self.human(
            *args, "--verify-command", "fixture", typed=f"RUN fixture {fingerprint}"
        ), 1, self.err)
        self.assertIn("failed (command result; not an individual case result)", self.out)
        self.assertNotIn(marker, self.out)
        run, = sdlc.qa_runs(sdlc.load_qa(store))
        self.assertEqual((run["build"], run["environment"], run["cases"]), ("rc1", "staging", ["TC-001"]))
        self.assertEqual((run["source"], run["result"], run["command"]["exit_code"]), ("verification", "failed", 4))
        self.assertEqual(run["command"]["fingerprint"], fingerprint)
        verification, qa_record = store.history()[-2:]
        self.assertEqual([verification["event"], qa_record["event"]], ["verification-run", "qa-run-record"])
        self.assertNotIn(marker, json.dumps([verification, qa_record, run]))
        script.write_text(f"print({marker!r})\n", encoding="utf-8")
        self.assertEqual(self.human(
            *args, "--verify-command", "fixture", typed=f"RUN fixture {fingerprint}"
        ), 0, self.err)
        self.assertIn("passed (command result; not an individual case result)", self.out)
        self.assertEqual(self.run_cli("qa", "run", "list", "--build", "rc1"), 0, self.err)
        self.assertIn("passed=1, failed=1", self.out)
        self.assertEqual(self.out.count("command result, not a case result"), 2)


class QaRegressionTest(TrackerCase):
    def test_req_075_regression_plan_preserves_candidates_and_scopes_suite_evidence(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Timing", "--acceptance", "Every measurement shows a unit"
        ), 0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli(
            "cr", "add", "--title", "Update timing", "--requester", "Pat", "--reason", "Show elapsed time",
            "--req", "REQ-001",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "QA"), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "case", "add", "--title", "Check time", "--ac", "REQ-001.AC-01", "--level", "integration",
            "--type", "functional", "--priority", "normal", "--step", "Measure time", "--expected", "Unit shown",
            "--by", "QA",
        ), 0, self.err)
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_timing.py").write_text(
            "def test_req_001_unit(): pass\nraise AssertionError('Do not execute candidate files')\n", encoding="utf-8"
        )
        (self.root / "timing.py").write_text("# REQ-001\n", encoding="utf-8")
        with mock.patch.object(sdlc_cli.verification_runner, "run_named_verification") as runner:
            self.assertEqual(self.run_cli(
                "qa", "regression", "plan", "--cr", "CR-001", "--tier", "sanity", "--suite", "timing",
                "--suite", "reporting", "--case", "TC-001", "--build", "rc2", "--environment", "staging",
                "--rationale", "Target the timing change and its report", "--by", "QA",
            ), 0, self.err)
            self.assertIn("advisory; no tests executed", self.out)
            self.assertEqual(self.run_cli("qa", "regression", "list", "RP-001"), 0, self.err)
            self.assertIn("Source candidates: 'timing.py'", self.out)
            self.assertIn("Test candidates: 'tests/test_timing.py'", self.out)
            self.assertIn("Target the timing change and its report", self.out)
            self.assertIn("Planned cases: TC-001", self.out)
            self.assertIn("timing: unrun (no suite-level record)", self.out)
            self.assertIn("reporting: unrun (no suite-level record)", self.out)
            runner.assert_not_called()
        store = sdlc.Store(self.root).load_all()
        self.assertFalse(sdlc.load_qa(store)["enabled"])
        self.assertEqual(store.history()[-1]["event"], "qa-regression-plan")
        record = ("qa", "run", "record", "--evidence", "Tester note", "--by", "QA")
        for suite, build, env, result, cases in (
            ("reporting", "rc1", "staging", "passed", ()),
            ("reporting", "rc2", "sandbox", "passed", ()),
            ("reporting", "rc2", "staging", "passed", ("--case", "TC-001")),
            ("timing", "rc2", "staging", "skipped", ()),
        ):
            self.assertEqual(self.run_cli(
                *record, "--suite", suite, "--build", build, "--environment", env, "--result", result, *cases,
            ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "regression", "list", "RP-001"), 0, self.err)
        self.assertIn("reporting: unrun (no suite-level record)", self.out)
        self.assertIn("Case-scoped: RUN-003 passed (TC-001; manual declaration)", self.out)
        self.assertIn("timing: skipped (RUN-004, manual declaration)", self.out)
        self.assertNotIn("RUN-001", self.out)
        self.assertNotIn("RUN-002", self.out)

    def test_req_075_bug_regression_plans_disclose_missing_impact_and_refuse_invalid_scope(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Dashboard"), 0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("task", "add", "--title", "Dashboard follow-up", "--type", "doc"), 0, self.err)
        self.assertEqual(self.run_cli("task", "add", "--title", "Fix dashboard display", "--type", "bug"), 0, self.err)
        args = (
            "qa", "regression", "plan", "--tier", "full", "--suite", "checkout", "--build", "rc2",
            "--environment", "staging", "--by", "QA", "--rationale", "Verify adjacent flows before release",
        )
        self.assertEqual(self.run_cli(*args, "--bug", "T-001"), 2)
        self.assertIn("is not a bug task", self.err)
        self.assertEqual(self.run_cli(*args, "--bug", "T-002", "--path", r"..\outside.py"), 2)
        self.assertFalse((self.root / ".sdlc" / "qa.json").exists())
        self.assertEqual(self.run_cli(*args, "--bug", "T-002"), 0, self.err)
        self.assertIn("No regression-test candidates were found", self.out)
        self.assertEqual(self.run_cli("qa", "regression", "list", "RP-001"), 0, self.err)
        self.assertIn("full for T-002", self.out)
        self.assertIn("not confirmed or exhaustive", self.out)
        self.assertIn("checkout: unrun", self.out)


class QaSessionTest(TrackerCase):
    def test_req_075_uat_stays_manual_and_preserves_a_skip_before_business_acceptance(self):
        state_dir = self.root / ".sdlc"
        project_before = (state_dir / "project.json").read_bytes()
        self.assertEqual(self.run_cli(
            "qa", "uat", "plan", "--scope", "Review an order", "--step", "Open the summary",
            "--step", "Confirm the total", "--expected", "The overall amount matches the order",
            "--build", "rc2", "--environment", "staging", "--by", "QA",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "uat", "list", "UAT-001"), 0, self.err)
        self.assertIn("UAT-001 [unrun] rc2 / staging", self.out)
        self.assertLess(self.out.index("Open the summary"), self.out.index("Confirm the total"))
        for result, by, note in (
            ("skipped", "QA", "Business reviewer unavailable"),
            ("accepted", "Reviewer", "Summary matches the sample order"),
        ):
            self.assertEqual(self.run_cli(
                "qa", "uat", "record", "UAT-001", "--result", result, "--by", by, "--note", note,
            ), 0, self.err)
            self.assertIn("no lifecycle approval", self.out)
        self.assertEqual(self.run_cli("qa", "uat", "list", "UAT-001"), 0, self.err)
        self.assertIn("UAT-001 [accepted]", self.out)
        self.assertIn("skipped by 'QA': 'Business reviewer unavailable'", self.out)
        self.assertIn("accepted by 'Reviewer': 'Summary matches the sample order'", self.out)
        self.assertEqual((state_dir / "project.json").read_bytes(), project_before)
        self.assertEqual(self.run_cli("qa", "status"), 0, self.err)
        self.assertIn("QA integration: disabled", self.out)
        self.assertEqual(self.run_cli("qa", "run", "list"), 0, self.err)
        self.assertIn("QA test runs: 0", self.out)

    def test_req_075_exploration_requires_time_box_and_records_findings_independently(self):
        args = (
            "qa", "explore", "plan", "--charter", "Explore retry behavior", "--build", "rc2",
            "--environment", "staging", "--by", "QA",
        )
        self.assertEqual(self.run_cli(*args, "--minutes", "0"), 2)
        self.assertIn("--minutes must be a positive number", self.err)
        self.assertFalse((self.root / ".sdlc" / "qa.json").exists())
        self.assertEqual(self.run_cli(*args, "--minutes", "30"), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "defect", "add", "--title", "Retry message missing", "--severity", "low",
            "--priority", "normal", "--environment", "staging", "--found-build", "rc2", "--by", "QA",
        ), 0, self.err)
        record = ("EXP-001", "--by", "QA", "--note", "Retry message needs clarification")
        self.assertEqual(self.run_cli("qa", "uat", "record", *record, "--result", "accepted"), 2)
        self.assertIn("QA session", self.err)
        self.assertEqual(self.run_cli(
            "qa", "explore", "record", *record, "--result", "completed", "--defect", "DEF-002",
        ), 2)
        self.assertEqual(self.run_cli("qa", "explore", "list", "EXP-001"), 0, self.err)
        self.assertIn("EXP-001 [unrun]", self.out)
        self.assertEqual(self.run_cli(
            "qa", "explore", "record", *record, "--result", "completed", "--defect", "DEF-001",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "explore", "list", "EXP-001"), 0, self.err)
        self.assertIn("EXP-001 [completed]", self.out)
        self.assertIn("Charter (30 minutes planned): 'Explore retry behavior'", self.out)
        self.assertIn("completed by 'QA': 'Retry message needs clarification'", self.out)
        self.assertIn("Linked defects: DEF-001", self.out)
        self.assertEqual(self.run_cli("qa", "uat", "list"), 0, self.err)
        self.assertIn("UAT sessions: 0", self.out)


class QaMilestoneThreeCompatibilityTest(TrackerCase):
    def test_req_051_075_mixed_regression_and_manual_sessions_leave_g4_a_human_decision(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "bug", "--title", "Fix order totals", "--req", "REQ-001",
        ), 0, self.err)
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(self.human("qa", "enable", "--by", "Pat", typed="ENABLE QA"), 0, self.err)
        scope = ("--build", "rc2", "--environment", "staging", "--by", "QA")
        self.assertEqual(self.run_cli(
            "qa", "regression", "plan", "--bug", "T-001", "--tier", "full", "--suite", "startup",
            "--suite", "totals", "--suite", "exports", "--suite", "audit", *scope,
            "--rationale", "Verify adjacent order flows",
        ), 0, self.err)
        for suite, build, result in (
            ("startup", "rc2", "passed"), ("totals", "rc2", "failed"),
            ("exports", "rc2", "skipped"), ("audit", "rc1", "passed"),
        ):
            self.assertEqual(self.run_cli(
                "qa", "run", "record", "--suite", suite, "--build", build, "--environment", "staging",
                "--by", "QA", "--result", result, "--evidence", f"Synthetic evidence: {result}",
            ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "uat", "plan", *scope, "--scope", "Review an order", "--step", "Check the summary",
            "--expected", "Correct totals",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "uat", "record", "UAT-001", "--result", "accepted", "--by", "Reviewer",
            "--note", "Sample order accepted",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "explore", "plan", *scope, "--charter", "Vary the order quantities", "--minutes", "20",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "explore", "record", "EXP-001", "--result", "skipped", "--by", "QA",
            "--note", "Resume with additional synthetic data",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "regression", "list", "RP-001"), 0, self.err)
        for result in ("startup: passed", "totals: failed", "exports: skipped", "audit: unrun"):
            self.assertIn(result, self.out)
        self.assertEqual(self.run_cli("qa", "run", "list", "--build", "rc2", "--environment", "staging"), 0, self.err)
        self.assertIn("QA test runs: 3", self.out)
        self.assertIn("passed=1, failed=1, skipped=1", self.out)
        store = sdlc.Store(self.root).load_all()
        self.assertNotEqual(store.gate("G4")["status"], "approved")

        for status in ("in-progress", "review", "done"):
            self.assertEqual(self.run_cli(
                "task", "update", "T-001", "--status", status, "--evidence", "Synthetic task evidence",
            ), 0, self.err)
        artifact = self.root / "docs" / "G4.md"
        artifact.write_text("Synthetic review; QA findings are tracked separately.\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "gate", "request", "G4", "--artifact", str(artifact), "--summary", "Advisory QA fixture",
        ), 0, self.err)
        self.assertEqual(sdlc.Store(self.root).load_all().gate("G4")["status"], "pending")


class QaMetricsTest(TrackerCase):
    def test_req_076_metrics_report_declared_release_density_and_reopen_denominators(self):
        add = ("qa", "defect", "add", "--severity", "low", "--priority", "normal", "--by", "QA")
        window = (
            "qa", "metrics", "--build", "rc2", "--environment", "staging", "--from", "2030-01-01",
            "--until", "2030-01-03", "--release", "v2",
        )
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:00:00+00:00"):
            for number, (build, phase) in enumerate((
                ("rc2", "pre-release"), ("rc2", "post-release"), ("rc2", None), ("rc1", "post-release"),
            ), 1):
                classification = ("--release", "v2", "--release-phase", phase) if phase else ()
                self.assertEqual(self.run_cli(
                    *add, "--title", f"Defect {number}", "--found-build", build, "--environment", "staging",
                    *classification,
                ), 0, self.err)
            self.assertEqual(self.run_cli(*window, "--loc", "2000"), 0, self.err)
            self.assertIn("Defect density: unavailable (defects=3, LOC=2000", self.out)
            self.assertIn("unclassified=1", self.out)
            self.assertIn("Defect leakage: unavailable", self.out)
            self.assertIn("Defect removal efficiency: unavailable", self.out)
            self.assertIn("Reopen rate: unavailable (reopened fixes=0, verified fixes=0)", self.out)
            self.assertEqual(self.run_cli(
                "qa", "defect", "update", "DEF-003", "--release", "v2", "--by", "QA",
            ), 2)
            self.assertEqual(self.run_cli(
                "qa", "defect", "update", "DEF-003", "--release", "v2", "--release-phase", "pre-release", "--by", "QA",
            ), 0, self.err)

            for defect, outcome in (("DEF-001", "passed"), ("DEF-002", "passed"), ("DEF-003", "failed")):
                for status in ("triaged", "in-progress", "fixed", "retest"):
                    build = ("--fixed-build", "rc2") if status == "fixed" else ()
                    self.assertEqual(self.run_cli(
                        "qa", "defect", "update", defect, "--status", status, "--by", "Fixer", *build
                    ), 0, self.err)
                self.assertEqual(self.run_cli(
                    "qa", "defect", "verify", defect, "--build", "rc2", "--result", outcome, "--by", "Verifier"
                ), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        history_before = store.history()
        self.assertEqual(self.run_cli(*window, "--loc", "2000", "--loc-evidence", "v2 measured source report"), 0, self.err)
        self.assertIn("Defect density: 1.50 per KLOC (defects=3, declared source LOC=2000", self.out)
        self.assertIn("Defect leakage: 33.3%", self.out)
        self.assertIn("Defect removal efficiency: 66.7%", self.out)
        self.assertIn("Reopen rate: 50.0% (reopened fixes=1, verified fixes=2)", self.out)
        self.assertEqual(self.run_cli(*window, "--loc", "0", "--loc-evidence", "Empty source report"), 0, self.err)
        self.assertIn("Defect density: unavailable (defects=3, LOC=0", self.out)
        self.assertEqual(store.history(), history_before)

    def test_req_076_metrics_separate_declared_case_progress_from_run_outcomes_in_exact_scope(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Display totals", "--acceptance", "Valid orders show a total",
        ), 0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("task", "add", "--type", "bug", "--title", "Fix totals", "--req", "REQ-001"), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "QA"), 0, self.err)
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "fixture", "--kind", "test", "--no-effects", "--argv", platform,
            json.dumps([sys.executable, "-c", "raise SystemExit(0)"]),
        ), 0, self.err)
        for case in range(1, 5):
            self.assertEqual(self.run_cli(
                "qa", "case", "add", "--title", f"Scenario {case}", "--ac", "REQ-001.AC-01",
                "--level", "integration", "--type", "functional", "--priority", "normal",
                "--step", "Open the summary", "--expected", "Correct totals", "--by", "QA", "--verify-command", "fixture",
            ), 0, self.err)
        record = ("qa", "run", "record", "--evidence", "Synthetic evidence", "--by", "QA")
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T06:00:00+00:00"):
            case_flags = [flag for case in range(1, 5) for flag in ("--case", f"TC-{case:03d}")]
            self.assertEqual(self.run_cli(
                "qa", "regression", "plan", "--bug", "T-001", "--tier", "smoke", "--suite", "orders",
                "--build", "rc2", "--environment", "staging", "--by", "QA", "--rationale", "Check basic flow",
                *case_flags,
            ), 0, self.err)
            for case, build, env, result in (
                ("TC-001", "rc2", "staging", "failed"), ("TC-001", "rc2", "staging", "passed"),
                ("TC-002", "rc2", "staging", "skipped"), ("TC-003", "rc2", "staging", "blocked"),
                ("TC-004", "rc1", "staging", "passed"), ("TC-004", "rc2", "other", "passed"),
            ):
                self.assertEqual(self.run_cli(
                    *record, "--case", case, "--build", build, "--environment", env, "--result", result,
                ), 0, self.err)
            store = sdlc.Store(self.root).load_all()
            fingerprint = sdlc.select_verification_command(store, "fixture")["fingerprint"]
            self.assertEqual(self.human(
                "qa", "run", "execute", "--case", "TC-004", "--suite", "orders", "--build", "rc2",
                "--environment", "staging", "--by", "QA", "--verify-command", "fixture",
                typed=f"RUN fixture {fingerprint}",
            ), 0, self.err)
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-02T00:00:00+00:00"):
            self.assertEqual(self.run_cli(
                *record, "--case", "TC-004", "--build", "rc2", "--environment", "staging", "--result", "passed",
            ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "metrics", "--build", "rc2", "--build", "rc1", "--environment", "staging",
            "--from", "2030-01-01", "--until", "2030-01-02", "--plan", "RP-001",
        ), 0, self.err)
        rc2, rc1 = self.out.split("Build rc1:")
        self.assertIn("Execution progress: 25.0% (RP-001, executed=1, planned=4; skipped=1, blocked=1", rc2)
        self.assertIn("unsupported=0, unrun=1", rc2)
        self.assertIn("Pass-rate trend: 66.7% (manual records=4, command records=1; passed=2, failed=1", rc2)
        self.assertIn("Execution progress: unavailable", rc1)
        self.assertIn("Pass-rate trend: 100.0%", rc1)


class QaReadinessTest(TrackerCase):
    def test_req_076_expired_quarantine_excludes_observed_passes_until_resolved(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Checkout", "--acceptance", "Receipts show the total",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "QA"), 0, self.err)
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "fixture", "--kind", "test", "--no-effects", "--argv", platform,
            json.dumps([sys.executable, "-c", "raise SystemExit(0)"]),
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "case", "add", "--title", "Check receipt", "--ac", "REQ-001.AC-01", "--level", "integration",
            "--type", "functional", "--priority", "normal", "--step", "Open the receipt",
            "--expected", "Correct total", "--by", "QA", "--verify-command", "fixture",
        ), 0, self.err)
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T10:00:00+00:00"):
            self.assertEqual(self.run_cli(
                "qa", "quarantine", "add", "--case", "TC-001", "--owner", "Tester", "--until", "2030-01-02",
                "--by", "QA", "--reason", "Unstable synthetic data",
            ), 0, self.err)
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-02T00:00:00+00:00"):
            self.assertEqual(self.run_cli("qa", "quarantine", "list"), 0, self.err)
            self.assertIn("QN-001 TC-001 [expired] owner='Tester'", self.out)
            self.assertEqual(self.run_cli("qa", "readiness", "--check", "quarantine-review"), 0, self.err)
            self.assertIn("quarantine-review: fail", self.out)
            scope = ("--case", "TC-001", "--build", "rc2", "--environment", "staging", "--by", "QA")
            manual = ("qa", "run", "record", *scope, "--result", "passed", "--evidence", "Tester note")
            self.assertEqual(self.run_cli(*manual), 0, self.err)
            self.assertIn("Observed passed; excluded by QN-001", self.out)
            store = sdlc.Store(self.root).load_all()
            fingerprint = sdlc.select_verification_command(store, "fixture")["fingerprint"]
            self.assertEqual(self.human(
                "qa", "run", "execute", *scope, "--verify-command", "fixture", typed=f"RUN fixture {fingerprint}",
            ), 1, self.err)
            self.assertIn("Observed passed; excluded by QN-001", self.out)
            self.assertEqual(self.run_cli(
                "qa", "quarantine", "resolve", "QN-001", "--reason", "Tester restored stable data", "--by", "Tester",
            ), 0, self.err)
            self.assertEqual(self.run_cli(*manual), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "metrics", "--build", "rc2", "--environment", "staging", "--from", "2030-01-01",
            "--until", "2030-01-03",
        ), 0, self.err)
        self.assertIn("passed=1, failed=0", self.out)
        self.assertIn("quarantined=2", self.out)

    def test_req_073_076_strict_selection_is_human_only_and_isolated_to_request_boundaries(self):
        self.approve_planning_fixture()
        self.assertEqual(self.human("qa", "enable", "--by", "Pat", typed="ENABLE QA"), 0, self.err)
        strict = ("qa", "strict", "--boundary", "g4", "--check", "open-severe-defects", "--by", "Pat",
                  "--reason", "Check severe defects before release")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*strict, "--on"), 2)
        self.assertEqual(self.human(
            *strict, "--on", typed="ENABLE QA STRICT g4 open-severe-defects",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "defect", "add", "--title", "Receipt omits total", "--severity", "critical", "--priority", "urgent",
            "--environment", "staging", "--found-build", "rc2", "--by", "QA",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "bug", "--title", "Check totals", "--req", "REQ-001",
        ), 0, self.err)
        self.approve("G2")
        self.approve("G3")
        for status in ("in-progress", "review", "done"):
            self.assertEqual(self.run_cli(
                "task", "update", "T-001", "--status", status, "--evidence", "Synthetic evidence",
            ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "readiness", "--check", "open-severe-defects", "--skip", "open-severe-defects",
            "--by", "QA", "--reason", "Run on demand later",
        ), 0, self.err)
        self.assertIn("open-severe-defects: skipped", self.out)
        artifact = self.root / "docs" / "G4.md"
        artifact.write_text("Synthetic review\n", encoding="utf-8")
        request = ("gate", "request", "G4", "--artifact", str(artifact), "--summary", "Synthetic strict checks")
        with mock.patch.object(sdlc_cli.qa, "read_qa_state", side_effect=sdlc.SdlcError("Unreadable QA settings")):
            self.assertEqual(self.run_cli(*request), 2)
            self.assertIn("Selected strict QA checks for g4 cannot be evaluated", self.err)
        self.assertEqual(self.run_cli(*request, "--skip-qa", "--qa-by", "QA"), 2)
        self.assertIn("Cannot skip selected strict QA checks", self.err)
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("open-severe-defects: fail (DEF-001)", self.err)
        self.assertNotEqual(sdlc.Store(self.root).load_all().gate("G4")["status"], "pending")
        self.assertEqual(self.human(
            *strict, "--off", typed="DISABLE QA STRICT g4 open-severe-defects",
        ), 0, self.err)
        self.assertEqual(self.run_cli(*request, "--skip-qa", "--qa-by", "Pat"), 0, self.err)
        self.assertIn("skipped for this g4 request; not a pass", self.out)
        self.assertEqual(self.human("gate", "approve", "G4", "--by", "Pat", typed="APPROVE G4"), 0, self.err)
        self.assertEqual(self.human(
            "qa", "strict", "--boundary", "deployment", "--check", "regression", "--on", "--by", "Pat",
            "--reason", "Require candidate suite evidence", typed="ENABLE QA STRICT deployment regression",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "regression", "plan", "--bug", "T-001", "--tier", "smoke", "--suite", "receipts",
            "--build", "rc2", "--environment", "staging", "--by", "QA", "--rationale", "Smoke-test receipts",
        ), 0, self.err)
        deploy = (
            "deploy", "request", "--env", "production", "--version", "v2", "--plan", str(artifact),
            "--qa-build", "rc2", "--qa-environment", "staging", "--qa-plan", "RP-001",
        )
        self.assertEqual(self.run_cli(*deploy), 2)
        self.assertIn("regression: unavailable (receipts (unrun)=unavailable)", self.err)
        self.assertEqual(sdlc.Store(self.root).load_all().project["deployments"], [])
        self.assertEqual(self.run_cli(
            "qa", "run", "record", "--suite", "receipts", "--result", "passed", "--build", "rc2",
            "--environment", "staging", "--by", "QA", "--evidence", "Synthetic suite note",
        ), 0, self.err)
        self.assertEqual(self.run_cli(*deploy), 0, self.err)
        self.assertIn("open-severe-defects: fail", self.err)
        self.assertEqual(sdlc.Store(self.root).load_all().project["deployments"][0]["status"], "requested")

    def test_req_076_deferred_defects_require_human_acceptance_for_selected_build(self):
        self.assertEqual(self.run_cli(
            "qa", "defect", "add", "--title", "Cosmetic issue", "--severity", "low", "--priority", "normal",
            "--environment", "staging", "--found-build", "rc2", "--by", "QA",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "deferral", "propose", "DEF-001", "--build", "rc2", "--by", "QA", "--reason", "Cosmetic only",
        ), 0, self.err)
        readiness = ("qa", "readiness", "--check", "deferred-defects", "--qa-environment", "staging")
        self.assertEqual(self.run_cli(*readiness, "--qa-build", "rc2"), 0, self.err)
        self.assertIn("deferred-defects: fail", self.out)
        accept = ("qa", "deferral", "accept", "DEF-001", "--build", "rc2", "--by", "Pat", "--reason", "Defer to v3")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*accept), 2)
        self.assertEqual(self.human(*accept, typed="ACCEPT DEFERRAL DEF-001 FOR rc2"), 0, self.err)
        self.assertEqual(self.run_cli(*readiness, "--qa-build", "rc2"), 0, self.err)
        self.assertIn("deferred-defects: pass - 1 recorded deferrals; all accepted for rc2", self.out)
        self.assertEqual(self.run_cli(*readiness, "--qa-build", "rc3"), 0, self.err)
        self.assertIn("0 recorded deferrals", self.out)

    def test_req_076_must_criteria_require_complete_design_and_scoped_case_evidence(self):
        self.assertEqual(self.run_cli(
            "req", "add", "--title", "Match totals", "--priority", "must",
            "--acceptance", "The receipt shows the order total",
        ), 0, self.err)
        self.assertEqual(self.run_cli("qa", "review", "--register", "--by", "QA"), 0, self.err)
        self.assertEqual(self.run_cli(
            "qa", "case", "add", "--title", "Compare totals", "--ac", "REQ-001.AC-01", "--coverage", "full",
            "--level", "integration", "--type", "functional", "--priority", "normal", "--step", "Compare values",
            "--expected", "Matching totals", "--by", "QA",
        ), 0, self.err)
        check = (
            "qa", "readiness", "--check", "must-criteria", "--qa-build", "rc2", "--qa-environment", "staging",
        )
        self.assertEqual(self.run_cli(*check), 0, self.err)
        self.assertIn("REQ-001.AC-01=unavailable", self.out)
        for build, result, state in (("rc1", "passed", "unavailable"), ("rc2", "skipped", "skipped"),
                                     ("rc2", "failed", "fail"), ("rc2", "passed", "pass")):
            self.assertEqual(self.run_cli(
                "qa", "run", "record", "--case", "TC-001", "--build", build, "--environment", "staging",
                "--by", "QA", "--result", result, "--evidence", "Tester note",
            ), 0, self.err)
            self.assertEqual(self.run_cli(*check), 0, self.err)
            self.assertIn(f"must-criteria: {state} -", self.out)


class QaT3WalkthroughTest(TrackerCase):
    def test_req_036_049_051_073_076_t3_synthetic_qa_intake_to_release(self):
        actor = "Synthetic QA fixture only"
        reviewer = "Synthetic independent reviewer only"

        def step(*args):
            self.assertEqual(self.run_cli(*args), 0, f"{args}: {self.err}{self.out}")

        def decide(gate):
            artifact = self.root / "docs" / f"{gate}.md"
            artifact.write_text(f"# {gate} evidence (synthetic fixture only)\n", encoding="utf-8")
            step("gate", "request", gate, "--artifact", str(artifact), "--summary", actor)
            self.assertEqual(self.human(
                "gate", "approve", gate, "--by", actor, typed=f"APPROVE {gate}"
            ), 0, self.err)

        step("phase", "intake")
        step("phase", "requirements")
        step("req", "add", "--title", "Display totals", "--priority", "must",
             "--acceptance", "The receipt displays the correct order total")
        step("qa", "review", "--register", "--by", actor)
        step("qa", "status")
        self.assertIn("QA integration: disabled", self.out)
        self.prepare_g1_requirements(self.root)
        decide("G1")
        step("phase", "design")
        decide("G2")
        step("phase", "planning")
        step("task", "add", "--type", "bug", "--title", "Fix receipt total", "--req", "REQ-001")
        platform = "windows" if sys.platform == "win32" else sys.platform
        step("verify", "add", "fixture", "--kind", "test", "--no-effects", "--argv", platform,
             json.dumps([sys.executable, "-c", "raise SystemExit(0)"]))
        decide("G3")
        step("phase", "implementation")
        step("task", "update", "T-001", "--status", "in-progress")
        step("qa", "case", "add", "--title", "Compare totals", "--ac", "REQ-001.AC-01", "--coverage", "full",
             "--level", "integration", "--type", "functional", "--priority", "normal", "--step", "Compare values",
             "--expected", "Matching totals", "--by", actor)
        step("qa", "defect", "add", "--title", "Missing total", "--severity", "high", "--priority", "urgent",
             "--environment", "staging", "--found-build", "rc1", "--task", "T-001", "--test", "TC-001", "--by", actor)
        for status in ("triaged", "in-progress", "fixed", "retest"):
            flags = ("--fixed-build", "rc2") if status == "fixed" else ()
            step("qa", "defect", "update", "DEF-001", "--status", status, "--by", actor, *flags)
        step("qa", "skip", "DEF-001 retest", "--by", reviewer, "--reason", "Wait for synthetic test data")
        step("task", "update", "T-001", "--status", "review", "--evidence", actor)
        step("task", "update", "T-001", "--status", "done")
        step("phase", "testing")
        step("phase", "review")

        artifact = self.root / "docs" / "G4.md"
        artifact.write_text("# G4 evidence (synthetic fixture only)\n", encoding="utf-8")
        scope = ("--qa-build", "rc2", "--qa-environment", "staging")
        g4 = ("gate", "request", "G4", "--summary", actor, "--artifact", str(artifact), *scope)
        step(*g4)
        self.assertNotIn("QA", self.err)
        self.assertEqual(self.human("qa", "enable", "--by", actor, typed="ENABLE QA"), 0, self.err)
        step(*g4)
        self.assertIn("QA unverified-fixes: fail", self.err)
        self.assertEqual(self.human(
            "qa", "strict", "--boundary", "g4", "--check", "unverified-fixes", "--on", "--by", actor,
            "--reason", actor, typed="ENABLE QA STRICT g4 unverified-fixes",
        ), 0, self.err)
        self.assertEqual(self.run_cli(*g4), 2)
        self.assertEqual(self.run_cli(
            "qa", "defect", "verify", "DEF-001", "--build", "rc2", "--result", "passed", "--by", actor,
        ), 2)
        step("qa", "defect", "verify", "DEF-001", "--build", "rc2", "--result", "failed", "--by", reviewer)
        self.assertIn("reopened", self.out)
        self.assertEqual(self.run_cli(*g4), 2)
        for status in ("in-progress", "fixed", "retest"):
            flags = ("--fixed-build", "rc2") if status == "fixed" else ()
            step("qa", "defect", "update", "DEF-001", "--status", status, "--by", actor, *flags)
        step("qa", "defect", "verify", "DEF-001", "--build", "rc2", "--result", "passed", "--by", reviewer)
        step(*g4)
        self.assertEqual(self.human("gate", "approve", "G4", "--by", actor, typed="APPROVE G4"), 0, self.err)
        step("phase", "release")

        step("qa", "regression", "plan", "--bug", "T-001", "--tier", "smoke", "--suite", "receipts",
             "--build", "rc2", "--environment", "staging", "--by", actor, "--rationale", actor)
        self.assertEqual(self.human(
            "qa", "strict", "--boundary", "deployment", "--check", "regression", "--on", "--by", actor,
            "--reason", actor, typed="ENABLE QA STRICT deployment regression",
        ), 0, self.err)
        step("qa", "readiness", "--check", "regression", "--skip", "regression", "--by", actor, *scope,
             "--qa-plan", "RP-001")
        deploy = ("deploy", "request", "--env", "fixture", "--version", "1.0", "--plan", str(artifact),
                  *scope, "--qa-plan", "RP-001")
        self.assertEqual(self.run_cli(*deploy), 2)
        run = ("qa", "run", "execute", "--suite", "receipts", "--build", "rc2", "--environment", "staging",
               "--verify-command", "fixture", "--by", actor)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*run), 2)
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(sdlc.qa_runs(sdlc.load_qa(store)), [])
        fingerprint = sdlc.select_verification_command(store, "fixture")["fingerprint"]
        self.assertEqual(self.human(*run, typed=f"RUN fixture {fingerprint}"), 0, self.err)
        step(*deploy)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 1)
        self.assertEqual(self.human(
            "deploy", "approve", "D-001", "--by", actor, typed="DEPLOY D-001 TO fixture",
        ), 0, self.err)
        step("deploy", "check", "D-001")
        step("deploy", "record", "D-001", "--result", "succeeded", "--evidence", actor)
        step("phase", "operations")
        step("validate")
        state = sdlc.load_qa(sdlc.Store(self.root).load_all())
        self.assertEqual([entry["status"] for entry in state["skips"]], ["skipped", "skipped"])
