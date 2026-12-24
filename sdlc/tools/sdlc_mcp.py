#!/usr/bin/env python3
"""Local stdio MCP server for the Agentic SDLC tracker (REQ-080, ADR-030).

Start it from an agent host with ``python sdlc/tools/sdlc_mcp.py [--root <repo>]``. It speaks
newline-delimited JSON-RPC 2.0 on stdin/stdout, exposes tools only, and runs every tool as the
trusted ``sdlc.py`` CLI from this framework source with a fixed, allowlisted argument array.
Standard library only; no network access, credentials, resources, prompts or sampling.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Callable

if __name__ == "__main__":
    sys.dont_write_bytecode = True

TOOLS_DIR = Path(__file__).resolve().parent
SDLC_PY = TOOLS_DIR / "sdlc.py"
SERVER_NAME = "sdlc-framework"
SUPPORTED_PROTOCOL_VERSIONS = ("2026-07-28", "2025-11-25")
CLI_TIMEOUT_SECONDS = 120
MAX_OUTPUT_CHARS = 200_000
# Profiles under which the state-changing tools are registered (ADR-023, ADR-030).
STATE_CHANGING_PROFILES = frozenset({"balanced", "autonomous"})

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603

# Command prefixes the server must never expose: approvals and rejections, risk assignment,
# typed-confirmation commands, autonomy and GitHub-approval settings, and any `issues` command
# (sync apply and the networked dry-run). Checked when the tool table is built.
EXCLUDED_COMMAND_PREFIXES: tuple[tuple[str, ...], ...] = (
    ("gate", "approve"), ("gate", "reject"),
    ("cr", "approve"), ("cr", "reject"), ("cr", "risk"), ("cr", "classify"),
    ("change-review", "approve"), ("change-review", "reject"),
    ("deploy", "approve"), ("deploy", "supersede"),
    ("bug", "risk"),
    ("risk-routing",), ("autonomy",), ("github-approvals",), ("approvers",),
    ("issues",), ("project",), ("security",), ("handover",),
    ("task", "batch"), ("state",), ("speckit", "import"),
)

ID_PATTERNS = {
    "task": r"^T-\d{3,}$",
    "cr": r"^CR-\d{3,}$",
    "req": r"^REQ-\d{3,}$",
    "baseline": r"^BL-\d{3,}$",
}
TASK_STATUSES = ["todo", "in-progress", "review", "done", "blocked", "cancelled"]
REQ_STATUSES = ["draft", "baselined", "change-pending", "removed"]


class ToolInputError(ValueError):
    """Tool arguments that fail schema or containment checks (returned as a tool error)."""


def id_property(kind: str, description: str) -> dict:
    return {"type": "string", "pattern": ID_PATTERNS[kind], "description": description}


def text_property(description: str, max_length: int = 2000) -> dict:
    return {"type": "string", "minLength": 1, "maxLength": max_length, "description": description}


def object_schema(properties: dict | None = None, required: list[str] | None = None) -> dict:
    schema: dict = {"type": "object", "properties": properties or {}, "additionalProperties": False}
    if required:
        schema["required"] = required
    return schema


@dataclass(frozen=True)
class Tool:
    name: str
    title: str
    description: str
    command: tuple[str, ...]
    schema: dict
    build: Callable[[dict, Path], list[str]] = field(default=lambda args, root: [])
    read_only: bool = True

    def descriptor(self) -> dict:
        return {
            "name": self.name,
            "title": self.title,
            "description": self.description,
            "inputSchema": self.schema,
            "annotations": {
                "title": self.title,
                "readOnlyHint": self.read_only,
                "destructiveHint": False,
                "idempotentHint": self.read_only,
                "openWorldHint": False,
            },
        }


def option(name: str, value: str) -> str:
    # `--name=value` keeps untrusted values from being parsed as separate options.
    return f"{name}={value}"


def contained_path(root: Path, value: str) -> str:
    path = Path(value)
    # Check Windows forms on every platform: on POSIX `C:/x` and `..\x` would otherwise look relative.
    windows = PureWindowsPath(value)
    if (path.is_absolute() or path.drive or path.root or not path.parts or ".." in path.parts
            or windows.drive or windows.root or ".." in windows.parts):
        raise ToolInputError(f"Path must be repository-relative without parent traversal: {value!r}")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise ToolInputError(f"Path must resolve inside the repository: {value!r}")
    return path.as_posix()


def build_task_list(args: dict, root: Path) -> list[str]:
    return [option("--status", args["status"])] if "status" in args else []


def build_req_list(args: dict, root: Path) -> list[str]:
    extra = [option("--status", args["status"])] if "status" in args else []
    if "area" in args:
        extra.append(option("--area", args["area"]))
    return extra


def build_trace(args: dict, root: Path) -> list[str]:
    return ["--skip-qa"] if args.get("skip_qa") else []


def positional_id(args: dict, root: Path) -> list[str]:
    return [args["id"]]


def build_task_start(args: dict, root: Path) -> list[str]:
    return [args["id"], "--status=in-progress"]


def build_task_review(args: dict, root: Path) -> list[str]:
    return [args["id"], "--status=review", option("--evidence", args["evidence"])]


def build_task_evidence(args: dict, root: Path) -> list[str]:
    return [args["id"], option("--evidence", args["evidence"])]


def build_docs_outcome(args: dict, root: Path) -> list[str]:
    paths = args.get("updated_paths")
    reason = args.get("not_needed_reason")
    if (paths is None) == (reason is None):
        raise ToolInputError("Provide exactly one of updated_paths or not_needed_reason.")
    if reason is not None:
        return [args["id"], option("--docs-not-needed", reason)]
    return [args["id"], *(option("--docs-updated", contained_path(root, p)) for p in paths)]


READ_ONLY_TOOLS = (
    Tool("sdlc_status", "Lifecycle status", "Show phase, gates, counts and the next step.",
         ("status",), object_schema()),
    Tool("sdlc_validate", "Validate tracker state",
         "Check tracker state consistency. A non-zero exit is returned as a tool error.",
         ("validate",), object_schema()),
    Tool("sdlc_trace", "Traceability matrix", "Print the requirement to task to test matrix.",
         ("trace",),
         object_schema({"skip_qa": {"type": "boolean", "description": "Omit optional QA design coverage"}}),
         build_trace),
    Tool("task_list", "List tasks", "List backlog tasks, optionally filtered by status.",
         ("task", "list"),
         object_schema({"status": {"type": "string", "enum": TASK_STATUSES}}), build_task_list),
    Tool("task_show", "Show task", "Show one task record as JSON.", ("task", "show"),
         object_schema({"id": id_property("task", "Task ID, for example T-001")}, ["id"]), positional_id),
    Tool("cr_list", "List change requests", "List change requests and their status.",
         ("cr", "list"), object_schema()),
    Tool("cr_show", "Show change request", "Show one change request record as JSON.",
         ("cr", "show"),
         object_schema({"id": id_property("cr", "Change request ID, for example CR-001")}, ["id"]),
         positional_id),
    Tool("requirement_list", "List requirements",
         "List requirements, optionally filtered by status or subject area.", ("req", "list"),
         object_schema({
             "status": {"type": "string", "enum": REQ_STATUSES},
             "area": text_property("Subject area (case-insensitive)", 200),
         }), build_req_list),
    Tool("requirement_show", "Show requirement", "Show one requirement record as JSON.",
         ("req", "show"),
         object_schema({"id": id_property("req", "Requirement ID, for example REQ-001")}, ["id"]),
         positional_id),
    Tool("requirement_history", "Requirement history", "Show a requirement's revision history.",
         ("req", "history"),
         object_schema({"id": id_property("req", "Requirement ID, for example REQ-001")}, ["id"]),
         positional_id),
    Tool("baseline_show", "Show baseline", "Show an approved G1 requirement baseline snapshot.",
         ("baseline", "show"),
         object_schema({"id": id_property("baseline", "Baseline ID, for example BL-001")}, ["id"]),
         positional_id),
    Tool("question_list", "List questions", "List linked requirement questions.",
         ("discussion", "question", "list"), object_schema()),
)

TASK_ID = {"id": id_property("task", "Task ID, for example T-001")}
EVIDENCE = text_property("Verification evidence, for example the test command and result")
STATE_CHANGING_TOOLS = (
    Tool("task_start", "Start task",
         "Move a task to in-progress. The CLI enforces G3, dependencies and change pauses.",
         ("task", "update"), object_schema(dict(TASK_ID), ["id"]), build_task_start, read_only=False),
    Tool("task_submit_for_review", "Submit task for review",
         "Move a task to review with verification evidence. Never completes the task.",
         ("task", "update"), object_schema({**TASK_ID, "evidence": EVIDENCE}, ["id", "evidence"]),
         build_task_review, read_only=False),
    Tool("task_add_evidence", "Add task evidence",
         "Append verification evidence to a task without changing its status.",
         ("task", "update"), object_schema({**TASK_ID, "evidence": EVIDENCE}, ["id", "evidence"]),
         build_task_evidence, read_only=False),
    Tool("task_record_documentation_outcome", "Record documentation outcome",
         "Record updated repository-relative documentation paths or a reason no update is needed.",
         ("task", "update"),
         object_schema({
             **TASK_ID,
             "updated_paths": {
                 "type": "array", "minItems": 1, "maxItems": 20,
                 "items": text_property("Repository-relative documentation path", 400),
             },
             "not_needed_reason": text_property("Reason no documentation update is needed", 1000),
         }, ["id"]),
         build_docs_outcome, read_only=False),
)


def excluded(command: tuple[str, ...]) -> bool:
    return any(command[:len(prefix)] == prefix for prefix in EXCLUDED_COMMAND_PREFIXES)


def check_tool_table() -> None:
    names = [tool.name for tool in (*READ_ONLY_TOOLS, *STATE_CHANGING_TOOLS)]
    if len(names) != len(set(names)):
        raise RuntimeError("Duplicate MCP tool names.")
    for tool in (*READ_ONLY_TOOLS, *STATE_CHANGING_TOOLS):
        if excluded(tool.command):
            raise RuntimeError(f"MCP tool {tool.name} maps to an excluded command.")


check_tool_table()


def validate_schema(value: object, schema: dict, where: str = "arguments") -> None:
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            raise ToolInputError(f"{where} must be an object.")
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                raise ToolInputError(f"{where}.{name} is required.")
        for name, item in value.items():
            if name not in properties:
                raise ToolInputError(f"{where}.{name} is not an accepted argument.")
            validate_schema(item, properties[name], f"{where}.{name}")
    elif kind == "string":
        if not isinstance(value, str):
            raise ToolInputError(f"{where} must be a string.")
        if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
            raise ToolInputError(f"{where} must not contain control characters.")
        if len(value) < schema.get("minLength", 0) or len(value) > schema.get("maxLength", 10_000):
            raise ToolInputError(f"{where} has an invalid length.")
        if "enum" in schema and value not in schema["enum"]:
            raise ToolInputError(f"{where} must be one of: {', '.join(schema['enum'])}.")
        if "pattern" in schema and not re.fullmatch(schema["pattern"].strip("^$"), value):
            raise ToolInputError(f"{where} does not match the expected format.")
        if not value.strip():
            raise ToolInputError(f"{where} must not be blank.")
    elif kind == "boolean":
        if not isinstance(value, bool):
            raise ToolInputError(f"{where} must be a boolean.")
    elif kind == "array":
        if not isinstance(value, list):
            raise ToolInputError(f"{where} must be an array.")
        if len(value) < schema.get("minItems", 0) or len(value) > schema.get("maxItems", 1000):
            raise ToolInputError(f"{where} has an invalid number of items.")
        for index, item in enumerate(value):
            validate_schema(item, schema["items"], f"{where}[{index}]")
    else:
        raise ToolInputError(f"{where} uses an unsupported schema type.")


@dataclass
class CliResult:
    exit_code: int
    stdout: str
    stderr: str


def run_cli(root: Path, argv: list[str]) -> CliResult:
    """Run the trusted CLI with an argument array: no shell, no TTY, bounded time."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    try:
        proc = subprocess.run(
            [sys.executable, str(SDLC_PY), "--root", str(root), *argv],
            cwd=root, stdin=subprocess.DEVNULL, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=CLI_TIMEOUT_SECONDS, env=env, shell=False,
        )
    except subprocess.TimeoutExpired:
        return CliResult(124, "", f"error: the SDLC CLI did not finish within {CLI_TIMEOUT_SECONDS} seconds.")
    except OSError as exc:
        return CliResult(127, "", f"error: could not start the SDLC CLI: {exc}")
    return CliResult(proc.returncode, proc.stdout, proc.stderr)


def active_profile(root: Path, runner: Callable[[Path, list[str]], CliResult]) -> str:
    """Read the profile through the CLI; any failure counts as Assisted (fail closed)."""
    result = runner(root, ["autonomy", "status"])
    match = re.match(r"Autonomy: (Assisted|Balanced|Autonomous)\b", result.stdout)
    if result.exit_code != 0 or match is None:
        return "assisted"
    return match.group(1).lower()


def tool_text(result: CliResult) -> str:
    text = "\n".join(part.rstrip() for part in (result.stdout, result.stderr) if part.strip())
    if result.exit_code != 0 and not text:
        text = f"The SDLC CLI failed with exit code {result.exit_code}."
    if len(text) > MAX_OUTPUT_CHARS:
        text = text[:MAX_OUTPUT_CHARS] + "\n[output truncated]"
    return text


def find_project_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / ".sdlc" / "project.json").is_file():
            return candidate
    raise SystemExit("sdlc_mcp: no SDLC project found; start the server inside the repository or pass --root.")


class Server:
    def __init__(self, root: Path, runner: Callable[[Path, list[str]], CliResult] = run_cli):
        self.root = root.resolve()
        self.runner = runner
        self.protocol_version: str | None = None

    def available_tools(self) -> dict[str, Tool]:
        tools = {tool.name: tool for tool in READ_ONLY_TOOLS}
        if active_profile(self.root, self.runner) in STATE_CHANGING_PROFILES:
            tools.update({tool.name: tool for tool in STATE_CHANGING_TOOLS})
        return tools

    def handle(self, message: object) -> dict | None:
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return error_response(None, INVALID_REQUEST, "Invalid JSON-RPC 2.0 request.")
        request_id = message.get("id")
        method = message.get("method")
        is_notification = "id" not in message
        if not isinstance(method, str):
            if "method" not in message and ("result" in message or "error" in message):
                return None  # a client response; the server sends no requests
            return error_response(request_id, INVALID_REQUEST, "Missing method.")
        if is_notification:
            return None
        params = message.get("params", {})
        if not isinstance(params, dict):
            return error_response(request_id, INVALID_PARAMS, "params must be an object.")
        try:
            if method == "initialize":
                return self.initialize(request_id, params)
            if method == "ping":
                return result_response(request_id, {})
            if self.protocol_version is None:
                return error_response(request_id, INVALID_REQUEST, "Server not initialized.")
            if method == "tools/list":
                tools = [tool.descriptor() for tool in self.available_tools().values()]
                return result_response(request_id, {"tools": tools})
            if method == "tools/call":
                return self.call_tool(request_id, params)
            return error_response(request_id, METHOD_NOT_FOUND, f"Method not found: {method}")
        except Exception as exc:  # pragma: no cover - defensive: never crash the stdio loop
            return error_response(request_id, INTERNAL_ERROR, f"Internal error: {type(exc).__name__}")

    def initialize(self, request_id, params: dict) -> dict:
        requested = params.get("protocolVersion")
        if requested not in SUPPORTED_PROTOCOL_VERSIONS:
            return error_response(request_id, INVALID_PARAMS, "Unsupported protocol version", {
                "supported": list(SUPPORTED_PROTOCOL_VERSIONS), "requested": requested,
            })
        self.protocol_version = requested
        return result_response(request_id, {
            "protocolVersion": requested,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": framework_version()},
            "instructions": (
                "Tools run the SDLC tracker CLI. Approvals, rejections, risk assignment, typed "
                "confirmations, autonomy changes and GitHub sync are human-only and not available."
            ),
        })

    def call_tool(self, request_id, params: dict) -> dict:
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not isinstance(name, str):
            return error_response(request_id, INVALID_PARAMS, "Tool name is required.")
        tool = self.available_tools().get(name)
        if tool is None:
            return error_response(request_id, INVALID_PARAMS, f"Unknown tool: {name}")
        try:
            validate_schema(arguments if arguments is not None else {}, tool.schema)
            argv = [*tool.command, *tool.build(arguments or {}, self.root)]
        except ToolInputError as exc:
            return result_response(request_id, tool_result(f"Invalid arguments: {exc}", True))
        result = self.runner(self.root, argv)
        return result_response(request_id, tool_result(tool_text(result), result.exit_code != 0))


def tool_result(text: str, is_error: bool) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def result_response(request_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


def error_response(request_id, code: int, message: str, data: object = None) -> dict:
    error: dict = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


def framework_version() -> str:
    try:
        return (TOOLS_DIR.parent / "VERSION").read_text(encoding="utf-8").strip() or "unknown"
    except OSError:
        return "unknown"


def serve(server: Server, stdin, stdout) -> None:
    for line in stdin:
        if not line.strip():
            continue
        try:
            message = json.loads(line)
        except ValueError:
            response = error_response(None, PARSE_ERROR, "Parse error.")
        else:
            response = server.handle(message)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Local stdio MCP server for the SDLC tracker")
    parser.add_argument("--root", help="Repository root (default: discovered from the working directory)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else find_project_root(Path.cwd().resolve())
    if not (root / ".sdlc" / "project.json").is_file():
        raise SystemExit(f"sdlc_mcp: no SDLC project at {root}")
    stdin = open(sys.stdin.fileno(), encoding="utf-8", closefd=False)
    stdout = open(sys.stdout.fileno(), "w", encoding="utf-8", newline="\n", closefd=False)
    serve(Server(root), stdin, stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
