"""REQ-078 / REQ-028: opt-in GitHub-native approval evidence (CR-038, ADR-028)."""
import base64
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).parent))
import sdlc  # noqa: E402
import sdlc_cli.seams  # noqa: E402
import sdlc_cli.verification_runner  # noqa: E402
import test_risk_routing  # noqa: E402
from sdlc_cli.core import SdlcError  # noqa: E402
from test_sdlc import TrackerCase  # noqa: E402

REPO = "acme/widgets"
SHA = "a" * 40
WRITE_FLAGS = {"-X", "--method", "-f", "-F", "--field", "--raw-field", "--input"}


class FakeGitHub:
    """Recorded read-only GitHub API fixtures served through the ``run_gh`` seam."""

    def __init__(self):
        self.calls, self.responses, self.files, self.errors = [], {}, {}, {}

    def pull(self, number=7, repo=REPO):
        self.responses[f"repos/{REPO}/pulls/{number}"] = {"number": number, "base": {"repo": {"full_name": repo}}}

    def reviews(self, reviews, number=7):
        self.responses[f"repos/{REPO}/pulls/{number}/reviews?per_page=100&page=1"] = reviews

    def approve_review(self, login="pat-gh", commit=SHA, number=7, review_id=11):
        self.reviews([{"id": review_id, "user": {"login": login}, "state": "APPROVED", "commit_id": commit,
                       "html_url": f"https://github.com/{REPO}/pull/{number}#pullrequestreview-{review_id}",
                       "body": "secret review body"}], number)

    def file(self, path, content, ref=SHA):
        self.files[(path, ref)] = content.encode("utf-8") if isinstance(content, str) else content

    def __call__(self, args, stdin=None):
        self.calls.append(list(args))
        if args[0] != "api" or len(args) != 2 or stdin is not None or WRITE_FLAGS & set(args):
            raise AssertionError(f"non-GET gh call: {args}")
        endpoint = args[1]
        if endpoint in self.errors:
            raise SdlcError(self.errors[endpoint])
        match = re.fullmatch(rf"repos/{REPO}/contents/(.+)\?ref=([0-9a-f]+)", endpoint)
        if match:
            key = (unquote(match[1]), match[2])
            if key not in self.files:
                raise SdlcError(f"gh api {endpoint} failed: gh: Not Found (HTTP 404)")
            return json.dumps({"type": "file", "encoding": "base64",
                               "content": base64.b64encode(self.files[key]).decode("ascii")})
        if endpoint in self.responses:
            return json.dumps(self.responses[endpoint])
        raise SdlcError(f"gh api {endpoint} failed: gh: Not Found (HTTP 404)")


class GitHubCase(TrackerCase):
    def enable(self, *extra):
        self.assertEqual(self.human("github-approvals", "enable", "--repo", REPO, "--by", "Pat", *extra,
                                    typed="ENABLE GITHUB APPROVALS"), 0, self.err)

    def map(self, name="Pat", login="pat-gh"):
        self.assertEqual(self.human("approvers", "map", "--name", name, "--login", login, "--by", "Pat",
                                    typed=f"MAP {name} TO {login}"), 0, self.err)

    def settings_file(self):
        return self.root / ".sdlc" / "github-approvers.json"


class GitHubApprovalSettingsTest(GitHubCase):
    def test_req_078_mode_is_off_by_default_and_status_is_unchanged(self):
        self.assertEqual(self.run_cli("github-approvals", "status"), 0, self.err)
        self.assertIn("disabled", self.out)
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertNotIn("GitHub approval evidence", self.out)
        self.assertFalse(self.settings_file().exists())
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_078_mode_changes_need_interactive_typed_confirmation(self):
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("github-approvals", "enable", "--repo", REPO, "--by", "Pat"), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.human("github-approvals", "enable", "--repo", REPO, "--by", "Pat",
                                    typed="ENABLE"), 2)
        self.assertIn("did not match", self.err)
        self.assertEqual(self.human("github-approvals", "enable", "--repo", "not a repo", "--by", "Pat",
                                    typed="ENABLE GITHUB APPROVALS"), 2)
        self.assertIn("OWNER/REPO", self.err)
        self.assertEqual(self.human("github-approvals", "enable", "--repo", REPO, "--by", " ",
                                    typed="ENABLE GITHUB APPROVALS"), 2)
        self.assertFalse(self.settings_file().exists())
        self.enable("--environment", "production=prod-env")
        self.assertEqual(self.human("github-approvals", "enable", "--repo", REPO, "--by", "Pat",
                                    typed="ENABLE GITHUB APPROVALS"), 2)
        self.assertIn("already enabled", self.err)
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn(f"GitHub approval evidence: on for {REPO} (0 approver(s) mapped)", self.out)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("github-approvals", "disable", "--by", "Lee"), 2)
        self.assertEqual(self.human("github-approvals", "disable", "--by", "Lee",
                                    typed="DISABLE GITHUB APPROVALS"), 0, self.err)
        data = json.loads(self.settings_file().read_text(encoding="utf-8"))
        self.assertEqual((data["enabled"], data["repository"], data["environments"], data["changed_by"]),
                         (False, REPO, {"production": "prod-env"}, "Lee"))
        events = [e["event"] for e in sdlc.Store(self.root).history()]
        self.assertEqual(events.count("github-approvals-enable"), 1)
        self.assertEqual(events.count("github-approvals-disable"), 1)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_078_req_028_approver_mapping_is_confirmed_and_unambiguous(self):
        self.assertEqual(self.human("approvers", "map", "--name", "Pat", "--login", "bad login!", "--by", "Pat",
                                    typed="MAP Pat TO bad login!"), 2)
        self.assertIn("Invalid GitHub login", self.err)
        self.assertEqual(self.human("approvers", "map", "--name", "Pat", "--login", "pat-gh", "--by", "Pat",
                                    typed="MAP Pat"), 2)
        self.map()
        self.assertEqual(self.human("approvers", "map", "--name", "Lee", "--login", "@lee-gh", "--by", "Pat",
                                    typed="MAP Lee TO lee-gh"), 0, self.err)
        self.assertEqual(self.human("approvers", "map", "--name", "Sam", "--login", "PAT-GH", "--by", "Pat",
                                    typed="MAP Sam TO PAT-GH"), 2)
        self.assertIn("already mapped to Pat", self.err)
        self.assertEqual(self.run_cli("github-approvals", "status"), 0, self.err)
        self.assertIn("approver Lee -> @lee-gh", self.out)
        self.assertIn("approver Pat -> @pat-gh", self.out)
        self.assertEqual(self.human("approvers", "unmap", "--name", "Lee", "--login", "other", "--by", "Pat",
                                    typed="UNMAP Lee"), 2)
        self.assertIn("not @other", self.err)
        self.assertEqual(self.human("approvers", "unmap", "--name", "Lee", "--by", "Pat", typed="UNMAP Lee"),
                         0, self.err)
        self.assertEqual(self.human("approvers", "unmap", "--name", "Lee", "--by", "Pat", typed="UNMAP Lee"), 2)
        self.assertIn("no GitHub login mapping", self.err)
        data = json.loads(self.settings_file().read_text(encoding="utf-8"))
        self.assertEqual(data["approvers"], {"Pat": "pat-gh"})
        self.assertFalse(data["enabled"])
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_078_validate_detects_settings_edited_outside_the_cli(self):
        self.enable()
        self.map()
        path = self.settings_file()
        data = json.loads(path.read_text(encoding="utf-8"))
        data["approvers"]["Pat"] = "intruder"
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("github-approvers.json does not match its audit history", self.out)
        path.unlink()
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("github-approvers.json does not match its audit history", self.out)



class EvidenceCase(GitHubCase):
    def setUp(self):
        super().setUp()
        self.gh = FakeGitHub()
        self.gh.pull()
        self.gh.approve_review()
        self.gh.file(".github/CODEOWNERS", "* @pat-gh\n")

    def with_gh(self, *argv, typed):
        with mock.patch.object(sdlc_cli.seams, "run_gh", self.gh):
            return self.human(*argv, typed=typed)

    def publish(self, path):
        """Serve the local file at the reviewed commit, with CRLF line endings as on Windows checkouts."""
        text = path.read_text(encoding="utf-8")
        self.gh.file(path.relative_to(self.root).as_posix(), text.replace("\n", "\r\n"))

    def request_g2(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Export", "--acceptance", "Works"), 0, self.err)
        self.approve("G1")
        doc = self.root / "docs" / "G2.md"
        doc.write_text("design\n", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", "G2", "--artifact", str(doc), "--summary", "s"), 0, self.err)
        return doc

    def assert_read_only(self):
        self.assertTrue(self.gh.calls)
        self.assertTrue(all(call[0] == "api" and len(call) == 2 for call in self.gh.calls), self.gh.calls)


class PullRequestEvidenceTest(EvidenceCase):
    def test_req_078_gate_approval_records_verified_pr_review_evidence(self):
        doc = self.request_g2()
        self.enable()
        self.map()
        self.publish(doc)
        self.assertEqual(self.human("gate", "approve", "G2", "--by", "Pat", typed="APPROVE G2"), 2)
        self.assertIn("provide --github-pr", self.err)
        self.assertIn("No tracker-only fallback", self.err)
        self.assertEqual(self.with_gh("gate", "approve", "G2", "--by", "Pat", "--github-pr", "7",
                                      typed="APPROVE G2"), 0, self.err)
        self.assertIn(f"approving review by @pat-gh on PR #7 at {SHA[:12]}", self.out)
        gate = sdlc.Store(self.root).load_all().project["gates"]["G2"]
        evidence = gate["github_evidence"]
        self.assertEqual({key: evidence[key] for key in evidence if key != "verified_at"}, {
            "method": "github-pr-review", "repository": REPO, "pull_request": 7, "login": "pat-gh",
            "review_id": 11, "url": f"https://github.com/{REPO}/pull/7#pullrequestreview-11",
            "reviewed_commit": SHA,
        })
        event = [e for e in sdlc.Store(self.root).history() if e["event"] == "gate-approve"][-1]
        self.assertEqual(event["github_evidence"], evidence)
        self.assertNotIn("secret review body", json.dumps(gate))
        self.assert_read_only()
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_078_disabled_mode_refuses_the_flag_and_is_unchanged(self):
        self.request_g2()
        self.assertEqual(self.with_gh("gate", "approve", "G2", "--by", "Pat", "--github-pr", "7",
                                      typed="APPROVE G2"), 2)
        self.assertIn("disabled; omit --github-pr", self.err)
        with mock.patch.object(sdlc_cli.seams, "run_gh", side_effect=AssertionError("no GitHub calls")):
            self.assertEqual(self.human("gate", "approve", "G2", "--by", "Pat", typed="APPROVE G2"), 0, self.err)
        self.assertNotIn("github_evidence", sdlc.Store(self.root).load_all().project["gates"]["G2"])

    def test_req_078_cr_approval_verifies_the_cr_document(self):
        self.assertEqual(self.run_cli("req", "add", "--title", "Export", "--acceptance", "Works"), 0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("cr", "add", "--title", "Revise", "--requester", "Pat", "--reason", "r",
                                      "--req", "REQ-001"), 0, self.err)
        cr = sdlc.Store(self.root).load_all().change_requests[-1]
        doc = self.root / cr["document"]
        doc.parent.mkdir(exist_ok=True)
        doc.write_text("Reviewed change\n", encoding="utf-8")
        self.assertEqual(self.run_cli("cr", "triage", cr["id"], "--by", "BA", "--priority", "high",
                                      "--urgency", "normal"), 0, self.err)
        self.enable()
        self.map()
        self.gh.file(cr["document"], "Tampered change\n")
        self.assertEqual(self.with_gh("cr", "approve", cr["id"], "--by", "Pat", "--github-pr", "7",
                                      typed=f"APPROVE {cr['id']}"), 2)
        self.assertIn("does not match the requested hash", self.err)
        self.publish(doc)
        self.assertEqual(self.with_gh("cr", "approve", cr["id"], "--by", "Pat", "--github-pr", "7",
                                      typed=f"APPROVE {cr['id']}"), 0, self.err)
        record = sdlc.Store(self.root).load_all().change_requests[-1]
        self.assertEqual((record["status"], record["github_evidence"]["review_id"]), ("approved", 11))
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)


class ChangeReviewEvidenceTest(test_risk_routing.RoutingCase):
    def test_req_078_change_review_approval_verifies_every_reviewed_artifact(self):
        self.enable()
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        design = self.root / "docs" / "design-change.md"
        design.write_text("Revised design\n", encoding="utf-8")
        self.assertEqual(self.run_cli("change-review", "request", self.cr_id, "--artifact", "G2", str(design),
                                      "--summary", "Fix"), 0, self.err)
        self.assertEqual(self.human("github-approvals", "enable", "--repo", REPO, "--by", "Pat",
                                    typed="ENABLE GITHUB APPROVALS"), 0, self.err)
        self.assertEqual(self.human("approvers", "map", "--name", "Pat", "--login", "pat-gh", "--by", "Pat",
                                    typed="MAP Pat TO pat-gh"), 0, self.err)
        gh = FakeGitHub()
        gh.pull()
        gh.approve_review()
        gh.file("CODEOWNERS", "docs/ @pat-gh\n")
        gh.file("docs/design-change.md", "Revised design\n")
        with mock.patch.object(sdlc_cli.seams, "run_gh", gh):
            self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", "--github-pr", "7",
                                        typed="APPROVE RV-001"), 0, self.err)
        store = sdlc.Store(self.root).load_all()
        review = json.loads((self.root / ".sdlc" / "change_reviews.json").read_text(encoding="utf-8"))[0]
        self.assertEqual(review["github_evidence"]["reviewed_commit"], SHA)
        self.assertEqual(store.project["gates"]["G2"]["github_evidence"], review["github_evidence"])
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

class DeploymentEvidenceTest(GitHubCase):
    RUN = 4242

    def setUp(self):
        super().setUp()
        self.plan = self.prepare_approved_deployment()
        self.gh = FakeGitHub()
        self.gh.responses[f"repos/{REPO}/actions/runs/{self.RUN}"] = {
            "id": self.RUN, "head_sha": SHA, "repository": {"full_name": REPO},
            "html_url": f"https://github.com/{REPO}/actions/runs/{self.RUN}",
        }
        self.approvals([("approved", "pat-gh", "staging")])

    def approvals(self, entries):
        self.gh.responses[f"repos/{REPO}/actions/runs/{self.RUN}/approvals"] = [
            {"state": state, "user": {"login": login}, "environments": [{"name": env}], "comment": "secret note"}
            for state, login, env in entries
        ]

    def request(self, head=SHA):
        with mock.patch.object(sdlc_cli.verification_runner, "verification_candidate_revision", return_value=head):
            return self.run_cli("deploy", "request", "--env", "test", "--version", "1.0", "--plan", str(self.plan))

    def deploy_approve(self, *extra):
        with mock.patch.object(sdlc_cli.seams, "run_gh", self.gh):
            return self.human("deploy", "approve", "D-001", "--by", "Pat", *extra, typed="DEPLOY D-001 TO test")

    def test_req_078_deployment_approval_records_environment_approval_evidence(self):
        self.enable("--environment", "test=staging")
        self.map()
        self.assertEqual(self.request(), 0, self.err)
        self.assertIn(f"Candidate revision: {SHA}", self.out)
        self.assertIn("--github-run <run-id>", self.out)
        self.assertEqual(self.deploy_approve(), 2)
        self.assertIn("provide --github-run", self.err)
        self.assertEqual(self.deploy_approve("--github-run", str(self.RUN)), 0, self.err)
        dep = sdlc.Store(self.root).load_all().project["deployments"][0]
        self.assertEqual(dep["candidate_revision"], SHA)
        evidence = dep["github_evidence"]
        self.assertEqual({key: evidence[key] for key in evidence if key != "verified_at"}, {
            "method": "github-environment-approval", "repository": REPO, "run_id": self.RUN,
            "environment": "staging", "login": "pat-gh",
            "url": f"https://github.com/{REPO}/actions/runs/{self.RUN}", "head_sha": SHA,
        })
        event = [e for e in sdlc.Store(self.root).history() if e["event"] == "deploy-approve"][-1]
        self.assertEqual(event["github_evidence"], evidence)
        self.assertNotIn("secret note", json.dumps(dep))
        self.assertTrue(all(call[0] == "api" and len(call) == 2 for call in self.gh.calls))
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 0, self.out + self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_078_deployment_request_needs_a_head_commit_while_on(self):
        self.enable()
        self.assertEqual(self.request(head=None), 2)
        self.assertIn("HEAD commit is unavailable", self.err)
        self.assertEqual(sdlc.Store(self.root).load_all().project["deployments"], [])

    def test_req_078_disabled_mode_deployment_is_unchanged(self):
        self.assertEqual(self.request(), 0, self.err)
        self.assertNotIn("Candidate revision", self.out)
        self.assertNotIn("candidate_revision", sdlc.Store(self.root).load_all().project["deployments"][0])
        self.assertEqual(self.deploy_approve("--github-run", str(self.RUN)), 2)
        self.assertIn("disabled; omit --github-run", self.err)
        self.assertEqual(self.deploy_approve(), 0, self.err)
        self.assertFalse(self.gh.calls)

class RefusalReasonTest(unittest.TestCase):
    """REQ-078.AC: every unverifiable case refuses with a specific reason and never writes to GitHub."""

    ARTIFACT = "docs/design.md"

    def setUp(self):
        from sdlc_cli import gates, github_approvals
        self.ga = github_approvals
        self.digest = gates.artifact_digest(b"design\n", self.ARTIFACT)
        self.gh = FakeGitHub()
        self.gh.pull()
        self.gh.approve_review()
        self.gh.file(".github/CODEOWNERS", "* @pat-gh\n")
        self.gh.file(self.ARTIFACT, "design\n")

    def verify(self, artifacts=None):
        with mock.patch.object(sdlc_cli.seams, "run_gh", self.gh):
            return self.ga.verify_pr_review(REPO, 7, "pat-gh", artifacts or {self.ARTIFACT: self.digest})

    def refused(self, fragment, artifacts=None):
        with self.assertRaises(SdlcError) as ctx:
            self.verify(artifacts)
        self.assertIn(fragment, str(ctx.exception))
        self.assertIn("No tracker-only fallback", str(ctx.exception))
        self.assertTrue(all(call[0] == "api" and len(call) == 2 for call in self.gh.calls))

    def review(self, state, login="pat-gh", review_id=11, commit=SHA):
        return {"id": review_id, "user": {"login": login}, "state": state, "commit_id": commit,
                "html_url": f"https://github.com/{REPO}/pull/7#pullrequestreview-{review_id}"}

    def test_req_078_valid_fixture_verifies_and_normalizes_crlf(self):
        self.gh.file(self.ARTIFACT, "design\r\n")
        self.assertEqual(self.verify()["reviewed_commit"], SHA)

    def test_req_078_gh_failure_and_repository_mismatch_refuse(self):
        self.gh.errors[f"repos/{REPO}/pulls/7"] = "gh: To get started with GitHub CLI, please run: gh auth login"
        self.refused("cannot read repos/acme/widgets/pulls/7")
        self.gh.errors.clear()
        self.gh.pull(repo="evil/fork")
        self.refused("does not belong to acme/widgets")

    def test_req_078_review_state_rules(self):
        cases = {
            "no review": ([self.review("APPROVED", login="someone-else")], "no submitted, non-dismissed review"),
            "changes requested": ([self.review("CHANGES_REQUESTED")], "is CHANGES_REQUESTED, not APPROVED"),
            "comment after approval": ([self.review("APPROVED"), self.review("COMMENTED", review_id=12)],
                                       "is COMMENTED, not APPROVED"),
            "only dismissed": ([self.review("DISMISSED")], "no submitted, non-dismissed review"),
            "bad commit": ([self.review("APPROVED", commit="abc")], "no usable review ID or commit"),
        }
        for name, (reviews, fragment) in cases.items():
            with self.subTest(name):
                self.gh.reviews(reviews)
                self.refused(fragment)
        self.gh.reviews([self.review("CHANGES_REQUESTED"), self.review("APPROVED", review_id=12),
                         self.review("DISMISSED", review_id=13)])
        self.assertEqual(self.verify()["review_id"], 12)

    def test_req_078_codeowners_rules(self):
        cases = {
            "missing": ({}, "no CODEOWNERS file"),
            "unmatched": ({".github/CODEOWNERS": "src/ @pat-gh\n"}, "has no CODEOWNERS owner"),
            "last match wins": ({".github/CODEOWNERS": "* @pat-gh\ndocs/ @lee-gh\n"}, "do not include @pat-gh"),
            "team only": ({".github/CODEOWNERS": "docs/ @acme/reviewers\n"}, "team or email owners"),
            "email only": ({".github/CODEOWNERS": "* pat@example.invalid\n"}, "team or email owners"),
            "nested star": ({".github/CODEOWNERS": "* @lee-gh\ndocs/* @pat-gh\n",
                             "docs/sub/design.md": "design\n"}, "do not include @pat-gh"),
            ".github wins over root": ({".github/CODEOWNERS": "* @lee-gh\n", "CODEOWNERS": "* @pat-gh\n"},
                                       "do not include @pat-gh"),
        }
        for name, (files, fragment) in cases.items():
            with self.subTest(name):
                self.gh.files = {key: value for key, value in self.gh.files.items() if "CODEOWNERS" not in key[0]}
                for path, content in files.items():
                    self.gh.file(path, content)
                artifacts = {"docs/sub/design.md": self.digest} if "docs/sub/design.md" in files else None
                self.refused(fragment, artifacts)
        self.gh.files = {key: value for key, value in self.gh.files.items() if "CODEOWNERS" not in key[0]}
        self.gh.file("docs/CODEOWNERS", "*.md @PAT-GH\n")
        self.assertEqual(self.verify()["login"], "pat-gh")

    def test_req_078_artifact_missing_or_changed_refuses(self):
        self.gh.files.pop((self.ARTIFACT, SHA))
        self.refused("is not present at reviewed commit")
        self.gh.file(self.ARTIFACT, "different\n")
        self.refused("does not match the requested hash")

    def environment(self, approvals, head=SHA, repo=REPO, environment="staging", revision=SHA):
        self.gh.responses[f"repos/{REPO}/actions/runs/9"] = {"id": 9, "head_sha": head,
                                                             "repository": {"full_name": repo}}
        self.gh.responses[f"repos/{REPO}/actions/runs/9/approvals"] = [
            {"state": state, "user": {"login": login}, "environments": [{"name": env}]}
            for state, login, env in approvals
        ]
        with mock.patch.object(sdlc_cli.seams, "run_gh", self.gh):
            return self.ga.verify_environment_approval(REPO, 9, "pat-gh", environment, revision)

    def test_req_078_environment_approval_rules(self):
        ok = [("approved", "pat-gh", "staging")]
        cases = {
            "repository": (dict(approvals=ok, repo="evil/fork"), "does not belong to acme/widgets"),
            "head sha": (dict(approvals=ok, head="b" * 40), "not the deployment's candidate revision"),
            "environment": (dict(approvals=[("approved", "pat-gh", "production")]), "no approval by @pat-gh"),
            "login": (dict(approvals=[("approved", "lee-gh", "staging")]), "no approval by @pat-gh"),
            "rejected": (dict(approvals=ok + [("rejected", "lee-gh", "staging")]), "non-approved decision"),
            "none": (dict(approvals=[]), "no approval by @pat-gh"),
        }
        for name, (kwargs, fragment) in cases.items():
            with self.subTest(name):
                with self.assertRaises(SdlcError) as ctx:
                    self.environment(**kwargs)
                self.assertIn(fragment, str(ctx.exception))
        self.assertEqual(self.environment(ok + [("approved", "lee-gh", "production")])["run_id"], 9)
        self.assertTrue(all(call[0] == "api" and len(call) == 2 for call in self.gh.calls))

class GitHubApprovalT3WalkthroughTest(GitHubCase):
    """CR-038 M3 T3 walkthrough: synthetic G1-G4 and deployment approvals with GitHub evidence."""

    RUN = 77

    def gate_with_pr(self, gate, by="Pat"):
        with mock.patch.object(sdlc_cli.seams, "run_gh", self.gh):
            return self.human("gate", "approve", gate, "--by", by, "--github-pr", "7", typed=f"APPROVE {gate}")

    def request_gate(self, gate, content="evidence\n"):
        if gate == "G1":
            self.prepare_g1_requirements(self.root)
        doc = self.root / "docs" / f"{gate}.md"
        doc.write_text(content, encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", gate, "--artifact", str(doc), "--summary", "s"), 0, self.err)
        for path in sdlc.Store(self.root).load_all().project["gates"][gate]["artifact_hashes"]:
            self.gh.file(path, (self.root / path).read_bytes())

    def test_req_078_req_028_t3_walkthrough_pr_and_environment_evidence_end_to_end(self):
        self.gh = FakeGitHub()
        self.gh.pull()
        self.gh.approve_review()
        self.gh.file(".github/CODEOWNERS", "* @pat-gh\n.sdlc/ @pat-gh\n")
        self.assertEqual(self.run_cli("req", "add", "--title", "Deliver", "--acceptance", "Delivered"), 0, self.err)
        self.enable("--environment", "test=staging")
        self.map()
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn("GitHub approval evidence: on for acme/widgets (1 approver(s) mapped)", self.out)

        self.request_gate("G1")
        self.assertTrue(any(path.startswith(".sdlc/")
                            for path in sdlc.Store(self.root).load_all().project["gates"]["G1"]["artifact_hashes"]))
        self.assertEqual(self.gate_with_pr("G1", by="Lee"), 2)
        self.assertIn("No GitHub login is mapped to approver 'Lee'", self.err)
        self.assertEqual(self.gate_with_pr("G1"), 0, self.err)

        self.assertEqual(self.run_cli("task", "add", "--type", "doc", "--title", "Deliver", "--req", "REQ-001"),
                         0, self.err)
        self.request_gate("G2")
        self.gh.file("docs/G2.md", "content the reviewer never saw\n")
        self.assertEqual(self.gate_with_pr("G2"), 2)
        self.assertIn("the reviewer approved different content", self.err)
        self.gh.file("docs/G2.md", "evidence\n")
        self.assertEqual(self.gate_with_pr("G2"), 0, self.err)
        self.request_gate("G3")
        self.assertEqual(self.gate_with_pr("G3"), 0, self.err)
        self.assertEqual(self.run_cli("task", "update", "T-001", "--status", "done", "--evidence", "Synthetic"),
                         0, self.err)
        self.request_gate("G4")
        self.assertEqual(self.gate_with_pr("G4"), 0, self.err)

        plan = self.root / "docs" / "release" / "deploy.md"
        plan.parent.mkdir(parents=True, exist_ok=True)
        plan.write_text("Synthetic deployment plan\n", encoding="utf-8")
        with mock.patch.object(sdlc_cli.verification_runner, "verification_candidate_revision", return_value=SHA):
            self.assertEqual(self.run_cli("deploy", "request", "--env", "test", "--version", "1.0",
                                          "--plan", str(plan)), 0, self.err)
        self.gh.responses[f"repos/{REPO}/actions/runs/{self.RUN}"] = {
            "id": self.RUN, "head_sha": SHA, "repository": {"full_name": REPO}, "html_url": "https://example.invalid/run"}
        self.gh.responses[f"repos/{REPO}/actions/runs/{self.RUN}/approvals"] = [
            {"state": "approved", "user": {"login": "pat-gh"}, "environments": [{"name": "staging"}]}]
        with mock.patch.object(sdlc_cli.seams, "run_gh", self.gh):
            self.assertEqual(self.human("deploy", "approve", "D-001", "--by", "Pat", "--github-run", str(self.RUN),
                                        typed="DEPLOY D-001 TO test"), 0, self.err)
        self.assertEqual(self.run_cli("deploy", "check", "D-001"), 0, self.out + self.err)

        store = sdlc.Store(self.root).load_all()
        for gate in ("G1", "G2", "G3", "G4"):
            self.assertEqual(store.project["gates"][gate]["github_evidence"]["method"], "github-pr-review")
        self.assertEqual(store.project["deployments"][0]["github_evidence"]["environment"], "staging")
        self.assertTrue(all(call[0] == "api" and len(call) == 2 for call in self.gh.calls))
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

        self.assertEqual(self.human("github-approvals", "disable", "--by", "Pat",
                                    typed="DISABLE GITHUB APPROVALS"), 0, self.err)
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertNotIn("GitHub approval evidence", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)


if __name__ == "__main__":
    unittest.main()