"""REQ-077 / REQ-036 / REQ-049: opt-in risk-tiered change routing (CR-038, ADR-027)."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import sdlc  # noqa: E402
from test_sdlc import TrackerCase  # noqa: E402

FULL_IMPACT = ("--gate-impact", "G1", "unchanged", "--gate-impact", "G2", "affected",
               "--gate-impact", "G3", "unchanged")


class RoutingCase(TrackerCase):
    def setUp(self):
        super().setUp()
        self.assertEqual(self.run_cli("req", "add", "--title", "Export data", "--acceptance", "Export works"),
                         0, self.err)
        self.approve("G1")
        self.assertEqual(self.run_cli("task", "add", "--type", "doc", "--title", "Doc", "--req", "REQ-001"),
                         0, self.err)
        self.approve("G2")
        self.approve("G3")
        self.cr_id = self.approve_change("REQ-001")

    def enable(self):
        self.assertEqual(self.human("risk-routing", "enable", "--by", "Pat", typed="ENABLE RISK ROUTING"),
                         0, self.err)

    def assign(self, item_id, risk_class, *extra, kind="cr", impact=FULL_IMPACT):
        return self.human(kind, "risk", item_id, "--class", risk_class, "--by", "Pat",
                          "--rationale", "Reviewed scope", *impact, *extra,
                          typed=f"ASSIGN {risk_class.upper()} {item_id}")

    def status_line(self, item_id):
        self.assertEqual(self.run_cli("risk-routing", "status"), 0, self.err)
        return next(line.strip() for line in self.out.splitlines() if line.strip().startswith(f"{item_id}:"))


class RiskRoutingTest(RoutingCase):
    def test_req_077_routing_is_off_by_default_and_existing_routing_applies(self):
        self.assertEqual(self.run_cli("risk-routing", "status"), 0, self.err)
        self.assertIn("disabled", self.out)
        self.assertEqual(self.run_cli("cr", "risk", self.cr_id, "--propose", "minor", "--rationale", "r"), 2)
        self.assertIn("Risk routing is disabled", self.err)
        self.assertNotIn("risk_routing", sdlc.Store(self.root).load_all().project)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_077_enable_needs_named_human_and_interactive_confirmation(self):
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("risk-routing", "enable", "--by", "Pat"), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.run_cli("risk-routing", "enable", "--by", "  "), 2)
        self.enable()
        self.assertEqual(self.human("risk-routing", "enable", "--by", "Pat", typed="ENABLE RISK ROUTING"), 2)
        self.assertIn("already enabled", self.err)
        self.assertEqual(self.run_cli("risk-routing", "disable", "--by", "Lee"), 0, self.err)
        events = [e["event"] for e in sdlc.Store(self.root).history()]
        self.assertIn("risk-routing-enable", events)
        self.assertIn("risk-routing-disable", events)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_077_agent_proposal_never_routes_and_unassigned_is_major(self):
        self.enable()
        self.assertEqual(self.status_line(self.cr_id), f"{self.cr_id}: Major (unassigned), sequential, floor T3")
        self.assertEqual(self.run_cli("cr", "risk", self.cr_id, "--propose", "minor", "--rationale", "Docs only"),
                         0, self.err)
        self.assertIn("non-authoritative", self.out)
        self.assertEqual(self.status_line(self.cr_id),
                         f"{self.cr_id}: Major (unassigned; proposed minor), sequential, floor T3")
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("cr", "risk", self.cr_id, "--class", "minor", "--by", "Agent",
                                          "--rationale", "r", *FULL_IMPACT), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.run_cli("cr", "risk", self.cr_id, "--class", "minor", "--rationale", "r",
                                      *FULL_IMPACT), 2)
        self.assertIn("named decision maker", self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_077_uncertain_impact_or_major_trigger_requires_major(self):
        self.enable()
        self.assertEqual(self.assign(self.cr_id, "minor", impact=("--gate-impact", "G2", "affected")), 2)
        self.assertIn("unknown-impact", self.err)
        self.assertEqual(self.assign(self.cr_id, "standard", "--trigger", "security"), 2)
        self.assertIn("must be assigned major", self.err)
        self.assertEqual(self.assign(self.cr_id, "major", impact=()), 0, self.err)
        self.assertEqual(self.status_line(self.cr_id), f"{self.cr_id}: Major, sequential, floor T3")

    def test_req_077_req_036_minor_routes_combined_with_tier_floor_and_goes_stale(self):
        self.enable()
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        self.assertEqual(self.status_line(self.cr_id), f"{self.cr_id}: Minor, combined, floor T1")
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)
        change = sdlc.Store(self.root).load_all().change_requests[-1]
        (self.root / change["document"]).write_text("Scope widened", encoding="utf-8")
        self.assertEqual(self.status_line(self.cr_id),
                         f"{self.cr_id}: Major (stale: assigned minor), sequential, floor T3")

    def test_req_077_bug_risk_applies_only_to_open_bug_tasks(self):
        self.enable()
        self.assertEqual(self.run_cli("task", "add", "--type", "bug", "--title", "BUG-001 Export fails",
                                      "--req", "REQ-001"), 0, self.err)
        self.assertEqual(self.assign("T-001", "minor", kind="bug"), 2)
        self.assertIn("applies only to bug tasks", self.err)
        self.assertEqual(self.assign("T-002", "standard", kind="bug"), 0, self.err)
        self.assertEqual(self.status_line("T-002"), "T-002: Standard, combined, floor T2")
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_077_validate_rejects_class_without_matching_human_assignment(self):
        self.enable()
        self.assertEqual(self.assign(self.cr_id, "standard"), 0, self.err)
        path = self.root / ".sdlc" / "change_requests.json"
        records = json.loads(path.read_text(encoding="utf-8"))
        records[-1]["risk"]["class"] = "minor"
        path.write_text(json.dumps(records), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("no matching human assignment", self.out + self.err)


class ChangeReviewTest(RoutingCase):
    def setUp(self):
        super().setUp()
        self.enable()
        self.design = self.root / "docs" / "design-change.md"
        self.design.write_text("Revised design\n", encoding="utf-8")

    def request(self, *artifacts, item_id=None):
        return self.run_cli("change-review", "request", item_id or self.cr_id, *artifacts, "--summary", "Fix")

    def test_req_077_minor_combined_review_approves_only_affected_gate(self):
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        g1_before = sdlc.Store(self.root).load_all().project["gates"]["G1"]
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 0, self.err)
        self.assertIn("reusing G1, G3", self.out)
        self.assertIn("G4 and each deployment still require separate human approval", self.out)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(self.run_cli("change-review", "approve", "RV-001", "--by", "Agent"), 2)
        self.assertIn("interactive terminal", self.err)
        self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", typed="APPROVE RV-001"),
                         0, self.err)
        project = sdlc.Store(self.root).load_all().project
        self.assertEqual(project["gates"]["G2"]["change_review"], "RV-001")
        self.assertEqual(project["gates"]["G2"]["decided_by"], "Pat")
        self.assertEqual(project["gates"]["G2"]["artifacts"], ["docs/design-change.md"])
        self.assertEqual(project["gates"]["G1"], g1_before)
        self.assertNotEqual(project["gates"]["G4"]["status"], "approved")
        self.assertEqual(self.run_cli("gate", "check", "G2"), 0, self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_077_review_refuses_changed_artifact_and_wrong_routes(self):
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 2)
        self.assertIn("Major (unassigned)", self.err)
        self.assertEqual(self.assign(self.cr_id, "standard"), 0, self.err)
        self.assertEqual(self.request("--artifact", "G3", str(self.design)), 2)
        self.assertIn("G3 is assessed as unchanged", self.err)
        self.assertEqual(self.request(), 2)
        self.assertIn("each affected gate: G2", self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 0, self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 2)
        self.assertIn("RV-001 is pending", self.err)
        self.design.write_text("Edited after request\n", encoding="utf-8")
        self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", typed="APPROVE RV-001"), 2)
        self.assertIn("artifact changed", self.err)
        self.assertEqual(self.human("change-review", "reject", "RV-001", "--by", "Pat", "--note", "Redo",
                                    typed="REJECT RV-001"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_077_stale_class_blocks_approval(self):
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 0, self.err)
        change = sdlc.Store(self.root).load_all().change_requests[-1]
        (self.root / change["document"]).write_text("Scope widened", encoding="utf-8")
        self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", typed="APPROVE RV-001"), 2)
        self.assertEqual(sdlc.Store(self.root).load_all().project["gates"]["G2"].get("change_review"), None)

    def test_req_077_combined_g1_review_creates_new_baseline(self):
        self.assertEqual(self.run_cli("req", "update", "REQ-001", "--title", "Export all data", "--cr", self.cr_id),
                         0, self.err)
        self.prepare_g1_requirements(self.root)
        impact = ("--gate-impact", "G1", "affected", "--gate-impact", "G2", "unchanged",
                  "--gate-impact", "G3", "unchanged")
        self.assertEqual(self.assign(self.cr_id, "minor", impact=impact), 0, self.err)
        note = self.root / "docs" / "g1-change.md"
        note.write_text("Requirement wording\n", encoding="utf-8")
        self.assertEqual(self.request("--artifact", "G1", str(note)), 0, self.err)
        self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", typed="APPROVE RV-001"),
                         0, self.err)
        store = sdlc.Store(self.root).load_all()
        self.assertEqual(store.project["gates"]["G1"]["baseline"], "BL-002")
        self.assertEqual(store.change_requests[-1]["status"], "baselined")
        self.assertEqual(store.requirements[0]["status"], "baselined")
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)

    def test_req_077_bug_review_and_forged_review_detected(self):
        self.assertEqual(self.run_cli("task", "add", "--type", "bug", "--title", "BUG-001 Export fails",
                                      "--req", "REQ-001"), 0, self.err)
        self.assertEqual(self.assign("T-002", "minor", kind="bug"), 0, self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design), item_id="T-002"), 0, self.err)
        path = self.root / ".sdlc" / "change_reviews.json"
        reviews = json.loads(path.read_text(encoding="utf-8"))
        reviews[0].update(status="approved", decided_by="Pat", decided_at="2026-01-01T00:00:00+00:00")
        path.write_text(json.dumps(reviews), encoding="utf-8")
        self.assertEqual(self.run_cli("validate"), 1)
        self.assertIn("RV-001 is approved but history.jsonl has no matching human decision", self.out + self.err)

    def test_req_077_req_049_g4_and_deployment_stay_outside_risk_routing(self):
        self.assertEqual(self.assign(self.cr_id, "minor", impact=FULL_IMPACT + ("--gate-impact", "G4", "affected")), 2)
        self.assertIn("--gate-impact applies only to G1, G2 and G3", self.err)
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design), "--artifact", "G4", str(self.design)), 2)
        self.assertIn("--artifact applies only to G1, G2 and G3", self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 0, self.err)
        self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", typed="APPROVE RV-001"),
                         0, self.err)
        events = sdlc.Store(self.root).history()
        self.assertFalse([e for e in events if e.get("gate") == "G4" or e["event"].startswith("deploy")])
        self.assertEqual(self.run_cli("gate", "check", "G4"), 1)

    def test_req_077_req_036_refusals_for_pending_gate_bug_g1_and_disabled_routing(self):
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        doc = self.root / "docs" / "G2-again.md"
        doc.write_text("evidence\n", encoding="utf-8")
        self.assertEqual(self.run_cli("gate", "request", "G2", "--artifact", str(doc), "--summary", "s"), 0, self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 2)
        self.assertIn("G2 has a pending gate request", self.err)
        self.assertEqual(self.human("gate", "approve", "G2", "--by", "Pat", typed="APPROVE G2"), 0, self.err)
        self.assertEqual(self.run_cli("task", "add", "--type", "bug", "--title", "BUG-001 Wrong field",
                                      "--req", "REQ-001"), 0, self.err)
        g1_impact = ("--gate-impact", "G1", "affected", "--gate-impact", "G2", "unchanged",
                     "--gate-impact", "G3", "unchanged")
        self.assertEqual(self.assign("T-002", "minor", kind="bug", impact=g1_impact), 0, self.err)
        self.assertEqual(self.request("--artifact", "G1", str(self.design), item_id="T-002"), 2)
        self.assertIn("affects G1; requirement changes need a change request", self.err)
        self.assertEqual(self.run_cli("risk-routing", "disable", "--by", "Pat"), 0, self.err)
        self.assertEqual(self.request("--artifact", "G2", str(self.design)), 2)
        self.assertIn("Risk routing is disabled", self.err)
        self.assertEqual(self.run_cli("risk-routing", "status"), 0, self.err)
        self.assertIn("disabled", self.out)
        self.assertNotIn(f"{self.cr_id}:", self.out)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)


class RiskRoutingT3WalkthroughTest(RoutingCase):
    """CR-038 M2 T3 walkthrough: synthetic Minor (combined) and Major (sequential) changes end to end."""

    def test_req_077_req_036_req_049_t3_walkthrough_minor_combined_and_major_sequential(self):
        self.enable()
        design = self.root / "docs" / "design-minor.md"
        design.write_text("Minor design revision\n", encoding="utf-8")
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        self.assertEqual(self.run_cli("change-review", "request", self.cr_id, "--artifact", "G2", str(design),
                                      "--summary", "Minor design revision"), 0, self.err)
        self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", typed="APPROVE RV-001"),
                         0, self.err)
        self.assertEqual(self.run_cli("gate", "check", "G2"), 0, self.out)
        self.assertEqual(self.run_cli("gate", "check", "G3"), 0, self.out)

        major = self.approve_change("REQ-001")
        self.assertEqual(self.status_line(major), f"{major}: Major (unassigned), sequential, floor T3")
        self.assertEqual(self.run_cli("change-review", "request", major, "--artifact", "G2", str(design),
                                      "--summary", "Try combined"), 2)
        self.assertIn("Request the affected gates in G1-to-G2-to-G3 order", self.err)
        self.assertEqual(self.assign(major, "major", "--trigger", "architecture"), 0, self.err)
        self.assertEqual(self.run_cli("change-review", "request", major, "--artifact", "G2", str(design),
                                      "--summary", "Try combined"), 2)
        self.approve("G2")
        self.approve("G3")

        events = sdlc.Store(self.root).history()
        g2_approvals = [e for e in events if e["event"] == "gate-approve" and e["gate"] == "G2"]
        self.assertEqual([e.get("change_review") for e in g2_approvals[-2:]], ["RV-001", None])
        self.assertFalse([e for e in events if e.get("gate") == "G4" or e["event"].startswith("deploy")])
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn(f"{self.cr_id}: Minor, combined, floor T1", self.out)
        self.assertIn(f"{major}: Major, sequential, floor T3", self.out)
        self.assertNotIn("approved via change review", self.out)
        self.assertEqual(self.run_cli("trace", "--skip-qa"), 0, self.err)
        self.assertIn("| RV-001 | " + self.cr_id + " | minor | G2 | approved by Pat |", self.out)
        self.assertEqual(self.run_cli("gate", "evidence", "G3"), 0, self.err)
        self.assertEqual(self.run_cli("gate", "check", "G4"), 1)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)


class RiskReportingTest(RoutingCase):
    def packet(self, gate_id):
        self.assertEqual(self.run_cli("gate", "evidence", gate_id), 0, self.err)
        path = next(line.split(": ", 1)[1] for line in self.out.splitlines() if line.startswith("Packet:"))
        return path, (self.root / path).read_text(encoding="utf-8")

    def test_req_077_req_049_disabled_routing_leaves_reports_unchanged(self):
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertNotIn("Risk", self.out)
        self.assertEqual(self.run_cli("trace", "--skip-qa"), 0, self.err)
        self.assertNotIn("Risk routing", self.out)
        self.assertNotIn("Risk routing", self.packet("G2")[1])

    def test_req_077_req_049_reports_show_class_and_change_review_source(self):
        self.enable()
        self.assertEqual(self.assign(self.cr_id, "minor"), 0, self.err)
        design = self.root / "docs" / "design-change.md"
        design.write_text("Revised design\n", encoding="utf-8")
        self.assertEqual(self.run_cli("change-review", "request", self.cr_id, "--artifact", "G2", str(design),
                                      "--summary", "Fix"), 0, self.err)
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn("Risk    : enabled by Pat", self.out)
        self.assertIn(f"  {self.cr_id}: Minor, combined, floor T1", self.out)
        self.assertIn(f"RV-001 pending human review for {self.cr_id}: G2", self.out)
        self.assertEqual(self.human("change-review", "approve", "RV-001", "--by", "Pat", typed="APPROVE RV-001"),
                         0, self.err)
        self.assertEqual(self.run_cli("status"), 0, self.err)
        self.assertIn("G2 approved via change review RV-001", self.out)
        self.assertEqual(self.run_cli("trace", "--skip-qa"), 0, self.err)
        self.assertIn("## Risk routing", self.out)
        self.assertIn(f"| {self.cr_id} | minor | minor | combined | T1 |", self.out)
        self.assertIn("Gate approvals from change reviews: G2 via RV-001", self.out)
        first_path, first = self.packet("G2")
        self.assertIn("| RV-001 | " + self.cr_id + " | minor | G2 | approved by Pat |", first)
        self.assertEqual(self.packet("G2"), (first_path, first))

    def test_req_077_req_036_validate_warns_when_declared_tier_is_below_floor(self):
        self.enable()
        self.assertEqual(self.run_cli("cr", "add", "--title", "Doc fix", "--requester", "Pat",
                                      "--reason", "Wording", "--req", "REQ-001"), 0, self.err)
        change = sdlc.Store(self.root).load_all().change_requests[-1]
        (self.root / change["document"]).write_text("# CR\n\n## Verification tier\n\nT1 - docs only\n",
                                                    encoding="utf-8")
        cr_id = change["id"]
        self.assertEqual(self.run_cli("cr", "triage", cr_id, "--by", "BA", "--priority", "low",
                                      "--urgency", "normal"), 0, self.err)
        self.assertEqual(self.human("cr", "approve", cr_id, "--by", "Pat", typed=f"APPROVE {cr_id}"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)
        self.assertIn(f"{cr_id} declares verification tier T1, below the T3 floor", self.out + self.err)
        self.assertEqual(self.assign(cr_id, "standard"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)
        self.assertIn(f"{cr_id} declares verification tier T1, below the T2 floor", self.out + self.err)
        self.assertEqual(self.assign(cr_id, "minor"), 0, self.err)
        self.assertEqual(self.run_cli("validate"), 0, self.out + self.err)
        self.assertNotIn(f"{cr_id} declares", self.out + self.err)


if __name__ == "__main__":
    unittest.main()
