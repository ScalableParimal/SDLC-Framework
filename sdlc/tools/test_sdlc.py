import datetime as dt
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import sdlc  # noqa: E402
import sdlc_cli.baseline_records  # noqa: E402
import sdlc_cli.core  # noqa: E402
import sdlc_cli.github_project  # noqa: E402
import sdlc_cli.github_sync  # noqa: E402
import sdlc_cli.seams  # noqa: E402
import sdlc_cli.verification_runner  # noqa: E402
from security_policy import confirmation_phrase  # noqa: E402
from ux_check import check_ux  # noqa: E402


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
        return self.run_cli_at(self.root, *argv)

    def run_cli_at(self, root, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sdlc.main(["--root", str(root), *argv])
        self.out, self.err = out.getvalue(), err.getvalue()
        return code

    def human(self, *argv, typed):
        with mock.patch.object(sys.stdin, "isatty", return_value=True), mock.patch(
            "builtins.input", return_value=typed
        ):
            return self.run_cli(*argv)

    def human_at(self, root, *argv, typed):
        with mock.patch.object(sys.stdin, "isatty", return_value=True), mock.patch(
            "builtins.input", return_value=typed
        ):
            return self.run_cli_at(root, *argv)

    def git_commit_all(self, root):
        subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True, text=True)
        subprocess.run(
            ["git", "-c", "user.name=SDLC Test", "-c", "user.email=sdlc-test@example.invalid",
             "commit", "-m", "fixture"],
            cwd=root,
            check=True,
            capture_output=True,
            text=True,
        )
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def approve(self, gate):
        if gate == "G1":
            self.prepare_g1_requirements(self.root)
        doc = self.root / "docs" / f"{gate}.md"
        doc.write_text("evidence\n", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", gate, "--artifact", str(doc), "--summary", "s"), 0, self.err)
        self.assertEqual(self.human("gate", "approve", gate, "--by", "Pat", typed=f"APPROVE {gate}"), 0, self.err)

    def prepare_g1_requirements(self, root):
        store = sdlc.Store(root).load_all()
        for requirement in store.requirements:
            if requirement["status"] == "removed":
                continue
            deferred = requirement.get("deferral_reason") and requirement.get("target_release")
            if (
                sdlc.effective_requirement_maturity(requirement) == "agreed"
                or deferred
            ):
                continue
            change = next(
                (
                    cr for cr in store.change_requests
                    if cr.get("status") == "approved"
                    and requirement["id"] in cr.get("requirements", [])
                ),
                None,
            )
            change_flags = ["--cr", change["id"]] if change else []
            owners = sdlc.requirement_owners(requirement)
            if not owners:
                self.assertEqual(
                    self.run_cli_at(
                        root,
                        "req", "owner", requirement["id"], "--add", "Test Owner",
                        *change_flags,
                    ),
                    0,
                    self.err,
                )
                owners = ["Test Owner"]
            endorsed = {
                item["owner"].casefold(): item["decision"]
                for item in sdlc.requirement_endorsements(requirement)
            }
            for owner in owners:
                if endorsed.get(owner.casefold()) != "endorsed":
                    self.assertEqual(
                        self.run_cli_at(
                            root,
                            "req", "endorse", requirement["id"], "--by", owner,
                            "--decision", "endorsed", *change_flags,
                        ),
                        0,
                        self.err,
                    )
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "req", "maturity", requirement["id"], "--value", "agreed",
                    *change_flags,
                ),
                0,
                self.err,
            )

    def approve_planning_fixture(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Deliver the project", "--priority", "should"), 0)
        self.approve("G1")

    def approve_change(self, *req_ids):
        flags = [value for req_id in req_ids for value in ("--req", req_id)]
        self.assertEqual(self.run_cli("cr", "add", "--title", "Revise scope", "--requester", "Pat",
                                     "--reason", "Update the requirement", *flags), 0, self.err)
        change = sdlc.Store(self.root).load_all().change_requests[-1]
        doc = self.root / change["document"]
        doc.parent.mkdir(exist_ok=True)
        doc.write_text("Reviewed change: " + ", ".join(req_ids), encoding="utf-8")
        cr_id = change["id"]
        self.assertEqual(
            self.run_cli("cr", "triage", cr_id, "--by", "BA", "--priority", "high", "--urgency", "normal"),
            0, self.err,
        )
        self.assertEqual(self.human("cr", "approve", cr_id, "--by", "Pat", typed=f"APPROVE {cr_id}"), 0, self.err)
        return cr_id

    def import_historical_cr(self, cr_id="CR-001", req_ids=("REQ-001",), requester="Pat",
                             decided_on="2026-12-03", commit=None):
        args = ["cr", "import", cr_id, "--requester", requester, "--decided-on", decided_on]
        for req_id in req_ids:
            args.extend(("--req", req_id))
        if commit:
            args.extend(("--commit", commit))
        return self.human(*args, typed=f"IMPORT HISTORICAL {cr_id}")

    def prepare_approved_deployment(self):
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Deliver the project", "--acceptance", "Project is delivered"),
            0, self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli("task", "add", "--type", "doc", "--title", "Document delivery", "--req", "REQ-001"),
            0, self.err,
        )
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "Documentation verified"),
            0, self.err,
        )
        self.approve("G4")
        plan = self.root / "docs" / "release" / "deploy.md"
        plan.write_text("deployment plan\n", encoding="utf-8")
        return plan

    def prepare_supersession(self):
        plan = self.prepare_approved_deployment()
        for deploy_id in ("D-001", "D-002"):
            self.assertEqual(self.run_cli(
                "deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(plan)
            ), 0, self.err)
            self.assertEqual(self.human(
                "deploy", "approve", deploy_id, "--by", "Fixture approver",
                typed=f"DEPLOY {deploy_id} TO test",
            ), 0, self.err)
        self.assertEqual(self.run_cli(
            "deploy", "record", "D-002", "--result", "succeeded", "--evidence", "Synthetic result"
        ), 0, self.err)


class AutonomyEligibilityTest(TrackerCase):
    def prepare_eligible_task(self, task_type="doc"):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", task_type, "--title", "Update the user guide", "--req", "REQ-001"
        ), 0, self.err)
        task_id = "T-001"
        self.assertEqual(self.run_cli("verify", "add", "unit-tests", "--kind", "test",
                                      "--argv", "windows" if sys.platform == "win32" else sys.platform,
                                      json.dumps([sys.executable, "-c", "pass"]), "--no-effects"), 0, self.err)
        self.approve("G2")
        plan = self.root / "docs" / "plan"
        plan.mkdir(parents=True, exist_ok=True)
        (plan / "delivery-plan.md").write_text("Reviewed delivery plan\n", encoding="utf-8")
        eligibility = plan / sdlc.AUTONOMY_ELIGIBILITY_FILENAME
        eligibility.write_text(json.dumps({
            "version": 1,
            "tasks": [{
                "id": task_id,
                "type": task_type,
                "requirements": ["REQ-001"],
                "allowed_paths": ["docs/guide.md"],
                "required_checks": ["unit-tests"],
            }],
        }, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "gate", "request", "G3",
            "--artifact", "docs/plan/delivery-plan.md",
            "--artifact", "docs/plan/" + sdlc.AUTONOMY_ELIGIBILITY_FILENAME,
            "--summary", "Reviewed task eligibility and checks",
        ), 0, self.err)
        self.assertEqual(self.human(
            "gate", "approve", "G3", "--by", "Pat", typed="APPROVE G3"
        ), 0, self.err)
        self.assertEqual(self.human(
            "autonomy", "set-profile", "autonomous", "--by", "Pat",
            typed="AUTONOMY SET-PROFILE autonomous",
        ), 0, self.err)
        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True, text=True)
        self.git_commit_all(self.root)
        return task_id, sdlc.select_verification_command(
            sdlc.Store(self.root).load_all(), "unit-tests"
        )["fingerprint"]

    def start_eligible_task(self, task_id="T-001"):
        self.assertEqual(self.run_cli("task", "update", task_id, "--status", "in-progress"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        task = store.find(store.tasks, task_id, "task")
        self.assertIn("autonomy_start", task)

    def record_check(self, fingerprint, result="passed", exit_code=0):
        store = sdlc.Store(self.root).load_all()
        store.log(
            "verification-run", name="unit-tests", fingerprint=fingerprint,
            result=result, exit_code=exit_code,
        )

    def test_req_072_approved_g3_scope_and_passing_evidence_allow_completion(self):
        task_id, fingerprint = self.prepare_eligible_task()
        self.start_eligible_task(task_id)
        guide = self.root / "docs" / "guide.md"
        guide.parent.mkdir(parents=True, exist_ok=True)
        guide.write_text("# Guide\n", encoding="utf-8")
        self.record_check(fingerprint)
        self.assertEqual(self.run_cli(
            "task", "update", task_id, "--status", "done", "--autonomous",
            "--evidence", "unit-tests: 1 passed", "--docs-updated", "docs/guide.md",
        ), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        task = store.find(store.tasks, task_id, "task")
        self.assertEqual(task["status"], "done")
        self.assertEqual(task["autonomy_completion"]["checks"], {"unit-tests": fingerprint})
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_072_scope_drift_and_nonpassing_checks_fail_closed(self):
        task_id, fingerprint = self.prepare_eligible_task()
        self.start_eligible_task(task_id)
        outside = self.root / "docs" / "other.md"
        outside.write_text("out of scope\n", encoding="utf-8")
        self.record_check(fingerprint)
        self.assertEqual(self.run_cli(
            "task", "update", task_id, "--status", "done", "--autonomous",
            "--evidence", "unit-tests: 1 passed", "--docs-not-needed", "Fixture",
        ), 2)
        self.assertIn("outside its G3 allowlist", self.err)

    def test_req_072_skipped_and_failed_required_checks_do_not_complete(self):
        task_id, fingerprint = self.prepare_eligible_task()
        self.start_eligible_task(task_id)
        guide = self.root / "docs" / "guide.md"
        guide.write_text("# Guide\n", encoding="utf-8")
        for result, exit_code, expected in (
            (None, None, "has not run"),
            ("skipped", 0, "not passing"),
            ("failed", 1, "not passing"),
        ):
            with self.subTest(result=result):
                if result is not None:
                    self.record_check(fingerprint, result, exit_code)
                self.assertEqual(self.run_cli(
                    "task", "update", task_id, "--status", "done", "--autonomous",
                    "--evidence", "unit-tests: result recorded", "--docs-updated", "docs/guide.md",
                ), 2)
                self.assertIn(expected, self.err)
                state = sdlc.Store(self.root).load_all()
                self.assertEqual(state.tasks[0]["status"], "in-progress")

    def test_req_072_changed_g3_artifact_invalidates_autonomous_completion(self):
        task_id, fingerprint = self.prepare_eligible_task()
        self.start_eligible_task(task_id)
        guide = self.root / "docs" / "guide.md"
        guide.write_text("# Guide\n", encoding="utf-8")
        self.record_check(fingerprint)
        artifact = self.root / "docs" / "plan" / sdlc.AUTONOMY_ELIGIBILITY_FILENAME
        artifact.write_text(artifact.read_text(encoding="utf-8").replace(
            "docs/guide.md", "docs/other.md"
        ), encoding="utf-8")
        self.assertEqual(self.run_cli(
            "task", "update", task_id, "--status", "done", "--autonomous",
            "--evidence", "unit-tests: 1 passed", "--docs-updated", "docs/guide.md",
        ), 2)
        self.assertIn("G3 artifact changed", self.err)

    def test_req_072_changed_verification_configuration_invalidates_g3_binding(self):
        task_id, _ = self.prepare_eligible_task()
        self.start_eligible_task(task_id)
        registry = self.root / ".sdlc" / "verification-commands.json"
        data = json.loads(registry.read_text(encoding="utf-8"))
        platform = "windows" if sys.platform == "win32" else sys.platform
        data["commands"][0]["platforms"][platform]["argv"] = [sys.executable, "-c", "print('changed')"]
        registry.write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(self.run_cli(
            "task", "update", task_id, "--status", "done", "--autonomous",
            "--evidence", "unit-tests: 1 passed", "--docs-not-needed", "Fixture",
        ), 2)
        self.assertIn("verification configuration changed", self.err)

    def test_req_072_legacy_g3_approval_cannot_use_autonomous_completion(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "doc", "--title", "Update the user guide", "--req", "REQ-001"
        ), 0, self.err)
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(self.human(
            "autonomy", "set-profile", "autonomous", "--by", "Pat",
            typed="AUTONOMY SET-PROFILE autonomous",
        ), 0, self.err)
        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True, text=True)
        self.git_commit_all(self.root)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", "T-001", "--status", "done", "--autonomous",
            "--evidence", "Task evidence",
        ), 2)
        self.assertIn("No verified task-start Git snapshot", self.err)

    def test_req_072_preexisting_product_changes_keep_task_on_review_path(self):
        task_id, _ = self.prepare_eligible_task()
        (self.root / "docs" / "preexisting.md").write_text("already changed\n", encoding="utf-8")
        self.assertEqual(self.run_cli("task", "update", task_id, "--status", "in-progress"), 0, self.err)
        self.assertIn("human-review path remains required", self.out)
        self.assertEqual(self.run_cli(
            "task", "update", task_id, "--status", "done", "--autonomous",
            "--evidence", "Task evidence", "--docs-not-needed", "Fixture",
        ), 2)
        self.assertIn("No verified task-start Git snapshot", self.err)

    def test_req_072_prohibited_types_and_paths_cannot_enter_g3_allowlist(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "doc", "--title", "Update the user guide", "--req", "REQ-001"
        ), 0, self.err)
        self.approve("G2")
        plan = self.root / "docs" / "plan"
        plan.mkdir(parents=True, exist_ok=True)
        (plan / "delivery-plan.md").write_text("Plan\n", encoding="utf-8")
        policy = plan / sdlc.AUTONOMY_ELIGIBILITY_FILENAME
        document = {
            "version": 1,
            "tasks": [{
                "id": "T-001",
                "type": "feature",
                "requirements": ["REQ-001"],
                "allowed_paths": ["docs/authentication.md"],
                "required_checks": ["unit-tests"],
            }],
        }
        policy.write_text(json.dumps(document), encoding="utf-8")
        self.assertEqual(self.run_cli(
            "gate", "request", "G3",
            "--artifact", "docs/plan/delivery-plan.md",
            "--summary", "Eligibility artifact omitted",
        ), 2)
        self.assertIn("Include docs/plan/autonomy-eligibility.json", self.err)
        request = (
            "gate", "request", "G3",
            "--artifact", "docs/plan/delivery-plan.md",
            "--artifact", "docs/plan/" + sdlc.AUTONOMY_ELIGIBILITY_FILENAME,
            "--summary", "Invalid low-risk task classification",
        )
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("not an eligible low-risk task type", self.err)
        document["tasks"][0]["type"] = "doc"
        policy.write_text(json.dumps(document), encoding="utf-8")
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test",
            "--argv", "windows" if sys.platform == "win32" else sys.platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "gate", "request", "G3",
            "--artifact", "docs/plan/delivery-plan.md",
            "--artifact", "docs/plan/" + sdlc.AUTONOMY_ELIGIBILITY_FILENAME,
            "--summary", "Invalid low-risk task classification",
        ), 2)
        self.assertIn("prohibited or invalid allowed path", self.err)
        document["tasks"][0]["allowed_paths"] = [
            "docs/business/guide.md", "docs/design/guide.md",
        ]
        policy.write_text(json.dumps(document), encoding="utf-8")
        self.assertEqual(self.run_cli(
            "gate", "request", "G3",
            "--artifact", "docs/plan/delivery-plan.md",
            "--artifact", "docs/plan/" + sdlc.AUTONOMY_ELIGIBILITY_FILENAME,
            "--summary", "Cross-component task classification",
        ), 2)
        self.assertIn("spans multiple path components", self.err)
        document["tasks"][0]["allowed_paths"] = ["package.json"]
        policy.write_text(json.dumps(document), encoding="utf-8")
        self.assertEqual(self.run_cli(
            "gate", "request", "G3",
            "--artifact", "docs/plan/delivery-plan.md",
            "--artifact", "docs/plan/" + sdlc.AUTONOMY_ELIGIBILITY_FILENAME,
            "--summary", "Dependency manifest task classification",
        ), 2)
        self.assertIn("prohibited or invalid allowed path", self.err)


class AutonomyFoundationTest(TrackerCase):
    def test_req_072_legacy_assisted_and_interactive_owner_only(self):
        state = self.root / ".sdlc" / "autonomy.json"
        self.assertEqual(self.run_cli("autonomy", "status"), 0, self.err)
        self.assertIn("Assisted", self.out)
        self.assertFalse(state.exists())
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertNotEqual(self.run_cli("autonomy", "set-profile", "balanced", "--by", "Pat"), 0)
        self.assertFalse(state.exists())
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        self.assertNotEqual(self.human(
            "autonomy", "set-profile", "autonomous", "--by", "Other",
            typed="AUTONOMY SET-PROFILE autonomous"
        ), 0)
        self.assertEqual(self.run_cli("autonomy", "status"), 0, self.err)
        self.assertIn("Balanced", self.out)
        self.assertNotEqual(self.run_cli("gate", "check", "G3"), 0)

    def test_req_072_sync_scope_expiry_and_revocation(self):
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        grant_args = (
            "autonomy", "grant-sync", "--repository", "owner/repo", "--project", "owner/1",
            "--authorization-fingerprint", "a" * 64, "--by", "Pat",
        )
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:00:00+00:00"), \
                mock.patch.object(sdlc_cli.github_project, "github_authorization_fingerprint", return_value="a" * 64):
            self.assertNotEqual(self.human(*grant_args, "--field", "issue:state",
                                          typed="AUTONOMY GRANT-SYNC AG-001"), 0)
            self.assertEqual(self.human(*grant_args, "--field", "project:Status",
                                       typed="AUTONOMY GRANT-SYNC AG-001"), 0, self.err)
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-31T00:00:00+00:00"):
            self.assertEqual(self.run_cli("validate"), 1)
            self.assertIn("AG-001 is expired", self.out)
            self.assertEqual(self.human("autonomy", "revoke", "AG-001", "--reason", "Expired",
                                       "--by", "Pat", typed="AUTONOMY REVOKE AG-001"), 0, self.err)
            self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_072_sync_grant_captures_active_authorization_fingerprint(self):
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        gh = FakeGh()
        grant_args = (
            "autonomy", "grant-sync", "--repository", "octocat/sample", "--project", "octocat/42",
            "--create-issues", "--field", "project:Status", "--by", "Pat",
        )
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            expected_fingerprint = sdlc.github_authorization_fingerprint()
            self.assertEqual(self.human(
                *grant_args, typed="AUTONOMY GRANT-SYNC AG-001"
            ), 0, self.err)
        state = json.loads((self.root / ".sdlc" / "autonomy.json").read_text(encoding="utf-8"))
        self.assertEqual(state["grants"][0]["scope"]["authorization"], expected_fingerprint)

    def test_req_072_changed_or_missing_state_refuses_record_use(self):
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        path = self.root / ".sdlc" / "autonomy.json"
        state = json.loads(path.read_text(encoding="utf-8"))
        state["profile"] = "autonomous"
        path.write_text(json.dumps(state), encoding="utf-8")
        self.assertNotEqual(self.run_cli("autonomy", "status"), 0)
        self.assertIn("does not match", self.err)
        path.unlink()
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("Autonomy state is missing", self.out)

    def test_req_072_tampered_owner_decision_is_detected(self):
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        history = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        decision = next(event for event in events if event.get("event") == "autonomy-owner-decision")
        decision["action"] = "grant-sync"
        history.write_text("\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8")
        self.assertNotEqual(self.run_cli("autonomy", "status"), 0)
        self.assertIn("does not match", self.err)

    def test_req_072_legacy_owner_decisions_remain_usable(self):
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        history = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        decision = next(event for event in events if event.get("event") == "autonomy-owner-decision")
        legacy_fields = {
            "at", "event", "action", "subject", "by", "human_confirmed", "revision",
            "state_sha256", "grant", "reason",
        }
        events[events.index(decision)] = {key: value for key, value in decision.items() if key in legacy_fields}
        history.write_text("\n".join(json.dumps(event) for event in events) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("autonomy", "status"), 0, self.err)
        self.assertEqual(self.human(
            "autonomy", "set-profile", "autonomous", "--by", "Pat",
            typed="AUTONOMY SET-PROFILE autonomous"
        ), 0, self.err)
        self.assertEqual(self.run_cli("autonomy", "status"), 0, self.err)
        self.assertIn("Autonomous", self.out)

    def test_req_072_verification_grant_is_bound_to_command_and_trusted_inputs(self):
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        command = sdlc.select_verification_command(sdlc.Store(self.root).load_all(), "unit-tests")
        grant_args = (
            "autonomy", "grant-verify", "--by", "Pat",
            "--command-fingerprint", command["fingerprint"], "--input-fingerprint", "c" * 64,
            "--session", "work-1", "--expires-at", "2030-01-01T02:00:00Z",
        )
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:00:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value="c" * 64) as fingerprint:
            with mock.patch.object(sdlc_cli.seams, "confirm_human") as consent:
                self.assertNotEqual(self.run_cli(
                    *grant_args[:6], "--input-fingerprint", "d" * 64, *grant_args[8:]
                ), 0)
                self.assertIn("does not match the current repository", self.err)
                consent.assert_not_called()
            self.assertEqual(self.human(
                *grant_args, typed="AUTONOMY GRANT-VERIFY AG-001"
            ), 0, self.err)
            self.assertEqual(fingerprint.call_count, 3)
            self.assertIn("Verification command bound to this grant", self.out)
            self.assertIn('"name": "unit-tests"', self.out)
        self.assertEqual(self.run_cli("autonomy", "status"), 0, self.err)
        self.assertIn('"session": "work-1"', self.out)
        self.assertIn("Windows Sandbox", self.out)
        grant = json.loads((self.root / ".sdlc" / "autonomy.json").read_text(encoding="utf-8"))["grants"][0]
        self.assertEqual(grant["policy_version"], sdlc.VERIFICATION_GRANT_POLICY_VERSION)
        legacy_grant = dict(grant, policy_version=sdlc.AUTONOMY_POLICY_VERSION)
        self.assertEqual(
            sdlc.autonomy_grant_status(legacy_grant, sdlc.autonomy_utc("2030-01-01T00:30:00Z")),
            "stale-policy",
        )

    def test_req_072_autonomous_profile_does_not_bypass_gate_or_deployment_approval(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "doc", "--title", "Document delivery", "--req", "REQ-001"
        ), 0, self.err)
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(self.run_cli(
            "task", "update", "T-001", "--status", "in-progress"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", "T-001", "--status", "done", "--evidence", "Documentation verified"
        ), 0, self.err)
        self.assertEqual(self.human(
            "autonomy", "set-profile", "autonomous", "--by", "Pat",
            typed="AUTONOMY SET-PROFILE autonomous",
        ), 0, self.err)

        gate_artifact = self.root / "docs" / "G4.md"
        gate_artifact.write_text("release evidence\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "gate", "request", "G4", "--artifact", str(gate_artifact), "--summary", "Release review"
        ), 0, self.err)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("gate", "approve", "G4", "--by", "Pat"), 2)
        self.assertIn("human", self.err.casefold())
        self.assertEqual(sdlc.Store(self.root).load_all().gate("G4")["status"], "pending")
        self.assertEqual(self.human(
            "gate", "approve", "G4", "--by", "Pat", typed="APPROVE G4"
        ), 0, self.err)

        deploy_plan = self.root / "docs" / "release" / "deploy.md"
        deploy_plan.parent.mkdir(parents=True, exist_ok=True)
        deploy_plan.write_text("deployment plan\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(deploy_plan)
        ), 0, self.err)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("deploy", "approve", "D-001", "--by", "Pat"), 2)
        self.assertIn("human", self.err.casefold())
        self.assertEqual(sdlc.Store(self.root).load_all().project["deployments"][0]["status"], "requested")
        self.assertEqual(self.human(
            "deploy", "approve", "D-001", "--by", "Pat", typed="DEPLOY D-001 TO test"
        ), 0, self.err)


class AutonomyT3WalkthroughTest(TrackerCase):
    def test_req_072_t3_synthetic_intake_to_release_is_isolated_and_fail_closed(self):
        self.assertEqual(self.run_cli("autonomy", "status"), 0, self.err)
        self.assertIn("Assisted", self.out)
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "doc", "--title", "Document delivery", "--req", "REQ-001"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "doc", "--title", "Document batch handling", "--req", "REQ-001"
        ), 0, self.err)
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        self.approve("G2")

        plan = self.root / "docs" / "plan"
        plan.mkdir(parents=True, exist_ok=True)
        (plan / "delivery-plan.md").write_text(
            "Synthetic delivery plan\n\n| Task | Scope |\n|---|---|\n"
            "| T-001 | Document delivery (REQ-001) |\n"
            "| T-002 | Document batch handling (REQ-001) |\n",
            encoding="utf-8",
        )
        eligibility = {
            "version": 1,
            "tasks": [{
                "id": "T-001",
                "type": "doc",
                "requirements": ["REQ-001"],
                "allowed_paths": ["docs/guide.md"],
                "required_checks": ["unit-tests"],
            }],
        }
        (plan / sdlc.AUTONOMY_ELIGIBILITY_FILENAME).write_text(
            json.dumps(eligibility), encoding="utf-8"
        )
        self.assertEqual(self.run_cli(
            "gate", "request", "G3",
            "--artifact", "docs/plan/delivery-plan.md",
            "--artifact", "docs/plan/" + sdlc.AUTONOMY_ELIGIBILITY_FILENAME,
            "--summary", "Synthetic CR-030 plan",
        ), 0, self.err)
        self.assertEqual(self.human(
            "gate", "approve", "G3", "--by", "Pat", typed="APPROVE G3"
        ), 0, self.err)

        self.assertEqual(self.run_cli("project", "set", "octocat/42"), 0, self.err)
        gh = FakeGh()
        gh.labels.update({sdlc.ISSUE_LABEL, "type:doc", "type:feature", "priority:should"})
        for index, (name, kind) in enumerate(sdlc.PROJECT_FIELDS.items(), 1):
            field_name = "Tracker Type" if name == "Type" else name
            field = {
                "id": f"FIELD_{index}",
                "name": field_name,
                "__typename": (
                    "ProjectV2SingleSelectField" if kind == "SINGLE_SELECT" else "ProjectV2Field"
                ),
                "dataType": kind,
            }
            if kind == "SINGLE_SELECT":
                field["options"] = [
                    {"id": f"{name}_{option}", "name": option}
                    for option in sdlc.PROJECT_FIELD_OPTIONS[name]
                ]
            gh.project["fields"].append(field)

        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat",
            typed="AUTONOMY SET-PROFILE balanced",
        ), 0, self.err)
        grant_args = [
            "autonomy", "grant-sync", "--repository", "octocat/sample",
            "--project", "octocat/42", "--create-issues", "--by", "Pat",
        ]
        for field in (
            "issue:body", "project:Status", "project:Tracker Type", "project:Priority",
            "project:Milestone", "project:Estimate", "project:Requirement",
        ):
            grant_args.extend(("--field", field))
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(self.human(
                *grant_args, typed="AUTONOMY GRANT-SYNC AG-001"
            ), 0, self.err)
            self.assertEqual(self.run_cli(
                "issues", "sync", "--dry-run", "--grant", "AG-001"
            ), 2)
            self.assertIn("per-run review is required", self.err)
            self.assertEqual(self.run_cli("issues", "sync", "--dry-run"), 0, self.out + self.err)
        self.assertEqual(gh.mutations(), [])
        self.assertIn("Dry run:", self.out)
        self.assertEqual(self.human(
            "autonomy", "set-profile", "autonomous", "--by", "Pat",
            typed="AUTONOMY SET-PROFILE autonomous",
        ), 0, self.err)

        self.assertEqual(self.run_cli(
            "task", "batch", "plan", "--task", "T-002",
            "--scope", "T-002=docs/batch-guide.md",
        ), 0, self.err)
        batch = json.loads(self.out)
        batch_authorization = (
            "task", "batch", "authorize", batch["id"], "--by", "Pat",
        )
        self.assertEqual(self.human(
            *batch_authorization,
            typed=f"AUTHORIZE BATCH {batch['id']} {batch['plan_fingerprint']}",
        ), 0, self.err)
        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True, text=True)
        self.git_commit_all(self.root)
        self.assertEqual(self.run_cli("task", "batch", "run", batch["id"]), 0, self.err)
        batch_guide = self.root / "docs" / "batch-guide.md"
        batch_guide.write_text("# Synthetic batch guide\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "task", "update", "T-002", "--status", "review",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", "T-002", "--status", "done",
            "--evidence", "Synthetic batch documentation reviewed",
            "--docs-updated", "docs/batch-guide.md",
        ), 0, self.err)
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(self.run_cli("task", "batch", "run", batch["id"]), 0, self.err)
        batch_state = sdlc.load_batch_state(sdlc.Store(self.root).load_all())
        self.assertEqual(batch_state["batches"][0]["status"], "completed")
        self.assertEqual(gh.mutations(), [])
        self.git_commit_all(self.root)
        self.assertEqual(self.run_cli(
            "task", "update", "T-001", "--status", "in-progress"
        ), 0, self.err)
        guide = self.root / "docs" / "guide.md"
        guide.write_text("# Synthetic guide\n", encoding="utf-8")
        command = sdlc.select_verification_command(
            sdlc.Store(self.root).load_all(), "unit-tests"
        )
        completion = (
            "task", "update", "T-001", "--status", "done", "--autonomous",
            "--evidence", "synthetic unit test result", "--docs-updated", "docs/guide.md",
        )
        self.assertEqual(self.run_cli(*completion), 2)
        self.assertIn("has not run", self.err)
        self.assertEqual(sdlc.Store(self.root).load_all().tasks[0]["status"], "in-progress")
        self.assertEqual(self.human(
            "verify", "run", "unit-tests", "--task", "T-001",
            typed=f"RUN unit-tests {command['fingerprint']}",
        ), 0, self.err)
        self.assertEqual(self.run_cli(*completion), 0, self.err)

        gate_artifact = self.root / "docs" / "G4.md"
        gate_artifact.write_text("Synthetic release evidence\n", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "evidence", "G4"), 0, self.err)
        packet_path = self.out.split("Packet: ", 1)[1].splitlines()[0]
        self.assertTrue((self.root / packet_path).is_file())
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(self.run_cli(
                "issues", "sync", "--dry-run", "--checkpoint", "G4"
            ), 0, self.err)
        self.assertEqual(self.run_cli(
            "gate", "request", "G4", "--artifact", str(gate_artifact),
            "--artifact", packet_path, "--summary", "Synthetic T3 release review",
        ), 0, self.err)
        self.assertEqual(self.human(
            "gate", "approve", "G4", "--by", "Pat", typed="APPROVE G4"
        ), 0, self.err)
        self.assertEqual(self.run_cli("phase", "release"), 0, self.err)
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(self.run_cli(
                "issues", "sync", "--dry-run", "--checkpoint", "deployment"
            ), 0, self.err)
        deploy_plan = self.root / "docs" / "release" / "deploy.md"
        deploy_plan.parent.mkdir(parents=True, exist_ok=True)
        deploy_plan.write_text("Synthetic deployment plan\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(deploy_plan)
        ), 0, self.err)
        self.assertEqual(self.human(
            "deploy", "approve", "D-001", "--by", "Pat", typed="DEPLOY D-001 TO test"
        ), 0, self.err)

        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(self.run_cli("issues", "sync", "--dry-run"), 0, self.out + self.err)
        self.assertIn("Dry run:", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)
        self.assertNotIn("ERROR", self.out)


class HandoverPlanTest(TrackerCase):
    def setUp(self):
        super().setUp()
        workspace = Path(self.tmp.name).resolve()
        self.root = workspace / "product"
        self.root.mkdir()
        self.plan = workspace / "preview.json"
        self.destination = workspace / "delivery"
        self.assertEqual(self.run_cli("init", "--name", "Handover fixture"), 0, self.err)
        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True)

    def preview(self, *selection):
        return self.run_cli("handover", "plan", "--out", str(self.plan),
                            "--destination", str(self.destination), *selection)

    def test_req_066_plan_uses_committed_bytes_and_excludes_private_state(self):
        product = self.root / "product.txt"
        product.write_bytes(b"committed\n")
        revision = self.git_commit_all(self.root)
        product.write_bytes(b"working copy\n")
        (self.root / "untracked.txt").write_bytes(b"untracked")
        self.assertEqual(self.preview("--include", "*.txt"), 0, self.err)
        plan = json.loads(self.plan.read_bytes())
        files = {item["path"]: item for item in plan["files"]}
        self.assertEqual(plan["commit"], revision)
        self.assertEqual(files["product.txt"]["output_sha256"], hashlib.sha256(b"committed\n").hexdigest())
        self.assertNotIn("untracked.txt", files)
        self.assertEqual(files[".sdlc/project.json"]["decision"], "exclude")
        self.assertEqual(product.read_bytes(), b"working copy\n")
        self.assertFalse(self.destination.exists())

    def test_req_066_lfs_and_conflicting_selection_require_new_plan(self):
        (self.root / "asset.bin").write_bytes(
            b"version https://git-lfs.github.com/spec/v1\noid sha256:" + b"a" * 64 + b"\nsize 99\n"
        )
        (self.root / "product.txt").write_bytes(b"product\n")
        self.git_commit_all(self.root)
        self.assertEqual(self.preview("--include", "*", "--exclude", "*.txt"), 1, self.err)
        files = {item["path"]: item for item in json.loads(self.plan.read_bytes())["files"]}
        self.assertEqual(files["asset.bin"]["decision"], "review")
        self.assertIn("Git LFS", files["asset.bin"]["reason"])
        self.assertEqual(files["product.txt"]["decision"], "review")
        self.assertIn("conflicting", files["product.txt"]["reason"])
        self.assertFalse(self.destination.exists())

    def test_req_066_preview_refuses_in_repo_path_without_writing(self):
        (self.root / "product.txt").write_bytes(b"product\n")
        self.git_commit_all(self.root)
        self.plan = self.root / "preview.json"
        self.assertEqual(self.preview("--include", "*.txt"), 2, self.err)
        self.assertIn("outside the source repository", self.err)
        self.assertFalse(self.plan.exists())
        self.assertFalse(self.destination.exists())

    def test_req_066_export_requires_confirmation_and_preserves_source(self):
        product = self.root / "product.txt"
        product.write_bytes(b"committed\n")
        self.git_commit_all(self.root)
        product.write_bytes(b"local edits\n")
        self.assertEqual(self.preview("--include", "*.txt"), 0, self.err)
        args = ("handover", "export", "--plan", str(self.plan))
        token = "EXPORT " + json.loads(self.plan.read_bytes())["plan_sha256"]
        self.assertEqual(self.human(*args, typed="NO"), 2, self.err)
        self.assertFalse(self.destination.exists())
        self.assertEqual(self.human(*args, typed=token), 0, self.err)
        self.assertEqual(list(self.destination.iterdir()), [self.destination / product.name])
        self.assertEqual((self.destination / product.name).read_bytes(), b"committed\n")
        self.assertEqual(product.read_bytes(), b"local edits\n")

    def test_req_066_stale_plan_prevents_export(self):
        product = self.root / "product.txt"
        product.write_bytes(b"initial")
        self.git_commit_all(self.root)
        self.assertEqual(self.preview("--include", "*.txt"), 0, self.err)
        product.write_bytes(b"new revision")
        self.git_commit_all(self.root)
        self.assertEqual(self.run_cli("handover", "export", "--plan", str(self.plan)), 2, self.err)
        self.assertIn("stale or edited", self.err)
        self.assertFalse(self.destination.exists())

    def test_req_066_publish_never_replaces_existing_directory(self):
        from handover import publish_new

        stage = self.destination.with_name("staged")
        stage.mkdir()
        (stage / "product.txt").write_bytes(b"staged")
        self.destination.mkdir()
        with self.assertRaises(FileExistsError):
            publish_new(stage, self.destination)
        self.assertEqual(list(self.destination.iterdir()), [])
        self.assertTrue((stage / "product.txt").is_file())

    def test_req_067_blocks_known_ci_dependency_and_requires_uncertain_review(self):
        helper = self.root / "sdlc" / "tools" / "helper.py"
        helper.parent.mkdir(parents=True)
        helper.write_bytes(b"fixture\n")
        workflow = self.root / ".github" / "workflows" / "build.yml"
        workflow.parent.mkdir(parents=True)
        workflow.write_bytes(b"run: python sdlc/tools/helper.py\n")
        (self.root / "README.md").write_bytes(b"See sdlc/tools/helper.py for the original process.\n")
        self.git_commit_all(self.root)
        self.assertEqual(self.preview("--include", ".github/*", "--include", "README.md",
                                      "--exclude", "sdlc/*"), 1, self.err)
        findings = json.loads(self.plan.read_bytes())["dependencies"]
        self.assertEqual({item["severity"] for item in findings}, {"block", "review"})
        self.assertEqual(self.run_cli("handover", "export", "--plan", str(self.plan)), 2, self.err)
        self.assertFalse(self.destination.exists())

        self.plan = self.plan.with_name("reviewed.json")
        review_id = next(item["id"] for item in findings if item["severity"] == "review")
        self.assertEqual(self.preview("--include", "README.md", "--exclude", "sdlc/*",
                                      "--exclude", ".github/*", "--review-reference", review_id),
                         0, self.err)

    def test_req_067_verify_checks_delivered_copy_and_reports_unrun_product_tests(self):
        (self.root / "product.txt").write_bytes(b"product\n")
        self.git_commit_all(self.root)
        self.assertEqual(self.preview("--include", "*.txt"), 0, self.err)
        token = "EXPORT " + json.loads(self.plan.read_bytes())["plan_sha256"]
        self.assertEqual(self.human("handover", "export", "--plan", str(self.plan), typed=token), 0, self.err)
        report = self.plan.with_name("report.json")
        self.assertEqual(self.run_cli("handover", "verify", "--plan", str(self.plan),
                                      "--report", str(report)), 0, self.err)
        result = json.loads(report.read_bytes())
        self.assertEqual(result["inventory"]["status"], "passed")
        self.assertIn("not run", result["product_checks"])
        (self.destination / "product.txt").write_bytes(b"tampered\n")
        report = report.with_name("failed-report.json")
        self.assertEqual(self.run_cli("handover", "verify", "--plan", str(self.plan),
                                      "--report", str(report)), 1, self.err)
        self.assertIn("fingerprint does not match", json.loads(report.read_bytes())["inventory"]["error"])


class HandoverWalkthroughTest(TrackerCase):
    def test_req_065_066_067_installed_products_export_without_framework(self):
        from install import INSTALLATION_MANIFEST, install

        for adopt in (False, True):
            with self.subTest(adopt=adopt):
                root = self.root / ("adopted" if adopt else "greenfield")
                root.mkdir()
                (root / "app.py").write_bytes(b"print('fixture')\n")
                if adopt:
                    (root / "AGENTS.md").write_bytes(b"Product guidance.\n")
                self.assertEqual(self.run_cli_at(root, "init", "--name", "Fixture",
                                                *(["--adopt"] if adopt else [])), 0, self.err)
                self.assertFalse(install(root, adopt=adopt)["collisions"])
                subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
                subprocess.run(["git", "config", "core.autocrlf", "false"], cwd=root, check=True)
                revision = self.git_commit_all(root)
                self.assertTrue((root / INSTALLATION_MANIFEST).is_file())
                plan = root.with_suffix(".plan.json")
                delivery = root.with_suffix(".delivery")
                report = root.with_suffix(".report.json")
                self.assertEqual(self.run_cli_at(
                    root, "handover", "plan", "--out", str(plan), "--destination", str(delivery),
                    "--include", "app.py",
                ), 0, self.out + self.err)
                token = "EXPORT " + json.loads(plan.read_bytes())["plan_sha256"]
                self.assertEqual(self.human_at(
                    root, "handover", "export", "--plan", str(plan), typed=token,
                ), 0, self.out + self.err)
                self.assertEqual(self.run_cli_at(
                    root, "handover", "verify", "--plan", str(plan), "--report", str(report),
                ), 0, self.out + self.err)
                self.assertEqual(json.loads(report.read_bytes())["commit"], revision)
                self.assertEqual(
                    {path.name for path in delivery.iterdir()}, {"app.py", "AGENTS.md"} if adopt else {"app.py"},
                )
                if adopt:
                    self.assertEqual((delivery / "AGENTS.md").read_bytes().strip(), b"Product guidance.")
                self.assertEqual(subprocess.check_output(
                    ["git", "status", "--porcelain"], cwd=root,
                ), b"")
                self.assertEqual(subprocess.check_output(
                    ["git", "rev-parse", "HEAD"], cwd=root, text=True,
                ).strip(), revision)


class SdlcCliTest(TrackerCase):
    def test_req_071_apicm_summary_matches_in_status_and_g4_evidence(self):
        self.assertEqual(
            self.human("apicm", "enable", "--by", "Pat", typed="ENABLE APICM"),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Account workflow",
                "--acceptance", "Account changes are reviewed.",
            ),
            0,
            self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli(
                "task", "add", "--title", "Implement account workflow",
                "--type", "change", "--req", "REQ-001",
            ),
            0,
            self.err,
        )
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "in-progress"),
            0,
            self.err,
        )
        report = {
            "record_counts": {"current": 20, "invalid": 1},
            "pending_proposals": {
                "total": 3,
                "by_kind": {"invalidation": 1, "repair": 2},
            },
            "active_requirements_without_accepted_knowledge": [
                {"id": "REQ-001", "title": "Account creation"},
            ],
        }
        expected = (
            "APICM (informational): current=20, invalid=1; "
            "pending=3 (invalidation=1, repair=2); "
            "requirements without accepted knowledge=1."
        )
        with mock.patch(
            "apicm_index.freshness_report", return_value=report
        ) as freshness_report:
            self.assertEqual(
                self.run_cli(
                    "task", "update", "T-001", "--status", "review",
                    "--docs-not-needed", "No user-facing documentation change in this fixture.",
                ),
                0,
                self.err,
            )
            self.assertIn("T-001 -> review", self.out)
            self.assertIn(expected, self.out)
            self.assertEqual(self.run_cli("status"), 0, self.err)
            self.assertIn(expected, self.out)
            self.assertEqual(self.run_cli("gate", "evidence", "G4"), 0, self.err)
            packet_path = self.out.split("Packet: ", 1)[1].splitlines()[0]
            packet = (self.root / packet_path).read_text(encoding="utf-8")
            self.assertIn("## APICM (informational)", packet)
            self.assertIn(expected, packet)
            self.assertEqual(freshness_report.call_count, 3)

    def test_req_071_apicm_review_refresh_failure_does_not_block_transition(self):
        self.assertEqual(
            self.human("apicm", "enable", "--by", "Pat", typed="ENABLE APICM"),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Account workflow",
                "--acceptance", "Account changes are reviewed.",
            ),
            0,
            self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli(
                "task", "add", "--title", "Implement account workflow",
                "--type", "change", "--req", "REQ-001",
            ),
            0,
            self.err,
        )
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "in-progress"),
            0,
            self.err,
        )
        with mock.patch(
            "apicm_index.freshness_report",
            side_effect=ValueError("APICM local index operation failed: database is locked"),
        ) as freshness_report:
            self.assertEqual(
                self.run_cli(
                    "task", "update", "T-001", "--status", "review",
                    "--docs-not-needed", "No user-facing documentation change in this fixture.",
                ),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli("status"), 0, self.err)
            self.assertIn("APICM (informational): summary unavailable", self.out)
            self.assertEqual(self.run_cli("gate", "evidence", "G4"), 0, self.err)
            packet_path = self.out.split("Packet: ", 1)[1].splitlines()[0]
            packet = (self.root / packet_path).read_text(encoding="utf-8")
            self.assertIn("APICM (informational): summary unavailable", packet)
            self.assertEqual(
                self.run_cli(
                    "task", "update", "T-001", "--status", "done",
                    "--evidence", "Synthetic lifecycle test verification.",
                ),
                0,
                self.err,
            )
            gate_artifact = self.root / "docs" / "G4.md"
            gate_artifact.write_text("Synthetic release evidence.\n", encoding="utf-8")
            self.assertEqual(
                self.run_cli(
                    "gate", "request", "G4", "--artifact", str(gate_artifact),
                    "--summary", "Synthetic release readiness",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.human("gate", "approve", "G4", "--by", "Pat", typed="APPROVE G4"),
                0,
                self.err,
            )
            deployment_plan = self.root / "docs" / "release" / "deploy.md"
            deployment_plan.parent.mkdir(parents=True, exist_ok=True)
            deployment_plan.write_text("Synthetic deployment plan.\n", encoding="utf-8")
            self.assertEqual(
                self.run_cli(
                    "deploy", "request", "--env", "test", "--version", "1.0",
                    "--plan", str(deployment_plan),
                ),
                0,
                self.err,
            )
        self.assertIn("D-001 requested", self.out)
        self.assertEqual(freshness_report.call_count, 3)
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.find(store.tasks, "T-001", "task")["status"], "done")
        self.assertEqual(store.gate("G4")["status"], "approved")
        self.assertEqual(store.project["deployments"][0]["status"], "requested")

    def test_req_071_apicm_legacy_default_is_read_only(self):
        state = self.root / ".sdlc"
        before = {path.name: path.read_bytes() for path in state.iterdir() if path.is_file()}
        self.assertEqual(self.run_cli("apicm", "status"), 0, self.err)
        self.assertIn("APICM: disabled", self.out)
        self.assertEqual(before, {path.name: path.read_bytes() for path in state.iterdir()})
        self.assertFalse((state / "cache").exists())

    def test_req_071_apicm_configuration_preserves_lifecycle_state(self):
        state = self.root / ".sdlc"
        project_file = state / "project.json"
        original = json.loads(project_file.read_text(encoding="utf-8"))
        requirements = (state / "requirements.json").read_bytes()
        enable = ("apicm", "enable", "--by", "Pat", "--delegate", "Morgan")
        self.assertNotEqual(self.human(*enable, typed="NO"), 0)
        self.assertEqual(original, json.loads(project_file.read_text(encoding="utf-8")))
        self.assertEqual(self.human(*enable, typed="ENABLE APICM"), 0, self.err)
        self.assertEqual(self.run_cli("apicm", "status"), 0, self.err)
        self.assertIn("APICM: enabled", self.out)
        self.assertNotEqual(
            self.human("apicm", "disable", "--by", "Pat", "--reason", " ", typed="DISABLE APICM"), 0
        )
        self.assertEqual(
            self.human("apicm", "disable", "--by", "Pat", "--reason", "End pilot",
                       typed="DISABLE APICM"), 0, self.err
        )
        project = json.loads(project_file.read_text(encoding="utf-8"))
        self.assertEqual(project.pop("apicm"), {
            "enabled": False, "owner": "Pat", "delegates": ["Morgan"], "excluded_paths": [],
        })
        self.assertEqual(project, original)
        self.assertEqual((state / "requirements.json").read_bytes(), requirements)
        self.assertFalse((state / "cache").exists())

    def test_req_040_legacy_project_is_not_migrated_by_status_or_validate(self):
        project = self.root / ".sdlc" / "project.json"
        original = project.read_bytes()
        self.assertEqual(self.run_cli("status"), 0)
        self.assertIn("Mode    : greenfield", self.out)
        self.assertNotIn("UX design and prototype", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertEqual(project.read_bytes(), original)

    def test_req_046_brownfield_status_routes_initial_g1_and_preserves_pending_gate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertEqual(
                self.run_cli_at(root, "init", "--name", "Existing Product", "--adopt"),
                0,
                self.err,
            )
            project = root / ".sdlc" / "project.json"
            original = project.read_bytes()

            self.assertEqual(self.run_cli_at(root, "status"), 0, self.err)
            self.assertIn("Mode    : brownfield", self.out)
            self.assertIn("sdlc/workflows/adopt.md", self.out)
            self.assertEqual(project.read_bytes(), original)

            self.assertEqual(
                self.run_cli_at(
                    root, "req", "add", "--title", "Support the product",
                    "--acceptance", "The owner-confirmed product capability is supported",
                ),
                0,
                self.err,
            )
            artifact = root / "docs" / "requirements" / "srs.md"
            artifact.parent.mkdir(parents=True, exist_ok=True)
            artifact.write_text("# Initial SRS\n", encoding="utf-8")
            self.prepare_g1_requirements(root)
            subprocess.run(
                ["git", "init", "-q"], cwd=root, check=True, capture_output=True, text=True
            )
            self.git_commit_all(root)
            self.assertEqual(
                self.run_cli_at(
                    root, "gate", "request", "G1", "--artifact", str(artifact),
                    "--summary", "Initial adoption baseline",
                ),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli_at(root, "status"), 0, self.err)
            self.assertIn("Human approval needed for G1", self.out)
            self.assertNotIn("sdlc/workflows/adopt.md", self.out)

            self.assertEqual(
                self.human_at(
                    root, "gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1",
                ),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli_at(root, "status"), 0, self.err)
            self.assertIn("Run /sdlc-design to prepare G2", self.out)
            self.assertNotIn("sdlc/workflows/adopt.md", self.out)

    def test_req_048_brownfield_init_uses_configured_roots_across_commands(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "specs").mkdir()
            (root / "specs" / "initial.md").write_text("# Product requirements\n", encoding="utf-8")
            self.assertEqual(
                self.run_cli_at(
                    root, "init", "--name", "Existing Product", "--adopt",
                    "--docs-dir", "product-docs", "--requirements-dir", "specs",
                    "--requirements", "specs/initial.md",
                ),
                0,
                self.err,
            )
            store = sdlc.Store(root).load_all()
            self.assertEqual(store.project["mode"], "brownfield")
            self.assertEqual(store.project["paths"], {"docs": "product-docs", "requirements": "specs"})
            self.assertEqual(store.project["requirement_sources"], ["specs/initial.md"])
            self.assertFalse((root / "docs").exists())
            self.assertFalse((root / "requirements").exists())

            self.assertEqual(
                self.run_cli_at(root, "req", "add", "--title", "Support the product"),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli_at(root, "req", "report"), 0, self.err)
            self.assertTrue((root / "product-docs" / "requirements" / "requirements-history.md").is_file())
            self.assertEqual(
                self.run_cli_at(root, "trace", "--out", "docs/pm/traceability.md"),
                0,
                self.err,
            )
            self.assertTrue((root / "product-docs" / "pm" / "traceability.md").is_file())
            srs = root / "product-docs" / "requirements" / "srs.md"
            srs.write_text("# Approved draft\n", encoding="utf-8")
            self.assertEqual(self.run_cli_at(root, "validate"), 0, self.out)
            self.assertIn("product-docs/requirements/srs.md", self.out)
            self.assertEqual(self.run_cli_at(root, "cr", "add", "--title", "Change scope",
                                             "--requester", "Pat", "--reason", "Test custom CR path",
                                             "--req", "REQ-001"), 0, self.err)
            self.assertIn("product-docs/requirements/changes/CR-001.md", self.out)

            self.assertEqual(self.run_cli_at(root, "ux", "check"), 1)
            self.assertIn("product-docs", self.out)
            self.assertIn("design-tokens.json", self.out)

    def test_req_048_init_rejects_unsafe_configured_roots_before_writes(self):
        for unsafe_path in (str(Path("..") / "outside"), str(self.root / "outside")):
            with self.subTest(path=unsafe_path), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.assertEqual(
                    self.run_cli_at(
                        root, "init", "--name", "Unsafe", "--adopt", "--docs-dir", unsafe_path,
                    ),
                    2,
                )
                self.assertIn("relative", self.err)
                self.assertFalse((root / ".sdlc").exists())
                self.assertFalse((root / "docs").exists())

    def test_req_048_init_rejects_symlink_escape_before_writes(self):
        with tempfile.TemporaryDirectory() as temporary, tempfile.TemporaryDirectory() as outside:
            root = Path(temporary)
            if os.name == "nt":
                junction = subprocess.run(
                    ["cmd.exe", "/c", "mklink", "/J", str(root / "external"), outside],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if junction.returncode != 0:
                    self.skipTest(f"Directory junctions are unavailable: {junction.stderr.strip()}")
            else:
                try:
                    os.symlink(outside, root / "external", target_is_directory=True)
                except OSError as exc:
                    self.skipTest(f"Directory symlinks are unavailable: {exc}")
            self.assertEqual(
                self.run_cli_at(
                    root, "init", "--name", "Unsafe", "--adopt", "--docs-dir", "external/docs",
                ),
                2,
            )
            self.assertIn("inside the project", self.err)
            self.assertFalse((root / ".sdlc").exists())

    def test_req_046_brownfield_g1_records_clean_git_commit_in_baseline(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertEqual(
                self.run_cli_at(
                    root, "init", "--name", "Existing Product", "--adopt",
                    "--docs-dir", "product-docs", "--requirements-dir", "specs",
                ),
                0,
                self.err,
            )
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True, text=True)
            self.git_commit_all(root)
            self.assertEqual(
                self.run_cli_at(root, "req", "add", "--title", "Support the product",
                                "--acceptance", "The product remains usable"),
                0,
                self.err,
            )
            self.prepare_g1_requirements(root)
            srs = root / "product-docs" / "requirements" / "srs.md"
            srs.write_text("# Product SRS\n", encoding="utf-8")
            expected_commit = self.git_commit_all(root)

            self.assertEqual(
                self.run_cli_at(root, "gate", "request", "G1", "--artifact", str(srs), "--summary", "Baseline"),
                0,
                self.err,
            )
            requested = sdlc.Store(root).load_all().gate("G1")
            self.assertEqual(requested["existing_code_commit"], expected_commit)
            self.assertEqual(
                self.human_at(root, "gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"),
                0,
                self.err,
            )

            baseline = root / "product-docs" / "requirements" / "baselines" / "BL-001"
            manifest = json.loads((baseline / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["existing_code_commit"], expected_commit)
            self.assertEqual(self.run_cli_at(root, "baseline", "list"), 0, self.err)
            self.assertIn(expected_commit, self.out)
            self.assertEqual(self.run_cli_at(root, "baseline", "show", "BL-001"), 0, self.err)
            self.assertEqual(json.loads(self.out)["existing_code_commit"], expected_commit)
            self.assertEqual(self.run_cli_at(root, "baseline", "edition", "BL-001"), 0, self.err)
            edition = root / "product-docs" / "requirements" / "approved" / "SRS-BL-001.md"
            self.assertIn(expected_commit, edition.read_text(encoding="utf-8"))

    def test_req_046_brownfield_g1_refuses_dirty_and_non_git_roots(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertEqual(self.run_cli_at(root, "init", "--name", "Dirty Product", "--adopt"), 0)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True, text=True)
            self.git_commit_all(root)
            self.assertEqual(self.run_cli_at(root, "req", "add", "--title", "Support the product"), 0)
            (root / "docs" / "requirements" / "srs.md").write_text("# SRS\n", encoding="utf-8")
            self.git_commit_all(root)
            (root / "untracked.txt").write_text("uncommitted\n", encoding="utf-8")
            self.assertEqual(
                self.run_cli_at(
                    root, "gate", "request", "G1",
                    "--artifact", str(root / "docs" / "requirements" / "srs.md"), "--summary", "Baseline",
                ),
                2,
            )
            self.assertIn("clean Git worktree", self.err)
            self.assertEqual(sdlc.Store(root).load_all().gate("G1")["status"], "not-requested")

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertEqual(self.run_cli_at(root, "init", "--name", "Non-Git Product", "--adopt"), 0)
            self.assertEqual(self.run_cli_at(root, "req", "add", "--title", "Support the product"), 0)
            srs = root / "docs" / "requirements" / "srs.md"
            srs.write_text("# SRS\n", encoding="utf-8")
            self.assertEqual(
                self.run_cli_at(root, "gate", "request", "G1", "--artifact", str(srs), "--summary", "Baseline"),
                2,
            )
            self.assertIn("requires a Git repository", self.err)
            self.assertEqual(sdlc.Store(root).load_all().gate("G1")["status"], "not-requested")

    def test_req_046_047_048_brownfield_t3_adopt_to_release(self):
        repository = Path(__file__).resolve().parents[2]
        sample = repository / "sdlc" / "samples" / "brownfield" / "product"
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "stockroom"
            shutil.copytree(sample, root)
            existing_files = {
                path.relative_to(root).as_posix(): path.read_bytes()
                for directory in ("src", "tests")
                for path in (root / directory).rglob("*")
                if path.is_file()
            }
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True, text=True)
            self.git_commit_all(root)

            installed = subprocess.run(
                [
                    sys.executable,
                    str(repository / "sdlc" / "tools" / "install.py"),
                    str(root),
                    "--adopt",
                    "--name",
                    "Stockroom",
                ],
                cwd=repository,
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
            self.assertEqual(json.loads(
                (root / ".sdlc" / "project.json").read_text(encoding="utf-8")
            )["mode"], "brownfield")
            self.assertEqual(self.run_cli_at(root, "status"), 0, self.err)
            self.assertIn("sdlc/workflows/adopt.md", self.out)
            for relative, content in existing_files.items():
                self.assertEqual((root / relative).read_bytes(), content, relative)

            current_state = root / "docs" / "architecture" / "current-state.md"
            current_state.parent.mkdir(parents=True)
            current_state.write_text(
                "# Stockroom current state\n\n"
                "Python package and declared version: `pyproject.toml`.\n"
                "Inventory behavior: `src/stockroom/inventory.py`.\n"
                "Tests: `tests/test_inventory.py`.\n"
                "Open question: the owner has not confirmed deployment hosting.\n\n"
                "## Synthetic owner review\n\n"
                "Accepted for this isolated test fixture only; this is not a real project approval.\n",
                encoding="utf-8",
            )
            instructions = root / ".github" / "instructions" / "product.instructions.md"
            instructions.parent.mkdir(parents=True, exist_ok=True)
            instructions.write_text(
                "# Product instructions\n\n"
                "- Preserve Inventory validation and error behavior "
                "(current-state.md, Stockroom current state; "
                "`src/stockroom/inventory.py`).\n\n"
                "Synthetic owner review: accepted for this fixture only.\n",
                encoding="utf-8",
            )
            for evidence_path in (
                "pyproject.toml",
                "src/stockroom/inventory.py",
                "tests/test_inventory.py",
            ):
                self.assertTrue((root / evidence_path).is_file(), evidence_path)
            self.assertIn("Open question:", current_state.read_text(encoding="utf-8"))
            self.assertIn("current-state.md", instructions.read_text(encoding="utf-8"))
            confirmed_capabilities = root / "requirements" / "confirmed-capabilities.md"
            confirmed_capabilities.parent.mkdir(parents=True, exist_ok=True)
            confirmed_capabilities.write_text(
                "# Synthetic owner-confirmed capability\n\n"
                "Stockroom identifies items at or below a configured reorder threshold.\n"
                "This confirmation is test fixture data only.\n",
                encoding="utf-8",
            )
            srs = root / "docs" / "requirements" / "srs.md"
            srs.parent.mkdir(parents=True, exist_ok=True)
            srs.write_text(
                "# Stockroom requirements\n\n"
                "REQ-001: Identify stock at or below a configured reorder threshold.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "req",
                    "add",
                    "--title",
                    "Identify items at or below reorder threshold",
                    "--acceptance",
                    "Items at or below the configured threshold are identified.",
                    "--source",
                    "requirements/confirmed-capabilities.md",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                sdlc.Store(root).load_all().requirements[0]["source"],
                "requirements/confirmed-capabilities.md",
            )
            self.prepare_g1_requirements(root)
            existing_code_commit = self.git_commit_all(root)
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "gate",
                    "request",
                    "G1",
                    "--artifact",
                    "docs/architecture/current-state.md",
                    "--artifact",
                    ".github/instructions/product.instructions.md",
                    "--artifact",
                    "docs/requirements/srs.md",
                    "--summary",
                    "Synthetic Stockroom adoption baseline",
                ),
                0,
                self.err,
            )
            gate = sdlc.Store(root).load_all().gate("G1")
            self.assertEqual(gate["existing_code_commit"], existing_code_commit)
            self.assertEqual(
                self.human_at(
                    root, "gate", "approve", "G1", "--by", "Sample owner", typed="APPROVE G1",
                ),
                0,
                self.err,
            )
            baseline_manifest = json.loads(
                (root / "docs" / "requirements" / "baselines" / "BL-001" / "manifest.json")
                .read_text(encoding="utf-8")
            )
            self.assertEqual(baseline_manifest["existing_code_commit"], existing_code_commit)
            self.assertEqual(self.run_cli_at(root, "phase", "requirements"), 0, self.err)
            self.assertEqual(self.run_cli_at(root, "phase", "design"), 0, self.err)

            architecture = root / "docs" / "design" / "architecture.md"
            architecture.write_text(
                "# Stockroom architecture\n\n"
                "The Inventory class owns stock operations (`src/stockroom/inventory.py`).\n",
                encoding="utf-8",
            )
            self.assertEqual(
                self.run_cli_at(
                    root, "gate", "request", "G2", "--artifact", "docs/design/architecture.md",
                    "--summary", "Synthetic Stockroom design",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.human_at(
                    root, "gate", "approve", "G2", "--by", "Sample owner", typed="APPROVE G2",
                ),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli_at(root, "phase", "planning"), 0, self.err)
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "task",
                    "add",
                    "--type",
                    "feature",
                    "--title",
                    "Add reorder-threshold detection",
                    "--req",
                    "REQ-001",
                ),
                0,
                self.err,
            )
            plan = root / "docs" / "plan" / "delivery-plan.md"
            plan.write_text(
                "# Stockroom delivery plan\n\n"
                "Add threshold detection to Inventory and verify boundary behavior.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                self.run_cli_at(
                    root, "gate", "request", "G3", "--artifact", "docs/plan/delivery-plan.md",
                    "--summary", "Synthetic Stockroom plan",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.human_at(
                    root, "gate", "approve", "G3", "--by", "Sample owner", typed="APPROVE G3",
                ),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli_at(root, "phase", "implementation"), 0, self.err)
            self.assertEqual(
                self.run_cli_at(root, "task", "update", "T-001", "--status", "in-progress"),
                0,
                self.err,
            )

            inventory = root / "src" / "stockroom" / "inventory.py"
            inventory.write_text(
                inventory.read_text(encoding="utf-8")
                + "\n    def needs_reorder(self, sku: str, threshold: int) -> bool:\n"
                "        if threshold < 0:\n"
                "            raise InventoryError(\"threshold must be non-negative\")\n"
                "        return self.quantity(sku) <= threshold\n",
                encoding="utf-8",
            )
            product_tests = root / "tests" / "test_inventory.py"
            test_text = product_tests.read_text(encoding="utf-8")
            test_text = test_text.replace(
                "\n\nif __name__ == \"__main__\":",
                "\n\n    def test_reorder_threshold_boundaries(self):\n"
                "        inventory = Inventory()\n"
                "        inventory.add(\"SKU-1\", 3)\n"
                "        self.assertFalse(inventory.needs_reorder(\"SKU-1\", 2))\n"
                "        self.assertTrue(inventory.needs_reorder(\"SKU-1\", 3))\n"
                "        self.assertTrue(inventory.needs_reorder(\"SKU-2\", 0))\n"
                "        with self.assertRaises(InventoryError):\n"
                "            inventory.needs_reorder(\"SKU-1\", -1)\n"
                "\n\nif __name__ == \"__main__\":",
            )
            product_tests.write_text(test_text, encoding="utf-8")
            product_result = subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                cwd=root,
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(
                product_result.returncode,
                0,
                product_result.stdout + product_result.stderr,
            )
            self.assertIn("Ran 3 tests", product_result.stderr)
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "task",
                    "update",
                    "T-001",
                    "--status",
                    "done",
                    "--evidence",
                    "python -m unittest discover -s tests: passed",
                ),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli_at(root, "phase", "testing"), 0, self.err)
            test_report = root / "docs" / "test" / "test-report.md"
            test_report.write_text(
                "# Stockroom test report\n\n"
                "Synthetic run: `python -m unittest discover -s tests` passed.\n",
                encoding="utf-8",
            )
            self.assertEqual(self.run_cli_at(root, "phase", "review"), 0, self.err)
            review_report = root / "docs" / "review" / "review-report.md"
            review_report.write_text(
                "# Stockroom review\n\n"
                "Synthetic review found no release-blocking issues.\n",
                encoding="utf-8",
            )
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "gate",
                    "request",
                    "G4",
                    "--artifact",
                    "docs/test/test-report.md",
                    "--artifact",
                    "docs/review/review-report.md",
                    "--summary",
                    "Synthetic Stockroom release readiness",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.human_at(
                    root, "gate", "approve", "G4", "--by", "Sample owner", typed="APPROVE G4",
                ),
                0,
                self.err,
            )
            self.assertEqual(self.run_cli_at(root, "phase", "release"), 0, self.err)
            self.assertEqual(self.run_cli_at(root, "validate"), 0, self.out)
            self.assertEqual(sdlc.Store(root).load_all().project["phase"], "release")
            self.assertFalse(sdlc.Store(root).load_all().project["deployments"])

    def test_req_045_missing_product_instructions_warn_only_after_g3_or_started_work(self):
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("product.instructions.md", self.out)

        self.approve_planning_fixture()
        self.assertEqual(
            self.run_cli("task", "add", "--type", "doc", "--title", "Document delivery", "--req", "REQ-001"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn(".github/instructions/product.instructions.md is missing", self.out)
        self.assertNotIn("frontend.instructions.md", self.out)

    def test_req_045_missing_product_instructions_warn_after_g3_approval(self):
        self.approve_planning_fixture()
        self.assertEqual(
            self.run_cli("task", "add", "--type", "doc", "--title", "Document delivery", "--req", "REQ-001"),
            0, self.err,
        )
        self.approve("G2")
        self.approve("G3")

        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn(".github/instructions/product.instructions.md is missing", self.out)

    def test_req_045_stale_product_instructions_name_newest_approved_design_source(self):
        instructions = self.root / ".github" / "instructions" / "product.instructions.md"
        instructions.parent.mkdir(parents=True)
        instructions.write_text("Product rules\n", encoding="utf-8")
        adr = self.root / "docs" / "adr" / "ADR-001.md"
        adr.parent.mkdir(parents=True, exist_ok=True)
        adr.write_text("Status: Accepted\n\nDecision\n", encoding="utf-8")
        os.utime(instructions, (1_700_000_000, 1_700_000_000))
        os.utime(adr, (1_700_000_100, 1_700_000_100))

        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("product.instructions.md is older than", self.out)
        self.assertIn("docs/adr/ADR-001.md", self.out)

        architecture = self.root / "docs" / "design" / "architecture.md"
        architecture.parent.mkdir(parents=True, exist_ok=True)
        architecture.write_text("Approved architecture\n", encoding="utf-8")
        os.utime(architecture, (1_700_000_200, 1_700_000_200))
        os.utime(instructions, (1_700_000_150, 1_700_000_150))

        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("docs/design/architecture.md", self.out)
        self.assertNotIn("docs/adr/ADR-001.md", self.out)

    def test_req_045_frontend_instruction_checks_require_approved_ux(self):
        self.approve_planning_fixture()
        self.assertEqual(
            self.run_cli("task", "add", "--type", "doc", "--title", "Document delivery", "--req", "REQ-001"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("frontend.instructions.md", self.out)

        self.approve("G2")
        self.assertEqual(
            self.human("ux", "enable", "--surfaces", "web", "--by", "Pat", typed="ENABLE UX"),
            0, self.err,
        )
        self.assertEqual(self.run_cli(*self.ux_request_args()), 0, self.err)
        self.assertEqual(
            self.human("gate", "approve", "UX", "--by", "Pat", typed="APPROVE UX"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn(".github/instructions/frontend.instructions.md is missing", self.out)

        frontend = self.root / ".github" / "instructions" / "frontend.instructions.md"
        frontend.parent.mkdir(parents=True, exist_ok=True)
        frontend.write_text("Frontend rules\n", encoding="utf-8")
        ux_spec = self.root / "docs" / "ux" / "ux-spec.md"
        os.utime(frontend, (1_700_000_000, 1_700_000_000))
        os.utime(ux_spec, (1_700_000_100, 1_700_000_100))

        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("frontend.instructions.md is older than docs/ux/ux-spec.md", self.out)

    def test_req_040_validate_requires_matching_ux_gate_decision(self):
        self.approve_planning_fixture()
        self.approve("G2")
        self.assertEqual(self.human("ux", "enable", "--surfaces", "web", "--by", "Pat",
                                    typed="ENABLE UX"), 0)
        self.assertEqual(self.run_cli(*self.ux_request_args()), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        store.project["gates"]["UX"].update(status="approved", decided_by="Pat")
        store.save_all()
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("UX is approved but history.jsonl has no matching human decision", self.out)

    def test_req_041_aaa_threshold_depends_on_declared_text_size(self):
        self.ux_request_args()
        token_file = self.root / "docs" / "ux" / "design-tokens.json"
        tokens = json.loads(token_file.read_text(encoding="utf-8"))
        tokens["contrast_target"] = "AAA"
        tokens["colors"]["text"] = "#767676"
        token_file.write_text(json.dumps(tokens), encoding="utf-8")
        self.assertEqual(self.run_cli("ux", "check"), 1)
        self.assertIn("WCAG AAA normal text requires 7:1", self.out)
        tokens["contrast"][0]["text"] = "large"
        token_file.write_text(json.dumps(tokens), encoding="utf-8")
        self.assertEqual(self.run_cli("ux", "check"), 0, self.out)

    def ux_request_args(self, *, omit=None):
        files = ("ux-spec.md", "design-tokens.json", "prototype/index.html", "ux-validation.md")
        args = ["gate", "request", "UX", "--summary", "Review UX"]
        for name in files:
            path = self.root / "docs" / "ux" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            example = Path(__file__).resolve().parents[1] / "templates" / "ux" / name
            text = example.read_text(encoding="utf-8") if example.is_file() else "UX fixture evidence\n"
            path.write_text(text, encoding="utf-8")
            if name != omit:
                args.extend(("--artifact", str(path)))
        return args

    def test_req_041_ux_check_errors_block_request_but_warnings_do_not(self):
        self.approve_planning_fixture()
        self.approve("G2")
        self.assertEqual(self.human("ux", "enable", "--surfaces", "web", "--by", "Pat",
                                    typed="ENABLE UX"), 0)
        self.assertEqual(self.run_cli("ux", "check"), 1)
        request = self.ux_request_args()
        ux = self.root / "docs" / "ux"
        token_file = ux / "design-tokens.json"
        tokens = json.loads(token_file.read_text(encoding="utf-8"))
        token_file.write_text("{", encoding="utf-8")
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("Cannot read design-tokens.json", self.out)
        tokens["colors"]["text"] = "#777777"
        token_file.write_text(json.dumps(tokens), encoding="utf-8")
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("requires 4.5:1", self.out)
        tokens["colors"]["text"] = "#767676"
        token_file.write_text(json.dumps(tokens), encoding="utf-8")
        (ux / "prototype" / "index.html").write_text(
            '<section id="screen" style="margin: 0 auto; padding: 10%; color: currentColor; '
            'font-family: inherit; gap: 1rem">Example</section>',
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("ux", "check"), 0, self.out)
        self.assertIn("#screen: missing requirement/persona traceability", self.out)
        self.assertIn("hard-coded gap: 1rem", self.out)
        self.assertIn("0 error(s), 2 warning(s)", self.out)
        self.assertEqual(self.run_cli(*request), 0, self.err)

    def test_req_056_reference_add_and_list_write_offline_registry(self):
        reference_dir = self.root / "docs" / "ux" / "references" / "REF-001"
        reference_dir.mkdir(parents=True)
        asset = reference_dir / "screen.png"
        asset.write_bytes(b"fixture")
        args = (
            "ux", "reference", "add",
            "--id", "REF-001",
            "--type", "screenshot",
            "--source", "owner supplied",
            "--fidelity", "strict",
            "--path", "docs/ux/references/REF-001/screen.png",
            "--license", "owner permission",
            "--req", "REQ-056",
            "--screen", "reference-list",
        )

        self.assertEqual(self.run_cli(*args), 0, self.err)
        registry_path = self.root / "docs" / "ux" / "references.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        self.assertEqual(registry["version"], 1)
        self.assertEqual(len(registry["entries"]), 1)
        entry = registry["entries"][0]
        self.assertEqual(entry["id"], "REF-001")
        self.assertEqual(entry["type"], "screenshot")
        self.assertEqual(entry["source"], "owner supplied")
        self.assertEqual(entry["license"], "owner permission")
        self.assertEqual(entry["fidelity"], "strict")
        self.assertEqual(entry["requirements"], ["REQ-056"])
        self.assertEqual(entry["screens"], ["reference-list"])
        self.assertEqual(entry["path"], "docs/ux/references/REF-001/screen.png")
        self.assertTrue(entry["captured_at"])
        self.assertEqual(self.run_cli("ux", "reference", "list"), 0, self.err)
        self.assertIn("REF-001", self.out)
        self.assertIn("screenshot", self.out)

    def test_req_056_reference_add_preserves_entries_and_rejects_duplicate_ids(self):
        args = ["ux", "reference", "add"]
        for ref_id in ("REF-001", "REF-002"):
            directory = self.root / "docs" / "ux" / "references" / ref_id
            directory.mkdir(parents=True)
            (directory / "index.html").write_text("<main>fixture</main>", encoding="utf-8")
            add_args = [
                *args, "--id", ref_id, "--type", "html", "--source", "owner supplied",
                "--fidelity", "adapt", "--path",
                f"docs/ux/references/{ref_id}/index.html",
            ]
            self.assertEqual(self.run_cli(*add_args), 0, self.err)

        registry = json.loads(
            (self.root / "docs" / "ux" / "references.json").read_text(encoding="utf-8")
        )
        self.assertEqual([entry["id"] for entry in registry["entries"]], ["REF-001", "REF-002"])
        duplicate = [
            *args, "--id", "REF-001", "--type", "html", "--source", "another source",
            "--fidelity", "adapt", "--path", "docs/ux/references/REF-001/index.html",
        ]
        self.assertEqual(self.run_cli(*duplicate), 2)
        self.assertIn("already registered", self.err)
        after = json.loads(
            (self.root / "docs" / "ux" / "references.json").read_text(encoding="utf-8")
        )
        self.assertEqual(after, registry)

    def test_req_056_reference_add_rejects_missing_or_out_of_folder_assets(self):
        other_dir = self.root / "docs" / "ux" / "references" / "REF-001"
        other_dir.mkdir(parents=True)
        (other_dir / "index.html").write_text("<main>fixture</main>", encoding="utf-8")
        base = [
            "ux", "reference", "add", "--type", "html", "--source", "owner supplied",
            "--fidelity", "inspiration",
        ]
        missing = [
            *base, "--id", "REF-002", "--path", "docs/ux/references/REF-002/missing.html",
        ]
        self.assertEqual(self.run_cli(*missing), 2)
        self.assertIn("does not exist", self.err)

        outside = [
            *base, "--id", "REF-002", "--path", "docs/ux/references/REF-001/index.html",
        ]
        self.assertEqual(self.run_cli(*outside), 2)
        self.assertIn("inside", self.err)
        self.assertFalse((self.root / "docs" / "ux" / "references.json").exists())

    def test_req_056_reference_add_rejects_bad_ids_types_and_malformed_registry(self):
        directory = self.root / "docs" / "ux" / "references" / "REF-001"
        directory.mkdir(parents=True)
        (directory / "index.html").write_text("<main>fixture</main>", encoding="utf-8")
        base = [
            "ux", "reference", "add", "--type", "html", "--source", "owner supplied",
            "--fidelity", "adapt", "--path", "docs/ux/references/REF-001/index.html",
        ]
        self.assertEqual(self.run_cli(*base, "--id", "../escape"), 2)
        self.assertIn("reference id", self.err.casefold())
        with self.assertRaises(SystemExit) as raised:
            self.run_cli("ux", "reference", "add", "--id", "REF-001", "--type", "invalid",
                         "--source", "owner supplied", "--fidelity", "adapt",
                         "--path", "docs/ux/references/REF-001/index.html")
        self.assertEqual(raised.exception.code, 2)

        registry_path = self.root / "docs" / "ux" / "references.json"
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        registry_path.write_text("{", encoding="utf-8")
        self.assertEqual(self.run_cli(*base, "--id", "REF-001"), 2)
        self.assertIn("valid JSON", self.err)
        self.assertEqual(registry_path.read_text(encoding="utf-8"), "{")

    def test_req_056_registry_requires_integer_version_one_and_unique_ids(self):
        registry_path = self.root / "docs" / "ux" / "references.json"
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        for invalid_version in (2, True):
            with self.subTest(version=invalid_version):
                registry_path.write_text(
                    json.dumps({"version": invalid_version, "entries": []}), encoding="utf-8"
                )
                self.assertEqual(self.run_cli("ux", "reference", "list"), 2)
                self.assertIn("version 1", self.err)

        registry_path.write_text(json.dumps({"version": 1, "entries": None}), encoding="utf-8")
        self.assertEqual(self.run_cli("ux", "reference", "list"), 2)
        self.assertIn("entries list", self.err)

        for invalid_entries in ([{}], [{"id": ""}], [{"id": "../escape"}]):
            with self.subTest(entries=invalid_entries):
                registry_path.write_text(
                    json.dumps({"version": 1, "entries": invalid_entries}), encoding="utf-8"
                )
                self.assertEqual(self.run_cli("ux", "reference", "list"), 2)
                self.assertIn("valid reference ID", self.err)

        registry_path.write_text(json.dumps({
            "version": 1,
            "entries": [{"id": "REF-001"}, {"id": "ref-001"}],
        }), encoding="utf-8")
        self.assertEqual(self.run_cli("ux", "reference", "list"), 2)
        self.assertIn("duplicate IDs", self.err)

    def test_req_056_reference_add_uses_configured_docs_root(self):
        store = sdlc.Store(self.root).load_all()
        store.project["paths"] = {"docs": "product-docs", "requirements": "requirements"}
        store.save_all()
        reference_dir = self.root / "product-docs" / "ux" / "references" / "REF-001"
        reference_dir.mkdir(parents=True)
        (reference_dir / "screen.png").write_bytes(b"fixture")

        self.assertEqual(
            self.run_cli(
                "ux", "reference", "add",
                "--id", "REF-001",
                "--type", "screenshot",
                "--source", "owner supplied",
                "--fidelity", "inspiration",
                "--path", "docs/ux/references/REF-001/screen.png",
            ),
            0,
            self.err,
        )
        registry_path = self.root / "product-docs" / "ux" / "references.json"
        entry = json.loads(registry_path.read_text(encoding="utf-8"))["entries"][0]
        self.assertEqual(entry["path"], "product-docs/ux/references/REF-001/screen.png")
        self.assertEqual(self.run_cli("ux", "reference", "list"), 0, self.err)
        self.assertIn("REF-001", self.out)

    def test_req_056_reference_add_rejects_paths_outside_repository(self):
        with tempfile.TemporaryDirectory() as sibling:
            asset = Path(sibling) / "screen.png"
            asset.write_bytes(b"fixture")
            self.assertEqual(
                self.run_cli(
                    "ux", "reference", "add",
                    "--id", "REF-001",
                    "--type", "screenshot",
                    "--source", "owner supplied",
                    "--fidelity", "inspiration",
                    "--path", str(asset),
                ),
                2,
            )
        self.assertIn("repository-relative", self.err)

    def test_req_056_url_reference_source_rejects_credentials_and_query_strings(self):
        directory = self.root / "docs" / "ux" / "references" / "REF-001"
        directory.mkdir(parents=True)
        (directory / "index.html").write_text("<main>fixture</main>", encoding="utf-8")
        base = [
            "ux", "reference", "add", "--id", "REF-001", "--type", "url",
            "--fidelity", "inspiration", "--path", "docs/ux/references/REF-001/index.html",
        ]
        for source in (
            "https://user:password@example.invalid/reference",
            "https://example.invalid/reference?token=redacted",
            "https://example.invalid/reference#private-fragment",
        ):
            with self.subTest(source=source):
                self.assertEqual(self.run_cli(*base, "--source", source), 2)
                self.assertIn("without credentials", self.err)
        self.assertFalse((self.root / "docs" / "ux" / "references.json").exists())

    def test_req_056_ux_check_reports_strict_licence_and_remote_resource_errors(self):
        ux = self.root / "docs" / "ux"
        (ux / "prototype").mkdir(parents=True)
        reference_dir = ux / "references" / "REF-001"
        reference_dir.mkdir(parents=True)
        (reference_dir / "index.html").write_text("<main>fixture</main>", encoding="utf-8")
        tokens = Path(__file__).resolve().parents[1] / "templates" / "ux" / "design-tokens.json"
        (ux / "design-tokens.json").write_text(tokens.read_text(encoding="utf-8"), encoding="utf-8")
        (ux / "prototype" / "index.html").write_text(
            '<main data-req="REQ-001" data-persona="Owner">'
            '<img src="https://example.invalid/image.png"></main>',
            encoding="utf-8",
        )
        (ux / "references.json").write_text(json.dumps({
            "version": 1,
            "entries": [{
                "id": "REF-001",
                "type": "html",
                "source": "owner supplied",
                "license": "",
                "fidelity": "strict",
                "requirements": [],
                "screens": [],
                "captured_at": "2026-12-13",
                "path": "docs/ux/references/REF-001/index.html",
            }],
        }), encoding="utf-8")

        self.assertEqual(self.run_cli("ux", "check"), 1)
        self.assertIn("requires licence or permission", self.out)
        self.assertIn("loads network resource", self.out)

    def test_req_041_ux_check_validates_reference_metadata_paths_size_and_network(self):
        ux = self.root / "docs" / "ux"
        prototype = ux / "prototype"
        prototype.mkdir(parents=True)
        tokens = Path(__file__).resolve().parents[1] / "templates" / "ux" / "design-tokens.json"
        (ux / "design-tokens.json").write_text(tokens.read_text(encoding="utf-8"), encoding="utf-8")

        entries = []
        for ref_id, fidelity, license_value, asset_path in (
            ("REF-STRICT", "strict", "", "docs/ux/references/REF-STRICT/index.html"),
            ("REF-ADAPT", "adapt", "", "../outside.png"),
            ("REF-INSP", "inspiration", "", "docs/ux/references/REF-INSP/index.html"),
        ):
            reference_dir = ux / "references" / ref_id
            reference_dir.mkdir(parents=True)
            (reference_dir / "index.html").write_text("<main>fixture</main>", encoding="utf-8")
            entries.append({
                "id": ref_id,
                "type": "html",
                "source": "owner supplied",
                "license": license_value,
                "fidelity": fidelity,
                "requirements": [],
                "screens": [],
                "captured_at": "2026-12-13",
                "path": asset_path,
            })
        entries.append({
            "id": "REF-MISSING",
            "type": "screenshot",
            "source": "owner supplied",
            "license": "owner permission",
            "fidelity": "adapt",
            "requirements": [],
            "screens": [],
            "captured_at": "2026-12-13",
            "path": "docs/ux/references/REF-MISSING/missing.png",
        })
        large_reference = ux / "references" / "REF-INSP" / "large.bin"
        with large_reference.open("wb") as stream:
            stream.truncate(5_000_001)
        (prototype / "index.html").write_text(
            '<main data-req="REQ-001" data-persona="Owner">'
            '<img src="https://cdn.example.invalid/image.png">'
            '<a href="//cdn.example.invalid/page">link</a></main>'
            '<style>@import url("https://cdn.example.invalid/base.css");'
            '.x{background-image:url(https://cdn.example.invalid/image.png)}</style>',
            encoding="utf-8",
        )
        (prototype / "styles.css").write_text(
            '@import "https://cdn.example.invalid/theme.css";',
            encoding="utf-8",
        )
        (ux / "references.json").write_text(
            json.dumps({"version": 1, "entries": entries}), encoding="utf-8"
        )

        errors, warnings = check_ux(self.root)
        self.assertTrue(any("REF-STRICT requires licence" in error for error in errors), errors)
        self.assertTrue(any("REF-ADAPT requires licence" in error for error in errors), errors)
        self.assertTrue(any("REF-ADAPT asset path must be inside the project" in error
                            for error in errors), errors)
        self.assertTrue(any("REF-MISSING asset path does not exist" in error
                            for error in errors), errors)
        self.assertTrue(any("loads network resource" in error for error in errors), errors)
        self.assertTrue(any("exceeds 5 MB" in warning for warning in warnings), warnings)
        self.assertTrue(any("REF-INSP has no licence" in warning for warning in warnings), warnings)

    def test_req_041_ux_check_warns_for_missing_and_uncovered_screen_requirements(self):
        self.approve_planning_fixture()
        self.assertEqual(
            self.run_cli("task", "add", "--title", "Implement UI", "--req", "REQ-001", "--ui"),
            0,
            self.err,
        )
        ux = self.root / "docs" / "ux"
        prototype = ux / "prototype"
        prototype.mkdir(parents=True)
        tokens = Path(__file__).resolve().parents[1] / "templates" / "ux" / "design-tokens.json"
        (ux / "design-tokens.json").write_text(tokens.read_text(encoding="utf-8"), encoding="utf-8")
        (ux / "ux-brief.md").write_text(
            "## Journey scope\n\n"
            "| Journey and step | Screen | Approved REQ IDs | Persona | UX objective |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| Review | Home | REQ-002 | Owner | Review status |\n",
            encoding="utf-8",
        )
        (prototype / "index.html").write_text(
            '<main data-req="REQ-001" data-persona="Owner"></main>'
            '<section id="unlinked">No traceability</section>',
            encoding="utf-8",
        )

        self.assertEqual(self.run_cli("ux", "check"), 0, self.err)
        self.assertIn("REQ-002: approved UI requirement is not covered", self.out)
        self.assertIn("#unlinked: missing requirement/persona traceability", self.out)

    def test_req_056_ux_check_accepts_valid_offline_reference(self):
        ux = self.root / "docs" / "ux"
        prototype = ux / "prototype"
        prototype.mkdir(parents=True)
        reference_dir = ux / "references" / "REF-001"
        reference_dir.mkdir(parents=True)
        (reference_dir / "index.html").write_text("<main>local reference</main>", encoding="utf-8")
        tokens = Path(__file__).resolve().parents[1] / "templates" / "ux" / "design-tokens.json"
        (ux / "design-tokens.json").write_text(tokens.read_text(encoding="utf-8"), encoding="utf-8")
        (prototype / "index.html").write_text(
            '<main data-req="REQ-001" data-persona="Owner">Local prototype</main>',
            encoding="utf-8",
        )
        (ux / "references.json").write_text(json.dumps({
            "version": 1,
            "entries": [{
                "id": "REF-001",
                "type": "html",
                "source": "owner supplied",
                "license": "owner permission",
                "fidelity": "strict",
                "requirements": ["REQ-001"],
                "screens": ["home"],
                "captured_at": "2026-12-13",
                "path": "docs/ux/references/REF-001/index.html",
            }],
        }), encoding="utf-8")

        errors, warnings = check_ux(self.root)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_req_056_offline_reference_sample_walkthrough(self):
        sample_root = self.root / "offline-reference-sample"
        requirements = sample_root / "requirements"
        requirements.mkdir(parents=True)
        (requirements / "spec.md").write_text(
            "# Synthetic requirement fixture\n\nREQ-001: Show the product home screen.\n",
            encoding="utf-8",
        )
        self.assertEqual(
            self.run_cli_at(sample_root, "init", "--name", "Reference Sample"),
            0,
            self.err,
        )

        references = (
            ("HTML-001", "html", "owner supplied HTML template", "adapt", "index.html",
             b"<main>owner HTML template</main>"),
            ("URL-001", "url", "https://design.example.invalid/reference", "strict",
             "snapshot.html", b"<main><script>window.untrusted = true;</script></main>"),
            ("SHOT-001", "screenshot", "owner supplied screenshot", "inspiration",
             "screen.png", b"owner screenshot fixture"),
        )
        for ref_id, ref_type, source, fidelity, filename, content in references:
            asset = sample_root / "docs" / "ux" / "references" / ref_id / filename
            asset.parent.mkdir(parents=True)
            asset.write_bytes(content)
            self.assertEqual(
                self.run_cli_at(
                    sample_root,
                    "ux", "reference", "add",
                    "--id", ref_id,
                    "--type", ref_type,
                    "--source", source,
                    "--fidelity", fidelity,
                    "--license", "owner permission",
                    "--req", "REQ-001",
                    "--screen", "home",
                    "--path", f"docs/ux/references/{ref_id}/{filename}",
                ),
                0,
                self.err,
            )
        self.assertEqual(self.run_cli_at(sample_root, "ux", "reference", "list"), 0, self.err)
        for ref_id, *_ in references:
            self.assertIn(ref_id, self.out)

        ux = sample_root / "docs" / "ux"
        tokens = Path(__file__).resolve().parents[1] / "templates" / "ux" / "design-tokens.json"
        (ux / "design-tokens.json").write_text(tokens.read_text(encoding="utf-8"), encoding="utf-8")
        (ux / "ux-brief.md").write_text(
            "## Journey scope\n\n"
            "| Journey and step | Screen | Approved REQ IDs | Persona | UX objective |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| Open home | Home | REQ-001 | Owner | Review product status |\n",
            encoding="utf-8",
        )
        (ux / "prototype").mkdir()
        (ux / "prototype" / "index.html").write_text(
            '<main data-req="REQ-001" data-persona="Owner">Product home</main>',
            encoding="utf-8",
        )
        (ux / "ux-spec.md").write_text(
            "| Home | REQ-001 | Owner | Open home | Review status | "
            "HTML-001 (adapt), URL-001 (strict), SHOT-001 (inspiration) | "
            "Tokens mapped to approved design system |\n",
            encoding="utf-8",
        )
        (ux / "ux-validation.md").write_text(
            "## Reference fidelity\n\n"
            "| Screen | Reference IDs | Fidelity | Deviations from reference | Reason |\n"
            "| --- | --- | --- | --- | --- |\n"
            "| Home | HTML-001 | adapt | Adjusted spacing | Approved tokens |\n"
            "| Home | URL-001 | strict | No visual deviation | Owner-selected reference |\n"
            "| Home | SHOT-001 | inspiration | Changed layout | Fit approved workflow |\n",
            encoding="utf-8",
        )

        self.assertEqual(self.run_cli_at(sample_root, "ux", "check"), 0, self.err)
        self.assertIn("0 error(s), 0 warning(s)", self.out)
        registry = json.loads((ux / "references.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [(entry["id"], entry["type"], entry["fidelity"]) for entry in registry["entries"]],
            [(ref_id, ref_type, fidelity)
             for ref_id, ref_type, _, fidelity, _, _ in references],
        )
        validation = (ux / "ux-validation.md").read_text(encoding="utf-8")
        for ref_id, *_ in references:
            self.assertIn(ref_id, validation)

    def test_req_040_ux_blocks_new_g3_until_current_baseline_is_approved(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli("task", "add", "--type", "doc", "--title", "Guide"), 0)
        self.assertEqual(self.human("ux", "enable", "--surfaces", "web", "--by", "Pat",
                                    typed="ENABLE UX"), 0)
        request = self.ux_request_args()
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("G2", self.err)
        self.approve("G2")
        g3_request = ("gate", "request", "G3", "--artifact", "docs/G2.md", "--summary", "Plan")
        self.assertEqual(self.run_cli(*g3_request), 2)
        self.assertIn("UX must be approved", self.err)
        self.assertEqual(self.run_cli(*self.ux_request_args(omit="ux-validation.md")), 2)
        self.assertIn("docs/ux/ux-validation.md", self.err)
        css = self.root / "docs" / "ux" / "prototype" / "styles.css"
        css.write_text("body {}\n", encoding="utf-8")
        self.assertEqual(self.run_cli(*request), 0, self.err)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("gate", "approve", "UX", "--by", "Pat"), 2)
        self.assertIn("interactive terminal", self.err)
        css.write_text("main {}\n", encoding="utf-8")
        self.assertEqual(self.human("gate", "approve", "UX", "--by", "Pat", typed="APPROVE UX"), 2)
        self.assertIn("artifact changed", self.err)
        self.assertEqual(self.run_cli(*request), 0, self.err)
        self.assertEqual(self.human("gate", "approve", "UX", "--by", "Pat", typed="APPROVE UX"), 0)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertEqual(self.run_cli(*g3_request), 0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("gate", "check", "UX"), 1)
        self.assertIn("stale", self.out)
        self.assertEqual(self.run_cli(*g3_request), 2)

    def test_req_040_ui_task_start_only_needs_ux_approval_when_opted_in(self):
        self.approve_planning_fixture()
        for title, flags in (("UI", ("--ui",)), ("Legacy", ()), ("API", ("--no-ui",))):
            self.assertEqual(self.run_cli("task", "add", "--title", title, "--req", "REQ-001", *flags), 0)
        self.approve("G2")
        self.approve("G3")
        start = ("task", "update", "T-001", "--status", "in-progress")
        self.assertEqual(self.run_cli(*start), 0, self.err)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "todo"), 0)
        self.assertEqual(self.human("ux", "enable", "--surfaces", "web", "--by", "Pat",
                                    typed="ENABLE UX"), 0)
        self.assertIn("Unclassified UI scope: T-002", self.out)
        self.assertEqual(self.run_cli("gate", "check", "G3"), 0)
        self.assertEqual(self.run_cli("validate"), 0)
        self.assertIn("Unclassified UI scope: T-002", self.out)
        self.assertEqual(self.run_cli(*start), 2)
        self.assertIn("requires UX approval", self.err)
        self.assertEqual(self.run_cli("task", "update", "T-002", "--status", "in-progress"), 2)
        self.assertIn("explicit UI classification", self.err)
        self.assertEqual(self.run_cli("task", "update", "T-002", "--no-ui", "--status", "in-progress"), 0)
        self.assertEqual(self.run_cli("task", "update", "T-003", "--status", "in-progress"), 0)
        store = sdlc.Store(self.root).load_all()
        self.assertIs(store.tasks[1]["ui"], False)
        self.assertIs(store.history()[-2]["ui"], False)
        self.assertEqual(self.run_cli(*self.ux_request_args()), 0, self.err)
        self.assertEqual(self.human("gate", "approve", "UX", "--by", "Pat", typed="APPROVE UX"), 0)
        self.assertEqual(self.run_cli(*start), 0, self.err)

    def test_req_039_043_lite_sample_continuous_flow_uses_selected_direction(self):
        repository = Path(__file__).resolve().parents[2]
        source = repository / "sdlc" / "samples" / "requirements.md"
        shutil.copyfile(source, self.root / "requirements" / "sample-requirements.md")
        for req_id, title, acceptance in (
            ("REQ-SAMPLE-001", "Show sample tasks and status", "Each task and its status are visible."),
            ("REQ-SAMPLE-002", "Complete a sample task", "A task can be marked complete."),
        ):
            self.assertEqual(self.run_cli(
                "req", "add", "--id", req_id, "--title", title,
                "--source", "requirements/sample-requirements.md",
                "--acceptance", acceptance,
            ), 0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("phase", "requirements"), 0, self.err)
        self.assertEqual(self.human(
            "ux", "enable", "--surfaces", "web", "--level", "lite", "--by", "Sample owner",
            typed="ENABLE UX",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "feature", "--title", "Implement sample task list",
            "--req", "REQ-SAMPLE-001", "--req", "REQ-SAMPLE-002", "--ui",
        ), 0, self.err)
        ux_fixture = repository / "docs" / "test" / "fixtures" / "ux-lite" / "docs" / "ux"
        shutil.copytree(ux_fixture, self.root / "docs" / "ux")
        self.assertEqual(self.run_cli("gate", "request", "UX", "--artifact",
                                      "docs/ux/ux-spec.md", "--summary", "Review Lite sample UX"), 2)
        self.assertIn("G2", self.err)
        self.assertEqual(self.run_cli("phase", "design"), 0, self.err)
        self.approve("G2")
        self.assertEqual(self.run_cli("phase", "planning"), 0, self.err)
        plan = self.root / "docs" / "plan" / "sample-plan.md"
        plan.write_text("Lite sample UI linked to its approved requirements and prototype.\n",
                        encoding="utf-8")
        g3 = ("gate", "request", "G3", "--artifact", str(plan), "--summary", "Lite sample plan")
        self.assertEqual(self.run_cli(*g3), 2)
        self.assertIn("UX must be approved", self.err)
        ux_artifacts = [
            "docs/ux/ux-spec.md", "docs/ux/design-tokens.json",
            "docs/ux/prototype/index.html", "docs/ux/ux-validation.md",
            "docs/ux/ux-brief.md",
        ]
        ux_request = ["gate", "request", "UX", "--summary", "Lite sample direction B"]
        for artifact in ux_artifacts:
            ux_request.extend(("--artifact", artifact))
        self.assertEqual(self.run_cli(*ux_request), 0, self.err)
        self.assertEqual(self.human("gate", "approve", "UX", "--by", "Sample owner",
                                    typed="APPROVE UX"), 0, self.err)
        self.assertEqual(self.run_cli("gate", "check", "UX"), 0)
        self.assertEqual(self.run_cli(*g3), 0, self.err)
        self.assertEqual(self.human("gate", "approve", "G3", "--by", "Sample owner",
                                    typed="APPROVE G3"), 0, self.err)
        self.assertEqual(self.run_cli("phase", "implementation"), 0, self.err)
        start = ("task", "update", "T-001", "--status", "in-progress")
        self.assertEqual(self.run_cli(*start), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", "T-001", "--status", "done",
            "--evidence", "sample prototype checked against REQ-SAMPLE-001/002",
        ), 0, self.err)
        for phase in ("testing", "review"):
            self.assertEqual(self.run_cli("phase", phase), 0, self.err)
        g4 = self.root / "docs" / "test" / "sample-report.md"
        g4.parent.mkdir(parents=True, exist_ok=True)
        g4.write_text("Temporary integration-test evidence; decisions are not real approvals.\n",
                      encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", "G4", "--artifact", str(g4),
                                      "--summary", "Synthetic sample release readiness"), 0, self.err)
        self.assertEqual(self.human("gate", "approve", "G4", "--by", "Test fixture",
                                    typed="APPROVE G4"), 0, self.err)
        self.assertEqual(self.run_cli("phase", "release"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertEqual(sdlc.Store(self.root).load_all().project["phase"], "release")

    def test_req_040_ux_enable_requires_g1_surfaces_and_human_confirmation(self):
        enable = ("ux", "enable", "--surfaces", "web", "--by", "Pat")
        self.assertEqual(self.human(*enable, typed="ENABLE UX"), 2)
        self.assertIn("G1", self.err)
        self.approve_planning_fixture()
        for surfaces in (" ", "web,", "Web,web"):
            with self.subTest(surfaces=surfaces):
                self.assertEqual(self.human("ux", "enable", "--surfaces", surfaces,
                                            "--by", "Pat", typed="ENABLE UX"), 2)
                self.assertIn("surface", self.err)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*enable), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.run_cli("status"), 0)
        self.assertNotIn("UX design and prototype", self.out)

    def test_req_040_ux_configuration_round_trip_is_audited(self):
        self.approve_planning_fixture()
        self.assertEqual(self.human("ux", "enable", "--surfaces", "web, mobile",
                                    "--by", "Pat", typed="ENABLE UX"), 0, self.err)
        self.assertEqual(self.run_cli("status"), 0)
        self.assertIn("standard; surfaces: web, mobile", self.out)
        level = ("ux", "set-level", "--level", "lite", "--by", "Pat")
        self.assertEqual(self.human(*level, typed="WRONG"), 2)
        self.assertEqual(self.human(*level, typed="CHANGE UX LEVEL"), 0, self.err)
        self.assertEqual(self.run_cli("status"), 0)
        self.assertIn("lite; surfaces: web, mobile", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        disable = ("ux", "disable", "--by", "Pat")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*disable), 2)
        self.assertEqual(self.human(*disable, typed="DISABLE UX"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        self.assertNotIn("ux", store.project)
        self.assertNotIn("UX", store.project["gates"])
        self.assertEqual([(e["event"], e["by"]) for e in store.history()
                          if e["event"].startswith("ux-")],
                         [("ux-enable", "Pat"), ("ux-set-level", "Pat"), ("ux-disable", "Pat")])
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_040_validate_detects_ux_configuration_audit_mismatch(self):
        self.approve_planning_fixture()
        self.assertEqual(self.human("ux", "enable", "--surfaces", "web", "--by", "Pat",
                                    typed="ENABLE UX"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        store.project["ux"]["level"] = "lite"
        store.save_all()
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("UX gate configuration does not match history.jsonl", self.out)

    def test_req_069_docs_preflight_includes_completed_code_tasks(self):
        self.approve_planning_fixture()
        for kind in ("feature", "change", "bug", "doc"):
            self.assertEqual(self.run_cli("task", "add", "--title", kind, "--type", kind,
                                          "--req", "REQ-001"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        completed, active, cancelled, _ = store.tasks
        completed["status"] = "done"
        cancelled["status"] = "cancelled"
        store.save_all()
        project_path = self.root / ".sdlc" / "project.json"
        original = project_path.read_bytes()

        self.assertEqual(self.run_cli("docs", "status"), 0, self.err)
        self.assertIn("Product documentation: disabled", self.out)
        self.assertIn("Tasks missing documentation outcomes: T-001, T-002\n", self.out)
        enable = ("docs", "enable", "--by", "Pat")
        self.assertEqual(self.human(*enable, typed="ENABLE DOCS"), 2)
        self.assertIn("T-001, T-002", self.err)
        self.assertEqual(project_path.read_bytes(), original)

        completed["documentation_outcome"] = {"reason": "No user-visible change"}
        (self.root / "docs" / "guide.md").write_text("# Guide\n", encoding="utf-8")
        active["documentation_outcome"] = {"paths": ["docs/guide.md"]}
        store.save_all()
        self.assertEqual(self.human(*enable, typed="ENABLE DOCS"), 0, self.err)
        self.assertEqual(self.run_cli("docs", "status"), 0, self.err)
        self.assertIn("Product documentation: enabled", self.out)
        self.assertIn("Tasks missing documentation outcomes: none", self.out)

        disable = ("docs", "disable", "--by", "Pat", "--reason", "Pilot finished")
        self.assertEqual(self.human(*disable, typed="DISABLE DOCS"), 0, self.err)
        saved = sdlc.Store(self.root).load_all()
        self.assertEqual(saved.tasks, store.tasks)
        self.assertFalse(saved.project["documentation"]["enabled"])
        self.assertEqual(saved.project["documentation"]["reason"], "Pilot finished")
        decisions = [e for e in saved.history() if e["event"].startswith("docs-")]
        self.assertEqual([(e["event"], e["by"]) for e in decisions],
                         [("docs-enable", "Pat"), ("docs-disable", "Pat")])

    def test_req_069_docs_configuration_requires_named_interactive_confirmation(self):
        enable = ("docs", "enable", "--by", "Pat")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*enable), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.human(*enable, typed="WRONG"), 2)
        self.assertEqual(self.human("docs", "enable", "--by", " ", typed="ENABLE DOCS"), 2)
        self.assertIn("decision maker", self.err)
        self.assertNotIn("documentation", sdlc.Store(self.root).load_all().project)
        self.assertEqual(self.human(*enable, typed="ENABLE DOCS"), 0, self.err)
        self.assertEqual(self.human("docs", "disable", "--by", "Pat", "--reason", " ",
                                    typed="DISABLE DOCS"), 2)
        self.assertIn("non-empty reason", self.err)
        self.assertTrue(sdlc.Store(self.root).load_all().project["documentation"]["enabled"])

    def test_req_069_task_update_records_only_valid_documentation_outcomes(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli("task", "add", "--title", "Fix", "--type", "bug",
                                      "--req", "REQ-001"), 0, self.err)
        guide = self.root / "docs" / "guide.md"
        guide.write_text("# Guide\n", encoding="utf-8")
        (self.root / "README.md").write_text("# Project\n", encoding="utf-8")
        update = ("task", "update", "T-001")
        tasks = self.root / ".sdlc" / "tasks.json"
        unchanged = tasks.read_bytes()
        invalid = (
            ("--docs-updated", str(guide)),
            ("--docs-updated", "C:\\docs\\guide.md"),
            ("--docs-updated", "docs\\..\\README.md"),
            ("--docs-updated", "requirements/spec.md"),
            ("--docs-updated", "docs/missing.md"),
            ("--docs-updated", "docs"),
            ("--docs-not-needed", " "),
        )
        for flags in invalid:
            with self.subTest(flags=flags):
                self.assertEqual(self.run_cli(*update, *flags), 2)
                self.assertEqual(tasks.read_bytes(), unchanged)
        with self.assertRaises(SystemExit) as conflict:
            self.run_cli(*update, "--docs-updated", "docs/guide.md",
                         "--docs-not-needed", "Not applicable")
        self.assertEqual(conflict.exception.code, 2)
        self.assertEqual(tasks.read_bytes(), unchanged)

        self.assertEqual(self.run_cli(*update, "--docs-updated", "docs\\guide.md",
                                      "--docs-updated", "README.md"), 0, self.err)
        self.assertEqual(self.run_cli(*update, "--note", "Review later"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.tasks[0]["status"], "todo")
        self.assertEqual(store.tasks[0]["documentation_outcome"],
                         {"paths": ["docs/guide.md", "README.md"]})
        self.assertEqual(self.run_cli(*update, "--docs-not-needed", " Internal correction "),
                         0, self.err)
        store = sdlc.Store(self.root).load_all()
        outcome = {"reason": "Internal correction"}
        self.assertEqual(store.tasks[0]["documentation_outcome"], outcome)
        self.assertEqual(store.history()[-1]["documentation_outcome"], outcome)

    def test_req_069_enabled_project_blocks_transitions_validation_and_g4(self):
        self.approve_planning_fixture()
        self.approve("G2")
        self.assertEqual(self.run_cli("task", "add", "--title", "Existing", "--type", "feature",
                                      "--req", "REQ-001"), 0, self.err)
        self.approve("G3")
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "done",
                                      "--evidence", "Checked fixture"), 0, self.err)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--docs-not-needed", "Internal"),
                         0, self.err)
        self.assertEqual(self.human("docs", "enable", "--by", "Pat", typed="ENABLE DOCS"), 0, self.err)
        self.assertEqual(self.run_cli("task", "add", "--title", "New change", "--type", "change",
                                      "--req", "REQ-001"), 0, self.err)
        update = ("task", "update", "T-002")
        for status in ("review", "done"):
            self.assertEqual(self.run_cli(*update, "--status", status,
                                          "--evidence", "Checked fixture"), 2)
            self.assertIn("Missing documentation outcomes: T-002", self.err)
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("Missing documentation outcomes: T-002", self.out)
        g4 = ("gate", "request", "G4", "--artifact", "docs/G3.md", "--summary", "Fixture")
        self.assertEqual(self.run_cli(*g4), 2)
        self.assertIn("Missing documentation outcomes: T-002", self.err)
        self.assertEqual(self.run_cli(*update, "--status", "review",
                                      "--docs-not-needed", "No behavior change"), 0, self.err)
        self.assertEqual(self.run_cli(*update, "--status", "done",
                                      "--evidence", "Checked fixture"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertEqual(self.run_cli(*g4), 0, self.err)

    def test_req_069_reopening_cancelled_work_requires_an_outcome(self):
        self.approve_planning_fixture()
        self.approve("G2")
        self.assertEqual(self.run_cli("task", "add", "--title", "Parked", "--type", "bug",
                                      "--req", "REQ-001"), 0, self.err)
        self.approve("G3")
        update = ("task", "update", "T-001")
        self.assertEqual(self.run_cli(*update, "--status", "cancelled"), 0, self.err)
        self.assertEqual(self.human("docs", "enable", "--by", "Pat", typed="ENABLE DOCS"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertEqual(self.run_cli(*update, "--status", "review"), 2)
        self.assertIn("Missing documentation outcomes: T-001", self.err)
        self.assertEqual(self.run_cli(*update, "--status", "review", "--docs-not-needed",
                                      "Only test fixtures changed"), 0, self.err)

    def test_req_069_docs_paths_respect_custom_root_and_link_destinations(self):
        root = self.root / "custom"
        root.mkdir()
        self.assertEqual(self.run_cli_at(root, "init", "--name", "Demo", "--docs-dir", "manuals"),
                         0, self.err)
        store = sdlc.Store(root).load_all()
        guide = root / "manuals" / "guide.md"
        guide.write_text("# Guide\n", encoding="utf-8")
        self.assertEqual(sdlc.documentation_update_path(store, "docs/guide.md"), "manuals/guide.md")
        link = guide.with_name("linked")
        with tempfile.TemporaryDirectory() as external:
            target = Path(external) / "external.md"
            target.write_text("# Outside\n", encoding="utf-8")
            if os.name == "nt":
                junction = subprocess.run(
                    ["cmd.exe", "/c", "mklink", "/J", str(link), external],
                    capture_output=True, text=True, check=False,
                )
                if junction.returncode != 0:
                    self.skipTest(f"Directory junctions are unavailable: {junction.stderr.strip()}")
            else:
                try:
                    link.symlink_to(external, target_is_directory=True)
                except OSError as exc:
                    self.skipTest(f"Directory symlinks are unavailable: {exc}")
            with self.assertRaisesRegex(sdlc.SdlcError, "inside the project"):
                sdlc.documentation_update_path(store, "manuals/linked/external.md")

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

    def test_req_038_status_reports_github_project_target(self):
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn("GitHub Project: not configured", self.out)

        self.assertEqual(self.run_cli("project", "set", "octocat/42"), 0, self.err)
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn("GitHub Project: octocat/42", self.out)

    def test_req_038_validate_warns_for_unsynced_items_when_project_is_configured(self):
        self.approve_planning_fixture()
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation")
        self.run_cli(
            "task", "add", "--title", "Implement milestone tracking",
            "--req", "REQ-001", "--milestone", "M6",
        )

        self.assertEqual(self.run_cli("validate"), 0, self.err)
        self.assertNotIn("has no GitHub issue number", self.out)

        self.assertEqual(self.run_cli("project", "set", "octocat/42"), 0, self.err)
        with mock.patch.object(
            sdlc_cli.seams, "run_gh", side_effect=AssertionError("validate must stay offline")
        ):
            self.assertEqual(self.run_cli("validate"), 0, self.err)
        for record_id in ("M6", "REQ-001", "T-001"):
            self.assertIn(f"{record_id} has no GitHub issue number", self.out)

    def test_req_038_existing_mapping_enables_warnings_and_ignores_removed_requirements(self):
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Deliver the project", "--acceptance", "delivery is complete"),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Retired requirement", "--acceptance", "retired"),
            0, self.err,
        )
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation")
        self.run_cli(
            "task", "add", "--title", "Implement milestone tracking",
            "--req", "REQ-001", "--milestone", "M6",
        )

        requirements_path = self.root / ".sdlc" / "requirements.json"
        requirements = json.loads(requirements_path.read_text())
        requirements[1]["status"] = "removed"
        requirements_path.write_text(json.dumps(requirements), encoding="utf-8")
        tasks_path = self.root / ".sdlc" / "tasks.json"
        tasks = json.loads(tasks_path.read_text())
        tasks[0]["issue"] = 777
        tasks_path.write_text(json.dumps(tasks), encoding="utf-8")

        self.assertEqual(self.run_cli("validate"), 0, self.err)
        self.assertIn("M6 has no GitHub issue number", self.out)
        self.assertIn("REQ-001 has no GitHub issue number", self.out)
        self.assertNotIn("T-001 has no GitHub issue number", self.out)
        self.assertNotIn("REQ-002 has no GitHub issue number", self.out)

    def test_req_014_milestones_track_task_assignments_and_status_counts(self):
        self.approve_planning_fixture()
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
        self.approve_planning_fixture()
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
        self.approve_planning_fixture()
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Milestone")
        self.run_cli("task", "add", "--type", "chore", "--title", "Assigned task", "--milestone", "M6")
        path = self.root / ".sdlc" / "tasks.json"
        tasks = json.loads(path.read_text())
        tasks[0]["milestone"] = "M99"
        path.write_text(json.dumps(tasks))

        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("T-001 references unknown milestone M99", self.out)

    def test_req_014_existing_project_without_milestones_file_loads(self):
        self.approve_planning_fixture()
        path = self.root / ".sdlc" / "milestones.json"
        path.unlink()
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertEqual(self.run_cli("milestone", "list"), 0, self.err)
        self.assertIn("No milestones defined", self.out)
        self.assertEqual(self.run_cli("milestone", "add", "--id", "M6", "--title", "New milestone"), 0, self.err)
        self.assertTrue(path.exists())

    def test_approval_refused_without_interactive_human(self):
        self.run_cli("req", "add", "--title", "Login")
        self.prepare_g1_requirements(self.root)
        (self.root / "docs" / "srs.md").write_text("x", encoding="utf-8")
        self.run_cli("gate", "request", "G1", "--artifact", "docs/srs.md", "--summary", "s")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("gate", "approve", "G1", "--by", "bot"), 2)
        self.assertIn("human", self.err)
        self.assertEqual(self.human("gate", "approve", "G1", "--by", "Pat", typed="yes"), 2)
        self.assertEqual(self.run_cli("gate", "check", "G1"), 1)

    def test_req_023_gate_hashes_normalize_line_endings(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "Login succeeds")
        self.prepare_g1_requirements(self.root)
        artifact = self.root / "docs" / "srs.md"
        artifact.write_bytes(b"First\r\nSecond\rThird\n")
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(artifact), "--summary", "s"), 0)
        store = sdlc.Store(self.root).load_all()
        expected = hashlib.sha256(b"First\nSecond\nThird\n").hexdigest()
        self.assertEqual(store.gate("G1")["artifact_hashes"]["docs/srs.md"], expected)
        artifact.write_bytes(b"First\nSecond\nThird\n")
        self.assertEqual(self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_023_gate_refuses_stale_or_missing_artifact_before_prompt(self):
        self.run_cli("req", "add", "--title", "Login")
        self.prepare_g1_requirements(self.root)
        artifact = self.root / "docs" / "srs.md"
        artifact.write_text("original", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(artifact), "--summary", "s"), 0)
        artifact.write_text("changed", encoding="utf-8")
        with mock.patch("sdlc_cli.seams.confirm_human") as prompt:
            self.assertEqual(self.run_cli("gate", "approve", "G1", "--by", "Pat"), 2)
            self.assertIn("artifact changed: docs/srs.md", self.err)
            artifact.unlink()
            self.assertEqual(self.run_cli("gate", "approve", "G1", "--by", "Pat"), 2)
            self.assertIn("Request G1 again", self.err)
            prompt.assert_not_called()
        self.assertEqual(sdlc.Store(self.root).load_all().gate("G1")["status"], "pending")

    def test_req_023_gate_rechecks_artifacts_after_confirmation(self):
        self.run_cli("req", "add", "--title", "Login")
        self.prepare_g1_requirements(self.root)
        artifact = self.root / "docs" / "srs.md"
        artifact.write_text("original", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(artifact), "--summary", "s"), 0)

        def edit_during_confirmation(_prompt):
            artifact.write_text("changed", encoding="utf-8")
            return "APPROVE G1"

        with mock.patch.object(sys.stdin, "isatty", return_value=True), mock.patch(
            "builtins.input", side_effect=edit_during_confirmation
        ):
            self.assertEqual(self.run_cli("gate", "approve", "G1", "--by", "Pat"), 2)
        self.assertIn("artifact changed: docs/srs.md", self.err)
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.gate("G1")["status"], "pending")
        self.assertNotIn("gate-approve", [event["event"] for event in store.history()])

    def test_req_023_req_028_g1_snapshot_preserves_reviewed_bytes_and_approval(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "Valid credentials open dashboard")
        self.prepare_g1_requirements(self.root)
        artifact = self.root / "docs" / "srs.md"
        reviewed = b"Reviewed SRS\r\n"
        artifact.write_bytes(reviewed)
        register = (self.root / ".sdlc" / "requirements.json").read_bytes()
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(artifact), "--summary", "s"), 0)
        self.assertEqual(self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"), 0, self.err)

        baseline = self.root / "docs" / "requirements" / "baselines" / "BL-001"
        self.assertEqual(artifact.read_bytes(), reviewed)
        self.assertEqual((baseline / "files" / "docs" / "srs.md").read_bytes(), reviewed)
        self.assertEqual((baseline / "files" / ".sdlc" / "requirements.json").read_bytes(), register)
        self.assertEqual(sdlc.Store(self.root).load_all().requirements[0]["status"], "baselined")
        self.assertEqual(self.run_cli("baseline", "list"), 0, self.err)
        self.assertIn("BL-001 approved by Pat", self.out)
        self.assertEqual(self.run_cli("baseline", "show", "BL-001"), 0, self.err)
        manifest = json.loads(self.out)
        gate = sdlc.Store(self.root).load_all().gate("G1")
        self.assertEqual((manifest["approved_by"], manifest["approved_at"]), ("Pat", gate["decided_at"]))

        copy = baseline / "files" / "docs" / "srs.md"
        copy.write_bytes(b"Reviewed SRS\n")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("BL-001 snapshot file changed: docs/srs.md", self.out)
        copy.unlink()
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("BL-001/files/docs/srs.md", self.out)

    def test_req_031_approved_edition_uses_verified_snapshot_and_reports_drift(self):
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Login", "--area", "Authentication",
                "--acceptance", "Valid credentials open the dashboard",
            ), 0, self.err,
        )
        self.assertEqual(self.run_cli("req", "add", "--title", "Legacy login"), 0, self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-002", "--status", "removed"), 0, self.err)
        self.prepare_g1_requirements(self.root)

        srs_path = self.root / "docs" / "requirements" / "srs.md"
        srs_path.parent.mkdir(parents=True, exist_ok=True)
        reviewed_srs = b"# Requirements\r\n\r\n## Authentication\r\n\r\nUse secure login.\r\n"
        srs_path.write_bytes(reviewed_srs)
        evidence = self.root / "docs" / "G1.md"
        evidence.write_text("Reviewed requirements\n", encoding="utf-8")
        self.assertEqual(
            self.run_cli(
                "gate", "request", "G1", "--artifact", str(evidence), "--artifact", str(srs_path),
                "--summary", "Approve requirements",
            ), 0, self.err,
        )
        self.assertEqual(
            self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"),
            0, self.err,
        )
        snapshot_attributes = (
            self.root / "docs" / "requirements" / "baselines" / "BL-001" / ".gitattributes"
        )
        self.assertIn("cr-at-eol", snapshot_attributes.read_text(encoding="utf-8"))
        historical_document = self.root / "docs" / "requirements" / "changes" / "CR-001.md"
        historical_document.parent.mkdir(parents=True, exist_ok=True)
        historical_document.write_text("# Historical requirements update\n", encoding="utf-8")
        self.assertEqual(
            self.import_historical_cr("CR-001", ("REQ-001",), decided_on="2026-12-04"),
            0, self.err,
        )
        cr_id = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--title", "Secure login", "--cr", cr_id),
            0, self.err,
        )
        self.prepare_g1_requirements(self.root)
        evidence.write_text("Updated requirements review\n", encoding="utf-8")
        self.assertEqual(
            self.run_cli(
                "gate", "request", "G1", "--artifact", str(evidence), "--artifact", str(srs_path),
                "--summary", "Approve revised requirements",
            ), 0, self.err,
        )
        self.assertEqual(
            self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"),
            0, self.err,
        )

        baseline = self.root / "docs" / "requirements" / "baselines" / "BL-002"
        snapshot_srs = baseline / "files" / "docs" / "requirements" / "srs.md"
        snapshot_register = baseline / "files" / ".sdlc" / "requirements.json"
        snapshot_srs_bytes = snapshot_srs.read_bytes()
        snapshot_register_bytes = snapshot_register.read_bytes()
        working_srs_bytes = srs_path.read_bytes()

        self.assertEqual(self.run_cli("baseline", "edition", "BL-002"), 0, self.err)
        edition = self.root / "docs" / "requirements" / "approved" / "SRS-BL-002.md"
        generated = edition.read_bytes()
        self.assertIn(reviewed_srs, generated)
        text = generated.decode("utf-8")
        self.assertIn("| Baseline ID | BL-002 |", text)
        self.assertIn("| Approved by | Pat |", text)
        self.assertIn("Manifest SHA-256", text)
        self.assertIn("CR-001 (historical)", text)
        self.assertIn("not included in a tracker-approved baseline", text)
        self.assertIn("BL-001", text)
        self.assertIn("CR-002", text)
        self.assertIn("#### Authentication", text)
        self.assertIn("#### General", text)
        self.assertIn("REQ-001", text)
        self.assertIn("### Removed or superseded requirements", text)
        self.assertIn("REQ-002", text)
        self.assertEqual(srs_path.read_bytes(), working_srs_bytes)
        self.assertEqual(snapshot_srs.read_bytes(), snapshot_srs_bytes)
        self.assertEqual(snapshot_register.read_bytes(), snapshot_register_bytes)

        self.assertEqual(self.run_cli("baseline", "edition", "BL-002"), 0, self.err)
        self.assertEqual(edition.read_bytes(), generated)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        edition.write_text("tampered\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("differs from regenerated output", self.out)
        self.assertEqual(self.run_cli("baseline", "edition", "BL-002"), 0, self.err)
        self.assertEqual(edition.read_bytes(), generated)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_030_requirements_history_report_is_complete_deterministic_and_read_only(self):
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Login", "--area", "Identity",
                "--acceptance", "Valid credentials open the dashboard",
            ), 0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Legacy export",
                "--acceptance", "Exported data is complete",
            ), 0, self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli("task", "add", "--type", "doc", "--title", "Document delivery", "--req", "REQ-001"),
            0, self.err,
        )
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "Documentation verified"),
            0, self.err,
        )
        self.approve("G4")
        plan = self.root / "docs" / "release" / "deploy.md"
        plan.write_text("deployment plan\n", encoding="utf-8")
        self.assertEqual(
            self.run_cli("deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(plan)),
            0, self.err,
        )

        historical_document = self.root / "docs" / "requirements" / "changes" / "CR-001.md"
        historical_document.parent.mkdir(parents=True, exist_ok=True)
        historical_document.write_text("# Historical login change\n", encoding="utf-8")
        self.assertEqual(
            self.import_historical_cr("CR-001", ("REQ-001",), decided_on="2026-12-04"),
            0, self.err,
        )
        cr_id = self.approve_change("REQ-001", "REQ-002", "REQ-003")
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--title", "Secure login", "--cr", cr_id),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "update", "REQ-002", "--status", "removed", "--cr", cr_id),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "add", "--id", "REQ-003", "--title", "Export data", "--area", "Data",
                "--acceptance", "Export completes", "--cr", cr_id,
            ), 0, self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli("deploy", "request", "--env", "test", "--version", "1.1", "--plan", str(plan)),
            0, self.err,
        )

        state_dir = self.root / ".sdlc"
        state_before = {
            path.relative_to(state_dir): path.read_bytes()
            for path in state_dir.rglob("*") if path.is_file()
        }
        self.assertEqual(self.run_cli("req", "report"), 0, self.err)
        report_path = self.root / "docs" / "requirements" / "requirements-history.md"
        report = report_path.read_bytes()
        text = report.decode("utf-8")
        self.assertIn("requirements/spec.md", text)
        self.assertIn("BL-001 - Initial approved requirement set", text)
        self.assertIn("#### Initial approved requirement set", text)
        self.assertIn("BL-002 - Approved requirement changes", text)
        self.assertIn(f"#### {cr_id}: Revise scope", text)
        self.assertIn("Requested by: Pat", text)
        self.assertIn("Requirements added: `REQ-003` Export data", text)
        self.assertIn("Requirements changed: `REQ-001` Secure login", text)
        self.assertIn("Requirements removed: `REQ-002` Legacy export", text)
        self.assertIn("CR-001: Historical login change", text)
        self.assertIn("Approved outside the tracker", text)
        self.assertIn("D-001", text)
        self.assertIn("D-002", text)
        self.assertIn("#### Identity", text)
        self.assertIn("#### General", text)
        self.assertIn("| REQ-001 | baselined |", text)
        self.assertIn("| REQ-002 | removed |", text)

        self.assertEqual(self.run_cli("req", "report", "--out", "reports/history.md"), 0, self.err)
        self.assertEqual((self.root / "reports" / "history.md").read_bytes(), report)
        self.assertEqual(self.run_cli("req", "report"), 0, self.err)
        self.assertEqual(report_path.read_bytes(), report)
        state_after = {
            path.relative_to(state_dir): path.read_bytes()
            for path in state_dir.rglob("*") if path.is_file()
        }
        self.assertEqual(state_after, state_before)

    def test_req_030_requirements_history_report_handles_project_without_baselines(self):
        self.assertEqual(self.run_cli("req", "report"), 0, self.err)
        report = (self.root / "docs" / "requirements" / "requirements-history.md").read_text(encoding="utf-8")
        self.assertIn("No approved requirement baseline is recorded", report)
        self.assertIn("requirements/spec.md", report)
        self.assertIn("## Current requirement set\n\n_None._", report)
        self.assertEqual(self.run_cli("req", "report", "--out", str(Path("..") / "outside.md")), 2)
        self.assertIn("project-relative path without parent traversal", self.err)
        state_dir = self.root / ".sdlc"
        state_before = {
            path.relative_to(state_dir): path.read_bytes()
            for path in state_dir.rglob("*") if path.is_file()
        }
        self.assertEqual(self.run_cli("req", "report", "--out", ".sdlc/requirements.json"), 2)
        self.assertIn("must not target SDLC tracker state", self.err)
        state_after = {
            path.relative_to(state_dir): path.read_bytes()
            for path in state_dir.rglob("*") if path.is_file()
        }
        self.assertEqual(state_after, state_before)

    def test_req_060_discussion_round_capture_and_diff_show_requirement_and_decision_changes(self):
        for req_id, title in (
            ("REQ-001", "Remove this item"),
            ("REQ-002", "Revise this item"),
            ("REQ-003", "Defer this item"),
        ):
            self.assertEqual(
                self.run_cli("req", "add", "--id", req_id, "--title", title),
                0,
                self.err,
            )
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add", "--text", "Which export format?",
                "--req", "REQ-002", "--source", "Workshop", "--owner", "Pat", "--blocking",
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "decision", "add", "--outcome", "Use CSV",
                "--rationale", "Initial direction", "--by", "Pat", "--question", "Q-001",
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("req", "round", "capture", "--label", "Workshop 1", "--summary", "Initial scope"),
            0,
            self.err,
        )
        self.assertIn("RD-001", self.out)

        self.assertEqual(
            self.run_cli(
                "req", "update", "REQ-002", "--title", "Revise export behavior",
                "--rationale", "Stakeholder clarified the expected output",
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--status", "removed"),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "maturity", "REQ-003", "--value", "proposed",
                "--defer-reason", "Not needed for the first release", "--target-release", "v2",
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("req", "add", "--id", "REQ-004", "--title", "New export audit"),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "answer", "Q-001",
                "--answer", "CSV", "--by", "Pat",
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "decision", "update", "D-001", "--by", "Pat",
                "--outcome", "Use CSV with UTF-8", "--rationale", "Confirmed in workshop",
            ),
            0,
            self.err,
        )
        self.assertEqual(self.run_cli("req", "round", "capture", "--label", "Workshop 2"), 0, self.err)
        self.assertEqual(self.run_cli("req", "round", "diff", "RD-001", "RD-002"), 0, self.err)
        diff = self.out
        self.assertIn("## Requirements added", diff)
        self.assertIn("**REQ-004**", diff)
        self.assertIn("## Requirements changed", diff)
        self.assertIn("### REQ-002", diff)
        self.assertIn("## Requirements deferred", diff)
        self.assertIn("**REQ-003**", diff)
        self.assertIn("Not needed for the first release", diff)
        self.assertIn("## Requirements removed", diff)
        self.assertIn("**REQ-001**", diff)
        self.assertIn("## Questions", diff)
        self.assertIn("**Q-001** changed", diff)
        self.assertIn("## Decisions", diff)
        self.assertIn("**D-001** changed", diff)
        self.assertIn("Confirmed in workshop", diff)
        self.assertEqual(self.run_cli("req", "round", "diff", "RD-001", "RD-002"), 0, self.err)
        self.assertEqual(self.out, diff)
        self.assertEqual(sdlc.discussion_round_issues(sdlc.Store(self.root).load_all()), [])

    def test_req_060_discussion_round_labels_are_unique_and_artifacts_are_verified(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Track export"), 0, self.err)
        self.assertEqual(self.run_cli("req", "round", "capture", "--label", "Planning"), 0, self.err)
        round_dir = self.root / "docs" / "requirements" / "discussions" / "RD-001"
        manifest_path = round_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        register_source = self.root / "docs" / "requirements" / "discussions" / "RD-001" / "files" / ".sdlc" / "requirements.json"
        self.assertEqual(
            hashlib.sha256(register_source.read_bytes()).hexdigest(),
            manifest["artifacts"][".sdlc/requirements.json"]["sha256"],
        )
        self.assertEqual(self.run_cli("req", "round", "capture", "--label", "planning"), 2)
        self.assertIn("already in use", self.err)
        self.assertFalse((round_dir.parent / "RD-002").exists())

        register_source.write_text("tampered\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("RD-001 artifact changed: .sdlc/requirements.json", self.out)
        self.assertEqual(self.run_cli("req", "round", "diff", "RD-001", "RD-001"), 2)
        self.assertIn("artifact changed", self.err)

        manifest["artifacts"]["../outside.json"] = manifest["artifacts"].pop(
            ".sdlc/requirements.json"
        )
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("unsafe artifact path", self.out)

    def test_req_063_clarification_requires_human_review_and_preserves_approved_baseline(self):
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Account export format", "--acceptance", "CSV export is available"),
            0,
            self.err,
        )
        self.approve("G1")
        cr_id = self.approve_change("REQ-001")
        register_path = self.root / ".sdlc" / "requirements.json"
        register_before = register_path.read_bytes()
        baseline_dir = self.root / "docs" / "requirements" / "baselines" / "BL-001"
        baseline_before = {
            path.relative_to(baseline_dir): path.read_bytes()
            for path in baseline_dir.rglob("*") if path.is_file()
        }
        srs_path = self.root / "docs" / "requirements" / "srs.md"
        srs_before = srs_path.read_bytes() if srs_path.is_file() else None
        project_before = json.loads((self.root / ".sdlc" / "project.json").read_text(encoding="utf-8"))
        args = (
            "clarification", "add", "--cr", cr_id, "--req", "REQ-001",
            "--baseline", "BL-001", "--original-context", "Export in the requested format.",
            "--clarification", "Export a comma-separated UTF-8 file.",
            "--rationale", "This explains the existing CSV behavior without changing scope or acceptance.",
            "--by", "Pat",
        )
        self.assertEqual(
            self.human(*args, typed="NOT THE CONFIRMATION"),
            2,
            self.err,
        )
        self.assertFalse((self.root / ".sdlc" / "clarifications.json").exists())
        self.assertFalse(
            (self.root / "docs" / "requirements" / "clarifications").exists()
        )
        self.assertEqual(sdlc.Store(self.root).load_all().change_requests[0]["status"], "approved")

        self.assertEqual(
            self.human(
                *args,
                typed="CONFIRM NO BEHAVIOR CHANGE CR-001 REQ-001 BL-001",
            ),
            0,
            self.err,
        )
        state = sdlc.Store(self.root).load_all()
        self.assertEqual(state.clarifications[0]["id"], "CL-001")
        self.assertEqual(state.change_requests[0]["status"], "clarified")
        self.assertEqual(register_path.read_bytes(), register_before)
        self.assertEqual(
            {
                path.relative_to(baseline_dir): path.read_bytes()
                for path in baseline_dir.rglob("*") if path.is_file()
            },
            baseline_before,
        )
        self.assertEqual(
            srs_path.read_bytes() if srs_path.is_file() else None,
            srs_before,
        )
        self.assertEqual(
            json.loads((self.root / ".sdlc" / "project.json").read_text(encoding="utf-8"))["gates"],
            project_before["gates"],
        )
        document = self.root / state.clarifications[0]["document"]
        self.assertTrue(document.is_file())
        self.assertEqual(self.run_cli("clarification", "list"), 0, self.err)
        self.assertIn("CL-001", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        clarification_registry = self.root / ".sdlc" / "clarifications.json"
        registry_bytes = clarification_registry.read_bytes()
        registry = json.loads(registry_bytes)
        registry[0]["clarification"] = "Silently changed wording"
        clarification_registry.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("CL-001 has no matching creation event", self.out)
        clarification_registry.write_bytes(registry_bytes)

        document.write_text("changed after review\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("CL-001 document hash does not match", self.out)

    def test_req_063_unapproved_change_request_cannot_be_clarified(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Account export format"), 0, self.err)
        self.approve("G1")
        self.assertEqual(
            self.run_cli(
                "cr", "add", "--title", "Clarify export wording", "--requester", "Pat",
                "--reason", "Clarify existing behavior", "--req", "REQ-001",
            ),
            0,
            self.err,
        )
        cr = sdlc.Store(self.root).load_all().change_requests[0]
        self.assertEqual(
            self.run_cli(
                "clarification", "add", "--cr", cr["id"], "--req", "REQ-001",
                "--baseline", "BL-001", "--original-context", "Original wording",
                "--clarification", "Clarified wording", "--rationale", "Same acceptance behavior",
                "--by", "Pat",
            ),
            2,
        )
        self.assertIn("must have a valid human approval", self.err)
        self.assertFalse((self.root / ".sdlc" / "clarifications.json").exists())
        self.assertFalse(
            (self.root / "docs" / "requirements" / "clarifications").exists()
        )

    def test_req_063_clarification_legacy_load_and_reconcile_are_supported(self):
        clarification_path = self.root / ".sdlc" / "clarifications.json"
        self.assertFalse(clarification_path.exists())
        state = sdlc.Store(self.root).load_all()
        self.assertEqual(state.clarifications, [])
        self.assertFalse(clarification_path.exists())
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertFalse(clarification_path.exists())

        self.assertEqual(
            sdlc.RECONCILE_STATE_FILES[sdlc.CLARIFICATION_ARTIFACT],
            "records",
        )
        conflicts = []
        merged = sdlc._reconcile_merge_json(
            sdlc.CLARIFICATION_ARTIFACT,
            "records",
            [],
            [{"id": "CL-001", "change_request": "CR-001"}],
            [{"id": "CL-002", "change_request": "CR-002"}],
            conflicts,
        )
        self.assertEqual(conflicts, [])
        self.assertEqual([item["id"] for item in merged], ["CL-001", "CL-002"])

    def test_req_033_markdown_baseline_diff_includes_register_and_artifact_changes(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "Login succeeds")
        self.run_cli("req", "add", "--title", "Unchanged", "--acceptance", "Export succeeds")
        self.approve("G1")
        cr_id = self.approve_change("REQ-001", "REQ-002", "REQ-003", "REQ-004")
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--title", "Sign in", "--cr", cr_id), 0, self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-002", "--status", "removed", "--cr", cr_id), 0, self.err)
        self.assertEqual(
            self.run_cli("req", "add", "--id", "REQ-003", "--title", "Export", "--cr", cr_id),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "add", "--id", "REQ-004", "--title", "Archive old exports", "--cr", cr_id,
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "maturity", "REQ-004", "--value", "proposed",
                "--defer-reason", "Archive support is planned for a later release",
                "--target-release", "Release 2", "--cr", cr_id,
            ),
            0, self.err,
        )
        requirements_path = self.root / ".sdlc" / "requirements.json"
        requirements = json.loads(requirements_path.read_text(encoding="utf-8"))
        next(item for item in requirements if item["id"] == "REQ-001")["issue"] = 777
        requirements_path.write_text(
            json.dumps(requirements, indent=2) + "\n", encoding="utf-8"
        )
        self.prepare_g1_requirements(self.root)
        artifact = self.root / "docs" / "G1.md"
        artifact.write_text("updated evidence\n", encoding="utf-8")
        self.assertEqual(
            self.run_cli("gate", "request", "G1", "--artifact", str(artifact), "--summary", "Updated evidence"),
            0, self.err,
        )
        self.assertEqual(self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"), 0, self.err)

        self.assertEqual(self.run_cli("baseline", "diff", "BL-001", "BL-002"), 0, self.err)
        changes = json.loads(self.out)
        self.assertEqual(list(changes), ["REQ-001", "REQ-002", "REQ-003", "REQ-004"])
        self.assertEqual(changes["REQ-001"]["old"]["title"], "Login")
        self.assertEqual(changes["REQ-001"]["new"]["title"], "Sign in")
        self.assertIsNotNone(changes["REQ-002"]["old"])
        self.assertIsNone(changes["REQ-002"]["new"])
        self.assertIsNone(changes["REQ-003"]["old"])
        self.assertEqual(changes["REQ-003"]["new"]["title"], "Export")
        self.assertIsNone(changes["REQ-004"]["old"])
        self.assertEqual(changes["REQ-004"]["new"]["title"], "Archive old exports")

        self.assertEqual(
            self.run_cli("baseline", "diff", "BL-001", "BL-002", "--format", "md"),
            0, self.err,
        )
        self.assertIn("## Requirements added", self.out)
        self.assertIn("**REQ-003**", self.out)
        self.assertIn("## Requirements removed", self.out)
        self.assertIn("**REQ-002**", self.out)
        self.assertIn("### REQ-001", self.out)
        self.assertIn('**title**: old `"Login"` -> new `"Sign in"`', self.out)
        self.assertIn("## Snapshot artifact changes", self.out)
        self.assertIn("--- BL-001/docs/G1.md", self.out)
        self.assertIn("+++ BL-002/docs/G1.md", self.out)
        self.assertIn("+updated evidence", self.out)

        self.assertEqual(
            self.run_cli(
                "baseline", "diff", "BL-001", "BL-002", "--format", "business",
            ),
            0, self.err,
        )
        business_diff = self.out
        self.assertIn("## Requirements added", business_diff)
        self.assertIn("REQ-003 - Export", business_diff)
        self.assertIn("## Requirements changed", business_diff)
        self.assertIn("REQ-001 - Sign in", business_diff)
        self.assertIn("## Requirements deferred", business_diff)
        self.assertIn("REQ-004 - Archive old exports", business_diff)
        self.assertIn("Release 2", business_diff)
        self.assertIn("## Requirements removed", business_diff)
        self.assertIn("REQ-002 - Unchanged", business_diff)
        self.assertNotIn("Issue:", business_diff)
        self.assertIn("CR-001: Revise scope", business_diff)
        self.assertIn("Business reason: Update the requirement", business_diff)
        self.assertIn("REQ-001, REQ-002, REQ-003, REQ-004", business_diff)
        self.assertIn("It does not infer cost, schedule, risk", business_diff)
        self.assertEqual(
            self.run_cli(
                "baseline", "diff", "BL-001", "BL-002", "--format", "business",
            ),
            0, self.err,
        )
        self.assertEqual(self.out, business_diff)

    def test_req_064_business_baseline_diff_separates_clarification_addenda(self):
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Account export format",
                "--acceptance", "CSV export is available",
            ),
            0, self.err,
        )
        self.approve("G1")
        clarification_cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.human(
                "clarification", "add", "--cr", clarification_cr, "--req", "REQ-001",
                "--baseline", "BL-001", "--original-context", "Export in the requested format.",
                "--clarification", "Export a comma-separated UTF-8 file.",
                "--rationale", "This explains existing behavior without changing scope or acceptance.",
                "--by", "Pat",
                typed=f"CONFIRM NO BEHAVIOR CHANGE {clarification_cr} REQ-001 BL-001",
            ),
            0, self.err,
        )

        change_cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli(
                "req", "update", "REQ-001", "--title", "Account export file format",
                "--cr", change_cr,
            ),
            0, self.err,
        )
        self.approve("G1")

        self.assertEqual(
            self.run_cli(
                "baseline", "diff", "BL-001", "BL-002", "--format", "business",
            ),
            0, self.err,
        )
        business_diff = self.out
        self.assertIn("REQ-001 - Account export file format", business_diff)
        self.assertIn("CR-002: Revise scope", business_diff)
        self.assertIn("## Wording-only clarification addenda (not baseline changes)", business_diff)
        self.assertIn("### CL-001", business_diff)
        self.assertIn("Approved baseline clarified: BL-001", business_diff)
        self.assertIn("Export a comma-separated UTF-8 file.", business_diff)
        self.assertIn("not baseline changes", business_diff)
        self.assertEqual(
            self.run_cli(
                "baseline", "diff", "BL-001", "BL-002", "--format", "business",
            ),
            0, self.err,
        )
        self.assertEqual(self.out, business_diff)

        later_change_cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli(
                "req", "update", "REQ-001", "--rationale",
                "Also record the behavior for the next release", "--cr", later_change_cr,
            ),
            0, self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli(
                "baseline", "diff", "BL-001", "BL-003", "--format", "business",
            ),
            0, self.err,
        )
        spanning_diff = self.out
        self.assertIn("CR-002: Revise scope", spanning_diff)
        self.assertIn("CR-003: Revise scope", spanning_diff)
        self.assertIn("Linked CR(s): CR-002, CR-003", spanning_diff)
        self.assertIn("### CL-001", spanning_diff)
        self.assertEqual(
            self.run_cli(
                "baseline", "diff", "BL-001", "BL-003", "--format", "business",
            ),
            0, self.err,
        )
        self.assertEqual(self.out, spanning_diff)

    def test_req_057_064_cr018_synthetic_ba_walkthrough(self):
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Account export format",
                "--acceptance", "CSV export is available",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Export audit trail",
                "--acceptance", "Each export is recorded",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Archive exports"),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "maturity", "REQ-003", "--value", "proposed",
                "--defer-reason", "Outside the first release",
                "--target-release", "v2",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add", "--text", "Which export format?",
                "--req", "REQ-001", "--source", "Stakeholder workshop",
                "--owner", "Product Owner", "--blocking",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "decision", "add", "--outcome", "CSV",
                "--rationale", "Initial workshop direction", "--by", "Product Owner",
                "--question", "Q-001",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "round", "capture", "--label", "Workshop 1",
                "--summary", "Initial export scope",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "answer", "Q-001",
                "--answer", "UTF-8 CSV", "--by", "Product Owner",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "decision", "update", "D-001",
                "--by", "Product Owner", "--outcome", "UTF-8 CSV",
                "--rationale", "Encoding confirmed in the second workshop",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "req", "update", "REQ-001",
                "--replace-acceptance", "UTF-8 CSV export is available",
                "--rationale", "Stakeholders confirmed the encoding",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "round", "capture", "--label", "Workshop 2"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("req", "round", "diff", "RD-001", "RD-002"), 0, self.err)
        round_diff = self.out
        self.assertIn("### REQ-001", round_diff)
        self.assertIn("**Q-001** changed", round_diff)
        self.assertIn("**D-001** changed", round_diff)

        for req_id, owner in (("REQ-001", "Product Owner"), ("REQ-002", "Audit Owner")):
            self.assertEqual(
                self.run_cli("req", "owner", req_id, "--add", owner),
                0, self.err,
            )
            self.assertEqual(
                self.run_cli(
                    "req", "endorse", req_id, "--by", owner, "--decision", "endorsed",
                ),
                0, self.err,
            )
            self.assertEqual(
                self.run_cli("req", "maturity", req_id, "--value", "agreed"),
                0, self.err,
            )
        state = sdlc.Store(self.root).load_all()
        for req_id, owner in (("REQ-001", "Product Owner"), ("REQ-002", "Audit Owner")):
            requirement = state.find(state.requirements, req_id, "requirement")
            self.assertEqual(sdlc.effective_requirement_maturity(requirement), "agreed")
            self.assertIn(owner, sdlc.requirement_owners(requirement))
            endorsement = next(
                item for item in sdlc.requirement_endorsements(requirement)
                if item["owner"] == owner
            )
            self.assertEqual(endorsement["decision"], "endorsed")
        self.approve("G1")
        self.assertEqual(sdlc.Store(self.root).load_all().gate("G1")["baseline"], "BL-001")

        self.assertEqual(
            self.run_cli(
                "task", "add", "--title", "Update export guide", "--type", "doc",
                "--req", "REQ-001",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "task", "add", "--title", "Update audit guide", "--type", "doc",
                "--req", "REQ-002",
            ),
            0, self.err,
        )
        clarification_cr = self.approve_change("REQ-002")
        self.assertEqual(
            self.human(
                "clarification", "add", "--cr", clarification_cr, "--req", "REQ-002",
                "--baseline", "BL-001", "--original-context", "Each export is recorded.",
                "--clarification", "Record the export event with its actor and timestamp.",
                "--rationale", "Clarifies the existing audit record without changing scope.",
                "--by", "Pat",
                typed=f"CONFIRM NO BEHAVIOR CHANGE {clarification_cr} REQ-002 BL-001",
            ),
            0, self.err,
        )
        state = sdlc.Store(self.root).load_all()
        self.assertEqual(state.clarifications[0]["baseline"], "BL-001")
        self.assertEqual(state.gate("G1")["baseline"], "BL-001")

        change_cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "review"),
            2,
        )
        self.assertIn("paused until G1 baselines changes to REQ-001", self.err)
        self.assertEqual(
            self.run_cli(
                "task", "impact", "T-001", "--cr", change_cr,
                "--decision", "unrelated", "--by", "Pat",
                "--rationale", "Attempt to override the directly affected requirement.",
            ),
            2,
        )
        self.assertIn("cannot be confirmed unrelated", self.err)
        self.assertEqual(
            self.run_cli(
                "task", "impact", "T-002", "--cr", change_cr,
                "--decision", "unrelated", "--by", "Pat",
                "--rationale", "This task covers REQ-002 only.",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("task", "update", "T-002", "--status", "review"),
            0, self.err,
        )
        tasks = {task["id"]: task for task in sdlc.Store(self.root).load_all().tasks}
        self.assertEqual(tasks["T-001"]["status"], "todo")
        self.assertEqual(tasks["T-002"]["status"], "review")
        self.assertEqual(tasks["T-002"]["impact_assessments"][-1]["decision"], "unrelated")
        self.assertEqual(
            self.run_cli(
                "req", "update", "REQ-001", "--title", "Account export file format",
                "--cr", change_cr,
            ),
            0, self.err,
        )
        self.approve("G1")
        state = sdlc.Store(self.root).load_all()
        self.assertEqual(state.gate("G1")["baseline"], "BL-002")
        self.assertEqual(state.change_requests[0]["status"], "clarified")
        self.assertEqual(state.change_requests[1]["status"], "baselined")

        self.assertEqual(
            self.run_cli(
                "baseline", "diff", "BL-001", "BL-002", "--format", "business",
            ),
            0, self.err,
        )
        business_diff = self.out
        self.assertIn("REQ-001 - Account export file format", business_diff)
        self.assertIn(f"{change_cr}: Revise scope", business_diff)
        self.assertIn("### CL-001", business_diff)
        self.assertIn("Record the export event with its actor and timestamp.", business_diff)
        self.assertIn("not baseline changes", business_diff)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_023_req_028_validate_detects_altered_baseline_approval_manifest(self):
        self.run_cli("req", "add", "--title", "Login")
        self.approve("G1")
        path = self.root / "docs" / "requirements" / "baselines" / "BL-001" / "manifest.json"
        manifest = json.loads(path.read_bytes())
        manifest["approved_by"] = "Different approver"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("BL-001 manifest does not match the approval in history.jsonl", self.out)

    def test_req_028_gate_and_deployment_refuse_blank_approvers(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "Login succeeds")
        self.approve("G1")
        self.assertEqual(self.run_cli("task", "add", "--type", "doc", "--title", "Guide", "--req", "REQ-001"), 0)
        self.approve("G2")
        self.approve("G3")
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "Verified"), 0)
        self.approve("G4")
        plan = self.root / "docs" / "release" / "deploy.md"
        plan.write_text("plan", encoding="utf-8")
        self.assertEqual(self.run_cli("deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(plan)), 0)
        for command in (("deploy", "approve", "D-001"), ("gate", "approve", "G4"), ("gate", "reject", "G4", "--note", "No")):
            with mock.patch("sdlc_cli.seams.confirm_human") as prompt:
                self.assertEqual(self.run_cli(*command, "--by", " \t "), 2)
                self.assertIn("requires a non-blank approver", self.err)
                prompt.assert_not_called()
        self.assertEqual(self.human("deploy", "approve", "D-001", "--by", "Pat", typed="DEPLOY D-001 TO test"), 0)
        store = sdlc.Store(self.root).load_all()
        decision = store.project["deployments"][0]
        audit = next(e for e in store.history() if e["event"] == "deploy-approve")
        self.assertEqual((audit["by"], audit["at"]), (decision["approved_by"], decision["approved_at"]))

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

    def test_req_024_req_025_post_baseline_edits_require_approved_cr_and_record_revisions(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "Old criterion")
        self.approve("G1")
        self.assertEqual(self.run_cli("req", "add", "--title", "Export"), 2)
        self.assertIn("requires --cr", self.err)
        cr = self.approve_change("REQ-001", "REQ-002")
        self.assertEqual(self.run_cli("req", "add", "--id", "REQ-003", "--title", "Other", "--cr", cr), 2)
        self.assertIn("does not cover REQ-003", self.err)
        self.assertEqual(self.run_cli("req", "add", "--title", "Export", "--cr", cr), 0, self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--replace-acceptance", "New criterion",
                                     "--cr", cr), 0, self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--status", "removed", "--cr", cr), 0, self.err)
        self.assertEqual(self.run_cli("req", "history", "REQ-001"), 0, self.err)
        history = json.loads(self.out)
        self.assertEqual(history["revision"], len(history["history"]))
        acceptance_change = next(
            item for item in history["history"]
            if item.get("changes", {}).get("acceptance", {}).get("new") == ["New criterion"]
        )
        status_change = next(
            item for item in history["history"]
            if item.get("changes", {}).get("status", {}).get("new") == "removed"
        )
        self.assertEqual(acceptance_change["changes"]["acceptance"],
                         {"old": ["Old criterion"], "new": ["New criterion"]})
        self.assertEqual(status_change["changes"]["status"], {"old": "change-pending", "new": "removed"})
        self.assertEqual(status_change["cr"], cr)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_024_pending_g1_and_changed_cr_do_not_authorize_edits(self):
        self.run_cli("req", "add", "--title", "Login")
        self.approve("G1")
        cr = self.approve_change("REQ-001")
        doc = self.root / "docs" / "G1.md"
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(doc), "--summary", "new G1"), 0)
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--title", "No CR"), 2)
        self.assertIn("requires --cr", self.err)
        (self.root / "docs" / "requirements" / "changes" / f"{cr}.md").write_text("Edited after approval",
                                                                                  encoding="utf-8")
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--title", "Changed scope", "--cr", cr), 2)
        self.assertIn("document changed after approval", self.err)

    def test_req_050_incremental_brownfield_baseline_requires_and_preserves_revised_srs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            run = lambda *argv: self.run_cli_at(root, *argv)
            self.assertEqual(run("init", "--name", "Existing Product", "--adopt",
                                 "--docs-dir", "product-docs"), 0, self.err)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True, capture_output=True)
            for title in ("Affected", "Unchanged"):
                self.assertEqual(run("req", "add", "--title", title, "--priority", "should"), 0, self.err)
            self.prepare_g1_requirements(root)
            srs = root / "product-docs" / "requirements" / "srs.md"
            srs.write_text("REQ-001 Affected\nREQ-002 Unchanged\n", encoding="utf-8")
            git_commit = self.git_commit_all(root)
            request = ("gate", "request", "G1", "--summary", "Requirements")
            self.assertEqual(run(*request, "--artifact", str(srs)), 0, self.err)
            self.assertEqual(self.human_at(root, "gate", "approve", "G1", "--by", "Pat",
                                           typed="APPROVE G1"), 0, self.err)
            self.assertEqual(run("cr", "add", "--title", "Revise", "--requester", "Pat",
                                 "--reason", "Update scope", "--req", "REQ-001"), 0, self.err)
            store = sdlc.Store(root).load_all()
            unaffected = store.requirements[1]
            cr_path = root / store.change_requests[0]["document"]
            cr_path.parent.mkdir(exist_ok=True)
            cr_path.write_text("Revise REQ-001 only.", encoding="utf-8")
            self.assertEqual(
                run("cr", "triage", "CR-001", "--by", "BA", "--priority", "high", "--urgency", "normal"),
                0, self.err,
            )
            self.assertEqual(self.human_at(root, "cr", "approve", "CR-001", "--by", "Pat",
                                           typed="APPROVE CR-001"), 0, self.err)
            self.assertEqual(run("req", "update", "REQ-001", "--cr", "CR-001",
                                 "--title", "Revised"), 0, self.err)
            self.assertEqual(sdlc.Store(root).load_all().requirements[0]["status"], "change-pending")
            self.prepare_g1_requirements(root)
            srs.write_text("REQ-001 Revised\nREQ-002 Unchanged\n", encoding="utf-8")
            self.git_commit_all(root)
            self.assertEqual(run(*request, "--artifact", str(cr_path)), 2)
            self.assertIn("--artifact product-docs/requirements/srs.md", self.err)
            self.assertEqual(sdlc.Store(root).load_all().gate("G1")["existing_code_commit"], git_commit)
            self.assertEqual(run(*request, "--artifact", str(srs)), 0, self.err)
            submitted = srs.read_bytes()
            self.assertEqual(self.human_at(root, "gate", "approve", "G1", "--by", "Pat",
                                           typed="APPROVE G1"), 0, self.err)
            store = sdlc.Store(root).load_all()
            self.assertEqual(store.requirements[0]["status"], "baselined")
            self.assertEqual(store.requirements[1], unaffected)
            snapshot = root / "product-docs" / "requirements" / "baselines" / "BL-002" / "files"
            self.assertEqual((snapshot / srs.relative_to(root)).read_bytes(), submitted)

    def test_req_022_req_024_apply_changes_before_baselining_and_resume_linked_work(self):
        for title in ("Login", "Export", "Unrelated"):
            self.run_cli("req", "add", "--title", title, "--acceptance", "Acceptance evidence is recorded")
        self.approve("G1")
        for req_id in ("REQ-001", "REQ-003"):
            self.assertEqual(self.run_cli("task", "add", "--title", req_id, "--type", "doc", "--req", req_id), 0)
        cr = self.approve_change("REQ-001", "REQ-002")
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "review"), 2)
        self.assertIn("paused until G1 baselines changes to REQ-001", self.err)
        self.assertEqual(
            self.run_cli(
                "task", "impact", "T-001", "--cr", cr, "--decision", "unrelated",
                "--by", "Pat", "--rationale", "Attempt to override an affected requirement link.",
            ),
            2,
        )
        self.assertIn("cannot be confirmed unrelated", self.err)
        self.assertEqual(
            self.run_cli(
                "task", "impact", "T-002", "--cr", cr, "--decision", "unrelated",
                "--by", "Pat", "--rationale", "The task is limited to an unaffected requirement.",
            ),
            0, self.err,
        )
        self.assertEqual(self.run_cli("task", "update", "T-002", "--status", "review"), 0)
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--title", "Sign in", "--cr", cr), 0)

        doc = self.root / "docs" / "G1.md"
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(doc), "--summary", "new G1"), 2)
        self.assertIn("partially applied; finish changes for REQ-002", self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-002", "--status", "removed", "--cr", cr), 0)
        archived_crs = (self.root / ".sdlc" / "change_requests.json").read_bytes()
        self.approve("G1")

        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.change_requests[0]["status"], "baselined")
        self.assertEqual(store.change_requests[0]["baseline"], "BL-002")
        self.assertEqual(store.requirements[1]["status"], "removed")
        baseline = self.root / "docs" / "requirements" / "baselines" / "BL-002"
        self.assertEqual((baseline / "files" / ".sdlc" / "change_requests.json").read_bytes(), archived_crs)

    def test_req_057_req_062_neutral_cr_needs_g1_and_preserves_other_task_holds(self):
        for title in ("Documented behavior", "Other behavior"):
            self.assertEqual(self.run_cli("req", "add", "--title", title, "--priority", "should"), 0)
        self.approve("G1")
        neutral = self.approve_change("REQ-001")
        other = self.approve_change("REQ-002")
        for req_ids in (("REQ-001",), ("REQ-001", "REQ-002")):
            scope = [arg for req_id in req_ids for arg in ("--req", req_id)]
            self.assertEqual(self.run_cli("task", "add", "--title", "Docs", "--type", "doc",
                                          "--cr", neutral, *scope), 0, self.err)
        self.assertEqual(self.run_cli("task", "impact", "T-001", "--cr", other, "--decision", "unrelated",
                                      "--by", "Pat", "--rationale", "Separate requirement."), 0, self.err)
        classify = ("cr", "classify", neutral, "--classification", "requirement-neutral",
                    "--by", "Pat", "--rationale", "Correct documentation without changing behavior.")
        original = sdlc.Store(self.root).load_all().requirements
        self.assertEqual(self.human(*classify, typed="CANCEL"), 2)
        self.assertNotIn("classification", sdlc.Store(self.root).load_all().change_requests[0])
        self.assertEqual(self.human(*classify, typed=f"CLASSIFY {neutral} REQUIREMENT-NEUTRAL"), 0, self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--cr", neutral, "--title", "Changed"), 2)
        self.assertIn("cannot authorize requirement revisions", self.err)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 2)
        self.assertIn("paused", self.err)
        self.approve("G1")

        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.requirements, original)
        self.assertEqual(store.change_requests[0]["status"], "baselined")
        self.assertEqual(store.change_requests[1]["status"], "approved")
        manifest, _ = sdlc.load_baseline(store, "BL-002")
        self.assertEqual([entry["id"] for entry in manifest["change_requests"]], [neutral])
        decision = store.change_requests[0]["classification"]
        self.assertEqual(manifest["change_requests"][0]["classification"], decision)
        event, = (event for event in store.history() if event["event"] == "cr-classify")
        self.assertEqual(event["classification"], decision)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 0, self.err)
        self.assertEqual(self.run_cli("task", "update", "T-002", "--status", "in-progress"), 2)
        self.assertIn("paused until G1 baselines changes to REQ-002", self.err)

    def test_req_062_neutral_classification_refuses_revised_or_stale_approved_cr(self):
        self.approve_planning_fixture()
        cr = self.approve_change("REQ-001")
        command = ("cr", "classify", cr, "--classification", "requirement-neutral",
                   "--by", "Pat", "--rationale", "Documentation only.")
        store = sdlc.Store(self.root).load_all()
        doc = self.root / store.change_requests[0]["document"]
        original = doc.read_bytes()
        doc.write_bytes(original + b"\nChanged after approval.\n")
        self.assertEqual(self.human(*command, typed=f"CLASSIFY {cr} REQUIREMENT-NEUTRAL"), 2)
        self.assertIn("document changed after approval", self.err)
        doc.write_bytes(original)
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--cr", cr, "--title", "Revised"), 0)
        self.assertEqual(self.human(*command, typed=f"CLASSIFY {cr} REQUIREMENT-NEUTRAL"), 2)
        self.assertIn("has requirement revisions", self.err)
        self.assertNotIn("classification", sdlc.Store(self.root).load_all().change_requests[0])

    def test_req_057_req_062_neutral_evidence_validation_and_reports(self):
        self.approve_planning_fixture()
        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.human(
                "cr", "classify", cr, "--classification", "requirement-neutral",
                "--by", "Pat", "--rationale", "Keep approved behavior unchanged.",
                typed=f"CLASSIFY {cr} REQUIREMENT-NEUTRAL",
            ),
            0,
            self.err,
        )
        self.approve("G1")
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        self.assertEqual(self.run_cli("cr", "list"), 0, self.err)
        self.assertIn("classification=requirement-neutral by Pat", self.out)
        self.assertIn("baseline=BL-002", self.out)
        self.assertEqual(self.run_cli("req", "report"), 0, self.err)
        report = (self.root / "docs" / "requirements" / "requirements-history.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("Classification: requirement-neutral by Pat", report)
        self.assertIn("Baseline status: baselined in BL-002", report)
        self.assertEqual(
            self.run_cli("baseline", "diff", "BL-001", "BL-002", "--format", "business"),
            0,
            self.err,
        )
        self.assertIn("Classification: requirement-neutral by Pat", self.out)

        manifest, _ = sdlc.load_baseline(store, "BL-002")
        manifest["change_requests"][0]["classification"]["rationale"] = "Tampered."
        issues = sdlc.baseline_change_request_issues(
            store, "BL-002", manifest, sdlc.baseline_events(store)["BL-002"], store.history()
        )
        self.assertTrue(any("classification for CR-001 does not match" in issue for issue in issues))

        history = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        classification_event = next(event for event in events if event["event"] == "cr-classify")
        events.append(classification_event)
        history.write_text(
            "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events),
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("invalid or ambiguous requirement-neutral classification evidence", self.out)

    def test_req_057_req_062_legacy_baseline_without_classification_remains_valid(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Login"), 0, self.err)
        self.approve("G1")
        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--title", "Sign in", "--cr", cr),
            0,
            self.err,
        )
        self.approve("G1")

        store = sdlc.Store(self.root).load_all()
        manifest, _ = sdlc.load_baseline(store, "BL-002")
        self.assertNotIn("classification", manifest["change_requests"][0])
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertEqual(self.run_cli("cr", "list"), 0, self.err)
        self.assertIn("baseline=BL-002", self.out)
        self.assertNotIn("classification=requirement-neutral", self.out)

    def test_req_057_req_062_req_070_neutral_g1_preserves_synthetic_release_state(self):
        plan = self.prepare_approved_deployment()
        self.assertEqual(
            self.run_cli("deploy", "request", "--env", "fixture", "--version", "1.0", "--plan", str(plan)),
            0,
            self.err,
        )
        self.assertEqual(
            self.human(
                "deploy", "approve", "D-001", "--by", "Synthetic fixture only",
                typed="DEPLOY D-001 TO fixture",
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.run_cli("deploy", "record", "D-001", "--result", "succeeded",
                         "--evidence", "Synthetic fixture only"),
            0,
            self.err,
        )
        release_notes = self.root / "docs" / "release" / "release-notes-1.0.0.md"
        release_notes.parent.mkdir(parents=True, exist_ok=True)
        release_notes.write_text("# Synthetic release notes\n", encoding="utf-8")
        before = sdlc.Store(self.root).load_all()
        deployments_before = json.loads(json.dumps(before.project["deployments"]))
        deployment_events_before = [
            event for event in before.history() if event["event"].startswith("deploy-")
        ]
        release_notes_before = release_notes.read_bytes()

        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.human(
                "cr", "classify", cr, "--classification", "requirement-neutral",
                "--by", "Synthetic fixture only",
                "--rationale", "Synthetic test leaves published artifacts unchanged.",
                typed=f"CLASSIFY {cr} REQUIREMENT-NEUTRAL",
            ),
            0,
            self.err,
        )
        self.approve("G1")

        after = sdlc.Store(self.root).load_all()
        self.assertEqual(after.project["deployments"], deployments_before)
        self.assertEqual(
            [event for event in after.history() if event["event"].startswith("deploy-")],
            deployment_events_before,
        )
        self.assertEqual(release_notes.read_bytes(), release_notes_before)
        self.assertEqual(after.project["deployments"][0]["status"], "succeeded")
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_057_rebaseline_retains_effective_baseline_and_pauses_unknown_impact(self):
        for title in ("Affected", "Unrelated"):
            self.assertEqual(
                self.run_cli("req", "add", "--title", title, "--acceptance", "Work is verified"),
                0, self.err,
            )
        self.approve("G1")
        previous_baseline = sdlc.Store(self.root).load_all().gate("G1")["baseline"]
        self.assertEqual(
            self.run_cli("task", "add", "--title", "Unresolved task", "--type", "doc", "--req", "REQ-002"),
            0, self.err,
        )
        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli(
                "task", "add", "--title", "CR-linked task", "--type", "doc", "--req", "REQ-002",
                "--cr", cr,
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--title", "Revised affected scope", "--cr", cr),
            0, self.err,
        )
        self.prepare_g1_requirements(self.root)
        g1_document = self.root / "docs" / "G1.md"
        self.assertEqual(
            self.run_cli("gate", "request", "G1", "--artifact", str(g1_document), "--summary", "Re-baseline"),
            0, self.err,
        )
        store = sdlc.Store(self.root).load_all()
        self.assertFalse(store.approved("G1"))
        self.assertEqual(store.gate("G1")["effective_baseline"], previous_baseline)
        self.assertEqual(sdlc.retained_g1_baseline(store), previous_baseline)
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "review"),
            2,
        )
        self.assertIn("impact from CR-001 is unresolved", self.err)
        self.assertEqual(
            self.run_cli(
                "task", "impact", "T-001", "--cr", cr, "--decision", "unrelated",
                "--by", "Pat", "--rationale", "This document task covers REQ-002 only.",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("task", "update", "T-001", "--status", "review"),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "task", "impact", "T-002", "--cr", cr, "--decision", "unrelated",
                "--by", "Pat", "--rationale", "It is unrelated.",
            ),
            2,
        )
        self.assertIn("cannot be confirmed unrelated", self.err)
        self.assertEqual(
            self.run_cli("task", "update", "T-002", "--status", "review"),
            2,
        )
        self.assertIn("linked change request", self.err)
        self.assertEqual(
            self.run_cli("task", "add", "--title", "Not allowed while pending", "--type", "doc", "--req", "REQ-002"),
            2,
        )
        self.assertIn("G1 (requirements baseline) must be approved", self.err)
        self.assertEqual(self.run_cli("cr", "impact", cr), 0, self.err)
        impact = json.loads(self.out)
        self.assertEqual(impact["tasks_by_status"]["review"], [])
        self.assertEqual(impact["tasks_by_status"]["todo"], ["T-002"])
        self.assertEqual(impact["owner_confirmed_impact"][0]["task"], "T-001")
        self.assertEqual(impact["owner_confirmed_impact"][0]["decision"], "unrelated")
        self.assertEqual(self.run_cli("task", "list"), 0, self.err)
        self.assertIn("CR-001=unrelated", self.out)
        impact_record = sdlc.Store(self.root).load_all().tasks[0]["impact_assessments"][0]
        impact_events = [
            event for event in sdlc.Store(self.root).history()
            if event["event"] == "task-impact" and event.get("id") == "T-001"
        ]
        self.assertEqual(len(impact_events), 1)
        self.assertEqual(impact_events[0]["change_request"], impact_record["change_request"])
        self.assertEqual(impact_events[0]["decision"], impact_record["decision"])
        self.assertEqual(impact_events[0]["by"], impact_record["by"])
        self.assertEqual(impact_events[0]["rationale"], impact_record["rationale"])
        self.assertEqual(impact_events[0]["at"], impact_record["at"])
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        self.assertEqual(
            self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"),
            0, self.err,
        )
        approved = sdlc.Store(self.root).load_all().gate("G1")
        self.assertEqual(approved["baseline"], "BL-002")
        self.assertNotIn("effective_baseline", approved)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        task_state = self.root / ".sdlc" / "tasks.json"
        tasks = json.loads(task_state.read_text(encoding="utf-8"))
        original_rationale = tasks[0]["impact_assessments"][0]["rationale"]
        tasks[0]["impact_assessments"][0]["rationale"] = "tampered"
        task_state.write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("no matching history.jsonl event", self.out)
        tasks[0]["impact_assessments"][0]["rationale"] = original_rationale
        task_state.write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("baseline", "show", "BL-002"), 0, self.err)
        self.assertEqual(json.loads(self.out)["change_requests"], [
            {"id": cr, "decided_by": "Pat", "decided_at": store.change_requests[0]["decided_at"]}
        ])
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "review"), 0, self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--title", "Other", "--cr", cr), 2)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_024_deleted_change_record_cannot_be_omitted_from_baseline(self):
        self.run_cli("req", "add", "--title", "Login")
        self.approve("G1")
        cr = self.approve_change("REQ-001")
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--title", "Sign in", "--cr", cr), 0)
        path = self.root / ".sdlc" / "change_requests.json"
        path.unlink()
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn(f"{cr} is missing from the change register", self.out)
        doc = self.root / "docs" / "G1.md"
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(doc), "--summary", "new G1"), 2)
        self.assertIn(f"{cr} is missing from the change register", self.err)

    def test_req_020_round_trips_optional_requirement_metadata(self):
        path = self.root / ".sdlc" / "requirements.json"
        self.assertEqual(self.run_cli("req", "add", "--title", "Legacy"), 0, self.err)
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Export", "--rationale", "Support audits",
                         "--verification", "inspection"),
            0, self.err,
        )
        legacy, added = json.loads(path.read_text())
        self.assertNotIn("verification", legacy)
        self.assertNotIn("rationale", legacy)
        self.assertEqual(added["verification"], "inspection")
        self.assertEqual(added["rationale"], "Support audits")
        self.assertEqual(self.run_cli("req", "update", "REQ-002", "--verification", "analysis"), 0, self.err)
        self.assertEqual(
            self.run_cli("req", "update", "REQ-002", "--rationale", "Meet retention policy"), 0, self.err,
        )
        with self.assertRaises(SystemExit) as invalid:
            self.run_cli("req", "update", "REQ-002", "--verification", "unknown")
        self.assertEqual(invalid.exception.code, 2)

        updated = json.loads(path.read_text())[1]
        self.assertEqual(updated["verification"], "analysis")
        self.assertEqual(updated["rationale"], "Meet retention policy")
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_058_061_new_requirement_defaults_and_legacy_maturity_are_read_only(self):
        path = self.root / ".sdlc" / "requirements.json"
        self.assertEqual(self.run_cli("req", "add", "--title", "New scope"), 0, self.err)
        requirement = json.loads(path.read_text(encoding="utf-8"))[0]
        self.assertEqual(requirement["maturity"], "proposed")
        self.assertEqual(requirement["owners"], [])
        self.assertEqual(requirement["endorsements"], [])
        self.assertIsNone(requirement["deferral_reason"])
        self.assertIsNone(requirement["target_release"])

        legacy_fields = {"maturity", "owners", "endorsements", "deferral_reason", "target_release"}
        legacy = {key: value for key, value in requirement.items() if key not in legacy_fields}
        legacy["status"] = "baselined"
        path.write_text(json.dumps([legacy], indent=2) + "\n", encoding="utf-8")
        original = path.read_bytes()

        loaded = sdlc.Store(self.root).load_all()
        self.assertEqual(sdlc.effective_requirement_maturity(loaded.requirements[0]), "agreed")
        self.assertEqual(sdlc.effective_requirement_maturity({"status": "draft"}), "proposed")
        self.assertEqual(path.read_bytes(), original)

    def test_req_059_discussion_records_are_audited_and_legacy_load_is_read_only(self):
        discussion_path = self.root / ".sdlc" / "requirement_discussions.json"
        self.assertFalse(discussion_path.exists())
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertFalse(discussion_path.exists())

        self.assertEqual(
            self.run_cli("req", "add", "--title", "Provide account access"),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add",
                "--text", "Which account types are in scope?",
                "--req", "REQ-001",
                "--source", "Stakeholder workshop",
                "--owner", "Alice",
                "--blocking",
                "--default", "Business accounts only",
            ),
            0, self.err,
        )
        question = sdlc.Store(self.root).load_all().discussions["questions"][0]
        self.assertEqual(question["id"], "Q-001")
        self.assertEqual(question["status"], "open")
        self.assertEqual(question["requirements"], ["REQ-001"])
        self.assertEqual(question["recommended_default"], "Business accounts only")

        self.assertEqual(
            self.run_cli(
                "discussion", "question", "answer", "Q-001",
                "--answer", "Business and personal accounts",
                "--by", "Bob",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "reopen", "Q-001",
                "--by", "Alice", "--rationale", "A stakeholder challenged the answer",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "decision", "add",
                "--outcome", "Support business accounts first",
                "--rationale", "The first release is limited to business customers",
                "--by", "Pat",
                "--question", "Q-001",
                "--req", "REQ-001",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "decision", "update", "D-001",
                "--by", "Pat", "--rationale", "Confirmed at the follow-up workshop",
            ),
            0, self.err,
        )
        self.assertEqual(self.run_cli("discussion", "question", "list"), 0, self.err)
        self.assertIn("Q-001 [open, blocking]", self.out)
        self.assertIn("Owner: Alice; source: Stakeholder workshop", self.out)
        self.assertIn("Recommended default (not accepted): Business accounts only", self.out)
        self.assertEqual(self.run_cli("discussion", "decision", "list"), 0, self.err)
        self.assertIn("D-001 [Q-001, REQ-001]", self.out)

        state = json.loads(discussion_path.read_text(encoding="utf-8"))
        self.assertEqual(state["questions"][0]["status"], "open")
        self.assertEqual(state["decisions"][0]["id"], "D-001")
        self.assertEqual(state["decisions"][0]["created_by"], "Pat")
        self.assertEqual(state["decisions"][0]["updated_by"], "Pat")
        events = sdlc.Store(self.root).load_all().history()
        self.assertEqual(
            [event["event"] for event in events if event["event"].startswith("discussion-")],
            [
                "discussion-question-add",
                "discussion-question-answer",
                "discussion-question-reopen",
                "discussion-decision-add",
                "discussion-decision-update",
            ],
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_059_discussion_rejects_bad_links_and_detects_state_audit_drift(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Provide account access"), 0, self.err)
        discussion_path = self.root / ".sdlc" / "requirement_discussions.json"
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add",
                "--text", "Which account types are in scope?",
                "--req", "REQ-999",
                "--source", "Stakeholder workshop",
                "--owner", "Alice",
                "--non-blocking",
            ),
            2,
        )
        self.assertIn("REQ-999", self.err)
        self.assertFalse(discussion_path.exists())
        self.assertEqual(
            self.run_cli(
                "discussion", "decision", "add",
                "--outcome", "Use business accounts",
                "--rationale", "The first release is limited",
                "--by", "Pat",
            ),
            2,
        )
        self.assertIn("must link", self.err)

        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add",
                "--text", "Which account types are in scope?",
                "--req", "REQ-001",
                "--source", "Stakeholder workshop",
                "--owner", "Alice",
                "--non-blocking",
            ),
            0, self.err,
        )
        state = json.loads(discussion_path.read_text(encoding="utf-8"))
        state["questions"][0]["text"] = "Silently changed question"
        discussion_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("does not match its latest question history snapshot", self.out)

    def test_req_058_059_g1_requires_agreement_or_deferral_and_exports_questions(self):
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Provide account access"),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Offer data export"),
            0, self.err,
        )
        evidence = self.root / "docs" / "G1.md"
        evidence.write_text("Requirements reviewed\n", encoding="utf-8")
        request = ("gate", "request", "G1", "--artifact", str(evidence), "--summary", "Baseline")
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("REQ-001, REQ-002", self.err)

        self.assertEqual(self.run_cli("req", "owner", "REQ-001", "--add", "Alice"), 0, self.err)
        self.assertEqual(
            self.run_cli("req", "endorse", "REQ-001", "--by", "Alice", "--decision", "endorsed"),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "maturity", "REQ-001", "--value", "agreed"),
            0, self.err,
        )
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("REQ-002", self.err)
        self.assertEqual(
            self.run_cli(
                "req", "maturity", "REQ-002", "--value", "proposed",
                "--defer-reason", "Outside this release", "--target-release", "v2",
            ),
            0, self.err,
        )

        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add",
                "--text", "Which account types are in scope?",
                "--req", "REQ-001", "--source", "Stakeholder workshop",
                "--owner", "Alice", "--blocking",
            ),
            0, self.err,
        )
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("Open blocking questions prevent G1: Q-001", self.err)
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "answer", "Q-001",
                "--answer", "Business and personal accounts", "--by", "Bob",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add",
                "--text", "Should the export include a timestamp?",
                "--req", "REQ-002", "--source", "Stakeholder workshop",
                "--owner", "Bob", "--non-blocking",
            ),
            0, self.err,
        )
        self.assertEqual(self.run_cli(*request), 0, self.err)
        gate = sdlc.Store(self.root).load_all().gate("G1")
        self.assertIn(".sdlc/requirement_discussions.json", gate["artifacts"])

        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add",
                "--text", "Which export format is required?",
                "--req", "REQ-002", "--source", "Follow-up workshop",
                "--owner", "Bob", "--blocking",
            ),
            0, self.err,
        )
        self.assertEqual(
            self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"),
            2,
        )
        self.assertIn("requirement_discussions.json", self.err)
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "answer", "Q-003",
                "--answer", "CSV", "--by", "Bob",
            ),
            0, self.err,
        )
        self.assertEqual(self.run_cli(*request), 0, self.err)
        self.assertEqual(
            self.human("gate", "approve", "G1", "--by", "Pat", typed="APPROVE G1"),
            0, self.err,
        )
        baseline_discussions = (
            self.root / "docs" / "requirements" / "baselines" / "BL-001"
            / "files" / ".sdlc" / "requirement_discussions.json"
        )
        archived = json.loads(baseline_discussions.read_text(encoding="utf-8"))
        self.assertEqual(archived["questions"][1]["status"], "open")
        self.assertFalse(archived["questions"][1]["blocking"])
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_058_061_material_requirement_edit_requires_new_owner_endorsement(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Provide account access"), 0, self.err)
        self.approve("G1")
        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli(
                "req", "update", "REQ-001", "--title", "Provide secure account access",
                "--cr", cr,
            ),
            0, self.err,
        )
        requirement = sdlc.Store(self.root).load_all().requirements[0]
        self.assertEqual(requirement["maturity"], "in-discussion")
        self.assertEqual(requirement["endorsements"], [])

        evidence = self.root / "docs" / "G1.md"
        request = ("gate", "request", "G1", "--artifact", str(evidence), "--summary", "Re-baseline")
        self.assertEqual(self.run_cli(*request), 2)
        self.assertIn("REQ-001", self.err)
        self.assertIn("agreed or explicitly deferred", self.err)
        self.assertEqual(
            self.run_cli(
                "req", "endorse", "REQ-001", "--by", "Test Owner",
                "--decision", "endorsed", "--cr", cr,
            ),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "maturity", "REQ-001", "--value", "agreed", "--cr", cr),
            0, self.err,
        )
        self.assertEqual(self.run_cli(*request), 0, self.err)

    def test_req_058_061_maturity_requires_current_owner_endorsements(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "New scope"), 0, self.err)
        self.assertEqual(self.run_cli("req", "owner", "REQ-001", "--add", "Alice"), 0, self.err)
        self.assertEqual(self.run_cli("req", "owner", "REQ-001", "--add", "Bob"), 0, self.err)
        self.assertEqual(
            self.run_cli("req", "endorse", "REQ-001", "--by", "Mallory", "--decision", "endorsed"),
            2,
        )
        self.assertIn("not an assigned owner", self.err)
        self.assertEqual(self.run_cli("req", "maturity", "REQ-001", "--value", "agreed"), 2)
        self.assertIn("Alice, Bob", self.err)

        self.assertEqual(
            self.run_cli("req", "endorse", "REQ-001", "--by", "Alice", "--decision", "endorsed"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("req", "maturity", "REQ-001", "--value", "agreed"), 2)
        self.assertIn("Bob", self.err)
        self.assertEqual(
            self.run_cli("req", "endorse", "REQ-001", "--by", "Bob", "--decision", "endorsed"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("req", "maturity", "REQ-001", "--value", "agreed"), 0, self.err)

        self.assertEqual(
            self.run_cli(
                "req", "endorse", "REQ-001", "--by", "Bob", "--decision", "changes-requested"
            ),
            0, self.err,
        )
        self.assertEqual(
            sdlc.Store(self.root).load_all().requirements[0]["maturity"],
            "in-discussion",
        )
        self.assertEqual(self.run_cli("req", "maturity", "REQ-001", "--value", "agreed"), 2)
        self.assertIn("Bob", self.err)
        self.assertEqual(
            self.run_cli("req", "endorse", "REQ-001", "--by", "Bob", "--decision", "endorsed"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("req", "maturity", "REQ-001", "--value", "agreed"), 0, self.err)
        self.assertEqual(self.run_cli("req", "list"), 0, self.err)
        self.assertIn("maturity=agreed; owners=Alice, Bob", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_058_deferral_metadata_and_reactivation(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Later scope"), 0, self.err)
        self.assertEqual(
            self.run_cli(
                "req", "maturity", "REQ-001", "--value", "proposed",
                "--defer-reason", "Outside current release", "--target-release", "v2",
            ),
            0, self.err,
        )
        self.assertEqual(self.run_cli("req", "list"), 0, self.err)
        self.assertIn("deferred to v2", self.out)
        self.assertIn("reason: Outside current release", self.out)
        self.assertEqual(
            self.run_cli("req", "maturity", "REQ-001", "--value", "proposed", "--clear-deferral"),
            0, self.err,
        )
        requirement = sdlc.Store(self.root).load_all().requirements[0]
        self.assertIsNone(requirement["deferral_reason"])
        self.assertIsNone(requirement["target_release"])
        self.assertEqual(requirement["maturity"], "proposed")
        self.assertEqual(
            self.run_cli(
                "req", "maturity", "REQ-001", "--value", "proposed",
                "--defer-reason", " ", "--target-release", "v2",
            ),
            2,
        )
        self.assertIn("cannot be blank", self.err)

    def test_req_061_owner_changes_after_g1_require_an_approved_cr(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Scoped requirement"), 0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("req", "owner", "REQ-001", "--add", "Alice"), 2)
        self.assertIn("requires --cr", self.err)
        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli("req", "owner", "REQ-001", "--add", "Alice", "--cr", cr),
            0, self.err,
        )
        req = sdlc.Store(self.root).load_all().requirements[0]
        self.assertEqual(req["status"], "change-pending")
        self.assertIn("Alice", req["owners"])

    def test_req_035_areas_are_optional_cr_authorized_and_case_insensitive(self):
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Blank area", "--area", " \t "),
            2,
        )
        self.assertIn("Requirement area cannot be blank", self.err)
        self.run_cli("req", "add", "--title", "Platform service")
        self.run_cli("req", "add", "--title", "General service")
        self.approve("G1")

        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--area", " Platform "), 2)
        self.assertIn("requires --cr", self.err)
        cr = self.approve_change("REQ-001", "REQ-003")
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--area", " Platform ", "--cr", cr),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--area", " ", "--cr", cr),
            2,
        )
        self.assertIn("Requirement area cannot be blank", self.err)
        self.assertEqual(
            self.run_cli(
                "req", "add", "--id", "REQ-003", "--title", "New platform service",
                "--area", "PLATFORM", "--cr", cr,
            ),
            0, self.err,
        )

        register = json.loads((self.root / ".sdlc" / "requirements.json").read_text(encoding="utf-8"))
        self.assertEqual(register[0]["area"], "Platform")
        self.assertNotIn("area", register[1])
        self.assertEqual(register[2]["area"], "PLATFORM")
        history = register[0]["history"][-1]
        self.assertEqual(history["cr"], cr)
        self.assertEqual(history["changes"]["area"], {"old": None, "new": "Platform"})

        self.assertEqual(self.run_cli("req", "list", "--area", "platform"), 0, self.err)
        self.assertIn("REQ-001", self.out)
        self.assertIn("REQ-003", self.out)
        self.assertNotIn("REQ-002", self.out)
        self.assertEqual(self.run_cli("req", "list", "--area", "General"), 0, self.err)
        self.assertEqual(self.out.strip(), "")
        self.assertEqual(self.run_cli("req", "list", "--area", "  "), 2)
        self.assertIn("Requirement area cannot be blank", self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_020_vague_terms_are_advisory_for_active_requirements(self):
        self.run_cli("req", "add", "--title", "Fast, user-friendly export",
                     "--acceptance", "Use CSV and/or JSON as appropriate, etc. Limit: TBD.")
        self.run_cli("req", "add", "--title", "Breakfast export", "--acceptance", "Export within 2 seconds")
        self.run_cli("req", "add", "--title", "Fast import", "--acceptance", "Import within 1 second")
        self.run_cli("req", "update", "REQ-003", "--status", "removed")

        self.assertEqual(self.run_cli("validate"), 0, self.out)
        for term in ("fast", "user-friendly", "etc", "tbd", "as appropriate", "and/or"):
            self.assertIn(f"WARNING REQ-001 uses vague term '{term}'", self.out)
        self.assertNotIn("REQ-002", self.out)
        self.assertNotIn("REQ-003", self.out)

    def test_req_032_validate_warns_only_for_approval_status_in_srs_header(self):
        srs = self.root / "docs" / "requirements" / "srs.md"
        srs.parent.mkdir(parents=True, exist_ok=True)
        srs.write_text(
            "# Requirements\n\nApproved status: PENDING and baselined.\n"
            "## Document control\n\nThese words are approved pending baselined history.\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("srs.md header contains approval-status wording", self.out)
        self.assertIn("approved, baselined, pending", self.out)
        self.assertIn("status, the baseline manifest, or an approved edition", self.out)

        srs.write_text(
            "# Requirements\n\n## Document control\n\nApproved, pending, baselined.\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("srs.md header contains approval-status wording", self.out)

    def test_req_021_proposal_checks_requirement_references_without_blocking(self):
        for title, priority in (("Retained", "must"), ("Omitted", "must"),
                                ("Retired", "must"), ("Optional", "should")):
            self.assertEqual(self.run_cli("req", "add", "--title", title, "--priority", priority), 0, self.err)
        self.assertEqual(self.run_cli("req", "update", "REQ-003", "--status", "removed"), 0, self.err)
        path = self.root / "docs" / "business" / "proposal.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text("Retain REQ-001. References to review: REQ-003, REQ-099.", encoding="utf-8")

        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("Proposal references removed requirement REQ-003", self.out)
        self.assertIn("Proposal references unknown requirement REQ-099", self.out)
        self.assertIn("Proposal omits active must-have requirement REQ-002", self.out)
        self.assertNotIn("Proposal omits active must-have requirement REQ-004", self.out)

        path.write_text("Retain REQ-001 and deliver REQ-002.", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("Proposal", self.out)

    def test_req_024_change_request_impact_links_and_preserves_legacy_ids(self):
        changes = self.root / "docs" / "requirements" / "changes"
        changes.mkdir()
        (changes / "CR-006-legacy.md").touch()
        (self.root / "docs" / "adr" / "ADR-001.md").write_text("See REQ-001", encoding="utf-8")
        (self.root / "docs" / "design" / "architecture.md").write_text("See REQ-001", encoding="utf-8")
        (self.root / "tests").mkdir()
        (self.root / "tests" / "test_login.py").write_text("def test_req_001_login(): pass", encoding="utf-8")
        (self.root / "tests" / "test_notes.md").write_text("Related to REQ-001", encoding="utf-8")
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "Valid credentials open dashboard")
        self.approve("G1")
        self.assertEqual(self.run_cli("task", "add", "--title", "Login", "--req", "REQ-001"), 0, self.err)
        self.assertEqual(self.run_cli("cr", "add", "--title", "Export", "--requester", "Pat",
                                     "--reason", "Support audits", "--req", "REQ-001", "--req", "req-009"), 0, self.err)
        self.assertEqual(self.run_cli("cr", "impact", "CR-007"), 0, self.err)
        impact = json.loads(self.out)
        self.assertEqual(impact["requirements"]["REQ-009"], {"status": "not-registered"})
        self.assertEqual(impact["tasks_by_status"]["todo"], ["T-001"])
        self.assertEqual(impact["candidate_tests"], ["tests/test_login.py", "tests/test_notes.md"])
        self.assertEqual(impact["candidate_adrs"], ["docs/adr/ADR-001.md"])
        self.assertEqual(impact["candidate_documents"], ["docs/design/architecture.md"])

    def test_req_053_impact_reports_evidence_and_rejects_escaping_paths_read_only(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Impact analysis"), 0, self.err)
        self.approve("G1")
        self.assertEqual(
            self.run_cli("cr", "add", "--title", "Revise impact scope", "--requester", "Pat",
                         "--reason", "Link the affected code", "--req", "REQ-001"),
            0, self.err,
        )
        change = sdlc.Store(self.root).load_all().change_requests[-1]
        cr_id = change["id"]
        cr_document = self.root / change["document"]
        cr_document.parent.mkdir(parents=True, exist_ok=True)
        cr_document.write_text(
            "Reviewed change: REQ-001\nExplicit source: `src/from_cr.py`\n",
            encoding="utf-8",
        )
        self.assertEqual(
            self.run_cli("cr", "triage", cr_id, "--by", "BA", "--priority", "high", "--urgency", "normal"),
            0, self.err,
        )
        self.assertEqual(
            self.human("cr", "approve", cr_id, "--by", "Pat", typed=f"APPROVE {cr_id}"),
            0, self.err,
        )
        state_dir = self.root / ".sdlc"
        state_before = {path.name: path.read_bytes() for path in state_dir.iterdir() if path.is_file()}

        self.assertEqual(self.run_cli("cr", "impact", cr_id), 0, self.err)
        no_evidence = json.loads(self.out)
        self.assertEqual(no_evidence["candidate_code"], [])
        self.assertTrue(any("--path" in item for item in no_evidence["missing_evidence"]))
        self.assertTrue(any("missing repository file" in item for item in no_evidence["missing_evidence"]))
        self.assertEqual(no_evidence["owner_confirmed_impact"], [])

        source = self.root / "src" / "module.py"
        source.parent.mkdir()
        source.write_text("# REQ-001 implementation\nraise RuntimeError('must not execute')\n", encoding="utf-8")
        from_cr = self.root / "src" / "from_cr.py"
        from_cr.write_text("def referenced_by_change(): pass\n", encoding="utf-8")
        test = self.root / "tests" / "test_module.py"
        test.parent.mkdir()
        test.write_text("def test_req_001_behavior(): pass\n", encoding="utf-8")
        explicit = self.root / "src" / "explicit.py"
        explicit.write_text("def helper(): pass\n", encoding="utf-8")
        vendor = self.root / "vendor" / "generated.py"
        vendor.parent.mkdir()
        vendor.write_text("# REQ-001 generated dependency\n", encoding="utf-8")
        source_before = {path: path.read_bytes() for path in (source, from_cr, test, explicit, vendor)}

        self.assertEqual(self.run_cli("cr", "impact", cr_id, "--path", "src/explicit.py"), 0, self.err)
        impact = json.loads(self.out)
        self.assertEqual(impact["candidate_code"], ["src/explicit.py", "src/from_cr.py", "src/module.py"])
        self.assertEqual(impact["candidate_tests"], ["tests/test_module.py"])
        self.assertIn(
            {"kind": "requirement-reference", "reference": "REQ-001", "source": "src/module.py:1"},
            impact["candidate_evidence"]["src/module.py"],
        )
        self.assertEqual(
            impact["candidate_evidence"]["src/explicit.py"],
            [{"kind": "explicit-path", "reference": "src/explicit.py", "source": "--path"}],
        )
        self.assertIn(
            {"kind": "change-request-path", "reference": "src/from_cr.py",
             "source": "docs/requirements/changes/CR-001.md:2"},
            impact["candidate_evidence"]["src/from_cr.py"],
        )
        self.assertTrue(impact["unresolved_scope"])
        self.assertTrue(impact["risks"])
        self.assertEqual(impact["missing_evidence"], [])
        self.assertNotIn("vendor/generated.py", impact["candidate_code"])

        self.assertEqual(self.run_cli("cr", "impact", cr_id, "--path", "../outside.py"), 2)
        self.assertIn("parent traversal", self.err)
        state_after = {path.name: path.read_bytes() for path in state_dir.iterdir() if path.is_file()}
        self.assertEqual(state_after, state_before)
        self.assertEqual({path: path.read_bytes() for path in source_before}, source_before)

    def test_req_049_assessment_reuses_only_unchanged_evidence_and_keeps_order(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli("task", "add", "--type", "doc", "--title", "Document delivery"), 0)
        self.approve("G2")
        self.approve("G3")
        cr_id = self.approve_change("REQ-001")
        flags = ("cr", "impact", cr_id, "--rationale", "Reviewed scope and risks with the owner.")
        all_unchanged = (*flags, "--gate-impact", "G1", "unchanged", "--gate-impact", "G2", "unchanged",
                         "--gate-impact", "G3", "unchanged")
        self.assertEqual(self.run_cli(*all_unchanged), 0, self.err)
        self.assertEqual(json.loads(self.out)["gate_assessment"]["request_order"], [])

        (self.root / "docs" / "G2.md").write_text("new architecture\n", encoding="utf-8")
        state = self.root / ".sdlc"
        before = {path.name: path.read_bytes() for path in state.iterdir() if path.is_file()}
        self.assertEqual(self.run_cli(*flags, "--gate-impact", "G3", "affected",
                                      "--gate-impact", "G2", "unchanged"), 0, self.err)
        assessment = json.loads(self.out)["gate_assessment"]
        self.assertEqual(assessment["request_order"], ["G1", "G2", "G3"])
        self.assertIn("unknown", assessment["gates"]["G1"]["reason"])
        self.assertIn("artifact changed", assessment["gates"]["G2"]["reason"])
        self.assertIn("G4", assessment["release"])
        self.assertEqual(before, {path.name: path.read_bytes() for path in state.iterdir() if path.is_file()})

        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--cr", cr_id, "--title", "New scope"),
                         0, self.err)
        self.assertEqual(self.run_cli(*all_unchanged), 0, self.err)
        self.assertIn("live requirements differ", json.loads(self.out)["gate_assessment"]["gates"]["G1"]["reason"])

    def test_req_049_assessment_rejects_unapproved_change_and_invalid_gate(self):
        self.assertEqual(self.run_cli("cr", "add", "--title", "Proposed", "--requester", "Pat",
                                      "--reason", "Change policy", "--req", "REQ-001"), 0, self.err)
        args = ("cr", "impact", "CR-001", "--rationale", "Reviewed the risks.")
        self.assertEqual(self.run_cli(*args), 2)
        self.assertIn("human-approved", self.err)
        self.assertEqual(self.run_cli(*args, "--gate-impact", "G4", "unchanged"), 2)
        self.assertIn("only to G1, G2 and G3", self.err)

    def test_req_049_req_050_gate_reuse_rejects_tampered_baseline_snapshot(self):
        self.approve_planning_fixture()
        cr_id = self.approve_change("REQ-001")
        args = ("cr", "impact", cr_id, "--gate-impact", "G1", "unchanged",
                "--rationale", "No requirements or risk changes identified.")
        self.assertEqual(self.run_cli(*args), 0, self.err)
        decision = json.loads(self.out)["gate_assessment"]["gates"]["G1"]
        self.assertEqual(decision["decision"], "reuse")

        snapshot = self.root / "docs" / "requirements" / "baselines" / "BL-001" / "files" / "docs" / "G1.md"
        snapshot.write_text("Changed snapshot\n", encoding="utf-8")
        self.assertEqual(self.run_cli(*args), 0, self.err)
        decision = json.loads(self.out)["gate_assessment"]["gates"]["G1"]
        self.assertEqual(decision["decision"], "request")
        self.assertIn("snapshot file changed", decision["reason"])

    def test_req_049_gate_evidence_packet_is_deterministic_and_read_only(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Review evidence packet"), 0, self.err)
        self.assertEqual(
            self.run_cli(
                "discussion", "question", "add",
                "--text", "Which release evidence should be attached?",
                "--req", "REQ-001",
                "--source", "T-249 test",
                "--owner", "Project owner",
                "--non-blocking",
                "--default", "Attach the current evidence packet",
            ),
            0,
            self.err,
        )
        evidence = self.root / "docs" / "evidence.md"
        evidence.write_text("Reviewed source.\n", encoding="utf-8")
        store = sdlc.Store(self.root).load_all()
        store.gate("G1").update(
            artifacts=["docs/evidence.md"],
            artifact_hashes={"docs/evidence.md": "0" * 64},
        )
        store._save("project.json", store.project)
        sdlc.record_pending_sync(
            store,
            repository="example/framework",
            project="example/5",
            checkpoint="batch-complete",
            decision="declined",
            action_ids=["a" * 64],
            records_sha256="b" * 64,
        )
        state_dir = self.root / ".sdlc"
        state_before = {
            path.name: path.read_bytes()
            for path in state_dir.iterdir()
            if path.is_file()
        }

        with mock.patch.object(sdlc.subprocess, "run") as run:
            self.assertEqual(self.run_cli("gate", "evidence", "G4"), 0, self.err)
            first_output = self.out
            packet_relative = next(
                line.split(": ", 1)[1]
                for line in first_output.splitlines()
                if line.startswith("Packet: ")
            )
            packet = self.root / packet_relative
            first_packet = packet.read_bytes()
            packet_hash = hashlib.sha256(first_packet).hexdigest()
            self.assertEqual(packet.parent.name, "gate-evidence")
            self.assertTrue(packet.name.startswith("G4-"))
            self.assertIn(f"Packet SHA-256: {packet_hash}", first_output)
            self.assertEqual(self.run_cli("gate", "evidence", "G4"), 0, self.err)
            self.assertEqual(packet.read_bytes(), first_packet)
            run.assert_not_called()

        packet_text = first_packet.decode("utf-8")
        self.assertIn("Which release evidence should be attached?", packet_text)
        self.assertIn("declined", packet_text)
        self.assertIn("stale", packet_text)
        self.assertIn("docs/evidence.md", packet_text)
        self.assertIn("verification commands", packet_text)
        self.assertIn("missing", packet_text)
        self.assertEqual(
            state_before,
            {
                path.name: path.read_bytes()
                for path in state_dir.iterdir()
                if path.is_file()
            },
        )

    def test_req_049_gate_evidence_distinguishes_verification_states(self):
        store = sdlc.Store(self.root).load_all()
        results = {
            "current": "passed",
            "stale": "passed",
            "failed": "failed",
            "skipped": "skipped",
            "unsupported": "unsupported",
        }
        events = [
            {
                "event": "verification-run",
                "name": name,
                "stage": "release",
                "result": result,
                "exit_code": 0 if result == "passed" else 1,
                "duration_ms": 10,
                "at": "2026-12-22T00:00:00+00:00",
            }
            for name, result in results.items()
        ]

        def freshness(_store, evidence):
            if evidence["result"] != "passed":
                return "failed"
            return "stale" if evidence["name"] == "stale" else "current"

        with (
            mock.patch.object(
                sdlc_cli.verification_runner, "load_verification_commands",
                return_value=[{"name": name} for name in (*results, "unrun")],
            ),
            mock.patch.object(sdlc_cli.verification_runner, "select_verification_command", return_value={}),
            mock.patch.object(store, "history", return_value=events),
            mock.patch.object(sdlc_cli.verification_runner, "verification_result_freshness", side_effect=freshness),
        ):
            rows = sdlc.gate_evidence_verification(store)

        release_statuses = {
            row["name"]: row["status"]
            for row in rows
            if row["stage"] == "release"
        }
        self.assertEqual(
            release_statuses,
            {
                "current": "current",
                "failed": "failed",
                "skipped": "skipped",
                "stale": "stale",
                "unrun": "unrun",
                "unsupported": "unsupported",
            },
        )

    def test_req_049_gate_evidence_rejects_output_outside_project(self):
        outside = self.root.parent / f"{self.root.name}-outside"
        self.assertEqual(
            self.run_cli("gate", "evidence", "G4", "--out", str(outside)),
            2,
        )
        self.assertIn("inside the project", self.err)
        self.assertFalse(outside.exists())

    def test_req_049_cycle_time_uses_recorded_intervals_and_reports_overlaps(self):
        store = sdlc.Store(self.root).load_all()
        store.change_requests = [{"id": "CR-001", "title": "Timed change", "status": "approved"}]
        store.tasks = [{"id": "T-001", "change_requests": ["CR-001"]}]
        store.project["deployments"] = [
            {"id": "D-001", "env": "production", "version": "1.0", "baseline_id": "BL-001"}
        ]
        events = [
            {"event": "cr-add", "id": "CR-001", "at": "2026-01-01T00:00:00Z"},
            {"event": "cr-approve", "id": "CR-001", "at": "2026-01-01T01:00:00Z"},
            {"event": "gate-request", "gate": "G4", "at": "2026-01-01T01:30:00Z"},
            {"event": "task-update", "id": "T-001", "status": "in-progress",
             "at": "2026-01-01T01:30:00Z"},
            {"event": "verification-run", "name": "unit-tests", "stage": "focused",
             "task_id": "T-001", "duration_ms": 1800000, "result": "passed",
             "freshness": "current", "at": "2026-01-01T02:30:00Z"},
            {"event": "gate-approve", "gate": "G4", "at": "2026-01-01T02:30:00Z"},
            {"event": "task-update", "id": "T-001", "status": "review",
             "at": "2026-01-01T03:00:00Z"},
            {"event": "task-update", "id": "T-001", "status": "done",
             "at": "2026-01-01T04:00:00Z"},
            {"event": "deploy-request", "id": "D-001", "at": "2026-01-01T04:05:00Z"},
            {"event": "deploy-approve", "id": "D-001", "at": "2026-01-01T04:15:00Z"},
            {"event": "issues-sync", "checkpoint": "batch-complete",
             "action_ids": ["a" * 64], "at": "2026-01-01T04:20:00Z"},
            {"event": "deploy-record", "id": "D-001", "result": "succeeded",
             "at": "2026-01-01T05:00:00Z"},
        ]
        ci_record = {
            "id": "CI-001",
            "kind": "test",
            "provenance_status": "unverified",
            "source_reported_result": "passed",
            "recorded_at": "2026-01-01T02:25:00Z",
            "crs": ["CR-001"],
            "tasks": ["T-001"],
            "deployments": [],
        }
        with (
            mock.patch.object(store, "history", return_value=events),
            mock.patch.object(
                sdlc_cli.baseline_records, "load_baseline",
                return_value=({"change_requests": [{"id": "CR-001"}]}, []),
            ),
            mock.patch.object(sdlc_cli.verification_runner, "load_external_evidence", return_value=[ci_record]),
        ):
            report = sdlc.cycle_time_report_data(store, "CR-001")

        self.assertEqual(report["end_to_end"]["duration_seconds"], 14400.0)
        self.assertEqual(report["implementation"][0]["duration_seconds"], 5400.0)
        self.assertEqual(report["verification"][0]["duration_seconds"], 1800.0)
        self.assertEqual(report["release_intervals"][0]["duration_seconds"], 9000.0)
        waits = {interval["label"]: interval["duration_seconds"] for interval in report["human_waits"]}
        self.assertEqual(waits["CR-001 submission to approval"], 3600.0)
        self.assertEqual(waits["G4 request to approval"], 3600.0)
        self.assertEqual(waits["T-001 review to completion"], 3600.0)
        self.assertEqual(waits["D-001 deployment request to approval"], 600.0)
        self.assertEqual(report["sync_events"][0]["at"], "2026-01-01T04:20:00+00:00")
        self.assertNotIn("duration_seconds", report["ci_evidence"][0])
        self.assertTrue(report["overlaps"])
        rendered = sdlc.cycle_time_report_markdown(report)
        self.assertIn("unavailable |", rendered)
        self.assertIn("Overlapping intervals are shown separately and are never added together.", rendered)

    def test_req_049_cycle_time_surfaces_missing_events_and_does_not_mutate_tracker(self):
        store = sdlc.Store(self.root).load_all()
        store._save(
            sdlc.CR_FILENAME,
            [{"id": "CR-001", "title": "Timed change", "status": "approved",
              "decided_at": "2026-01-01T01:00:00+00:00"}],
        )
        state_dir = self.root / ".sdlc"
        state_before = {
            path.name: path.read_bytes()
            for path in state_dir.iterdir()
            if path.is_file()
        }
        report_path = self.root / "docs" / "pm" / "cycle-time-CR-001.md"

        self.assertEqual(self.run_cli("cr", "timing", "CR-001"), 0, self.err)
        self.assertTrue(report_path.is_file())
        report_text = report_path.read_text(encoding="utf-8")
        self.assertIn("CR approval timestamp: unavailable", report_text)
        self.assertIn("no CR approval event is recorded", report_text)
        self.assertIn("unavailable", report_text)

        with mock.patch.object(
            sdlc.Store,
            "history",
            return_value=[{"event": "cr-approve", "id": "CR-001", "at": "invalid"}],
        ):
            self.assertEqual(
                self.run_cli("cr", "timing", "CR-001", "--out", "docs/pm/cycle-time-missing-at.md"),
                0,
                self.err,
            )
        missing_timestamp = (
            self.root / "docs" / "pm" / "cycle-time-missing-at.md"
        ).read_text(encoding="utf-8")
        self.assertIn("CR approval timestamp: unavailable", missing_timestamp)
        self.assertIn("timestamp is missing or invalid", missing_timestamp)

        self.assertEqual(
            state_before,
            {
                path.name: path.read_bytes()
                for path in state_dir.iterdir()
                if path.is_file()
            },
        )

        outside = self.root.parent / f"{self.root.name}-cycle-time-outside.md"
        self.assertEqual(
            self.run_cli("cr", "timing", "CR-001", "--out", str(outside)),
            2,
        )
        self.assertIn("inside the project", self.err)
        self.assertFalse(outside.exists())

    def test_req_049_051_timing_refuses_ambiguous_approval_and_reversed_intervals(self):
        store = sdlc.Store(self.root).load_all()
        store.change_requests = [{"id": "CR-001", "title": "Timed change", "status": "approved"}]
        events = [
            {"event": "cr-add", "id": "CR-001", "at": "2026-01-01T00:00:00Z"},
            {"event": "cr-approve", "id": "CR-001", "at": "2026-01-01T01:00:00Z"},
            {"event": "cr-approve", "id": "CR-001", "at": "2026-01-01T02:00:00Z"},
        ]
        with mock.patch.object(store, "history", return_value=events):
            report = sdlc.cycle_time_report_data(store, "CR-001")

        self.assertIsNone(report["approval_at"])
        self.assertEqual(report["end_to_end"]["status"], "unavailable")
        self.assertIsNone(report["end_to_end"]["duration_seconds"])
        self.assertTrue(any("multiple CR approval events" in item for item in report["missing"]))

        missing = []
        reversed_interval = sdlc.cycle_time_interval(
            "reversed interval",
            "test",
            {"at": "2026-01-01T02:00:00Z"},
            {"at": "2026-01-01T01:00:00Z"},
            missing,
        )
        self.assertEqual(reversed_interval["status"], "invalid-order")
        self.assertIsNone(reversed_interval["duration_seconds"])
        self.assertTrue(any("precedes its start timestamp" in item for item in missing))

    def test_req_052_registry_round_trip_is_platform_specific_and_does_not_execute(self):
        registry = self.root / ".sdlc" / "verification-commands.json"
        self.assertEqual(self.run_cli("verify", "list"), 0, self.err)
        self.assertEqual(json.loads(self.out)["commands"], [])
        self.assertFalse(registry.exists())
        flags = ("verify", "add", "unit-tests", "--kind", "test",
                 "--argv", "windows", '["python","missing script.py"]',
                 "--argv", "linux", '["python3","different script.py"]', "--env", "TEST_MODE")
        with mock.patch.object(sdlc.subprocess, "run") as run:
            self.assertEqual(self.run_cli(*flags), 0, self.err)
            self.assertEqual(self.run_cli("verify", "list"), 0, self.err)
            run.assert_not_called()
        saved = json.loads(self.out)["commands"][0]
        self.assertEqual(saved["timeout_seconds"], 600)
        self.assertEqual(saved["effects"], ["unknown"])
        self.assertEqual(saved["platforms"]["windows"]["argv"], ["python", "missing script.py"])
        self.assertEqual(saved["environment"], ["TEST_MODE"])
        before = registry.read_bytes()
        self.assertEqual(self.run_cli(*flags), 2)
        self.assertEqual(registry.read_bytes(), before)
        self.assertEqual(self.run_cli("verify", "remove", "unit-tests"), 0, self.err)
        self.assertEqual(json.loads(registry.read_bytes())["commands"], [])

    def test_req_054_external_evidence_registry_round_trip_records_metadata_only(self):
        registry = self.root / ".sdlc" / "external-evidence.json"
        self.assertEqual(self.run_cli("evidence", "list"), 0, self.err)
        self.assertEqual(json.loads(self.out), {"version": 1, "entries": []})
        self.assertFalse(registry.exists())

        self.assertEqual(self.run_cli("req", "add", "--title", "Record CI evidence"), 0, self.err)
        self.approve("G1")
        self.assertEqual(
            self.run_cli("task", "add", "--title", "Verify evidence reference", "--type", "test",
                         "--req", "REQ-001"),
            0, self.err,
        )
        self.assertEqual(
            self.run_cli("cr", "add", "--title", "Track evidence", "--requester", "Pat",
                         "--reason", "Link existing CI evidence", "--req", "REQ-001"),
            0, self.err,
        )
        flags = (
            "evidence", "add", "--kind", "test", "--source", "GitHub Actions",
            "--url", "https://ci.example.invalid/runs/42", "--source-revision", "abc1234",
            "--provenance-status", "unverified", "--recorded-by", "Pat", "--run-id", "42",
            "--source-result", "passed", "--cr", "CR-001", "--task", "T-001",
        )
        with mock.patch.object(sdlc.subprocess, "run") as run:
            self.assertEqual(self.run_cli(*flags), 0, self.err)
            self.assertEqual(self.run_cli("evidence", "list"), 0, self.err)
            run.assert_not_called()

        saved = json.loads(registry.read_text(encoding="utf-8"))
        self.assertEqual(saved["version"], 1)
        self.assertEqual(len(saved["entries"]), 1)
        entry = saved["entries"][0]
        self.assertEqual(entry["id"], "EV-001")
        self.assertEqual(entry["source_revision"], "abc1234")
        self.assertEqual(entry["source_reported_result"], "passed")
        self.assertEqual(entry["provenance_status"], "unverified")
        self.assertEqual(entry["crs"], ["CR-001"])
        self.assertEqual(entry["tasks"], ["T-001"])
        before = registry.read_bytes()
        unsafe_url = list(flags)
        url_index = unsafe_url.index("--url") + 1
        unsafe_url[url_index] = "https://ci.example.invalid/runs/42?access_token=placeholder"
        self.assertEqual(self.run_cli(*unsafe_url), 2)
        self.assertIn("credential-like query parameters", self.err)
        self.assertEqual(registry.read_bytes(), before)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_054_evidence_revisions_and_provenance_are_not_framework_results(self):
        registry = self.root / ".sdlc" / "external-evidence.json"
        common = ("evidence", "add", "--kind", "test", "--source", "External CI",
                  "--recorded-by", "Pat")
        observed = (
            *common, "--url", "https://ci.example.invalid/runs/1", "--source-revision", "commit-111",
            "--provenance-status", "observed", "--source-result", "passed",
        )
        unverified = (
            *common, "--url", "https://ci.example.invalid/runs/2", "--source-revision", "commit-222",
            "--provenance-status", "unverified", "--source-result", "passed",
        )
        self.assertEqual(self.run_cli(*observed), 0, self.err)
        self.assertEqual(self.run_cli(*unverified), 0, self.err)
        self.assertEqual(self.run_cli("evidence", "list"), 0, self.err)
        entries = json.loads(self.out)["entries"]
        self.assertEqual([entry["id"] for entry in entries], ["EV-001", "EV-002"])
        self.assertEqual([entry["source_revision"] for entry in entries], ["commit-111", "commit-222"])
        self.assertEqual([entry["provenance_status"] for entry in entries], ["observed", "unverified"])
        self.assertEqual([entry["source_reported_result"] for entry in entries], ["passed", "passed"])
        self.assertTrue(all("framework_verified" not in entry for entry in entries))

        before = registry.read_bytes()
        invalid_revision = (*common, "--url", "https://ci.example.invalid/runs/3",
                            "--source-revision", "", "--provenance-status", "unverified")
        self.assertEqual(self.run_cli(*invalid_revision), 2)
        self.assertIn("source revision must be non-empty text", self.err)
        self.assertEqual(registry.read_bytes(), before)

        malformed = json.loads(before)
        malformed["entries"][0]["provenance_status"] = "verified"
        registry.write_text(json.dumps(malformed), encoding="utf-8")
        tampered = registry.read_bytes()
        self.assertEqual(self.run_cli("evidence", "list"), 2)
        self.assertIn("observed or unverified", self.err)
        self.assertEqual(registry.read_bytes(), tampered)

    def test_req_052_rejects_invalid_entries_without_overwriting_registry(self):
        registry = self.root / ".sdlc" / "verification-commands.json"
        base = ("verify", "add", "unit-tests", "--kind", "test")
        for flags, expected in [
            (("--argv", "linux", "[]"), "non-empty array"),
            (("--argv", "linux", '["python"]', "--timeout", "3601"), "1 to 3600"),
            (("--argv", "linux", '["python"]', "--cwd", ".."), "parent traversal"),
            (("--argv", "linux", '["python"]', "--env", "SECRET=value"), "names, not values"),
        ]:
            with self.subTest(flags=flags):
                self.assertEqual(self.run_cli(*base, *flags), 2)
                self.assertIn(expected, self.err)
                self.assertFalse(registry.exists())
        malformed = b'{"version":1,"commands":[{"name":"bad"}]}\n'
        registry.write_bytes(malformed)
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("bad: verification kind", self.out)
        self.assertEqual(self.run_cli(*base, "--argv", "linux", '["python"]'), 2)
        self.assertEqual(registry.read_bytes(), malformed)

    def test_req_051_authorization_is_exact_session_local_and_fresh_for_effects(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        base = ("verify", "add", "unit-tests", "--kind", "test", "--argv", platform, '["python"]')
        self.assertEqual(self.run_cli(*base, "--no-effects"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        authorized: set[str] = set()
        with mock.patch.object(sdlc_cli.seams, "confirm_human") as consent, redirect_stdout(io.StringIO()):
            first = sdlc.authorize_verification_command(store, "unit-tests", authorized)
            consent.assert_called_once_with(f"RUN unit-tests {first['fingerprint']}")
            sdlc.authorize_verification_command(store, "unit-tests", authorized)
            self.assertEqual(consent.call_count, 1)
            sdlc.authorize_verification_command(store, "unit-tests", set())
            self.assertEqual(consent.call_count, 2)
            self.assertEqual(self.run_cli("verify", "remove", "unit-tests"), 0, self.err)
            self.assertEqual(self.run_cli(*base), 0, self.err)
            second = sdlc.authorize_verification_command(store, "unit-tests", authorized)
            self.assertNotEqual(first["fingerprint"], second["fingerprint"])
            sdlc.authorize_verification_command(store, "unit-tests", authorized)
            self.assertEqual(consent.call_count, 4)

    def test_req_052_configuration_change_during_prompt_invalidates_authorization(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        base = ("verify", "add", "unit-tests", "--kind", "test", "--argv", platform, '["python"]')
        self.assertEqual(self.run_cli(*base), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        authorized: set[str] = set()

        def change_config(_expected):
            self.assertEqual(self.run_cli("verify", "remove", "unit-tests"), 0, self.err)
            self.assertEqual(self.run_cli(*base, "--timeout", "1"), 0, self.err)

        with mock.patch.object(sdlc_cli.seams, "confirm_human", side_effect=change_config), redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(sdlc.SdlcError, "changed during authorization"):
                sdlc.authorize_verification_command(store, "unit-tests", authorized)
        self.assertEqual(authorized, set())

    def test_req_052_runner_requires_interactive_consent_and_records_only_safe_evidence(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        marker = "FIXTURE_STDOUT_NOT_EVIDENCE"
        script = f"import sys; print({marker!r}); print({marker!r}, file=sys.stderr)"
        self.assertEqual(self.run_cli("verify", "add", "fixture", "--kind", "test", "--argv", platform,
                                      json.dumps([sys.executable, "-c", script]), "--no-effects"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        fingerprint = sdlc.select_verification_command(store, "fixture")["fingerprint"]
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("verify", "run", "fixture"), 2)
        self.assertFalse(any(e["event"] == "verification-run" for e in store.history()))
        self.assertEqual(self.human("verify", "run", "fixture", typed=f"RUN fixture {fingerprint}"), 0, self.err)
        evidence = store.history()[-1]
        self.assertEqual((evidence["event"], evidence["result"], evidence["exit_code"]),
                         ("verification-run", "passed", 0))
        self.assertEqual(evidence["fingerprint"], fingerprint)
        self.assertNotIn(marker, json.dumps(evidence))

    def test_req_051_focused_checks_remain_available_without_candidate_revision(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "focused-check", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        command = sdlc.select_verification_command(store, "focused-check")
        input_fingerprint = "b" * 64
        with mock.patch.object(
            sdlc_cli.verification_runner, "verification_candidate_binding", return_value=(None, input_fingerprint)
        ):
            self.assertEqual(self.human(
                "verify", "run", "focused-check",
                typed=f"RUN focused-check {command['fingerprint']}",
            ), 0, self.err)
        result = next(
            event for event in reversed(sdlc.Store(self.root).load_all().history())
            if event["event"] == "verification-run"
        )
        self.assertEqual(
            (result["result"], result["stage"], result["freshness"], result["candidate_revision"]),
            ("passed", "focused", "focused", None),
        )

        with mock.patch.object(
            sdlc_cli.verification_runner, "verification_candidate_binding", return_value=(None, input_fingerprint)
        ):
            self.assertEqual(self.human(
                "verify", "run", "focused-check", "--stage", "release",
                typed=f"RUN focused-check {command['fingerprint']}",
            ), 2)
        self.assertIn("requires a Git candidate revision", self.err)
        results = [
            event for event in sdlc.Store(self.root).load_all().history()
            if event["event"] == "verification-run"
        ]
        self.assertEqual(len(results), 1)

    def test_req_051_release_verification_binds_command_candidate_and_inputs(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "release-check", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        command = sdlc.select_verification_command(store, "release-check")
        revision = "a" * 40
        input_fingerprint = "b" * 64
        binding = (revision, input_fingerprint)
        with mock.patch.object(sdlc_cli.verification_runner, "verification_candidate_binding", return_value=binding):
            self.assertEqual(self.human(
                "verify", "run", "release-check", "--stage", "release",
                typed=f"RUN release-check {command['fingerprint']}",
            ), 0, self.err)
        result = next(
            event for event in reversed(sdlc.Store(self.root).load_all().history())
            if event["event"] == "verification-run"
        )
        self.assertEqual(
            (
                result["result"], result["stage"], result["freshness"],
                result["candidate_revision"], result["relevant_input_fingerprint"],
                result["fingerprint"],
            ),
            ("passed", "release", "current", revision, input_fingerprint, command["fingerprint"]),
        )
        with mock.patch.object(sdlc_cli.verification_runner, "verification_candidate_binding", return_value=binding):
            self.assertEqual(sdlc.verification_result_freshness(store, result), "current")
        with mock.patch.object(
            sdlc_cli.verification_runner, "verification_candidate_binding",
            return_value=("c" * 40, input_fingerprint),
        ):
            self.assertEqual(sdlc.verification_result_freshness(store, result), "stale")
        with mock.patch.object(
            sdlc_cli.verification_runner, "verification_candidate_binding",
            return_value=(revision, "d" * 64),
        ):
            self.assertEqual(sdlc.verification_result_freshness(store, result), "stale")
        with mock.patch.object(
            sdlc_cli.verification_runner, "select_verification_command",
            return_value={**command, "fingerprint": "e" * 64},
        ):
            self.assertEqual(sdlc.verification_result_freshness(store, result), "stale")

        with mock.patch.object(
            sdlc_cli.verification_runner, "verification_candidate_binding",
            side_effect=[binding, (revision, "f" * 64)],
        ):
            self.assertEqual(self.human(
                "verify", "run", "release-check", "--stage", "release",
                typed=f"RUN release-check {command['fingerprint']}",
            ), 1)
        stale_result = next(
            event for event in reversed(sdlc.Store(self.root).load_all().history())
            if event["event"] == "verification-run"
        )
        self.assertEqual((stale_result["result"], stale_result["freshness"]), ("stale-input", "stale"))
        self.assertIn("rerun against the current candidate", self.out)

    def test_req_051_candidate_inputs_exclude_tracker_state_but_detect_product_changes(self):
        baseline = sdlc.verification_tree_fingerprint(
            self.root, repository=True, candidate_inputs=True
        )
        store = sdlc.Store(self.root).load_all()
        store.log("task-update", task_id="T-001", status="review")
        self.assertEqual(
            sdlc.verification_tree_fingerprint(
                self.root, repository=True, candidate_inputs=True
            ),
            baseline,
        )
        (self.root / "candidate.py").write_text(
            "# Changed product inputs\n", encoding="utf-8"
        )
        self.assertNotEqual(
            sdlc.verification_tree_fingerprint(
                self.root, repository=True, candidate_inputs=True
            ),
            baseline,
        )

    def test_req_051_candidate_revision_uses_local_git_head(self):
        revision = "a" * 40
        completed = subprocess.CompletedProcess(["git"], 0, stdout=f"{revision}\n", stderr="")
        with mock.patch.object(sdlc.subprocess, "run", return_value=completed) as run:
            self.assertEqual(sdlc.verification_candidate_revision(self.root), revision)
        self.assertEqual(
            run.call_args.args[0],
            ["git", "-C", str(self.root.resolve()), "rev-parse", "--verify", "HEAD"],
        )
        self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_req_052_verification_grant_runs_only_through_isolated_backend(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        command = sdlc.select_verification_command(sdlc.Store(self.root).load_all(), "unit-tests")
        input_fingerprint = "c" * 64
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:00:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value=input_fingerprint):
            self.assertEqual(self.human(
                "autonomy", "grant-verify", "--by", "Pat",
                "--command-fingerprint", command["fingerprint"],
                "--input-fingerprint", input_fingerprint, "--session", "work-1",
                "--expires-at", "2030-01-01T02:00:00Z",
                typed="AUTONOMY GRANT-VERIFY AG-001",
            ), 0, self.err)

        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:30:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value=input_fingerprint), \
                mock.patch.object(
                    sdlc_cli.verification_runner, "run_windows_sandbox", return_value=("passed", 0, 17)
                ) as sandbox, mock.patch.object(sdlc_cli.seams, "confirm_human") as consent:
            self.assertEqual(self.run_cli(
                "verify", "run", "unit-tests", "--grant", "AG-001", "--session", "work-1"
            ), 0, self.err)
            consent.assert_not_called()
            sandbox.assert_called_once()
            self.assertEqual(
                sandbox.call_args.args[1:],
                (command, "AG-001", "work-1", input_fingerprint),
            )
        events = sdlc.Store(self.root).load_all().history()
        result = next(event for event in reversed(events) if event["event"] == "verification-run")
        use = next(event for event in reversed(events) if event["event"] == "autonomy-grant-use")
        self.assertEqual((result["result"], result["isolation"]), ("passed", "windows-sandbox"))
        self.assertEqual((use["outcome"], use["runner"]), ("applied", "windows-sandbox"))

    def test_req_052_fingerprint_command_reports_both_scopes_and_fails_closed(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        command = sdlc.select_verification_command(sdlc.Store(self.root).load_all(), "unit-tests")
        input_fingerprint = "c" * 64
        with mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value=input_fingerprint):
            self.assertEqual(self.run_cli("verify", "fingerprint", "unit-tests"), 0, self.err)
            self.assertEqual(json.loads(self.out), {
                "name": "unit-tests",
                "command_fingerprint": command["fingerprint"],
                "input_fingerprint": input_fingerprint,
                "runner": "windows-sandbox",
            })
        with mock.patch.object(
            sdlc_cli.verification_runner, "windows_sandbox_reason", return_value="Windows Sandbox is unavailable."
        ):
            self.assertEqual(self.run_cli("verify", "fingerprint", "unit-tests"), 2)
            self.assertIn("Continue with per-run consent", self.err)

    def test_req_052_trusted_input_fingerprint_tracks_product_files_not_volatile_state(self):
        baseline = sdlc.verification_tree_fingerprint(self.root, repository=True)
        store = sdlc.Store(self.root).load_all()
        store.log("verification-run", name="fixture", result="passed")
        store.log("autonomy-grant-use", grant_id="AG-001", outcome="applied")
        (self.root / ".git").mkdir()
        (self.root / ".git" / "config").write_text("git metadata\n", encoding="utf-8")
        cache = self.root / ".sdlc" / "cache" / "apicm"
        cache.mkdir(parents=True)
        (cache / "index.sqlite").write_bytes(b"cache")
        (self.root / ".sdlc" / "autonomy.json").write_text("volatile grant state\n", encoding="utf-8")
        self.assertEqual(sdlc.verification_tree_fingerprint(self.root, repository=True), baseline)

        (self.root / "empty-input").mkdir()
        self.assertNotEqual(sdlc.verification_tree_fingerprint(self.root, repository=True), baseline)
        (self.root / "requirements" / "spec.md").write_text("# Changed inputs\n", encoding="utf-8")
        self.assertNotEqual(sdlc.verification_tree_fingerprint(self.root, repository=True), baseline)

    def test_req_052_effectful_command_cannot_receive_reusable_grant(self):
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "verify", "add", "network-tests", "--kind", "test", "--argv", "windows",
            json.dumps([sys.executable, "-c", "pass"]), "--effect", "network",
        ), 0, self.err)
        with mock.patch.object(sdlc.sys, "platform", "win32"), \
                mock.patch.object(sdlc.shutil, "which", return_value=r"C:\Windows\WindowsSandbox.exe"), \
                mock.patch.object(sdlc_cli.seams, "confirm_human") as consent:
            command = sdlc.select_verification_command(sdlc.Store(self.root).load_all(), "network-tests")
            self.assertNotEqual(self.run_cli(
                "autonomy", "grant-verify", "--by", "Pat",
                "--command-fingerprint", command["fingerprint"],
                "--input-fingerprint", "c" * 64, "--session", "work-1",
                "--expires-at", "2030-01-01T02:00:00Z",
            ), 0)
            self.assertIn("Commands with declared or unknown effects", self.err)
            consent.assert_not_called()
        state = json.loads((self.root / ".sdlc" / "autonomy.json").read_text(encoding="utf-8"))
        self.assertEqual(state["grants"], [])

    def test_req_052_sandbox_rejects_python_runtime_outside_protected_directories(self):
        command = {"effects": [], "environment": []}
        with tempfile.TemporaryDirectory() as host_root:
            host = Path(host_root).resolve()
            program_files = host / "Program Files"
            profile = host / "Users" / "Owner"
            executable = program_files / "Python" / "python.exe"
            runtime = profile / "AppData" / "Local" / "Python"
            windows = host / "Windows"
            with mock.patch.object(sdlc.sys, "platform", "win32"), \
                    mock.patch.object(sdlc.sys, "executable", str(executable)), \
                    mock.patch.object(sdlc.sys, "base_prefix", str(runtime)), \
                    mock.patch.dict(os.environ, {
                        "WINDIR": str(windows),
                        "ProgramFiles": str(program_files),
                        "USERPROFILE": str(profile),
                    }, clear=True), \
                    mock.patch.object(sdlc.shutil, "which", return_value=str(windows / "WindowsSandbox.exe")), \
                    mock.patch.object(sdlc_cli.verification_runner, "verification_executable", return_value=executable):
                reason = sdlc.windows_sandbox_reason(sdlc.Store(self.root), command)
        self.assertIn("Python runtime", reason)

    def test_req_052_windows_sandbox_disables_network_and_mounts_repository_read_only(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        command = sdlc.select_verification_command(store, "unit-tests")
        input_fingerprint = "c" * 64

        class FakeProcess:
            def __init__(self):
                self.ended = False

            def poll(self):
                return 0 if self.ended else None

            def terminate(self):
                self.ended = True

            def wait(self, timeout=None):
                self.ended = True
                return 0

            def kill(self):
                self.ended = True

        def start_sandbox(argv, **kwargs):
            configuration = sdlc.ET.parse(argv[1]).getroot()
            self.assertEqual(configuration.findtext("Networking"), "Disable")
            self.assertEqual(configuration.findtext("ClipboardRedirection"), "Disable")
            self.assertEqual(configuration.findtext("PrinterRedirection"), "Disable")
            mappings = {}
            for item in configuration.findall("./MappedFolders/MappedFolder"):
                mappings[item.findtext("SandboxFolder")] = (
                    Path(item.findtext("HostFolder")),
                    item.findtext("ReadOnly"),
                )
            repo_host, repo_readonly = mappings[r"C:\SdlcWork\repo"]
            scratch_host, scratch_readonly = mappings[r"C:\SdlcScratch"]
            control_host, control_readonly = mappings[r"C:\SdlcControl"]
            self.assertTrue(repo_host.is_dir())
            self.assertEqual(repo_readonly, "true")
            self.assertTrue(scratch_host.is_dir())
            self.assertEqual(scratch_readonly, "false")
            self.assertEqual(control_readonly, "false")
            specification = json.loads((control_host / "spec.json").read_text(encoding="utf-8"))
            (control_host / "result.json").write_text(json.dumps({
                "nonce": specification["nonce"], "exit_code": 0, "timed_out": False,
            }), encoding="utf-8")
            return FakeProcess()

        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:30:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value=input_fingerprint), \
                mock.patch.object(sdlc_cli.verification_runner, "_windows_sandbox_executable_mapping", return_value=(r"C:\Python\python.exe", None)), \
                mock.patch.object(sdlc_cli.verification_runner, "select_verification_command", return_value=command), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_grant_reason", return_value=None), \
                mock.patch.object(sdlc.shutil, "which", return_value=r"C:\Windows\WindowsSandbox.exe"), \
                mock.patch.object(sdlc.subprocess, "Popen", side_effect=start_sandbox):
            result, exit_code, _duration = sdlc.run_windows_sandbox(
                store, command, "AG-001", "work-1", input_fingerprint
            )
        self.assertEqual((result, exit_code), ("passed", 0))

    def test_req_052_unavailable_isolation_falls_back_to_per_run_consent(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        command = sdlc.select_verification_command(sdlc.Store(self.root).load_all(), "unit-tests")
        input_fingerprint = "c" * 64
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:00:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value=input_fingerprint):
            self.assertEqual(self.human(
                "autonomy", "grant-verify", "--by", "Pat",
                "--command-fingerprint", command["fingerprint"],
                "--input-fingerprint", input_fingerprint, "--session", "work-1",
                "--expires-at", "2030-01-01T02:00:00Z",
                typed="AUTONOMY GRANT-VERIFY AG-001",
            ), 0, self.err)

        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:30:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value=input_fingerprint), \
                mock.patch.object(
                    sdlc_cli.verification_runner, "run_windows_sandbox",
                    side_effect=sdlc.VerificationIsolationUnavailable("Sandbox failed closed"),
                ) as sandbox, \
                mock.patch.object(
                    sdlc_cli.verification_runner, "verification_candidate_binding", return_value=(None, "d" * 64)
                ), mock.patch.object(
                    sdlc.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)
                ) as run:
            self.assertEqual(self.human(
                "verify", "run", "unit-tests", "--grant", "AG-001", "--session", "work-1",
                typed=f"RUN unit-tests {command['fingerprint']}",
            ), 0, self.err)
            sandbox.assert_called_once()
            run.assert_called_once()
        self.assertIn("Per-run authorization is required", self.out)
        evidence = next(
            event for event in reversed(sdlc.Store(self.root).load_all().history())
            if event["event"] == "verification-run"
        )
        self.assertNotIn("isolation", evidence)

    def test_req_052_input_fingerprint_drift_requires_per_run_consent(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat", typed="AUTONOMY SET-PROFILE balanced"
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "verify", "add", "unit-tests", "--kind", "test", "--argv", platform,
            json.dumps([sys.executable, "-c", "pass"]), "--no-effects",
        ), 0, self.err)
        command = sdlc.select_verification_command(sdlc.Store(self.root).load_all(), "unit-tests")
        input_fingerprint = "c" * 64
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:00:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value=input_fingerprint):
            self.assertEqual(self.human(
                "autonomy", "grant-verify", "--by", "Pat",
                "--command-fingerprint", command["fingerprint"],
                "--input-fingerprint", input_fingerprint, "--session", "work-1",
                "--expires-at", "2030-01-01T02:00:00Z",
                typed="AUTONOMY GRANT-VERIFY AG-001",
            ), 0, self.err)

        with mock.patch.object(sdlc_cli.seams, "now", return_value="2030-01-01T00:30:00+00:00"), \
                mock.patch.object(sdlc_cli.verification_runner, "windows_sandbox_reason", return_value=None), \
                mock.patch.object(sdlc_cli.verification_runner, "verification_input_fingerprint", return_value="d" * 64), \
                mock.patch.object(sdlc_cli.verification_runner, "run_windows_sandbox") as sandbox, \
                mock.patch.object(
                    sdlc_cli.verification_runner, "verification_candidate_binding", return_value=(None, "d" * 64)
                ), \
                mock.patch.object(sdlc.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            self.assertEqual(self.human(
                "verify", "run", "unit-tests", "--grant", "AG-001", "--session", "work-1",
                typed=f"RUN unit-tests {command['fingerprint']}",
            ), 0, self.err)
            sandbox.assert_not_called()
            run.assert_called_once()
        self.assertIn("Trusted verification inputs changed", self.out)

    def test_req_052_runner_distinguishes_failure_timeout_and_unsupported_platform(self):
        platform = "windows" if sys.platform == "win32" else sys.platform
        other = "linux" if platform == "windows" else "windows"
        token = "literal with spaces & symbols"
        fixtures = (
            ("literal", platform, f"import sys; sys.exit(0 if sys.argv[1] == {token!r} else 7)", 10, 0, "passed", 0),
            ("failure", platform, "raise SystemExit(7)", 10, 1, "failed", 7),
            ("timeout", platform, "import time; time.sleep(5)", 1, 1, "timed-out", None),
        )
        store = sdlc.Store(self.root).load_all()
        for name, target, script, timeout, code, result, exit_code in fixtures:
            with self.subTest(name=name):
                self.assertEqual(self.run_cli("verify", "add", name, "--kind", "test", "--argv", target,
                                              json.dumps([sys.executable, "-c", script, token]),
                                              "--timeout", str(timeout)), 0, self.err)
                fingerprint = sdlc.select_verification_command(store, name)["fingerprint"]
                self.assertEqual(self.human("verify", "run", name, typed=f"RUN {name} {fingerprint}"),
                                 code, self.err)
                entry = store.history()[-1]
                self.assertEqual((entry["result"], entry["exit_code"]), (result, exit_code))

        self.assertEqual(self.run_cli("verify", "add", "unsupported", "--kind", "test", "--argv", other,
                                      json.dumps([sys.executable])), 0, self.err)
        before = store.history()
        with mock.patch.object(sdlc_cli.seams, "confirm_human") as consent:
            self.assertEqual(self.run_cli("verify", "run", "unsupported"), 2)
            consent.assert_not_called()
        self.assertIn(f"no verification command configured for {platform}", self.err)
        self.assertEqual(store.history(), before)

    def test_req_049_050_051_052_synthetic_change_to_release(self):
        # All decisions here are simulated in a disposable fixture.
        (self.root / "tests").mkdir()
        suite = self.root / "tests" / "test_product.py"
        product_test = b"import unittest\n\nclass ProductTest(unittest.TestCase):\n    def test_req_001(self):\n        self.assertEqual(len('stock'), 5)\n"
        suite.write_bytes(product_test)
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli("task", "add", "--type", "test", "--title", "Verify product",
                                      "--req", "REQ-001"), 0, self.err)
        self.approve("G2")
        self.approve("G3")
        cr = self.approve_change("REQ-001")
        impact = ("cr", "impact", cr, "--gate-impact", "G1", "affected",
                  "--gate-impact", "G2", "unchanged", "--gate-impact", "G3", "unchanged",
                  "--rationale", "Fixture requirements change; design and plan are unchanged.")
        self.assertEqual(self.run_cli(*impact), 0, self.err)
        report = json.loads(self.out)
        self.assertEqual(report["gate_assessment"]["request_order"], ["G1"])
        self.assertEqual(report["candidate_tests"], ["tests/test_product.py"])
        self.assertEqual(report["tasks_by_status"]["todo"], ["T-001"])
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--cr", cr,
                                      "--acceptance", "Product keeps the stock indicator"), 0, self.err)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 2)
        self.assertIn("paused until G1", self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 0, self.err)
        platform = "windows" if sys.platform == "win32" else sys.platform
        argv = [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"]
        self.assertEqual(self.run_cli("verify", "add", "product", "--kind", "test", "--argv", platform,
                                      json.dumps(argv), "--no-effects"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        digest = sdlc.select_verification_command(store, "product")["fingerprint"]
        self.assertEqual(self.human("verify", "run", "product", typed=f"RUN product {digest}"), 0, self.err)
        self.assertEqual(store.history()[-1]["result"], "passed")
        self.assertEqual(suite.read_bytes(), product_test)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "done", "--evidence",
                                      f"REQ-001: tests/test_product.py; passed; fingerprint {digest}"), 0, self.err)
        self.assertEqual(self.run_cli("phase", "release"), 2)
        self.approve("G4")
        self.assertEqual(self.run_cli("phase", "release"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_036_validate_requires_tier_section_for_new_change_requests(self):
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Deliver the project",
                         "--acceptance", "The project is delivered."),
            0, self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli("cr", "add", "--title", "Add a capability", "--requester", "Pat",
                         "--reason", "Support the project", "--req", "REQ-001"),
            0, self.err,
        )
        cr = sdlc.Store(self.root).load_all().change_requests[0]
        self.assertTrue(cr["verification_tier_required"])
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("CR-001 document is missing a Verification tier section", self.out)

        document = self.root / cr["document"]
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text(
            "# CR-001: Add a capability\n\nThe words Verification tier in body text are not a section.\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("CR-001 document is missing a 'Verification tier' section", self.out)

        document.write_text(
            "# CR-001: Add a capability\n\n```markdown\n## Verification tier\n```\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("CR-001 document is missing a 'Verification tier' section", self.out)

        document.write_text(
            "# CR-001: Add a capability\n\n## Verification tier\n\nT1; automated checks.\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("Verification tier", self.out)

        registry_path = self.root / ".sdlc" / "change_requests.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        registry[0]["verification_tier_required"] = False
        registry_path.write_text(json.dumps(registry), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("CR-001 verification-tier policy does not match its registration event", self.out)

    def test_req_036_validate_does_not_warn_for_legacy_or_historical_change_requests(self):
        self.assertEqual(
            self.run_cli("req", "add", "--title", "Deliver the project",
                         "--acceptance", "The project is delivered."),
            0, self.err,
        )
        self.approve("G1")
        self.assertEqual(
            self.run_cli("cr", "add", "--title", "Legacy change", "--requester", "Pat",
                         "--reason", "Support old records", "--req", "REQ-001"),
            0, self.err,
        )

        registry_path = self.root / ".sdlc" / "change_requests.json"
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
        registry[0].pop("verification_tier_required")
        registry_path.write_text(json.dumps(registry), encoding="utf-8")
        history_path = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history_path.read_text(encoding="utf-8").splitlines()]
        for event in events:
            if event["event"] == "cr-add":
                event.pop("verification_tier_required", None)
        history_path.write_text(
            "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8"
        )
        legacy_doc = self.root / registry[0]["document"]
        legacy_doc.parent.mkdir(parents=True, exist_ok=True)
        legacy_doc.write_text("# Legacy change\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("Verification tier", self.out)

        historical_doc = self.root / "docs" / "requirements" / "changes" / "CR-002-legacy.md"
        historical_doc.write_text("# Historical change\n", encoding="utf-8")
        self.assertEqual(
            self.import_historical_cr("CR-002", ("REQ-001",)),
            0, self.err,
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("Verification tier", self.out)

    def test_req_024_req_028_cr_decisions_require_named_human_and_are_audited(self):
        for title in ("Export", "Import"):
            self.assertEqual(self.run_cli("cr", "add", "--title", title, "--requester", "Pat",
                                         "--reason", "Support audits", "--req", "REQ-001"), 0, self.err)
        for cr_id in ("CR-001", "CR-002"):
            self.assertEqual(
                self.run_cli(
                    "cr", "triage", cr_id, "--by", "BA", "--priority", "normal", "--urgency", "normal"
                ),
                0, self.err,
            )
        doc = self.root / "docs" / "requirements" / "changes" / "CR-001.md"
        doc.parent.mkdir()
        doc.write_text("Add REQ-001.", encoding="utf-8")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("cr", "approve", "CR-001", "--by", "Pat"), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.run_cli("cr", "approve", "CR-001", "--by", "  "), 2)
        self.assertIn("non-blank approver", self.err)
        self.assertEqual(self.human("cr", "approve", "CR-001", "--by", "Pat", typed="APPROVE CR-001"), 0, self.err)
        self.assertEqual(self.human("cr", "reject", "CR-002", "--by", "Lee", "--note", "Out of scope",
                                    typed="REJECT CR-002"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        path = self.root / ".sdlc" / "change_requests.json"
        crs = json.loads(path.read_text())
        self.assertEqual([cr["status"] for cr in crs], ["approved", "rejected"])
        self.assertTrue(crs[0]["decided_at"])
        crs[0]["decided_by"] = ""
        path.write_text(json.dumps(crs))
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("CR-001 has no approver name", self.out)
        self.assertIn("no matching human change decision", self.out)

    def test_req_062_triage_dispositions_and_retriage_are_audited(self):
        self.assertEqual(
            self.run_cli(
                "cr", "add", "--title", "Revise scope", "--requester", "Pat",
                "--reason", "Update the requirement", "--req", "REQ-001",
            ),
            0, self.err,
        )
        path = self.root / ".sdlc" / "change_requests.json"
        cr = json.loads(path.read_text(encoding="utf-8"))[0]
        self.assertEqual(cr["status"], "submitted")
        cr_id = cr["id"]
        self.assertEqual(
            self.human("cr", "approve", cr_id, "--by", "Pat", typed=f"APPROVE {cr_id}"),
            2,
        )
        self.assertIn("must be triaged", self.err)
        self.assertEqual(
            self.run_cli(
                "cr", "triage", cr_id, "--by", " ", "--priority", "high", "--urgency", "immediate"
            ),
            2,
        )
        self.assertIn("non-blank triage owner", self.err)
        self.assertEqual(
            self.run_cli(
                "cr", "triage", cr_id, "--by", "BA", "--priority", " ", "--urgency", "immediate"
            ),
            2,
        )
        self.assertIn("cannot be blank", self.err)
        self.assertEqual(
            self.run_cli(
                "cr", "triage", cr_id, "--by", "BA", "--priority", "high", "--urgency", "immediate"
            ),
            0, self.err,
        )
        self.assertEqual(self.run_cli("cr", "list"), 0, self.err)
        self.assertIn("scope=REQ-001; priority=high; urgency=immediate; triaged by=BA", self.out)
        self.assertEqual(
            self.run_cli("cr", "defer", cr_id, "--by", "BA", "--rationale", "Awaiting stakeholder input"),
            0, self.err,
        )
        self.assertEqual(json.loads(path.read_text(encoding="utf-8"))[0]["status"], "deferred")
        self.assertEqual(
            self.run_cli(
                "cr", "triage", cr_id, "--by", "BA", "--priority", "urgent", "--urgency", "high"
            ),
            0, self.err,
        )
        cr = json.loads(path.read_text(encoding="utf-8"))[0]
        self.assertEqual(cr["status"], "triaged")
        self.assertNotIn("disposition_rationale", cr)
        self.assertEqual(
            self.run_cli("cr", "withdraw", cr_id, "--by", "Pat", "--rationale", "No longer needed"),
            0, self.err,
        )
        cr = json.loads(path.read_text(encoding="utf-8"))[0]
        self.assertEqual(cr["status"], "withdrawn")
        self.assertEqual(cr["disposition_rationale"], "No longer needed")
        self.assertEqual(
            self.run_cli(
                "cr", "triage", cr_id, "--by", "BA", "--priority", "high", "--urgency", "normal"
            ),
            2,
        )
        self.assertIn("cannot be triaged from 'withdrawn'", self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        history = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(
            [event["event"] for event in events if event.get("id") == cr_id and event["event"].startswith("cr-")],
            ["cr-add", "cr-triage", "cr-defer", "cr-triage", "cr-withdraw"],
        )
        cr["disposition_rationale"] = "tampered"
        path.write_text(json.dumps([cr], indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("no matching disposition", self.out)

    def test_req_062_audit_rejects_formal_decision_without_triage(self):
        self.assertEqual(
            self.run_cli(
                "cr", "add", "--title", "Revise scope", "--requester", "Pat",
                "--reason", "Update the requirement", "--req", "REQ-001",
            ),
            0, self.err,
        )
        path = self.root / ".sdlc" / "change_requests.json"
        cr = json.loads(path.read_text(encoding="utf-8"))[0]
        cr.update(status="approved", decided_by="Pat", decided_at="2026-12-14T00:00:00Z",
                  note="", document_hash=None)
        path.write_text(json.dumps([cr], indent=2) + "\n", encoding="utf-8")
        history = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        events.append({
            "event": "cr-approve", "id": cr["id"], "by": "Pat",
            "at": cr["decided_at"], "note": "", "document_hash": None,
        })
        history.write_text(
            "".join(json.dumps(event, sort_keys=True) + "\n" for event in events),
            encoding="utf-8",
        )
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("formal decision without a preceding triage record", self.out)

    def test_req_062_legacy_proposed_change_requests_remain_readable_without_rewrite(self):
        self.assertEqual(
            self.run_cli(
                "cr", "add", "--title", "Legacy request", "--requester", "Pat",
                "--reason", "Existing request", "--req", "REQ-001",
            ),
            0, self.err,
        )
        path = self.root / ".sdlc" / "change_requests.json"
        crs = json.loads(path.read_text(encoding="utf-8"))
        crs[0]["status"] = "proposed"
        path.write_text(json.dumps(crs, indent=2) + "\n", encoding="utf-8")

        history = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        next(event for event in events if event["event"] == "cr-add")["status"] = "proposed"
        history.write_text(
            "".join(json.dumps(event, sort_keys=True) + "\n" for event in events),
            encoding="utf-8",
        )
        original_registry = path.read_bytes()
        original_history = history.read_bytes()
        self.assertEqual(sdlc.Store(self.root).load_all().change_requests[0]["status"], "proposed")
        self.assertEqual(path.read_bytes(), original_registry)
        self.assertEqual(history.read_bytes(), original_history)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        document = self.root / "docs" / "requirements" / "changes" / "CR-001.md"
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("Legacy proposal.", encoding="utf-8")
        self.assertEqual(
            self.human("cr", "approve", "CR-001", "--by", "Pat", typed="APPROVE CR-001"),
            0, self.err,
        )
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_034_historical_import_is_confirmed_audited_and_non_authorizing(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Login"), 0, self.err)
        document = self.root / "docs" / "requirements" / "changes" / "CR-001-legacy.md"
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("# CR-001: Legacy login change\nApproved before tracker history.\n", encoding="utf-8")

        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(
                self.run_cli("cr", "import", "CR-001", "--requester", "Pat", "--decided-on", "2026-12-03",
                             "--req", "REQ-001"),
                2,
            )
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(json.loads((self.root / ".sdlc" / "change_requests.json").read_text()), [])

        self.assertEqual(self.import_historical_cr(), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        historical = store.change_requests[0]
        self.assertEqual(historical["status"], "historical")
        self.assertEqual(historical["requester"], "Pat")
        self.assertEqual(historical["decided_on"], "2026-12-03")
        self.assertEqual(historical["requirements"], ["REQ-001"])
        self.assertEqual(historical["document_hash"], sdlc.artifact_digest(document.read_bytes(), historical["document"]))
        imported = next(event for event in store.history() if event["event"] == "cr-import")
        self.assertEqual(imported["provenance"],
                         "Approval recorded outside the tracker; imported for historical traceability only.")
        self.assertEqual(self.run_cli("cr", "list"), 0, self.err)
        self.assertIn("[historical - decision outside tracker]", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--title", "Unauthorized edit", "--cr", "CR-001"),
            2,
        )
        self.assertIn("no valid pending-baseline approval", self.err)
        self.assertEqual(self.run_cli("cr", "import", "CR-001", "--requester", "Pat", "--decided-on", "2026-12-03",
                                     "--req", "REQ-001"), 2)
        self.assertIn("already registered or imported", self.err)

        self.approve("G1")
        gate = sdlc.Store(self.root).load_all().gate("G1")
        self.assertEqual(gate["baselined_changes"], [])
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        document.write_text(document.read_text(encoding="utf-8") + "Tampered.\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("CR-001 historical document changed after import", self.out)

    def test_req_034_import_rejects_missing_documents_and_invalid_metadata(self):
        base = ["cr", "import", "CR-001", "--requester", "Pat", "--decided-on", "2026-12-03", "--req", "REQ-001"]
        self.assertEqual(self.run_cli(*base), 2)
        self.assertIn("without a document", self.err)

        document = self.root / "docs" / "requirements" / "changes" / "CR-001-legacy.md"
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("# Legacy request\n", encoding="utf-8")
        for args, message in (
            (["--decided-on", "2026-02-30"], "valid date"),
            (["--req", "REQ-1"], "Invalid requirement ID"),
            (["--commit", "not-a-sha"], "Git commit SHA"),
        ):
            command = base.copy()
            if "--decided-on" in args:
                command[command.index("--decided-on") + 1] = args[1]
            else:
                command.extend(args)
            self.assertEqual(self.run_cli(*command), 2)
            self.assertIn(message, self.err)
        self.assertEqual(json.loads((self.root / ".sdlc" / "change_requests.json").read_text()), [])

    def test_req_034_validate_checks_historical_import_audit_provenance(self):
        document = self.root / "docs" / "requirements" / "changes" / "CR-001-legacy.md"
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("# Legacy request\n", encoding="utf-8")
        self.assertEqual(self.import_historical_cr(), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        history_path = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history_path.read_text(encoding="utf-8").splitlines()]
        events[-1]["provenance"] = "Approved by tracker"
        history_path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1, self.out)
        self.assertIn("does not match its historical import", self.out)

    def test_req_034_legacy_tracker_without_optional_files_imports_and_reports_history(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Legacy login"), 0, self.err)
        requirements_path = self.root / ".sdlc" / "requirements.json"
        requirements = json.loads(requirements_path.read_text(encoding="utf-8"))
        for field in ("area", "history", "revision", "rationale", "verification"):
            requirements[0].pop(field, None)
        requirements_path.write_text(json.dumps(requirements), encoding="utf-8")
        history_path = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history_path.read_text(encoding="utf-8").splitlines()]
        for event in events:
            if event["event"] == "req-add" and event.get("id") == "REQ-001":
                event.pop("revision", None)
        history_path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")

        project_path = self.root / ".sdlc" / "project.json"
        project = json.loads(project_path.read_text(encoding="utf-8"))
        project.pop("github_project", None)
        project_path.write_text(json.dumps(project), encoding="utf-8")
        (self.root / ".sdlc" / "change_requests.json").unlink()
        milestones_path = self.root / ".sdlc" / "milestones.json"
        milestones_path.unlink()

        document = self.root / "docs" / "requirements" / "changes" / "CR-001-legacy.md"
        document.parent.mkdir(parents=True, exist_ok=True)
        document.write_text("# Legacy login approval\n", encoding="utf-8")
        self.assertEqual(self.import_historical_cr(), 0, self.err)
        self.assertTrue((self.root / ".sdlc" / "change_requests.json").is_file())
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertEqual(self.run_cli("milestone", "list"), 0, self.err)
        self.assertIn("No milestones defined", self.out)
        self.assertFalse(milestones_path.exists())
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        self.assertEqual(self.run_cli("req", "report"), 0, self.err)
        report = (self.root / "docs" / "requirements" / "requirements-history.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("No approved requirement baseline is recorded", report)
        self.assertIn("CR-001: Legacy login approval", report)
        self.assertIn("Approved outside the tracker", report)
        self.assertIn("#### General", report)
        self.assertIn("| REQ-001 | draft |", report)

    def test_req_021_absent_proposal_does_not_warn(self):
        path = self.root / "docs" / "business" / "proposal.md"
        path.write_text("REQ-099", encoding="utf-8")
        path.unlink()
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertNotIn("Proposal", self.out)

    def test_req_022_planning_and_work_require_approved_requirements(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Login"), 0, self.err)
        for command in (("milestone", "add", "--id", "M6", "--title", "Plan"),
                        ("task", "add", "--type", "doc", "--title", "Guide")):
            self.assertEqual(self.run_cli(*command), 2)
            self.assertIn("G1 (requirements baseline) must be approved", self.err)

        self.approve("G1")
        self.approve("G2")
        self.assertEqual(self.run_cli("task", "add", "--type", "doc", "--title", "Guide"), 0, self.err)
        self.assertEqual(self.run_cli("phase", "planning"), 0, self.err)
        doc = self.root / "docs" / "G1.md"
        self.assertEqual(self.run_cli("gate", "request", "G1", "--artifact", str(doc), "--summary", "new G1"), 0)
        for status in ("in-progress", "review", "done"):
            self.assertEqual(self.run_cli("task", "update", "T-001", "--status", status), 2)
            self.assertIn("G1 (requirements baseline) must be approved", self.err)
        self.assertEqual(self.run_cli("phase", "planning"), 2)
        self.assertIn("G1 (requirements baseline) must be approved", self.err)
        self.assertEqual(sdlc.Store(self.root).load_all().tasks[0]["status"], "todo")

    def test_code_task_needs_plan_approval_and_evidence(self):
        self.run_cli("req", "add", "--title", "Login")
        self.approve("G1")
        self.assertEqual(self.run_cli("task", "add", "--title", "No trace"), 2)
        self.assertIn("must trace to at least one requirement", self.err)
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "in-progress"), 2)
        self.assertIn("G3 (delivery plan) must be approved", self.err)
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
        self.approve("G1")
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        for gate in ("G2", "G3"):
            self.approve(gate)
        self.assertEqual(self.run_cli("gate", "request", "G4", "--artifact", str(plan), "--summary", "s"), 2)
        self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "tests pass")
        self.approve("G4")
        self.assertEqual(self.run_cli("deploy", "request", "--env", "prod", "--version", "1.0", "--plan", str(plan)), 0)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 1)
        self.assertEqual(self.run_cli("deploy", "record", "D-001", "--result", "succeeded", "--evidence", "x"), 2)
        self.assertEqual(self.human("deploy", "approve", "D-001", "--by", "Pat", typed="DEPLOY D-001 TO prod"), 0)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 0)

    def test_req_070_supersede_preserves_request_approval_and_replacement(self):
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2026-12-16T00:00:00+00:00"):
            self.prepare_supersession()
        before = sdlc.Store(self.root).load_all()
        source, replacement = before.project["deployments"]
        self.assertEqual(source["requested_at"], replacement["requested_at"])
        original_audit = before.history()

        self.assertEqual(self.human(
            "deploy", "supersede", "d-001", "--replacement", "d-002",
            "--by", " Fixture operator ", "--reason", " Corrected candidate shipped ",
            typed="SUPERSEDE D-001 WITH D-002",
        ), 0, self.err)
        after = sdlc.Store(self.root).load_all()
        updated, unchanged = after.project["deployments"]
        decision = {
            "replacement_id": "D-002", "by": "Fixture operator",
            "reason": "Corrected candidate shipped", "at": updated["supersession"]["at"],
        }
        self.assertEqual(updated, {**source, "status": "superseded", "supersession": decision})
        self.assertEqual(unchanged, replacement)
        self.assertEqual(after.history(), [
            *original_audit, {"event": "deploy-supersede", "id": "D-001", **decision},
        ])
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 1)

    def test_req_070_superseded_deployment_is_reported_but_not_actionable(self):
        self.prepare_supersession()
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn("Next    : Deployment D-001 is approved", self.out)
        self.assertEqual(self.human(
            "deploy", "supersede", "D-001", "--replacement", "D-002",
            "--by", "Fixture operator", "--reason", "Corrected candidate shipped",
            typed="SUPERSEDE D-001 WITH D-002",
        ), 0, self.err)
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertNotIn("Next    : Deployment D-001 ", self.out)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 1)
        self.assertIn("D-001: superseded (replaced by D-002)", self.out)
        self.assertEqual(self.run_cli(
            "deploy", "record", "D-001", "--result", "succeeded", "--evidence", "Synthetic result"
        ), 2)
        for command in (("deploy", "list"), ("trace",)):
            with self.subTest(command=command):
                self.assertEqual(self.run_cli(*command), 0, self.err)
                self.assertIn("superseded (replaced by D-002)", self.out)
        self.assertEqual(self.run_cli("req", "report"), 0, self.err)
        report = self.root / "docs" / "requirements" / "requirements-history.md"
        self.assertIn("D-001: superseded (replaced by D-002)", report.read_text(encoding="utf-8"))
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_070_refuses_without_confirmation_or_named_reason_and_preserves_state(self):
        self.prepare_supersession()
        paths = [self.root / ".sdlc" / name for name in ("project.json", "history.jsonl")]
        before = [path.read_bytes() for path in paths]
        command = ("deploy", "supersede", "D-001", "--replacement", "D-002")
        options = ("--by", "Fixture operator", "--reason", "Replaced")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli(*command, *options), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.human(*command, *options, typed="SUPERSEDE D-002 WITH D-001"), 2)
        self.assertIn("Confirmation text did not match", self.err)
        for by, reason in ((" ", "Replaced"), ("Fixture operator", " ")):
            with self.subTest(by=by, reason=reason):
                self.assertEqual(self.run_cli(*command, "--by", by, "--reason", reason), 2)
                self.assertIn("non-blank", self.err)
        self.assertEqual([path.read_bytes() for path in paths], before)

    def test_req_070_refuses_ineligible_pairs_without_writing(self):
        self.prepare_supersession()
        plan = self.root / "docs" / "release" / "deploy.md"
        for deploy_id, env, version in (
            ("D-003", "test", "1.1"),
            ("D-004", "other", "1.0"),
            ("D-005", "test", "1.0"),
        ):
            self.assertEqual(self.run_cli(
                "deploy", "request", "--env", env, "--version", version, "--plan", str(plan)
            ), 0, self.err)
            self.assertEqual(self.human(
                "deploy", "approve", deploy_id, "--by", "Fixture approver",
                typed=f"DEPLOY {deploy_id} TO {env}",
            ), 0, self.err)
            if deploy_id != "D-005":
                self.assertEqual(self.run_cli(
                    "deploy", "record", deploy_id, "--result", "succeeded", "--evidence", "Synthetic result"
                ), 0, self.err)
        paths = [self.root / ".sdlc" / name for name in ("project.json", "history.jsonl")]
        before = [path.read_bytes() for path in paths]
        with mock.patch.object(sdlc_cli.seams, "confirm_human") as confirm:
            for source, replacement, expected in (
                ("D-001", "D-001", "cannot supersede itself"),
                ("D-001", "D-003", "match D-001's version and environment"),
                ("D-001", "D-004", "match D-001's version and environment"),
                ("D-001", "D-005", "has not succeeded"),
                ("D-005", "D-002", "must have been requested later"),
                ("D-002", "D-003", "only unused approvals"),
            ):
                with self.subTest(source=source, replacement=replacement):
                    self.assertEqual(self.run_cli(
                        "deploy", "supersede", source, "--replacement", replacement,
                        "--by", "Fixture operator", "--reason", "Replaced",
                    ), 2)
                    self.assertIn(expected, self.err)
                    self.assertEqual([path.read_bytes() for path in paths], before)
            confirm.assert_not_called()

    def test_req_070_missing_or_ambiguous_evidence_is_not_reconstructed(self):
        self.prepare_supersession()
        store = sdlc.Store(self.root).load_all()
        project_path = store.dir / "project.json"
        history_path = store.dir / "history.jsonl"
        project = project_path.read_bytes()
        events = store.history()
        request = next(e for e in events if e["event"] == "deploy-request" and e["id"] == "D-002")
        result = next(e for e in events if e["event"] == "deploy-record" and e["id"] == "D-002")
        cases = (
            ([e for e in events if e is not request], "deploy-request event in history.jsonl; found 0"),
            ([*events, request], "deploy-request event in history.jsonl; found 2"),
            ([e for e in events if e is not result], "deploy-record event in history.jsonl; found 0"),
            ([*events, {**result, "id": "D-001"}], "already has a recorded deployment outcome"),
        )
        with mock.patch.object(sdlc_cli.seams, "confirm_human") as confirm:
            for modified, expected in cases:
                with self.subTest(expected=expected, events=len(modified)):
                    history = "".join(json.dumps(event) + "\n" for event in modified)
                    history_path.write_text(history, encoding="utf-8")
                    self.assertEqual(self.run_cli(
                        "deploy", "supersede", "D-001", "--replacement", "D-002",
                        "--by", "Fixture operator", "--reason", "Replaced",
                    ), 2)
                    self.assertIn(expected, self.err)
                    self.assertEqual(project_path.read_bytes(), project)
                    self.assertEqual(history_path.read_text(encoding="utf-8"), history)
            confirm.assert_not_called()

    def test_req_070_validate_refuses_missing_duplicate_mismatched_and_orphaned_decisions(self):
        self.prepare_supersession()
        command = (
            "deploy", "supersede", "D-001", "--replacement", "D-002",
            "--by", "Fixture operator", "--reason", "Replaced",
        )
        self.assertEqual(self.human(*command, typed="SUPERSEDE D-001 WITH D-002"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        history_path = store.dir / "history.jsonl"
        original_history = history_path.read_bytes()
        *earlier, decision = store.history()
        with mock.patch.object(sdlc_cli.seams, "confirm_human") as confirm:
            self.assertEqual(self.run_cli(*command), 2)
            self.assertIn("only unused approvals", self.err)
            confirm.assert_not_called()
        self.assertEqual(history_path.read_bytes(), original_history)
        for tail, expected in (
            ([], "deploy-supersede event in history.jsonl; found 0"),
            ([decision, decision], "deploy-supersede event in history.jsonl; found 2"),
            ([{**decision, "reason": "Different"}], "does not match its deploy-supersede audit event"),
            ([{**decision, "id": "D-999"}], "without a unique superseded source"),
        ):
            with self.subTest(expected=expected):
                history_path.write_text(
                    "".join(json.dumps(event) + "\n" for event in [*earlier, *tail]),
                    encoding="utf-8",
                )
                self.assertEqual(self.run_cli("validate"), 1)
                self.assertIn(expected, self.out)
        result = next(e for e in earlier if e["event"] == "deploy-record")
        history_path.write_text("".join(
            json.dumps(event) + "\n" for event in [*(e for e in earlier if e is not result), decision, result]
        ), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("no matching successful result before supersession", self.out)

    def test_req_070_t3_synthetic_intake_to_release_walkthrough(self):
        actor = "Synthetic fixture only"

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
        step("req", "add", "--title", "Deliver replacement release", "--acceptance", "Dry-run release evidence")
        self.prepare_g1_requirements(self.root)
        decide("G1")
        step("phase", "design")
        decide("G2")
        step("phase", "planning")
        step("task", "add", "--title", "Prepare release", "--type", "doc", "--req", "REQ-001")
        decide("G3")
        step("phase", "implementation")
        step("task", "update", "T-001", "--status", "in-progress")
        step("task", "update", "T-001", "--status", "review", "--evidence", actor)
        step("task", "update", "T-001", "--status", "done")
        step("phase", "testing")
        step("phase", "review")
        decide("G4")
        step("phase", "release")
        for deploy_id, candidate in (("D-001", "original"), ("D-002", "corrected")):
            plan = self.root / "docs" / "release" / f"{candidate}.md"
            plan.write_text(f"# {candidate} candidate (synthetic fixture only)\n", encoding="utf-8")
            step("deploy", "request", "--env", "fixture", "--version", "1.0", "--plan", str(plan))
            self.assertEqual(self.human(
                "deploy", "approve", deploy_id, "--by", actor, typed=f"DEPLOY {deploy_id} TO fixture"
            ), 0, self.err)
        step("deploy", "check", "D-002")
        step("deploy", "record", "D-002", "--result", "succeeded", "--evidence", actor)
        step("status")
        self.assertIn("Next    : Deployment D-001 is approved", self.out)
        self.assertEqual(self.human(
            "deploy", "supersede", "D-001", "--replacement", "D-002",
            "--by", actor, "--reason", "Corrected synthetic candidate succeeded",
            typed="SUPERSEDE D-001 WITH D-002",
        ), 0, self.err)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 1)
        step("deploy", "list")
        self.assertIn("superseded (replaced by D-002)", self.out)
        step("trace")
        self.assertIn("| D-001 | superseded (replaced by D-002) | fixture | 1.0 | BL-001 |", self.out)
        step("validate")
        step("status")
        self.assertIn("Phase   : release", self.out)
        self.assertNotIn("Next    : Deployment D-001", self.out)

    def test_req_057_req_062_req_070_t3_neutral_change_intake_to_release(self):
        actor = "Synthetic fixture only"

        def step(*args):
            self.assertEqual(self.run_cli(*args), 0, f"{args}: {self.err}{self.out}")

        def decide(gate):
            artifact = self.root / "docs" / f"{gate}.md"
            artifact.write_text(f"# {gate} evidence (synthetic fixture only)\n", encoding="utf-8")
            step("gate", "request", gate, "--artifact", str(artifact), "--summary", actor)
            self.assertEqual(
                self.human("gate", "approve", gate, "--by", actor, typed=f"APPROVE {gate}"),
                0,
                self.err,
            )

        step("phase", "intake")
        step("phase", "requirements")
        step("req", "add", "--title", "Documented release behavior", "--acceptance", "Behavior stays unchanged")
        self.prepare_g1_requirements(self.root)
        decide("G1")

        step(
            "cr", "add", "--title", "Correct synthetic release-note wording", "--requester", actor,
            "--reason", "Synthetic REQ-070 invariant walkthrough", "--req", "REQ-001",
        )
        cr = sdlc.Store(self.root).load_all().change_requests[-1]
        cr_document = self.root / cr["document"]
        cr_document.parent.mkdir(parents=True, exist_ok=True)
        cr_document.write_text("Synthetic documentation-only change.\n", encoding="utf-8")
        step("cr", "triage", cr["id"], "--by", actor, "--priority", "high", "--urgency", "normal")
        self.assertEqual(
            self.human("cr", "approve", cr["id"], "--by", actor, typed=f"APPROVE {cr['id']}"),
            0,
            self.err,
        )
        self.assertEqual(
            self.human(
                "cr", "classify", cr["id"], "--classification", "requirement-neutral",
                "--by", actor, "--rationale", "Synthetic requirements and application behavior are unchanged.",
                typed=f"CLASSIFY {cr['id']} REQUIREMENT-NEUTRAL",
            ),
            0,
            self.err,
        )
        synthetic_release_notes = self.root / "docs" / "release" / "release-notes-1.0.0.md"
        synthetic_release_notes.parent.mkdir(parents=True, exist_ok=True)
        synthetic_release_notes.write_text("# Synthetic release notes\n", encoding="utf-8")
        release_notes_before = synthetic_release_notes.read_bytes()
        deployments_before = json.loads(json.dumps(
            sdlc.Store(self.root).load_all().project["deployments"]
        ))
        decide("G1")
        after_g1 = sdlc.Store(self.root).load_all()
        self.assertEqual(after_g1.project["deployments"], deployments_before)
        self.assertEqual(synthetic_release_notes.read_bytes(), release_notes_before)
        manifest, _ = sdlc.load_baseline(after_g1, "BL-002")
        self.assertEqual(manifest["change_requests"][0]["id"], cr["id"])
        self.assertEqual(
            manifest["change_requests"][0]["classification"]["kind"], "requirement-neutral"
        )

        step("phase", "design")
        decide("G2")
        step("phase", "planning")
        step("task", "add", "--title", "Prepare release", "--type", "doc", "--req", "REQ-001")
        decide("G3")
        step("phase", "implementation")
        step("task", "update", "T-001", "--status", "in-progress")
        step("task", "update", "T-001", "--status", "review", "--evidence", actor)
        step("task", "update", "T-001", "--status", "done")
        step("phase", "testing")
        step("phase", "review")
        decide("G4")
        step("phase", "release")
        plan = self.root / "docs" / "release" / "deployment-plan.md"
        plan.write_text("# Synthetic deployment plan\n", encoding="utf-8")
        step("deploy", "request", "--env", "fixture", "--version", "1.0", "--plan", str(plan))
        self.assertEqual(
            self.human(
                "deploy", "approve", "D-001", "--by", actor, typed="DEPLOY D-001 TO fixture"
            ),
            0,
            self.err,
        )
        step("deploy", "record", "D-001", "--result", "succeeded", "--evidence", actor)
        step("validate")
        self.assertIn("| D-001 | succeeded | fixture | 1.0 | BL-002 |", sdlc.trace_markdown(
            sdlc.Store(self.root).load_all()
        ))

    def test_req_029_deployment_records_latest_approved_baseline(self):
        plan = self.prepare_approved_deployment()
        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--cr", cr, "--title", "Deliver the updated project"),
            0, self.err,
        )
        self.approve("G1")

        self.assertEqual(
            self.run_cli("deploy", "request", "--env", "test", "--version", "1.1", "--plan", str(plan)),
            0, self.err,
        )
        store = sdlc.Store(self.root).load_all()
        deployment = store.project["deployments"][0]
        event = next(e for e in store.history() if e["event"] == "deploy-request")
        self.assertEqual(deployment["baseline_id"], "BL-002")
        self.assertEqual(event["baseline_id"], "BL-002")
        self.assertIn("Requirement baseline: BL-002", self.out)

        self.assertEqual(self.run_cli("deploy", "list"), 0, self.err)
        self.assertIn("BL-002", self.out)
        self.assertIn("Deployment baseline traceability", sdlc.trace_markdown(store))
        self.assertIn("| D-001 | requested | test | 1.1 | BL-002 |", sdlc.trace_markdown(store))

        project_path = self.root / ".sdlc" / "project.json"
        project = json.loads(project_path.read_text(encoding="utf-8"))
        project["deployments"][0]["baseline_id"] = "BL-001"
        project_path.write_text(json.dumps(project), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("requirement baseline does not match its deploy-request audit event", self.out)

    def test_req_029_deployment_warns_for_changes_pending_g1(self):
        plan = self.prepare_approved_deployment()
        cr = self.approve_change("REQ-001")
        self.assertEqual(
            self.run_cli("req", "update", "REQ-001", "--cr", cr, "--title", "Changed pending baseline"),
            0, self.err,
        )

        self.assertEqual(
            self.run_cli("deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(plan)),
            0, self.err,
        )
        self.assertIn("[warning]", self.out)
        self.assertIn("REQ-001", self.out)
        self.assertIn(cr, self.out)
        deployment = sdlc.Store(self.root).load_all().project["deployments"][0]
        self.assertEqual(deployment["baseline_id"], "BL-001")

    def test_req_029_legacy_deployment_without_baseline_is_warning_not_error(self):
        plan = self.prepare_approved_deployment()
        project_path = self.root / ".sdlc" / "project.json"
        project = json.loads(project_path.read_text(encoding="utf-8"))
        for key in ("artifact_hashes", "baseline", "manifest_sha256", "baselined_changes"):
            project["gates"]["G1"].pop(key, None)
        project_path.write_text(json.dumps(project), encoding="utf-8")

        history_path = self.root / ".sdlc" / "history.jsonl"
        events = [json.loads(line) for line in history_path.read_text(encoding="utf-8").splitlines()]
        for event in events:
            if event["event"] in ("gate-request", "gate-approve") and event.get("gate") == "G1":
                for key in ("artifact_hashes", "baseline", "manifest_sha256", "baselined_changes"):
                    event.pop(key, None)
        history_path.write_text(
            "".join(json.dumps(event) + "\n" for event in events), encoding="utf-8"
        )

        self.assertEqual(
            self.run_cli("deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(plan)),
            0, self.err,
        )
        deployment = sdlc.Store(self.root).load_all().project["deployments"][0]
        self.assertIsNone(deployment["baseline_id"])
        self.assertIn("not recorded (legacy project)", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)
        self.assertIn("no linked approved requirement baseline", self.out)

    def test_validate_flags_must_requirement_without_task(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "user can sign in")
        self.run_cli("req", "add", "--title", "Audit", "--acceptance", "events logged")
        self.approve("G1")
        self.run_cli("task", "add", "--title", "Build login", "--req", "REQ-001")
        for gate in ("G2", "G3"):
            self.approve(gate)
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("REQ-002", self.out)

    def test_validate_detects_hand_edited_approval(self):
        self.run_cli("req", "add", "--title", "Login", "--acceptance", "user can sign in")
        self.approve("G1")
        self.assertEqual(self.run_cli("status"), 0)
        self.assertIn("G1 Requirements baseline", self.out)
        self.assertIn("approved by Pat", self.out)
        self.assertNotIn("synthetic", self.out.lower())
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

    def __init__(self, issues=None, auth_scopes=None, auth_login="octocat"):
        self.issues = issues or []
        self.labels = set()
        self.milestones = []
        self.auth_scopes = auth_scopes if auth_scopes is not None else ["repo", "project"]
        self.auth_login = auth_login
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
        if args[:2] == ["issue", "view"]:
            number = int(args[2])
            issue = next(item for item in self.issues if item["number"] == number)
            return json.dumps({
                "number": issue["number"],
                "title": issue.get("title", ""),
                "body": issue.get("body") or "",
                "state": issue.get("state", "OPEN"),
                "parent": issue.get("parent"),
                "labels": issue.get("labels", []),
                "milestone": issue.get("milestone"),
            })
        if args[:2] == ["repo", "view"]:
            return json.dumps({"nameWithOwner": "octocat/sample"})
        if args[:2] == ["label", "list"]:
            return json.dumps([{"name": name} for name in sorted(self.labels)])
        if args[:2] == ["label", "create"]:
            self.labels.add(args[2])
            return ""
        if args[:2] == ["auth", "status"]:
            if "login, scopes" in args[-1]:
                return json.dumps([{"login": self.auth_login, "scopes": self.auth_scopes}])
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
            if call[:2] not in (
                ["issue", "list"], ["issue", "view"], ["repo", "view"], ["auth", "status"]
            )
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


class StateReconcileWorktreeTest(TrackerCase):
    def test_req_055_real_worktrees_merge_independent_records_and_preserve_audit(self):
        self.assertEqual(
            self.run_cli(
                "req", "add", "--title", "Deliver the project",
                "--acceptance", "The project can be delivered.",
            ),
            0,
            self.err,
        )
        self.approve("G1")
        initialized = subprocess.run(
            ["git", "init", "--initial-branch=main"],
            cwd=self.root,
            capture_output=True,
            text=True,
        )
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        base = self.git_commit_all(self.root)
        base_history = (self.root / ".sdlc" / "history.jsonl").read_bytes()
        base_events = [
            json.loads(line)
            for line in base_history.decode("utf-8").splitlines()
            if line.strip()
        ]

        with tempfile.TemporaryDirectory(prefix="sdlc-reconcile-worktrees-") as temporary:
            local = Path(temporary) / "local"
            incoming = Path(temporary) / "incoming"
            for branch, path in (("local", local), ("incoming", incoming)):
                created = subprocess.run(
                    ["git", "worktree", "add", "-b", branch, str(path), base],
                    cwd=self.root,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(created.returncode, 0, created.stderr)

            self.assertEqual(
                self.run_cli_at(
                    local,
                    "task", "add", "--type", "doc", "--title", "Local task",
                    "--req", "REQ-001",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.run_cli_at(
                    local,
                    "discussion", "question", "add",
                    "--text", "Which account types are in scope?",
                    "--req", "REQ-001",
                    "--source", "Stakeholder workshop",
                    "--owner", "Alice",
                    "--blocking",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.run_cli_at(
                    incoming,
                    "milestone", "add", "--id", "M6", "--title", "Incoming milestone",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.run_cli_at(
                    incoming,
                    "discussion", "decision", "add",
                    "--outcome", "Support business accounts first",
                    "--rationale", "The first release is limited to business customers",
                    "--by", "Pat",
                    "--req", "REQ-001",
                ),
                0,
                self.err,
            )
            local_history = local / ".sdlc" / "history.jsonl"
            incoming_history = incoming / ".sdlc" / "history.jsonl"
            local_bytes = local_history.read_bytes()
            self.assertTrue(local_bytes.startswith(base_history))
            local_tail = local_bytes[len(base_history):]
            local_events = [line for line in local_tail.splitlines() if line.strip()]
            self.assertEqual(len(local_events), 2)
            with incoming_history.open("ab") as history_file:
                history_file.write(local_tail)
            self.git_commit_all(local)
            self.git_commit_all(incoming)

            merged = subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=SDLC Test",
                    "-c",
                    "user.email=sdlc-test@example.invalid",
                    "merge",
                    "incoming",
                ],
                cwd=local,
                capture_output=True,
                text=True,
            )
            self.assertEqual(merged.returncode, 1, merged.stdout + merged.stderr)
            history = local / ".sdlc" / "history.jsonl"
            self.assertIn(
                ".sdlc/history.jsonl",
                subprocess.run(
                    ["git", "diff", "--name-only", "--diff-filter=U"],
                    cwd=local,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.splitlines(),
            )

            def tracker_snapshot():
                state = local / ".sdlc"
                return {
                    path.relative_to(state).as_posix(): path.read_bytes()
                    for path in state.rglob("*")
                    if path.is_file()
                }

            before_preview = tracker_snapshot()
            self.assertEqual(self.run_cli_at(local, "state", "reconcile"), 0, self.err)
            self.assertIn("Preview only", self.out)
            self.assertIn("Plan: reconcile .sdlc/requirement_discussions.json", self.out)
            self.assertEqual(tracker_snapshot(), before_preview)

            self.assertEqual(
                self.run_cli_at(local, "state", "reconcile", "--apply"),
                0,
                self.err,
            )
            self.assertIn("Reconciled .sdlc/history.jsonl", self.out)
            self.assertIn(".sdlc/requirement_discussions.json", self.out)

            state = sdlc.Store(local).load_all()
            self.assertEqual([task["title"] for task in state.tasks], ["Local task"])
            self.assertEqual(
                [milestone["id"] for milestone in state.milestones],
                ["M6"],
            )
            self.assertEqual(
                [question["id"] for question in state.discussions["questions"]],
                ["Q-001"],
            )
            self.assertEqual(
                [decision["id"] for decision in state.discussions["decisions"]],
                ["D-001"],
            )
            events = [
                json.loads(line)
                for line in history.read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
            self.assertEqual(events[:len(base_events)], base_events)
            self.assertEqual(
                [
                    event for event in events
                    if event.get("event") == "gate-approve" and event.get("gate") == "G1"
                ],
                [
                    event for event in base_events
                    if event.get("event") == "gate-approve" and event.get("gate") == "G1"
                ],
            )
            self.assertEqual(
                sum(event.get("event") == "task-add" and event.get("id") == "T-001"
                    for event in events),
                2,
            )
            self.assertEqual(
                sum(event.get("event") == "milestone-add" and event.get("id") == "M6"
                    for event in events),
                1,
            )
            self.assertEqual(
                sum(event.get("event") == "discussion-question-add"
                    and event.get("record", {}).get("id") == "Q-001" for event in events),
                2,
            )
            self.assertEqual(
                sum(event.get("event") == "discussion-decision-add"
                    and event.get("record", {}).get("id") == "D-001" for event in events),
                1,
            )

            self.assertEqual(
                subprocess.run(
                    ["git", "add", ".sdlc"],
                    cwd=local,
                    capture_output=True,
                    text=True,
                ).returncode,
                0,
            )
            unresolved = subprocess.run(
                ["git", "diff", "--name-only", "--diff-filter=U"],
                cwd=local,
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(unresolved.stdout.strip(), "")
            self.assertEqual(self.run_cli_at(local, "validate"), 0, self.err)
            self.assertIn("OK - state is consistent.", self.out)


class Cr015WalkthroughTest(TrackerCase):
    def test_req_053_054_055_adopted_product_two_worktree_walkthrough(self):
        repository = Path(__file__).resolve().parents[2]
        sample = repository / "sdlc" / "samples" / "brownfield" / "product"
        with tempfile.TemporaryDirectory(prefix="sdlc-cr015-walkthrough-") as temporary:
            root = Path(temporary) / "stockroom"
            shutil.copytree(sample, root)
            existing_files = {
                path.relative_to(root).as_posix(): path.read_bytes()
                for directory in ("src", "tests")
                for path in (root / directory).rglob("*")
                if path.is_file()
            }
            initialized = subprocess.run(
                ["git", "init", "--initial-branch=main"],
                cwd=root,
                capture_output=True,
                text=True,
            )
            self.assertEqual(initialized.returncode, 0, initialized.stderr)
            self.git_commit_all(root)

            installed = subprocess.run(
                [
                    sys.executable,
                    str(repository / "sdlc" / "tools" / "install.py"),
                    str(root),
                    "--adopt",
                    "--name",
                    "Stockroom",
                ],
                cwd=repository,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
            self.assertEqual(self.run_cli_at(root, "status"), 0, self.err)
            self.assertIn("Mode    : brownfield", self.out)
            for relative, content in existing_files.items():
                self.assertEqual((root / relative).read_bytes(), content, relative)

            current_state = root / "docs" / "architecture" / "current-state.md"
            current_state.parent.mkdir(parents=True, exist_ok=True)
            current_state.write_text(
                "# Stockroom current state\n\n"
                "Inventory behavior: `src/stockroom/inventory.py`.\n"
                "Tests: `tests/test_inventory.py`.\n"
                "Hosting remains unconfirmed.\n",
                encoding="utf-8",
            )
            instructions = root / ".github" / "instructions" / "product.instructions.md"
            instructions.parent.mkdir(parents=True, exist_ok=True)
            instructions.write_text(
                "# Product instructions\n\n"
                "- Preserve Inventory behavior (`current-state.md`; "
                "`src/stockroom/inventory.py`).\n",
                encoding="utf-8",
            )
            capabilities = root / "requirements" / "confirmed-capabilities.md"
            capabilities.parent.mkdir(parents=True, exist_ok=True)
            capabilities.write_text(
                "Stockroom identifies items at or below a configured reorder threshold.\n",
                encoding="utf-8",
            )
            srs = root / "docs" / "requirements" / "srs.md"
            srs.parent.mkdir(parents=True, exist_ok=True)
            srs.write_text("# Stockroom requirements\n", encoding="utf-8")
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "req",
                    "add",
                    "--title",
                    "Identify items at or below reorder threshold",
                    "--acceptance",
                    "Items at or below the configured threshold are identified.",
                    "--source",
                    "requirements/confirmed-capabilities.md",
                ),
                0,
                self.err,
            )
            self.prepare_g1_requirements(root)
            self.git_commit_all(root)
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "gate",
                    "request",
                    "G1",
                    "--artifact",
                    "docs/architecture/current-state.md",
                    "--artifact",
                    ".github/instructions/product.instructions.md",
                    "--artifact",
                    "docs/requirements/srs.md",
                    "--summary",
                    "Synthetic Stockroom adoption baseline",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.human_at(
                    root,
                    "gate",
                    "approve",
                    "G1",
                    "--by",
                    "Sample owner",
                    typed="APPROVE G1",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "task",
                    "add",
                    "--type",
                    "doc",
                    "--title",
                    "Document Stockroom",
                    "--req",
                    "REQ-001",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "cr",
                    "add",
                    "--title",
                    "Review Stockroom change impact",
                    "--requester",
                    "Sample owner",
                    "--reason",
                    "Exercise impact and external evidence workflows.",
                    "--req",
                    "REQ-001",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "cr",
                    "impact",
                    "CR-001",
                    "--path",
                    "src/stockroom/inventory.py",
                    "--path",
                    "tests/test_inventory.py",
                ),
                0,
                self.err,
            )
            self.assertIn("src/stockroom/inventory.py", self.out)
            self.assertIn("tests/test_inventory.py", self.out)

            self.git_commit_all(root)
            source_revision = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            self.assertEqual(
                self.run_cli_at(
                    root,
                    "evidence",
                    "add",
                    "--kind",
                    "test",
                    "--source",
                    "Synthetic CI",
                    "--url",
                    "https://ci.example.invalid/runs/42",
                    "--source-revision",
                    source_revision,
                    "--provenance-status",
                    "unverified",
                    "--recorded-by",
                    "Sample owner",
                    "--cr",
                    "CR-001",
                    "--task",
                    "T-001",
                    "--source-result",
                    "reported success",
                ),
                0,
                self.err,
            )
            self.git_commit_all(root)
            base_history = (root / ".sdlc" / "history.jsonl").read_bytes()
            base_events = [
                json.loads(line)
                for line in base_history.decode("utf-8").splitlines()
                if line.strip()
            ]

            with tempfile.TemporaryDirectory(
                prefix="sdlc-cr015-worktrees-"
            ) as worktree_dir:
                local = Path(worktree_dir) / "local"
                incoming = Path(worktree_dir) / "incoming"
                base = subprocess.run(
                    ["git", "rev-parse", "HEAD"],
                    cwd=root,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.strip()
                for branch, path in (("local", local), ("incoming", incoming)):
                    created = subprocess.run(
                        ["git", "worktree", "add", "-b", branch, str(path), base],
                        cwd=root,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(created.returncode, 0, created.stderr)

                self.assertEqual(
                    self.run_cli_at(
                        local,
                        "milestone",
                        "add",
                        "--id",
                        "M6",
                        "--title",
                        "Parallel delivery",
                    ),
                    0,
                    self.err,
                )
                self.assertEqual(
                    self.run_cli_at(
                        incoming,
                        "task",
                        "add",
                        "--type",
                        "test",
                        "--title",
                        "Verify parallel delivery",
                        "--req",
                        "REQ-001",
                    ),
                    0,
                    self.err,
                )
                self.git_commit_all(local)
                self.git_commit_all(incoming)
                merged = subprocess.run(
                    [
                        "git",
                        "-c",
                        "user.name=SDLC Test",
                        "-c",
                        "user.email=sdlc-test@example.invalid",
                        "merge",
                        "incoming",
                    ],
                    cwd=local,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(merged.returncode, 1, merged.stdout + merged.stderr)
                unmerged_paths = subprocess.run(
                    ["git", "diff", "--name-only", "--diff-filter=U"],
                    cwd=local,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout.splitlines()
                self.assertTrue(unmerged_paths, merged.stdout + merged.stderr)

                def tracker_snapshot():
                    state = local / ".sdlc"
                    return {
                        path.relative_to(state).as_posix(): path.read_bytes()
                        for path in state.rglob("*")
                        if path.is_file()
                    }

                before_preview = tracker_snapshot()
                self.assertEqual(self.run_cli_at(local, "state", "reconcile"), 0, self.err)
                self.assertIn("Preview only", self.out)
                self.assertEqual(tracker_snapshot(), before_preview)
                self.assertEqual(
                    self.run_cli_at(local, "state", "reconcile", "--apply"),
                    0,
                    self.err,
                )
                self.assertIn("Reconciled .sdlc/history.jsonl", self.out)

                state = sdlc.Store(local).load_all()
                self.assertEqual(
                    {task["title"] for task in state.tasks},
                    {"Document Stockroom", "Verify parallel delivery"},
                )
                self.assertEqual(
                    [milestone["id"] for milestone in state.milestones],
                    ["M6"],
                )
                events = [
                    json.loads(line)
                    for line in (local / ".sdlc" / "history.jsonl")
                    .read_text(encoding="utf-8")
                    .splitlines()
                    if line.strip()
                ]
                self.assertEqual(events[:len(base_events)], base_events)
                self.assertEqual(
                    sum(event.get("event") == "gate-approve" and event.get("gate") == "G1"
                        for event in events),
                    1,
                )
                self.assertFalse(
                    any(event.get("gate") == "G3" for event in events)
                )
                external_evidence = json.loads(
                    (local / ".sdlc" / "external-evidence.json").read_text(
                        encoding="utf-8"
                    )
                )
                self.assertEqual(
                    external_evidence["entries"][0]["provenance_status"],
                    "unverified",
                )
                self.assertEqual(
                    external_evidence["entries"][0]["source_revision"],
                    source_revision,
                )
                for relative, content in existing_files.items():
                    self.assertEqual((local / relative).read_bytes(), content, relative)

                self.assertEqual(
                    subprocess.run(
                        ["git", "add", ".sdlc"],
                        cwd=local,
                        capture_output=True,
                        text=True,
                    ).returncode,
                    0,
                )
                unresolved = subprocess.run(
                    ["git", "diff", "--name-only", "--diff-filter=U"],
                    cwd=local,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(unresolved.stdout.strip(), "")
                self.assertEqual(self.run_cli_at(local, "validate"), 0, self.err)
                self.assertNotIn("ERROR", self.out)


class TaskBatchAuthorizationTest(TrackerCase):
    def prepare_batch_scope(self, count=2, included=None):
        self.approve_planning_fixture()
        task_ids = []
        for index in range(count):
            args = [
                "task", "add", "--type", "doc", "--title", f"Document batch item {index + 1}",
                "--req", "REQ-001",
            ]
            if task_ids and index:
                args.extend(("--depends", task_ids[-1]))
            self.assertEqual(self.run_cli(*args), 0, self.err)
            task_ids.append(f"T-{index + 1:03d}")
        self.approve("G2")
        plan_dir = self.root / "docs" / "plan"
        plan_dir.mkdir(parents=True, exist_ok=True)
        planned_ids = task_ids if included is None else included
        plan_path = plan_dir / "delivery-plan.md"
        plan_path.write_text(
            "# Delivery plan\n"
            + "\n".join(f"| {task_id} | Batch item |" for task_id in planned_ids)
            + "\n\nT-003 is discussed here, but prose is not a task entry.\n",
            encoding="utf-8",
        )
        self.assertEqual(
            self.run_cli(
                "gate", "request", "G3", "--artifact", "docs/plan/delivery-plan.md",
                "--summary", "Approve batch planning fixture",
            ),
            0,
            self.err,
        )
        self.assertEqual(
            self.human("gate", "approve", "G3", "--by", "Pat", typed="APPROVE G3"),
            0,
            self.err,
        )
        return task_ids

    def plan_batch(self, *task_ids, scopes=None):
        args = ["task", "batch", "plan"]
        for task_id in task_ids:
            args.extend(("--task", task_id))
        if scopes is None:
            scopes = {
                task_id: [f"docs/batch/{task_id}.md"] for task_id in task_ids
            }
        for task_id, paths in scopes.items():
            for path in paths:
                args.extend(("--scope", f"{task_id}={path}"))
        self.assertEqual(self.run_cli(*args), 0, self.err)
        return json.loads(self.out)

    def authorize_batch(self, plan):
        phrase = f"AUTHORIZE BATCH {plan['id']} {plan['plan_fingerprint']}"
        self.assertEqual(
            self.human(
                "task", "batch", "authorize", plan["id"], "--by", "Pat", typed=phrase,
            ),
            0,
            self.err,
        )

    def init_batch_git(self):
        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True, text=True)
        self.git_commit_all(self.root)

    def test_req_072_plan_is_bound_to_g3_and_dependency_order(self):
        task_ids = self.prepare_batch_scope()
        batch_path = self.root / ".sdlc" / sdlc.BATCHES_FILENAME
        self.assertFalse(batch_path.exists())
        self.assertEqual(self.run_cli("task", "list"), 0, self.err)
        self.assertFalse(batch_path.exists())
        legacy_state = sdlc.load_batch_state(sdlc.Store(self.root).load_all())
        self.assertEqual(legacy_state, {"version": 1, "batches": []})
        self.assertFalse(batch_path.exists())

        plan = self.plan_batch(*reversed(task_ids))

        self.assertEqual(plan["task_ids"], list(reversed(task_ids)))
        self.assertEqual(plan["dependency_order"], task_ids)
        self.assertEqual(plan["status"], "planned")
        self.assertEqual(
            plan["task_paths"],
            {task_id: [f"docs/batch/{task_id}.md"] for task_id in reversed(task_ids)},
        )
        self.assertRegex(plan["g3_fingerprint"], r"^[0-9a-f]{64}$")
        self.assertRegex(plan["plan_fingerprint"], r"^[0-9a-f]{64}$")
        state = json.loads(batch_path.read_text(encoding="utf-8"))
        self.assertEqual(state["batches"][0]["task_fingerprints"].keys(), set(task_ids))
        self.assertEqual(state["batches"][0]["status"], "planned")

    def test_req_072_rejects_unplanned_tasks_and_incomplete_dependencies(self):
        task_ids = self.prepare_batch_scope(count=3, included=["T-001", "T-002"])

        self.assertEqual(
            self.run_cli(
                "task", "batch", "plan", "--task", task_ids[2],
                "--scope", f"{task_ids[2]}=docs/batch/T-003.md",
            ),
            2,
        )
        self.assertIn("not listed in the approved G3 delivery plan", self.err)
        self.assertEqual(
            self.run_cli(
                "task", "batch", "plan", "--task", task_ids[1],
                "--scope", f"{task_ids[1]}=docs/batch/T-002.md",
            ),
            2,
        )
        self.assertIn("depends on unfinished task", self.err)
        self.assertFalse((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).exists())

    def test_req_072_refuses_authorization_when_task_scope_is_stale(self):
        task_ids = self.prepare_batch_scope()
        plan = self.plan_batch(*task_ids)
        tasks_path = self.root / ".sdlc" / "tasks.json"
        tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
        tasks[0]["title"] = "Changed after batch planning"
        tasks_path.write_text(json.dumps(tasks, indent=2) + "\n", encoding="utf-8")

        self.assertEqual(
            self.run_cli("task", "batch", "authorize", plan["id"], "--by", "Pat"),
            2,
        )
        self.assertIn("is stale", self.err)
        state = json.loads((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(state["batches"][0]["status"], "planned")
        self.assertIsNone(state["batches"][0]["authorized_by"])

    def test_req_072_authorization_is_typed_and_single_use(self):
        task_ids = self.prepare_batch_scope()
        plan = self.plan_batch(*task_ids)
        phrase = f"AUTHORIZE BATCH {plan['id']} {plan['plan_fingerprint']}"
        authorize = ("task", "batch", "authorize", plan["id"], "--by", "Pat")

        self.assertEqual(self.human(*authorize, typed="APPROVE"), 2)
        self.assertIn("Confirmation text did not match", self.err)
        self.assertEqual(
            self.human(*authorize, typed=phrase),
            0,
            self.err,
        )
        self.assertIn("one-use batch authorization", self.out)
        self.assertEqual(
            self.run_cli("task", "batch", "authorize", plan["id"], "--by", "Pat"),
            2,
        )
        self.assertIn("not awaiting authorization", self.err)
        state = json.loads((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).read_text(encoding="utf-8"))
        batch = state["batches"][0]
        self.assertEqual(batch["status"], "authorized")
        self.assertEqual(batch["authorized_by"], "Pat")
        self.assertTrue(batch["authorized_at"])
        self.assertEqual(sdlc.Store(self.root).load_all().tasks[0]["status"], "todo")
        events = sdlc.Store(self.root).history()
        authorization_events = [
            event for event in events
            if event.get("event") == "task-batch-authorize" and event.get("id") == plan["id"]
        ]
        self.assertEqual(len(authorization_events), 1)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

        batch["authorized_by"] = "Unrecorded owner"
        (self.root / ".sdlc" / sdlc.BATCHES_FILENAME).write_text(
            json.dumps(state), encoding="utf-8"
        )
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("does not match its task-batch-authorize history", self.out)

    def test_req_072_refuses_authorization_when_g3_artifact_changes(self):
        plan = self.plan_batch(*self.prepare_batch_scope())
        plan_path = self.root / "docs" / "plan" / "delivery-plan.md"
        with plan_path.open("a", encoding="utf-8") as stream:
            stream.write("Unreviewed edit\n")
        self.assertEqual(
            self.run_cli("task", "batch", "authorize", plan["id"], "--by", "Pat"),
            2,
        )
        self.assertIn("G3 artifact changed", self.err)

    def test_req_072_requires_exact_safe_path_per_task(self):
        task_ids = self.prepare_batch_scope()
        self.assertEqual(
            self.run_cli(
                "task", "batch", "plan", "--task", task_ids[0],
                "--scope", f"{task_ids[0]}=docs/**/guide.md",
            ),
            2,
        )
        self.assertIn("exact file path", self.err)
        self.assertEqual(
            self.run_cli(
                "task", "batch", "plan", "--task", task_ids[0],
                "--scope", f"{task_ids[0]}=.sdlc/tasks.json",
            ),
            2,
        )
        self.assertIn("cannot include tracker or Git internals", self.err)

    def test_req_072_batch_plan_has_no_arbitrary_task_count_limit(self):
        task_ids = self.prepare_batch_scope(count=12)

        plan = self.plan_batch(*task_ids)

        self.assertEqual(len(plan["task_ids"]), 12)
        self.assertEqual(len(plan["dependency_order"]), 12)

    def test_req_049_072_batch_run_enforces_path_scope_and_stops_without_completing_task(self):
        task_ids = self.prepare_batch_scope(count=1)
        plan = self.plan_batch(
            *task_ids,
            scopes={task_ids[0]: ["src/allowed.py"]},
        )
        self.authorize_batch(plan)
        self.init_batch_git()

        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.find(store.tasks, task_ids[0], "task")["status"], "in-progress")
        (self.root / "src").mkdir(exist_ok=True)
        (self.root / "src" / "allowed.py").write_text("permitted\n", encoding="utf-8")
        (self.root / "outside.txt").write_text("scope drift\n", encoding="utf-8")

        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 2)
        self.assertIn("out-of-scope worktree changes: outside.txt", self.out)
        state = json.loads((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).read_text(encoding="utf-8"))
        batch = state["batches"][0]
        self.assertEqual(batch["status"], "stopped")
        self.assertEqual(batch["completed_task_ids"], [])
        self.assertEqual(batch["active_task_id"], task_ids[0])
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.find(store.tasks, task_ids[0], "task")["status"], "in-progress")
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 2)
        self.assertIn("no unused authorization", self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_049_072_batch_run_advances_only_after_task_evidence_and_review(self):
        task_ids = self.prepare_batch_scope()
        plan = self.plan_batch(
            *task_ids,
            scopes={
                task_ids[0]: ["docs/batch/first.md"],
                task_ids[1]: ["docs/batch/second.md"],
            },
        )
        self.authorize_batch(plan)
        self.init_batch_git()

        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        self.assertIn(f"started {task_ids[0]}", self.out)
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        self.assertIn("waiting for", self.out)
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[0], "--status", "review",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[0], "--status", "done", "--evidence", "Synthetic verification passed",
        ), 0, self.err)
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        self.assertIn(f"started {task_ids[1]}", self.out)
        (self.root / "docs" / "batch").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "batch" / "first.md").write_text("first scope\n", encoding="utf-8")
        (self.root / "docs" / "batch" / "second.md").write_text("second scope\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[1], "--status", "review",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[1], "--status", "done", "--evidence", "Synthetic verification passed",
        ), 0, self.err)
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        state = json.loads((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(state["batches"][0]["status"], "completed")
        self.assertEqual(state["batches"][0]["completed_task_ids"], task_ids)
        self.assertEqual(state["batches"][0]["outstanding_task_ids"], [])
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_049_072_batch_stop_preserves_completed_task_evidence_and_requires_review(self):
        task_ids = self.prepare_batch_scope()
        plan = self.plan_batch(
            *task_ids,
            scopes={
                task_ids[0]: ["docs/batch/first.md"],
                task_ids[1]: ["docs/batch/second.md"],
            },
        )
        self.authorize_batch(plan)
        self.init_batch_git()

        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        self.assertIn("waiting for", self.out)
        (self.root / "docs" / "batch").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "batch" / "first.md").write_text("first scope\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[0], "--status", "review",
        ), 0, self.err)
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        self.assertIn("current status: review", self.out)
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[0], "--status", "done",
        ), 2)
        self.assertIn("evidence", self.err.casefold())
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        self.assertIn("current status: review", self.out)

        evidence = "Synthetic verification passed"
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[0], "--status", "done", "--evidence", evidence,
        ), 0, self.err)
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        (self.root / "outside.txt").write_text("out-of-scope change\n", encoding="utf-8")
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 2)
        self.assertIn("out-of-scope worktree changes: outside.txt", self.out)

        state = json.loads((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).read_text(encoding="utf-8"))
        batch = state["batches"][0]
        self.assertEqual(batch["status"], "stopped")
        self.assertEqual(batch["completed_task_ids"], [task_ids[0]])
        self.assertEqual(batch["active_task_id"], task_ids[1])
        self.assertEqual(batch["outstanding_task_ids"], [task_ids[1]])
        store = sdlc.Store(self.root).load_all()
        completed = store.find(store.tasks, task_ids[0], "task")
        self.assertEqual(completed["status"], "done")
        self.assertIn(evidence, completed["evidence"])
        self.assertEqual(store.find(store.tasks, task_ids[1], "task")["status"], "in-progress")
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_049_072_failed_task_verification_stops_batch(self):
        task_ids = self.prepare_batch_scope(count=1)
        plan = self.plan_batch(
            *task_ids,
            scopes={task_ids[0]: ["tests/allowed.py"]},
        )
        self.authorize_batch(plan)
        self.init_batch_git()
        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)

        platform = "windows" if sys.platform == "win32" else sys.platform
        self.assertEqual(self.run_cli(
            "verify", "add", "synthetic-failure", "--kind", "test",
            "--argv", platform,
            json.dumps([sys.executable, "-c", "raise SystemExit(1)"]),
            "--no-effects",
        ), 0, self.err)
        command = sdlc.select_verification_command(
            sdlc.Store(self.root).load_all(), "synthetic-failure"
        )
        self.assertEqual(self.human(
            "verify", "run", "synthetic-failure", "--task", task_ids[0],
            typed=f"RUN synthetic-failure {command['fingerprint']}",
        ), 1)
        state = json.loads((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).read_text(encoding="utf-8"))
        batch = state["batches"][0]
        self.assertEqual(batch["status"], "stopped")
        self.assertIn("returned failed", batch["stop_reason"])
        verification = [
            event for event in sdlc.Store(self.root).history()
            if event.get("event") == "verification-run"
        ][-1]
        self.assertEqual(verification["task_id"], task_ids[0])
        self.assertEqual(verification["result"], "failed")
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_038_072_stopping_batch_emits_one_sync_checkpoint_preview(self):
        task_ids = self.prepare_batch_scope(count=1)
        plan = self.plan_batch(*task_ids)
        self.authorize_batch(plan)

        with mock.patch.object(sdlc_cli.github_sync, "run_sync_checkpoint_preview") as preview:
            self.assertEqual(self.run_cli(
                "task", "batch", "stop", plan["id"], "--reason", "Owner stopped the batch"
            ), 0, self.err)

        preview.assert_called_once()
        self.assertEqual(preview.call_args.args[1], "batch")

    def test_req_038_072_batch_completion_emits_one_sync_checkpoint_preview(self):
        task_ids = self.prepare_batch_scope(count=1)
        plan = self.plan_batch(*task_ids)
        self.authorize_batch(plan)
        self.init_batch_git()

        self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)
        task_path = self.root / "docs" / "batch" / f"{task_ids[0]}.md"
        task_path.parent.mkdir(parents=True, exist_ok=True)
        task_path.write_text("completed in-scope work\n", encoding="utf-8")
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[0], "--status", "review",
        ), 0, self.err)
        self.assertEqual(self.run_cli(
            "task", "update", task_ids[0], "--status", "done",
            "--evidence", "Synthetic verification passed",
        ), 0, self.err)

        with mock.patch.object(sdlc_cli.github_sync, "run_sync_checkpoint_preview") as preview:
            self.assertEqual(self.run_cli("task", "batch", "run", plan["id"]), 0, self.err)

        preview.assert_called_once()
        self.assertEqual(preview.call_args.args[1], "batch")
        state = json.loads((self.root / ".sdlc" / sdlc.BATCHES_FILENAME).read_text(encoding="utf-8"))
        self.assertEqual(state["batches"][0]["status"], "completed")


class PendingSyncTest(TrackerCase):
    def test_req_038_072_checkpoint_preview_uses_full_read_only_sync(self):
        self.assertEqual(self.run_cli("project", "set", "octocat/42"), 0, self.err)
        s = sdlc.Store(self.root).load_all()

        with mock.patch.object(sdlc_cli.github_sync, "cmd_issues_sync") as sync:
            sync.return_value = 0
            sdlc.run_sync_checkpoint_preview(s, "batch")

        sync.assert_called_once()
        args = sync.call_args.args[0]
        self.assertTrue(args.dry_run)
        self.assertEqual(args.checkpoint, "batch")
        self.assertIsNone(args.grant_id)
        self.assertIsNone(args.repo)
        self.assertIsNone(args.project)

    def test_req_038_072_checkpoint_preview_skips_when_sync_is_not_configured(self):
        s = sdlc.Store(self.root).load_all()

        with mock.patch.object(sdlc_cli.github_sync, "cmd_issues_sync") as sync:
            sdlc.run_sync_checkpoint_preview(s, "batch")

        sync.assert_not_called()

    def test_req_038_072_pending_list_is_legacy_read_only(self):
        state_path = self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME

        self.assertEqual(self.run_cli("issues", "pending", "list"), 0, self.err)

        self.assertEqual(json.loads(self.out), [])
        self.assertFalse(state_path.exists())

    def test_req_038_072_action_id_overlap_does_not_replace_postcondition_verification(self):
        s = sdlc.Store(self.root).load_all()
        action_ids = [
            sdlc.autonomy_digest({"action": "issue-update:T-001:issue:title"}),
            sdlc.autonomy_digest({"action": "project-field-set:T-001:Status=Todo"}),
        ]
        records_sha256 = "a" * 64
        preview_sha256 = sdlc.pending_sync_fingerprint(
            "ScalableParimal/SDLC-Framework",
            "ScalableParimal/5",
            action_ids,
            records_sha256,
            "batch",
        )
        decision = (
            "issues", "pending", "record",
            "--repo", "ScalableParimal/SDLC-Framework",
            "--project", "ScalableParimal/5",
            "--checkpoint", "batch",
            "--decision", "declined",
            "--preview-sha256", preview_sha256,
            "--records-sha256", records_sha256,
            "--action-id", action_ids[0],
            "--action-id", action_ids[1],
        )
        self.assertEqual(
            self.human(*decision, typed=f"RECORD SYNC DECLINED {preview_sha256}"),
            0,
            self.err,
        )
        state_path = self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME
        state = json.loads(state_path.read_text(encoding="utf-8"))
        entry = state["entries"][0]
        self.assertEqual(entry["decision"], "declined")
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(len(entry["action_ids"]), 2)

        sync_action_ids = [action_ids[0]]
        sync_records_sha = "d" * 64
        sync_sha = sdlc.pending_sync_fingerprint(
            "ScalableParimal/SDLC-Framework",
            "ScalableParimal/5",
            sync_action_ids,
            sync_records_sha,
        )
        s.log(
            "issues-sync",
            repo="ScalableParimal/SDLC-Framework",
            project="ScalableParimal/5",
            action_ids=sync_action_ids,
            records_sha256=sync_records_sha,
            sync_sha256=sync_sha,
        )
        with mock.patch.object(sdlc_cli.github_project, "require_github_project_scope"), mock.patch.object(
            sdlc_cli.seams, "run_gh"
        ) as run_gh:
            self.assertEqual(self.run_cli("issues", "pending", "verify"), 0, self.err)
        run_gh.assert_not_called()
        self.assertIn("No supported postcondition descriptor", self.out)
        state = json.loads(state_path.read_text(encoding="utf-8"))
        entry = state["entries"][0]
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(entry["action_ids"], sorted(action_ids))
        self.assertEqual(entry["resolved_action_ids"], [])
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_038_072_failed_apply_records_actions_without_resolving_other_targets(self):
        action = "update #7 (T-007): issue:title"
        postcondition = {
            "kind": "issue-fields",
            "number": 7,
            "fields": {"title_sha256": hashlib.sha256(b"expected").hexdigest()},
        }

        def partial_failure(args):
            args._sync_actions.append(action)
            args._sync_action_outcomes = []
            action_outcome = sdlc.sync_action_outcome(action, postcondition)
            action_outcome["outcome"] = "applied"
            args._sync_action_outcomes.append(action_outcome)
            raise sdlc.SdlcError("Synthetic partial sync failure")

        with mock.patch.object(sdlc_cli.seams, "run_gh", return_value='["project"]'), mock.patch.object(
            sdlc_cli.github_sync, "_cmd_issues_sync", side_effect=partial_failure
        ):
            self.assertEqual(self.run_cli(
                "issues", "sync", "--repo", "ScalableParimal/SDLC-Framework",
                "--project", "ScalableParimal/5",
            ), 2)
        self.assertIn("Failed sync actions recorded as pending", self.err)
        state = json.loads(
            (self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME).read_text(encoding="utf-8")
        )
        entry = state["entries"][0]
        self.assertEqual(entry["decision"], "failed")
        self.assertIsNone(entry["records_sha256"])
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(entry["action_ids"], sdlc.sync_action_ids([action]))
        history = sdlc.Store(self.root).load_all().history()
        recorded = [
            event for event in history
            if event.get("event") == "issues-pending-record"
        ][-1]
        self.assertEqual(recorded["action_outcomes"], [{
            "action_id": entry["action_ids"][0],
            "outcome": "applied",
            "postcondition": postcondition,
        }])
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_038_072_verified_issue_postcondition_resolves_without_sync_overlap_or_writes(self):
        repository = "ScalableParimal/SDLC-Framework"
        project = "ScalableParimal/5"
        action = "update #7 (T-007): issue:body"
        expected_body = "Expected body"
        outcome = sdlc.sync_action_outcome(action, {
            "kind": "issue-fields",
            "number": 7,
            "fields": {
                "body_sha256": hashlib.sha256(expected_body.encode("utf-8")).hexdigest(),
            },
        })
        outcome["outcome"] = "applied"
        store = sdlc.Store(self.root).load_all()
        entry = sdlc.record_pending_sync(
            store,
            repository=repository,
            project=project,
            checkpoint="manual",
            decision="failed",
            action_ids=sdlc.sync_action_ids([action]),
            records_sha256=None,
            action_outcomes=[outcome],
        )
        self.assertIsNotNone(entry)

        with mock.patch.object(sdlc_cli.github_project, "require_github_project_scope"), mock.patch.object(
            sdlc_cli.seams, "run_gh", return_value=json.dumps({
                "id": "ISSUE_NODE_7",
                "number": 7,
                "state": "OPEN",
                "title": "Work",
                "body": expected_body,
                "labels": [],
                "milestone": None,
                "parent": None,
            }),
        ) as run_gh:
            self.assertEqual(self.run_cli("issues", "pending", "verify"), 0, self.err)

        self.assertEqual(run_gh.call_count, 1)
        self.assertEqual(run_gh.call_args.args[0][:3], ["issue", "view", "7"])
        state = json.loads(
            (self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME).read_text(encoding="utf-8")
        )
        self.assertEqual(state["entries"][0]["status"], "resolved")
        self.assertEqual(state["entries"][0]["action_ids"], [])
        self.assertEqual(state["entries"][0]["resolved_action_ids"], [outcome["action_id"]])
        self.assertIn("verified", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_038_072_verified_project_field_uses_only_read_queries(self):
        repository = "ScalableParimal/SDLC-Framework"
        project = "ScalableParimal/5"
        expected_value = "In progress"
        action = "set #7 (T-007) Project field Status=In progress"
        outcome = sdlc.sync_action_outcome(action, {
            "kind": "project-field",
            "project": project,
            "issue_number": 7,
            "field": "Status",
            "value_type": "SINGLE_SELECT",
            "value_sha256": hashlib.sha256(expected_value.encode("utf-8")).hexdigest(),
        })
        outcome["outcome"] = "unknown"
        store = sdlc.Store(self.root).load_all()
        sdlc.record_pending_sync(
            store,
            repository=repository,
            project=project,
            checkpoint="manual",
            decision="failed",
            action_ids=sdlc.sync_action_ids([action]),
            records_sha256=None,
            action_outcomes=[outcome],
        )
        project_data = {
            "id": "PROJECT_NODE",
            "fields": {"nodes": [{
                "id": "STATUS_FIELD",
                "name": "Status",
                "__typename": "ProjectV2SingleSelectField",
                "options": [{"id": "IN_PROGRESS", "name": expected_value}],
            }]},
        }
        project_items = [{
            "id": "ITEM_NODE",
            "content": {"id": "ISSUE_NODE_7"},
            "fieldValues": {"nodes": [{
                "field": {"id": "STATUS_FIELD", "name": "Status"},
                "name": expected_value,
                "optionId": "IN_PROGRESS",
            }]},
        }]

        with mock.patch.object(sdlc_cli.github_project, "require_github_project_scope"), mock.patch.object(
            sdlc_cli.seams, "run_gh", return_value=json.dumps({
                "id": "ISSUE_NODE_7",
                "number": 7,
                "state": "OPEN",
                "title": "Work",
                "body": "Body",
                "labels": [],
                "milestone": None,
                "parent": None,
            }),
        ) as run_gh, mock.patch.object(
            sdlc_cli.github_project, "load_github_project", return_value=project_data
        ) as load_project, mock.patch.object(
            sdlc_cli.github_project, "load_github_project_items", return_value=project_items
        ) as load_items:
            self.assertEqual(self.run_cli("issues", "pending", "verify"), 0, self.err)

        self.assertEqual(run_gh.call_count, 1)
        self.assertEqual(run_gh.call_args.args[0][:3], ["issue", "view", "7"])
        load_project.assert_called_once_with(project)
        load_items.assert_called_once_with("PROJECT_NODE")
        state = json.loads(
            (self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME).read_text(encoding="utf-8")
        )
        self.assertEqual(state["entries"][0]["status"], "resolved")
        self.assertIn("verified", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_038_072_unconfirmed_postcondition_remains_pending(self):
        repository = "ScalableParimal/SDLC-Framework"
        project = "ScalableParimal/5"
        action = "update #7 (T-007): issue:title"
        outcome = sdlc.sync_action_outcome(action, {
            "kind": "issue-fields",
            "number": 7,
            "fields": {
                "title_sha256": hashlib.sha256(b"Expected title").hexdigest(),
            },
        })
        store = sdlc.Store(self.root).load_all()
        sdlc.record_pending_sync(
            store,
            repository=repository,
            project=project,
            checkpoint="manual",
            decision="failed",
            action_ids=sdlc.sync_action_ids([action]),
            records_sha256=None,
            action_outcomes=[outcome],
        )

        with mock.patch.object(sdlc_cli.github_project, "require_github_project_scope"), mock.patch.object(
            sdlc_cli.seams, "run_gh", return_value=json.dumps({
                "id": "ISSUE_NODE_7",
                "number": 7,
                "state": "OPEN",
                "title": "Different title",
                "body": "Body",
                "labels": [],
                "milestone": None,
                "parent": None,
            }),
        ):
            self.assertEqual(self.run_cli("issues", "pending", "verify"), 0, self.err)

        state = json.loads(
            (self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME).read_text(encoding="utf-8")
        )
        self.assertEqual(state["entries"][0]["status"], "pending")
        self.assertEqual(state["entries"][0]["action_ids"], sdlc.sync_action_ids([action]))
        self.assertEqual(state["entries"][0]["resolved_action_ids"], [])
        self.assertIn("do not match", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_038_072_clean_dry_run_does_not_resolve_unapplied_actions(self):
        repository = "ScalableParimal/SDLC-Framework"
        project = "ScalableParimal/5"
        action_ids = [
            sdlc.autonomy_digest({"action": "issue-update:T-001:issue:title"}),
            sdlc.autonomy_digest({"action": "project-field-set:T-001:Status=Todo"}),
        ]
        records_sha256 = "a" * 64
        preview_sha256 = sdlc.pending_sync_fingerprint(
            repository, project, action_ids, records_sha256, "batch",
        )
        decision = (
            "issues", "pending", "record",
            "--repo", repository,
            "--project", project,
            "--checkpoint", "batch",
            "--decision", "unapplied",
            "--preview-sha256", preview_sha256,
            "--records-sha256", records_sha256,
            "--action-id", action_ids[0],
            "--action-id", action_ids[1],
        )
        self.assertEqual(
            self.human(*decision, typed=f"RECORD SYNC UNAPPLIED {preview_sha256}"),
            0,
            self.err,
        )
        state_path = self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME
        state = json.loads(state_path.read_text(encoding="utf-8"))
        entry = state["entries"][0]
        self.assertEqual(entry["decision"], "unapplied")
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(set(entry["action_ids"]), set(action_ids))

        def clean_preview(args):
            args._sync_plan = {
                "actions": [],
                "records_sha256": "b" * 64,
                "counts": {},
            }
            return 0

        with mock.patch.object(sdlc_cli.github_project, "require_github_project_scope"), mock.patch.object(
            sdlc_cli.github_sync, "_cmd_issues_sync", side_effect=clean_preview
        ):
            self.assertEqual(self.run_cli(
                "issues", "sync", "--dry-run",
                "--repo", repository, "--project", project,
            ), 0, self.err)
        state = json.loads(state_path.read_text(encoding="utf-8"))
        entry = state["entries"][0]
        self.assertEqual(entry["status"], "pending")
        self.assertEqual(set(entry["action_ids"]), set(action_ids))
        self.assertEqual(entry["resolved_action_ids"], [])
        self.assertEqual(self.run_cli("validate"), 0, self.out)


class StateReconcileUnitTest(TrackerCase):
    def test_req_038_072_reconciles_pending_sync_records_atomically(self):
        state_path = f".sdlc/{sdlc.PENDING_SYNC_FILENAME}"
        self.assertEqual(sdlc.RECONCILE_STATE_FILES[state_path], "sync")
        base = {
            "version": sdlc.PENDING_SYNC_VERSION,
            "entries": [{
                "id": "PS-001",
                "status": "pending",
                "action_ids": ["a" * 64],
            }],
        }
        ours = {
            "version": sdlc.PENDING_SYNC_VERSION,
            "entries": [
                {"id": "PS-001", "status": "resolved", "action_ids": []},
                {"id": "PS-002", "status": "pending", "action_ids": ["b" * 64]},
            ],
        }
        theirs = {
            "version": sdlc.PENDING_SYNC_VERSION,
            "entries": [
                {"id": "PS-001", "status": "pending", "action_ids": ["a" * 64]},
                {"id": "PS-003", "status": "pending", "action_ids": ["c" * 64]},
            ],
        }
        conflicts = []

        merged = sdlc._reconcile_merge_json(
            state_path, "sync", base, ours, theirs, conflicts
        )

        self.assertEqual(conflicts, [])
        self.assertEqual(
            [entry["id"] for entry in merged["entries"]],
            ["PS-001", "PS-002", "PS-003"],
        )
        self.assertEqual(merged["entries"][0]["status"], "resolved")

        conflict = []
        sdlc._reconcile_merge_json(
            state_path,
            "sync",
            base,
            {
                "version": sdlc.PENDING_SYNC_VERSION,
                "entries": [{"id": "PS-001", "status": "resolved", "action_ids": []}],
            },
            {
                "version": sdlc.PENDING_SYNC_VERSION,
                "entries": [{"id": "PS-001", "status": "failed", "action_ids": ["a" * 64]}],
            },
            conflict,
        )
        self.assertIn("changed differently", conflict[0])

    def test_req_055_merges_disjoint_record_edits_and_independent_additions(self):
        base = [{"id": "T-001", "title": "Original", "status": "todo"}]
        ours = [
            {"id": "T-001", "title": "Updated title", "status": "todo"},
            {"id": "T-002", "title": "Local addition"},
        ]
        theirs = [
            {"id": "T-001", "title": "Original", "status": "in-progress"},
            {"id": "T-003", "title": "Incoming addition"},
        ]
        conflicts = []

        merged = sdlc._reconcile_merge_records(
            base, ours, theirs, ".sdlc/tasks.json", conflicts
        )

        self.assertEqual(conflicts, [])
        self.assertEqual(
            merged,
            [
                {"id": "T-001", "title": "Updated title", "status": "in-progress"},
                {"id": "T-002", "title": "Local addition"},
                {"id": "T-003", "title": "Incoming addition"},
            ],
        )

    def test_req_055_blocks_id_collision_and_deletion_edit_conflict(self):
        collision = []
        sdlc._reconcile_merge_records(
            [],
            [{"id": "T-001", "title": "Local"}],
            [{"id": "T-001", "title": "Incoming"}],
            ".sdlc/tasks.json",
            collision,
        )
        deletion = []
        sdlc._reconcile_merge_records(
            [{"id": "T-001", "title": "Original"}],
            [],
            [{"id": "T-001", "title": "Changed"}],
            ".sdlc/tasks.json",
            deletion,
        )

        self.assertIn("ID collision", collision[0])
        self.assertIn("T-001", deletion[0])
        self.assertIn("changed differently", deletion[0])

    def test_req_055_treats_gate_decisions_as_atomic_scopes(self):
        base = {"gates": {"G1": {"status": "pending", "artifacts": ["srs.md"]}}}
        ours = {"gates": {"G1": {"status": "approved", "artifacts": ["srs.md"]}}}
        theirs = {"gates": {"G1": {"status": "pending", "artifacts": ["revised.md"]}}}
        conflicts = []

        sdlc._reconcile_merge_json(
            ".sdlc/project.json", "project", base, ours, theirs, conflicts
        )

        self.assertEqual(len(conflicts), 1)
        self.assertIn(".gates:G1", conflicts[0])

    def test_req_055_merges_append_only_history_and_preserves_common_prefix(self):
        base = b'{"at":"2026-01-01T00:00:00+00:00","event":"init"}\n'
        ours = base + b'{"at":"2026-01-02T00:00:00+00:00","event":"task-add","id":"T-001"}\n'
        theirs = base + b'{"at":"2026-01-03T00:00:00+00:00","event":"task-add","id":"T-002"}\n'
        conflicts = []

        merged = sdlc._reconcile_merge_history(
            base, ours, theirs, ".sdlc/history.jsonl", conflicts
        )

        self.assertEqual(conflicts, [])
        self.assertTrue(merged.startswith(base))
        events = [json.loads(line) for line in merged.decode().splitlines()]
        self.assertEqual([event.get("id") for event in events[1:]], ["T-001", "T-002"])

    def test_req_055_preserves_repeated_identical_audit_occurrences(self):
        base = b'{"at":"2026-01-01T00:00:00+00:00","event":"init"}\n'
        event = b'{"at":"2026-01-02T00:00:00+00:00","event":"task-add","id":"T-001"}\n'
        ours = base + event + event
        conflicts = []

        merged = sdlc._reconcile_merge_history(
            base, ours, base, ".sdlc/history.jsonl", conflicts
        )

        self.assertEqual(conflicts, [])
        self.assertEqual(merged, base + event + event)

    def test_req_055_rejects_divergent_approval_events_on_same_scope(self):
        base = b'{"at":"2026-01-01T00:00:00+00:00","event":"init"}\n'
        ours = base + b'{"at":"2026-01-02T00:00:00+00:00","event":"gate-approve","gate":"G1"}\n'
        theirs = base + b'{"at":"2026-01-03T00:00:00+00:00","event":"gate-reject","gate":"G1"}\n'
        conflicts = []

        sdlc._reconcile_merge_history(
            base, ours, theirs, ".sdlc/history.jsonl", conflicts
        )

        self.assertIn("human decision events for gate G1", conflicts[0])

    def test_req_055_preview_without_active_merge_does_not_change_tracker(self):
        before = {
            path.name: path.read_bytes()
            for path in (self.root / ".sdlc").iterdir()
            if path.is_file()
        }

        self.assertEqual(self.run_cli("state", "reconcile"), 2)

        after = {
            path.name: path.read_bytes()
            for path in (self.root / ".sdlc").iterdir()
            if path.is_file()
        }
        self.assertEqual(after, before)


class CliOutputEncodingTest(TrackerCase):
    def test_bug_016_req_079_cli_output_survives_cp1252_stdout(self):
        self.assertEqual(self.run_cli("cr", "add", "--title", "Move A \u2192 B", "--requester",
                                      "Pat", "--reason", "Encoding check", "--req", "REQ-001"), 0,
                         self.err)
        env = {k: v for k, v in os.environ.items()
               if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
        env.update({"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
        script = Path(__file__).resolve().parent / "sdlc.py"
        result = subprocess.run(
            [sys.executable, str(script), "--root", str(self.root), "cr", "list"],
            env=env, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr.decode("cp1252", "replace"))
        self.assertIn(b"Move A ? B", result.stdout)


class IssuesImportTest(TrackerCase):
    def setUp(self):
        super().setUp()
        self.run_cli("req", "add", "--title", "Login support")
        self.approve("G1")
        self.issue = {
            "number": 42,
            "title": "Implement login support",
            "body": "See REQ-001 and unrelated REQ-999.",
            "state": "OPEN",
            "labels": [],
        }

    def import_issue(self, gh, *extra):
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            return self.run_cli(
                "issues", "import", "--repo", "OctoCat/Sample",
                "--number", "42", *extra,
            )

    def tracker_snapshot(self):
        return {
            path.name: path.read_bytes()
            for path in (self.root / ".sdlc").iterdir()
            if path.is_file()
        }

    def test_req_054_issue_import_preview_is_read_only_and_shows_candidates(self):
        gh = FakeGh([self.issue])
        before = self.tracker_snapshot()

        self.assertEqual(self.import_issue(gh), 0, self.err)

        self.assertIn("octocat/sample#42", self.out)
        self.assertIn("Candidate requirement links: REQ-001", self.out)
        self.assertIn("Owner-selected requirement links: none", self.out)
        self.assertIn("Preview only; no tracker or GitHub changes made.", self.out)
        self.assertEqual(gh.calls[0][:2], ["issue", "view"])
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(self.tracker_snapshot(), before)

    def test_req_054_issue_import_requires_explicit_type_and_maps_only_selected_requirements(self):
        gh = FakeGh([self.issue])

        self.assertEqual(
            self.import_issue(gh, "--apply", "--type", "bug", "--req", "REQ-001"),
            0,
            self.err,
        )

        tasks = json.loads((self.root / ".sdlc" / "tasks.json").read_text(encoding="utf-8"))
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["type"], "bug")
        self.assertEqual(tasks[0]["requirements"], ["REQ-001"])
        self.assertEqual(tasks[0]["source_issue"], "octocat/sample#42")
        self.assertNotIn("issue", tasks[0])
        self.assertEqual(gh.mutations(), [])
        self.assertIn("Imported octocat/sample#42 as T-001", self.out)

    def test_req_054_issue_import_requires_type_before_fetching_for_apply(self):
        gh = FakeGh([self.issue])

        self.assertEqual(self.import_issue(gh, "--apply"), 2)

        self.assertIn("requires an explicit --type", self.err)
        self.assertEqual(gh.calls, [])
        self.assertEqual(
            json.loads((self.root / ".sdlc" / "tasks.json").read_text(encoding="utf-8")),
            [],
        )

    def test_req_054_issue_sync_dry_run_can_preview_source_issue_adoption(self):
        gh = FakeGh([self.issue])
        self.assertEqual(
            self.import_issue(gh, "--apply", "--type", "bug", "--req", "REQ-001"),
            0,
            self.err,
        )
        before = self.tracker_snapshot()
        gh.calls.clear()

        def gh_without_managed_issues(args, stdin=None):
            if args[:2] == ["issue", "list"]:
                gh.calls.append(args)
                return "[]"
            return gh(args, stdin)

        with mock.patch.object(sdlc_cli.seams, "run_gh", gh_without_managed_issues):
            self.assertEqual(
                self.run_cli("issues", "sync", "--repo", "octocat/sample", "--dry-run"),
                0,
                self.err,
            )

        self.assertIn("update #42 (T-001)", self.out)
        self.assertTrue(any(call[:2] == ["issue", "view"] for call in gh.calls))
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(self.tracker_snapshot(), before)

    def test_req_054_issue_import_is_idempotent_across_repository_case(self):
        gh = FakeGh([self.issue])
        self.assertEqual(
            self.import_issue(gh, "--apply", "--type", "bug", "--req", "REQ-001"),
            0,
            self.err,
        )
        first_tasks = json.loads(
            (self.root / ".sdlc" / "tasks.json").read_text(encoding="utf-8")
        )
        gh_calls = list(gh.calls)

        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(
                self.run_cli(
                    "issues", "import", "--repo", "octocat/sample", "--number", "42",
                    "--apply", "--type", "doc",
                ),
                0,
                self.err,
            )

        self.assertIn("already imported as T-001 [bug]", self.out)
        self.assertEqual(gh.calls, gh_calls)
        self.assertEqual(
            json.loads((self.root / ".sdlc" / "tasks.json").read_text(encoding="utf-8")),
            first_tasks,
        )
        self.assertEqual(gh.mutations(), [])

    def test_req_054_issue_identity_includes_repository_not_only_number(self):
        gh = FakeGh([self.issue])

        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(
                self.run_cli(
                    "issues", "import", "--repo", "octocat/sample", "--number", "42",
                    "--apply", "--type", "bug",
                ),
                0,
                self.err,
            )
            self.assertEqual(
                self.run_cli(
                    "issues", "import", "--repo", "another/project", "--number", "42",
                    "--apply", "--type", "chore",
                ),
                0,
                self.err,
            )

        tasks = json.loads((self.root / ".sdlc" / "tasks.json").read_text(encoding="utf-8"))
        self.assertEqual(
            [task["source_issue"] for task in tasks],
            ["octocat/sample#42", "another/project#42"],
        )
        self.assertTrue(all("issue" not in task for task in tasks))
        self.assertEqual(len([call for call in gh.calls if call[:2] == ["issue", "view"]]), 2)
        self.assertEqual(gh.mutations(), [])

    def test_req_054_validate_rejects_duplicate_source_issue_identity(self):
        gh = FakeGh([self.issue])
        self.assertEqual(
            self.import_issue(gh, "--apply", "--type", "bug", "--req", "REQ-001"),
            0,
            self.err,
        )
        tasks_path = self.root / ".sdlc" / "tasks.json"
        tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
        duplicate = dict(tasks[0], id="T-002")
        tasks.append(duplicate)
        tasks_path.write_text(json.dumps(tasks), encoding="utf-8")

        self.assertEqual(self.run_cli("validate"), 1)

        self.assertIn("Duplicate source issue identity octocat/sample#42", self.out)


class IssuesSyncTest(TrackerCase):
    def sync(self, gh, *extra):
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            return self.run_cli("issues", "sync", *extra)

    def prepare_github_sync_grant(self, gh, create_issues=True, fields=None):
        self.assertEqual(self.run_cli("project", "set", "octocat/42"), 0, self.err)
        self.assertEqual(self.human(
            "autonomy", "set-profile", "balanced", "--by", "Pat",
            typed="AUTONOMY SET-PROFILE balanced",
        ), 0, self.err)
        args = [
            "autonomy", "grant-sync", "--repository", "octocat/sample",
            "--project", "octocat/42", "--by", "Pat",
        ]
        if create_issues:
            args.append("--create-issues")
        for field in fields or []:
            args.extend(["--field", field])
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(self.human(
                *args, typed="AUTONOMY GRANT-SYNC AG-001",
            ), 0, self.err)

    def sync_project_schema(self, gh):
        for index, (name, kind) in enumerate(sdlc.PROJECT_FIELDS.items(), 1):
            field_name = "Tracker Type" if name == "Type" else name
            field = {
                "id": f"FIELD_{index}",
                "name": field_name,
                "__typename": (
                    "ProjectV2SingleSelectField" if kind == "SINGLE_SELECT" else "ProjectV2Field"
                ),
                "dataType": kind,
            }
            if kind == "SINGLE_SELECT":
                field["options"] = [
                    {"id": f"{name}_{option}", "name": option}
                    for option in sdlc.PROJECT_FIELD_OPTIONS[name]
                ]
            gh.project["fields"].append(field)

    def sync_labels(self, gh):
        gh.labels.update({
            sdlc.ISSUE_LABEL, "type:feature", "type:chore", "priority:should",
        })

    def test_req_072_grant_applies_only_fresh_allowed_issue_and_project_writes(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "chore", "--title", "Routine sync fixture"
        ), 0, self.err)
        gh = FakeGh()
        self.sync_project_schema(gh)
        self.sync_labels(gh)
        self.prepare_github_sync_grant(
            gh,
            fields=("project:Status", "project:Tracker Type", "project:Priority", "project:Requirement"),
        )

        self.assertEqual(self.sync(gh, "--grant", "AG-001"), 0, self.err)

        mutations = gh.mutations()
        self.assertEqual(mutations.count(["issue", "create"]), 2)
        self.assertTrue(mutations.count(["api", "graphql"]) >= 2)
        self.assertFalse(any(call[:2] in (
            ["issue", "edit"], ["issue", "close"], ["issue", "reopen"],
            ["label", "create"],
        ) for call in gh.calls))
        history = sdlc.Store(self.root).load_all().history()
        grant_uses = [event for event in history if event.get("event") == "autonomy-grant-use"]
        self.assertEqual(grant_uses[-1]["outcome"], "applied")
        self.assertRegex(grant_uses[-1]["plan_sha256"], r"^[0-9a-f]{64}$")
        self.assertNotIn("authorization", json.dumps(grant_uses[-1]))

    def test_req_072_grant_refuses_project_schema_changes_before_any_write(self):
        self.approve_planning_fixture()
        self.assertEqual(self.run_cli(
            "task", "add", "--type", "chore", "--title", "Routine sync fixture"
        ), 0, self.err)
        gh = FakeGh()
        self.sync_labels(gh)
        self.prepare_github_sync_grant(gh, fields=("project:Status", "project:Type"))

        self.assertEqual(self.sync(gh, "--grant", "AG-001"), 2)

        self.assertIn("per-run review is required", self.err)
        self.assertIn("create Project field", self.out)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(gh.issues, [])
        history = sdlc.Store(self.root).load_all().history()
        self.assertEqual(
            [event["outcome"] for event in history if event.get("event") == "autonomy-grant-use"],
            ["review-required"],
        )

    def test_req_072_grant_fails_closed_on_identity_target_and_policy_changes(self):
        gh = FakeGh()
        self.prepare_github_sync_grant(gh, fields=("issue:body", "project:Status"))

        gh.auth_login = "different-account"
        self.assertEqual(self.sync(gh, "--grant", "AG-001"), 2)
        self.assertIn("identity or authorization scopes changed", self.err)
        gh.auth_login = "octocat"

        self.assertEqual(self.sync(gh, "--grant", "AG-001", "--project", "octocat/43"), 2)
        self.assertIn("Project does not match", self.err)
        with mock.patch.object(sdlc_cli.core, "AUTONOMY_POLICY_VERSION", 2):
            self.assertEqual(self.sync(gh, "--grant", "AG-001"), 2)
        self.assertIn("stale-policy", self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_072_grant_refuses_a_plan_that_changes_between_previews(self):
        gh = FakeGh()
        self.prepare_github_sync_grant(gh, create_issues=True)
        first = {
            "sha256": "a" * 64,
            "actions": ["create issue for T-001: [T-001] Work"],
            "output": "Dry run: one planned create\n",
            "counts": {},
        }
        changed = dict(first, sha256="b" * 64)
        with mock.patch.object(sdlc_cli.github_sync, "capture_github_sync_plan", side_effect=[first, changed]):
            self.assertEqual(self.sync(gh, "--grant", "AG-001"), 2)

        self.assertIn("plan changed after preview", self.err)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(gh.issues, [])

    def test_req_072_grant_rejects_close_reopen_unlink_and_unapproved_fields(self):
        grant = {
            "scope": {
                "create_issues": True,
                "fields": ["issue:body", "project:Status"],
            }
        }
        allowed = [
            "create issue for T-001: [T-001] Work",
            "add planned issue T-001 to GitHub Project octocat/42",
            "set planned issue T-001 Project field Status=Todo",
            "update #9 (T-009): issue:body",
            "set #10 (T-010) Project field Status=In progress",
        ]
        self.assertEqual(sdlc.evaluate_github_sync_grant(allowed, grant, "octocat/42"), [])
        actions = [
            "create issue for T-001: [T-001] Work",
            "close #1 (T-001 is complete or cancelled)",
            "reopen #2: T-002 is active in the tracker",
            "remove parent from #3 (T-003)",
            "create Project field Tracker Type (SINGLE_SELECT)",
            "set #4 (T-004) Project field Requirement=REQ-001",
            "update #5 (T-005): issue:title",
        ]

        denials = sdlc.evaluate_github_sync_grant(actions, grant, "octocat/42")

        self.assertEqual(len(denials), 6)
        self.assertTrue(any("close" in item for item in denials))
        self.assertTrue(any("reopen" in item for item in denials))
        self.assertTrue(any("unlink" in item for item in denials))
        self.assertTrue(any("Project field" in item for item in denials))

    def test_req_018_dry_run_counts_close_after_creating_cancelled_issue(self):
        self.approve_planning_fixture()
        self.run_cli("task", "add", "--type", "chore", "--title", "Cancelled work")
        self.run_cli("task", "update", "T-001", "--status", "cancelled")
        gh = FakeGh()

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("[dry-run] create issue for T-001", self.out)
        self.assertIn("[dry-run] close new issue for T-001", self.out)
        self.assertIn("Dry run: created=2, updated=0, closed=1", self.out)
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
        self.approve("G1")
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

        for gate in ("G2", "G3"):
            self.approve(gate)
        self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "pytest: 3 passed")
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0)
        self.assertEqual(
            gh.mutations(),
            [["issue", "edit"], ["issue", "close"], ["issue", "edit"], ["issue", "close"]],
        )
        self.assertIn("pytest: 3 passed", gh.issues[1]["body"])

    def test_req_038_072_partial_sync_preserves_applied_action_outcomes(self):
        self.run_cli("req", "add", "--title", "Track work", "--acceptance", "issues stay traceable")
        self.approve("G1")
        self.run_cli("task", "add", "--title", "Implement sync tracking", "--req", "REQ-001")
        gh = FakeGh()
        gh.project_error = "Synthetic read failure after issue writes"

        self.assertEqual(self.sync(
            gh, "--repo", "octocat/sample", "--project", "octocat/42",
        ), 2)

        history = sdlc.Store(self.root).load_all().history()
        pending_events = [
            event for event in history
            if event.get("event") == "issues-pending-record"
        ]
        self.assertEqual(len(pending_events), 1)
        outcomes = pending_events[0]["action_outcomes"]
        self.assertTrue(outcomes)
        self.assertTrue(all(item["outcome"] == "applied" for item in outcomes))
        self.assertTrue(all(item["postcondition"] is not None for item in outcomes))
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_038_072_t2_synthetic_failure_and_read_only_recovery(self):
        self.run_cli("req", "add", "--title", "Track work", "--acceptance", "issues stay traceable")
        self.approve("G1")
        self.run_cli("task", "add", "--title", "Implement sync tracking", "--req", "REQ-001")
        gh = FakeGh()
        gh.project_error = "Synthetic Project read failure after issue writes"

        self.assertEqual(self.sync(
            gh, "--repo", "octocat/sample", "--project", "octocat/42",
        ), 2)
        history = sdlc.Store(self.root).load_all().history()
        pending_event = [
            event for event in history
            if event.get("event") == "issues-pending-record"
        ][-1]
        self.assertTrue(pending_event["action_outcomes"])
        self.assertTrue(all(
            outcome["outcome"] == "applied"
            for outcome in pending_event["action_outcomes"]
        ))

        gh.project_error = None
        mutations_before_verify = gh.mutations()
        with mock.patch.object(sdlc_cli.seams, "run_gh", side_effect=gh):
            self.assertEqual(self.run_cli("issues", "pending", "verify"), 0, self.err)

        self.assertEqual(gh.mutations(), mutations_before_verify)
        state = json.loads(
            (self.root / ".sdlc" / sdlc.PENDING_SYNC_FILENAME).read_text(encoding="utf-8")
        )
        self.assertEqual(state["entries"][0]["status"], "resolved")
        self.assertIn("verified", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out)

    def test_req_015_sync_creates_and_reconciles_milestone_requirement_and_task_issues(self):
        self.run_cli("req", "add", "--title", "Track work", "--acceptance", "milestones are visible")
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation")
        self.run_cli(
            "task", "add", "--title", "Implement milestone tracking", "--req", "REQ-001",
            "--milestone", "M6",
        )
        self.run_cli("task", "add", "--type", "chore", "--title", "Unlinked task", "--milestone", "M6")
        gh = FakeGh()
        state_dir = self.root / ".sdlc"
        state_before_dry_run = {
            name: (state_dir / name).read_bytes()
            for name in ("milestones.json", "requirements.json", "tasks.json")
        }

        self.assertEqual(self.sync(gh, "--dry-run"), 0, self.err)
        self.assertIn("create issue for M6", self.out)
        self.assertIn("create issue for REQ-001", self.out)
        self.assertIn("link REQ-001 under M6", self.out)
        self.assertIn("link T-001 under REQ-001", self.out)
        self.assertEqual(gh.mutations(), [])
        task_state = json.loads((self.root / ".sdlc" / "tasks.json").read_text())
        self.assertTrue(all("issue" not in task for task in task_state))
        self.assertEqual(
            state_before_dry_run,
            {
                name: (state_dir / name).read_bytes()
                for name in ("milestones.json", "requirements.json", "tasks.json")
            },
        )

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
        milestone_state = json.loads((state_dir / "milestones.json").read_text())
        requirement_state = json.loads((state_dir / "requirements.json").read_text())
        task_state = json.loads((state_dir / "tasks.json").read_text())
        self.assertEqual(milestone_state[0]["issue"], gh.issues[0]["number"])
        self.assertEqual(requirement_state[0]["issue"], gh.issues[1]["number"])
        self.assertEqual(task_state[0]["issue"], gh.issues[2]["number"])
        self.assertEqual(task_state[1]["issue"], gh.issues[3]["number"])

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_015_parent_status_rollup_and_reopen(self):
        self.run_cli("req", "add", "--title", "Track work")
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation")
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

    def test_req_017_parent_rollup_uses_tracker_assignments_and_requirement_links(self):
        self.run_cli("project", "set", "octocat/42")
        self.run_cli("req", "add", "--title", "Primary requirement")
        self.run_cli("req", "add", "--title", "Secondary requirement")
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Earlier milestone")
        self.run_cli("milestone", "add", "--id", "M7", "--title", "Later milestone")
        self.run_cli(
            "task", "add", "--title", "Earlier task", "--req", "REQ-001",
            "--milestone", "M6",
        )
        self.run_cli(
            "task", "add", "--title", "Cross-parent task", "--req", "REQ-001",
            "--req", "REQ-002", "--milestone", "M7",
        )
        self.approve("G2")
        self.approve("G3")
        self.run_cli(
            "task", "update", "T-001", "--status", "done",
            "--evidence", "fixture completion",
        )
        self.run_cli(
            "task", "update", "T-002", "--status", "done",
            "--evidence", "fixture completion",
        )
        gh = FakeGh()

        self.assertEqual(self.sync(gh), 0, self.err)

        def issue_for(entity_id):
            marker = f"<!-- sdlc:{entity_id} -->"
            return next(issue for issue in gh.issues if marker in issue["body"])

        def project_status(entity_id):
            issue = issue_for(entity_id)
            item = next(
                item for item in gh.project["items"]
                if item["content_id"] == issue["id"]
            )
            value = item["field_values"]["Status"]
            option_id = value["singleSelectOptionId"]
            status_field = next(
                field for field in gh.project["fields"] if field["name"] == "Status"
            )
            return next(
                option["name"] for option in status_field["options"]
                if option["id"] == option_id
            )

        epic = issue_for("M7")
        feature = issue_for("REQ-002")
        task = issue_for("T-002")
        self.assertEqual(task["parent"]["id"], issue_for("REQ-001")["id"])
        self.assertEqual(feature["parent"]["id"], epic["id"])
        self.assertIn("T-002", epic["body"])
        self.assertIn("T-002", feature["body"])
        self.assertIn("status: **Done**", epic["body"])
        self.assertIn("delivery: **Done**", feature["body"])
        self.assertEqual(epic["state"], "CLOSED")
        self.assertEqual(feature["state"], "CLOSED")
        self.assertEqual(project_status("M7"), "Done")
        self.assertEqual(project_status("REQ-002"), "Done")

        self.run_cli("task", "update", "T-002", "--status", "todo")
        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertIn("status: **Todo**", epic["body"])
        self.assertIn("delivery: **Todo**", feature["body"])
        self.assertEqual(epic["state"], "OPEN")
        self.assertEqual(feature["state"], "OPEN")
        self.assertEqual(project_status("M7"), "Todo")
        self.assertEqual(project_status("REQ-002"), "Todo")

        gh.calls.clear()
        self.assertEqual(self.sync(gh), 0, self.err)
        self.assertEqual(gh.mutations(), [])

    def test_req_017_parent_rollup_empty_and_cancelled_only_are_todo(self):
        self.run_cli("req", "add", "--title", "No linked tasks")
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Cancelled work")
        self.run_cli("task", "add", "--type", "bug", "--title", "Cancelled", "--milestone", "M6")
        self.run_cli("task", "update", "T-001", "--status", "cancelled")
        gh = FakeGh()

        self.assertEqual(self.sync(gh), 0, self.err)
        epic = next(issue for issue in gh.issues if "<!-- sdlc:M6 -->" in issue["body"])
        feature = next(issue for issue in gh.issues if "<!-- sdlc:REQ-001 -->" in issue["body"])
        self.assertIn("status: **Todo**", epic["body"])
        self.assertIn("T-001", epic["body"])
        self.assertIn("**cancelled**", epic["body"])
        self.assertIn("delivery: **Todo**", feature["body"])
        self.assertIn("- No tasks linked.", feature["body"])
        self.assertEqual(epic["state"], "OPEN")
        self.assertEqual(feature["state"], "OPEN")

    def test_req_015_sync_moves_feature_to_earliest_assigned_milestone(self):
        self.run_cli("req", "add", "--title", "Track work")
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "First milestone")
        self.run_cli("milestone", "add", "--id", "M7", "--title", "Second milestone")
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
        self.run_cli("req", "add", "--title", "Critical work", "--priority", "must")
        self.run_cli("req", "add", "--title", "Important work", "--priority", "should")
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Tracker foundation", "--due", "2026-12-10")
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
        self.approve("G1")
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
        self.approve_planning_fixture()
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
        self.assertEqual(gh.mutations().count(["issue", "create"]), 1)
        self.assertIn(["issue", "edit"], gh.mutations())
        self.assertIn(["issue", "reopen"], gh.mutations())
        self.assertEqual(len(gh.issues), 2)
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
        self.run_cli("req", "add", "--title", "Sign in", "--priority", "should")
        self.approve("G1")
        self.run_cli("milestone", "add", "--id", "M6", "--title", "Delivery")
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
        self.approve_planning_fixture()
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
        self.approve_planning_fixture()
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
        values = next(item["field_values"] for item in gh.project["items"]
                      if item["field_values"].get("Tracker Estimate") == {"text": "3d"})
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
        self.approve_planning_fixture()
        self.run_cli("project", "set", "octocat/42")
        self.run_cli("task", "add", "--title", "Existing work", "--type", "chore")
        gh = FakeGh()
        gh.project_error = "Project is inaccessible"
        before = self.tracker_snapshot()

        self.assertEqual(self.sync(gh, "--dry-run"), 2)
        self.assertIn("GitHub GraphQL request failed: Project is inaccessible", self.err)
        self.assertEqual(gh.mutations(), [])
        self.assertEqual(self.tracker_snapshot(), before)


class SampleProjectCliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.root.mkdir(exist_ok=True)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = sdlc.main(list(argv))
        self.out, self.err = out.getvalue(), err.getvalue()
        return code

    def create_sample(self, target, phase, *prefix):
        return self.run_cli(
            *prefix, "sample", "create", "--dir", str(target), "--phase", phase
        )

    def snapshot(self, root):
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file()
        }

    def test_req_037_creates_phase_appropriate_isolated_projects(self):
        expected = {
            "intake": ("intake", [], ["requirements/sample-requirements.md"]),
            "design": ("design", ["G1"], [
                "requirements/sample-requirements.md",
                "docs/requirements/srs.md",
                "docs/design/architecture.md",
            ]),
            "plan": ("planning", ["G1", "G2"], [
                "requirements/sample-requirements.md",
                "docs/requirements/srs.md",
                "docs/design/architecture.md",
                "docs/plan/delivery-plan.md",
            ]),
            "implement": ("implementation", ["G1", "G2", "G3"], [
                "requirements/sample-requirements.md",
                "docs/requirements/srs.md",
                "docs/design/architecture.md",
                "docs/plan/delivery-plan.md",
            ]),
            "test": ("testing", ["G1", "G2", "G3"], [
                "requirements/sample-requirements.md",
                "docs/requirements/srs.md",
                "docs/design/architecture.md",
                "docs/plan/delivery-plan.md",
                "docs/test/test-plan.md",
            ]),
            "review": ("review", ["G1", "G2", "G3"], [
                "requirements/sample-requirements.md",
                "docs/requirements/srs.md",
                "docs/design/architecture.md",
                "docs/plan/delivery-plan.md",
                "docs/test/test-plan.md",
                "docs/review/review-report.md",
            ]),
        }
        parent = self.root / "samples"
        parent.mkdir()
        for phase, (tracker_phase, synthetic_gates, documents) in expected.items():
            with self.subTest(phase=phase):
                target = parent / phase
                if phase == "intake":
                    target.mkdir()
                self.assertEqual(self.create_sample(target, phase), 0, self.err)
                self.assertIn("not human approvals", self.out)

                project = json.loads((target / ".sdlc" / "project.json").read_text(encoding="utf-8"))
                self.assertEqual(project["phase"], tracker_phase)
                self.assertEqual(project["requirement_sources"], ["requirements/sample-requirements.md"])
                self.assertTrue(all((target / path).is_file() for path in documents))

                for gate_id, gate in project["gates"].items():
                    if gate_id in synthetic_gates:
                        self.assertEqual(gate["status"], "approved")
                        self.assertEqual(gate["decided_by"], "sample-fixture")
                        self.assertTrue(gate["synthetic"])
                    else:
                        self.assertEqual(gate["status"], "not-requested")
                events = [
                    json.loads(line)
                    for line in (target / ".sdlc" / "history.jsonl").read_text(encoding="utf-8").splitlines()
                ]
                for event in events:
                    if event["event"] == "gate-approve":
                        self.assertTrue(event["synthetic"])
                        self.assertEqual(event["by"], "sample-fixture")

                self.assertEqual(
                    self.run_cli("--root", str(target), "validate"),
                    0,
                    self.out + self.err,
                )
                self.assertNotIn("ERROR", self.out)
                self.assertNotIn("SRS header contains approval-status wording", self.out)

    def test_req_037_refuses_nonempty_project_and_framework_destinations(self):
        parent = self.root / "targets"
        parent.mkdir()
        nonempty = parent / "nonempty"
        nonempty.mkdir()
        marker = nonempty / "keep.txt"
        marker.write_text("unchanged", encoding="utf-8")
        before = self.snapshot(nonempty)
        self.assertEqual(self.create_sample(nonempty, "intake"), 2)
        self.assertIn("must be empty", self.err)
        self.assertEqual(self.snapshot(nonempty), before)

        framework_root = Path(__file__).resolve().parents[2]
        self.assertEqual(self.create_sample(framework_root, "intake"), 2)
        self.assertIn("outside the framework repository", self.err)

    def test_req_037_status_and_validate_identify_synthetic_gate_decisions(self):
        target = self.root / "sample"
        self.assertEqual(self.create_sample(target, "review"), 0, self.err)

        self.assertEqual(self.run_cli("--root", str(target), "status"), 0, self.err)
        self.assertIn("synthetic sample fixture", self.out)
        self.assertIn("synthetic fixture decision, not a human approval", self.out)
        self.assertIn("by sample-fixture", self.out)

        self.assertEqual(self.run_cli("--root", str(target), "validate"), 0, self.err)
        self.assertIn("Project is a synthetic sample fixture", self.out)
        self.assertIn("G1 is a synthetic sample-fixture decision, not a human approval", self.out)

    def test_req_037_status_and_validate_detect_missing_synthetic_state_marker(self):
        target = self.root / "sample"
        self.assertEqual(self.create_sample(target, "design"), 0, self.err)
        project_path = target / ".sdlc" / "project.json"
        project = json.loads(project_path.read_text(encoding="utf-8"))
        project["gates"]["G1"].pop("synthetic")
        project_path.write_text(json.dumps(project), encoding="utf-8")

        self.assertEqual(self.run_cli("--root", str(target), "status"), 0, self.err)
        self.assertIn("synthetic fixture decision, not a human approval", self.out)
        self.assertEqual(self.run_cli("--root", str(target), "validate"), 1, self.err)
        self.assertIn("G1 has a synthetic decision in history.jsonl but is not marked synthetic in state", self.out)

    def test_req_037_refuses_destination_inside_existing_sdlc_project(self):
        project = self.root / "caller"
        state = project / ".sdlc"
        state.mkdir(parents=True)
        (state / "project.json").write_text("{}", encoding="utf-8")
        target = project / "sample"

        self.assertEqual(self.create_sample(target, "design"), 2)
        self.assertIn("outside every existing SDLC project", self.err)
        self.assertFalse(target.exists())

    def test_req_037_never_changes_calling_project_tracker(self):
        caller = self.root / "caller"
        caller.mkdir()
        self.assertEqual(
            self.run_cli("--root", str(caller), "init", "--name", "Caller"),
            0,
            self.err,
        )
        before = self.snapshot(caller)

        self.assertEqual(
            self.create_sample(self.root / "sample", "plan", "--root", str(caller)),
            0,
            self.err,
        )
        self.assertEqual(self.snapshot(caller), before)

    def test_req_037_repeated_phase_generation_is_deterministic(self):
        first, second = self.root / "first", self.root / "second"
        with mock.patch.object(sdlc_cli.seams, "now", return_value="2026-12-07T00:00:00+00:00"):
            self.assertEqual(self.create_sample(first, "review"), 0, self.err)
            self.assertEqual(self.create_sample(second, "review"), 0, self.err)
        self.assertEqual(self.snapshot(first), self.snapshot(second))


if __name__ == "__main__":
    unittest.main()
