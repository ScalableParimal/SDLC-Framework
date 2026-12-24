"""Tests for Spec Kit v1.5.1 import and export (REQ-081, ADR-030).

Fixtures are synthetic, written for this framework in the v1.5.1 feature-folder shape.
Run from the repository root:  python -m unittest discover -s sdlc/tools -p test_speckit.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sdlc  # noqa: E402
import sdlc_mcp  # noqa: E402
from sdlc_cli import requirement_discussion, speckit  # noqa: E402
from test_sdlc import TrackerCase  # noqa: E402

TOOLS_DIR = Path(__file__).resolve().parent

SPEC = """\
---
feature: synthetic-bookmarks
---

# Feature Specification: Team bookmarks

**Feature Branch**: `001-bookmarks`

## User Scenarios & Testing *(mandatory)*

<!-- Guidance block with [NEEDS CLARIFICATION: inside a comment, ignored] -->

### User Story 1 - Save a bookmark (Priority: P1)

A member saves a link for later.

**Why this priority**: Saving is the core value.

**Acceptance Scenarios**:

1. **Given** a member, **When** they save a link, **Then** it appears in their list
2. **Given** an invalid link, **When** they save it, **Then** an error is shown

---

### User Story 2 - Tag a bookmark (Priority: P3)

**Acceptance Scenarios**:

1. **Given** a bookmark, **When** it is tagged with [NEEDS CLARIFICATION: free text or fixed list?], **Then** the tag is shown

### Edge Cases

- What happens to [NEEDS CLARIFICATION: duplicate links]?

```text
- **FR-999**: fenced examples are ignored
```

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST store bookmarks per member
- **FR-002**: System MAY export bookmarks as [NEEDS CLARIFICATION: CSV or JSON]

## Success Criteria *(mandatory)*

- **SC-001**: Members save a bookmark in under 5 seconds
"""

PLAN = """\
# Implementation Plan: Team bookmarks

## Summary

Store bookmarks in a local table.
"""

TASKS = """\
# Tasks: Team bookmarks

## Phase 1: Setup

- [ ] T001 Create the project structure

## Phase 2: User Story 1

- [ ] T002 [P] [US1] Add the bookmark model
- [x] T003 [US2] Add tag rendering
"""


class SpeckitCase(TrackerCase):
    FEATURE = "specs/001-bookmarks"

    def setUp(self):
        super().setUp()
        self.folder = self.root / self.FEATURE
        self.folder.mkdir(parents=True)
        self.write(spec=SPEC, plan=PLAN, tasks=TASKS)

    def write(self, **files):
        for name, text in files.items():
            (self.folder / f"{name}.md").write_text(text, encoding="utf-8")

    def store(self):
        return sdlc.Store(self.root).load_all()

    def preview(self, *extra) -> str:
        self.assertEqual(0, self.run_cli("speckit", "import", "--from", self.FEATURE, *extra), self.err)
        return re.search(r"Draft fingerprint: ([0-9a-f]{64})", self.out).group(1)

    def apply(self, digest, *extra, typed=None):
        return self.human("speckit", "import", "--from", self.FEATURE, "--apply", "--by", "Pat", *extra,
                          typed=typed or f"IMPORT SPECKIT {digest[:12]}")

    def questions(self) -> list[dict]:
        return requirement_discussion.discussion_records(self.store())[0]

    def source_bytes(self) -> dict[str, bytes]:
        return {path.name: path.read_bytes() for path in self.folder.iterdir()}


class ImportTests(SpeckitCase):
    def test_req081_preview_is_read_only_and_reports_items_and_locations(self):
        before = {name: (self.root / ".sdlc" / name).read_bytes()
                  for name in ("requirements.json", "history.jsonl") if (self.root / ".sdlc" / name).exists()}
        digest = self.preview()
        self.assertIn("REQ-001 <- specs/001-bookmarks/spec.md#US1 [must] User Story 1: Save a bookmark", self.out)
        self.assertIn("REQ-002 <- specs/001-bookmarks/spec.md#US2 [could]", self.out)
        self.assertIn("REQ-004 <- specs/001-bookmarks/spec.md#FR-002 [could]", self.out)
        self.assertIn("open blocking question: free text or fixed list?", self.out)
        self.assertIn("not imported: clarification marker without a linked item at specs/001-bookmarks/spec.md:", self.out)
        self.assertNotIn("FR-999", self.out)
        self.assertNotIn("SC-001", self.out)
        self.assertNotIn("inside a comment", self.out)
        self.assertEqual([], self.store().requirements)
        after = {name: (self.root / ".sdlc" / name).read_bytes() for name in before}
        self.assertEqual(before, after)
        cache = self.root / ".sdlc" / "cache" / "speckit"
        self.assertEqual("*\n", (cache / ".gitignore").read_text(encoding="utf-8"))
        draft = json.loads(next(cache.glob("*/draft.json")).read_text(encoding="utf-8"))
        self.assertEqual(digest, draft["fingerprint"])
        self.assertEqual("1.5.1", draft["speckit_version"])
        self.assertEqual(hashlib.sha256((self.folder / "spec.md").read_bytes()).hexdigest(),
                         draft["source_hashes"]["spec.md"])
        self.assertEqual(["T001", "T002", "T003"], [task["key"] for task in draft["tasks"]])

    def test_req081_apply_creates_only_proposed_items_after_typed_confirmation(self):
        sources = self.source_bytes()
        digest = self.preview()
        self.assertEqual(0, self.apply(digest), self.err)
        requirements = {r["id"]: r for r in self.store().requirements}
        self.assertEqual(["REQ-001", "REQ-002", "REQ-003", "REQ-004"], sorted(requirements))
        for req in requirements.values():
            self.assertEqual("proposed", req["maturity"])
            self.assertEqual("draft", req["status"])
            self.assertEqual([], req["owners"])
            self.assertEqual([], req["endorsements"])
            self.assertTrue(req["source"].startswith("specs/001-bookmarks/spec.md#"))
        self.assertEqual(
            ["Given a member, When they save a link, Then it appears in their list",
             "Given an invalid link, When they save it, Then an error is shown"],
            requirements["REQ-001"]["acceptance"],
        )
        self.assertEqual("Saving is the core value.", requirements["REQ-001"]["rationale"])
        self.assertEqual("must", requirements["REQ-003"]["priority"])
        questions = self.questions()
        self.assertEqual([(["REQ-002"], "free text or fixed list?"), (["REQ-004"], "CSV or JSON")],
                         [(q["requirements"], q["text"]) for q in questions])
        self.assertTrue(all(q["blocking"] and q["status"] == "open" and q["owner"] == "Pat" for q in questions))
        self.assertEqual(sources, self.source_bytes())
        tasks = json.loads(next((self.root / ".sdlc" / "cache" / "speckit").glob("*/draft-tasks.json"))
                           .read_text(encoding="utf-8"))
        self.assertEqual("draft-proposal-not-in-plan", tasks["status"])
        self.assertEqual([None, "REQ-001", "REQ-002"], [task["requirement"] for task in tasks["tasks"]])
        self.assertEqual([], self.store().tasks)
        event = [e for e in self.store().history() if e["event"] == "speckit-import"][-1]
        self.assertEqual(digest, event["fingerprint"])
        self.assertEqual("Pat", event["by"])

    def test_req081_apply_is_idempotent_and_never_updates_changed_items(self):
        self.assertEqual(0, self.apply(self.preview()), self.err)
        before = self.store().requirements
        self.assertEqual(0, self.apply(self.preview(), typed="wrong"), self.err)
        self.assertIn("Nothing to import", self.out)
        self.assertEqual(before, self.store().requirements)
        self.assertEqual(2, len(self.questions()))
        self.write(spec=SPEC.replace("store bookmarks per member", "store bookmarks per team").replace(
            "- **FR-002**", "- **FR-003**: System SHOULD sort bookmarks by date\n- **FR-002**"))
        digest = self.preview()
        self.assertIn("changed since import, not updated: REQ-003", self.out)
        self.assertIn("REQ-005 <- specs/001-bookmarks/spec.md#FR-003 [should]", self.out)
        self.assertEqual(0, self.apply(digest), self.err)
        requirements = {r["id"]: r for r in self.store().requirements}
        self.assertEqual("System MUST store bookmarks per member", requirements["REQ-003"]["title"])
        self.assertEqual(5, len(requirements))

    def test_req081_apply_refusals_write_nothing(self):
        self.assertEqual(2, self.run_cli("speckit", "import", "--from", self.FEATURE, "--apply", "--by", "Pat"))
        self.assertIn("No import preview found", self.err)
        digest = self.preview()
        self.assertEqual(2, self.run_cli("speckit", "import", "--from", self.FEATURE, "--apply"))
        self.assertIn("needs --by", self.err)
        self.assertEqual(2, self.apply(digest, typed="IMPORT SPECKIT 000000000000"))
        self.assertIn("Confirmation text did not match", self.err)
        with mock.patch.object(sys.stdin, "isatty", return_value=False):
            self.assertEqual(2, self.run_cli("speckit", "import", "--from", self.FEATURE, "--apply", "--by", "Pat"))
        self.assertIn("interactive terminal", self.err)
        self.assertEqual([], self.store().requirements)
        self.write(plan=PLAN + "\nMore detail.\n")
        self.assertEqual(2, self.apply(digest))
        self.assertIn("sources changed since the preview", self.err)
        digest = self.preview()
        self.assertEqual(0, self.run_cli("req", "add", "--title", "Unrelated"), self.err)
        self.assertEqual(2, self.apply(digest))
        self.assertIn("Tracker requirements changed since the preview", self.err)
        self.assertEqual(["Unrelated"], [r["title"] for r in self.store().requirements])
        self.assertEqual([], self.questions())

    def test_req081_malformed_or_ambiguous_structure_is_reported_not_guessed(self):
        cases = {
            "spec": (SPEC.replace("# Feature Specification:", "# Feature Spec:"), "expected '# Feature Specification"),
            "spec2": (SPEC.replace("(Priority: P1)", "(P1)"), "user story heading must be"),
            "spec3": (SPEC.replace("- **FR-002**: System MAY", "- FR-002: System MAY"),
                      "functional requirement must be"),
            "spec4": (SPEC.replace("- **FR-002**", "- **FR-001**"), "duplicate FR-001"),
            "spec5": (SPEC.replace("## Requirements *(mandatory)*", "## Needs"), "missing required section"),
            "spec6": (SPEC.replace("1. **Given** a bookmark", "Given a bookmark"), "US2 has no acceptance scenarios"),
            "tasks": (TASKS.replace("T003 [US2]", "T003 [US7]"), "references US7"),
            "tasks2": (TASKS.replace("- [ ] T001", "- [ ] TASK1"), "task must be"),
            "plan": (PLAN.replace("## Summary", "## Overview"), "missing required section '## Summary'"),
        }
        for key, (text, message) in cases.items():
            with self.subTest(key):
                self.write(spec=SPEC, plan=PLAN, tasks=TASKS)
                self.write(**{key.rstrip("0123456789"): text})
                self.assertEqual(2, self.run_cli("speckit", "import", "--from", self.FEATURE))
                self.assertIn("nothing was imported", self.err)
                self.assertIn(message, self.err)
                self.assertRegex(self.err, r"specs/001-bookmarks/\w+\.md")
        self.assertEqual([], self.store().requirements)

    def test_req081_source_folder_must_be_a_contained_spec_kit_folder(self):
        self.assertEqual(2, self.run_cli("speckit", "import", "--from", "../elsewhere"))
        self.assertIn("inside the repository", self.err)
        self.assertEqual(2, self.run_cli("speckit", "import", "--from", "."))
        self.assertIn("inside the repository", self.err)
        (self.root / "empty").mkdir()
        self.assertEqual(2, self.run_cli("speckit", "import", "--from", "empty"))
        self.assertIn("spec.md is required", self.err)
        (self.folder / "spec.md").write_bytes(b"x" * (speckit.MAX_SOURCE_BYTES + 1))
        self.assertEqual(2, self.run_cli("speckit", "import", "--from", self.FEATURE))

    def test_req081_after_g1_apply_needs_an_approved_change_request(self):
        self.assertEqual(0, self.run_cli("req", "add", "--title", "Baseline item"), self.err)
        self.approve("G1")
        digest = self.preview()
        self.assertIn("--cr <approved CR covering REQ-002, REQ-003, REQ-004, REQ-005>", self.out)
        self.assertEqual(2, self.apply(digest))
        self.assertEqual(1, len(self.store().requirements))
        cr_id = self.approve_change("REQ-002", "REQ-003", "REQ-004", "REQ-005")
        digest = self.preview()
        self.assertEqual(0, self.apply(digest, "--cr", cr_id), self.err)
        imported = [r for r in self.store().requirements if r["id"] != "REQ-001"]
        self.assertEqual({"change-pending"}, {r["status"] for r in imported})
        self.assertEqual({"proposed"}, {r["maturity"] for r in imported})


class ExportTests(SpeckitCase):
    def plan_fixture(self):
        self.assertEqual(0, self.run_cli("req", "add", "--title", "Save bookmarks", "--priority", "must",
                                         "--acceptance", "A member can save a link"), self.err)
        self.assertEqual(0, self.run_cli("req", "add", "--title", "Export bookmarks", "--priority", "could"),
                         self.err)
        self.approve("G1")
        self.approve("G2")
        self.assertEqual(0, self.run_cli("task", "add", "--title", "Build save", "--req", "REQ-001"), self.err)
        self.assertEqual(0, self.run_cli("task", "add", "--title", "Build export", "--req", "REQ-002"), self.err)
        self.approve("G3")

    def state_bytes(self) -> dict[str, bytes]:
        return {path.name: path.read_bytes() for path in (self.root / ".sdlc").glob("*") if path.is_file()}

    def test_req081_export_writes_spec_kit_layout_with_manifest_and_changes_nothing(self):
        self.plan_fixture()
        state = self.state_bytes()
        destination = self.root / "exports" / "bl-001"
        destination.parent.mkdir()
        self.assertEqual(0, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", "exports/bl-001"),
                         self.err)
        self.assertEqual(state, self.state_bytes())
        self.assertEqual({"spec.md", "plan.md", "tasks.md", "sdlc-export.json"},
                         {path.name for path in destination.iterdir()})
        spec = (destination / "spec.md").read_text(encoding="utf-8")
        self.assertIn("### User Story 1 - REQ-001 Save bookmarks (Priority: P1)", spec)
        self.assertIn("1. A member can save a link", spec)
        self.assertIn("- **FR-001**: REQ-002 MAY: Export bookmarks", spec)
        self.assertIn("evidence", (destination / "plan.md").read_text(encoding="utf-8"))
        tasks = (destination / "tasks.md").read_text(encoding="utf-8")
        self.assertIn("- [ ] T001 [US1] T-001 Build save", tasks)
        self.assertIn("- [ ] T002 T-002 Build export", tasks)
        manifest = json.loads((destination / "sdlc-export.json").read_text(encoding="utf-8"))
        self.assertEqual("BL-001", manifest["baseline"])
        self.assertEqual("1.5.1", manifest["speckit_version"])
        self.assertEqual(["REQ-001", "REQ-002"], manifest["requirements"])
        self.assertEqual(["T-001", "T-002"], manifest["tasks"])
        self.assertEqual({}, manifest["plan"]["omitted"])
        self.assertEqual(self.store().project["gates"]["G3"]["artifact_hashes"], manifest["plan"]["artifact_hashes"])
        for name in ("spec.md", "plan.md", "tasks.md"):
            self.assertEqual(hashlib.sha256((destination / name).read_bytes()).hexdigest(), manifest["files"][name])
        parsed = speckit.Parsed("exports/bl-001")
        for name, parser in (("spec.md", speckit.parse_spec), ("plan.md", speckit.parse_plan),
                             ("tasks.md", speckit.parse_tasks)):
            parser((destination / name).read_text(encoding="utf-8"), parsed)
        self.assertEqual([], parsed.errors)

    def test_req081_export_refuses_existing_or_state_destinations_and_missing_approvals(self):
        self.assertEqual(0, self.run_cli("req", "add", "--title", "Save bookmarks"), self.err)
        self.approve("G1")
        self.assertEqual(2, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", "out"))
        self.assertIn("G3 is not approved", self.err)
        self.approve("G2")
        self.assertEqual(0, self.run_cli("task", "add", "--title", "Build", "--req", "REQ-001"), self.err)
        self.approve("G3")
        self.assertEqual(2, self.run_cli("speckit", "export", "--baseline", "BL-009", "--out", "out"))
        self.assertIn("Unknown baseline", self.err)
        self.folder.joinpath("keep.txt").write_text("keep", encoding="utf-8")
        self.assertEqual(2, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", self.FEATURE))
        self.assertIn("already exists", self.err)
        self.assertEqual("keep", self.folder.joinpath("keep.txt").read_text(encoding="utf-8"))
        self.assertEqual(2, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", ".sdlc/export"))
        self.assertIn("inside .sdlc/", self.err)
        self.assertEqual(2, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", "no/parent/x"))
        self.assertIn("parent folder not found", self.err)
        self.assertFalse((self.root / "out").exists())

    def test_req081_export_includes_only_plan_artifacts_still_matching_g3(self):
        self.plan_fixture()
        (self.root / "docs" / "G3.md").write_text("edited after approval\n", encoding="utf-8")
        self.assertEqual(2, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", "out"))
        self.assertIn("No G3 plan artifact still matches", self.err)


class McpSpecKitT3WalkthroughTest(SpeckitCase):
    """T-297: synthetic M4 walkthrough of Spec Kit import and export with MCP read-only calls."""

    def mcp_session(self, *calls) -> dict:
        messages = [{"jsonrpc": "2.0", "id": 0, "method": "initialize",
                     "params": {"protocolVersion": "2025-11-25", "capabilities": {}}},
                    {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}]
        messages += [{"jsonrpc": "2.0", "id": index, "method": "tools/call",
                      "params": {"name": name, "arguments": arguments}}
                     for index, (name, arguments) in enumerate(calls, start=2)]
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        proc = subprocess.run([sys.executable, str(TOOLS_DIR / "sdlc_mcp.py"), "--root", str(self.root)],
                              input="".join(json.dumps(m) + "\n" for m in messages), capture_output=True,
                              text=True, encoding="utf-8", env=env, timeout=300)
        self.assertEqual(0, proc.returncode, proc.stderr)
        responses = {r["id"]: r for r in map(json.loads, proc.stdout.splitlines())}
        self.assertEqual("2025-11-25", responses[0]["result"]["protocolVersion"])
        self.assertEqual({tool.name for tool in sdlc_mcp.READ_ONLY_TOOLS},
                         {tool["name"] for tool in responses[1]["result"]["tools"]})
        return responses

    def state_bytes(self) -> dict[str, bytes]:
        return {path.name: path.read_bytes() for path in (self.root / ".sdlc").glob("*") if path.is_file()}

    def text(self, response) -> str:
        self.assertFalse(response["result"]["isError"], response)
        return response["result"]["content"][0]["text"]

    def test_req080_req081_t3_walkthrough_import_mcp_reads_and_export(self):
        sources = self.source_bytes()
        self.assertEqual(0, self.apply(self.preview()), self.err)

        state = self.state_bytes()
        responses = self.mcp_session(
            ("requirement_list", {}), ("requirement_show", {"id": "REQ-002"}), ("question_list", {}),
            ("speckit_import", {}), ("sdlc_validate", {}),
        )
        listed = self.text(responses[2])
        for req_id in ("REQ-001", "REQ-002", "REQ-003", "REQ-004"):
            self.assertIn(req_id, listed)
        shown = json.loads(self.text(responses[3]))
        self.assertEqual(("proposed", "specs/001-bookmarks/spec.md#US2"), (shown["maturity"], shown["source"]))
        self.assertIn("free text or fixed list?", self.text(responses[4]))
        self.assertEqual(sdlc_mcp.INVALID_PARAMS, responses[5]["error"]["code"])
        self.text(responses[6])
        self.assertEqual(state, self.state_bytes())

        for question in self.questions():
            self.assertEqual(0, self.run_cli("discussion", "question", "answer", question["id"],
                                             "--answer", "Decided in walkthrough", "--by", "Pat"), self.err)
        self.approve("G1")
        self.approve("G2")
        self.assertEqual(0, self.run_cli("task", "add", "--title", "Build save", "--req", "REQ-001"), self.err)
        self.assertEqual(0, self.run_cli("task", "add", "--title", "Store per member", "--req", "REQ-003"),
                         self.err)
        self.approve("G3")

        state = self.state_bytes()
        responses = self.mcp_session(("baseline_show", {"id": "BL-001"}), ("task_show", {"id": "T-001"}),
                                     ("requirement_list", {"status": "baselined"}))
        self.assertEqual("BL-001", json.loads(self.text(responses[2]))["id"])
        self.assertEqual(["REQ-001"], json.loads(self.text(responses[3]))["requirements"])
        self.assertIn("REQ-004", self.text(responses[4]))
        (self.root / "exports").mkdir()
        self.assertEqual(0, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", "exports/bl-001"),
                         self.err)
        self.assertEqual(state, self.state_bytes())
        destination = self.root / "exports" / "bl-001"
        manifest = json.loads((destination / "sdlc-export.json").read_text(encoding="utf-8"))
        self.assertEqual(["REQ-001", "REQ-002", "REQ-003", "REQ-004"], manifest["requirements"])
        self.assertEqual(["T-001", "T-002"], manifest["tasks"])
        self.assertEqual({}, manifest["plan"]["omitted"])
        parsed = speckit.Parsed("exports/bl-001")
        speckit.parse_spec((destination / "spec.md").read_text(encoding="utf-8"), parsed)
        speckit.parse_tasks((destination / "tasks.md").read_text(encoding="utf-8"), parsed)
        self.assertEqual([], parsed.errors)
        self.assertEqual(sources, self.source_bytes())
        self.assertEqual(0, self.run_cli("validate"), self.out + self.err)
        self.assertFalse((self.root / "out").exists())
        self.assertEqual(0, self.run_cli("gate", "request", "G3", "--artifact", "docs/G3.md",
                                         "--artifact", "docs/G2.md", "--summary", "s"), self.err)
        self.assertEqual(0, self.human("gate", "approve", "G3", "--by", "Pat", typed="APPROVE G3"), self.err)
        (self.root / "docs" / "G2.md").write_text("changed\n", encoding="utf-8")
        self.assertEqual(0, self.run_cli("speckit", "export", "--baseline", "BL-001", "--out", "out"), self.err)
        self.assertIn("Omitted G3 artifact docs/G2.md: changed since G3 approval", self.out)
        manifest = json.loads((self.root / "out" / "sdlc-export.json").read_text(encoding="utf-8"))
        self.assertEqual(["docs/G3.md"], manifest["plan"]["included"])
        self.assertEqual({"docs/G2.md": "changed since G3 approval"}, manifest["plan"]["omitted"])
        plan = (self.root / "out" / "plan.md").read_text(encoding="utf-8")
        self.assertIn("- docs/G2.md: changed since G3 approval", plan)
        self.assertNotIn("\nchanged\n", plan)


if __name__ == "__main__":
    unittest.main()
