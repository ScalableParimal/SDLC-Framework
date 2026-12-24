"""Tests for the local stdio MCP server (REQ-080, ADR-030).

Run from the repository root:  python -m unittest discover -s sdlc/tools -p test_mcp.py
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sdlc_mcp  # noqa: E402
import sdlc_cli.cli  # noqa: E402

TOOLS_DIR = Path(__file__).resolve().parent
SDLC_PY = TOOLS_DIR / "sdlc.py"


class StubRunner:
    """Records CLI calls; answers `autonomy status` with a chosen profile line."""

    def __init__(self, profile_line="Autonomy: Assisted (default)", profile_exit=0, result=None):
        self.profile_line = profile_line
        self.profile_exit = profile_exit
        self.result = result or sdlc_mcp.CliResult(0, "ok\n", "")
        self.calls: list[list[str]] = []

    def __call__(self, root: Path, argv: list[str]) -> sdlc_mcp.CliResult:
        self.calls.append(list(argv))
        if argv == ["autonomy", "status"]:
            return sdlc_mcp.CliResult(self.profile_exit, self.profile_line + "\n", "")
        return self.result

    def tool_calls(self) -> list[list[str]]:
        return [call for call in self.calls if call != ["autonomy", "status"]]


def request(method, params=None, request_id=1) -> dict:
    message = {"jsonrpc": "2.0", "id": request_id, "method": method}
    if params is not None:
        message["params"] = params
    return message


class McpCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def server(self, runner=None, version="2025-11-25") -> tuple[sdlc_mcp.Server, StubRunner]:
        runner = runner or StubRunner()
        server = sdlc_mcp.Server(self.root, runner)
        response = server.handle(request("initialize", {"protocolVersion": version, "capabilities": {}}))
        self.assertIn("result", response)
        return server, runner

    def call(self, server, name, arguments=None) -> dict:
        params = {"name": name}
        if arguments is not None:
            params["arguments"] = arguments
        return server.handle(request("tools/call", params, 7))

    def tool_names(self, server) -> set[str]:
        return {tool["name"] for tool in server.handle(request("tools/list"))["result"]["tools"]}


class ProtocolTests(McpCase):
    def test_req080_negotiates_each_supported_protocol_version(self):
        for version in ("2026-07-28", "2025-11-25"):
            server = sdlc_mcp.Server(self.root, StubRunner())
            result = server.handle(request("initialize", {"protocolVersion": version}))["result"]
            self.assertEqual(version, result["protocolVersion"])
            self.assertEqual({"tools": {"listChanged": False}}, result["capabilities"])
            self.assertEqual("sdlc-framework", result["serverInfo"]["name"])

    def test_req080_unsupported_protocol_version_is_refused_with_supported_list(self):
        server = sdlc_mcp.Server(self.root, StubRunner())
        response = server.handle(request("initialize", {"protocolVersion": "2024-11-05"}))
        self.assertEqual(sdlc_mcp.INVALID_PARAMS, response["error"]["code"])
        self.assertEqual(["2026-07-28", "2025-11-25"], response["error"]["data"]["supported"])
        self.assertEqual("2024-11-05", response["error"]["data"]["requested"])
        self.assertEqual(sdlc_mcp.INVALID_REQUEST, server.handle(request("tools/list"))["error"]["code"])

    def test_req080_requests_before_initialize_are_refused_except_ping(self):
        runner = StubRunner()
        server = sdlc_mcp.Server(self.root, runner)
        self.assertEqual({}, server.handle(request("ping"))["result"])
        for method in ("tools/list", "tools/call"):
            response = server.handle(request(method, {"name": "sdlc_status"}))
            self.assertEqual(sdlc_mcp.INVALID_REQUEST, response["error"]["code"])
        self.assertEqual([], runner.calls)

    def test_req080_json_rpc_errors_notifications_and_client_responses(self):
        server, _ = self.server()
        self.assertEqual(sdlc_mcp.METHOD_NOT_FOUND,
                         server.handle(request("resources/list"))["error"]["code"])
        self.assertEqual(sdlc_mcp.INVALID_REQUEST, server.handle({"id": 1, "method": "ping"})["error"]["code"])
        self.assertEqual(sdlc_mcp.INVALID_PARAMS,
                         server.handle({"jsonrpc": "2.0", "id": 2, "method": "ping", "params": []})["error"]["code"])
        self.assertIsNone(server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIsNone(server.handle({"jsonrpc": "2.0", "id": 3, "result": {}}))
        self.assertEqual(sdlc_mcp.INVALID_PARAMS,
                         server.handle(request("tools/call", {"name": "gate_approve"}))["error"]["code"])

    def test_req080_stdio_loop_reports_parse_errors_and_skips_notifications(self):
        server = sdlc_mcp.Server(self.root, StubRunner())
        stdin = io.StringIO(
            "not json\n\n"
            + json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n"
            + json.dumps(request("ping", request_id=5)) + "\n"
        )
        stdout = io.StringIO()
        sdlc_mcp.serve(server, stdin, stdout)
        lines = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(2, len(lines))
        self.assertEqual(sdlc_mcp.PARSE_ERROR, lines[0]["error"]["code"])
        self.assertIsNone(lines[0]["id"])
        self.assertEqual({"jsonrpc": "2.0", "id": 5, "result": {}}, lines[1])


class ToolTableTests(McpCase):
    def test_req080_tool_descriptors_have_closed_schemas_and_annotations(self):
        server, _ = self.server(StubRunner("Autonomy: Autonomous (owner set)"))
        for tool in server.handle(request("tools/list"))["result"]["tools"]:
            self.assertEqual("object", tool["inputSchema"]["type"], tool["name"])
            self.assertFalse(tool["inputSchema"]["additionalProperties"], tool["name"])
            self.assertFalse(tool["annotations"]["destructiveHint"], tool["name"])
            self.assertFalse(tool["annotations"]["openWorldHint"], tool["name"])
        read_only = {tool.name for tool in sdlc_mcp.READ_ONLY_TOOLS}
        for tool in (*sdlc_mcp.READ_ONLY_TOOLS, *sdlc_mcp.STATE_CHANGING_TOOLS):
            self.assertEqual(tool.name in read_only, tool.descriptor()["annotations"]["readOnlyHint"])

    def test_req080_excluded_commands_are_never_listed_under_any_profile(self):
        for line in ("Autonomy: Assisted", "Autonomy: Balanced", "Autonomy: Autonomous"):
            server, _ = self.server(StubRunner(line))
            listed = self.tool_names(server)
            tools = {tool.name: tool for tool in (*sdlc_mcp.READ_ONLY_TOOLS, *sdlc_mcp.STATE_CHANGING_TOOLS)}
            for name in listed:
                self.assertFalse(sdlc_mcp.excluded(tools[name].command), name)
                self.assertNotIn(tools[name].command[0], {"gate", "deploy", "issues", "autonomy"})

    def test_req080_excluded_prefixes_name_real_cli_commands(self):
        parser = sdlc_cli.cli.build_parser()

        def choices(p):
            action = next(a for a in p._actions if isinstance(a, argparse._SubParsersAction))
            return action.choices

        for prefix in sdlc_mcp.EXCLUDED_COMMAND_PREFIXES:
            owner = parser
            for word in prefix:
                self.assertIn(word, choices(owner), f"excluded prefix {prefix} is not a CLI command")
                owner = choices(owner)[word]

    def test_req080_tool_table_check_rejects_an_excluded_command(self):
        rogue = sdlc_mcp.Tool("approve", "Approve", "x", ("gate", "approve"), sdlc_mcp.object_schema())
        original = sdlc_mcp.READ_ONLY_TOOLS
        sdlc_mcp.READ_ONLY_TOOLS = (*original, rogue)
        try:
            with self.assertRaisesRegex(RuntimeError, "excluded command"):
                sdlc_mcp.check_tool_table()
        finally:
            sdlc_mcp.READ_ONLY_TOOLS = original

    def test_req080_state_changing_tools_follow_the_autonomy_profile(self):
        gated = {tool.name for tool in sdlc_mcp.STATE_CHANGING_TOOLS}
        read_only = {tool.name for tool in sdlc_mcp.READ_ONLY_TOOLS}
        cases = {
            "Autonomy: Assisted (default)": False,
            "Autonomy: Balanced (owner set)": True,
            "Autonomy: Autonomous (owner set)": True,
        }
        for line, expected in cases.items():
            server, _ = self.server(StubRunner(line))
            names = self.tool_names(server)
            self.assertEqual(read_only | gated if expected else read_only, names, line)

    def test_req080_profile_read_failure_fails_closed_to_assisted(self):
        gated = {tool.name for tool in sdlc_mcp.STATE_CHANGING_TOOLS}
        for runner in (StubRunner("Autonomy: Balanced", profile_exit=1), StubRunner("garbled output"),
                       StubRunner("Autonomy: Balancedish")):
            server, _ = self.server(runner)
            self.assertFalse(gated & self.tool_names(server))
            response = self.call(server, "task_start", {"id": "T-001"})
            self.assertEqual(sdlc_mcp.INVALID_PARAMS, response["error"]["code"])
            self.assertEqual([], runner.tool_calls())

    def test_req080_profile_is_rechecked_on_every_call(self):
        runner = StubRunner("Autonomy: Balanced")
        server, _ = self.server(runner)
        self.assertIn("task_start", self.tool_names(server))
        runner.profile_line = "Autonomy: Assisted"
        self.assertEqual(sdlc_mcp.INVALID_PARAMS,
                         self.call(server, "task_start", {"id": "T-001"})["error"]["code"])
        self.assertEqual([], runner.tool_calls())


class ArgumentTests(McpCase):
    def test_req080_schema_violations_return_tool_errors_without_running_the_cli(self):
        server, runner = self.server(StubRunner("Autonomy: Balanced"))
        bad = [
            ("task_show", {}),
            ("task_show", {"id": "T-1; rm -rf /"}),
            ("task_show", {"id": "T-001", "extra": True}),
            ("task_list", {"status": "finished"}),
            ("sdlc_trace", {"skip_qa": "yes"}),
            ("task_add_evidence", {"id": "T-001", "evidence": "line\nbreak"}),
            ("task_add_evidence", {"id": "T-001", "evidence": "   "}),
            ("task_record_documentation_outcome", {"id": "T-001"}),
            ("task_record_documentation_outcome",
             {"id": "T-001", "updated_paths": ["README.md"], "not_needed_reason": "both"}),
        ]
        for name, arguments in bad:
            result = self.call(server, name, arguments)["result"]
            self.assertTrue(result["isError"], (name, arguments))
            self.assertIn("Invalid arguments", result["content"][0]["text"])
        self.assertEqual([], runner.tool_calls())

    def test_req080_untrusted_values_cannot_become_cli_options(self):
        server, runner = self.server(StubRunner("Autonomy: Balanced"))
        self.call(server, "task_add_evidence", {"id": "T-001", "evidence": "--status=done"})
        self.call(server, "task_submit_for_review", {"id": "T-002", "evidence": "-h"})
        self.call(server, "requirement_list", {"area": "--json"})
        self.assertEqual([
            ["task", "update", "T-001", "--evidence=--status=done"],
            ["task", "update", "T-002", "--status=review", "--evidence=-h"],
            ["req", "list", "--area=--json"],
        ], runner.tool_calls())

    def test_req080_documentation_paths_must_stay_inside_the_repository(self):
        server, runner = self.server(StubRunner("Autonomy: Autonomous"))
        for path in ("../outside.md", "docs/../../x.md", "/etc/passwd", "C:/Windows/x.md", "\\\\host\\share\\x",
                     "docs\\..\\..\\x.md", "C:x.md"):
            result = self.call(server, "task_record_documentation_outcome",
                               {"id": "T-001", "updated_paths": [path]})["result"]
            self.assertTrue(result["isError"], path)
        self.assertEqual([], runner.tool_calls())
        self.call(server, "task_record_documentation_outcome",
                  {"id": "T-001", "updated_paths": ["docs/business/user-guide.md"]})
        self.assertEqual([["task", "update", "T-001", "--docs-updated=docs/business/user-guide.md"]],
                         runner.tool_calls())

    def test_req080_read_only_tools_map_to_fixed_cli_argument_arrays(self):
        server, runner = self.server()
        self.call(server, "sdlc_status")
        self.call(server, "sdlc_trace", {"skip_qa": True})
        self.call(server, "task_show", {"id": "T-010"})
        self.call(server, "baseline_show", {"id": "BL-031"})
        self.call(server, "question_list", {})
        self.assertEqual([
            ["status"], ["trace", "--skip-qa"], ["task", "show", "T-010"],
            ["baseline", "show", "BL-031"], ["discussion", "question", "list"],
        ], runner.tool_calls())


class FailureMappingTests(McpCase):
    def test_req080_cli_failure_is_a_tool_error_with_its_message(self):
        runner = StubRunner(result=sdlc_mcp.CliResult(2, "", "error: Unknown task T-999\n"))
        server, _ = self.server(runner)
        result = self.call(server, "task_show", {"id": "T-999"})["result"]
        self.assertTrue(result["isError"])
        self.assertEqual("error: Unknown task T-999", result["content"][0]["text"])

    def test_req080_silent_failure_and_long_output_are_reported_plainly(self):
        server, _ = self.server(StubRunner(result=sdlc_mcp.CliResult(1, "", "")))
        result = self.call(server, "sdlc_validate")["result"]
        self.assertEqual("The SDLC CLI failed with exit code 1.", result["content"][0]["text"])
        big = "x" * (sdlc_mcp.MAX_OUTPUT_CHARS + 10)
        server, _ = self.server(StubRunner(result=sdlc_mcp.CliResult(0, big, "")))
        text = self.call(server, "sdlc_status")["result"]["content"][0]["text"]
        self.assertTrue(text.endswith("[output truncated]"))
        self.assertLessEqual(len(text), sdlc_mcp.MAX_OUTPUT_CHARS + 30)

    def test_req080_run_cli_uses_argument_arrays_without_shell_or_stdin(self):
        calls = []

        def fake_run(argv, **kwargs):
            calls.append((argv, kwargs))
            return subprocess.CompletedProcess(argv, 0, "out", "")

        original = sdlc_mcp.subprocess.run
        sdlc_mcp.subprocess.run = fake_run
        try:
            result = sdlc_mcp.run_cli(self.root, ["task", "show", "T-001"])
        finally:
            sdlc_mcp.subprocess.run = original
        argv, kwargs = calls[0]
        self.assertEqual([sys.executable, str(sdlc_mcp.SDLC_PY), "--root", str(self.root), "task", "show", "T-001"],
                         argv)
        self.assertFalse(kwargs["shell"])
        self.assertEqual(subprocess.DEVNULL, kwargs["stdin"])
        self.assertEqual(sdlc_mcp.CLI_TIMEOUT_SECONDS, kwargs["timeout"])
        self.assertEqual(0, result.exit_code)

    def test_req080_server_module_imports_no_network_libraries(self):
        tree = ast.parse((TOOLS_DIR / "sdlc_mcp.py").read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertFalse(imported & {"socket", "http", "urllib", "ssl", "asyncio", "requests", "ftplib",
                                     "smtplib", "xmlrpc", "socketserver"}, imported)


class StdioRoundTripTests(McpCase):
    def test_req080_stdio_session_against_a_sample_project(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
        project = self.root / "sample"
        created = subprocess.run([sys.executable, str(SDLC_PY), "sample", "create", "--dir", str(project), "--phase", "review"],
                                 capture_output=True, text=True, encoding="utf-8", env=env, timeout=300)
        self.assertEqual(0, created.returncode, created.stderr)
        messages = [
            request("initialize", {"protocolVersion": "2026-07-28", "capabilities": {}}, 1),
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            request("tools/list", None, 2),
            request("tools/call", {"name": "sdlc_status", "arguments": {}}, 3),
            request("tools/call", {"name": "task_start", "arguments": {"id": "T-001"}}, 4),
        ]
        proc = subprocess.run(
            [sys.executable, str(TOOLS_DIR / "sdlc_mcp.py"), "--root", str(project)],
            input="".join(json.dumps(m) + "\n" for m in messages),
            capture_output=True, text=True, encoding="utf-8", env=env, timeout=300,
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
        responses = {r["id"]: r for r in map(json.loads, proc.stdout.splitlines())}
        self.assertEqual([1, 2, 3, 4], sorted(responses))
        self.assertEqual("2026-07-28", responses[1]["result"]["protocolVersion"])
        names = {tool["name"] for tool in responses[2]["result"]["tools"]}
        self.assertEqual({tool.name for tool in sdlc_mcp.READ_ONLY_TOOLS}, names)
        status = responses[3]["result"]
        self.assertFalse(status["isError"])
        self.assertIn("Phase", status["content"][0]["text"])
        self.assertEqual(sdlc_mcp.INVALID_PARAMS, responses[4]["error"]["code"])


if __name__ == "__main__":
    unittest.main()
