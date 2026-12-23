#!/usr/bin/env python3
"""sdlc - persistent lifecycle state for the Agentic SDLC framework.

Tracks phase, human approval gates, requirements, tasks, deployments and an
audit history under `.sdlc/`. Standard library only.

    python sdlc/tools/sdlc.py --help
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import difflib
import hashlib
import importlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterator
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import ModuleType
from urllib.parse import parse_qsl, urlsplit

STATE_DIR = ".sdlc"
DEFAULT_DOCS_ROOT = "docs"
DEFAULT_REQUIREMENTS_ROOT = "requirements"
BASELINE_DIR = "docs/requirements/baselines"
APPROVED_EDITION_DIR = "docs/requirements/approved"
REQUIREMENTS_HISTORY_REPORT = "docs/requirements/requirements-history.md"
REQUIREMENTS_ARTIFACT = f"{STATE_DIR}/requirements.json"
SRS_ARTIFACT = "docs/requirements/srs.md"
CR_FILENAME = "change_requests.json"
CR_ARTIFACT = f"{STATE_DIR}/{CR_FILENAME}"
BATCHES_FILENAME = "batches.json"
BATCHES_VERSION = 1
PENDING_SYNC_FILENAME = "pending_sync.json"
PENDING_SYNC_VERSION = 1
DISCUSSION_FILENAME = "requirement_discussions.json"
DISCUSSION_ARTIFACT = f"{STATE_DIR}/{DISCUSSION_FILENAME}"
CLARIFICATION_FILENAME = "clarifications.json"
CLARIFICATION_ARTIFACT = f"{STATE_DIR}/{CLARIFICATION_FILENAME}"
CR_DOCS_DIR = "docs/requirements/changes"
VERIFICATION_FILENAME = "verification-commands.json"
QA_FILENAME = "qa.json"
QA_LOCK_FILENAME = "qa.lock.tmp"
QA_VERSION = 1
QA_DEFECT_SEVERITIES = ("critical", "high", "medium", "low")
QA_DEFECT_PRIORITIES = ("urgent", "high", "normal", "low")
QA_ROOT_CAUSES = ("requirements", "design", "code", "environment", "data", "test-gap")
QA_DEFECT_TRANSITIONS = {
    "new": "triaged",
    "triaged": "in-progress",
    "in-progress": "fixed",
    "fixed": "retest",
    "reopened": "in-progress",
    "verified": "closed",
}
QA_DEFECT_STATUSES = ("new", "triaged", "in-progress", "fixed", "retest", "verified", "reopened", "closed")
QA_RETEST_STATUSES = {"passed": "verified", "failed": "reopened"}
QA_PROJECT_FIELD_OPTIONS = {
    "Defect Severity": QA_DEFECT_SEVERITIES,
    "Defect Priority": QA_DEFECT_PRIORITIES,
    "Defect Status": QA_DEFECT_STATUSES,
}
QA_ISSUE_BLOCK = re.compile(
    r"(?m)^<!-- sdlc:qa-defect -->\n### QA defect `DEF-\d{3,}`\n"
    r"(?:- \*\*Defect (?:Severity|Priority|Status):\*\* [a-z-]+\n){3}"
    r"<!-- /sdlc:qa-defect -->$"
)
QA_CRITERION_ID = re.compile(r"(REQ-\d+)\.AC-(\d{2,})")
QA_CASE_LEVELS = ("unit", "integration", "system", "end-to-end", "acceptance")
QA_CASE_TYPES = ("functional", "non-functional")
QA_CASE_PRIORITIES = ("high", "normal", "low")
QA_DATA_KINDS = ("synthetic", "masked", "input-needed")
QA_PLAN_FIELDS = ("method", "target", "tool", "environment", "build", "configuration", "data")
QA_SCOPE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}")
QA_MANUAL_RESULTS = ("passed", "failed", "skipped", "blocked", "quarantined", "unrun", "unsupported")
QA_COMMAND_RESULTS = ("passed", "failed", "timed-out", "launch-failed", "stale-input", "quarantined")
QA_REGRESSION_TIERS = ("smoke", "sanity", "full")
QA_RELEASE_PHASES = ("pre-release", "post-release")
QA_READINESS_CHECKS = (
    "must-criteria", "regression", "open-severe-defects", "unverified-fixes",
    "quarantine-review", "deferred-defects",
)
QA_READINESS_BOUNDARIES = ("g4", "deployment")
QA_SESSION_PREFIX = {"uat": "UAT", "explore": "EXP"}
QA_SESSION_RESULTS = {
    "uat": ("accepted", "changes-needed", "blocked", "skipped"),
    "explore": ("completed", "blocked", "skipped"),
}
QA_OBSERVABLE_OUTCOME = re.compile(
    r"\b(?:accepts?|allows?|blocks?|closes?|creates?|denies?|displays?|exports?|fails?|"
    r"lists?|logs?|opens?|preserves?|records?|refuses?|rejects?|reports?|requires?|"
    r"returns?|saves?|shows?|succeeds?|updates?|warns?|writes?)\b",
    re.IGNORECASE,
)
QA_SCENARIO_HINTS = {
    "positive": re.compile(r"\b(?:valid|accepts?|allows?|success(?:ful)?|succeeds?)\b", re.IGNORECASE),
    "negative": re.compile(
        r"\b(?:invalid|missing|denies?|error|fails?|refuses?|rejects?|unauthorized)\b", re.IGNORECASE
    ),
    "boundary": re.compile(
        r"\b(?:at least|at most|below|boundary|exactly|exceeds?|limits?|maximum|minimum|threshold|zero)\b"
        r"|[<>]=?\s*\d",
        re.IGNORECASE,
    ),
}
AUTONOMY_FILENAME = "autonomy.json"
AUTONOMY_ELIGIBILITY_FILENAME = "autonomy-eligibility.json"
AUTONOMY_ELIGIBILITY_POLICY_VERSION = 1
AUTONOMY_PROFILES = ("assisted", "balanced", "autonomous")
AUTONOMY_POLICY_VERSION = 1
VERIFICATION_GRANT_POLICY_VERSION = 2
AUTONOMY_ELIGIBLE_TASK_TYPES = {"doc", "test", "chore"}
AUTONOMY_PROHIBITED_PATH_PARTS = (
    "security", "auth", "authentication", "dependency", "dependencies", "schema", "schemas",
    "interface", "interfaces", "api", "apis", "ui", "frontend", "infra", "infrastructure",
    "network", "credential", "credentials", "secret", "secrets", "production", "prod",
    "deploy", "deployment", "deployments",
)
EXTERNAL_EVIDENCE_FILENAME = "external-evidence.json"
RECONCILE_STATE_FILES = {
    f"{STATE_DIR}/project.json": "project",
    f"{STATE_DIR}/requirements.json": "records",
    f"{STATE_DIR}/tasks.json": "records",
    f"{STATE_DIR}/milestones.json": "records",
    f"{STATE_DIR}/{CR_FILENAME}": "records",
    f"{STATE_DIR}/{BATCHES_FILENAME}": "batches",
    f"{STATE_DIR}/{PENDING_SYNC_FILENAME}": "sync",
    f"{STATE_DIR}/{DISCUSSION_FILENAME}": "discussions",
    CLARIFICATION_ARTIFACT: "records",
    f"{STATE_DIR}/{VERIFICATION_FILENAME}": "verification",
    f"{STATE_DIR}/{EXTERNAL_EVIDENCE_FILENAME}": "evidence",
    f"{STATE_DIR}/security-decisions.json": "security",
}
RECONCILE_HISTORY_PATH = f"{STATE_DIR}/history.jsonl"
VERIFICATION_PLATFORMS = ("windows", "linux", "darwin")
VERIFICATION_EFFECTS = ("repository-write", "external-write", "network", "credentials", "unknown")
VERIFICATION_INPUT_MAX_FILES = 100_000
VERIFICATION_INPUT_MAX_BYTES = 2 * 1024 * 1024 * 1024
IMPACT_SOURCE_SUFFIXES = frozenset((".py", ".js", ".ts", ".cs", ".java"))
IMPACT_IGNORED_DIRS = frozenset((
    ".git", ".hg", ".svn", ".venv", "venv", "node_modules", "vendor", "dist", "build",
    "out", "target", "bin", "obj", "__pycache__", ".tox", ".next", ".nuxt", "generated",
))

PHASES = [
    "intake",
    "requirements",
    "design",
    "planning",
    "implementation",
    "testing",
    "review",
    "release",
    "operations",
]

# gate id -> (title, workflow prompt that produces its evidence)
GATES = {
    "G1": ("Requirements baseline", "/sdlc-intake"),
    "G2": ("Architecture & design", "/sdlc-design"),
    "G3": ("Delivery plan", "/sdlc-plan"),
    "G4": ("Release readiness (tests + review)", "/sdlc-test then /sdlc-review"),
}
GATE_ORDER = tuple(GATES)
GATES["UX"] = ("UX design and prototype", "/sdlc-ux")

# Entering a phase requires this gate to be approved.
PHASE_GATE = {
    "design": "G1",
    "planning": "G2",
    "implementation": "G3",
    "testing": "G3",
    "review": "G3",
    "release": "G4",
    "operations": "G4",
}

DOC_DIRS = [
    "requirements",
    "docs/requirements",
    "docs/design",
    "docs/adr",
    "docs/plan",
    "docs/test",
    "docs/review",
    "docs/release",
    "docs/business",
    "docs/pm",
]

SAMPLE_PHASES = {
    "intake": ("intake", 0),
    "design": ("design", 1),
    "plan": ("planning", 2),
    "implement": ("implementation", 3),
    "test": ("testing", 4),
    "review": ("review", 5),
}

SAMPLE_DOCUMENTS = (
    ("requirements.md", "requirements/sample-requirements.md", 0),
    ("srs.md", SRS_ARTIFACT, 1),
    ("architecture.md", "docs/design/architecture.md", 1),
    ("delivery-plan.md", "docs/plan/delivery-plan.md", 2),
    ("test-plan.md", "docs/test/test-plan.md", 4),
    ("review-report.md", "docs/review/review-report.md", 5),
)

REQ_PRIORITIES = ["must", "should", "could", "wont"]
REQ_TYPES = ["functional", "non-functional", "constraint"]
REQ_VERIFICATION_METHODS = ("test", "inspection", "analysis", "demonstration")
REQ_MATURITIES = ("proposed", "in-discussion", "agreed")
REQ_ENDORSEMENT_DECISIONS = ("endorsed", "changes-requested")
VAGUE_REQ_TERMS = re.compile(r"\b(?:fast|user-friendly|etc|tbd|as appropriate|and/or)\b", re.IGNORECASE)
REQ_STATUSES = ["draft", "baselined", "change-pending", "removed"]
TASK_TYPES = ["feature", "change", "bug", "test", "doc", "chore", "deploy"]
TASK_STATUSES = ["todo", "in-progress", "review", "done", "blocked", "cancelled"]
TASK_IMPACT_DECISIONS = ("affected", "unrelated")
BATCH_STATUSES = ("planned", "authorized", "running", "completed", "stopped")
TASK_SCOPE_FIELDS = (
    "id", "title", "type", "requirements", "change_requests", "depends_on", "milestone", "ui",
)
CODE_TASK_TYPES = {"feature", "change", "bug"}
DEPLOY_RESULTS = ["succeeded", "failed", "rolled-back"]
GITHUB_PROJECT_REF = re.compile(r"[A-Za-z0-9-]+/[1-9]\d*")
PROJECT_FIELD_OPTIONS = {
    "Status": ("Todo", "In progress", "In review", "Blocked", "Done", "Cancelled"),
    "Type": ("epic", "feature", "task", "bug", "test", "doc", "chore", "deploy"),
    "Priority": ("must", "should", "could", "wont"),
}
PROJECT_FIELDS = {
    "Status": "SINGLE_SELECT",
    "Type": "SINGLE_SELECT",
    "Priority": "SINGLE_SELECT",
    "Milestone": "TEXT",
    "Estimate": "TEXT",
    "Requirement": "TEXT",
}


class SdlcError(Exception):
    pass


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


def find_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / STATE_DIR / "project.json").is_file():
            return candidate
    raise SdlcError(
        'No SDLC project found. Run: python sdlc/tools/sdlc.py init --name "<project name>"'
    )


def next_id(items: list[dict], prefix: str) -> str:
    numbers = [
        int(m.group(1))
        for item in items
        if (m := re.fullmatch(rf"{prefix}-(\d+)", item.get("id", "")))
    ]
    return f"{prefix}-{max(numbers, default=0) + 1:03d}"


def confirm_human(expected: str) -> None:
    """Approvals are human decisions: require an interactive terminal and typed confirmation."""
    if not sys.stdin.isatty():
        raise SdlcError(
            "Approvals and rejections must be confirmed by a human in an interactive terminal. "
            "AI assistants: ask the user to run this command themselves."
        )
    answer = input(f"Type '{expected}' to confirm: ").strip()
    if answer != expected:
        raise SdlcError("Confirmation text did not match; nothing was changed.")


def validate_repo_relative_path(root: Path, value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise SdlcError(f"Configured {label} must be a non-empty repository-relative path.")
    path = Path(value)
    if path.is_absolute() or path.drive or not path.parts or any(part == ".." for part in path.parts):
        raise SdlcError(f"Configured {label} must be relative and must not contain parent traversal.")
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root.resolve()):
        raise SdlcError(f"Configured {label} must resolve inside the project.")
    return path.as_posix()


class Store:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.dir = self.root / STATE_DIR

    def _load(self, name: str):
        return json.loads((self.dir / name).read_text(encoding="utf-8"))

    def _save(self, name: str, data) -> None:
        path = self.dir / name
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(path)

    def load_all(self):
        self.project = self._load("project.json")
        if self.project.get("mode") not in (None, "greenfield", "brownfield"):
            raise SdlcError(f"Unknown project mode {self.project.get('mode')!r}.")
        self.configured_root("docs")
        self.configured_root("requirements")
        self.requirements = self._load("requirements.json")
        self.tasks = self._load("tasks.json")
        try:
            self.change_requests = self._load(CR_FILENAME)
        except FileNotFoundError:
            self.change_requests = []
        try:
            self.discussions = self._load(DISCUSSION_FILENAME)
        except FileNotFoundError:
            self.discussions = {"questions": [], "decisions": []}
        try:
            self.clarifications = self._load(CLARIFICATION_FILENAME)
        except FileNotFoundError:
            self.clarifications = []
        except (OSError, ValueError) as exc:
            raise SdlcError(f"Cannot read {CLARIFICATION_FILENAME}: {exc}") from exc
        if not isinstance(self.clarifications, list):
            raise SdlcError(f"{CLARIFICATION_FILENAME} must contain a list of addenda.")
        milestones_path = self.dir / "milestones.json"
        self.milestones = (
            json.loads(milestones_path.read_text(encoding="utf-8"))
            if milestones_path.exists()
            else []
        )
        return self

    def configured_root(self, name: str) -> Path:
        defaults = {
            "docs": DEFAULT_DOCS_ROOT,
            "requirements": DEFAULT_REQUIREMENTS_ROOT,
        }
        if name not in defaults:
            raise SdlcError(f"Unknown configured project path {name!r}.")
        paths = self.project.get("paths", {})
        if not isinstance(paths, dict):
            raise SdlcError("Project paths must be an object.")
        raw = paths.get(name, defaults[name])
        relative = validate_repo_relative_path(self.root, raw, f"{name} path")
        return Path(relative)

    def map_project_path(self, path: Path) -> Path:
        if path.is_absolute():
            return path
        docs_root = self.configured_root("docs")
        requirements_root = self.configured_root("requirements")
        if path_is_within(path, docs_root) or path_is_within(path, requirements_root):
            return path
        if path.parts and path.parts[0] == DEFAULT_DOCS_ROOT:
            return docs_root.joinpath(*path.parts[1:])
        if path.parts and path.parts[0] == DEFAULT_REQUIREMENTS_ROOT:
            return requirements_root.joinpath(*path.parts[1:])
        return path

    def project_path(self, relative: str | Path) -> Path:
        path = self.map_project_path(Path(relative))
        target = path if path.is_absolute() else self.root / path
        if not target.resolve().is_relative_to(self.root.resolve()):
            raise SdlcError(f"Path must resolve inside the project: {relative}")
        return target

    def docs_relative(self, *parts: str) -> str:
        return (self.configured_root("docs").joinpath(*parts)).as_posix()

    def requirements_relative(self, *parts: str) -> str:
        return (self.configured_root("requirements").joinpath(*parts)).as_posix()

    def save_all(self) -> None:
        self._save("project.json", self.project)
        self._save("requirements.json", self.requirements)
        self._save("tasks.json", self.tasks)
        self._save("milestones.json", self.milestones)

    def save_discussions(self) -> None:
        self._save(DISCUSSION_FILENAME, self.discussions)

    def save_clarifications(self) -> None:
        self._save(CLARIFICATION_FILENAME, self.clarifications)

    def log(self, event: str, **details) -> None:
        with (self.dir / "history.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"at": now(), "event": event, **details}) + "\n")

    def history(self) -> list[dict]:
        path = self.dir / "history.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    def rel(self, path_str: str) -> str:
        path = Path(path_str)
        if not path.is_absolute():
            path = self.root / self.map_project_path(path)
        if not path.exists():
            raise SdlcError(f"File not found: {path_str}")
        try:
            return path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            raise SdlcError(f"File must be inside the project: {path_str}")

    def gate(self, gate_id: str) -> dict:
        gate_id = gate_id.upper()
        if gate_id not in GATES:
            raise SdlcError(f"Unknown gate {gate_id}. Valid: {', '.join(GATES)}")
        if gate_id == "UX" and "ux" not in self.project:
            raise SdlcError("The UX gate is off. The owner can enable it with `ux enable`.")
        return self.project["gates"][gate_id]

    def approved(self, gate_id: str) -> bool:
        gate = self.project["gates"].get(gate_id, {})
        return gate.get("status") == "approved" and (
            gate_id != "UX" or gate.get("requirements_baseline") == self.project["gates"]["G1"].get("baseline")
        )

    def find(self, items: list[dict], item_id: str, kind: str) -> dict:
        for item in items:
            if item["id"].upper() == item_id.upper():
                return item
        raise SdlcError(f"Unknown {kind} {item_id}")


def open_store(args) -> Store:
    root = Path(args.root).resolve() if args.root else find_root(Path.cwd().resolve())
    return Store(root).load_all()


def parse_github_project_ref(value: str) -> str:
    if not isinstance(value, str) or not GITHUB_PROJECT_REF.fullmatch(value):
        raise SdlcError(
            "GitHub Project must use OWNER/NUMBER format, for example octocat/42."
        )
    return value


def cmd_project_set(args) -> int:
    s = open_store(args)
    target = parse_github_project_ref(args.target)
    if s.project.get("github_project") == target:
        print(f"GitHub Project default is already {target}.")
        return 0
    s.project["github_project"] = target
    s._save("project.json", s.project)
    s.log("github-project-set", target=target)
    print(f"GitHub Project default set to {target}.")
    return 0


def cmd_project_show(args) -> int:
    s = open_store(args)
    target = s.project.get("github_project")
    print(f"GitHub Project default: {target}" if target else "GitHub Project is not configured.")
    return 0


def cmd_project_clear(args) -> int:
    s = open_store(args)
    target = s.project.get("github_project")
    if target is None:
        print("GitHub Project default is not configured.")
        return 0
    s.project["github_project"] = None
    s._save("project.json", s.project)
    s.log("github-project-clear", target=target)
    print(f"Cleared GitHub Project default {target}.")
    return 0


def require_github_project_scope(target: str) -> None:
    output = run_gh([
        "auth", "status", "--json", "hosts", "--no-refresh",
        "--jq", '.hosts[][] | select(.active and .host == "github.com") | .scopes',
    ])
    try:
        scopes = json.loads(output) if output.strip() else []
    except json.JSONDecodeError as exc:
        scopes = output
    if scopes is None:
        scopes = []
    if isinstance(scopes, str):
        scopes = [scope.strip() for scope in scopes.split(",") if scope.strip()]
    if not isinstance(scopes, list) or any(not isinstance(scope, str) for scope in scopes):
        raise SdlcError("GitHub CLI returned invalid authentication status data.")
    if "project" not in scopes:
        raise SdlcError(
            f"GitHub Project {target} requires the 'project' authorization scope. "
            "Run: gh auth refresh -s project"
        )


def github_authorization_fingerprint() -> str:
    output = run_gh([
        "auth", "status", "--json", "hosts", "--no-refresh", "--jq",
        '[.hosts[][] | select(.active and .host == "github.com") | {login, scopes}]',
    ])
    try:
        accounts = json.loads(output)
    except json.JSONDecodeError as exc:
        raise SdlcError("GitHub CLI returned invalid authorization context data.") from exc
    if (
        not isinstance(accounts, list)
        or len(accounts) != 1
        or not isinstance(accounts[0], dict)
        or not isinstance(accounts[0].get("login"), str)
        or not accounts[0]["login"].strip()
        or not isinstance(accounts[0].get("scopes"), list)
        or any(not isinstance(scope, str) for scope in accounts[0]["scopes"])
    ):
        raise SdlcError("GitHub CLI must have exactly one active github.com account.")
    scopes = sorted(set(accounts[0]["scopes"]))
    if "project" not in scopes:
        raise SdlcError("GitHub Project sync requires the 'project' authorization scope.")
    context = {
        "host": "github.com",
        "login": accounts[0]["login"].casefold(),
        "scopes": scopes,
    }
    return hashlib.sha256(
        json.dumps(context, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def github_graphql(query: str, variables: dict) -> dict:
    response_text = run_gh(
        ["api", "graphql", "--method", "POST", "--input", "-"],
        stdin=json.dumps({"query": query, "variables": variables}),
    )
    try:
        response = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise SdlcError("GitHub GraphQL returned invalid JSON.") from exc
    errors = response.get("errors", [])
    if errors:
        messages = [error.get("message", "Unknown GraphQL error") for error in errors]
        raise SdlcError("GitHub GraphQL request failed: " + "; ".join(messages))
    data = response.get("data")
    if not isinstance(data, dict):
        raise SdlcError("GitHub GraphQL returned no data.")
    return data


PROJECT_QUERY = """
query($owner: String!, $number: Int!) {
  repositoryOwner(login: $owner) {
    ... on User {
      projectV2(number: $number) { ...ProjectSyncFields }
    }
    ... on Organization {
      projectV2(number: $number) { ...ProjectSyncFields }
    }
  }
}
fragment ProjectSyncFields on ProjectV2 {
  id
  fields(first: 100) {
    nodes {
      __typename
      ... on ProjectV2Field { id name dataType }
      ... on ProjectV2SingleSelectField {
        id name options { id name color description }
      }
      ... on ProjectV2IterationField { id name }
      ... on ProjectV2MultiSelectField { id name }
    }
  }
}
"""

PROJECT_ITEMS_QUERY = """
query($projectId: ID!, $cursor: String) {
  node(id: $projectId) {
    ... on ProjectV2 {
      items(first: 100, after: $cursor, archivedStates: [ARCHIVED, NOT_ARCHIVED]) {
        nodes {
          id
          isArchived
          content {
            ... on Issue { id url }
            ... on PullRequest { id url }
          }
          fieldValues(first: 100) {
            nodes {
              ... on ProjectV2ItemFieldTextValue {
                text
                field { ... on ProjectV2Field { id name } }
              }
              ... on ProjectV2ItemFieldSingleSelectValue {
                name
                optionId
                field { ... on ProjectV2SingleSelectField { id name } }
              }
            }
          }
        }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}
"""


def load_github_project(target: str) -> dict:
    owner, number_text = target.rsplit("/", 1)
    data = github_graphql(PROJECT_QUERY, {"owner": owner, "number": int(number_text)})
    project = (data.get("repositoryOwner") or {}).get("projectV2")
    if not project or not project.get("id"):
        raise SdlcError(f"GitHub Project {target} was not found or is not accessible.")
    return project


def load_github_project_items(project_id: str) -> list[dict]:
    items = []
    cursor = None
    while True:
        data = github_graphql(
            PROJECT_ITEMS_QUERY, {"projectId": project_id, "cursor": cursor}
        )
        project = data.get("node")
        connection = (project or {}).get("items")
        if not isinstance(connection, dict):
            raise SdlcError("GitHub Project returned no item connection.")
        items.extend(connection.get("nodes") or [])
        page_info = connection.get("pageInfo") or {}
        if not page_info.get("hasNextPage"):
            return items
        cursor = page_info.get("endCursor")
        if not cursor:
            raise SdlcError("GitHub Project pagination did not return an end cursor.")


def project_field_type(field: dict) -> str | None:
    typename = field.get("__typename")
    if typename == "ProjectV2SingleSelectField":
        return "SINGLE_SELECT"
    if typename == "ProjectV2IterationField":
        return "ITERATION"
    if typename == "ProjectV2MultiSelectField":
        return "MULTI_SELECT"
    if typename == "ProjectV2Field":
        return field.get("dataType")
    return None


def analyze_project_fields(
    fields: list[dict],
    field_names: dict[str, str],
    field_types: dict[str, str],
    field_options: dict[str, tuple[str, ...]],
) -> list[dict]:
    operations = []
    names = {}
    for field in fields:
        name = field.get("name")
        if isinstance(name, str):
            names.setdefault(name.casefold(), []).append(field)

    for key, kind in field_types.items():
        name = field_names[key]
        matches = names.get(name.casefold(), [])
        if len(matches) > 1:
            raise SdlcError(f"GitHub Project has ambiguous fields named {name!r}.")
        if not matches:
            operation = {"action": "create", "name": name, "type": kind}
            if kind == "SINGLE_SELECT":
                operation["options"] = [
                    {
                        "name": option,
                        "color": "GRAY",
                        "description": f"SDLC-managed option: {option}",
                    }
                    for option in field_options[key]
                ]
            operations.append(operation)
            continue

        field = matches[0]
        if field.get("name") != name:
            raise SdlcError(
                f"GitHub Project field {field['name']!r} conflicts with required name {name!r}."
            )
        if not field.get("id"):
            raise SdlcError(f"GitHub Project field {name!r} did not return an ID.")
        actual_type = project_field_type(field)
        if actual_type != kind:
            raise SdlcError(
                f"GitHub Project field {name!r} has type {actual_type!r}; expected {kind}."
            )
        if kind != "SINGLE_SELECT":
            continue

        options = field.get("options") or []
        option_names = {}
        for option in options:
            option_name = option.get("name")
            if isinstance(option_name, str):
                option_names.setdefault(option_name.casefold(), []).append(option)
        if any(len(option_names.get(option.casefold(), [])) > 1 for option in field_options[key]):
            raise SdlcError(f"GitHub Project field {name!r} has ambiguous option names.")
        missing = [
            option for option in field_options[key]
            if not option_names.get(option.casefold())
        ]
        if missing:
            merged = []
            for option in options:
                if not option.get("id") or not option.get("name") or not option.get("color"):
                    raise SdlcError(
                        f"Cannot safely extend {name!r}: an existing option is missing its ID, name or color."
                    )
                preserved = {
                    "id": option["id"],
                    "name": option["name"],
                    "color": option["color"],
                }
                if option.get("description") is not None:
                    preserved["description"] = option["description"]
                merged.append(preserved)
            merged.extend(
                {
                    "name": option,
                    "color": "GRAY",
                    "description": f"SDLC-managed option: {option}",
                }
                for option in missing
            )
            operations.append({
                "action": "extend",
                "name": name,
                "field_id": field["id"],
                "options": merged,
                "added_options": missing,
            })
    return operations


def apply_project_field_operations(project_id: str, operations: list[dict]) -> None:
    create_query = """
    mutation($projectId: ID!, $name: String!, $dataType: ProjectV2CustomFieldType!,
             $options: [ProjectV2SingleSelectFieldOptionInput!]) {
      createProjectV2Field(input: {
        projectId: $projectId, name: $name, dataType: $dataType,
        singleSelectOptions: $options
      }) {
        projectV2Field {
          ... on ProjectV2Field { id name dataType }
          ... on ProjectV2SingleSelectField { id name options { id name color description } }
        }
      }
    }
    """
    update_query = """
    mutation($fieldId: ID!, $options: [ProjectV2SingleSelectFieldOptionInput!]) {
      updateProjectV2Field(input: {
        fieldId: $fieldId, singleSelectOptions: $options
      }) {
        projectV2Field {
          ... on ProjectV2SingleSelectField { id name options { id name color description } }
        }
      }
    }
    """
    for operation in operations:
        if operation["action"] == "create":
            github_graphql(create_query, {
                "projectId": project_id,
                "name": operation["name"],
                "dataType": operation["type"],
                "options": operation.get("options"),
            })
        else:
            github_graphql(update_query, {
                "fieldId": operation["field_id"],
                "options": operation["options"],
            })


def project_item_field_values(item: dict) -> dict[str, dict]:
    values = {}
    connection = item.get("fieldValues") or {}
    for value in connection.get("nodes") or []:
        field = value.get("field") or {}
        name = field.get("name")
        if name:
            values[name] = value
    return values


def project_option_id(field: dict, desired: str) -> str:
    matches = [
        option for option in field.get("options", [])
        if option.get("name", "").casefold() == desired.casefold()
    ]
    if len(matches) != 1 or not matches[0].get("id"):
        raise SdlcError(
            f"GitHub Project field {field.get('name')!r} has no unique option for {desired!r}."
        )
    return matches[0]["id"]


def sync_github_project(
    target: str,
    records: list[dict],
    dry: bool,
    counts: dict[str, int],
    act,
    mark_applied,
) -> None:
    project = load_github_project(target)
    fields = project.get("fields", {}).get("nodes") or []
    field_types = dict(PROJECT_FIELDS)
    field_options = dict(PROJECT_FIELD_OPTIONS)
    if any(record.get("qa_defect") for record in records):
        field_types.update(dict.fromkeys(QA_PROJECT_FIELD_OPTIONS, "SINGLE_SELECT"))
        field_options.update(QA_PROJECT_FIELD_OPTIONS)
    field_names = {name: name for name in field_types}
    field_names["Type"] = "Tracker Type"
    for name, existing_type in (("Milestone", "MILESTONE"), ("Estimate", "NUMBER")):
        if any(
            field.get("name") == name and project_field_type(field) == existing_type
            for field in fields
        ):
            field_names[name] = f"Tracker {name}"
    field_operations = analyze_project_fields(fields, field_names, field_types, field_options)
    items = load_github_project_items(project["id"])
    issue_ids = {
        record["issue"].get("id")
        for record in records
        if record.get("issue") and record["issue"].get("id")
    }
    items_by_issue = {}
    for item in items:
        content = item.get("content") or {}
        issue_id = content.get("id")
        if issue_id not in issue_ids:
            continue
        if issue_id in items_by_issue:
            raise SdlcError(
                f"GitHub Project {target} contains duplicate items for issue {content.get('url', issue_id)}."
            )
        items_by_issue[issue_id] = item

    if not dry:
        for record in records:
            issue = record.get("issue")
            if not issue or not issue.get("id"):
                raise SdlcError(
                    f"Cannot sync {record['id']} to GitHub Project: its issue ID is unavailable."
                )

    field_operation_actions = []
    for operation in field_operations:
        if operation["action"] == "create":
            detail = ""
            if operation.get("options"):
                detail = "; options: " + ", ".join(
                    option["name"] for option in operation["options"]
                )
            field_operation_actions.append(act(
                f"create Project field {operation['name']} ({operation['type']}{detail})",
                postcondition={
                    "kind": "project-field-schema",
                    "project": target,
                    "name": operation["name"],
                    "type": operation["type"],
                    "options": [item["name"] for item in operation.get("options", [])],
                },
            ))
            counts["project_fields_created"] += 1
        else:
            field_operation_actions.append(act(
                f"add options to Project field {operation['name']}: "
                + ", ".join(operation["added_options"]),
                postcondition={
                    "kind": "project-field-options",
                    "project": target,
                    "name": operation["name"],
                    "options": sorted(
                        option["name"] for option in operation["options"]
                    ),
                },
            ))
            counts["project_options_added"] += len(operation["added_options"])

    if not dry and field_operations:
        apply_project_field_operations(project["id"], field_operations)
        mark_applied(field_operation_actions)
        project = load_github_project(target)
        fields = project.get("fields", {}).get("nodes") or []
        remaining = analyze_project_fields(fields, field_names, field_types, field_options)
        if remaining:
            raise SdlcError("GitHub Project fields remain incomplete after reconciliation.")

    fields_by_name = {field["name"]: field for field in fields}
    for record in records:
        issue = record.get("issue")
        issue_id = issue.get("id") if issue else None
        project_item = items_by_issue.get(issue_id) if issue_id else None
        issue_ref = (
            f"#{issue['number']} ({record['id']})"
            if issue else f"planned issue {record['id']}"
        )
        if project_item is None:
            if dry:
                act(f"add {issue_ref} to GitHub Project {target}")
                counts["project_items_added"] += 1
            else:
                if not issue_id:
                    raise SdlcError(
                        f"Cannot add {record['id']} to GitHub Project: its issue ID is unavailable."
                    )
                action_index = act(
                    f"add {issue_ref} to GitHub Project {target}",
                    postcondition={
                        "kind": "project-item",
                        "project": target,
                        "issue_number": issue["number"],
                    },
                )
                add_query = """
                mutation($projectId: ID!, $contentId: ID!) {
                  addProjectV2ItemById(input: {
                    projectId: $projectId, contentId: $contentId
                  }) {
                    item { id }
                  }
                }
                """
                result = github_graphql(add_query, {
                    "projectId": project["id"],
                    "contentId": issue_id,
                })
                project_item_id = (
                    (result.get("addProjectV2ItemById") or {}).get("item") or {}
                ).get("id")
                if not project_item_id:
                    raise SdlcError(
                        f"GitHub did not return a Project item ID for {record['id']}."
                    )
                mark_applied([action_index])
                counts["project_items_added"] += 1
                project_item = {"id": project_item_id, "fieldValues": {"nodes": []}}

        current_values = project_item_field_values(project_item) if project_item else {}
        for key, kind in field_types.items():
            if key in QA_PROJECT_FIELD_OPTIONS and key not in record["project_values"]:
                continue
            field_name = field_names[key]
            desired = record["project_values"].get(key)
            current = current_values.get(field_name)
            field = fields_by_name.get(field_name)

            if desired is None:
                if current is None:
                    continue
                action_index = act(
                    f"clear {issue_ref} Project field {field_name}",
                    postcondition={
                        "kind": "project-field",
                        "project": target,
                        "issue_number": issue["number"],
                        "field": field_name,
                        "value_type": kind,
                        "value_sha256": None,
                    },
                )
                counts["project_fields_cleared"] += 1
                if not dry:
                    clear_query = """
                    mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!) {
                      clearProjectV2ItemFieldValue(input: {
                        projectId: $projectId, itemId: $itemId, fieldId: $fieldId
                      }) {
                        projectV2Item { id }
                      }
                    }
                    """
                    github_graphql(clear_query, {
                        "projectId": project["id"],
                        "itemId": project_item["id"],
                        "fieldId": field["id"],
                    })
                    mark_applied([action_index])
                continue

            if field is None:
                should_set = True
                option_id = None
            elif kind == "SINGLE_SELECT":
                if dry:
                    option_matches = [
                        option for option in field.get("options", [])
                        if option.get("name", "").casefold() == desired.casefold()
                    ]
                    option_id = option_matches[0].get("id") if len(option_matches) == 1 else None
                    should_set = (
                        current is None
                        or current.get("name", "").casefold() != desired.casefold()
                    )
                else:
                    option_id = project_option_id(field, desired)
                    should_set = current is None or current.get("optionId") != option_id
            else:
                option_id = None
                should_set = current is None or current.get("text") != desired

            if not should_set:
                continue
            action_index = act(
                f"set {issue_ref} Project field {field_name}={desired}",
                postcondition=({
                    "kind": "project-field",
                    "project": target,
                    "issue_number": issue["number"],
                    "field": field_name,
                    "value_type": kind,
                    "value_sha256": hashlib.sha256(
                        str(desired).encode("utf-8")
                    ).hexdigest(),
                } if issue else None),
            )
            counts["project_fields_set"] += 1
            if dry:
                continue

            if kind == "SINGLE_SELECT":
                update_query = """
                mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $optionId: String!) {
                  updateProjectV2ItemFieldValue(input: {
                    projectId: $projectId, itemId: $itemId, fieldId: $fieldId,
                    value: { singleSelectOptionId: $optionId }
                  }) {
                    projectV2Item { id }
                  }
                }
                """
                variables = {
                    "projectId": project["id"],
                    "itemId": project_item["id"],
                    "fieldId": field["id"],
                    "optionId": option_id,
                }
            else:
                update_query = """
                mutation($projectId: ID!, $itemId: ID!, $fieldId: ID!, $text: String!) {
                  updateProjectV2ItemFieldValue(input: {
                    projectId: $projectId, itemId: $itemId, fieldId: $fieldId,
                    value: { text: $text }
                  }) {
                    projectV2Item { id }
                  }
                }
                """
                variables = {
                    "projectId": project["id"],
                    "itemId": project_item["id"],
                    "fieldId": field["id"],
                    "text": desired,
                }
            github_graphql(update_query, variables)
            mark_applied([action_index])
            current_values[field_name] = (
                {"optionId": option_id}
                if kind == "SINGLE_SELECT"
                else {"text": desired}
            )


# ---------------------------------------------------------------- init/status

def cmd_init(args) -> int:
    root = Path(args.root or ".").resolve()
    store = Store(root)
    if (store.dir / "project.json").exists():
        raise SdlcError(f"Already initialized: {store.dir}")
    paths = {
        "docs": validate_repo_relative_path(root, args.docs_dir, "docs path"),
        "requirements": validate_repo_relative_path(root, args.requirements_dir, "requirements path"),
    }
    store.project = {"paths": paths}
    for d in DOC_DIRS:
        if d == DEFAULT_REQUIREMENTS_ROOT:
            target = root / store.requirements_relative()
        else:
            suffix = Path(d).relative_to(DEFAULT_DOCS_ROOT)
            target = root / store.docs_relative(*suffix.parts)
        target.mkdir(parents=True, exist_ok=True)

    sources = list(args.requirements or [])
    if not sources:
        sources = [
            p.relative_to(root).as_posix()
            for p in sorted((root / store.requirements_relative()).iterdir())
            if p.is_file() and p.name.lower() not in {"readme.md", ".gitkeep"}
        ]
    store.dir.mkdir(parents=True, exist_ok=True)
    sources = [store.rel(s) for s in sources]

    store.project.update({
        "name": args.name,
        "created_at": now(),
        "phase": "intake",
        "github_project": None,
        "requirement_sources": sources,
        "gates": {g: {"status": "not-requested"} for g in GATE_ORDER},
        "deployments": [],
    })
    if args.adopt:
        store.project["mode"] = "brownfield"
    store.requirements = []
    store.tasks = []
    store.milestones = []
    store.save_all()
    store._save(CR_FILENAME, [])
    store.log("init", name=args.name, sources=sources)
    print(f"Initialized SDLC project '{args.name}' in {root}")
    if sources:
        print("Requirement sources: " + ", ".join(sources))
    else:
        print(
            "No requirement document found yet. Put it in "
            f"{paths['requirements']}/ and run /sdlc-intake."
        )
    return 0


def path_is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validate_sample_target(raw_target: Path) -> Path:
    if raw_target.is_symlink():
        raise SdlcError("Sample destination must not be a symbolic link.")
    target = raw_target.resolve()
    framework_root = Path(__file__).resolve().parents[2]
    if path_is_within(target, framework_root):
        raise SdlcError("Sample destination must be outside the framework repository.")
    for ancestor in (target, *target.parents):
        if (ancestor / STATE_DIR / "project.json").is_file():
            raise SdlcError("Sample destination must be outside every existing SDLC project.")
    if target.exists():
        if not target.is_dir():
            raise SdlcError("Sample destination must be a directory.")
        if any(target.iterdir()):
            raise SdlcError("Sample destination must be empty.")
    elif not target.parent.is_dir():
        raise SdlcError(f"Sample destination parent does not exist: {target.parent}")
    return target


def create_sample_project(root: Path, phase: str, phase_rank: int) -> None:
    for directory in DOC_DIRS:
        (root / directory).mkdir(parents=True, exist_ok=True)

    sample_dir = Path(__file__).resolve().parents[1] / "samples"
    sources = []
    for source_name, destination, required_rank in SAMPLE_DOCUMENTS:
        if phase_rank < required_rank:
            continue
        source = sample_dir / source_name
        destination_path = root / destination
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination_path)
        if source_name == "requirements.md":
            sources.append(destination)

    store = Store(root)
    store.project = {
        "name": "SDLC Sample Project",
        "created_at": now(),
        "phase": phase,
        "synthetic_fixture": True,
        "github_project": None,
        "requirement_sources": sources,
        "gates": {gate: {"status": "not-requested"} for gate in GATE_ORDER},
        "deployments": [],
    }
    store.requirements = []
    store.tasks = []
    store.milestones = []
    store.dir.mkdir(parents=True, exist_ok=True)
    store.save_all()
    store._save(CR_FILENAME, [])
    store.log("init", name=store.project["name"], sources=sources)
    store.log("sample-create", fixture="sdlc-sample-v1", phase=phase)

    approved_gates = {"design": 1, "planning": 2, "implementation": 3, "testing": 3, "review": 3}
    for gate_id in GATE_ORDER[:approved_gates.get(phase, 0)]:
        decided_at = now()
        gate = store.project["gates"][gate_id]
        gate.update(
            status="approved",
            decided_by="sample-fixture",
            decided_at=decided_at,
            synthetic=True,
            artifacts=[],
            artifact_hashes={},
        )
        store.log("gate-request", gate=gate_id, artifact_hashes={}, synthetic=True,
                  fixture="sdlc-sample-v1")
        store.log("gate-approve", gate=gate_id, by="sample-fixture", at=decided_at,
                  synthetic=True, fixture="sdlc-sample-v1", artifact_hashes={})
    store.save_all()


def cmd_sample_create(args) -> int:
    tracker_phase, phase_rank = SAMPLE_PHASES[args.phase]
    target = validate_sample_target(Path(args.dir).expanduser())
    try:
        with tempfile.TemporaryDirectory(prefix=".sdlc-sample-", dir=target.parent) as temporary:
            staging = Path(temporary) / "project"
            staging.mkdir()
            create_sample_project(staging, tracker_phase, phase_rank)

            removed_empty_destination = False
            if target.exists():
                if not target.is_dir() or any(target.iterdir()):
                    raise SdlcError("Sample destination changed and is no longer an empty directory.")
                try:
                    target.rmdir()
                    removed_empty_destination = True
                except OSError as exc:
                    raise SdlcError(f"Cannot prepare sample destination: {exc}") from exc
            try:
                staging.rename(target)
            except OSError as exc:
                if removed_empty_destination and not target.exists():
                    target.mkdir()
                raise SdlcError(f"Cannot publish sample project to {target}: {exc}") from exc
    except OSError as exc:
        raise SdlcError(f"Cannot create sample project at {target}: {exc}") from exc

    print(f"Created synthetic {args.phase} sample project at {target}")
    print("Gate decisions are fixture data attributed to sample-fixture, not human approvals.")
    return 0


def next_step(store: Store) -> str:
    p = store.project
    g1 = p["gates"]["G1"]
    if p.get("mode") == "brownfield" and g1.get("status") != "pending":
        has_g1_approval = any(
            event["event"] == "gate-approve" and event.get("gate") == "G1"
            for event in store.history()
        )
        if not store.approved("G1") and not has_g1_approval:
            return "Follow sdlc/workflows/adopt.md to prepare the initial G1 adoption baseline."
    for gate_id in ["G1", "G2", "G3"]:
        gate = p["gates"][gate_id]
        title, prompt = GATES[gate_id]
        if gate["status"] == "pending":
            return f"Human approval needed for {gate_id} ({title}): python sdlc/tools/sdlc.py gate approve {gate_id} --by <name>"
        if gate["status"] != "approved":
            return f"Run {prompt} to prepare {gate_id} ({title})."
    open_tasks = [t for t in store.tasks if t["status"] not in ("done", "cancelled")]
    if open_tasks:
        todo = next((t for t in open_tasks if t["status"] == "in-progress"), open_tasks[0])
        return f"Run /sdlc-implement for {todo['id']} ({todo['title']}); {len(open_tasks)} task(s) open."
    g4 = p["gates"]["G4"]
    if g4["status"] == "pending":
        return "Human approval needed for G4: python sdlc/tools/sdlc.py gate approve G4 --by <name>"
    if g4["status"] != "approved":
        return "Run /sdlc-test then /sdlc-review to prepare G4 (release readiness)."
    pending = [d for d in p["deployments"] if d["status"] in ("requested", "approved")]
    if pending:
        return f"Deployment {pending[0]['id']} is {pending[0]['status']}: continue with /sdlc-deploy."
    return "Ready to deploy (/sdlc-deploy), or start a change (/sdlc-change) or fix (/sdlc-fix)."


def gate_has_synthetic_decision(gate_id: str, gate: dict, events: list[dict]) -> bool:
    if gate.get("synthetic") is True:
        return True
    last_request = max(
        (i for i, event in enumerate(events)
         if event["event"] == "gate-request" and event.get("gate") == gate_id),
        default=None,
    )
    return last_request is not None and any(
        event["event"] in ("gate-approve", "gate-reject") and event.get("gate") == gate_id
        and event.get("synthetic") is True
        for event in events[last_request + 1:]
    )


UX_LEVELS = ("lite", "standard")
UX_REFERENCE_TYPES = ("html", "url", "screenshot", "design-export")
UX_REFERENCE_FIDELITIES = ("strict", "adapt", "inspiration")
UX_REQUIRED_ARTIFACTS = {
    "docs/ux/ux-spec.md",
    "docs/ux/design-tokens.json",
    "docs/ux/prototype/index.html",
    "docs/ux/ux-validation.md",
}


def ux_ui_requirement_ids(s: Store) -> set[str]:
    baselined = {requirement["id"] for requirement in s.requirements
                 if requirement["status"] == "baselined"}
    return {
        requirement_id
        for task in s.tasks if task.get("ui") is True
        for requirement_id in task["requirements"]
        if requirement_id in baselined
    }


def print_ux_check(
    root: Path,
    docs_root: Path | None = None,
    ui_requirement_ids: set[str] | None = None,
) -> bool:
    from ux_check import check_ux

    errors, warnings = check_ux(root, docs_root, ui_requirement_ids)
    for message in errors:
        print(f"ERROR   {message}")
    for message in warnings:
        print(f"WARNING {message}")
    print(f"UX check: {len(errors)} error(s), {len(warnings)} warning(s).")
    return not errors


def report_ux_check(s: Store) -> bool:
    return print_ux_check(
        s.root, s.project_path("docs"), ux_ui_requirement_ids(s)
    )


def cmd_ux_check(args) -> int:
    root = Path(args.root).resolve() if args.root else find_root(Path.cwd().resolve())
    project_file = root / STATE_DIR / "project.json"
    if project_file.is_file():
        store = Store(root).load_all()
        return 0 if print_ux_check(
            root, store.project_path("docs"), ux_ui_requirement_ids(store)
        ) else 1
    return 0 if print_ux_check(root, root / "docs") else 1


def load_ux_reference_registry(s: Store) -> tuple[Path, dict]:
    path = s.project_path(s.docs_relative("ux", "references.json"))
    if not path.exists():
        return path, {"version": 1, "entries": []}
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"UX reference registry must contain valid JSON: {exc}") from exc
    from ux_check import reference_registry_errors

    registry_errors = reference_registry_errors(registry)
    if registry_errors:
        raise SdlcError(registry_errors[0])
    return path, registry


def cmd_ux_reference_add(args) -> int:
    s = open_store(args)
    ref_id = args.id.strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", ref_id):
        raise SdlcError(
            "Reference ID must be 1-64 letters, digits, hyphens or underscores "
            "and start with a letter or digit."
        )
    source = args.source.strip()
    if not source:
        raise SdlcError("Provide a non-empty reference source with --source.")
    if args.type == "url":
        try:
            parsed_source = urlsplit(source)
        except ValueError as exc:
            raise SdlcError("URL reference source is malformed.") from exc
        if (
            parsed_source.scheme not in ("http", "https")
            or not parsed_source.hostname
            or parsed_source.username
            or parsed_source.password
            or parsed_source.query
            or parsed_source.fragment
        ):
            raise SdlcError(
                "URL reference sources must be absolute HTTP(S) URLs without credentials, "
                "query strings or fragments."
            )
    requirements = [value.strip() for value in args.req]
    screens = [value.strip() for value in args.screen]
    if any(not value for value in requirements):
        raise SdlcError("Requirement IDs supplied with --req must not be empty.")
    if any(not value for value in screens):
        raise SdlcError("Screen IDs supplied with --screen must not be empty.")

    raw_asset = Path(args.path)
    if raw_asset.is_absolute():
        raise SdlcError("UX reference asset paths must be repository-relative.")
    asset_path = s.project_path(raw_asset)
    if not asset_path.exists():
        raise SdlcError(f"UX reference asset path does not exist: {args.path}")
    reference_dir = s.project_path(s.docs_relative("ux", "references", ref_id))
    if not asset_path.resolve().is_relative_to(reference_dir.resolve()):
        raise SdlcError(
            f"UX reference asset path must be inside docs/ux/references/{ref_id}/."
        )

    registry_path, registry = load_ux_reference_registry(s)
    if any(entry["id"].casefold() == ref_id.casefold() for entry in registry["entries"]):
        raise SdlcError(f"UX reference ID {ref_id} is already registered.")
    entry = {
        "id": ref_id,
        "type": args.type,
        "source": source,
        "license": args.license.strip(),
        "fidelity": args.fidelity,
        "requirements": requirements,
        "screens": screens,
        "captured_at": now(),
        "path": s.rel(str(asset_path)),
    }
    registry["entries"].append(entry)

    temporary_path = None
    try:
        registry_path.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".references-", suffix=".tmp", dir=registry_path.parent
        )
        temporary_path = Path(temporary_name)
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(json.dumps(registry, indent=2, ensure_ascii=False) + "\n")
        os.replace(temporary_path, registry_path)
    except OSError as exc:
        if temporary_path is not None:
            try:
                temporary_path.unlink()
            except FileNotFoundError:
                pass
            except OSError as cleanup_exc:
                raise SdlcError(
                    f"Cannot write UX reference registry {registry_path}: {exc}; "
                    f"cannot remove temporary file {temporary_path}: {cleanup_exc}"
                ) from cleanup_exc
        raise SdlcError(f"Cannot write UX reference registry {registry_path}: {exc}") from exc
    print(f"Added UX reference {ref_id} to {s.rel(str(registry_path))}.")
    return 0


def cmd_ux_reference_list(args) -> int:
    s = open_store(args)
    _, registry = load_ux_reference_registry(s)
    if not registry["entries"]:
        print("No UX references registered.")
        return 0
    for entry in registry["entries"]:
        print(
            f"{entry['id']} [{entry.get('type', 'unknown')}] "
            f"{entry.get('fidelity', 'unknown')}: "
            f"{entry.get('source', '')} -> {entry.get('path', '')}"
        )
    return 0


def ux_unclassified_tasks(s: Store) -> list[str]:
    return [
        task["id"] for task in s.tasks
        if task["type"] in CODE_TASK_TYPES and task["status"] not in ("done", "cancelled")
        and "ui" not in task
    ]


def ux_classification_warning(s: Store) -> str | None:
    if "ux" in s.project and (unclassified := ux_unclassified_tasks(s)):
        return ("Unclassified UI scope: " + ", ".join(unclassified)
                + ". Classify with `task update <id> --ui` or `--no-ui`.")
    return None


def ux_surfaces(value: str) -> list[str]:
    surfaces = [surface.strip() for surface in value.split(",")]
    if not all(surfaces):
        raise SdlcError("Provide one or more non-empty UI surfaces with --surfaces.")
    if len({surface.casefold() for surface in surfaces}) != len(surfaces):
        raise SdlcError("UI surface names must be unique.")
    return surfaces


def cmd_ux_configure(args) -> int:
    s = open_store(args)
    current = s.project.get("ux")
    action = args.action
    by = args.by.strip()
    if not by:
        raise SdlcError("Provide the human decision maker's name with --by.")
    if action == "enable":
        require_requirements_approval(s, "enable the UX gate")
        if current is not None:
            raise SdlcError("The UX gate is already enabled. Use `ux set-level` to change its level.")
        desired = {"surfaces": ux_surfaces(args.surfaces), "level": args.level}
    else:
        if current is None:
            raise SdlcError("The UX gate is not enabled.")
        desired = None
        if action == "set-level":
            if s.project["gates"]["UX"]["status"] in ("approved", "pending"):
                raise SdlcError("Cannot change the UX level during or after UX approval.")
            if current["level"] == args.level:
                raise SdlcError(f"The UX level is already {args.level}.")
            desired = {**current, "level": args.level}

    if desired is not None:
        print(f"UX surfaces: {', '.join(desired['surfaces'])}; level: {desired['level']}")
    confirm_human({"enable": "ENABLE UX", "set-level": "CHANGE UX LEVEL", "disable": "DISABLE UX"}[action])
    if desired is None:
        del s.project["ux"]
        del s.project["gates"]["UX"]
    else:
        s.project["ux"] = desired
        if action == "enable":
            s.project["gates"]["UX"] = {"status": "not-requested"}
    s._save("project.json", s.project)
    s.log(f"ux-{action}", by=by, configuration=desired)
    print(f"UX gate: {'disabled' if desired is None else 'enabled (' + desired['level'] + ')'}")
    if action == "enable" and (warning := ux_classification_warning(s)):
        print(f"WARNING {warning}")
    return 0


def documentation_enabled(s: Store) -> bool:
    return s.project.get("documentation", {}).get("enabled", False) is True


def task_requires_documentation(task: dict) -> bool:
    return task["type"] in CODE_TASK_TYPES and task["status"] != "cancelled"


def has_documentation_outcome(task: dict) -> bool:
    outcome = task.get("documentation_outcome")
    if not isinstance(outcome, dict):
        return False
    if outcome.keys() == {"paths"}:
        paths = outcome["paths"]
        return isinstance(paths, list) and bool(paths) and all(
            isinstance(path, str) and path.strip() for path in paths
        )
    if outcome.keys() == {"reason"}:
        reason = outcome["reason"]
        return isinstance(reason, str) and bool(reason.strip())
    return False


def missing_documentation_outcomes(s: Store) -> list[str]:
    return [
        task["id"] for task in s.tasks
        if task_requires_documentation(task) and not has_documentation_outcome(task)
    ]


def documentation_outcome_message(missing: list[str]) -> str:
    return (
        "Missing documentation outcomes: " + ", ".join(missing)
        + ". Record one with `task update <id> --docs-updated <path>` or `--docs-not-needed <reason>`."
    )


def documentation_update_path(s: Store, value: str) -> str:
    windows_path = PureWindowsPath(value)
    if windows_path.drive or windows_path.root:
        raise SdlcError("A documentation path must be repository-relative.")
    relative = validate_repo_relative_path(s.root, value.replace("\\", "/"), "documentation path")
    target = s.project_path(relative)
    docs_root = s.project_path(s.configured_root("docs"))
    resolved = target.resolve()
    root_document = (
        target.parent == s.root
        and target.name in {"README.md", "CHANGELOG.md"}
        and resolved == target
    )
    if not target.is_file() or not (
        root_document
        or (target.is_relative_to(docs_root) and resolved.is_relative_to(docs_root.resolve()))
    ):
        raise SdlcError(f"Not an existing project documentation file: {relative}.")
    return target.relative_to(s.root).as_posix()


def cmd_docs_status(args) -> int:
    s = open_store(args)
    print(f"Product documentation: {'enabled' if documentation_enabled(s) else 'disabled'}")
    missing = missing_documentation_outcomes(s)
    print("Tasks missing documentation outcomes: " + (", ".join(missing) if missing else "none"))
    return 0


def cmd_docs_configure(args) -> int:
    s = open_store(args)
    enabled = args.action == "enable"
    by = args.by.strip()
    if not by:
        raise SdlcError("Provide the human decision maker's name with --by.")
    if enabled == documentation_enabled(s):
        raise SdlcError(f"Product documentation is already {'enabled' if enabled else 'disabled'}.")
    if enabled:
        missing = missing_documentation_outcomes(s)
        if missing:
            raise SdlcError(documentation_outcome_message(missing))
        details = {}
    else:
        reason = args.reason.strip()
        if not reason:
            raise SdlcError("Provide a non-empty reason for disabling documentation with --reason.")
        details = {"reason": reason}
    confirm_human("ENABLE DOCS" if enabled else "DISABLE DOCS")
    state = {"enabled": enabled, "by": by, "at": now(), **details}
    s.project["documentation"] = state
    s._save("project.json", s.project)
    s.log(f"docs-{args.action}", **state)
    print(f"Product documentation: {'enabled' if enabled else 'disabled'}")
    return 0


def read_qa_state(s: Store) -> dict:
    path = s.project_path(f"{STATE_DIR}/{QA_FILENAME}")
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"version": QA_VERSION, "enabled": False, "skips": []}
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"Cannot read {QA_FILENAME}: {exc}") from exc
    version = state.get("version") if isinstance(state, dict) else None
    if type(version) is not int or version != QA_VERSION:
        raise SdlcError(f"{QA_FILENAME} must contain a supported QA state version (version {QA_VERSION}).")
    if type(state.get("enabled")) is not bool:
        raise SdlcError(f"{QA_FILENAME} must contain a boolean enabled flag.")
    return state


def load_qa(s: Store) -> dict:
    state = read_qa_state(s)
    if not isinstance(state.get("skips"), list):
        raise SdlcError(f"{QA_FILENAME} must contain a skips list.")
    for index, record in enumerate(state["skips"], 1):
        if (
            not isinstance(record, dict)
            or any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("step", "by", "at")
            )
            or record.get("status") != "skipped"
            or ("reason" in record and (
                not isinstance(record["reason"], str) or not record["reason"].strip()
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} skip record {index} is invalid.")
        try:
            timestamp = _dt.datetime.fromisoformat(record["at"])
        except ValueError as exc:
            raise SdlcError(f"{QA_FILENAME} skip record {index} has an invalid timestamp.") from exc
        if timestamp.utcoffset() != _dt.timedelta(0):
            raise SdlcError(f"{QA_FILENAME} skip record {index} must have a UTC timestamp.")
    return state


@contextlib.contextmanager
def qa_write_lock(s: Store) -> Iterator[None]:
    lock = s.project_path(f"{STATE_DIR}/{QA_LOCK_FILENAME}")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError as exc:
        raise SdlcError(
            "QA state is locked. Retry after the other QA write finishes; if it was interrupted, "
            f"confirm no QA writer is active before removing {STATE_DIR}/{QA_LOCK_FILENAME}."
        ) from exc
    except OSError as exc:
        raise SdlcError(f"Cannot lock QA state: {exc}") from exc
    try:
        yield
    finally:
        try:
            lock.unlink()
        except OSError as exc:
            raise SdlcError(f"Cannot release the QA state lock: {exc}") from exc


def save_qa(s: Store, state: dict, event: str, **details) -> None:
    s.project_path(f"{STATE_DIR}/{QA_FILENAME}.tmp")
    try:
        s._save(QA_FILENAME, state)
    except OSError as exc:
        raise SdlcError(f"Cannot write {QA_FILENAME}: {exc}") from exc
    try:
        s.log(event, **details)
    except OSError as exc:
        raise SdlcError(
            f"{QA_FILENAME} was saved, but the audit event could not be written. "
            f"Check history.jsonl permissions and inspect QA status before retrying: {exc}"
        ) from exc


def qa_nonblank(value: str, name: str) -> str:
    value = value.strip()
    if not value:
        raise SdlcError(f"Provide a non-empty value for {name}.")
    return value


def qa_short_text(value: str, name: str, description: str) -> str:
    value = qa_nonblank(value, name)
    if len(value) > 300 or not value.isprintable():
        raise SdlcError(f"{name} must be a concise single-line redacted {description} (up to 300 characters).")
    return value


def qa_integration_label(state: dict) -> str:
    if not state["enabled"]:
        return "disabled"
    return "enabled (selected strict checks)" if any(qa_strict_checks(state).values()) else "enabled (advisory)"


def cmd_qa_status(args) -> int:
    state = load_qa(open_store(args))
    strict = qa_strict_checks(state)
    print(f"QA integration: {qa_integration_label(state)}")
    print("Explicit QA commands remain available on demand.")
    for boundary in QA_READINESS_BOUNDARIES:
        if strict.get(boundary):
            print(f"Strict at {boundary}: {', '.join(strict[boundary])}{'' if state['enabled'] else ' (inactive)'}")
    print(f"Recorded skips: {len(state['skips'])}")
    for record in state["skips"]:
        reason = f"; reason: {record['reason']!r}" if "reason" in record else ""
        print(f"  {record['at']} {record['step']!r}: skipped by {record['by']!r}{reason}")
    return 0


def cmd_qa_configure(args) -> int:
    s = open_store(args)
    by = qa_nonblank(args.by, "--by")
    enabled = args.action == "enable"
    confirm_human("ENABLE QA" if enabled else "DISABLE QA")
    with qa_write_lock(s):
        state = load_qa(s)
        if state["enabled"] == enabled:
            raise SdlcError(f"QA integration is already {'enabled' if enabled else 'disabled'}.")
        state["enabled"] = enabled
        label = qa_integration_label(state)
        save_qa(s, state, f"qa-{args.action}", enabled=enabled, by=by)
    print(f"QA integration: {label}")
    return 0


def cmd_qa_skip(args) -> int:
    s = open_store(args)
    step = qa_nonblank(args.step, "step")
    by = qa_nonblank(args.by, "--by")
    reason = qa_nonblank(args.reason, "--reason") if args.reason is not None else None
    qa_record_skip(s, step, by, reason)
    print(f"Recorded {step!r} as skipped. You can run it later; this is not a pass.")
    return 0


def qa_record_skip(s: Store, step: str, by: str, reason: str | None) -> None:
    with qa_write_lock(s):
        state = load_qa(s)
        record = {"step": step, "by": by, "at": now(), "status": "skipped"}
        if reason is not None:
            record["reason"] = reason
        state["skips"].append(record)
        save_qa(s, state, "qa-skip", **record)


def qa_defects(state: dict) -> list[dict]:
    defects = state.get("defects", [])
    if not isinstance(defects, list):
        raise SdlcError(f"{QA_FILENAME} defects must be a list.")
    ids = set()
    for index, defect in enumerate(defects, 1):
        if (
            not isinstance(defect, dict)
            or any(
                not isinstance(defect.get(key), str) or not defect[key].strip()
                for key in ("id", "title", "environment", "found_build")
            )
            or not re.fullmatch(r"DEF-\d{3,}", defect["id"])
            or defect["id"] in ids
            or defect.get("severity") not in QA_DEFECT_SEVERITIES
            or defect.get("priority") not in QA_DEFECT_PRIORITIES
            or defect.get("status") not in QA_DEFECT_STATUSES
            or defect.get("root_cause") not in (*QA_ROOT_CAUSES, None)
            or any(
                not isinstance(defect.get(key), list)
                or any(not isinstance(value, str) or not value.strip() for value in defect[key])
                for key in ("requirements", "tasks", "tests")
            )
            or not isinstance(defect.get("history"), list)
            or not defect["history"]
            or any(
                not isinstance(entry, dict)
                or entry.get("status") not in QA_DEFECT_STATUSES
                or any(not isinstance(entry.get(key), str) or not entry[key].strip() for key in ("at", "by"))
                for entry in defect["history"]
            )
            or defect["history"][-1]["status"] != defect["status"]
        ):
            raise SdlcError(f"{QA_FILENAME} defect record {index} is invalid.")
        if ("release" in defect or "release_phase" in defect) and (
            not isinstance(defect.get("release"), str) or not QA_SCOPE_LABEL.fullmatch(defect["release"])
            or defect.get("release_phase") not in QA_RELEASE_PHASES
        ):
            raise SdlcError(f"{defect['id']} has an invalid declared release classification.")
        has_fix = "fixed_build" in defect or "fixer" in defect
        needs_fix = defect["status"] in ("fixed", "retest", "verified", "reopened", "closed")
        if (has_fix or needs_fix) and any(
            not isinstance(defect.get(key), str) or not defect[key].strip() for key in ("fixed_build", "fixer")
        ):
            raise SdlcError(f"{defect['id']} is missing its fixed build or declared fixer.")
        for entry in defect["history"]:
            if entry["status"] not in QA_RETEST_STATUSES.values():
                continue
            result = entry.get("result")
            if (
                not isinstance(result, str)
                or QA_RETEST_STATUSES.get(result) != entry["status"]
                or any(
                    not isinstance(entry.get(key), str) or not entry[key].strip()
                    for key in ("build", "fixed_build", "fixer")
                )
                or qa_actor_key(entry["by"]) == qa_actor_key(entry["fixer"])
            ):
                raise SdlcError(f"{defect['id']} has invalid independent retest history.")
        ids.add(defect["id"])
    return defects


def qa_defect_metadata(s: Store, state: dict, args) -> dict:
    updates = {}
    if args.title is not None:
        updates["title"] = qa_nonblank(args.title, "--title")
    for field in ("severity", "priority", "root_cause"):
        if (value := getattr(args, field)) is not None:
            updates[field] = value
    if args.release is not None or args.release_phase is not None:
        if args.release is None or args.release_phase is None:
            raise SdlcError("Supply both --release and --release-phase to classify a defect.")
        updates.update(release=qa_scope_label(args.release, "--release"), release_phase=args.release_phase)
    for arg, key, records, kind in (("req", "requirements", s.requirements, "requirement"),
                                    ("task", "tasks", s.tasks, "task")):
        if (values := getattr(args, arg)) is not None:
            updates[key] = list(dict.fromkeys(
                s.find(records, qa_nonblank(value, f"--{arg}"), kind)["id"] for value in values
            ))
    if args.test is not None:
        test_tasks = [task for task in s.tasks if task["type"] == "test"]
        refs = []
        for ref in dict.fromkeys(qa_nonblank(value, "--test").upper() for value in args.test):
            entries, kind = (qa_cases(state), "test case") if ref.startswith("TC-") else (test_tasks, "test task")
            refs.append(s.find(entries, ref, kind)["id"])
        updates["tests"] = refs
    return updates


def qa_defect_transition(defect: dict, status: str, by: str, at: str, **details: str) -> None:
    defect["status"] = status
    entry = {"status": status, "at": at, "by": by, **details}
    if status == "fixed":
        entry["build"] = defect["fixed_build"]
    defect["history"].append(entry)


def cmd_qa_defect_add(args) -> int:
    s = open_store(args)
    by = qa_nonblank(args.by, "--by")
    environment = qa_nonblank(args.environment, "--environment")
    found_build = qa_nonblank(args.found_build, "--found-build")
    with qa_write_lock(s):
        state = load_qa(s)
        metadata = qa_defect_metadata(s, state, args)
        defects = qa_defects(state)
        defect = {
            "id": next_id(defects, "DEF"),
            "environment": environment,
            "found_build": found_build,
            "requirements": [],
            "tasks": [],
            "tests": [],
            "history": [],
            **metadata,
        }
        at = now()
        qa_defect_transition(defect, "new", by, at)
        defects.append(defect)
        state["defects"] = defects
        release_details = {key: metadata[key] for key in ("release", "release_phase") if key in metadata}
        save_qa(s, state, "qa-defect-add", id=defect["id"], status="new", by=by, at=at, **release_details)
    print(f"{defect['id']} -> new")
    return 0


def cmd_qa_defect_update(args) -> int:
    s = open_store(args)
    by = qa_nonblank(args.by, "--by")
    fix = {}
    if args.status == "fixed":
        if args.fixed_build is None:
            raise SdlcError("Provide --fixed-build when recording a fix.")
        fix = {"fixed_build": qa_nonblank(args.fixed_build, "--fixed-build"), "fixer": by}
    elif args.fixed_build is not None:
        raise SdlcError("--fixed-build is only accepted with --status fixed.")
    with qa_write_lock(s):
        state = load_qa(s)
        updates = {**qa_defect_metadata(s, state, args), **fix}
        defect = s.find(qa_defects(state), args.id, "QA defect")
        current = defect["status"]
        if args.status and QA_DEFECT_TRANSITIONS.get(current) != args.status:
            raise SdlcError(f"{defect['id']} cannot move from {current} to {args.status} with defect update.")
        updates = {key: value for key, value in updates.items() if defect.get(key) != value}
        if not updates and not args.status:
            raise SdlcError(f"No changes supplied for {defect['id']}.")
        at = now()
        defect.update(updates)
        if args.status:
            qa_defect_transition(defect, args.status, by, at)
        release_details = (
            {"release": defect["release"], "release_phase": defect["release_phase"]}
            if "release" in updates or "release_phase" in updates else {}
        )
        save_qa(
            s, state, "qa-defect-update", id=defect["id"], previous_status=current,
            status=defect["status"], fields=sorted(updates), by=by, at=at, **release_details,
        )
    print(f"{defect['id']} -> {defect['status']}")
    return 0


def qa_actor_key(name: str) -> str:
    return " ".join(name.split()).casefold()


def cmd_qa_defect_verify(args) -> int:
    s = open_store(args)
    by = qa_nonblank(args.by, "--by")
    build = qa_nonblank(args.build, "--build")
    with qa_write_lock(s):
        state = load_qa(s)
        defect = s.find(qa_defects(state), args.id, "QA defect")
        if defect["status"] != "retest":
            raise SdlcError(f"{defect['id']} must be in retest before recording a verification result.")
        if qa_actor_key(by) == qa_actor_key(defect["fixer"]):
            raise SdlcError("The declared verifier must be a different person from the declared fixer.")
        at = now()
        status = QA_RETEST_STATUSES[args.result]
        verification = {
            "result": args.result,
            "build": build,
            "fixed_build": defect["fixed_build"],
            "fixer": defect["fixer"],
        }
        qa_defect_transition(defect, status, by, at, **verification)
        save_qa(
            s, state, "qa-defect-verify", id=defect["id"], status=status, by=by, at=at, **verification
        )
    print(f"{defect['id']} -> {status}: {args.result} on {build!r} by {by!r} (self-reported name)")
    return 0


def cmd_qa_defect_list(args) -> int:
    s = open_store(args)
    defects = qa_defects(load_qa(s))
    if args.id is not None:
        defects = [s.find(defects, args.id, "QA defect")]
    print(f"QA defects: {len(defects)}")
    for defect in defects:
        cause = defect.get("root_cause") or "unclassified"
        print(
            f"{defect['id']} [{defect['status']}] {defect['title']!r} | "
            f"severity={defect['severity']}, priority={defect['priority']}, root cause={cause}"
        )
        print(f"  Found in {defect['found_build']!r} ({defect['environment']!r})")
        if "release" in defect:
            print(f"  Release: {defect['release']!r} ({defect['release_phase']}; declared)")
        if "fixed_build" in defect:
            print(f"  Fixed in {defect['fixed_build']!r} by {defect['fixer']!r} (declared)")
        print("  " + "; ".join(
            f"{key}: {', '.join(defect[key]) or 'none'}" for key in ("requirements", "tasks", "tests")
        ))
        for entry in defect["history"]:
            build = f" in {entry['build']!r}" if "build" in entry else ""
            result = f" ({entry['result']} retest; self-reported name)" if "result" in entry else ""
            print(f"  {entry['at']} {entry['status']}{build} by {entry['by']!r}{result}")
    return 0


def qa_criteria(state: dict) -> list[dict]:
    records = state.get("criteria", [])
    if not isinstance(records, list):
        raise SdlcError(f"{QA_FILENAME} criteria must be a list.")
    ids = set()
    active_keys = set()
    for index, record in enumerate(records, 1):
        criterion_id = record.get("id") if isinstance(record, dict) else None
        match = QA_CRITERION_ID.fullmatch(criterion_id) if isinstance(criterion_id, str) else None
        if (
            not match
            or criterion_id in ids
            or record.get("requirement") != match.group(1)
            or not isinstance(record.get("text"), str)
            or not record["text"].strip()
            or not isinstance(record.get("registered_at"), str)
            or not record["registered_at"].strip()
            or ("retired_at" in record and (
                not isinstance(record["retired_at"], str) or not record["retired_at"].strip()
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} criterion record {index} is invalid.")
        ids.add(criterion_id)
        if "retired_at" not in record:
            key = (record["requirement"], record["text"])
            if key in active_keys:
                raise SdlcError(f"{QA_FILENAME} has duplicate active identities for {record['requirement']}.")
            active_keys.add(key)
    return records


def qa_requirement_criteria(requirement: dict) -> list[str]:
    acceptance = requirement.get("acceptance", [])
    if not isinstance(acceptance, list) or any(not isinstance(text, str) for text in acceptance):
        raise SdlcError(f"{requirement['id']} does not have a valid acceptance criteria list.")
    return [text.strip() for text in acceptance]


def qa_active_criterion_ids(records: list[dict], requirement_id: str) -> dict[str, str]:
    return {
        record["text"]: record["id"]
        for record in records
        if record["requirement"] == requirement_id and "retired_at" not in record
    }


def qa_scoped_requirements(s: Store, requested: list[str] | None = None) -> list[dict]:
    if requested:
        ids = dict.fromkeys(qa_nonblank(value, "--req").upper() for value in requested)
        return [s.find(s.requirements, value, "requirement") for value in ids]
    return [requirement for requirement in s.requirements if requirement["status"] != "removed"]


def qa_register_criteria(
    records: list[dict], requirements: list[dict], at: str
) -> tuple[list[str], list[str]]:
    added, retired = [], []
    for requirement in requirements:
        requirement_id = requirement["id"]
        if requirement["status"] in ("removed", "change-pending") or not re.fullmatch(r"REQ-\d+", requirement_id):
            continue
        texts = list(dict.fromkeys(text for text in qa_requirement_criteria(requirement) if text))
        existing = [record for record in records if record["requirement"] == requirement_id]
        active = qa_active_criterion_ids(existing, requirement_id)
        for record in existing:
            if "retired_at" not in record and record["text"] not in texts:
                record["retired_at"] = at
                retired.append(record["id"])
        number = max((int(record["id"].rsplit("-", 1)[-1]) for record in existing), default=0)
        for text in texts:
            if text in active:
                continue
            number += 1
            criterion_id = f"{requirement_id}.AC-{number:02d}"
            records.append({
                "id": criterion_id, "requirement": requirement_id, "text": text, "registered_at": at,
            })
            added.append(criterion_id)
    return added, retired


def print_qa_testability_review(requirements: list[dict], records: list[dict]) -> None:
    print("QA testability review (advisory; text clues, not proof of test coverage)")
    for requirement in requirements:
        requirement_id = requirement["id"]
        status = requirement["status"]
        print(f"{requirement_id} [{status}] {requirement['title']}")
        criteria = qa_requirement_criteria(requirement) if status != "removed" else []
        retained = [
            record["id"] for record in records if record["requirement"] == requirement_id and (
                "retired_at" in record or record["text"] not in criteria
            )
        ]
        if retained:
            print(f"  Historical or unmatched IDs (not current criteria): {', '.join(retained)}")
        if status == "removed":
            print("  Removed requirement; not reviewed for active testing.")
            continue
        if status == "change-pending":
            print("  Pending requirement change; registration waits for G1 re-baselining.")
        if not re.fullmatch(r"REQ-\d+", requirement_id):
            print("  Nonstandard requirement ID; stable QA IDs require REQ-nnn format.")
        active = qa_active_criterion_ids(records, requirement_id)
        if not any(criteria):
            print("  Finding: no acceptance criteria.")
            continue
        seen = set()
        for text in criteria:
            if not text:
                print("  Finding: blank acceptance criterion.")
                continue
            print(f"  {active.get(text, 'unregistered')}: {text}")
            if text in seen:
                print("    Finding: duplicate criterion text.")
                continue
            seen.add(text)
            vague = sorted({term.casefold() for term in VAGUE_REQ_TERMS.findall(text)})
            if vague:
                print(f"    Finding: vague terms ({', '.join(vague)}); clarify the expectation.")
            if not QA_OBSERVABLE_OUTCOME.search(text):
                print("    Finding: no clear observable outcome in the wording; confirm the expected result.")
        for kind, pattern in QA_SCENARIO_HINTS.items():
            if not any(pattern.search(text) for text in criteria):
                print(f"  Finding: no {kind} scenario evident; confirm or record why it does not apply.")


def cmd_qa_review(args) -> int:
    s = open_store(args)
    if args.register != (args.by is not None):
        raise SdlcError("Use --register and --by together to register criterion IDs.")
    requirements = qa_scoped_requirements(s, args.req)
    if args.register:
        by = qa_nonblank(args.by, "--by")
        with qa_write_lock(s):
            state = load_qa(s)
            records = qa_criteria(state)
            added, retired = qa_register_criteria(records, requirements, now())
            if added or retired:
                state["criteria"] = records
                save_qa(s, state, "qa-criteria-register", by=by, added=added, retired=retired)
        print(f"Criterion IDs registered: {len(added)}; retired: {len(retired)}")
    else:
        records = qa_criteria(load_qa(s))
    print_qa_testability_review(requirements, records)
    return 0


def qa_cases(state: dict) -> list[dict]:
    cases = state.get("cases", [])
    if not isinstance(cases, list):
        raise SdlcError(f"{QA_FILENAME} cases must be a list.")
    ids = set()
    for index, case in enumerate(cases, 1):
        if (
            not isinstance(case, dict)
            or any(
                not isinstance(case.get(key), str) or not case[key].strip()
                for key in ("id", "title", "expected", "by", "at")
            )
            or not re.fullmatch(r"TC-\d{3,}", case["id"])
            or case["id"] in ids
            or case.get("level") not in QA_CASE_LEVELS
            or case.get("type") not in QA_CASE_TYPES
            or case.get("priority") not in QA_CASE_PRIORITIES
            or case.get("coverage") not in ("full", "partial")
            or any(
                not isinstance(case.get(key), list)
                or any(not isinstance(value, str) or not value.strip() for value in case[key])
                for key in ("criteria", "preconditions", "steps")
            )
            or not case["criteria"]
            or any(not QA_CRITERION_ID.fullmatch(value) for value in case["criteria"])
            or not case["steps"]
            or ("verification_command" in case and (
                not isinstance(case["verification_command"], str) or not case["verification_command"].strip()
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} test case record {index} is invalid.")
        ids.add(case["id"])
    return cases


def cmd_qa_case_add(args) -> int:
    s = open_store(args)
    title = qa_nonblank(args.title, "--title")
    by = qa_nonblank(args.by, "--by")
    expected = qa_nonblank(args.expected, "--expected")
    criteria = list(dict.fromkeys(qa_nonblank(value, "--ac").upper() for value in args.ac))
    preconditions = [qa_nonblank(value, "--precondition") for value in args.precondition]
    steps = [qa_nonblank(value, "--step") for value in args.step]
    command = None
    if args.verify_command is not None:
        command = qa_nonblank(args.verify_command, "--verify-command")
        if not any(entry["name"] == command for entry in load_verification_commands(s)):
            raise SdlcError(f"Unknown verification command: {command}")
    with qa_write_lock(s):
        state = load_qa(s)
        records = qa_criteria(state)
        current_ids = set()
        for requirement in qa_scoped_requirements(s):
            registered = qa_active_criterion_ids(records, requirement["id"])
            current_ids.update(
                registered[text] for text in qa_requirement_criteria(requirement) if text in registered
            )
        for criterion_id in criteria:
            if criterion_id not in current_ids:
                raise SdlcError(
                    f"{criterion_id} is not a current registered criterion. "
                    "Inspect it with `qa review` and register current criteria before linking."
                )
        cases = qa_cases(state)
        case = {
            "id": next_id(cases, "TC"), "title": title, "criteria": criteria, "coverage": args.coverage,
            "level": args.level, "type": args.type, "priority": args.priority,
            "preconditions": preconditions, "steps": steps, "expected": expected, "by": by, "at": now(),
        }
        if command is not None:
            case["verification_command"] = command
        cases.append(case)
        state["cases"] = cases
        save_qa(s, state, "qa-case-add", id=case["id"], by=by, criteria=criteria, coverage=args.coverage)
    print(f"Added {case['id']}: {title!r}")
    return 0


def cmd_qa_case_list(args) -> int:
    s = open_store(args)
    cases = qa_cases(load_qa(s))
    if args.id is not None:
        cases = [s.find(cases, args.id, "QA test case")]
    print(f"QA test cases: {len(cases)}")
    for case in cases:
        command = case.get("verification_command") or "manual"
        print(f"{case['id']} {case['title']!r} | {case['level']}, {case['type']}, priority={case['priority']}")
        print(f"  Design coverage: {case['coverage']} for {', '.join(case['criteria'])}")
        print(f"  Verification command: {command}")
        if case["preconditions"]:
            print(f"  Preconditions: {'; '.join(case['preconditions'])}")
        for index, step in enumerate(case["steps"], 1):
            print(f"  {index}. {step}")
        print(f"  Expected: {case['expected']}")
    return 0


def qa_coverage_markdown(requirements: list[dict], state: dict) -> str:
    records = qa_criteria(state)
    cases_by_criterion: dict[str, list[dict]] = {}
    for case in qa_cases(state):
        for criterion_id in case["criteria"]:
            cases_by_criterion.setdefault(criterion_id, []).append(case)
    lines = [
        "## QA criterion design coverage",
        "",
        "Based on declared case links, not execution results or tracker task completion.",
        "",
        "| Requirement | Criterion ID | Criterion | Design coverage | Cases (level) |",
        "|---|---|---|---|---|",
    ]
    for requirement in requirements:
        requirement_id = requirement["id"]
        status = requirement["status"]
        if status == "removed":
            continue
        registered = qa_active_criterion_ids(records, requirement_id)
        texts = list(dict.fromkeys(qa_requirement_criteria(requirement)))
        for text in texts or [""]:
            criterion_id = registered.get(text, "")
            linked = cases_by_criterion.get(criterion_id, [])
            coverage = (
                "covered" if any(case["coverage"] == "full" for case in linked)
                else "partial" if linked else "uncovered"
            )
            case_refs = ", ".join(f"{case['id']} ({case['level']})" for case in linked) or "-"
            lines.append(
                f"| {requirement_id} [{status}] | {criterion_id or 'unregistered'} | "
                f"{markdown_table_cell(text or 'No acceptance text recorded')} | {coverage} | {case_refs} |"
            )
    return "\n".join(lines)


def cmd_qa_coverage(args) -> int:
    s = open_store(args)
    print(qa_coverage_markdown(qa_scoped_requirements(s, args.req), load_qa(s)))
    return 0


def qa_plans(state: dict) -> list[dict]:
    plans = state.get("plans", [])
    if not isinstance(plans, list):
        raise SdlcError(f"{QA_FILENAME} plans must be a list.")
    ids = set()
    for index, plan in enumerate(plans, 1):
        if (
            not isinstance(plan, dict)
            or any(
                not isinstance(plan.get(key), str) or not plan[key].strip()
                for key in ("id", "requirement", "by", "at")
            )
            or not re.fullmatch(r"QP-\d{3,}", plan["id"])
            or plan["id"] in ids
            or plan.get("data") not in QA_DATA_KINDS
            or ("method" in plan and plan["method"] not in REQ_VERIFICATION_METHODS)
            or any(
                not isinstance(plan[key], str) or not plan[key].strip()
                for key in QA_PLAN_FIELDS if key in plan
            )
            or any(
                not QA_SCOPE_LABEL.fullmatch(plan[key])
                for key in ("environment", "build", "configuration") if key in plan
            )
        ):
            raise SdlcError(f"{QA_FILENAME} test plan record {index} is invalid.")
        ids.add(plan["id"])
    return plans


def cmd_qa_plan_save(args) -> int:
    s = open_store(args)
    by = qa_nonblank(args.by, "--by")
    changes = {
        key: qa_nonblank(value, f"--{key}")
        for key in QA_PLAN_FIELDS if (value := getattr(args, key)) is not None
    }
    for key in ("environment", "build", "configuration"):
        if key in changes and not QA_SCOPE_LABEL.fullmatch(changes[key]):
            raise SdlcError(f"--{key} must be a short identifier, not a URL, setting value or raw configuration.")
    with qa_write_lock(s):
        state = load_qa(s)
        plans = qa_plans(state)
        if args.action == "add":
            requirement = s.find(s.requirements, qa_nonblank(args.req, "--req"), "requirement")
            if requirement["status"] == "removed":
                raise SdlcError(f"{requirement['id']} was removed; choose an active requirement for a new plan.")
            plan = {"id": next_id(plans, "QP"), "requirement": requirement["id"], "data": "input-needed"}
            plans.append(plan)
        else:
            plan = s.find(plans, args.id, "QA test plan")
            if not any(plan.get(key) != value for key, value in changes.items()):
                raise SdlcError(f"No changes supplied for {plan['id']}.")
        plan.update(changes, by=by, at=now())
        state["plans"] = plans
        save_qa(
            s, state, f"qa-plan-{args.action}", id=plan["id"], requirement=plan["requirement"],
            by=by, fields=sorted(changes),
        )
    print(f"Recorded {plan['id']} for {plan['requirement']}; this plan is not execution evidence.")
    return 0


def cmd_qa_plan_list(args) -> int:
    s = open_store(args)
    plans = qa_plans(load_qa(s))
    if args.id is not None:
        plans = [s.find(plans, args.id, "QA test plan")]
    print(f"QA test plans: {len(plans)}")
    for plan in plans:
        print(f"{plan['id']} {plan['requirement']}:")
        for key in QA_PLAN_FIELDS:
            value = plan.get(key, "input-needed")
            print(f"  {key}: {'input needed' if value == 'input-needed' else value}")
    return 0


def qa_runs(state: dict) -> list[dict]:
    runs = state.get("runs", [])
    if not isinstance(runs, list):
        raise SdlcError(f"{QA_FILENAME} runs must be a list.")
    ids = set()
    for index, run in enumerate(runs, 1):
        if (
            not isinstance(run, dict)
            or any(
                not isinstance(run.get(key), str) or not run[key].strip()
                for key in ("id", "by", "at", "build", "environment")
            )
            or not re.fullmatch(r"RUN-\d{3,}", run["id"])
            or run["id"] in ids
            or not isinstance(run.get("cases"), list)
            or any(not isinstance(case, str) or not re.fullmatch(r"TC-\d{3,}", case) for case in run["cases"])
            or (not run["cases"] and "suite" not in run)
            or any(
                not isinstance(run[key], str) or not QA_SCOPE_LABEL.fullmatch(run[key])
                for key in ("build", "environment", "suite") if key in run
            )
            or run.get("source") not in ("manual", "verification")
        ):
            raise SdlcError(f"{QA_FILENAME} QA run record {index} is invalid.")
        if run["source"] == "manual":
            if (
                run.get("result") not in QA_MANUAL_RESULTS
                or not isinstance(run.get("evidence"), str)
                or not run["evidence"].strip()
            ):
                raise SdlcError(f"{run['id']} has invalid manual result evidence.")
        else:
            command = run.get("command")
            if (
                run.get("result") not in QA_COMMAND_RESULTS
                or not isinstance(command, dict)
                or not isinstance(command.get("name"), str)
                or not command["name"].strip()
                or not isinstance(command.get("fingerprint"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", command["fingerprint"])
            ):
                raise SdlcError(f"{run['id']} has invalid verification command evidence.")
        if ("quarantines" in run or "observed_result" in run) and (
            run["result"] != "quarantined" or not isinstance(run.get("quarantines"), list)
            or not run["quarantines"] or any(
                not isinstance(item, str) or not re.fullmatch(r"QN-\d{3,}", item)
                for item in run["quarantines"]
            )
            or run.get("observed_result") not in (*QA_MANUAL_RESULTS, *QA_COMMAND_RESULTS)
        ):
            raise SdlcError(f"{run['id']} has invalid quarantine evidence.")
        ids.add(run["id"])
    return runs


def qa_scope_label(value: str, name: str) -> str:
    value = qa_nonblank(value, name)
    if not QA_SCOPE_LABEL.fullmatch(value):
        raise SdlcError(f"{name} must be a short identifier, not a URL or raw value.")
    return value


def qa_run_scope(args) -> dict:
    scope = {
        "build": qa_scope_label(args.build, "--build"),
        "environment": qa_scope_label(args.environment, "--environment"),
        "by": qa_nonblank(args.by, "--by"),
        "cases": list(dict.fromkeys(qa_nonblank(value, "--case").upper() for value in args.case)),
    }
    if args.suite is not None:
        scope["suite"] = qa_scope_label(args.suite, "--suite")
    if not scope["cases"] and "suite" not in scope:
        raise SdlcError("Supply at least one --case or a named --suite to scope the QA run.")
    return scope


def qa_validate_run_cases(s: Store, state: dict, case_ids: list[str], command: str | None = None) -> None:
    cases = qa_cases(state)
    for case_id in case_ids:
        case = s.find(cases, case_id, "QA test case")
        if command is not None and case.get("verification_command") != command:
            raise SdlcError(f"{case_id} is not mapped to verification command {command!r}.")


def qa_append_run(s: Store, scope: dict, result: str, **evidence) -> dict:
    with qa_write_lock(s):
        state = load_qa(s)
        command = evidence.get("command")
        qa_validate_run_cases(s, state, scope["cases"], command["name"] if command else None)
        runs = qa_runs(state)
        quarantines = [
            item["id"] for item in qa_quarantines(state)
            if item["case"] in scope["cases"] and "resolved_at" not in item
        ]
        if quarantines:
            evidence.update(observed_result=result, quarantines=quarantines)
            result = "quarantined"
        run = {"id": next_id(runs, "RUN"), "at": now(), "result": result, **scope, **evidence}
        runs.append(run)
        state["runs"] = runs
        save_qa(s, state, "qa-run-record", **run)
    return run


def cmd_qa_run_record(args) -> int:
    s = open_store(args)
    scope = qa_run_scope(args)
    evidence = qa_short_text(args.evidence, "--evidence", "reference")
    run = qa_append_run(s, scope, args.result, source="manual", evidence=evidence)
    print(f"Recorded {run['id']}: {run['result']} (manual declaration; no test command executed).")
    if "quarantines" in run:
        print(f"  Observed {run['observed_result']}; excluded by {', '.join(run['quarantines'])}.")
    return 0


def cmd_qa_run_execute(args) -> int:
    s = open_store(args)
    scope = qa_run_scope(args)
    name = qa_nonblank(args.verify_command, "--verify-command")
    state = load_qa(s)
    qa_validate_run_cases(s, state, scope["cases"], name)
    qa_runs(state)
    qa_quarantines(state)
    evidence = run_named_verification(s, name, args.grant_id, args.session)
    command = {
        key: evidence[key]
        for key in ("name", "fingerprint", "platform", "exit_code", "duration_ms", "grant_id", "input_fingerprint")
        if key in evidence
    }
    try:
        run = qa_append_run(s, scope, evidence["result"], source="verification", command=command)
    except SdlcError as exc:
        raise SdlcError(
            f"The verification command recorded its outcome, but QA run recording did not finish: {exc}"
        ) from exc
    print(f"Recorded {run['id']}: {run['result']} (command result; not an individual case result).")
    if "quarantines" in run:
        print(f"  Observed {run['observed_result']}; excluded by {', '.join(run['quarantines'])}.")
    return 0 if run["result"] == "passed" else 1


def cmd_qa_run_list(args) -> int:
    runs = [
        run for run in qa_runs(load_qa(open_store(args)))
        if (args.build is None or run["build"] == args.build)
        and (args.environment is None or run["environment"] == args.environment)
    ]
    print(f"QA test runs: {len(runs)}")
    print(", ".join(
        f"{result}={sum(run['result'] == result for run in runs)}"
        for result in dict.fromkeys((*QA_MANUAL_RESULTS, *QA_COMMAND_RESULTS))
    ))
    for run in runs:
        source = "manual declaration" if run["source"] == "manual" else "command result, not a case result"
        print(
            f"{run['id']} [{run['result']}] {run['build']} / {run['environment']} | "
            f"{run.get('suite', '-')} | {', '.join(run['cases']) or '-'} | {source}"
        )
        if run["source"] == "manual":
            print(f"  Evidence: {run['evidence']!r}")
        else:
            print(f"  Verification: {run['command']['name']} ({run['command']['fingerprint']})")
        if "quarantines" in run:
            print(f"  Observed {run['observed_result']}; excluded by {', '.join(run['quarantines'])}.")
    return 0


def qa_regression_plans(state: dict) -> list[dict]:
    plans = state.get("regression_plans", [])
    if not isinstance(plans, list):
        raise SdlcError(f"{QA_FILENAME} regression plans must be a list.")
    ids = set()
    for index, plan in enumerate(plans, 1):
        if (
            not isinstance(plan, dict)
            or any(
                not isinstance(plan.get(key), str) or not plan[key].strip()
                for key in ("id", "source", "by", "at", "build", "environment", "rationale")
            )
            or not re.fullmatch(r"RP-\d{3,}", plan["id"])
            or plan["id"] in ids
            or not re.fullmatch(r"(?:CR|T)-\d{3,}", plan["source"])
            or plan.get("tier") not in QA_REGRESSION_TIERS
            or any(
                not isinstance(plan.get(key), list)
                or any(not isinstance(value, str) or not value.strip() for value in plan[key])
                for key in ("suites", "cases", "candidate_code", "candidate_tests", "impact_gaps")
            )
            or not plan["suites"]
            or any(
                not QA_SCOPE_LABEL.fullmatch(label)
                for label in (plan["build"], plan["environment"], *plan["suites"])
            )
            or any(not re.fullmatch(r"TC-\d{3,}", case_id) for case_id in plan["cases"])
        ):
            raise SdlcError(f"{QA_FILENAME} regression plan {index} is invalid.")
        ids.add(plan["id"])
    return plans


def cmd_qa_regression_plan(args) -> int:
    s = open_store(args)
    build = qa_scope_label(args.build, "--build")
    environment = qa_scope_label(args.environment, "--environment")
    by = qa_nonblank(args.by, "--by")
    rationale = qa_short_text(args.rationale, "--rationale", "rationale")
    suites = list(dict.fromkeys(qa_scope_label(value, "--suite") for value in args.suite))
    cases = list(dict.fromkeys(qa_nonblank(value, "--case").upper() for value in args.case))
    document = None
    if args.cr is not None:
        source = s.find(s.change_requests, args.cr.strip().upper(), "change request")
        document = source["document"]
    else:
        source = s.find(s.tasks, args.bug.strip().upper(), "bug task")
        if source["type"] != "bug":
            raise SdlcError(f"{source['id']} is not a bug task; use --cr for a change request.")
    impact = repository_impact_candidates(s, set(source["requirements"]), args.path, document)
    with qa_write_lock(s):
        state = load_qa(s)
        qa_validate_run_cases(s, state, cases)
        plans = qa_regression_plans(state)
        plan = {
            "id": next_id(plans, "RP"), "source": source["id"], "tier": args.tier,
            "build": build, "environment": environment, "suites": suites, "cases": cases,
            "rationale": rationale, "by": by, "at": now(),
            "candidate_code": impact["candidate_code"], "candidate_tests": impact["candidate_tests"],
            "impact_gaps": impact["missing_evidence"] + [
                f"Unreadable candidate: {path}" for path in impact["unreadable_candidates"]
            ],
        }
        plans.append(plan)
        state["regression_plans"] = plans
        save_qa(s, state, "qa-regression-plan", **plan)
    print(f"Recorded {plan['id']}: {plan['tier']} regression for {plan['source']} (advisory; no tests executed).")
    for gap in plan["impact_gaps"]:
        print(f"  Impact gap: {gap!r}")
    return 0


def qa_regression_suite_runs(plan: dict, runs: list[dict]) -> dict[str, dict]:
    return {
        run["suite"]: run for run in runs
        if run.get("suite") in plan["suites"] and not run["cases"]
        and run["build"] == plan["build"] and run["environment"] == plan["environment"]
    }


def cmd_qa_regression_list(args) -> int:
    s = open_store(args)
    state = load_qa(s)
    plans = qa_regression_plans(state)
    if args.id is not None:
        plans = [s.find(plans, args.id.upper(), "QA regression plan")]
    runs = qa_runs(state) if plans else []
    print(f"QA regression plans: {len(plans)} (advisory)")
    for plan in plans:
        print(f"{plan['id']} {plan['tier']} for {plan['source']} | {plan['build']} / {plan['environment']}")
        print(f"  Rationale: {plan['rationale']!r}")
        print(f"  Planned cases: {', '.join(plan['cases']) or 'input needed'}")
        for key, label in (("candidate_code", "Source candidates"), ("candidate_tests", "Test candidates")):
            print(f"  {label}: {', '.join(repr(path) for path in plan[key]) or 'none found'}")
        print("  Impact candidates are not confirmed or exhaustive.")
        for gap in plan["impact_gaps"]:
            print(f"  Impact gap: {gap!r}")
        suite_runs = qa_regression_suite_runs(plan, runs)
        case_runs: dict[str, list[dict]] = {}
        for run in runs:
            if (
                run.get("suite") in plan["suites"] and run["cases"]
                and run["build"] == plan["build"] and run["environment"] == plan["environment"]
            ):
                case_runs.setdefault(run["suite"], []).append(run)
        for suite in plan["suites"]:
            run = suite_runs.get(suite)
            if run is None:
                print(f"  {suite}: unrun (no suite-level record)")
            else:
                source = "manual declaration" if run["source"] == "manual" else "command result"
                print(f"  {suite}: {run['result']} ({run['id']}, {source})")
            for case_run in case_runs.get(suite, []):
                source = "manual declaration" if case_run["source"] == "manual" else "command result, not a case result"
                print(
                    f"    Case-scoped: {case_run['id']} {case_run['result']} "
                    f"({', '.join(case_run['cases'])}; {source})"
                )
    return 0


def qa_metrics_day(value: str, flag: str) -> _dt.datetime:
    try:
        day = _dt.date.fromisoformat(value)
    except ValueError as exc:
        raise SdlcError(f"{flag} must be a UTC date in YYYY-MM-DD format.") from exc
    if day.isoformat() != value:
        raise SdlcError(f"{flag} must be a UTC date in YYYY-MM-DD format.")
    return _dt.datetime.combine(day, _dt.time(), tzinfo=_dt.timezone.utc)


def qa_metrics_at(value: str, record_id: str) -> _dt.datetime:
    try:
        at = _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SdlcError(f"{record_id} has an invalid QA timestamp.") from exc
    if at.utcoffset() is None:
        raise SdlcError(f"{record_id} is missing the time zone on its QA timestamp.")
    return at


def qa_percentage(numerator: int, denominator: int) -> str:
    return f"{100 * numerator / denominator:.1f}%" if denominator else "unavailable"


def qa_execution_progress(plan: dict, runs: list[dict]) -> str:
    planned = set(plan["cases"])
    executed = set()
    latest = {}
    for run in runs:
        if run["source"] != "manual" or ("suite" in run and run["suite"] not in plan["suites"]):
            continue
        for case in planned.intersection(run["cases"]):
            latest[case] = run["result"]
            if run["result"] in ("passed", "failed"):
                executed.add(case)
    counts = {
        outcome: sum(latest.get(case, "unrun") == outcome for case in planned - executed)
        for outcome in ("skipped", "blocked", "quarantined", "unsupported", "unrun")
    }
    return (
        f"{qa_percentage(len(executed), len(planned))} ({plan['id']}, executed={len(executed)}, "
        f"planned={len(planned)}; {', '.join(f'{key}={value}' for key, value in counts.items())})"
    )


def cmd_qa_metrics(args) -> int:
    s = open_store(args)
    state = load_qa(s)
    builds = list(dict.fromkeys(qa_scope_label(value, "--build") for value in args.build))
    environment = qa_scope_label(args.environment, "--environment")
    start = qa_metrics_day(args.start, "--from")
    end = qa_metrics_day(args.until, "--until")
    if start >= end:
        raise SdlcError("--until must be after --from; the UTC end date is exclusive.")
    release = None if args.release is None else qa_scope_label(args.release, "--release")
    loc = args.loc
    if loc is not None and (loc < 0 or len(builds) != 1):
        raise SdlcError("--loc must be a nonnegative measured source line count for exactly one --build.")
    loc_evidence = None
    if args.loc_evidence is not None:
        if loc is None:
            raise SdlcError("--loc-evidence requires --loc.")
        loc_evidence = qa_short_text(args.loc_evidence, "--loc-evidence", "measurement reference")

    plan = None
    if args.plan is not None:
        plan = s.find(qa_regression_plans(state), args.plan.upper(), "QA regression plan")
        if plan["build"] not in builds or plan["environment"] != environment:
            raise SdlcError(f"{plan['id']} does not match the selected build(s) and environment.")
        if qa_metrics_at(plan["at"], plan["id"]) >= end:
            raise SdlcError(f"{plan['id']} was not recorded before the observation window ended.")

    defects = [defect for defect in qa_defects(state) if defect["environment"] == environment]
    found = [
        defect for defect in defects if defect["found_build"] in builds
        and start <= qa_metrics_at(defect["history"][0]["at"], defect["id"]) < end
    ]
    retests = [
        entry for defect in defects for entry in defect["history"]
        if entry["status"] in QA_RETEST_STATUSES.values() and entry["build"] in builds
        and start <= qa_metrics_at(entry["at"], defect["id"]) < end
    ]
    runs = [
        run for run in qa_runs(state) if run["build"] in builds and run["environment"] == environment
        and start <= qa_metrics_at(run["at"], run["id"]) < end
    ]

    print(f"QA metrics (advisory) | {environment} | UTC {args.start} inclusive to {args.until} exclusive")
    print(f"Builds: {', '.join(builds)}")
    print("Release ratios use classified defect records; retests use verification build and declared defect environment.")
    if release is None:
        print("Defect leakage / removal efficiency: unavailable (select a declared --release cohort)")
    else:
        cohort = [defect for defect in found if defect.get("release") == release]
        unclassified = sum("release" not in defect for defect in found)
        pre = sum(defect["release_phase"] == "pre-release" for defect in cohort)
        post = len(cohort) - pre
        leakage = "unavailable" if unclassified else qa_percentage(post, len(cohort))
        removal = "unavailable" if unclassified else qa_percentage(pre, len(cohort))
        print(
            f"Release {release!r}: pre-release={pre}, post-release={post}, "
            f"unclassified={unclassified}, other-release={len(found) - len(cohort) - unclassified}"
        )
        print(f"  Defect leakage: {leakage} (post-release / classified release defects)")
        print(f"  Defect removal efficiency: {removal} (pre-release / classified release defects)")

    for build in builds:
        print(f"Build {build}:")
        found_count = sum(defect["found_build"] == build for defect in found)
        if loc and loc_evidence is not None:
            print(f"  Defect density: {1000 * found_count / loc:.2f} per KLOC "
                  f"(defects={found_count}, declared source LOC={loc}, evidence={loc_evidence!r})")
        else:
            loc_note = "not supplied" if loc is None else str(loc)
            print(
                f"  Defect density: unavailable (defects={found_count}, LOC={loc_note}; "
                "needs positive measured LOC and evidence)"
            )
        reopened = sum(entry["build"] == build and entry["status"] == "reopened" for entry in retests)
        verified = sum(entry["build"] == build and entry["status"] == "verified" for entry in retests)
        print(f"  Reopen rate: {qa_percentage(reopened, verified)} (reopened fixes={reopened}, verified fixes={verified})")
        build_runs = [run for run in runs if run["build"] == build]
        progress = (
            qa_execution_progress(plan, build_runs) if plan is not None and plan["build"] == build
            else "unavailable (no selected plan for this build; use --plan)"
        )
        print(f"  Execution progress: {progress}")
        counts = {
            outcome: sum(run["result"] == outcome for run in build_runs)
            for outcome in dict.fromkeys((*QA_MANUAL_RESULTS, *QA_COMMAND_RESULTS))
        }
        manual = sum(run["source"] == "manual" for run in build_runs)
        print(
            f"  Pass-rate trend: {qa_percentage(counts['passed'], counts['passed'] + counts['failed'])} "
            f"(manual records={manual}, command records={len(build_runs) - manual}; "
            f"{', '.join(f'{key}={value}' for key, value in counts.items())})"
        )
    return 0


def qa_quarantines(state: dict) -> list[dict]:
    records = state.get("quarantines", [])
    if not isinstance(records, list):
        raise SdlcError(f"{QA_FILENAME} quarantines must be a list.")
    ids, unresolved = set(), set()
    for index, record in enumerate(records, 1):
        if (
            not isinstance(record, dict)
            or any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("id", "case", "owner", "reason", "at", "until")
            )
            or not re.fullmatch(r"QN-\d{3,}", record["id"])
            or record["id"] in ids
            or not re.fullmatch(r"TC-\d{3,}", record["case"])
            or ("resolved_at" not in record and record["case"] in unresolved)
            or ("resolved_at" in record and any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("resolved_at", "resolved_by", "resolution")
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} quarantine record {index} is invalid.")
        if qa_metrics_day(record["until"], f"{record['id']} expiry") <= qa_metrics_at(record["at"], record["id"]):
            raise SdlcError(f"{record['id']} expires before it starts.")
        ids.add(record["id"])
        if "resolved_at" not in record:
            unresolved.add(record["case"])
    return records


def cmd_qa_quarantine(args) -> int:
    s = open_store(args)
    if args.action == "list":
        records = qa_quarantines(load_qa(s))
        at = qa_metrics_at(now(), "Current time")
        print(f"QA quarantines: {len(records)}")
        for record in records:
            status = "resolved" if "resolved_at" in record else (
                "expired" if qa_metrics_day(record["until"], "Quarantine expiry") <= at else "active"
            )
            print(f"{record['id']} {record['case']} [{status}] owner={record['owner']!r}; "
                  f"starts {record['at']}; expires {record['until']} UTC: {record['reason']!r}")
            if status == "resolved":
                print(f"  Resolved by {record['resolved_by']!r}: {record['resolution']!r}")
        return 0
    by = qa_nonblank(args.by, "--by")
    reason = qa_short_text(args.reason, "--reason", "reason")
    with qa_write_lock(s):
        state = load_qa(s)
        records = qa_quarantines(state)
        at = now()
        if args.action == "add":
            case = args.case.strip().upper()
            qa_validate_run_cases(s, state, [case])
            if any(item["case"] == case and "resolved_at" not in item for item in records):
                raise SdlcError(f"{case} already has an unresolved quarantine.")
            if qa_metrics_day(args.until, "--until") <= qa_metrics_at(at, "Current time"):
                raise SdlcError("--until must be a future UTC date.")
            record = {
                "id": next_id(records, "QN"), "case": case, "owner": qa_nonblank(args.owner, "--owner"),
                "reason": reason, "at": at, "until": args.until,
            }
            records.append(record)
            state["quarantines"] = records
        else:
            record = s.find(records, args.id.upper(), "QA quarantine")
            if "resolved_at" in record:
                raise SdlcError(f"{record['id']} is already resolved.")
            record.update(resolved_at=at, resolved_by=by, resolution=reason)
        save_qa(s, state, f"qa-quarantine-{args.action}", **record, by=by)
    print(f"{record['id']} {record['case']}: {'quarantined' if args.action == 'add' else 'resolved'}.")
    return 0


def qa_deferrals(state: dict) -> list[dict]:
    records = state.get("deferrals", [])
    if not isinstance(records, list):
        raise SdlcError(f"{QA_FILENAME} defect deferrals must be a list.")
    keys = set()
    for index, record in enumerate(records, 1):
        if (
            not isinstance(record, dict)
            or any(
                not isinstance(record.get(key), str) or not record[key].strip()
                for key in ("defect", "build", "by", "reason", "at")
            )
            or not re.fullmatch(r"DEF-\d{3,}", record["defect"])
            or not QA_SCOPE_LABEL.fullmatch(record["build"])
            or (record["defect"], record["build"]) in keys
            or ("accepted" in record and (
                not isinstance(record["accepted"], dict)
                or any(
                    not isinstance(record["accepted"].get(key), str) or not record["accepted"][key].strip()
                    for key in ("by", "reason", "at")
                )
            ))
        ):
            raise SdlcError(f"{QA_FILENAME} defect deferral record {index} is invalid.")
        keys.add((record["defect"], record["build"]))
    return records


def cmd_qa_deferral(args) -> int:
    s = open_store(args)
    if args.action == "list":
        records = qa_deferrals(load_qa(s))
        print(f"QA defect deferrals: {len(records)}")
        for record in records:
            accepted = record.get("accepted")
            print(f"{record['defect']} for {record['build']}: proposed by {record['by']!r}: {record['reason']!r}")
            if accepted:
                print(f"  Accepted by {accepted['by']!r}: {accepted['reason']!r}")
            else:
                print("  Awaiting human acceptance.")
        return 0
    defect_id = args.defect.strip().upper()
    build = qa_scope_label(args.build, "--build")
    by = qa_nonblank(args.by, "--by")
    reason = qa_short_text(args.reason, "--reason", "reason")

    def selected(records: list[dict]) -> dict | None:
        return next((item for item in records if (item["defect"], item["build"]) == (defect_id, build)), None)

    reviewed = None
    if args.action == "accept":
        reviewed = selected(qa_deferrals(load_qa(s)))
        if reviewed is None or "accepted" in reviewed:
            raise SdlcError(f"No pending deferral for {defect_id} on {build}.")
        print(f"{defect_id} for {build}: proposed by {reviewed['by']!r}: {reviewed['reason']!r}")
        confirm_human(f"ACCEPT DEFERRAL {defect_id} FOR {build}")
    with qa_write_lock(s):
        state = load_qa(s)
        s.find(qa_defects(state), defect_id, "QA defect")
        records = qa_deferrals(state)
        record = selected(records)
        details = {"by": by, "at": now(), "reason": reason}
        if args.action == "accept":
            if record is None or record != reviewed:
                raise SdlcError("The deferral changed during confirmation; inspect it again.")
            record["accepted"] = details
        else:
            if record is not None:
                raise SdlcError(f"A deferral already exists for {defect_id} on {build}.")
            records.append({"defect": defect_id, "build": build, **details})
            state["deferrals"] = records
        save_qa(s, state, f"qa-deferral-{args.action}", defect=defect_id, build=build, **details)
    print(f"{defect_id} for {build}: deferral {'accepted' if args.action == 'accept' else 'proposed'}; no lifecycle approval.")
    return 0


def qa_strict_checks(state: dict) -> dict[str, list[str]]:
    strict = state.get("strict", {})
    if not isinstance(strict, dict) or any(
        boundary not in QA_READINESS_BOUNDARIES or not isinstance(checks, list)
        or any(check not in QA_READINESS_CHECKS for check in checks)
        for boundary, checks in strict.items()
    ):
        raise SdlcError(f"{QA_FILENAME} has an invalid strict readiness configuration.")
    return strict


def cmd_qa_strict(args) -> int:
    s = open_store(args)
    by = qa_nonblank(args.by, "--by")
    reason = qa_short_text(args.reason, "--reason", "reason")
    action = "ENABLE" if args.on else "DISABLE"
    confirm_human(f"{action} QA STRICT {args.boundary} {args.check}")
    with qa_write_lock(s):
        state = load_qa(s)
        strict = qa_strict_checks(state)
        checks = strict.setdefault(args.boundary, [])
        if (args.check in checks) == args.on:
            raise SdlcError(f"{args.check} is already {'enabled' if args.on else 'disabled'} for {args.boundary}.")
        if args.on:
            checks.append(args.check)
        else:
            checks.remove(args.check)
        state["strict"] = strict
        save_qa(
            s, state, "qa-strict", boundary=args.boundary, check=args.check, enabled=args.on,
            by=by, at=now(), reason=reason,
        )
    print(f"Strict {args.check} {'enabled' if args.on else 'disabled'} for {args.boundary} requests only.")
    return 0


def qa_readiness_scope(args) -> tuple[str | None, str | None, str | None]:
    build = qa_scope_label(args.qa_build, "--qa-build") if args.qa_build is not None else None
    environment = (
        qa_scope_label(args.qa_environment, "--qa-environment") if args.qa_environment is not None else None
    )
    plan = qa_nonblank(args.qa_plan, "--qa-plan").upper() if args.qa_plan is not None else None
    return build, environment, plan


def qa_readiness_summary(findings: list[tuple[str, str]], passed: str) -> tuple[str, str]:
    if not findings:
        return "pass", passed
    for status in ("fail", "unavailable", "skipped"):
        if any(result == status for result, _ in findings):
            return status, "; ".join(f"{label}={result}" for result, label in findings)
    raise SdlcError("Unexpected QA readiness finding.")


def qa_must_readiness(s: Store, state: dict, runs: list[dict]) -> tuple[str, str]:
    requirements = [requirement for requirement in qa_scoped_requirements(s) if requirement["priority"] == "must"]
    if not requirements:
        return "unavailable", "no active must requirements"
    records = qa_criteria(state)
    cases = qa_cases(state)
    quarantined = {item["case"] for item in qa_quarantines(state) if "resolved_at" not in item}
    latest = {
        case: run["result"] for run in runs if run["source"] == "manual" for case in run["cases"]
    }
    findings = []
    for requirement in requirements:
        criteria = qa_requirement_criteria(requirement)
        if not criteria:
            findings.append(("unavailable", requirement["id"]))
            continue
        registered = qa_active_criterion_ids(records, requirement["id"])
        for index, text in enumerate(criteria, 1):
            criterion = registered.get(text)
            if criterion is None:
                findings.append(("unavailable", f"{requirement['id']} criterion {index} (unregistered)"))
                continue
            outcomes = {
                latest.get(case["id"]) for case in cases if case["coverage"] == "full"
                and criterion in case["criteria"] and case["id"] not in quarantined
            }
            if "failed" in outcomes:
                findings.append(("fail", criterion))
            elif "passed" not in outcomes:
                status = "skipped" if outcomes == {"skipped"} else "unavailable"
                findings.append((status, criterion))
    return qa_readiness_summary(findings, "must criteria have scoped manual pass evidence for full-coverage cases")


def qa_readiness_check(
    s: Store, state: dict, check: str, build: str | None, environment: str | None, plan_id: str | None,
) -> tuple[str, str]:
    if check == "open-severe-defects":
        open_defects = [
            defect["id"] for defect in qa_defects(state) if defect["severity"] in ("critical", "high")
            and defect["status"] not in ("verified", "closed")
        ]
        return ("fail", ", ".join(open_defects)) if open_defects else ("pass", "no recorded open critical/high defects")
    if check == "quarantine-review":
        at = qa_metrics_at(now(), "Current time")
        pending = [item for item in qa_quarantines(state) if "resolved_at" not in item]
        expired = [item["id"] for item in pending if qa_metrics_day(item["until"], "Quarantine expiry") <= at]
        details = f"{len(pending)} unresolved; {len(expired)} expired"
        return ("fail", f"{details}: {', '.join(expired)}") if expired else ("pass", details)
    if build is None or environment is None:
        return "unavailable", "supply --qa-build and --qa-environment"
    if check == "unverified-fixes":
        unverified = [
            defect["id"] for defect in qa_defects(state)
            if defect.get("fixed_build") == build and defect["environment"] == environment
            and (
                defect["status"] not in ("verified", "closed")
                or next((
                    entry["build"] for entry in reversed(defect["history"]) if entry["status"] == "verified"
                ), None) != build
            )
        ]
        return ("fail", ", ".join(unverified)) if unverified else ("pass", "no recorded unverified fixes in scope")
    if check == "deferred-defects":
        defects = {item["id"] for item in qa_defects(state) if item["environment"] == environment}
        records = [
            item for item in qa_deferrals(state) if item["build"] == build and item["defect"] in defects
        ]
        pending = [item["defect"] for item in records if "accepted" not in item]
        if pending:
            return "fail", "awaiting named human acceptance: " + ", ".join(pending)
        if records:
            try:
                decisions = [
                    event for event in s.history()
                    if isinstance(event, dict) and event.get("event") == "qa-deferral-accept"
                ]
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise SdlcError(f"Unable to read deferral acceptance history: {exc}") from exc
            missing = [
                item["defect"] for item in records
                if {"event": "qa-deferral-accept", "defect": item["defect"], "build": build,
                    **item["accepted"]} not in decisions
            ]
            if missing:
                return "unavailable", "missing matching human decision history: " + ", ".join(missing)
        return "pass", f"{len(records)} recorded deferrals; all accepted for {build}"
    runs = [run for run in qa_runs(state) if run["build"] == build and run["environment"] == environment]
    if check == "must-criteria":
        return qa_must_readiness(s, state, runs)
    if check == "regression":
        if plan_id is None:
            return "unavailable", "supply --qa-plan for the release-candidate regression scope"
        plan = s.find(qa_regression_plans(state), plan_id, "QA regression plan")
        if plan["build"] != build or plan["environment"] != environment:
            return "unavailable", f"{plan_id} does not match the candidate build and environment"
        quarantined = {item["case"] for item in qa_quarantines(state) if "resolved_at" not in item}
        findings = [("unavailable", case) for case in sorted(quarantined.intersection(plan["cases"]))]
        latest = qa_regression_suite_runs(plan, runs)
        for suite in plan["suites"]:
            run = latest.get(suite)
            if run is None:
                findings.append(("unavailable", f"{suite} (unrun)"))
            elif run["result"] != "passed":
                result = {"failed": "fail", "skipped": "skipped"}.get(run["result"], "unavailable")
                findings.append((result, f"{suite} ({run['result']}, {run['id']})"))
        return qa_readiness_summary(findings, f"suite evidence passed for {plan_id} ({plan['tier']})")
    raise SdlcError(f"Unknown QA readiness check: {check}")


def cmd_qa_readiness(args) -> int:
    s = open_store(args)
    state = load_qa(s)
    scope = qa_readiness_scope(args)
    checks = [args.check] if args.check is not None else QA_READINESS_CHECKS
    if args.skip is not None:
        if args.by is None:
            raise SdlcError("--by is required to audit a skipped readiness check.")
        if args.skip not in checks:
            raise SdlcError("--skip must name the selected readiness check.")
        build, environment, plan = scope
        qa_record_skip(
            s, f"readiness {args.skip} ({build or '-'} / {environment or '-'} / {plan or '-'})",
            qa_nonblank(args.by, "--by"),
            qa_short_text(args.reason, "--reason", "reason") if args.reason is not None else None,
        )
    print("QA readiness (on demand; no lifecycle approval)")
    for check in checks:
        status, details = ("skipped", "recorded skip; run the check later") if check == args.skip else (
            qa_readiness_check(s, state, check, *scope)
        )
        print(f"  {check}: {status} - {details}")
    return 0


def qa_unavailable_request_settings(s: Store, boundary: str, error: SdlcError) -> None:
    enabled = False
    selected: set[str] = set()
    try:
        history = s.history()
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        print(f"[warning] QA settings and strict decision history unavailable: {error}; {exc}", file=sys.stderr)
        return
    for event in history:
        if not isinstance(event, dict):
            continue
        if event.get("event") in ("qa-enable", "qa-disable"):
            enabled = event["event"] == "qa-enable"
        elif event.get("event") == "qa-strict" and event.get("boundary") == boundary:
            check = event.get("check")
            if check in QA_READINESS_CHECKS:
                if event.get("enabled") is True:
                    selected.add(check)
                elif event.get("enabled") is False:
                    selected.discard(check)
    if enabled and selected:
        raise SdlcError(
            f"Selected strict QA checks for {boundary} cannot be evaluated ({', '.join(sorted(selected))}): "
            f"{error} Inspect `qa status` and restore valid QA settings before requesting {boundary}."
        ) from error
    print(f"[warning] Optional QA settings unavailable: {error}", file=sys.stderr)


def qa_request_checks(s: Store, args, boundary: str) -> None:
    try:
        state = read_qa_state(s)
    except SdlcError as exc:
        qa_unavailable_request_settings(s, boundary, exc)
        return
    if not state["enabled"]:
        return
    try:
        strict = qa_strict_checks(state).get(boundary, [])
    except SdlcError as exc:
        qa_unavailable_request_settings(s, boundary, exc)
        return
    if args.skip_qa:
        if strict:
            raise SdlcError(
                f"Cannot skip selected strict QA checks for {boundary}: {', '.join(strict)}. "
                "Run `qa readiness` or have the owner disable the individual check for this boundary."
            )
        if args.qa_by is None:
            raise SdlcError("--qa-by is required to audit --skip-qa.")
        qa_record_skip(s, f"{boundary} readiness", qa_nonblank(args.qa_by, "--qa-by"), None)
        print(f"QA readiness skipped for this {boundary} request; not a pass.")
        return
    scope = qa_readiness_scope(args)
    failed = []
    for check in QA_READINESS_CHECKS:
        try:
            status, details = qa_readiness_check(s, state, check, *scope)
        except SdlcError as exc:
            status, details = "unavailable", str(exc)
        if status != "pass":
            message = f"{check}: {status} ({details})"
            print(f"[warning] QA {message}", file=sys.stderr)
            if check in strict:
                failed.append(message)
    if failed:
        raise SdlcError(
            f"Selected strict QA checks refused the {boundary} request: {'; '.join(failed)}. "
            "Run `qa readiness` with the same scope and resolve the findings, or have the owner "
            "disable the individual check for this boundary."
        )


def qa_sessions(state: dict) -> list[dict]:
    sessions = state.get("sessions", [])
    if not isinstance(sessions, list):
        raise SdlcError(f"{QA_FILENAME} QA sessions must be a list.")
    ids = set()
    for index, session in enumerate(sessions, 1):
        if (
            not isinstance(session, dict)
            or session.get("kind") not in ("uat", "explore")
            or any(
                not isinstance(session.get(key), str) or not session[key].strip()
                for key in ("id", "by", "at", "build", "environment")
            )
            or not re.fullmatch(rf"{QA_SESSION_PREFIX[session['kind']]}-\d{{3,}}", session["id"])
            or session["id"] in ids
            or any(not QA_SCOPE_LABEL.fullmatch(session[key]) for key in ("build", "environment"))
            or not isinstance(session.get("history"), list)
        ):
            raise SdlcError(f"{QA_FILENAME} QA session {index} is invalid.")
        if session["kind"] == "uat":
            if (
                any(
                    not isinstance(session.get(key), str) or not session[key].strip()
                    for key in ("scope", "expected")
                )
                or not isinstance(session.get("steps"), list)
                or not session["steps"]
                or any(not isinstance(step, str) or not step.strip() for step in session["steps"])
            ):
                raise SdlcError(f"{session['id']} has no valid UAT script.")
        elif (
            not isinstance(session.get("charter"), str) or not session["charter"].strip()
            or type(session.get("minutes")) is not int or session["minutes"] <= 0
        ):
            raise SdlcError(f"{session['id']} has no valid time-boxed charter.")
        for outcome in session["history"]:
            if (
                not isinstance(outcome, dict)
                or outcome.get("result") not in QA_SESSION_RESULTS[session["kind"]]
                or any(
                    not isinstance(outcome.get(key), str) or not outcome[key].strip()
                    for key in ("by", "at", "note")
                )
                or not isinstance(outcome.get("defects"), list)
                or any(
                    not isinstance(defect, str) or not re.fullmatch(r"DEF-\d{3,}", defect)
                    for defect in outcome["defects"]
                )
            ):
                raise SdlcError(f"{session['id']} has an invalid session outcome.")
        ids.add(session["id"])
    return sessions


def cmd_qa_session_plan(args) -> int:
    s = open_store(args)
    kind = args.session_kind
    by = qa_nonblank(args.by, "--by")
    build = qa_scope_label(args.build, "--build")
    environment = qa_scope_label(args.environment, "--environment")
    if kind == "uat":
        details = {
            "scope": qa_short_text(args.scope, "--scope", "business scope"),
            "steps": [qa_short_text(step, "--step", "script step") for step in args.step],
            "expected": qa_short_text(args.expected, "--expected", "expected outcome"),
        }
    else:
        if args.minutes <= 0:
            raise SdlcError("--minutes must be a positive number of minutes.")
        details = {"charter": qa_short_text(args.charter, "--charter", "charter"), "minutes": args.minutes}
    with qa_write_lock(s):
        state = load_qa(s)
        sessions = qa_sessions(state)
        session = {
            "id": next_id(sessions, QA_SESSION_PREFIX[kind]), "kind": kind, "by": by, "at": now(),
            "build": build, "environment": environment, "history": [], **details,
        }
        sessions.append(session)
        state["sessions"] = sessions
        save_qa(s, state, f"qa-{kind}-plan", id=session["id"], by=by, build=build, environment=environment)
    print(f"Planned {session['id']} (unrun; no lifecycle approval).")
    return 0


def cmd_qa_session_record(args) -> int:
    s = open_store(args)
    kind = args.session_kind
    by = qa_nonblank(args.by, "--by")
    note = qa_short_text(args.note, "--note", "outcome note")
    with qa_write_lock(s):
        state = load_qa(s)
        session = s.find(
            [item for item in qa_sessions(state) if item["kind"] == kind], args.id.upper(), "QA session"
        )
        defects = []
        if args.defect:
            records = qa_defects(state)
            defects = list(dict.fromkeys(
                s.find(records, qa_nonblank(ref, "--defect").upper(), "QA defect")["id"]
                for ref in args.defect
            ))
        outcome = {"result": args.result, "by": by, "at": now(), "note": note, "defects": defects}
        session["history"].append(outcome)
        save_qa(s, state, f"qa-{kind}-record", id=session["id"], **outcome)
    print(f"Recorded {session['id']}: {args.result} (manual declaration; no lifecycle approval).")
    return 0


def cmd_qa_session_list(args) -> int:
    s = open_store(args)
    kind = args.session_kind
    sessions = [session for session in qa_sessions(load_qa(s)) if session["kind"] == kind]
    if args.id is not None:
        sessions = [s.find(sessions, args.id.upper(), "QA session")]
    label = "UAT" if kind == "uat" else "Exploratory"
    print(f"{label} sessions: {len(sessions)} (manual records, not lifecycle approvals)")
    for session in sessions:
        history = session["history"]
        result = history[-1]["result"] if history else "unrun"
        print(f"{session['id']} [{result}] {session['build']} / {session['environment']} | by {session['by']!r}")
        if kind == "uat":
            print(f"  Business scope: {session['scope']!r}")
            for step in session["steps"]:
                print(f"  Step: {step!r}")
            print(f"  Expected: {session['expected']!r}")
        else:
            print(f"  Charter ({session['minutes']} minutes planned): {session['charter']!r}")
        for outcome in history:
            print(f"  {outcome['at']} {outcome['result']} by {outcome['by']!r}: {outcome['note']!r}")
            if outcome["defects"]:
                print(f"    Linked defects: {', '.join(outcome['defects'])}")
    return 0


def cmd_apicm_configure(args) -> int:
    s = open_store(args)
    apicm, _ = _load_apicm_modules()
    try:
        settings = apicm.configuration(s.project)
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    if args.action != "status":
        enabled = args.action == "enable"
        by = args.by.strip()
        if not by:
            raise SdlcError("Provide the human decision maker's name with --by.")
        if enabled == settings["enabled"]:
            raise SdlcError(f"APICM is already {'enabled' if enabled else 'disabled'}.")
        settings = {**settings, "enabled": enabled}
        details = {}
        if enabled:
            delegates = [name.strip() for name in args.delegate]
            if not all(delegates):
                raise SdlcError("Provide a non-empty name for each --delegate.")
            try:
                excluded_paths = apicm._configured_exclusions(args.exclude)
            except ValueError as exc:
                raise SdlcError(str(exc)) from exc
            settings.update(
                owner=by,
                delegates=list(dict.fromkeys(delegates)),
                excluded_paths=list(excluded_paths),
            )
        else:
            reason = args.reason.strip()
            if not reason:
                raise SdlcError("Provide a non-empty reason for disabling APICM with --reason.")
            details["reason"] = reason
        confirm_human("ENABLE APICM" if enabled else "DISABLE APICM")
        s.project["apicm"] = settings
        s._save("project.json", s.project)
        s.log(f"apicm-{args.action}", by=by, **details)
    print(f"APICM: {'enabled' if settings['enabled'] else 'disabled'}")
    return 0


def _load_apicm_modules() -> tuple[ModuleType, ModuleType]:
    try:
        apicm = importlib.import_module("apicm")
        apicm_index = importlib.import_module("apicm_index")
    except ModuleNotFoundError as exc:
        if exc.name not in {"apicm", "apicm_index"}:
            raise
        raise SdlcError(
            "APICM support files are missing; update or reinstall the framework."
        ) from exc
    return apicm, apicm_index


def _require_apicm_enabled(
    s: Store,
) -> tuple[dict, ModuleType, ModuleType]:
    apicm, apicm_index = _load_apicm_modules()
    try:
        settings = apicm.configuration(s.project)
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    if not settings["enabled"]:
        raise SdlcError(
            "APICM is disabled. A product owner must enable it before discovery, "
            "context retrieval, reporting, or refresh."
        )
    return settings, apicm, apicm_index


def apicm_lifecycle_summary(s: Store) -> dict | None:
    configuration = s.project.get("apicm")
    if not isinstance(configuration, dict) or configuration.get("enabled") is not True:
        return None
    try:
        settings, _, apicm_index = _require_apicm_enabled(s)
        records_path = validate_repo_relative_path(
            s.root, "docs/product-knowledge/records", "APICM records path"
        )
        report = apicm_index.freshness_report(
            s.root,
            Path(records_path),
            settings["excluded_paths"],
            active_apicm_requirements(s.requirements),
        )
    except (SdlcError, ValueError, OSError) as exc:
        return {"status": "unavailable", "detail": str(exc)}
    return {
        "status": "available",
        "record_counts": report["record_counts"],
        "pending_proposals": report["pending_proposals"],
        "requirements_without_accepted_knowledge": len(
            report["active_requirements_without_accepted_knowledge"]
        ),
    }


def format_apicm_lifecycle_summary(summary: dict) -> str:
    if summary["status"] != "available":
        return (
            "APICM (informational): summary unavailable; "
            f"{summary.get('detail', 'local report did not complete')}. "
            "Run `python sdlc/tools/sdlc.py apicm report` to retry."
        )
    counts = summary["record_counts"]
    proposals = summary["pending_proposals"]
    kinds = ", ".join(
        f"{kind}={count}" for kind, count in proposals["by_kind"].items()
    ) or "none"
    return (
        "APICM (informational): "
        f"current={counts['current']}, invalid={counts['invalid']}; "
        f"pending={proposals['total']} ({kinds}); "
        "requirements without accepted knowledge="
        f"{summary['requirements_without_accepted_knowledge']}."
    )


def cmd_apicm_discover(args) -> int:
    s = open_store(args)
    settings, apicm, _ = _require_apicm_enabled(s)
    try:
        relative_path = (
            "." if args.path == "." else
            validate_repo_relative_path(s.root, args.path, "APICM discovery path")
        )
        result = apicm.discover(s.root, relative_path, settings["excluded_paths"])
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    print(json.dumps(result, indent=2))
    return 0


def cmd_apicm_context(args) -> int:
    s = open_store(args)
    settings, apicm, apicm_index = _require_apicm_enabled(s)
    budget = args.budget if args.budget is not None else apicm.DEFAULT_CONTEXT_BUDGET
    try:
        relative_path = (
            "." if args.path == "." else
            validate_repo_relative_path(s.root, args.path, "APICM discovery path")
        )
        apicm.validate_context_request(args.task, budget)
        cache = apicm_index.cache_path(s.root)
        fallback_warnings = []
        if cache.is_file():
            try:
                result = apicm_index.retrieve_context(
                    s.root,
                    args.task,
                    budget=budget,
                    excluded_paths=settings["excluded_paths"],
                )
            except ValueError as exc:
                fallback_warnings.append(
                    f"Accepted-record retrieval is unavailable: {exc}"
                )
            else:
                if result["records"] or result["omissions"]["records"]:
                    print(json.dumps(result, indent=2))
                    return 0
                fallback_warnings.extend(result["warnings"])
                fallback_warnings.append(
                    "No current accepted record matched; returning path-only context."
                )
        else:
            fallback_warnings.append(
                "The accepted-record index is unavailable; run `apicm refresh` after "
                "adding accepted records. Returning path-only context."
            )
        inventory = apicm.discover(s.root, relative_path, settings["excluded_paths"])
        result = apicm.context_for_task(args.task, inventory, budget)
        result["mode"] = "path-only-fallback"
        result["warnings"] = list(dict.fromkeys(fallback_warnings + result["warnings"]))
        if not result["references"]:
            result["warnings"].append("No matching repository paths were found.")
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    print(json.dumps(result, indent=2))
    return 0


def cmd_apicm_validate(args) -> int:
    s = open_store(args)
    _, apicm, _ = _require_apicm_enabled(s)
    try:
        relative = validate_repo_relative_path(s.root, args.path, "APICM records path")
        errors = apicm.validate_records(s.root, Path(relative))
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    if errors:
        raise SdlcError("APICM record validation failed:\n- " + "\n- ".join(errors))
    files = sorted(
        path.name for path in (s.root / relative).iterdir()
        if path.suffix.casefold() == ".json" and not path.is_symlink() and path.is_file()
    )
    print(json.dumps({"valid": True, "record_count": len(files), "files": files}, indent=2))
    return 0


def cmd_apicm_refresh(args) -> int:
    s = open_store(args)
    settings, _, apicm_index = _require_apicm_enabled(s)
    try:
        relative = validate_repo_relative_path(s.root, args.path, "APICM records path")
        result = apicm_index.refresh_index(
            s.root, Path(relative), settings["excluded_paths"],
            force_fallback=args.force_fallback,
            propose_invalidations=True,
            track_uncovered=True,
            active_requirements=active_apicm_requirement_records(s.requirements),
        )
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    print(json.dumps(result, indent=2))
    return 0


def active_apicm_requirement_records(requirements: list[dict]) -> list[dict]:
    return [
        requirement
        for requirement in requirements
        if requirement.get("status") == "baselined"
        and effective_requirement_maturity(requirement) == "agreed"
        and not (
            requirement.get("deferral_reason")
            and requirement.get("target_release")
        )
    ]


def active_apicm_requirements(requirements: list[dict]) -> list[dict]:
    return [
        {"id": requirement["id"], "title": requirement["title"]}
        for requirement in active_apicm_requirement_records(requirements)
    ]


def cmd_apicm_report(args) -> int:
    s = open_store(args)
    settings, _, apicm_index = _require_apicm_enabled(s)
    try:
        relative = validate_repo_relative_path(
            s.root, "docs/product-knowledge/records", "APICM records path"
        )
        result = apicm_index.freshness_report(
            s.root,
            Path(relative),
            settings["excluded_paths"],
            active_apicm_requirements(s.requirements),
        )
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    print(json.dumps(result, indent=2))
    return 0


def cmd_apicm_impact(args) -> int:
    s = open_store(args)
    settings, _, apicm_index = _require_apicm_enabled(s)
    task = s.find(s.tasks, args.task, "task")
    try:
        result = apicm_index.impact_candidates(
            s.root, task["title"], settings["excluded_paths"]
        )
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    result["task"] = {"id": task["id"], "title": task["title"]}
    print(json.dumps(result, indent=2))
    return 0


def cmd_apicm_proposal(args) -> int:
    s = open_store(args)
    settings, _, apicm_index = _require_apicm_enabled(s)
    try:
        if args.action == "list":
            proposals = apicm_index.list_proposals(s.root, args.status)
            result = (
                {
                    "proposals": proposals,
                    "summary": apicm_index.proposal_summary(proposals),
                }
                if args.status == "pending" else proposals
            )
        elif args.action == "show":
            result = apicm_index.show_proposal(s.root, args.id)
        elif args.action == "review-batch":
            reviewer = args.by.strip()
            preview = apicm_index.prepare_citation_batch(
                s.root,
                settings,
                reviewer,
                args.exclude,
                settings["excluded_paths"],
            )
            print("Citation-refresh batch preview:")
            print(json.dumps(preview, indent=2))
            if not preview["included_ids"]:
                return 0
            confirm_human(f"ACCEPT APICM CITATION BATCH {preview['batch_id']}")
            result = apicm_index.apply_citation_batch(
                s.root,
                settings,
                reviewer,
                preview,
                settings["excluded_paths"],
            )
            print("Citation-refresh batch result:")
            print(json.dumps(result, indent=2))
            return 0
        elif args.action == "defer":
            by = args.by.strip()
            owner = settings.get("owner")
            delegates = settings.get("delegates", [])
            if (
                not by
                or not isinstance(owner, str)
                or not owner.strip()
                or not isinstance(delegates, list)
                or any(not isinstance(name, str) or not name.strip() for name in delegates)
                or by not in [owner, *delegates]
            ):
                raise SdlcError("APICM proposal deferral requires the configured owner or a delegate.")
            proposal = apicm_index.show_proposal(s.root, args.id)
            if proposal["status"] != "pending":
                raise ValueError(
                    f"Only pending APICM proposals can be deferred; found {proposal['status']}."
                )
            reason = args.reason.strip()
            if not reason or len(reason) > 2000:
                raise SdlcError(
                    "APICM proposal deferral requires a rationale of 1 to 2000 characters."
                )
            confirm_human(f"DEFER APICM PROPOSAL {args.id}")
            result = apicm_index.defer_proposal(
                s.root, args.id, by, reason, settings
            )
        elif args.action in {"create", "repair"}:
            by = args.by.strip()
            owner = settings.get("owner")
            delegates = settings.get("delegates", [])
            if (
                not by
                or not isinstance(owner, str)
                or not owner.strip()
                or not isinstance(delegates, list)
                or any(not isinstance(name, str) or not name.strip() for name in delegates)
                or by not in [owner, *delegates]
            ):
                raise SdlcError("APICM proposal authoring requires the configured owner or a delegate.")
            if args.action == "create":
                result = apicm_index.create_record_proposal(
                    s.root,
                    args.record,
                    by,
                    settings,
                    settings["excluded_paths"],
                )
            else:
                result = apicm_index.create_repair_proposal(
                    s.root,
                    args.id,
                    args.record,
                    by,
                    settings,
                    settings["excluded_paths"],
                )
        else:
            by = args.by.strip()
            owner = settings.get("owner")
            delegates = settings.get("delegates", [])
            if (
                not by
                or not isinstance(owner, str)
                or not owner.strip()
                or not isinstance(delegates, list)
                or any(not isinstance(name, str) or not name.strip() for name in delegates)
                or by not in [owner, *delegates]
            ):
                raise SdlcError("APICM proposal review requires the configured owner or a delegate.")
            proposal = apicm_index.show_proposal(s.root, args.id)
            if proposal["status"] not in {"pending", "accepting"}:
                raise ValueError(f"APICM proposal {args.id} is already {proposal['status']}.")
            if args.action == "reject" and proposal["status"] != "pending":
                raise ValueError("An APICM proposal acceptance already started and cannot be rejected.")
            if (
                proposal["status"] == "accepting"
                and (proposal.get("review") or {}).get("reviewer") != by
            ):
                raise ValueError("Only the named reviewer can resume this APICM proposal acceptance.")
            confirm_human(f"{args.action.upper()} APICM PROPOSAL {args.id}")
            result = apicm_index.review_proposal(
                s.root,
                args.id,
                args.action,
                by,
                settings,
                note=getattr(args, "note", "") or "",
            )
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    print(json.dumps(result, indent=2))
    return 0


def cmd_status(args) -> int:
    s = open_store(args)
    p = s.project
    synthetic_project = p.get("synthetic_fixture") is True
    suffix = " (synthetic sample fixture)" if synthetic_project else ""
    print(f"Project : {p['name']}{suffix}")
    print(f"Phase   : {p['phase']}")
    print(f"Mode    : {p.get('mode', 'greenfield')}")
    print(f"Sources : {', '.join(p['requirement_sources']) or '(none)'}")
    project_ref = p.get("github_project")
    print(f"GitHub Project: {project_ref if project_ref is not None else 'not configured'}")
    print("Gates   :")
    events = s.history()
    for gate_id in [*GATE_ORDER, *(["UX"] if "ux" in p else [])]:
        g = p["gates"][gate_id]
        if gate_has_synthetic_decision(gate_id, g, events):
            extra = f" (synthetic fixture decision, not a human approval; by {g.get('decided_by') or 'sample-fixture'})"
        else:
            extra = f" by {g['decided_by']} {g['decided_at']}" if g.get("decided_by") else ""
        status = g["status"]
        if gate_id == "UX":
            ux = p["ux"]
            extra += f" ({ux['level']}; surfaces: {', '.join(ux['surfaces'])})"
            if status == "approved" and not s.approved("UX"):
                status = "stale (request UX for the current G1 baseline)"
        print(f"  {gate_id} {GATES[gate_id][0]:<36} {status}{extra}")
    if warning := ux_classification_warning(s):
        print(f"WARNING {warning}")

    def counts(items, key):
        out: dict[str, int] = {}
        for it in items:
            out[it[key]] = out.get(it[key], 0) + 1
        return ", ".join(f"{k}={v}" for k, v in sorted(out.items())) or "none"

    print(f"Reqs    : {len(s.requirements)} ({counts(s.requirements, 'status')})")
    print(f"Tasks   : {len(s.tasks)} ({counts(s.tasks, 'status')})")
    print(f"Deploys : {len(p['deployments'])} ({counts(p['deployments'], 'status')})")
    print(f"Next    : {next_step(s)}")
    apicm_summary = apicm_lifecycle_summary(s)
    if apicm_summary is not None:
        print(format_apicm_lifecycle_summary(apicm_summary))
    return 0


# ---------------------------------------------------------------------- phase

def cmd_phase(args) -> int:
    s = open_store(args)
    phase = args.phase
    gate_id = PHASE_GATE.get(phase)
    if gate_id:
        require_requirements_approval(s, f"enter '{phase}'")
    if gate_id and not s.approved(gate_id):
        raise SdlcError(f"Cannot enter '{phase}': gate {gate_id} ({GATES[gate_id][0]}) is not approved.")
    old = s.project["phase"]
    s.project["phase"] = phase
    s.save_all()
    s.log("phase", old=old, new=phase)
    print(f"Phase: {old} -> {phase}")
    return 0


# ---------------------------------------------------------------------- gates

def artifact_bytes(s: Store, artifact: str) -> bytes:
    requested = Path(artifact)
    if not requested.is_absolute():
        requested = s.map_project_path(requested)
    relative = s.rel(artifact)
    if requested.as_posix() != relative:
        raise SdlcError(f"Artifact no longer resolves to its reviewed path: {artifact}")
    path = s.root / relative
    if not path.is_file():
        raise SdlcError(f"Artifact must be a regular file: {artifact}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise SdlcError(f"Cannot read artifact {artifact}: {exc}") from exc


def artifact_digest(content: bytes, artifact: str) -> str:
    try:
        normalized = content.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    except UnicodeError as exc:
        raise SdlcError(f"Artifact must be UTF-8: {artifact}") from exc
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def verify_gate_artifacts(s: Store, gate_id: str, gate: dict) -> dict[str, bytes]:
    artifacts = gate.get("artifacts", [])
    hashes = gate.get("artifact_hashes")
    if not artifacts or not isinstance(hashes, dict) or set(hashes) != set(artifacts):
        raise SdlcError(f"{gate_id} has no complete artifact hashes. Request {gate_id} again.")
    contents = {}
    for artifact in artifacts:
        try:
            content = artifact_bytes(s, artifact)
            digest = artifact_digest(content, artifact)
        except SdlcError as exc:
            raise SdlcError(f"{gate_id}: {exc} Request {gate_id} again.") from exc
        if digest != hashes[artifact]:
            raise SdlcError(f"{gate_id} artifact changed: {artifact}. Request {gate_id} again.")
        contents[artifact] = content
    return contents


def autonomy_eligibility_path(s: Store) -> str:
    return s.docs_relative("plan", AUTONOMY_ELIGIBILITY_FILENAME)


def validate_autonomy_eligibility(
    s: Store, content: bytes, require_planned: bool = True
) -> dict:
    try:
        policy = json.loads(content.decode("utf-8"))
    except (UnicodeError, ValueError) as exc:
        raise SdlcError("Autonomy eligibility artifact must be valid UTF-8 JSON.") from exc
    if (
        not isinstance(policy, dict)
        or set(policy) != {"version", "tasks"}
        or type(policy["version"]) is not int
        or policy["version"] != AUTONOMY_ELIGIBILITY_POLICY_VERSION
        or not isinstance(policy["tasks"], list)
    ):
        raise SdlcError(
            "Autonomy eligibility artifact must contain only version: 1 and a tasks array."
        )

    commands = {entry["name"]: entry for entry in load_verification_commands(s)}
    requirements = {item["id"]: item for item in s.requirements}
    tasks = {item["id"]: item for item in s.tasks}
    seen_task_ids = set()
    for entry in policy["tasks"]:
        if (
            not isinstance(entry, dict)
            or set(entry) != {"id", "type", "requirements", "allowed_paths", "required_checks"}
            or not isinstance(entry.get("id"), str)
            or not isinstance(entry.get("type"), str)
        ):
            raise SdlcError("Each autonomy eligibility task must have the exact version 1 fields.")
        task_id = entry["id"]
        if task_id in seen_task_ids:
            raise SdlcError(f"Autonomy eligibility lists {task_id} more than once.")
        seen_task_ids.add(task_id)
        task = tasks.get(task_id)
        if task is None:
            raise SdlcError(f"Autonomy eligibility references unknown task {task_id}.")
        if (
            entry["type"] not in AUTONOMY_ELIGIBLE_TASK_TYPES
            or task["type"] != entry["type"]
            or (require_planned and task.get("status") not in ("todo", "blocked"))
            or task.get("change_requests")
            or task.get("ui") is True
        ):
            raise SdlcError(
                f"{task_id} is not an eligible low-risk task type or has disallowed scope."
            )
        task_requirements = task.get("requirements", [])
        linked_requirements = entry["requirements"]
        if (
            not isinstance(task_requirements, list)
            or any(not isinstance(req_id, str) for req_id in task_requirements)
            or len(task_requirements) != len(set(task_requirements))
            or not isinstance(linked_requirements, list)
            or not linked_requirements
            or any(not isinstance(req_id, str) for req_id in linked_requirements)
            or len(linked_requirements) != len(set(linked_requirements))
            or set(linked_requirements) != set(task_requirements)
        ):
            raise SdlcError(f"{task_id} eligibility must match all of its requirement links.")
        for req_id in linked_requirements:
            requirement = requirements.get(req_id)
            if (
                requirement is None
                or requirement.get("status") != "baselined"
                or effective_requirement_maturity(requirement) != "agreed"
            ):
                raise SdlcError(
                    f"{task_id} eligibility requires every linked requirement to be agreed and baselined."
                )

        paths = entry["allowed_paths"]
        if (
            not isinstance(paths, list)
            or not paths
            or any(not isinstance(path, str) for path in paths)
            or len(paths) != len(set(paths))
        ):
            raise SdlcError(f"{task_id} eligibility needs unique repository-relative allowed paths.")
        components = set()
        for path in paths:
            pure_path = PurePosixPath(path)
            parts = path.split("/")
            lowered_parts = [part.casefold() for part in parts]
            path_tokens = {
                token for part in lowered_parts for token in re.split(r"[-_.]+", part)
            }
            if (
                not path
                or "\0" in path
                or "\\" in path
                or ":" in path
                or pure_path.is_absolute()
                or pure_path.as_posix() != path
                or any(part in ("", ".", "..") for part in parts)
                or any(char in path for char in "*?[]")
                or parts[0].casefold() in (".sdlc", ".git", ".github")
                or parts[-1].casefold() in {
                    "package.json", "package-lock.json", "npm-shrinkwrap.json",
                    "pnpm-lock.yaml", "yarn.lock", "requirements.txt", "pyproject.toml",
                    "poetry.lock", "pipfile", "pipfile.lock", "cargo.toml", "cargo.lock",
                    "go.mod", "go.sum", "gemfile", "gemfile.lock", "composer.json",
                    "composer.lock", "pom.xml", "build.gradle", "build.gradle.kts",
                    "gradle.lockfile",
                }
                or path_tokens.intersection(AUTONOMY_PROHIBITED_PATH_PARTS)
            ):
                raise SdlcError(f"{task_id} has a prohibited or invalid allowed path: {path!r}.")
            if len(parts) > 1:
                components.add("/".join(parts[:-1]).casefold())
        if len(components) > 1:
            raise SdlcError(f"{task_id} spans multiple path components.")

        checks = entry["required_checks"]
        if (
            not isinstance(checks, list)
            or not checks
            or any(not isinstance(name, str) for name in checks)
            or len(checks) != len(set(checks))
        ):
            raise SdlcError(f"{task_id} eligibility needs unique required verification checks.")
        for name in checks:
            command = commands.get(name)
            if command is None:
                raise SdlcError(f"{task_id} requires unknown verification command {name!r}.")
            if command.get("effects"):
                raise SdlcError(
                    f"{task_id} required check {name!r} has effects and cannot qualify for autonomous completion."
                )
    return policy


def autonomy_g3_binding(
    s: Store, artifact_hashes: dict[str, str], policy: dict
) -> dict:
    task_scope = [
        task_scope_projection(task)
        for task in sorted(s.tasks, key=lambda item: item["id"])
    ]
    snapshot = {
        "version": AUTONOMY_ELIGIBILITY_POLICY_VERSION,
        "artifact_hashes": dict(sorted(artifact_hashes.items())),
        "task_scope": task_scope,
        "requirements": sorted(s.requirements, key=lambda item: item["id"]),
        "verification_commands": load_verification_commands(s),
        "eligibility": policy,
    }
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode("utf-8")).hexdigest()
    return {"version": AUTONOMY_ELIGIBILITY_POLICY_VERSION, "sha256": digest}


def assert_autonomy_g3_binding(
    s: Store, gate: dict, contents: dict[str, bytes] | None = None
) -> dict | None:
    path = autonomy_eligibility_path(s)
    artifacts = gate.get("artifacts", [])
    hashes = gate.get("artifact_hashes", {})
    included = path in artifacts
    if (s.root / path).exists() and not included:
        raise SdlcError(
            f"G3 does not bind {path}; request G3 again before using Autonomous completion."
        )
    binding = gate.get("autonomy_binding")
    if not included:
        if binding is not None:
            raise SdlcError("G3 has an autonomy binding without its eligibility artifact.")
        return None
    if (
        not isinstance(binding, dict)
        or set(binding) != {"version", "sha256"}
        or type(binding.get("version")) is not int
        or binding["version"] != AUTONOMY_ELIGIBILITY_POLICY_VERSION
        or not isinstance(binding.get("sha256"), str)
        or not re.fullmatch(r"[0-9a-f]{64}", binding["sha256"])
    ):
        raise SdlcError("G3 has no valid autonomy binding; request G3 again.")
    if contents is None:
        contents = verify_gate_artifacts(s, "G3", gate)
    raw_policy = contents.get(path)
    if raw_policy is None:
        raise SdlcError(f"G3 eligibility artifact is missing from its verified content: {path}.")
    policy = validate_autonomy_eligibility(s, raw_policy, require_planned=False)
    current = autonomy_g3_binding(s, hashes, policy)
    if current != binding:
        raise SdlcError(
            "G3 autonomy criteria, task scope, requirements, or verification configuration changed; "
            "request owner reapproval."
        )
    return policy


def approved_autonomy_policy(s: Store) -> dict | None:
    gate = s.gate("G3")
    if gate.get("status") != "approved":
        raise SdlcError("A current human-approved G3 plan is required for autonomous completion.")
    reuse_gate_evidence(s, "G3", s.history())
    return assert_autonomy_g3_binding(s, gate)


def validate_autonomy_g3_audit(
    gate: dict, request: dict, decision: dict
) -> None:
    binding = gate.get("autonomy_binding")
    if request.get("autonomy_binding") != binding or decision.get("autonomy_binding") != binding:
        raise SdlcError("G3 autonomy binding does not match the request and approval history.")


def neutral_classification(cr: dict, events: list[dict]) -> dict | None:
    cr_id = cr["id"]
    decisions = [
        event for event in events
        if event.get("event") == "cr-classify" and event.get("id") == cr_id
    ]
    if "classification" not in cr and not decisions:
        return None
    decision = cr.get("classification")
    if (
        cr.get("status") not in ("approved", "baselined")
        or not isinstance(decision, dict)
        or decision.get("kind") != "requirement-neutral"
        or any(
            not isinstance(decision.get(key), str) or not decision[key].strip()
            for key in ("by", "at", "rationale")
        )
        or len(decisions) != 1
        or decisions[0].get("classification") != decision
        or decisions[0].get("requirements") != cr.get("requirements")
        or decisions[0].get("document_hash") != cr.get("document_hash")
    ):
        raise SdlcError(f"{cr_id} has invalid or ambiguous requirement-neutral classification evidence.")
    return decision


def baseline_change_request_issues(
    s: Store, baseline_id: str, manifest: dict, approval_event: dict, events: list[dict]
) -> list[str]:
    errors = []
    changes = manifest.get("change_requests", [])
    if not isinstance(changes, list) or any(
        not isinstance(change, dict) or not isinstance(change.get("id"), str)
        for change in changes
    ):
        return [f"{baseline_id} has invalid approved change-request links."]
    change_ids = [change["id"] for change in changes]
    if len(set(change_ids)) != len(change_ids):
        errors.append(f"{baseline_id} has duplicate approved change-request links.")
    approved_ids = approval_event.get("baselined_changes")
    if approved_ids is not None and approved_ids != change_ids:
        errors.append(f"{baseline_id} change-request links do not match G1 approval history.")

    artifacts = manifest.get("artifacts", {})
    if not isinstance(artifacts, dict):
        return [*errors, f"{baseline_id} has invalid snapshot artifact metadata."]
    if CR_ARTIFACT not in artifacts:
        if any("classification" in change for change in changes):
            errors.append(f"{baseline_id} classifies a change request without a CR register snapshot.")
        return errors

    cr_path = (
        f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}/files/{CR_ARTIFACT}"
    )
    try:
        snapshot_records = json.loads(artifact_bytes(s, cr_path))
    except (SdlcError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [*errors, f"{baseline_id} has invalid change-request snapshot data: {exc}"]
    if not isinstance(snapshot_records, list) or any(
        not isinstance(record, dict) or not isinstance(record.get("id"), str)
        for record in snapshot_records
    ):
        return [*errors, f"{baseline_id} has an invalid change-request register snapshot."]
    snapshots = {record["id"]: record for record in snapshot_records}
    if len(snapshots) != len(snapshot_records):
        errors.append(f"{baseline_id} has duplicate change requests in its register snapshot.")

    live_crs = {record.get("id"): record for record in s.change_requests}
    for change in changes:
        cr_id = change["id"]
        snapshot = snapshots.get(cr_id)
        if snapshot is None:
            errors.append(f"{baseline_id} is missing the snapshot for linked change request {cr_id}.")
            continue
        if any(change.get(field) != snapshot.get(field) for field in ("decided_by", "decided_at")):
            errors.append(f"{baseline_id} decision details for {cr_id} do not match its CR snapshot.")
        try:
            classification = neutral_classification(snapshot, events)
        except SdlcError as exc:
            errors.append(str(exc))
            continue
        if classification is None:
            if "classification" in change:
                errors.append(f"{baseline_id} has classification details for unclassified {cr_id}.")
        elif change.get("classification") != classification:
            errors.append(f"{baseline_id} classification for {cr_id} does not match its CR snapshot.")
        live_cr = live_crs.get(cr_id)
        if classification is not None and live_cr is not None:
            try:
                live_classification = neutral_classification(live_cr, events)
            except SdlcError as exc:
                errors.append(str(exc))
            else:
                if live_classification != classification:
                    errors.append(f"{cr_id} classification does not match its approved baseline snapshot.")
        if live_cr is not None and live_cr.get("status") == "baselined" and (
            live_cr.get("baseline") != baseline_id
        ):
            errors.append(f"{cr_id} baseline association does not match {baseline_id}.")
    return errors


def require_no_cr_revisions(s: Store, cr_id: str, events: list[dict]) -> None:
    if any(
        revision.get("cr") == cr_id
        for requirement in s.requirements for revision in requirement.get("history", [])
    ) or any(
        event.get("cr") == cr_id and "revision" in event
        for event in events
    ):
        raise SdlcError(f"{cr_id} has requirement revisions and cannot use the requirement-neutral route.")


def require_unchanged_cr_scope(s: Store, cr: dict, approved_register: list[dict]) -> None:
    scope = cr.get("requirements")
    if not isinstance(scope, list) or not scope or any(not isinstance(rid, str) for rid in scope):
        raise SdlcError(f"{cr['id']} needs a valid, non-empty requirement scope.")
    approved = {req["id"]: req for req in approved_register}
    live = {req["id"]: req for req in s.requirements}
    fields = ("title", "type", "priority", "acceptance", "deferral_reason", "target_release")
    for rid in scope:
        before, after = approved.get(rid), live.get(rid)
        if (
            before is None or after is None
            or (before["status"] == "removed") != (after["status"] == "removed")
            or any(before.get(field) != after.get(field) for field in fields)
        ):
            raise SdlcError(f"{cr['id']} requirement scope differs from the approved baseline at {rid}.")


def approved_register_for_neutral_cr(s: Store) -> list[dict]:
    if not (baseline_id := latest_baseline_id(s)):
        raise SdlcError("Requirement-neutral classification requires an existing approved G1 baseline.")
    return load_baseline(s, baseline_id)[1]


def changes_for_baseline(s: Store) -> list[dict]:
    applied: dict[str, set[str]] = {}
    for requirement in s.requirements:
        for revision in requirement.get("history", []):
            if cr_id := revision.get("cr"):
                applied.setdefault(cr_id, set()).add(requirement["id"])
    events = s.history()
    if issues := missing_change_records(s, events):
        raise SdlcError(issues[0])
    changes = []
    approved_register = None
    for cr in s.change_requests:
        ids = applied.get(cr["id"])
        if cr["status"] != "approved":
            continue
        classification = neutral_classification(cr, events)
        if not ids and classification is None:
            continue
        if issues := cr_audit_issues(cr, events):
            raise SdlcError(issues[0])
        if classification is not None:
            require_no_cr_revisions(s, cr["id"], events)
            if approved_register is None:
                approved_register = approved_register_for_neutral_cr(s)
            require_unchanged_cr_scope(s, cr, approved_register)
        else:
            missing = sorted(set(cr["requirements"]) - (ids or set()))
            if missing:
                raise SdlcError(f"{cr['id']} is partially applied; finish changes for {', '.join(missing)} before requesting G1.")
        changes.append(cr)
    return changes


def verify_cr_document(cr: dict, data: bytes) -> None:
    if artifact_digest(data, cr["document"]) != cr.get("document_hash"):
        raise SdlcError(f"{cr['id']} document changed after approval. Submit a new change request.")


def require_g1_scope_controls(s: Store) -> None:
    if issues := discussion_state_issues(s):
        raise SdlcError(issues[0])
    unresolved = []
    for requirement in s.requirements:
        if requirement.get("status") == "removed":
            continue
        deferred = all(
            isinstance(requirement.get(field), str) and requirement[field].strip()
            for field in ("deferral_reason", "target_release")
        )
        maturity = effective_requirement_maturity(requirement)
        if maturity not in REQ_MATURITIES:
            unresolved.append(requirement.get("id", "Unknown requirement"))
            continue
        if maturity == "agreed" and "maturity" in requirement:
            owners = requirement_owners(requirement)
            endorsements = requirement_endorsements(requirement)
            latest = {}
            for endorsement in endorsements:
                owner_key = endorsement["owner"].casefold()
                if owner_key in latest:
                    raise SdlcError(
                        f"{requirement['id']} has duplicate current endorsements for {endorsement['owner']}."
                    )
                latest[owner_key] = endorsement["decision"]
            if not owners or any(latest.get(owner.casefold()) != "endorsed" for owner in owners):
                unresolved.append(requirement.get("id", "Unknown requirement"))
                continue
        if maturity != "agreed" and not deferred:
            unresolved.append(requirement.get("id", "Unknown requirement"))
    if unresolved:
        raise SdlcError(
            "G1 requires every in-scope requirement to be agreed or explicitly deferred: "
            + ", ".join(unresolved)
        )
    questions, _ = discussion_records(s)
    blocking = [
        question["id"] for question in questions
        if question.get("status") == "open" and question.get("blocking") is True
    ]
    if blocking:
        raise SdlcError(
            "Open blocking questions prevent G1: " + ", ".join(blocking)
        )


def require_ux_for_g3(s: Store) -> None:
    if "ux" in s.project and not s.approved("UX"):
        raise SdlcError("UX must be approved for the current G1 baseline before G3.")


def capture_existing_code_commit(s: Store) -> str:
    try:
        repository = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=s.root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SdlcError(f"Cannot identify the Git repository for the brownfield baseline: {exc}") from exc
    if repository.returncode != 0:
        raise SdlcError("Brownfield G1 requires a Git repository with an existing commit.")
    if Path(repository.stdout.strip()).resolve() != s.root.resolve():
        raise SdlcError("Brownfield G1 must be requested from the Git repository root.")
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"],
            cwd=s.root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SdlcError(f"Cannot verify the Git worktree for the brownfield baseline: {exc}") from exc
    if status.returncode != 0:
        raise SdlcError("Cannot verify the Git worktree for the brownfield baseline.")
    if status.stdout.strip():
        raise SdlcError("Brownfield G1 requires a clean Git worktree; commit or resolve changes first.")
    try:
        head = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=s.root,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SdlcError(f"Cannot capture the Git commit for the brownfield baseline: {exc}") from exc
    commit = head.stdout.strip().lower()
    if head.returncode != 0 or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise SdlcError("Brownfield G1 requires an existing Git commit to record as the baseline.")
    return commit


def cmd_gate_request(args) -> int:
    s = open_store(args)
    gate_id = args.gate.upper()
    gate = s.gate(gate_id)
    earlier_gates = ("G1", "G2") if gate_id == "UX" else GATE_ORDER[:GATE_ORDER.index(gate_id)]
    for earlier in earlier_gates:
        if not s.approved(earlier):
            raise SdlcError(f"{earlier} must be approved before requesting {gate_id}.")
    request_details = {}
    if gate_id == "UX":
        require_requirements_approval(s, "request UX")
        request_details["requirements_baseline"] = s.gate("G1").get("baseline")
    if gate_id == "G3":
        require_ux_for_g3(s)
    if gate_id == "G1" and not [r for r in s.requirements if r["status"] != "removed"]:
        raise SdlcError("Register requirements (req add) before requesting G1.")
    if gate_id == "G3" and not s.tasks:
        raise SdlcError("Add planned tasks (task add) before requesting G3.")
    if gate_id == "G4":
        if documentation_enabled(s) and (missing := missing_documentation_outcomes(s)):
            raise SdlcError(documentation_outcome_message(missing))
        open_tasks = [t["id"] for t in s.tasks if t["status"] not in ("done", "cancelled")]
        if open_tasks:
            raise SdlcError("All tasks must be done or cancelled before G4. Open: " + ", ".join(open_tasks))
    if gate_id == "G1" and s.project.get("mode") == "brownfield":
        request_details["existing_code_commit"] = capture_existing_code_commit(s)
    if gate_id == "G1":
        effective_baseline = gate.get("effective_baseline")
        if gate.get("status") == "approved":
            effective_baseline = gate.get("baseline")
        if effective_baseline:
            if latest_baseline_id(s) != effective_baseline:
                raise SdlcError("G1 effective baseline does not match the latest approved snapshot.")
            request_details["effective_baseline"] = effective_baseline
    changes = changes_for_baseline(s) if gate_id == "G1" else []
    if gate_id == "G1":
        require_g1_scope_controls(s)
    sources = (
        [*args.artifact, REQUIREMENTS_ARTIFACT, *(cr["document"] for cr in changes)]
        if gate_id == "G1"
        else args.artifact
    )
    if gate_id == "G1" and (s.dir / DISCUSSION_FILENAME).is_file():
        sources.append(DISCUSSION_ARTIFACT)
    artifacts = list(dict.fromkeys(s.rel(a) for a in sources))
    if changes and s.project.get("mode") == "brownfield":
        srs = s.docs_relative("requirements", "srs.md")
        if srs not in artifacts:
            label = "revised " if any("classification" not in cr for cr in changes) else ""
            raise SdlcError(f"Include the {label}SRS with --artifact {srs} before requesting G1.")
    if gate_id == "UX":
        required_ux_artifacts = {s.rel(artifact) for artifact in UX_REQUIRED_ARTIFACTS}
        if missing := required_ux_artifacts.difference(artifacts):
            raise SdlcError("UX request must include: " + ", ".join(sorted(missing)))
        if not report_ux_check(s):
            raise SdlcError("UX request blocked by errors reported by `ux check`.")
        prototype = s.project_path("docs/ux/prototype")
        artifacts = list(dict.fromkeys([
            *artifacts,
            *(s.rel(str(path)) for path in sorted(prototype.rglob("*"))
              if path.is_file() and path.suffix.lower() in (".html", ".css")),
        ]))
    contents = {artifact: artifact_bytes(s, artifact) for artifact in artifacts}
    for cr in changes:
        verify_cr_document(cr, contents[cr["document"]])
    if gate_id == "G1" and CR_ARTIFACT not in contents:
        if not (s.root / CR_ARTIFACT).exists():
            s._save(CR_FILENAME, [])
        contents[CR_ARTIFACT] = artifact_bytes(s, CR_ARTIFACT)
        artifacts.append(CR_ARTIFACT)
    hashes = {artifact: artifact_digest(data, artifact) for artifact, data in contents.items()}
    if gate_id == "G3":
        eligibility_path = autonomy_eligibility_path(s)
        if (s.root / eligibility_path).exists() and eligibility_path not in contents:
            raise SdlcError(
                f"Include {eligibility_path} with --artifact when requesting G3; "
                "an unreviewed eligibility file cannot authorize autonomous completion."
            )
        if eligibility_path in contents:
            eligibility = validate_autonomy_eligibility(s, contents[eligibility_path])
            request_details["autonomy_binding"] = autonomy_g3_binding(s, hashes, eligibility)
    if gate_id == "G4":
        qa_request_checks(s, args, "g4")
    gate.clear()
    gate.update(
        status="pending", summary=args.summary, artifacts=artifacts, artifact_hashes=hashes,
        requested_at=now(), **request_details,
    )
    s._save("project.json", s.project)
    s.log("gate-request", gate=gate_id, artifacts=artifacts, artifact_hashes=hashes,
          summary=args.summary, **request_details)
    print(f"{gate_id} requested. A human must review {', '.join(artifacts)} and run:")
    print(f"  python sdlc/tools/sdlc.py gate approve {gate_id} --by <name>   (or gate reject)")
    return 0


def _decide(args, decision: str) -> int:
    s = open_store(args)
    gate_id = args.gate.upper()
    by = args.by.strip()
    if not by:
        raise SdlcError(f"{gate_id} requires a non-blank approver name (--by).")
    gate = s.gate(gate_id)
    if gate["status"] != "pending":
        raise SdlcError(f"{gate_id} is '{gate['status']}', not pending. Request it first.")
    if decision == "approve":
        verify_gate_artifacts(s, gate_id, gate)
    print(f"{gate_id} {GATES[gate_id][0]}: {gate.get('summary', '')}")
    print("Artifacts: " + ", ".join(gate.get("artifacts", [])))
    confirm_human(f"{decision.upper()} {gate_id}")
    s.load_all()
    current_gate = s.gate(gate_id)
    if current_gate != gate:
        raise SdlcError(f"{gate_id} request changed during confirmation. Review the current request again.")
    gate = current_gate
    decided_at = now()
    baseline = {}
    changes = []
    if gate_id == "UX":
        baseline["requirements_baseline"] = gate.get("requirements_baseline")
    if decision == "approve":
        if gate_id == "G3":
            require_ux_for_g3(s)
        if gate_id == "UX" and (
            not s.approved("G1") or not s.approved("G2")
            or gate.get("requirements_baseline") != s.gate("G1").get("baseline")
        ):
            raise SdlcError("UX must be requested again after G1 and G2 are approved for the current baseline.")
        contents = verify_gate_artifacts(s, gate_id, gate)
        if gate_id == "G3":
            assert_autonomy_g3_binding(s, gate, contents)
        if gate_id == "G1":
            require_g1_scope_controls(s)
            if s.project.get("mode") == "brownfield" and not re.fullmatch(
                r"(?:[0-9a-f]{40}|[0-9a-f]{64})",
                gate.get("existing_code_commit", ""),
            ):
                raise SdlcError("Brownfield G1 request has no valid existing-code commit SHA. Request G1 again.")
            if REQUIREMENTS_ARTIFACT not in contents or CR_ARTIFACT not in contents:
                raise SdlcError("G1 request does not include the requirements and CR registers. Request G1 again.")
            if json.loads(contents[REQUIREMENTS_ARTIFACT]) != s.requirements:
                raise SdlcError("G1 requirements changed while being read. Request G1 again.")
            if json.loads(contents[CR_ARTIFACT]) != s.change_requests:
                raise SdlcError("G1 change requests changed while being read. Request G1 again.")
            if (s.dir / DISCUSSION_FILENAME).is_file() and DISCUSSION_ARTIFACT not in contents:
                raise SdlcError(
                    "Requirement discussions were added after G1 was requested. Request G1 again."
                )
            if DISCUSSION_ARTIFACT in contents and json.loads(contents[DISCUSSION_ARTIFACT]) != s.discussions:
                raise SdlcError("G1 requirement discussions changed while being read. Request G1 again.")
            changes = changes_for_baseline(s)
            for cr in changes:
                if cr["document"] not in contents:
                    raise SdlcError(f"G1 request does not include {cr['id']}. Request G1 again.")
                verify_cr_document(cr, contents[cr["document"]])
            baseline = snapshot_baseline(s, gate, contents, by, decided_at, changes)
    gate.update(
        status="approved" if decision == "approve" else "rejected",
        decided_by=by,
        decided_at=decided_at,
        note=args.note or "",
        **baseline,
    )
    if decision == "approve" and gate_id == "G1":
        for r in s.requirements:
            if r["status"] in ("draft", "change-pending"):
                r["status"] = "baselined"
        s._save("requirements.json", s.requirements)
        if changes:
            for cr in changes:
                cr.update(status="baselined", baseline=baseline["baseline"])
            s._save(CR_FILENAME, s.change_requests)
        gate.pop("effective_baseline", None)
    s._save("project.json", s.project)
    s.log(f"gate-{decision}", gate=gate_id, by=by, note=args.note or "", at=decided_at,
          artifact_hashes=gate.get("artifact_hashes"),
          autonomy_binding=gate.get("autonomy_binding"), **baseline)
    print(f"{gate_id} {gate['status']} by {by}.")
    return 0


def cmd_gate_approve(args) -> int:
    return _decide(args, "approve")


def cmd_gate_reject(args) -> int:
    return _decide(args, "reject")


def cmd_gate_check(args) -> int:
    s = open_store(args)
    gate_id = args.gate.upper()
    status = s.gate(gate_id)["status"]
    if gate_id == "UX" and status == "approved" and not s.approved("UX"):
        status = "stale"
    if gate_id == "G3" and status == "approved":
        gate = s.gate(gate_id)
        path = autonomy_eligibility_path(s)
        if (s.root / path).exists() or gate.get("autonomy_binding") is not None:
            try:
                reuse_gate_evidence(s, "G3", s.history())
            except SdlcError as exc:
                status = "stale"
                print(f"G3 autonomy eligibility: {exc}")
    print(f"{gate_id}: {status}")
    return 0 if status == "approved" else 1


def gate_evidence_tracker_snapshot(s: Store) -> dict:
    gate_ids = [*GATE_ORDER]
    if "ux" in s.project:
        gate_ids.append("UX")
    return {
        "project": {
            "name": s.project.get("name"),
            "mode": s.project.get("mode"),
            "phase": s.project.get("phase"),
        },
        "requirements": [
            {
                "id": item.get("id"),
                "title": item.get("title"),
                "priority": item.get("priority"),
                "status": item.get("status"),
                "maturity": item.get("maturity"),
            }
            for item in sorted(s.requirements, key=lambda record: record.get("id", ""))
        ],
        "tasks": [
            {
                "id": item.get("id"),
                "title": item.get("title"),
                "type": item.get("type"),
                "status": item.get("status"),
                "requirements": sorted(item.get("requirements", [])),
                "milestone": item.get("milestone"),
            }
            for item in sorted(s.tasks, key=lambda record: record.get("id", ""))
        ],
        "change_requests": [
            {
                "id": item.get("id"),
                "status": item.get("status"),
                "requirements": sorted(item.get("requirements", [])),
            }
            for item in sorted(s.change_requests, key=lambda record: record.get("id", ""))
        ],
        "milestones": [
            {
                "id": item.get("id"),
                "title": item.get("title", item.get("name")),
                "status": item.get("status"),
            }
            for item in sorted(s.milestones, key=lambda record: record.get("id", ""))
        ],
        "gates": [
            {
                "id": gate_id,
                "status": s.gate(gate_id).get("status"),
                "baseline": s.gate(gate_id).get("baseline"),
            }
            for gate_id in gate_ids
        ],
        "deployments": [
            {
                "id": item.get("id"),
                "status": deployment_status_label(item),
                "environment": item.get("env"),
                "version": item.get("version"),
                "baseline": item.get("baseline_id"),
            }
            for item in sorted(
                s.project.get("deployments", []), key=lambda record: record.get("id", "")
            )
        ],
    }


def gate_evidence_artifacts(s: Store) -> list[dict]:
    records = []
    gate_ids = [*GATE_ORDER]
    if "ux" in s.project:
        gate_ids.append("UX")
    for gate_id in gate_ids:
        gate = s.gate(gate_id)
        paths = gate.get("artifacts", [])
        hashes = gate.get("artifact_hashes", {})
        paths = paths if isinstance(paths, list) else []
        hashes = hashes if isinstance(hashes, dict) else {}
        artifacts = {
            artifact for artifact in paths + list(hashes)
            if isinstance(artifact, str)
        }
        for artifact in sorted(artifacts):
            expected = hashes.get(artifact)
            current = None
            status = "unsupported"
            try:
                path = s.project_path(artifact)
                refuse_symlink_components(s.root, path, "Gate evidence artifact")
                content = artifact_bytes(s, artifact)
            except SdlcError:
                try:
                    path = s.project_path(artifact)
                except SdlcError:
                    status = "unsupported"
                else:
                    status = "missing" if not path.exists() else "unsupported"
            else:
                try:
                    current = artifact_digest(content, artifact)
                except SdlcError:
                    status = "unsupported"
                else:
                    if expected is None:
                        status = "missing"
                    elif not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
                        status = "unsupported"
                    else:
                        status = "current" if expected == current else "stale"
            records.append({
                "gate": gate_id,
                "gate_status": gate.get("status", "unknown"),
                "path": artifact,
                "expected_sha256": expected,
                "current_sha256": current,
                "status": status,
            })
    return records


def gate_evidence_verification_status(s: Store, evidence: dict) -> str:
    if evidence.get("result") == "skipped":
        return "skipped"
    if evidence.get("result") == "unsupported":
        return "unsupported"
    return verification_result_freshness(s, evidence)


def gate_evidence_verification(s: Store) -> list[dict]:
    try:
        commands = load_verification_commands(s)
    except SdlcError as exc:
        return [{
            "name": "verification registry",
            "stage": "release",
            "status": "unsupported",
            "detail": str(exc),
        }]

    events = [
        event for event in s.history()
        if event.get("event") == "verification-run" and isinstance(event.get("name"), str)
    ]
    configured_names = {command["name"] for command in commands}
    event_names = {event["name"] for event in events}
    names = sorted(configured_names | event_names)
    if not names:
        return [{
            "name": "verification commands",
            "stage": "release",
            "status": "missing",
            "detail": "No verification commands are configured.",
        }]

    rows = []
    for name in names:
        command_error = None
        if name in configured_names:
            try:
                select_verification_command(s, name)
            except SdlcError as exc:
                command_error = str(exc)
        matching = [event for event in events if event["name"] == name]
        stages = {"focused", "release"} if name in configured_names else set()
        stages.update(
            event.get("stage", "focused")
            for event in matching
            if isinstance(event.get("stage", "focused"), str)
        )
        for stage in sorted(stages, key=lambda value: (value != "focused", value)):
            stage_events = [
                event for event in matching
                if event.get("stage", "focused") == stage
            ]
            evidence = stage_events[-1] if stage_events else None
            if evidence is not None:
                status = gate_evidence_verification_status(s, evidence)
            elif command_error:
                status = "unsupported"
            else:
                status = "unrun"
            row = {
                "name": name,
                "stage": stage,
                "status": status,
            }
            if command_error and evidence is None:
                row["detail"] = command_error
            if evidence is not None:
                row.update({
                    "result": evidence.get("result"),
                    "exit_code": evidence.get("exit_code"),
                    "duration_ms": evidence.get("duration_ms"),
                    "at": evidence.get("at"),
                })
            rows.append(row)
    return rows


def gate_evidence_open_questions(s: Store) -> dict:
    try:
        questions, _ = discussion_records(s)
    except SdlcError as exc:
        return {"status": "unavailable", "detail": str(exc), "items": []}
    return {
        "status": "available",
        "items": [
            {
                "id": question.get("id"),
                "text": question.get("text"),
                "blocking": question.get("blocking"),
                "requirements": sorted(question.get("requirements", [])),
                "recommended_default": question.get("recommended_default"),
            }
            for question in sorted(questions, key=lambda record: record.get("id", ""))
            if question.get("status") == "open"
        ],
    }


def gate_evidence_pending_sync(s: Store) -> dict:
    try:
        entries = load_pending_sync_state(s)["entries"]
    except SdlcError as exc:
        return {"status": "unavailable", "detail": str(exc), "entries": []}
    snapshot = [
        {
            "id": entry["id"],
            "repository": entry["repository"],
            "project": entry["project"],
            "checkpoint": entry["checkpoint"],
            "decision": entry["decision"],
            "status": entry["status"],
            "action_ids": sorted(entry["action_ids"]),
            "resolved_action_ids": sorted(entry["resolved_action_ids"]),
            "preview_sha256": entry["preview_sha256"],
        }
        for entry in sorted(entries, key=lambda record: record["id"])
    ]
    return {
        "status": "pending" if any(item["status"] == "pending" for item in snapshot) else "clear",
        "entries": snapshot,
    }


def gate_evidence_markdown(payload: dict) -> str:
    fingerprint = payload["input_sha256"]
    gate_id = payload["gate"]
    lines = [
        f"# Gate evidence packet - {gate_id}",
        "",
        f"Input fingerprint: `{fingerprint}`",
        "",
        "This packet is read-only evidence. It does not execute product checks, request or approve "
        "a gate, or authorize deployment.",
        "",
        "## Current tracker",
        "",
        "```json",
        json.dumps(payload["tracker"], ensure_ascii=False, sort_keys=True, indent=2).replace(
            "`", "\\u0060"
        ),
        "```",
        "",
        "## Gate artifact hashes",
        "",
        "| Gate | Gate status | Source path | Recorded SHA-256 | Current SHA-256 | Freshness |",
        "|---|---|---|---|---|---|",
    ]
    artifacts = payload["artifacts"]
    if artifacts:
        for item in artifacts:
            lines.append(
                f"| {markdown_table_cell(item['gate'])} | "
                f"{markdown_table_cell(item['gate_status'])} | "
                f"{markdown_table_cell(item['path'])} | "
                f"{markdown_table_cell(item['expected_sha256']) or '-'} | "
                f"{markdown_table_cell(item['current_sha256']) or '-'} | "
                f"{markdown_table_cell(item['status'])} |"
            )
    else:
        lines.append("| - | - | No gate artifacts recorded | - | - | missing |")

    lines.extend(["", "## Traceability", "", payload["traceability"].rstrip(), ""])
    validation = payload["validation"]
    validation_status = "passed" if validation["exit_code"] == 0 else "failed"
    lines.extend([
        "## Local validation",
        "",
        f"Result: **{validation_status}** (exit code {validation['exit_code']})",
        "",
    ])
    for label in ("errors", "warnings"):
        entries = validation[label]
        lines.append(f"{label.title()}:")
        if entries:
            lines.extend(f"- {markdown_table_cell(entry)}" for entry in entries)
        else:
            lines.append("- None")
        lines.append("")

    lines.extend([
        "## Verification outcomes",
        "",
        "| Command | Stage | Status | Result | Exit code | Duration (ms) | Recorded at | Details |",
        "|---|---|---|---|---:|---:|---|---|",
    ])
    for item in payload["verification"]:
        lines.append(
            f"| {markdown_table_cell(item.get('name'))} | "
            f"{markdown_table_cell(item.get('stage'))} | "
            f"{markdown_table_cell(item.get('status'))} | "
            f"{markdown_table_cell(item.get('result')) or '-'} | "
            f"{markdown_table_cell(item.get('exit_code')) or '-'} | "
            f"{markdown_table_cell(item.get('duration_ms')) or '-'} | "
            f"{markdown_table_cell(item.get('at')) or '-'} | "
            f"{markdown_table_cell(item.get('detail')) or '-'} |"
        )
    if not payload["verification"]:
        lines.append("| - | release | missing | - | - | - | - | - |")
    lines.extend(["", "## Open questions", ""])
    questions = payload["open_questions"]
    if questions["status"] != "available":
        lines.append(f"Unavailable: {markdown_table_cell(questions.get('detail'))}")
    elif questions["items"]:
        lines.extend([
            "| ID | Question | Blocking | Requirements | Recommended default |",
            "|---|---|---|---|---|",
        ])
        for item in questions["items"]:
            lines.append(
                f"| {markdown_table_cell(item.get('id'))} | "
                f"{markdown_table_cell(item.get('text'))} | "
                f"{markdown_table_cell(item.get('blocking'))} | "
                f"{markdown_table_cell(item.get('requirements')) or '-'} | "
                f"{markdown_table_cell(item.get('recommended_default')) or '-'} |"
            )
    else:
        lines.append("No open questions.")
    if "apicm" in payload:
        lines.extend([
            "## APICM (informational)",
            "",
            format_apicm_lifecycle_summary(payload["apicm"]),
            "",
        ])
    lines.extend([
        "",
        "## Pending Project sync",
        "",
        f"Status: **{markdown_table_cell(payload['pending_sync']['status'])}**",
        "",
    ])
    if payload["pending_sync"]["status"] == "unavailable":
        lines.append(f"Unavailable: {markdown_table_cell(payload['pending_sync'].get('detail'))}")
    elif payload["pending_sync"]["entries"]:
        lines.extend([
            "| ID | Repository | Project | Checkpoint | Decision | Status | Pending actions |",
            "|---|---|---|---|---|---|---:|",
        ])
        for item in payload["pending_sync"]["entries"]:
            lines.append(
                f"| {markdown_table_cell(item['id'])} | "
                f"{markdown_table_cell(item['repository'])} | "
                f"{markdown_table_cell(item['project']) or '-'} | "
                f"{markdown_table_cell(item['checkpoint'])} | "
                f"{markdown_table_cell(item['decision'])} | "
                f"{markdown_table_cell(item['status'])} | "
                f"{len(item['action_ids'])} |"
            )
    else:
        lines.append("No pending Project sync actions.")
    return "\n".join(lines) + "\n"


def cmd_gate_evidence(args) -> int:
    s = open_store(args)
    gate_id = args.gate.upper()
    gate = s.gate(gate_id)
    tracker = gate_evidence_tracker_snapshot(s)
    payload = {
        "format_version": 1,
        "gate": gate_id,
        "gate_status": gate.get("status"),
        "tracker": tracker,
        "artifacts": gate_evidence_artifacts(s),
        "traceability": trace_markdown(
            s, include_qa=False, include_generated=False, escape_cells=True
        ),
        "validation": validation_snapshot(s),
        "verification": gate_evidence_verification(s),
        "open_questions": gate_evidence_open_questions(s),
        "pending_sync": gate_evidence_pending_sync(s),
    }
    if gate_id == "G4":
        apicm_summary = apicm_lifecycle_summary(s)
        if apicm_summary is not None:
            payload["apicm"] = apicm_summary
    fingerprint = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    payload["input_sha256"] = fingerprint
    packet = gate_evidence_markdown(payload).encode("utf-8")
    output_dir = s.project_path(args.out or s.docs_relative("review", "gate-evidence"))
    refuse_symlink_components(s.root, output_dir, "Gate evidence output directory")
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SdlcError(f"Cannot create gate evidence output directory {output_dir}: {exc}") from exc
    refuse_symlink_components(s.root, output_dir, "Gate evidence output directory")
    output_path = output_dir / f"{gate_id}-{fingerprint}.md"
    refuse_symlink_components(s.root, output_path, "Gate evidence packet")
    try:
        if output_path.exists():
            if not output_path.is_file() or output_path.read_bytes() != packet:
                raise SdlcError(
                    f"Existing gate evidence packet differs from deterministic output: {output_path}"
                )
        else:
            try:
                with output_path.open("xb") as destination:
                    destination.write(packet)
            except FileExistsError:
                if not output_path.is_file() or output_path.read_bytes() != packet:
                    raise SdlcError(
                        f"Existing gate evidence packet differs from deterministic output: {output_path}"
                    )
    except OSError as exc:
        raise SdlcError(f"Cannot write gate evidence packet {output_path}: {exc}") from exc
    packet_hash = hashlib.sha256(packet).hexdigest()
    print(f"Packet: {output_path.relative_to(s.root).as_posix()}")
    print(f"Input fingerprint: {fingerprint}")
    print(f"Packet SHA-256: {packet_hash}")
    return 0


# -------------------------------------------------------------- approved baselines

def baseline_events(s: Store) -> dict[str, dict]:
    return {e["baseline"]: e for e in s.history()
            if e["event"] == "gate-approve" and e.get("gate") == "G1" and e.get("baseline")}


def latest_baseline_id(s: Store) -> str | None:
    baselines = baseline_events(s)
    if not baselines:
        return None
    try:
        baseline_id = max(baselines, key=lambda value: int(value.rsplit("-", 1)[1]))
    except (IndexError, ValueError) as exc:
        raise SdlcError("G1 history contains an invalid requirement baseline ID.") from exc
    load_baseline(s, baseline_id)
    return baseline_id


def snapshot_baseline(s: Store, gate: dict, contents: dict[str, bytes], by: str, at: str, changes: list[dict]) -> dict:
    baseline_dir = s.docs_relative("requirements", "baselines")
    directory = s.root / baseline_dir
    if directory.resolve() != directory:
        raise SdlcError(f"Baseline directory must not redirect to another path: {baseline_dir}")
    baseline_id = next_id([{"id": key} for key in baseline_events(s)], "BL")
    target = directory / baseline_id
    manifest = {
        "version": 1,
        "id": baseline_id,
        "approved_by": by,
        "approved_at": at,
        "change_requests": [
            {
                **{key: cr[key] for key in ("id", "decided_by", "decided_at")},
                **({"classification": cr["classification"]} if "classification" in cr else {}),
            }
            for cr in changes
        ],
        "artifacts": {
            path: {"sha256": gate["artifact_hashes"][path], "bytes_sha256": hashlib.sha256(data).hexdigest()}
            for path, data in contents.items()
        },
    }
    if existing_code_commit := gate.get("existing_code_commit"):
        manifest["existing_code_commit"] = existing_code_commit
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".staging-", dir=directory) as staging:
            snapshot = Path(staging) / baseline_id
            snapshot.mkdir()
            # Keep reviewed bytes stable across Git checkout settings.
            (snapshot / ".gitattributes").write_bytes(
                b"* -text -filter -ident whitespace=cr-at-eol !working-tree-encoding !eol\n"
            )
            for source, data in contents.items():
                path = snapshot / "files" / source
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            (snapshot / "manifest.json").write_bytes(manifest_bytes)
            if target.exists() or target.is_symlink():
                raise SdlcError(f"Baseline {baseline_id} already exists; it was not overwritten.")
            snapshot.rename(target)
    except OSError as exc:
        raise SdlcError(f"Cannot create baseline {baseline_id}: {exc}") from exc
    result = {
        "baseline": baseline_id,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "baselined_changes": [cr["id"] for cr in changes],
    }
    if existing_code_commit := gate.get("existing_code_commit"):
        result["existing_code_commit"] = existing_code_commit
    return result


def read_baseline(s: Store, baseline_id: str, event: dict) -> tuple[dict, list[dict]]:
    prefix = f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}"
    raw_manifest = artifact_bytes(s, f"{prefix}/manifest.json")
    if hashlib.sha256(raw_manifest).hexdigest() != event.get("manifest_sha256"):
        raise SdlcError(f"{baseline_id} manifest does not match the approval in history.jsonl.")
    manifest = json.loads(raw_manifest)
    register = None
    for source, hashes in manifest["artifacts"].items():
        content = artifact_bytes(s, f"{prefix}/files/{source}")
        if hashlib.sha256(content).hexdigest() != hashes["bytes_sha256"]:
            raise SdlcError(f"{baseline_id} snapshot file changed: {source}")
        if source == REQUIREMENTS_ARTIFACT:
            register = json.loads(content)
    if register is None:
        raise SdlcError(f"{baseline_id} has no requirements register.")
    return manifest, register


def cmd_baseline_list(args) -> int:
    s = open_store(args)
    events = baseline_events(s)
    for baseline_id, event in events.items():
        manifest, _ = read_baseline(s, baseline_id, event)
        details = f"{baseline_id} approved by {manifest['approved_by']} {manifest['approved_at']}"
        if existing_code_commit := manifest.get("existing_code_commit"):
            details += f" (existing code commit {existing_code_commit})"
        print(details)
    if not events:
        print("No approved baseline snapshots.")
    return 0


def load_baseline(s: Store, baseline_id: str) -> tuple[dict, list[dict]]:
    baseline_id = baseline_id.upper()
    event = baseline_events(s).get(baseline_id)
    if event is None:
        raise SdlcError(f"Unknown baseline {baseline_id}.")
    return read_baseline(s, baseline_id, event)


def cmd_baseline_show(args) -> int:
    manifest, _ = load_baseline(open_store(args), args.id)
    print(json.dumps(manifest, indent=2))
    return 0


def baseline_number(baseline_id: str) -> int:
    match = re.fullmatch(r"BL-(\d+)", baseline_id)
    if not match:
        raise SdlcError(f"Invalid baseline ID {baseline_id!r}.")
    return int(match.group(1))


def markdown_table_cell(value: object) -> str:
    if value is None:
        text = ""
    elif isinstance(value, list):
        text = "<br>".join(str(item) for item in value)
    elif isinstance(value, dict):
        text = json.dumps(value, ensure_ascii=False, sort_keys=True)
    else:
        text = str(value)
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace("|", r"\|").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>"))


def baseline_revision_history(s: Store, target_manifest: dict) -> list[dict]:
    target_id = target_manifest["id"]
    target_number = baseline_number(target_id)
    events = baseline_events(s)
    audit_events = s.history()
    rows = []
    included_crs = set()

    ordered_baselines = sorted(events.items(), key=lambda item: baseline_number(item[0]))
    for baseline_id, event in ordered_baselines:
        if baseline_number(baseline_id) > target_number:
            break
        manifest, _ = read_baseline(s, baseline_id, event)
        if issues := baseline_change_request_issues(s, baseline_id, manifest, event, audit_events):
            raise SdlcError(issues[0])
        manifest_crs = manifest.get("change_requests", [])
        cr_registry_path = (
            f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}/files/{CR_ARTIFACT}"
        )
        snapshot_crs = {}
        if CR_ARTIFACT in manifest.get("artifacts", {}):
            snapshot_crs = {
                cr["id"]: cr for cr in json.loads(artifact_bytes(s, cr_registry_path))
            }
        cr_ids = [cr["id"] for cr in manifest_crs]
        rows.append({
            "date": manifest["approved_at"],
            "record": baseline_id,
            "details": (
                f"Approved by {manifest['approved_by']}; included change requests: "
                f"{', '.join(cr_ids) if cr_ids else 'none'}."
            ),
        })
        for cr in manifest_crs:
            cr_id = cr["id"]
            included_crs.add(cr_id)
            snapshot_cr = snapshot_crs.get(cr_id, {})
            requester = snapshot_cr.get("requester", "not recorded")
            title = snapshot_cr.get("title", "Change request")
            rows.append({
                "date": cr.get("decided_at", snapshot_cr.get("decided_at", "")),
                "record": cr_id,
                "details": (
                    f"{title}; requested by {requester}; approved by {cr.get('decided_by', 'not recorded')}; "
                    f"included in {baseline_id}."
                    + (
                        f" Classified requirement-neutral by {cr['classification'].get('by')}: "
                        f"{cr['classification'].get('rationale')}."
                        if isinstance(cr.get("classification"), dict) else ""
                    )
                ),
            })

    target_date = str(target_manifest["approved_at"])[:10]
    for cr in s.change_requests:
        if cr.get("status") != "historical" or cr.get("id") in included_crs:
            continue
        decided_on = cr.get("decided_on")
        if not isinstance(decided_on, str) or decided_on > target_date:
            continue
        if issues := cr_audit_issues(cr, audit_events, s):
            raise SdlcError(issues[0])
        rows.append({
            "date": decided_on,
            "record": f"{cr['id']} (historical)",
            "details": (
                f"{cr['title']}; requested by {cr['requester']}; decision recorded outside the tracker; "
                "not included in a tracker-approved baseline."
            ),
        })
    rows.sort(key=lambda row: (row["date"], row["record"]))
    return rows


def approved_edition_path(s: Store, baseline_id: str) -> str:
    baseline_id = baseline_id.upper()
    baseline_number(baseline_id)
    return s.docs_relative("requirements", "approved", f"SRS-{baseline_id}.md")


def approved_edition_content(s: Store, baseline_id: str) -> str:
    manifest, requirements = load_baseline(s, baseline_id)
    baseline_id = manifest["id"]
    event = baseline_events(s)[baseline_id]
    srs_artifact = s.docs_relative("requirements", "srs.md")
    if srs_artifact not in manifest["artifacts"]:
        raise SdlcError(f"{baseline_id} does not contain a snapshot of {srs_artifact}.")
    srs_snapshot = artifact_bytes(
        s, f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}/files/{srs_artifact}"
    ).decode("utf-8")
    manifest_hash = event.get("manifest_sha256")
    if not manifest_hash:
        raise SdlcError(f"{baseline_id} has no manifest hash in its approval history.")
    included_crs = [cr["id"] for cr in manifest.get("change_requests", [])]

    lines = [
        f"# Approved SRS Edition: {baseline_id}",
        "",
        "## Document control",
        "",
        "| Field | Value |",
        "|---|---|",
        f"| Baseline ID | {markdown_table_cell(baseline_id)} |",
        f"| Approved by | {markdown_table_cell(manifest['approved_by'])} |",
        f"| Approval time | {markdown_table_cell(manifest['approved_at'])} |",
        *(
            [f"| Existing code commit | `{manifest['existing_code_commit']}` |"]
            if manifest.get("existing_code_commit") else []
        ),
        f"| Manifest SHA-256 | `{manifest_hash}` |",
        f"| Included change requests | {markdown_table_cell(', '.join(included_crs) if included_crs else 'None')} |",
        "",
        "## Revision history",
        "",
        "| Date | Record | Details |",
        "|---|---|---|",
    ]
    for row in baseline_revision_history(s, manifest):
        lines.append(
            f"| {markdown_table_cell(row['date'])} | {markdown_table_cell(row['record'])} | "
            f"{markdown_table_cell(row['details'])} |"
        )
    lines.extend(("", "---", "", "## Approved SRS content", ""))
    content = "\n".join(lines) + "\n" + srs_snapshot
    if not srs_snapshot.endswith(("\n", "\r")):
        content += "\n"
    content += "\n---\n\n"
    appendix_lines = ["## Appendix: baseline requirements", "", "### Active requirements"]

    def append_groups(items: list[dict]) -> None:
        groups: dict[str, tuple[str, list[dict]]] = {}
        for requirement in items:
            raw_area = requirement.get("area")
            area = raw_area.strip() if isinstance(raw_area, str) and raw_area.strip() else "General"
            key = area.casefold()
            if key not in groups:
                groups[key] = (area, [])
            groups[key][1].append(requirement)
        if not groups:
            appendix_lines.append("_None._")
            return
        headers = ["ID", "Type", "Priority", "Title", "Source", "Rationale", "Verification", "Acceptance criteria"]
        for _, (area, group) in sorted(groups.items()):
            appendix_lines.extend(("", f"#### {markdown_table_cell(area)}", "",
                                   "| " + " | ".join(headers) + " |",
                                   "| " + " | ".join("---" for _ in headers) + " |"))
            for requirement in sorted(group, key=lambda item: item["id"]):
                values = [
                    requirement["id"],
                    requirement.get("type"),
                    requirement.get("priority"),
                    requirement.get("title"),
                    requirement.get("source"),
                    requirement.get("rationale"),
                    requirement.get("verification"),
                    requirement.get("acceptance"),
                ]
                appendix_lines.append("| " + " | ".join(markdown_table_cell(value) for value in values) + " |")

    active = [requirement for requirement in requirements if requirement.get("status") != "removed"]
    removed = [requirement for requirement in requirements if requirement.get("status") == "removed"]
    append_groups(active)
    appendix_lines.extend(("", "### Removed or superseded requirements"))
    append_groups(removed)
    return content + "\n".join(appendix_lines).rstrip() + "\n"


def cmd_baseline_edition(args) -> int:
    s = open_store(args)
    manifest, _ = load_baseline(s, args.id)
    relative = approved_edition_path(s, manifest["id"])
    target = s.project_path(relative)
    current = s.root
    for part in Path(relative).parts:
        current = current / part
        if current.is_symlink():
            raise SdlcError(f"Approved edition path must not contain symlinks: {relative}")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.resolve().is_relative_to(s.root.resolve()):
            raise SdlcError(f"Approved edition path must remain inside the project: {relative}")
        target.write_bytes(approved_edition_content(s, manifest["id"]).encode("utf-8"))
    except OSError as exc:
        raise SdlcError(f"Cannot write approved SRS edition {relative}: {exc}") from exc
    print(f"Wrote {relative}")
    return 0


def approved_edition_drift_warning(s: Store, baseline_id: str) -> str | None:
    relative = approved_edition_path(s, baseline_id)
    target = s.project_path(relative)
    if not target.exists() and not target.is_symlink():
        return None
    try:
        actual = artifact_bytes(s, relative).decode("utf-8")
        expected = approved_edition_content(s, baseline_id)
    except (SdlcError, UnicodeError) as exc:
        return f"Approved SRS edition {relative} cannot be checked: {exc}"
    normalize = lambda text: text.replace("\r\n", "\n").replace("\r", "\n")
    if normalize(actual) != normalize(expected):
        return f"Approved SRS edition {relative} differs from regenerated output; run baseline edition {baseline_id}."
    return None


def baseline_requirements(requirements: list[dict]) -> dict[str, dict]:
    bookkeeping = {"status", "created_at", "updated_at", "revision", "history"}
    return {r["id"]: {key: value for key, value in r.items() if key not in bookkeeping}
            for r in requirements if r["status"] != "removed"}


def markdown_json_value(value: object) -> str:
    encoded = json.dumps(value, ensure_ascii=False, sort_keys=True)
    longest = max((len(run) for run in re.findall(r"`+", encoded)), default=0)
    fence = "`" * max(1, longest + 1)
    return f"{fence}{encoded}{fence}"


def baseline_diff_markdown(
    s: Store, old_manifest: dict, new_manifest: dict,
    before: dict[str, dict], after: dict[str, dict],
) -> str:
    old_id, new_id = old_manifest["id"], new_manifest["id"]
    lines = [f"# Baseline diff: {old_id} -> {new_id}", ""]
    missing = object()

    for heading, ids, source in (
        ("Requirements added", sorted(after.keys() - before.keys()), after),
        ("Requirements removed", sorted(before.keys() - after.keys()), before),
    ):
        lines.extend((f"## {heading}", ""))
        if not ids:
            lines.extend(("_None._", ""))
        else:
            for req_id in ids:
                lines.append(f"- **{req_id}**: {markdown_json_value(source[req_id].get('title'))}")
            lines.append("")

    changed_ids = sorted(req_id for req_id in before.keys() & after.keys()
                         if before[req_id] != after[req_id])
    lines.extend(("## Requirements changed", ""))
    if not changed_ids:
        lines.extend(("_None._", ""))
    else:
        for req_id in changed_ids:
            lines.extend((f"### {req_id}", ""))
            old_req, new_req = before[req_id], after[req_id]
            for field in sorted(old_req.keys() | new_req.keys()):
                old_value, new_value = old_req.get(field, missing), new_req.get(field, missing)
                if old_value == new_value:
                    continue
                old_text = "`(not set)`" if old_value is missing else markdown_json_value(old_value)
                new_text = "`(not set)`" if new_value is missing else markdown_json_value(new_value)
                lines.append(f"- **{field}**: old {old_text} -> new {new_text}")
            lines.append("")

    lines.extend(("## Snapshot artifact changes", ""))
    old_artifacts = old_manifest["artifacts"]
    new_artifacts = new_manifest["artifacts"]
    changed_artifacts = 0
    for source in sorted(old_artifacts.keys() | new_artifacts.keys()):
        old_content = (
            artifact_bytes(
                s, f"{s.docs_relative('requirements', 'baselines')}/{old_id}/files/{source}"
            ).decode("utf-8")
            if source in old_artifacts else ""
        )
        new_content = (
            artifact_bytes(
                s, f"{s.docs_relative('requirements', 'baselines')}/{new_id}/files/{source}"
            ).decode("utf-8")
            if source in new_artifacts else ""
        )
        old_text = old_content.replace("\r\n", "\n").replace("\r", "\n")
        new_text = new_content.replace("\r\n", "\n").replace("\r", "\n")
        if old_text == new_text:
            continue
        diff = "".join(difflib.unified_diff(
            old_text.splitlines(keepends=True),
            new_text.splitlines(keepends=True),
            fromfile=f"{old_id}/{source}" if source in old_artifacts else "/dev/null",
            tofile=f"{new_id}/{source}" if source in new_artifacts else "/dev/null",
        )).rstrip("\n")
        longest = max((len(run) for run in re.findall(r"`+", diff)), default=0)
        fence = "`" * max(3, longest + 1)
        lines.extend((f"### `{source}`", "", f"{fence}diff", diff, fence, ""))
        changed_artifacts += 1
    if not changed_artifacts:
        lines.extend(("_None._", ""))
    return "\n".join(lines).rstrip() + "\n"


def approved_baseline_change_requests(s: Store, manifest: dict) -> dict[str, dict]:
    changes = manifest.get("change_requests", [])
    if not isinstance(changes, list) or any(
        not isinstance(change, dict) or not isinstance(change.get("id"), str)
        for change in changes
    ):
        raise SdlcError(f"{manifest.get('id')} has invalid approved change-request links.")
    if not changes:
        return {}
    if CR_ARTIFACT not in manifest.get("artifacts", {}):
        raise SdlcError(
            f"{manifest.get('id')} does not retain the change-request register needed for a business diff."
        )
    relative = (
        f"{s.docs_relative('requirements', 'baselines')}/{manifest['id']}/files/{CR_ARTIFACT}"
    )
    try:
        records = json.loads(artifact_bytes(s, relative))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"{manifest['id']} has invalid change-request snapshot data: {exc}") from exc
    if not isinstance(records, list) or any(
        not isinstance(record, dict) or not isinstance(record.get("id"), str)
        for record in records
    ):
        raise SdlcError(f"{manifest['id']} has an invalid change-request register snapshot.")
    result = {record["id"]: record for record in records}
    linked_ids = {change["id"] for change in changes}
    if not linked_ids.issubset(result):
        missing = sorted(linked_ids - result.keys())
        raise SdlcError(
            f"{manifest['id']} is missing linked change-request details: {', '.join(missing)}."
        )
    return result


def baseline_datetime(value: object, baseline_id: str) -> _dt.datetime:
    if not isinstance(value, str):
        raise SdlcError(f"{baseline_id} has no valid approval timestamp.")
    try:
        parsed = _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SdlcError(f"{baseline_id} has an invalid approval timestamp.") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=_dt.timezone.utc)
    return parsed.astimezone(_dt.timezone.utc)


def business_baseline_diff_markdown(
    s: Store,
    old_manifest: dict,
    old_register: list[dict],
    new_manifest: dict,
    new_register: list[dict],
) -> str:
    if issues := clarification_state_issues(s):
        raise SdlcError(issues[0])
    old_id, new_id = old_manifest["id"], new_manifest["id"]

    def business_register(requirements: list[dict]) -> dict[str, dict]:
        active = baseline_requirements(requirements)
        return {
            req_id: {
                field: value for field, value in requirement.items()
                if field != "issue"
            }
            for req_id, requirement in active.items()
        }

    before, after = business_register(old_register), business_register(new_register)
    old_records = {record["id"]: record for record in old_register}
    new_records = {record["id"]: record for record in new_register}
    def is_deferred(requirement: dict) -> bool:
        return bool(requirement.get("deferral_reason") and requirement.get("target_release"))

    added_ids = sorted(
        req_id for req_id in after.keys() - before.keys()
        if not is_deferred(new_records[req_id])
    )
    deferred_ids = sorted(
        req_id for req_id in after
        if is_deferred(new_records[req_id])
        and not is_deferred(old_records.get(req_id, {}))
    )
    removed_ids = sorted(before.keys() - after.keys())
    changed_ids = sorted(
        req_id for req_id in before.keys() & after.keys()
        if req_id not in deferred_ids and before[req_id] != after[req_id]
    )

    old_number, new_number = baseline_number(old_id), baseline_number(new_id)
    low_number, high_number = sorted((old_number, new_number))
    old_time = baseline_datetime(old_manifest.get("approved_at"), old_id)
    new_time = baseline_datetime(new_manifest.get("approved_at"), new_id)
    low_time, high_time = sorted((old_time, new_time))
    changes_by_id = {}
    cr_records = {}
    for baseline_id, event in sorted(
        baseline_events(s).items(), key=lambda item: baseline_number(item[0])
    ):
        number = baseline_number(baseline_id)
        if not low_number < number <= high_number:
            continue
        interval_manifest, _ = read_baseline(s, baseline_id, event)
        if issues := baseline_change_request_issues(
            s, baseline_id, interval_manifest, event, s.history()
        ):
            raise SdlcError(issues[0])
        interval_crs = approved_baseline_change_requests(s, interval_manifest)
        for change in interval_manifest.get("change_requests", []):
            cr_id = change["id"]
            if cr_id in changes_by_id:
                continue
            changes_by_id[cr_id] = change
            cr_records[cr_id] = interval_crs[cr_id]
    new_changes = list(changes_by_id.values())
    changes_by_requirement = {}
    cr_deltas = {}
    for change in new_changes:
        cr_id = change["id"]
        cr = cr_records[cr_id]
        for req_id in cr.get("requirements", []):
            if isinstance(req_id, str):
                changes_by_requirement.setdefault(req_id, []).append(cr_id)
        delta = baseline_cr_requirements(cr_id, old_records, new_records)
        deferred_for_cr = set(delta["added"] + delta["changed"]) & set(deferred_ids)
        delta["deferred"] = sorted(deferred_for_cr)
        delta["added"] = [req_id for req_id in delta["added"] if req_id not in deferred_for_cr]
        delta["changed"] = [req_id for req_id in delta["changed"] if req_id not in deferred_for_cr]
        cr_deltas[cr_id] = delta

    clarifications = []
    for record in s.clarifications:
        linked_baseline_number = baseline_number(record["baseline"])
        reviewed_at = baseline_datetime(record["reviewed_at"], record["id"])
        if (
            low_number <= linked_baseline_number < high_number
            and low_time <= reviewed_at <= high_time
        ):
            clarifications.append(record)
    clarifications.sort(key=lambda item: (item["reviewed_at"], item["id"]))

    def linked_requests(req_id: str) -> str:
        ids = sorted(changes_by_requirement.get(req_id, []))
        return ", ".join(ids) if ids else "No linked approved CR recorded"

    def linked_rationale(req_id: str) -> object:
        for cr_id in sorted(changes_by_requirement.get(req_id, [])):
            reason = cr_records[cr_id].get("reason")
            if isinstance(reason, str) and reason.strip():
                return reason
        return None

    def rationale_text(value: object) -> str:
        return (
            markdown_table_cell(value)
            if isinstance(value, str) and value.strip()
            else "Not recorded in approved evidence"
        )

    def append_requirement_section(heading: str, ids: list[str], category: str) -> None:
        lines.extend((f"## {heading}", ""))
        if not ids:
            lines.extend(("_None._", ""))
            return
        for req_id in ids:
            current = new_records.get(req_id, {})
            previous = old_records.get(req_id, {})
            record = current or previous
            title = markdown_table_cell(record.get("title", ""))
            lines.append(f"- **{req_id} - {title}**")
            if category == "changed":
                changed_fields = [
                    field for field in sorted(before[req_id].keys() | after[req_id].keys())
                    if before[req_id].get(field) != after[req_id].get(field)
                ]
                for field in changed_fields:
                    old_value = before[req_id].get(field)
                    new_value = after[req_id].get(field)
                    lines.append(
                        f"  - {field.replace('_', ' ').capitalize()}: "
                        f"{markdown_table_cell(old_value) if old_value is not None else 'Not recorded'} -> "
                        f"{markdown_table_cell(new_value) if new_value is not None else 'Not recorded'}"
                    )
                lines.append(
                    f"  - Business rationale: "
                    f"{rationale_text(current.get('rationale') or linked_rationale(req_id))}"
                )
            elif category == "deferred":
                lines.append(
                    f"  - Target release: {markdown_table_cell(current.get('target_release', 'Not recorded'))}; "
                    f"deferral rationale: {rationale_text(current.get('deferral_reason'))}"
                )
            elif category == "removed":
                removal_reason = (
                    current.get("rationale")
                    or previous.get("rationale")
                    or linked_rationale(req_id)
                )
                lines.append(f"  - Removal rationale: {rationale_text(removal_reason)}")
            else:
                lines.append(
                    f"  - Business rationale: "
                    f"{rationale_text(current.get('rationale') or linked_rationale(req_id))}"
                )
            lines.append(f"  - Linked CR(s): {linked_requests(req_id)}")
        lines.append("")

    lines = [
        f"# Business baseline change summary: {old_id} -> {new_id}",
        "",
        f"- **Earlier baseline:** approved {old_manifest['approved_at']} by {markdown_table_cell(old_manifest['approved_by'])}",
        f"- **Later baseline:** approved {new_manifest['approved_at']} by {markdown_table_cell(new_manifest['approved_by'])}",
        "",
        "This summary uses approved baseline snapshots and recorded change-request rationale only. "
        "It does not infer cost, schedule, risk, or unrecorded business impact.",
        "",
    ]
    append_requirement_section("Requirements added", added_ids, "added")
    append_requirement_section("Requirements changed", changed_ids, "changed")
    append_requirement_section("Requirements deferred", deferred_ids, "deferred")
    append_requirement_section("Requirements removed", removed_ids, "removed")

    lines.extend(("## Approved change requests", ""))
    if not new_changes:
        lines.extend(("_No new approved change requests are linked to the later baseline._", ""))
    for change in sorted(new_changes, key=lambda item: item["id"]):
        cr = cr_records[change["id"]]
        delta = cr_deltas[change["id"]]
        scope = sorted(
            req_id for req_id in cr.get("requirements", [])
            if isinstance(req_id, str)
        )
        affected = sorted({
            req_id for ids in delta.values() for req_id in ids
        })
        lines.extend((
            f"### {change['id']}: {markdown_table_cell(cr.get('title', 'Change request'))}",
            "",
            f"- Business reason: {rationale_text(cr.get('reason'))}",
            f"- Approved by: {markdown_table_cell(change.get('decided_by', 'Not recorded'))}",
            f"- Approved at: {markdown_table_cell(change.get('decided_at', 'Not recorded'))}",
            *(
                [
                    f"- Classification: requirement-neutral by "
                    f"{markdown_table_cell(change['classification'].get('by'))}; "
                    f"rationale: {markdown_table_cell(change['classification'].get('rationale'))}"
                ]
                if isinstance(change.get("classification"), dict) else []
            ),
            f"- Affected scope: {', '.join(scope) if scope else 'Not recorded'}",
            f"- Baseline delta scope: {', '.join(affected) if affected else 'No register delta recorded'}",
        ))
        for category in ("added", "changed", "deferred", "removed"):
            lines.append(
                f"- {category.capitalize()} requirements: "
                f"{', '.join(delta[category]) if delta[category] else 'none'}"
            )
        lines.append("")

    lines.extend((
        "## Wording-only clarification addenda (not baseline changes)",
        "",
    ))
    if not clarifications:
        lines.extend(("_No clarification addenda are recorded between these baselines._", ""))
    for record in clarifications:
        lines.extend((
            f"### {record['id']}",
            "",
            f"- Change request: {record['change_request']}",
            f"- Approved baseline clarified: {record['baseline']}",
            f"- Requirements: {', '.join(record['requirements'])}",
            f"- Reviewed by: {markdown_table_cell(record['reviewed_by'])} at {markdown_table_cell(record['reviewed_at'])}",
            f"- Original wording/context: {markdown_table_cell(record['original_context'])}",
            f"- Clarifying wording: {markdown_table_cell(record['clarification'])}",
            f"- No-behavior-change rationale: {markdown_table_cell(record['rationale'])}",
            "",
        ))
    return "\n".join(lines).rstrip() + "\n"


def cmd_baseline_diff(args) -> int:
    s = open_store(args)
    old_manifest, old = load_baseline(s, args.old)
    new_manifest, new = load_baseline(s, args.new)
    before, after = baseline_requirements(old), baseline_requirements(new)
    changes = {rid: {"old": before.get(rid), "new": after.get(rid)}
               for rid in sorted(before.keys() | after.keys()) if before.get(rid) != after.get(rid)}
    if args.format == "md":
        print(baseline_diff_markdown(s, old_manifest, new_manifest, before, after), end="")
    elif args.format == "business":
        print(
            business_baseline_diff_markdown(s, old_manifest, old, new_manifest, new),
            end="",
        )
    else:
        print(json.dumps(changes, indent=2))
    return 0


# ------------------------------------------------------------- change requests

def cmd_cr_add(args) -> int:
    s = open_store(args)
    title, requester, reason = args.title.strip(), args.requester.strip(), args.reason.strip()
    if not all((title, requester, reason)):
        raise SdlcError("A change request needs a non-blank title, requester, and reason.")
    requirements = list(dict.fromkeys(rid.upper() for rid in args.req))
    for rid in requirements:
        if not re.fullmatch(r"REQ-[0-9]{3,}", rid):
            raise SdlcError(f"Invalid requirement ID {rid!r}; use REQ-xxx.")
    cr_docs_dir = s.docs_relative("requirements", "changes")
    reserved = [{"id": match[0].upper()} for path in (s.root / cr_docs_dir).glob("*.md")
                if (match := re.match(r"CR-[0-9]+(?=-|\.md$)", path.name, re.IGNORECASE))]
    cr_id = next_id(s.change_requests + reserved, "CR")
    cr = {
        "id": cr_id, "title": title, "requester": requester, "reason": reason,
        "requirements": requirements, "document": f"{cr_docs_dir}/{cr_id}.md",
        "status": "submitted", "created_at": now(), "verification_tier_required": True,
    }
    s.change_requests.append(cr)
    s._save(CR_FILENAME, s.change_requests)
    s.log("cr-add", **cr)
    print(f"Added {cr_id} [submitted] {title}. Document: {cr['document']}")
    return 0


def cmd_cr_triage(args) -> int:
    s = open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    by, priority, urgency = args.by.strip(), args.priority.strip(), args.urgency.strip()
    if not by:
        raise SdlcError(f"{cr['id']} requires a non-blank triage owner (--by).")
    if not priority or not urgency:
        raise SdlcError("Triage priority and urgency cannot be blank.")
    if cr["status"] not in ("submitted", "proposed", "deferred"):
        raise SdlcError(
            f"{cr['id']} cannot be triaged from '{cr['status']}'; "
            "only submitted, legacy proposed, or deferred requests can be triaged."
        )
    at = now()
    cr.update(
        status="triaged",
        triage_owner=by,
        triaged_at=at,
        priority=priority,
        urgency=urgency,
    )
    cr.pop("disposition_by", None)
    cr.pop("disposition_at", None)
    cr.pop("disposition_rationale", None)
    s._save(CR_FILENAME, s.change_requests)
    s.log(
        "cr-triage", id=cr["id"], by=by, at=at, priority=priority, urgency=urgency,
        requirements=cr["requirements"],
    )
    print(f"{cr['id']} triaged by {by}.")
    return 0


def cmd_cr_disposition(args) -> int:
    s = open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    by, rationale = args.by.strip(), args.rationale.strip()
    if not by:
        raise SdlcError(f"{cr['id']} requires a non-blank decision owner (--by).")
    if not rationale:
        raise SdlcError(f"{cr['id']} {args.action} requires a non-blank rationale.")
    if cr["status"] != "triaged":
        disposition = "deferred" if args.action == "defer" else "withdrawn"
        raise SdlcError(f"{cr['id']} must be triaged before it can be {disposition}.")
    at = now()
    cr.update(
        status="deferred" if args.action == "defer" else "withdrawn",
        disposition_by=by,
        disposition_at=at,
        disposition_rationale=rationale,
    )
    s._save(CR_FILENAME, s.change_requests)
    s.log(
        f"cr-{args.action}", id=cr["id"], by=by, at=at, rationale=rationale,
    )
    print(f"{cr['id']} {cr['status']} by {by}.")
    return 0


def cmd_cr_import(args) -> int:
    s = open_store(args)
    cr_id = args.id.upper()
    if not re.fullmatch(r"CR-[0-9]{3,}", cr_id):
        raise SdlcError(f"Invalid change request ID {args.id!r}; use CR-xxx.")
    if any(cr["id"].upper() == cr_id for cr in s.change_requests) or any(
        event["event"] in ("cr-add", "cr-import") and str(event.get("id", "")).upper() == cr_id
        for event in s.history()
    ):
        raise SdlcError(f"{cr_id} is already registered or imported.")

    requester = args.requester.strip()
    if not requester:
        raise SdlcError(f"{cr_id} requires a non-blank requester.")
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", args.decided_on):
            raise ValueError
        _dt.date.fromisoformat(args.decided_on)
    except ValueError as exc:
        raise SdlcError("--decided-on must be a valid date in YYYY-MM-DD format.") from exc

    requirements = list(dict.fromkeys(rid.upper() for rid in args.req))
    for rid in requirements:
        if not re.fullmatch(r"REQ-[0-9]{3,}", rid):
            raise SdlcError(f"Invalid requirement ID {rid!r}; use REQ-xxx.")
    source_commit = args.commit
    if source_commit and not re.fullmatch(r"[0-9a-fA-F]{7,40}", source_commit):
        raise SdlcError("--commit must be a 7- to 40-character hexadecimal Git commit SHA.")

    document_pattern = re.compile(re.escape(cr_id) + r"(?:-|\.md$)", re.IGNORECASE)
    cr_docs_dir = s.docs_relative("requirements", "changes")
    documents = sorted(
        path for path in (s.root / cr_docs_dir).glob("*.md")
        if path.is_file() and document_pattern.search(path.name)
    )
    if not documents:
        raise SdlcError(f"{cr_id} cannot be imported without a document under {cr_docs_dir}/.")
    if len(documents) > 1:
        raise SdlcError(f"{cr_id} has multiple matching documents under {cr_docs_dir}/.")

    document = documents[0].relative_to(s.root).as_posix()
    content = artifact_bytes(s, document)
    document_hash = artifact_digest(content, document)
    first_heading = re.search(r"(?m)^\s*#\s+(.+?)\s*$", content.decode("utf-8"))
    title = first_heading.group(1).strip() if first_heading else f"{cr_id} historical change"
    provenance = "Approval recorded outside the tracker; imported for historical traceability only."
    cr = {
        "id": cr_id,
        "title": title,
        "requester": requester,
        "reason": "Imported from a historical change request; it grants no tracker approval authority.",
        "requirements": requirements,
        "document": document,
        "document_hash": document_hash,
        "status": "historical",
        "decided_on": args.decided_on,
        "source_commit": source_commit,
    }

    print(
        f"Import {cr_id} as historical: {title}\n"
        f"Requester: {requester}; external decision date: {args.decided_on}\n"
        f"Requirements: {', '.join(requirements)}\n"
        f"Document: {document}; SHA-256: {document_hash}\n"
        f"Source commit: {source_commit or 'not supplied'}\n"
        f"Provenance: {provenance}"
    )
    confirm_human(f"IMPORT HISTORICAL {cr_id}")

    s.load_all()
    if any(existing["id"].upper() == cr_id for existing in s.change_requests) or any(
        event["event"] in ("cr-add", "cr-import") and str(event.get("id", "")).upper() == cr_id
        for event in s.history()
    ):
        raise SdlcError(f"{cr_id} was registered or imported during confirmation. Review the tracker again.")
    if artifact_digest(artifact_bytes(s, document), document) != document_hash:
        raise SdlcError(f"{cr_id} document changed during confirmation. Review it again.")

    s.change_requests.append(cr)
    s._save(CR_FILENAME, s.change_requests)
    s.log(
        "cr-import",
        id=cr_id,
        title=title,
        requester=requester,
        reason=cr["reason"],
        decided_on=args.decided_on,
        requirements=requirements,
        document=document,
        document_hash=document_hash,
        source_commit=source_commit,
        provenance=provenance,
    )
    print(f"Imported {cr_id} [historical]. It does not authorize edits or count toward a baseline.")
    return 0


def cmd_cr_list(args) -> int:
    s = open_store(args)
    events = s.history()
    for cr in s.change_requests:
        label = "historical - decision outside tracker" if cr["status"] == "historical" else cr["status"]
        print(f"{cr['id']} [{label}] {cr['title']}")
        if cr["status"] not in ("historical",):
            details = [f"scope={', '.join(cr.get('requirements', [])) or 'not recorded'}"]
            if "priority" in cr:
                details.extend((f"priority={cr['priority']}", f"urgency={cr['urgency']}"))
            if cr.get("triage_owner"):
                details.append(f"triaged by={cr['triage_owner']}")
            if cr.get("disposition_rationale"):
                details.append(f"rationale={cr['disposition_rationale']}")
            if classification := neutral_classification(cr, events):
                details.append(
                    f"classification=requirement-neutral by {classification['by']} "
                    f"at {classification['at']}: {classification['rationale']}"
                )
            details.append(f"baseline={cr.get('baseline', 'not baselined')}")
            print("  " + "; ".join(details))
    if not s.change_requests:
        print("No tracked change requests.")
    return 0


def clarification_document(record: dict) -> str:
    return "\n".join((
        f"# Clarification {record['id']}",
        "",
        f"- **Change request:** {record['change_request']}",
        f"- **Approved baseline:** {record['baseline']}",
        f"- **Requirements:** {', '.join(record['requirements'])}",
        f"- **Reviewed by:** {record['reviewed_by']}",
        f"- **Reviewed at:** {record['reviewed_at']}",
        "",
        "## Original wording and context",
        "",
        markdown_json_value(record["original_context"]),
        "",
        "## Clarifying wording",
        "",
        markdown_json_value(record["clarification"]),
        "",
        "## No-behavior-change rationale",
        "",
        markdown_json_value(record["rationale"]),
        "",
        "The reviewer explicitly confirmed that intent, scope, and acceptance behavior are unchanged.",
        "This addendum does not modify the approved SRS, requirement register, or baseline snapshot.",
        "",
    ))


def clarification_confirmation_phrase(
    cr_id: str, requirements: list[str], baseline_id: str
) -> str:
    return f"CONFIRM NO BEHAVIOR CHANGE {cr_id} {' '.join(requirements)} {baseline_id}"


def cmd_clarification_add(args) -> int:
    s = open_store(args)
    cr_id = args.cr.upper()
    baseline_id = args.baseline.upper()
    cr = s.find(s.change_requests, cr_id, "change request")
    events = s.history()
    if cr.get("status") != "approved" or cr_audit_issues(cr, events, s):
        raise SdlcError(f"{cr_id} must have a valid human approval before clarification.")
    if neutral_classification(cr, events) is not None:
        raise SdlcError(f"{cr_id} is requirement-neutral and must be baselined through G1.")
    if issues := clarification_state_issues(s):
        raise SdlcError(issues[0])

    requirements = unique_linked_ids(args.req, "requirement")
    by = args.by.strip()
    original_context = args.original_context.strip()
    clarification = args.clarification.strip()
    rationale = args.rationale.strip()
    if not by or not original_context or not clarification or not rationale:
        raise SdlcError(
            "Clarification requires a reviewer, original wording/context, clarifying wording, "
            "and no-behavior-change rationale."
        )
    cr_scope = cr.get("requirements")
    if not isinstance(cr_scope, list) or any(
        not isinstance(req_id, str) for req_id in cr_scope
    ):
        raise SdlcError(f"{cr_id} has invalid requirement scope.")
    if set(requirements) != set(cr_scope):
        raise SdlcError(
            f"{cr_id} clarification must cover its full requirement scope: "
            f"{', '.join(cr_scope)}."
        )
    if any(record.get("change_request") == cr_id for record in s.clarifications):
        raise SdlcError(f"{cr_id} already has a clarification addendum.")

    baseline_manifest, baseline_requirements = load_baseline(s, baseline_id)
    baseline_scope = {
        item.get("id") for item in baseline_requirements
        if isinstance(item, dict) and item.get("status") != "removed"
    }
    if not set(requirements).issubset(baseline_scope):
        raise SdlcError(f"Every clarified requirement must be active in {baseline_id}.")
    if baseline_manifest.get("id") != baseline_id:
        raise SdlcError(f"Verified snapshot does not match {baseline_id}.")

    addendum_id = next_id(s.clarifications, "CL")
    document = (
        f"{s.docs_relative('requirements', 'clarifications')}/{addendum_id}.md"
    )
    target = s.project_path(document)
    refuse_symlink_components(s.root, target, "Clarification document path")
    if target.exists() or target.is_symlink():
        raise SdlcError(f"Clarification document already exists and will not be overwritten: {document}")
    confirmation = clarification_confirmation_phrase(cr_id, requirements, baseline_id)
    reviewed_at = now()
    record = {
        "id": addendum_id,
        "change_request": cr_id,
        "baseline": baseline_id,
        "requirements": requirements,
        "original_context": original_context,
        "clarification": clarification,
        "rationale": rationale,
        "no_behavior_change_confirmed": True,
        "confirmation": confirmation,
        "reviewed_by": by,
        "reviewed_at": reviewed_at,
        "document": document,
    }
    document_bytes = clarification_document(record).encode("utf-8")
    record["document_hash"] = artifact_digest(document_bytes, document)

    print(
        f"Record {addendum_id} for {cr_id} against {baseline_id} "
        f"({', '.join(requirements)}).\n"
        f"Reviewer: {by}; addendum: {document}\n"
        "This confirms no change to intent, scope, or acceptance behavior; "
        "the approved SRS, register, and baseline will remain unchanged."
    )
    confirm_human(confirmation)

    s.load_all()
    current_cr = s.find(s.change_requests, cr_id, "change request")
    if current_cr != cr:
        raise SdlcError(f"{cr_id} changed during clarification review. Review it again.")
    current_manifest, current_register = load_baseline(s, baseline_id)
    if current_manifest != baseline_manifest or current_register != baseline_requirements:
        raise SdlcError(f"{baseline_id} changed during clarification review. Review it again.")
    if any(record.get("change_request") == cr_id for record in s.clarifications):
        raise SdlcError(f"{cr_id} gained a clarification during review. Review the registry again.")
    if next_id(s.clarifications, "CL") != addendum_id:
        raise SdlcError("Clarification IDs changed during review. Review the registry again.")
    if target.exists() or target.is_symlink():
        raise SdlcError(f"Clarification document appeared during review: {document}")

    document_created = False
    registry_saved = False
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        refuse_symlink_components(s.root, target, "Clarification document path")
        with target.open("x", encoding="utf-8", newline="\n") as stream:
            document_created = True
            stream.write(document_bytes.decode("utf-8"))
        s.clarifications.append(record)
        s.save_clarifications()
        registry_saved = True
        current_cr.update(
            status="clarified",
            clarification_id=addendum_id,
            clarification_baseline=baseline_id,
            clarification_by=by,
            clarification_at=reviewed_at,
        )
        s._save(CR_FILENAME, s.change_requests)
        s.log("clarification-add", id=addendum_id, record=record)
        s.log(
            "cr-clarified",
            id=cr_id,
            addendum=addendum_id,
            baseline=baseline_id,
            by=by,
            at=reviewed_at,
        )
    except FileExistsError as exc:
        raise SdlcError(f"Clarification document already exists and will not be overwritten: {document}") from exc
    except OSError as exc:
        if document_created and not registry_saved:
            try:
                target.unlink()
            except OSError as cleanup_exc:
                raise SdlcError(
                    f"Cannot record clarification {addendum_id}: {exc}; "
                    f"the incomplete document also could not be removed: {cleanup_exc}"
                ) from exc
        raise SdlcError(f"Cannot record clarification {addendum_id}: {exc}") from exc
    print(f"Recorded {addendum_id}; {cr_id} is clarified. Approved baseline {baseline_id} is unchanged.")
    return 0


def cmd_clarification_list(args) -> int:
    s = open_store(args)
    if issues := clarification_state_issues(s):
        raise SdlcError(issues[0])
    for record in sorted(s.clarifications, key=lambda item: item["id"]):
        print(
            f"{record['id']} [{record['change_request']} / {record['baseline']}] "
            f"{', '.join(record['requirements'])} - {record['document']}"
        )
    if not s.clarifications:
        print("No clarification addenda.")
    return 0


def reuse_gate_evidence(s: Store, gate_id: str, events: list[dict]) -> None:
    gate = s.gate(gate_id)
    if gate["status"] != "approved" or gate.get("synthetic"):
        raise SdlcError(f"{gate_id} has no current human approval.")
    gate_events = [event for event in events if event.get("gate") == gate_id
                   and event["event"] in ("gate-request", "gate-approve", "gate-reject")]
    hashes = gate.get("artifact_hashes")
    if len(gate_events) < 2 or (
        gate_events[-2]["event"] != "gate-request" or gate_events[-2].get("artifact_hashes") != hashes
        or gate_events[-1]["event"] != "gate-approve" or gate_events[-1].get("synthetic")
        or not gate.get("decided_by") or gate_events[-1].get("by") != gate["decided_by"]
        or gate_events[-1]["at"] != gate.get("decided_at") or gate_events[-1].get("artifact_hashes") != hashes
        or gate_events[-2].get("autonomy_binding") != gate.get("autonomy_binding")
        or gate_events[-1].get("autonomy_binding") != gate.get("autonomy_binding")
    ):
        raise SdlcError(f"{gate_id} approval does not match its request and human decision history.")
    if gate_id == "G3":
        validate_autonomy_g3_audit(gate, gate_events[-2], gate_events[-1])
    if gate_id != "G1":
        contents = verify_gate_artifacts(s, gate_id, gate)
        if gate_id == "G3":
            assert_autonomy_g3_binding(s, gate, contents)
        return
    baseline = gate.get("baseline")
    event = gate_events[-1]
    if not baseline or baseline != event.get("baseline") or gate.get("manifest_sha256") != event.get("manifest_sha256"):
        raise SdlcError("G1 approval has no matching immutable baseline.")
    manifest, requirements = load_baseline(s, baseline)
    if {path: entry["sha256"] for path, entry in manifest["artifacts"].items()} != hashes:
        raise SdlcError("G1 baseline artifact hashes do not match the approval.")
    # G1 approval promotes reviewed requirements and closes CRs in the live registers.
    approved_requirements = [
        dict(req, status="baselined") if req["status"] in ("draft", "change-pending") else req
        for req in requirements
    ]
    if approved_requirements != s.requirements:
        raise SdlcError("G1 live requirements differ from the approved baseline.")
    for path, digest in hashes.items():
        # The CR log evolves; its reviewed copy was verified above and the CR under review is verified separately.
        if path not in (REQUIREMENTS_ARTIFACT, CR_ARTIFACT) and artifact_digest(artifact_bytes(s, path), path) != digest:
            raise SdlcError(f"G1 artifact changed: {path}.")


def assess_change_gates(s: Store, cr: dict, assessments: list[list[str]], rationale: str) -> dict:
    if not rationale.strip():
        raise SdlcError("Provide a non-blank --rationale for the impact and risk assessment.")
    declared = dict(assessments)
    if len(declared) != len(assessments):
        raise SdlcError("Provide at most one --gate-impact assessment per gate.")
    gate_ids = ("G1", "G2", "G3")
    if set(declared).difference(gate_ids):
        raise SdlcError("--gate-impact applies only to G1, G2 and G3.")
    for gate_id, impact in declared.items():
        if impact not in ("unchanged", "affected", "unknown"):
            raise SdlcError(f"Invalid {gate_id} impact: use unchanged, affected, or unknown.")
    events = s.history()
    if cr["status"] not in ("approved", "baselined"):
        raise SdlcError("Gate assessment requires a human-approved change request.")
    if issues := cr_audit_issues(cr, events):
        raise SdlcError(issues[0])
    verify_cr_document(cr, artifact_bytes(s, cr["document"]))

    decisions = {}
    for gate_id in gate_ids:
        impact = declared.get(gate_id, "unknown")
        if impact != "unchanged":
            decisions[gate_id] = {"decision": "request", "reason": f"Impact or relevant risk is {impact}."}
            continue
        try:
            reuse_gate_evidence(s, gate_id, events)
        except SdlcError as exc:
            decisions[gate_id] = {"decision": "request", "reason": str(exc)}
        else:
            decisions[gate_id] = {"decision": "reuse", "reason": "Reviewed evidence and relevant risks unchanged."}
    return {
        "rationale": rationale.strip(),
        "gates": decisions,
        "request_order": [gate for gate, result in decisions.items() if result["decision"] == "request"],
        "release": "G4 and each deployment still require separate human approval.",
    }


def repository_impact_candidates(
    s: Store, ids: set[str], explicit: list[str], cr_document: str | None = None,
) -> dict:
    refs = re.compile(r"\bREQ-[0-9]+\b", re.IGNORECASE)
    test_refs = re.compile(r"(?<![A-Za-z0-9])req_([0-9]+)(?![A-Za-z0-9])", re.IGNORECASE)
    path_refs = re.compile(
        r"(?<![A-Za-z0-9_.-])((?:[A-Za-z0-9_.-]+[/\\])+[A-Za-z0-9_.-]+\.(?:py|js|ts|cs|java))"
        r"(?![A-Za-z0-9_])",
        re.IGNORECASE,
    )
    docs, tests, adrs, code, unreadable = [], [], [], [], []
    missing_evidence = []
    docs_root = s.project_path("docs")
    requirements_root = s.project_path("requirements")
    baseline_prefix = f"{s.docs_relative('requirements', 'baselines')}/"
    traceability_path = f"{s.docs_relative('pm', 'traceability.md')}"
    source_paths, test_paths = set(), set()

    def relative_name(path: Path) -> str:
        return path.relative_to(s.root).as_posix()

    def is_test_path(path: Path) -> bool:
        relative = path.relative_to(s.root)
        parts = tuple(part.casefold() for part in relative.parts)
        filename = relative.name.casefold()
        return (
            "tests" in parts[:-1] or "test" in parts[:-1]
            or (
                len(parts) >= 3 and parts[:2] == ("sdlc", "tools")
                and filename.startswith("test_") and path.suffix.lower() in IMPACT_SOURCE_SUFFIXES
            )
            or (
                path.suffix.lower() in IMPACT_SOURCE_SUFFIXES
                and (
                    filename.startswith("test_")
                    or filename.endswith(("_test.py", ".test.js", ".test.ts", ".spec.js", ".spec.ts"))
                )
            )
        )

    def normalized_impact_path(value: str) -> str:
        windows_path = PureWindowsPath(value)
        if "\0" in value or windows_path.drive or windows_path.root:
            raise SdlcError("Impact paths must be repository-relative.")
        return validate_repo_relative_path(s.root, value.replace("\\", "/"), "impact path")

    explicit_paths = {}
    for raw_path in explicit:
        name = normalized_impact_path(raw_path)
        path = s.root / name
        if not path.is_file():
            raise SdlcError(f"Impact path is not a file in the project: {raw_path}")
        if path.suffix.lower() not in IMPACT_SOURCE_SUFFIXES:
            raise SdlcError(f"Impact path must be a supported source or test file: {raw_path}")
        explicit_paths[name] = raw_path

    def on_walk_error(error):
        error_path = Path(error.filename) if error.filename else s.root
        try:
            unreadable.append(relative_name(error_path))
        except ValueError:
            unreadable.append(error_path.name)

    for current, directories, filenames in os.walk(s.root, onerror=on_walk_error):
        directories[:] = [name for name in directories if name.casefold() not in IMPACT_IGNORED_DIRS]
        for filename in filenames:
            path = Path(current) / filename
            is_source = path.suffix.lower() in IMPACT_SOURCE_SUFFIXES
            is_test = is_test_path(path)
            if not is_source and not (path.suffix.lower() == ".md" and is_test):
                continue
            try:
                if not path.resolve().is_relative_to(s.root):
                    continue
            except OSError:
                unreadable.append(relative_name(path))
                continue
            if path_is_within(path.relative_to(s.root), docs_root.relative_to(s.root)) \
                    or path_is_within(path.relative_to(s.root), requirements_root.relative_to(s.root)):
                continue
            if is_source:
                source_paths.add(path)
            if is_test:
                test_paths.add(path)

    for name in explicit_paths:
        path = s.root / name
        if path.suffix.lower() in IMPACT_SOURCE_SUFFIXES:
            source_paths.add(path)
        if is_test_path(path):
            test_paths.add(path)

    paths = (
        set(docs_root.rglob("*.md")) | set(requirements_root.rglob("*.md"))
        | source_paths | test_paths
    )
    evidence_by_path = {}

    for path in sorted(paths):
        name = path.relative_to(s.root).as_posix()
        if (name.startswith(baseline_prefix) or name == traceability_path
                or not path.is_file() or path.suffix.lower() not in (".md", *IMPACT_SOURCE_SUFFIXES)
                or not path.resolve().is_relative_to(s.root)):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unreadable.append(name)
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            mentions = {ref.upper() for ref in refs.findall(line)}
            if path in test_paths:
                mentions.update(f"REQ-{number}" for number in test_refs.findall(line))
            for requirement_id in sorted(mentions & ids):
                evidence_by_path.setdefault(name, []).append({
                    "kind": "requirement-reference",
                    "reference": requirement_id,
                    "source": f"{name}:{line_number}",
                })
        if name in explicit_paths:
            evidence_by_path.setdefault(name, []).append({
                "kind": "explicit-path",
                "reference": explicit_paths[name].replace("\\", "/"),
                "source": "--path",
            })
        if evidence_by_path.get(name):
            if path in test_paths:
                tests.append(name)
            elif path in source_paths:
                code.append(name)
            elif name.startswith(f"{s.docs_relative('adr')}/"):
                adrs.append(name)
            else:
                docs.append(name)

    if cr_document is not None:
        document = s.project_path(cr_document)
        cr_document_name = document.relative_to(s.root).as_posix()
        try:
            cr_text = document.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unreadable.append(cr_document_name)
            cr_text = ""
            missing_evidence.append(f"Could not read the change request document: {cr_document_name}")

        for line_number, line in enumerate(cr_text.splitlines(), start=1):
            for match in path_refs.finditer(line):
                referenced_path = match.group(1)
                try:
                    name = normalized_impact_path(referenced_path)
                except SdlcError:
                    missing_evidence.append(
                        f"Change request path at {cr_document_name}:{line_number} is not repository-relative."
                    )
                    continue
                path = s.root / name
                if not path.is_file():
                    missing_evidence.append(
                        f"Change request references a missing repository file at {cr_document_name}:{line_number}."
                    )
                    continue
                if path.suffix.lower() not in IMPACT_SOURCE_SUFFIXES:
                    continue
                source_paths.add(path)
                if is_test_path(path):
                    test_paths.add(path)
                    if name not in tests:
                        tests.append(name)
                elif name not in code:
                    code.append(name)
                evidence_by_path.setdefault(name, []).append({
                    "kind": "change-request-path",
                    "reference": name,
                    "source": f"{cr_document_name}:{line_number}",
                })

    for name, raw_path in explicit_paths.items():
        if name not in evidence_by_path:
            path = s.root / name
            evidence_by_path[name] = [{
                "kind": "explicit-path",
                "reference": raw_path.replace("\\", "/"),
                "source": "--path",
            }]
            if path in test_paths:
                tests.append(name)
            else:
                code.append(name)

    if not code:
        missing_evidence.append("No source-code candidates were found; supply repository-relative paths with --path.")
    if not tests:
        missing_evidence.append("No regression-test candidates were found; supply repository-relative paths with --path.")

    return {
        "candidate_code": sorted(set(code)),
        "candidate_tests": sorted(set(tests)),
        "candidate_adrs": sorted(set(adrs)),
        "candidate_documents": sorted(set(docs)),
        "candidate_evidence": {name: evidence_by_path[name] for name in sorted(evidence_by_path)},
        "missing_evidence": sorted(set(missing_evidence)),
        "unreadable_candidates": sorted(set(unreadable)),
    }


def cmd_cr_impact(args) -> int:
    s = open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    ids = set(cr["requirements"])
    candidates = repository_impact_candidates(s, ids, args.path, cr["document"])
    known = {r["id"]: r for r in s.requirements}
    report = {
        "change_request": cr["id"],
        "requirements": {rid: known.get(rid, {"status": "not-registered"}) for rid in sorted(ids)},
        "tasks_by_status": {
            status: [
                t["id"] for t in s.tasks
                if t["status"] == status
                and (
                    ids.intersection(t["requirements"])
                    or cr["id"] in t.get("change_requests", [])
                )
            ]
            for status in TASK_STATUSES
        },
        **candidates,
        "owner_confirmed_impact": [
            {"task": task["id"], **assessment}
            for task in s.tasks
            if (assessment := latest_task_impact(task, cr["id"])) is not None
        ],
        "unresolved_scope": ["Candidate matches are not a complete blast-radius claim; owner confirmation is required."],
        "risks": ["Indirect or unreferenced dependencies may not appear in static candidate matches."],
        "deployments_to_review": s.project["deployments"],
    }
    if args.rationale is not None:
        report["gate_assessment"] = assess_change_gates(s, cr, args.gate_impact, args.rationale)
    elif args.gate_impact:
        raise SdlcError("--gate-impact requires --rationale.")
    print(json.dumps(report, indent=2))
    return 0


def cycle_time_datetime(value: object) -> _dt.datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(_dt.timezone.utc)


def cycle_time_interval(
    label: str,
    category: str,
    start_event: dict | None,
    end_event: dict | None,
    missing: list[str],
) -> dict:
    start_raw = start_event.get("at") if start_event else None
    end_raw = end_event.get("at") if end_event else None
    start = cycle_time_datetime(start_raw)
    end = cycle_time_datetime(end_raw)
    if start_event is None:
        missing.append(f"{label}: start event is unavailable.")
    elif start is None:
        missing.append(f"{label}: start timestamp is missing or invalid.")
    if end_event is None:
        missing.append(f"{label}: end event is unavailable.")
    elif end is None:
        missing.append(f"{label}: end timestamp is missing or invalid.")
    status = "measured"
    duration = None
    if start is None or end is None:
        status = "unavailable"
    elif end < start:
        status = "invalid-order"
        missing.append(f"{label}: end timestamp precedes its start timestamp.")
    else:
        duration = round((end - start).total_seconds(), 3)
    return {
        "label": label,
        "category": category,
        "start_at": start.isoformat() if start else start_raw,
        "end_at": end.isoformat() if end else end_raw,
        "duration_seconds": duration,
        "status": status,
        "_start": start,
        "_end": end,
    }


def cycle_time_duration_interval(
    label: str,
    event: dict,
    missing: list[str],
) -> dict:
    at_value = event.get("at")
    end = cycle_time_datetime(at_value)
    duration_ms = event.get("duration_ms")
    valid_duration = type(duration_ms) is int and duration_ms >= 0
    if end is None:
        missing.append(f"{label}: verification timestamp is missing or invalid.")
    if not valid_duration:
        missing.append(f"{label}: recorded verification duration is unavailable.")
    start = end - _dt.timedelta(milliseconds=duration_ms) if end and valid_duration else None
    status = "measured" if start is not None and end is not None else "unavailable"
    return {
        "label": label,
        "category": "verification",
        "start_at": start.isoformat() if start else None,
        "end_at": end.isoformat() if end else at_value,
        "duration_seconds": round(duration_ms / 1000, 3) if valid_duration else None,
        "status": status,
        "_start": start,
        "_end": end,
        "duration_ms": duration_ms if valid_duration else None,
        "result": event.get("result"),
        "stage": event.get("stage", "focused"),
    }


def cycle_time_overlaps(intervals: list[dict]) -> list[dict]:
    measured = sorted(
        (
            interval for interval in intervals
            if interval["status"] == "measured"
            and interval["_start"] is not None
            and interval["_end"] is not None
        ),
        key=lambda interval: (
            interval["_start"], interval["_end"], interval["label"]
        ),
    )
    overlaps = []
    for index, left in enumerate(measured):
        for right in measured[index + 1:]:
            start = max(left["_start"], right["_start"])
            end = min(left["_end"], right["_end"])
            if start < end:
                overlaps.append({
                    "left": left["label"],
                    "right": right["label"],
                    "start_at": start.isoformat(),
                    "end_at": end.isoformat(),
                    "duration_seconds": round((end - start).total_seconds(), 3),
                })
    return overlaps


def cycle_time_report_data(s: Store, requested_cr_id: str) -> dict:
    cr = s.find(s.change_requests, requested_cr_id, "change request")
    cr_id = cr["id"]
    try:
        events = s.history()
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read structured history for cycle-time report: {exc}") from exc

    missing = []
    notes = [
        "Only recorded tracker events and local CI provenance metadata are used; no CI logs are fetched.",
        "Interval durations are reported individually. Overlapping intervals are listed and are not summed.",
        "Project gate and sync events without a CR link are shown only as events in the observed CR window.",
    ]
    approval_matches = [
        (index, event) for index, event in enumerate(events)
        if event.get("event") == "cr-approve" and event.get("id") == cr_id
    ]
    approval_index = approval_matches[0][0] if len(approval_matches) == 1 else None
    approval_event = approval_matches[0][1] if len(approval_matches) == 1 else None
    if not approval_matches:
        missing.append(f"{cr_id}: no CR approval event is recorded.")
    elif len(approval_matches) > 1:
        missing.append(f"{cr_id}: multiple CR approval events make the start ambiguous.")

    submission_matches = [
        event for event in events
        if event.get("event") == "cr-add" and event.get("id") == cr_id
    ]
    human_waits = []
    if len(submission_matches) == 1 and approval_event is not None:
        human_waits.append(cycle_time_interval(
            f"{cr_id} submission to approval",
            "human decision wait",
            submission_matches[0],
            approval_event,
            missing,
        ))
    elif not submission_matches:
        missing.append(f"{cr_id}: no tracker submission event is recorded for its approval wait.")
    elif len(submission_matches) > 1:
        missing.append(f"{cr_id}: multiple submission events make its approval wait ambiguous.")

    linked_tasks = sorted(
        (
            task for task in s.tasks
            if cr_id in task.get("change_requests", [])
        ),
        key=lambda task: task["id"],
    )
    task_ids = {task["id"] for task in linked_tasks}

    release_matches = []
    for deployment in s.project.get("deployments", []):
        deployment_id = deployment.get("id")
        baseline_id = deployment.get("baseline_id")
        successful_events = [
            (index, event) for index, event in enumerate(events)
            if event.get("event") == "deploy-record"
            and event.get("id") == deployment_id
            and event.get("result") == "succeeded"
        ]
        if not successful_events:
            continue
        if not baseline_id:
            notes.append(
                f"{deployment_id}: deployment has no recorded requirement baseline and cannot be linked to {cr_id}."
            )
            continue
        try:
            manifest, _ = load_baseline(s, baseline_id)
        except SdlcError as exc:
            notes.append(f"{deployment_id}: baseline linkage unavailable ({exc}).")
            continue
        baseline_crs = manifest.get("change_requests", [])
        if not any(
            isinstance(change, dict) and change.get("id") == cr_id
            for change in baseline_crs
        ):
            continue
        for index, event in successful_events:
            if approval_index is None or index > approval_index:
                release_matches.append((index, event, deployment))

    release_match = min(release_matches, key=lambda match: match[0]) if release_matches else None
    release_index = release_match[0] if release_match else None
    release_event = release_match[1] if release_match else None
    deployment = release_match[2] if release_match else None
    if release_event is None:
        missing.append(
            f"{cr_id}: no successful deployment with an approved baseline containing the CR is recorded."
        )

    if approval_index is not None:
        window_end = release_index if release_index is not None else len(events)
        window = [
            (index, event) for index, event in enumerate(events)
            if approval_index < index < window_end
        ]
    else:
        window = []

    pending_gate_requests: dict[str, list[dict]] = {}
    for _, event in window:
        event_type = event.get("event")
        gate_id = event.get("gate")
        if not isinstance(gate_id, str):
            continue
        if event_type == "gate-request":
            pending_gate_requests.setdefault(gate_id, []).append(event)
        elif event_type in ("gate-approve", "gate-reject"):
            requests = pending_gate_requests.get(gate_id, [])
            if requests:
                request = requests.pop(0)
                decision = "approval" if event_type == "gate-approve" else "rejection"
                human_waits.append(cycle_time_interval(
                    f"{gate_id} request to {decision}",
                    "human decision wait",
                    request,
                    event,
                    missing,
                ))
            else:
                missing.append(f"{gate_id}: a gate decision has no preceding request in the CR window.")
    for gate_id, requests in sorted(pending_gate_requests.items()):
        for request in requests:
            human_waits.append(cycle_time_interval(
                f"{gate_id} request to decision",
                "human decision wait",
                request,
                None,
                missing,
            ))

    implementation = []
    for task in linked_tasks:
        task_events = [
            event for _, event in window
            if event.get("event") == "task-update" and event.get("id") == task["id"]
        ]
        open_starts = []
        open_reviews = []
        for event in task_events:
            status = event.get("status")
            if status == "in-progress":
                if open_starts:
                    implementation.append(cycle_time_interval(
                        f"{task['id']} implementation",
                        "implementation",
                        open_starts.pop(0),
                        None,
                        missing,
                    ))
                open_starts.append(event)
            elif status == "review":
                if open_starts:
                    implementation.append(cycle_time_interval(
                        f"{task['id']} implementation",
                        "implementation",
                        open_starts.pop(0),
                        event,
                        missing,
                    ))
                open_reviews.append(event)
            elif status == "done":
                if open_starts:
                    implementation.append(cycle_time_interval(
                        f"{task['id']} implementation",
                        "implementation",
                        open_starts.pop(0),
                        event,
                        missing,
                    ))
                if open_reviews:
                    human_waits.append(cycle_time_interval(
                        f"{task['id']} review to completion",
                        "human decision wait",
                        open_reviews.pop(0),
                        event,
                        missing,
                    ))
        for start_event in open_starts:
            implementation.append(cycle_time_interval(
                f"{task['id']} implementation",
                "implementation",
                start_event,
                None,
                missing,
            ))
        for review_event in open_reviews:
            human_waits.append(cycle_time_interval(
                f"{task['id']} review to completion",
                "human decision wait",
                review_event,
                None,
                missing,
            ))
    if not linked_tasks:
        notes.append(f"No task is explicitly linked to {cr_id}; task intervals are unavailable.")

    if deployment is not None and release_event is not None:
        deploy_requests = [
            event for index, event in enumerate(events)
            if index < release_index
            and event.get("event") == "deploy-request"
            and event.get("id") == deployment["id"]
        ]
        deploy_approvals = [
            event for index, event in enumerate(events)
            if index < release_index
            and event.get("event") == "deploy-approve"
            and event.get("id") == deployment["id"]
        ]
        if len(deploy_requests) == 1 and len(deploy_approvals) == 1:
            human_waits.append(cycle_time_interval(
                f"{deployment['id']} deployment request to approval",
                "human decision wait",
                deploy_requests[0],
                deploy_approvals[0],
                missing,
            ))
        else:
            missing.append(
                f"{deployment['id']}: deployment approval wait lacks a unique request/approval pair."
            )
        gate4_approvals = [
            (index, event) for index, event in enumerate(events)
            if event.get("event") == "gate-approve"
            and event.get("gate") == "G4"
            and (approval_index is None or index > approval_index)
            and index < release_index
        ]
        g4_approval = gate4_approvals[-1][1] if gate4_approvals else None
        release_intervals = [
            cycle_time_interval(
                f"G4 approval to {deployment['id']} successful deployment",
                "release",
                g4_approval,
                release_event,
                missing,
            ),
        ]
        if len(deploy_requests) == 1:
            release_intervals.append(cycle_time_interval(
                f"{deployment['id']} deployment request to successful deployment",
                "release",
                deploy_requests[0],
                release_event,
                missing,
            ))
    else:
        release_intervals = [cycle_time_interval(
            "G4 approval to successful deployment",
            "release",
            None,
            None,
            missing,
        )]

    end_to_end = cycle_time_interval(
        f"{cr_id} approval to first linked successful deployment",
        "end-to-end",
        approval_event,
        release_event,
        missing,
    )

    verification = []
    for _, event in window:
        if event.get("event") != "verification-run" or event.get("task_id") not in task_ids:
            continue
        label = f"{event.get('name', 'verification')} ({event.get('stage', 'focused')})"
        verification.append(cycle_time_duration_interval(label, event, missing))
        verification[-1]["result"] = event.get("result")
        verification[-1]["freshness"] = event.get("freshness")
    if linked_tasks and not verification:
        notes.append(f"No task-linked verification-run events are recorded for {cr_id}.")

    sync_events = []
    for _, event in window:
        if event.get("event") != "issues-sync":
            continue
        at = cycle_time_datetime(event.get("at"))
        if at is None:
            missing.append("A Project sync event has a missing or invalid timestamp.")
        sync_events.append({
            "checkpoint": event.get("checkpoint", "manual"),
            "at": at.isoformat() if at else event.get("at"),
            "action_count": len(event.get("action_ids", []))
            if isinstance(event.get("action_ids"), list) else None,
        })
    if sync_events:
        notes.append(
            "Sync events record completion timestamps but not start timestamps; sync elapsed durations are unavailable."
        )
    else:
        notes.append("No successful Project sync event is recorded in the observed CR window.")

    ci_evidence = []
    try:
        external_evidence = load_external_evidence(s)
    except SdlcError as exc:
        notes.append(f"External CI provenance is unavailable ({exc}).")
        external_evidence = []
    linked_deployments = {deployment["id"]} if deployment else set()
    for record in sorted(external_evidence, key=lambda item: item["id"]):
        if (
            cr_id not in record["crs"]
            and not task_ids.intersection(record["tasks"])
            and not linked_deployments.intersection(record["deployments"])
        ):
            continue
        ci_timestamp = cycle_time_datetime(record.get("recorded_at"))
        if ci_timestamp is None:
            missing.append(f"{record['id']}: CI provenance timestamp is missing or invalid.")
        ci_evidence.append({
            "id": record["id"],
            "kind": record["kind"],
            "provenance_status": record["provenance_status"],
            "source_reported_result": record["source_reported_result"],
            "recorded_at": ci_timestamp.isoformat() if ci_timestamp else record.get("recorded_at"),
        })
    if ci_evidence:
        notes.append(
            "External CI provenance has no recorded duration; no hosted CI elapsed time is inferred."
        )
    else:
        notes.append(f"No external CI provenance is linked to {cr_id} or its tasks/deployment.")

    timing_intervals = [
        *human_waits,
        *implementation,
        *verification,
        *release_intervals,
    ]
    return {
        "change_request": {
            "id": cr_id,
            "title": cr.get("title"),
            "status": cr.get("status"),
        },
        "approval_at": (
            cycle_time_datetime(approval_event.get("at")).isoformat()
            if approval_event and cycle_time_datetime(approval_event.get("at"))
            else None
        ),
        "release_deployment": (
            {
                "id": deployment["id"],
                "environment": deployment.get("env"),
                "version": deployment.get("version"),
            }
            if deployment else None
        ),
        "end_to_end": end_to_end,
        "human_waits": human_waits,
        "implementation": implementation,
        "verification": verification,
        "sync_events": sync_events,
        "ci_evidence": ci_evidence,
        "release_intervals": release_intervals,
        "overlaps": cycle_time_overlaps(timing_intervals),
        "missing": list(dict.fromkeys(missing)),
        "notes": list(dict.fromkeys(notes)),
    }


def cycle_time_intervals_markdown(intervals: list[dict]) -> list[str]:
    lines = [
        "| Interval | Start (UTC) | End (UTC) | Duration (seconds) | Status |",
        "|---|---|---|---:|---|",
    ]
    if not intervals:
        lines.append("| - | - | - | - | unavailable |")
        return lines
    for interval in intervals:
        duration = (
            f"{interval['duration_seconds']:.3f}"
            if interval["duration_seconds"] is not None else "-"
        )
        lines.append(
            f"| {markdown_table_cell(interval['label'])} | "
            f"{markdown_table_cell(interval['start_at']) or '-'} | "
            f"{markdown_table_cell(interval['end_at']) or '-'} | "
            f"{duration} | {markdown_table_cell(interval['status'])} |"
        )
    return lines


def cycle_time_report_markdown(report: dict) -> str:
    cr = report["change_request"]
    deployment = report["release_deployment"]
    deployment_label = (
        f"{deployment['id']} ({deployment['version']} to {deployment['environment']})"
        if deployment else "unavailable"
    )
    lines = [
        f"# Cycle-time report - {markdown_table_cell(cr['id'])}",
        "",
        f"Change request: **{markdown_table_cell(cr['title'])}** ({markdown_table_cell(cr['status'])})",
        f"CR approval timestamp: {markdown_table_cell(report['approval_at']) or 'unavailable'}",
        f"First linked successful deployment: {markdown_table_cell(deployment_label)}",
        "",
        "All durations come from structured timestamps or recorded verification durations. "
        "Overlapping intervals are shown separately and are never added together.",
        "",
        "## End-to-end",
        "",
        *cycle_time_intervals_markdown([report["end_to_end"]]),
        "",
        "## Human decision waits",
        "",
        *cycle_time_intervals_markdown(report["human_waits"]),
        "",
        "## Implementation",
        "",
        *cycle_time_intervals_markdown(report["implementation"]),
        "",
        "## Verification",
        "",
        *cycle_time_intervals_markdown(report["verification"]),
        "",
        "| Verification result | Freshness | Duration (ms) |",
        "|---|---|---:|",
    ]
    if report["verification"]:
        for interval in report["verification"]:
            lines.append(
                f"| {markdown_table_cell(interval.get('result')) or '-'} | "
                f"{markdown_table_cell(interval.get('freshness')) or '-'} | "
                f"{interval.get('duration_ms') if interval.get('duration_ms') is not None else '-'} |"
            )
    else:
        lines.append("| - | - | - |")
    lines.extend(["", "## Hosted CI provenance", ""])
    if report["ci_evidence"]:
        lines.extend([
            "| ID | Kind | Provenance | Source result | Recorded at (UTC) | Duration |",
            "|---|---|---|---|---|---|",
        ])
        for item in report["ci_evidence"]:
            lines.append(
                f"| {markdown_table_cell(item['id'])} | {markdown_table_cell(item['kind'])} | "
                f"{markdown_table_cell(item['provenance_status'])} | "
                f"{markdown_table_cell(item['source_reported_result']) or '-'} | "
                f"{markdown_table_cell(item['recorded_at']) or '-'} | unavailable |"
            )
    else:
        lines.append("No linked hosted CI provenance is recorded.")
    lines.extend(["", "## Project sync events", ""])
    if report["sync_events"]:
        lines.extend([
            "| Checkpoint | Recorded at (UTC) | Actions | Elapsed duration |",
            "|---|---|---:|---|",
        ])
        for item in report["sync_events"]:
            lines.append(
                f"| {markdown_table_cell(item['checkpoint'])} | "
                f"{markdown_table_cell(item['at']) or '-'} | "
                f"{item['action_count'] if item['action_count'] is not None else '-'} | unavailable |"
            )
    else:
        lines.append("No successful sync event is recorded in the observed CR window.")
    lines.extend([
        "",
        "## Release",
        "",
        *cycle_time_intervals_markdown(report["release_intervals"]),
        "",
        "## Overlapping intervals",
        "",
    ])
    if report["overlaps"]:
        lines.extend([
            "| Interval A | Interval B | Overlap start (UTC) | Overlap end (UTC) | Overlap (seconds) |",
            "|---|---|---|---|---:|",
        ])
        for item in report["overlaps"]:
            lines.append(
                f"| {markdown_table_cell(item['left'])} | {markdown_table_cell(item['right'])} | "
                f"{markdown_table_cell(item['start_at'])} | {markdown_table_cell(item['end_at'])} | "
                f"{item['duration_seconds']:.3f} |"
            )
    else:
        lines.append("No overlapping measured stage intervals were found.")
    lines.extend(["", "## Missing timestamps and evidence gaps", ""])
    if report["missing"]:
        lines.extend(f"- {markdown_table_cell(item)}" for item in report["missing"])
    else:
        lines.append("None.")
    lines.extend(["", "## Notes", ""])
    lines.extend(f"- {markdown_table_cell(item)}" for item in report["notes"])
    return "\n".join(lines) + "\n"


def cmd_cr_timing(args) -> int:
    s = open_store(args)
    report = cycle_time_report_data(s, args.id)
    text = cycle_time_report_markdown(report)
    cr_id = report["change_request"]["id"]
    requested = Path(args.out) if args.out else Path(
        s.docs_relative("pm", f"cycle-time-{cr_id}.md")
    )
    if requested.is_absolute():
        try:
            relative = requested.relative_to(s.root)
        except ValueError as exc:
            raise SdlcError("--out must be inside the project directory.") from exc
    else:
        relative = requested
    if not relative.parts or any(part == ".." for part in relative.parts):
        raise SdlcError("--out must be a project-relative path without parent traversal.")
    target = s.project_path(relative)
    if target.resolve().is_relative_to((s.root / ".sdlc").resolve()):
        raise SdlcError("--out must not target SDLC tracker state under .sdlc.")
    refuse_symlink_components(s.root, target, "Cycle-time report path")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.resolve().is_relative_to(s.root.resolve()):
            raise SdlcError("--out must resolve inside the project directory.")
        target.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise SdlcError(f"Cannot write cycle-time report {target}: {exc}") from exc
    print(f"Wrote {target.relative_to(s.root).as_posix()}")
    return 0


def cmd_cr_classify(args) -> int:
    s = open_store(args)
    cr_id = args.id.upper()
    by, rationale = args.by.strip(), args.rationale.strip()
    if not by or not rationale:
        raise SdlcError(f"{cr_id} requires a named decision maker and a non-blank rationale.")

    def eligible_cr() -> dict:
        cr = s.find(s.change_requests, cr_id, "change request")
        events = s.history()
        if cr.get("status") != "approved" or cr_audit_issues(cr, events):
            raise SdlcError(f"{cr_id} must have a valid human approval before classification.")
        if neutral_classification(cr, events) is not None:
            raise SdlcError(f"{cr_id} already has a requirement-neutral classification.")
        verify_cr_document(cr, artifact_bytes(s, cr["document"]))
        require_no_cr_revisions(s, cr_id, events)
        require_unchanged_cr_scope(s, cr, approved_register_for_neutral_cr(s))
        return cr

    cr = eligible_cr()
    print(f"{cr_id}: {cr['title']}; review {cr['document']} and confirm its requirement scope is unchanged.")
    confirm_human(f"CLASSIFY {cr_id} REQUIREMENT-NEUTRAL")
    s.load_all()
    current = eligible_cr()
    if current != cr:
        raise SdlcError(f"{cr_id} changed during confirmation. Review it again.")
    decision = {"kind": args.classification, "by": by, "at": now(), "rationale": rationale}
    current["classification"] = decision
    s._save(CR_FILENAME, s.change_requests)
    s.log("cr-classify", id=cr_id, at=decision["at"], classification=decision,
          requirements=current["requirements"], document_hash=current["document_hash"])
    print(f"{cr_id} classified as requirement-neutral by {by}; request G1 to baseline it.")
    return 0


def cmd_cr_decide(args) -> int:
    s = open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    by = args.by.strip()
    if not by:
        raise SdlcError(f"{cr['id']} requires a non-blank approver name (--by).")
    if cr["status"] not in ("triaged", "proposed"):
        raise SdlcError(
            f"{cr['id']} must be triaged before human approval or rejection; "
            "legacy proposed requests remain eligible."
        )
    if args.action == "approve":
        document_hash = artifact_digest(artifact_bytes(s, cr["document"]), cr["document"])
    else:
        document_hash = None
    print(f"{cr['id']}: {cr['title']} ({', '.join(cr['requirements'])}); review {cr['document']}.")
    confirm_human(f"{args.action.upper()} {cr['id']}")
    s.load_all()
    current = s.find(s.change_requests, cr["id"], "change request")
    if current != cr:
        raise SdlcError(f"{cr['id']} changed during confirmation. Review it again.")
    if document_hash is not None and artifact_digest(
        artifact_bytes(s, current["document"]), current["document"]
    ) != document_hash:
        raise SdlcError(f"{cr['id']} document changed during confirmation. Review it again.")
    at = now()
    current.update(status="approved" if args.action == "approve" else "rejected",
                   decided_by=by, decided_at=at, note=args.note or "", document_hash=document_hash)
    s._save(CR_FILENAME, s.change_requests)
    s.log(f"cr-{args.action}", id=cr["id"], by=by, note=current["note"], at=at, document_hash=document_hash)
    print(f"{cr['id']} {current['status']} by {by}.")
    return 0


# --------------------------------------------------------------- requirements

def authorize_requirement_edit(s: Store, req_id: str, cr_id: str | None) -> str | None:
    events = s.history()
    if not cr_id:
        if s.approved("G1") or any(e["event"] == "gate-approve" and e.get("gate") == "G1" for e in events):
            raise SdlcError(f"{req_id} requires --cr naming an approved change request after the first G1.")
        return None
    cr = s.find(s.change_requests, cr_id, "change request")
    if cr["status"] != "approved" or cr_audit_issues(cr, events):
        raise SdlcError(f"{cr['id']} has no valid pending-baseline approval for requirement edits.")
    if neutral_classification(cr, events) is not None:
        raise SdlcError(f"{cr['id']} is requirement-neutral and cannot authorize requirement revisions.")
    if req_id not in cr["requirements"]:
        raise SdlcError(f"{cr['id']} does not cover {req_id}.")
    path = cr["document"]
    verify_cr_document(cr, artifact_bytes(s, path))
    return cr["id"]


def record_requirement_revision(s: Store, req: dict, old: dict, cr_id: str | None, event: str) -> list[str]:
    fields = {key: {"old": old.get(key), "new": req.get(key)}
              for key in sorted(old.keys() | req.keys())
              if key not in {"id", "created_at", "revision", "history"} and old.get(key) != req.get(key)}
    if not fields:
        raise SdlcError("Nothing to update.")
    revision = req.get("revision", 0 if event == "req-add" else 1) + 1
    entry = {"revision": revision, "cr": cr_id, "at": now(), "changes": fields}
    req["revision"] = revision
    req.setdefault("history", []).append(entry)
    if event == "req-add":
        s.requirements.append(req)
    s._save("requirements.json", s.requirements)
    s.log(event, id=req["id"], **entry)
    return list(fields)


def normalized_requirement_area(value: str | None) -> str | None:
    if value is None:
        return None
    area = value.strip()
    if not area:
        raise SdlcError("Requirement area cannot be blank.")
    return area


def effective_requirement_maturity(requirement: dict) -> str:
    if "maturity" in requirement:
        return requirement["maturity"]
    return "agreed" if requirement.get("status") == "baselined" else "proposed"


def requirement_owners(requirement: dict) -> list[str]:
    owners = requirement.get("owners", [])
    if not isinstance(owners, list) or any(
        not isinstance(owner, str) or not owner.strip() for owner in owners
    ):
        raise SdlcError(f"{requirement['id']} has invalid owner records.")
    normalized = [owner.strip() for owner in owners]
    if len({owner.casefold() for owner in normalized}) != len(normalized):
        raise SdlcError(f"{requirement['id']} has duplicate owners.")
    return normalized


def requirement_endorsements(requirement: dict) -> list[dict]:
    endorsements = requirement.get("endorsements", [])
    if not isinstance(endorsements, list) or any(not isinstance(item, dict) for item in endorsements):
        raise SdlcError(f"{requirement['id']} has invalid endorsement records.")
    owners = {owner.casefold() for owner in requirement_owners(requirement)}
    for endorsement in endorsements:
        owner = endorsement.get("owner")
        decision = endorsement.get("decision")
        recorded_at = endorsement.get("at")
        if (
            not isinstance(owner, str)
            or owner.casefold() not in owners
            or decision not in REQ_ENDORSEMENT_DECISIONS
            or not isinstance(recorded_at, str)
            or not recorded_at.strip()
        ):
            raise SdlcError(f"{requirement['id']} has an invalid owner endorsement.")
    return endorsements


def record_requirement_control_change(
    s: Store, req: dict, old: dict, cr_id: str | None, event: str
) -> None:
    if cr_id and req["status"] == "baselined":
        req["status"] = "change-pending"
    changed = record_requirement_revision(s, req, old, cr_id, event)
    print(f"Updated {req['id']} ({', '.join(changed)}) -> status {req['status']}")


def cmd_req_maturity(args) -> int:
    s = open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    if args.clear_deferral and (
        args.defer_reason is not None or args.target_release is not None
    ):
        raise SdlcError("--clear-deferral cannot be combined with deferral values.")
    if (args.defer_reason is None) != (args.target_release is None):
        raise SdlcError("--defer-reason and --target-release must be supplied together.")
    reason = args.defer_reason.strip() if args.defer_reason is not None else None
    target_release = args.target_release.strip() if args.target_release is not None else None
    if args.defer_reason is not None and (not reason or not target_release):
        raise SdlcError("Deferral reason and target release cannot be blank.")

    old = req.copy()
    if args.clear_deferral:
        if not req.get("deferral_reason") and not req.get("target_release"):
            raise SdlcError(f"{req['id']} is not deferred.")
        req["deferral_reason"] = None
        req["target_release"] = None
    elif reason is not None:
        req["deferral_reason"] = reason
        req["target_release"] = target_release

    if args.value == "agreed":
        owners = requirement_owners(req)
        if not owners:
            raise SdlcError(f"{req['id']} needs at least one assigned owner before it can be agreed.")
        endorsements = requirement_endorsements(req)
        latest = {item["owner"].casefold(): item["decision"] for item in endorsements}
        missing = [owner for owner in owners if latest.get(owner.casefold()) != "endorsed"]
        if missing:
            raise SdlcError(
                f"{req['id']} cannot be agreed until every assigned owner endorses it: "
                f"{', '.join(missing)}."
            )
    req["maturity"] = args.value
    record_requirement_control_change(s, req, old, cr_id, "req-maturity")
    return 0


def cmd_req_owner(args) -> int:
    s = open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    owner = args.add if args.add is not None else args.remove
    owner = owner.strip()
    if not owner:
        raise SdlcError("Owner name cannot be blank.")
    old = req.copy()
    owners = requirement_owners(req)
    matched = next((name for name in owners if name.casefold() == owner.casefold()), None)
    if args.add is not None:
        if matched is not None:
            raise SdlcError(f"{req['id']} already has owner {matched}.")
        owners.append(owner)
    else:
        if matched is None:
            raise SdlcError(f"{req['id']} does not have owner {owner}.")
        owners.remove(matched)
    req["owners"] = owners
    req["endorsements"] = []
    if effective_requirement_maturity(old) == "agreed":
        req["maturity"] = "in-discussion"
    record_requirement_control_change(s, req, old, cr_id, "req-owner")
    return 0


def cmd_req_endorse(args) -> int:
    s = open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    owner = args.by.strip()
    if not owner:
        raise SdlcError("Owner name cannot be blank.")
    owners = requirement_owners(req)
    assigned = next((name for name in owners if name.casefold() == owner.casefold()), None)
    if assigned is None:
        raise SdlcError(f"{owner} is not an assigned owner of {req['id']}.")

    old = req.copy()
    endorsements = requirement_endorsements(req)
    endorsements = [
        item for item in endorsements if item["owner"].casefold() != assigned.casefold()
    ]
    endorsements.append({"owner": assigned, "decision": args.decision, "at": now()})
    req["endorsements"] = endorsements
    if args.decision == "changes-requested":
        req["maturity"] = "in-discussion"
    record_requirement_control_change(s, req, old, cr_id, "req-endorse")
    return 0


def discussion_records(s: Store) -> tuple[list[dict], list[dict]]:
    if not isinstance(s.discussions, dict):
        raise SdlcError("Requirement discussion state must be an object.")
    questions = s.discussions.get("questions")
    decisions = s.discussions.get("decisions")
    if not isinstance(questions, list) or not isinstance(decisions, list):
        raise SdlcError("Requirement discussion state needs question and decision lists.")
    return questions, decisions


def unique_linked_ids(values: list[str], label: str) -> list[str]:
    result = []
    seen = set()
    for value in values:
        normalized = value.strip().upper()
        if not normalized:
            raise SdlcError(f"{label} IDs cannot be blank.")
        if normalized in seen:
            raise SdlcError(f"Duplicate {label} ID {normalized}.")
        seen.add(normalized)
        result.append(normalized)
    return result


def cmd_discussion_question_add(args) -> int:
    s = open_store(args)
    questions, _ = discussion_records(s)
    requirements = unique_linked_ids(args.req, "requirement")
    for req_id in requirements:
        s.find(s.requirements, req_id, "requirement")
    question_id = next_id(questions, "Q")
    question = {
        "id": question_id,
        "text": args.text.strip(),
        "blocking": args.blocking,
        "requirements": requirements,
        "source": args.source.strip(),
        "recommended_default": args.default.strip() if args.default else None,
        "owner": args.owner.strip(),
        "status": "open",
        "answer": None,
        "responder": None,
        "created_at": now(),
        "answered_at": None,
    }
    if not question["text"] or not question["source"] or not question["owner"]:
        raise SdlcError("Question text, source and owner cannot be blank.")
    questions.append(question)
    s.save_discussions()
    s.log("discussion-question-add", record=question)
    print(f"Added {question_id} [open] linked to {', '.join(requirements)}.")
    return 0


def cmd_discussion_question_answer(args) -> int:
    s = open_store(args)
    questions, _ = discussion_records(s)
    question = s.find(questions, args.id.upper(), "question")
    if question.get("status") != "open":
        raise SdlcError(f"{question['id']} is not open; reopen it before recording another answer.")
    answer = args.answer.strip()
    responder = args.by.strip()
    if not answer or not responder:
        raise SdlcError("Question answer and responder cannot be blank.")
    previous = question.copy()
    question.update({
        "status": "answered",
        "answer": answer,
        "responder": responder,
        "answered_at": now(),
    })
    s.save_discussions()
    s.log("discussion-question-answer", id=question["id"], previous=previous, record=question)
    print(f"Answered {question['id']} by {responder}.")
    return 0


def cmd_discussion_question_reopen(args) -> int:
    s = open_store(args)
    questions, _ = discussion_records(s)
    question = s.find(questions, args.id.upper(), "question")
    if question.get("status") != "answered":
        raise SdlcError(f"{question['id']} is not answered and cannot be reopened.")
    by = args.by.strip()
    rationale = args.rationale.strip()
    if not by or not rationale:
        raise SdlcError("Question reopening requires a named owner and rationale.")
    previous = question.copy()
    question.update({
        "status": "open",
        "answer": None,
        "responder": None,
        "answered_at": None,
    })
    s.save_discussions()
    s.log(
        "discussion-question-reopen",
        id=question["id"],
        by=by,
        rationale=rationale,
        previous=previous,
        record=question,
    )
    print(f"Reopened {question['id']} by {by}.")
    return 0


def cmd_discussion_question_list(args) -> int:
    s = open_store(args)
    questions, _ = discussion_records(s)
    for question in questions:
        blocking = "blocking" if question.get("blocking") else "non-blocking"
        print(
            f"{question['id']} [{question['status']}, {blocking}] "
            f"REQs: {', '.join(question.get('requirements', []))} - {question['text']}"
        )
        print(f"  Owner: {question.get('owner')}; source: {question.get('source')}")
        if question.get("recommended_default"):
            print(f"  Recommended default (not accepted): {question['recommended_default']}")
        if question.get("answer"):
            print(
                f"  Answer: {question['answer']} "
                f"({question.get('responder')}, {question.get('answered_at')})"
            )
    if not questions:
        print("No requirement questions.")
    return 0


def cmd_discussion_decision_add(args) -> int:
    s = open_store(args)
    questions, decisions = discussion_records(s)
    requirement_ids = unique_linked_ids(args.req, "requirement")
    question_ids = unique_linked_ids(args.question, "question")
    if not requirement_ids and not question_ids:
        raise SdlcError("A decision must link to at least one question or requirement.")
    for req_id in requirement_ids:
        s.find(s.requirements, req_id, "requirement")
    for question_id in question_ids:
        s.find(questions, question_id, "question")
    by = args.by.strip()
    outcome = args.outcome.strip()
    rationale = args.rationale.strip()
    if not by or not outcome or not rationale:
        raise SdlcError("Decision outcome, rationale and decision maker cannot be blank.")
    timestamp = now()
    decision = {
        "id": next_id(decisions, "D"),
        "outcome": outcome,
        "rationale": rationale,
        "requirements": requirement_ids,
        "questions": question_ids,
        "created_by": by,
        "created_at": timestamp,
        "updated_by": by,
        "updated_at": timestamp,
    }
    decisions.append(decision)
    s.save_discussions()
    s.log("discussion-decision-add", record=decision)
    print(f"Added {decision['id']} linked to questions/requirements.")
    return 0


def cmd_discussion_decision_update(args) -> int:
    s = open_store(args)
    _, decisions = discussion_records(s)
    decision = s.find(decisions, args.id.upper(), "decision")
    if args.outcome is None and args.rationale is None:
        raise SdlcError("Provide --outcome or --rationale to update the decision.")
    by = args.by.strip()
    if not by:
        raise SdlcError("Decision maker cannot be blank.")
    previous = decision.copy()
    if args.outcome is not None:
        outcome = args.outcome.strip()
        if not outcome:
            raise SdlcError("Decision outcome cannot be blank.")
        decision["outcome"] = outcome
    if args.rationale is not None:
        rationale = args.rationale.strip()
        if not rationale:
            raise SdlcError("Decision rationale cannot be blank.")
        decision["rationale"] = rationale
    decision["updated_by"] = by
    decision["updated_at"] = now()
    s.save_discussions()
    s.log(
        "discussion-decision-update",
        id=decision["id"],
        previous=previous,
        record=decision,
    )
    print(f"Updated {decision['id']} by {by}.")
    return 0


def cmd_discussion_decision_list(args) -> int:
    s = open_store(args)
    _, decisions = discussion_records(s)
    for decision in decisions:
        links = [*decision.get("questions", []), *decision.get("requirements", [])]
        print(
            f"{decision['id']} [{', '.join(links)}] {decision['outcome']} "
            f"(updated by {decision.get('updated_by')} at {decision.get('updated_at')})"
        )
        print(f"  Rationale: {decision['rationale']}")
    if not decisions:
        print("No requirement decisions.")
    return 0


def cmd_req_add(args) -> int:
    s = open_store(args)
    req_id = args.id.upper() if args.id else next_id(s.requirements, "REQ")
    if any(r["id"] == req_id for r in s.requirements):
        raise SdlcError(f"{req_id} already exists")
    cr_id = authorize_requirement_edit(s, req_id, args.cr)
    req = {
        "id": req_id,
        "title": args.title,
        "type": args.type,
        "priority": args.priority,
        "status": "change-pending" if cr_id else "draft",
        "maturity": "proposed",
        "owners": [],
        "endorsements": [],
        "deferral_reason": None,
        "target_release": None,
        "source": args.source or "",
        "acceptance": args.acceptance or [],
        "created_at": now(),
    }
    for field in ("rationale", "verification"):
        value = getattr(args, field)
        if value is not None:
            req[field] = value
    area = normalized_requirement_area(args.area)
    if area is not None:
        req["area"] = area
    record_requirement_revision(s, req, {}, cr_id, "req-add")
    print(f"Added {req_id} [{req['status']}] {args.title}")
    if cr_id:
        print(f"Recorded under {cr_id}; re-request G1 (see /sdlc-change).")
    return 0


def cmd_req_update(args) -> int:
    s = open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    cr_id = authorize_requirement_edit(s, req["id"], args.cr)
    old = req.copy()
    for field in ("title", "priority", "type", "source", "rationale", "verification"):
        value = getattr(args, field)
        if value is not None:
            req[field] = value
    area = normalized_requirement_area(args.area)
    if area is not None:
        req["area"] = area
    if args.acceptance:
        req["acceptance"] = list(req.get("acceptance", [])) + args.acceptance
    elif args.replace_acceptance:
        req["acceptance"] = args.replace_acceptance
    if args.status:
        req["status"] = args.status
    elif cr_id and req != old and req["status"] == "baselined":
        req["status"] = "change-pending"
    if (
        req != old
        and req["status"] != "removed"
        and effective_requirement_maturity(old) == "agreed"
    ):
        req["maturity"] = "in-discussion"
        req["endorsements"] = []
    changed = record_requirement_revision(s, req, old, cr_id, "req-update")
    print(f"Updated {req['id']} ({', '.join(changed)}) -> status {req['status']}")
    return 0


def cmd_req_list(args) -> int:
    s = open_store(args)
    area = normalized_requirement_area(args.area)
    for r in s.requirements:
        if args.status and r["status"] != args.status:
            continue
        if area is not None and (r.get("area") or "").casefold() != area.casefold():
            continue
        owners = ", ".join(requirement_owners(r)) or "-"
        deferred = (
            f"; deferred to {r.get('target_release') or 'unspecified'}"
            f" (reason: {r.get('deferral_reason')})"
            if r.get("deferral_reason") else ""
        )
        print(
            f"{r['id']:<8} {r['priority']:<6} {r['status']:<14} {r['type']:<14} "
            f"{r['title']} | maturity={effective_requirement_maturity(r)}; owners={owners}{deferred}"
        )
    return 0


def cmd_req_history(args) -> int:
    s = open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    print(json.dumps({"id": req["id"], "revision": req.get("revision", 1),
                      "history": req.get("history", [])}, indent=2))
    return 0


def report_requirement_groups(
    requirements: list[dict], status_for
) -> list[str]:
    if not requirements:
        return ["_None._", ""]
    groups: dict[str, tuple[str, list[dict]]] = {}
    for requirement in requirements:
        raw_area = requirement.get("area")
        area = raw_area.strip() if isinstance(raw_area, str) and raw_area.strip() else "General"
        key = area.casefold()
        if key not in groups:
            groups[key] = (area, [])
        groups[key][1].append(requirement)

    lines = []
    for _, (area, group) in sorted(groups.items()):
        lines.extend((
            f"#### {markdown_table_cell(area)}",
            "",
            "| ID | Status | Priority | Type | Title | Acceptance criteria |",
            "|---|---|---|---|---|---|",
        ))
        for requirement in sorted(group, key=lambda item: item["id"]):
            values = (
                requirement["id"],
                status_for(requirement),
                requirement.get("priority"),
                requirement.get("type"),
                requirement.get("title"),
                requirement.get("acceptance"),
            )
            lines.append("| " + " | ".join(markdown_table_cell(value) for value in values) + " |")
        lines.append("")
    return lines


def baseline_cr_requirements(
    cr_id: str, previous: dict[str, dict], current: dict[str, dict]
) -> dict[str, list[str]]:
    affected = {
        requirement["id"]: requirement
        for requirement in current.values()
        if any(revision.get("cr") == cr_id for revision in requirement.get("history", []))
    }
    categories = {"added": [], "changed": [], "removed": []}
    for req_id, requirement in sorted(affected.items()):
        old = previous.get(req_id)
        if requirement.get("status") == "removed":
            categories["removed"].append(req_id)
        elif old is None or old.get("status") == "removed":
            categories["added"].append(req_id)
        else:
            categories["changed"].append(req_id)
    return categories


def requirements_history_markdown(s: Store) -> str:
    lines = [
        f"# Requirements history - {markdown_table_cell(s.project['name'])}",
        "",
        "## Source documents",
        "",
    ]
    sources = s.project.get("requirement_sources", [])
    if sources:
        lines.extend(f"- `{markdown_table_cell(source)}`" for source in sources)
    else:
        lines.append("_No source documents are recorded._")

    baselines = baseline_events(s)
    ordered = sorted(baselines.items(), key=lambda item: baseline_number(item[0]))
    snapshots = []
    audit_events = s.history()
    for baseline_id, event in ordered:
        manifest, register = read_baseline(s, baseline_id, event)
        if issues := baseline_change_request_issues(s, baseline_id, manifest, event, audit_events):
            raise SdlcError(issues[0])
        snapshots.append((baseline_id, manifest, register))

    lines.extend(("", "## Approved baselines", ""))
    if not snapshots:
        lines.append("_No approved requirement baseline is recorded._")
    previous: dict[str, dict] = {}
    for index, (baseline_id, manifest, register) in enumerate(snapshots):
        baseline_requirements_by_id = {requirement["id"]: requirement for requirement in register}
        initial = index == 0
        title = "Initial approved requirement set" if initial else "Approved requirement changes"
        lines.extend((
            f"### {baseline_id} - {title}",
            "",
            f"- Approved by: {markdown_table_cell(manifest['approved_by'])}",
            f"- Approved at: {markdown_table_cell(manifest['approved_at'])}",
            "",
        ))
        if existing_code_commit := manifest.get("existing_code_commit"):
            lines.extend((f"- Existing code commit: `{existing_code_commit}`", ""))
        if initial:
            lines.extend(("#### Initial approved requirement set", ""))
            lines.extend(report_requirement_groups(
                register,
                lambda requirement: "Removed" if requirement.get("status") == "removed" else "Included",
            ))

        snapshot_crs: dict[str, dict] = {}
        if CR_ARTIFACT in manifest.get("artifacts", {}):
            cr_path = (
                f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}/files/{CR_ARTIFACT}"
            )
            snapshot_crs = {
                cr["id"]: cr for cr in json.loads(artifact_bytes(s, cr_path))
            }
        included_crs = manifest.get("change_requests", [])
        if not included_crs:
            lines.extend(("_No tracker-approved change requests were included._", ""))
        for manifest_cr in included_crs:
            cr_id = manifest_cr["id"]
            cr = snapshot_crs.get(cr_id, {})
            lines.extend((
                f"#### {cr_id}: {markdown_table_cell(cr.get('title', 'Change request'))}",
                "",
                f"- Requested by: {markdown_table_cell(cr.get('requester', 'not recorded'))}",
                f"- Approved by: {markdown_table_cell(manifest_cr.get('decided_by', 'not recorded'))}",
                f"- Decision time: {markdown_table_cell(manifest_cr.get('decided_at', 'not recorded'))}",
                f"- Baseline status: baselined in {baseline_id}",
            ))
            if classification := manifest_cr.get("classification"):
                lines.append(
                    f"- Classification: requirement-neutral by "
                    f"{markdown_table_cell(classification.get('by'))} at "
                    f"{markdown_table_cell(classification.get('at'))}; rationale: "
                    f"{markdown_table_cell(classification.get('rationale'))}"
                )
            changes = baseline_cr_requirements(cr_id, previous, baseline_requirements_by_id)
            for category in ("added", "changed", "removed"):
                descriptions = [
                    f"`{req_id}` {markdown_table_cell(baseline_requirements_by_id.get(req_id, previous.get(req_id, {})).get('title', ''))}"
                    for req_id in changes[category]
                ]
                lines.append(f"- Requirements {category}: {', '.join(descriptions) if descriptions else 'none'}")
            lines.append("")

        deployments = [
            deployment for deployment in s.project.get("deployments", [])
            if deployment.get("baseline_id") == baseline_id
        ]
        lines.extend(("#### Deployments", ""))
        if deployments:
            lines.extend(
                f"- {deployment['id']}: {deployment_status_label(deployment)} - {deployment['version']} to "
                f"{deployment['env']}"
                for deployment in sorted(deployments, key=lambda item: item["id"])
            )
        else:
            lines.append("_No deployments recorded this baseline._")
        lines.append("")
        previous = baseline_requirements_by_id

    historical_crs = sorted(
        (cr for cr in s.change_requests if cr.get("status") == "historical"),
        key=lambda cr: (cr.get("decided_on", ""), cr["id"]),
    )
    lines.extend(("## Historical change requests", ""))
    if not historical_crs:
        lines.append("_No imported historical change requests are recorded._")
    else:
        for cr in historical_crs:
            if issues := cr_audit_issues(cr, audit_events, s):
                raise SdlcError(issues[0])
            requirements = ", ".join(f"`{rid}`" for rid in cr.get("requirements", [])) or "none recorded"
            lines.extend((
                f"### {cr['id']}: {markdown_table_cell(cr['title'])}",
                "",
                "**Approved outside the tracker; not a tracker-approved baseline change.**",
                "",
                f"- Requested by: {markdown_table_cell(cr['requester'])}",
                f"- External decision date: {markdown_table_cell(cr['decided_on'])}",
                f"- Requirements: {requirements}",
                "",
            ))

    unlinked = [
        deployment for deployment in s.project.get("deployments", [])
        if not deployment.get("baseline_id")
    ]
    if unlinked:
        lines.extend(("## Deployments without a recorded baseline", ""))
        lines.extend(
            f"- {deployment['id']}: {deployment_status_label(deployment)} - {deployment['version']} to "
            f"{deployment['env']}"
            for deployment in sorted(unlinked, key=lambda item: item["id"])
        )
        lines.append("")

    lines.extend(("## Current requirement set", ""))
    lines.extend(report_requirement_groups(
        s.requirements, lambda requirement: requirement.get("status", "unknown")
    ))
    return "\n".join(lines).rstrip() + "\n"


def cmd_req_report(args) -> int:
    s = open_store(args)
    requested = Path(args.out)
    if requested.is_absolute():
        try:
            relative = requested.relative_to(s.root)
        except ValueError as exc:
            raise SdlcError("--out must be inside the project directory.") from exc
    else:
        relative = requested
    if not relative.parts or any(part == ".." for part in relative.parts):
        raise SdlcError("--out must be a project-relative path without parent traversal.")
    target = s.project_path(relative)
    target_relative = target.relative_to(s.root)
    if target.resolve().is_relative_to((s.root / ".sdlc").resolve()):
        raise SdlcError("--out must not target SDLC tracker state under .sdlc.")
    current = s.root
    for part in target_relative.parts:
        current = current / part
        if current.is_symlink():
            raise SdlcError(
                f"Report output path must not contain symlinks: {target_relative.as_posix()}"
            )
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.resolve().is_relative_to(s.root.resolve()):
            raise SdlcError("--out must resolve inside the project directory.")
        target.write_text(requirements_history_markdown(s), encoding="utf-8")
    except OSError as exc:
        raise SdlcError(
            f"Cannot write requirements history report {target_relative.as_posix()}: {exc}"
        ) from exc
    print(f"Wrote {target_relative.as_posix()}")
    return 0


def discussion_round_root(s: Store) -> Path:
    root = s.project_path(s.docs_relative("requirements", "discussions"))
    refuse_symlink_components(s.root, root, "Discussion-round path")
    return root


def refuse_symlink_components(root: Path, target: Path, label: str) -> None:
    try:
        relative = target.relative_to(root)
    except ValueError as exc:
        raise SdlcError(f"{label} must remain inside the project.") from exc
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise SdlcError(f"{label} must not contain symlinks: {current}")
    if not target.resolve().is_relative_to(root.resolve()):
        raise SdlcError(f"{label} must remain inside the project.")


def round_source_bytes(s: Store, source: str, *, optional: bool = False) -> bytes | None:
    path = s.project_path(source)
    refuse_symlink_components(s.root, path, "Discussion-round source")
    if not path.exists():
        if optional:
            return None
        raise SdlcError(f"Required discussion-round source is missing: {source}")
    if not path.is_file():
        raise SdlcError(f"Discussion-round source must be a regular file: {source}")
    try:
        return path.read_bytes()
    except OSError as exc:
        raise SdlcError(f"Cannot read discussion-round source {source}: {exc}") from exc


def round_manifest_ids(values: object, label: str, prefix: str) -> list[str]:
    if not isinstance(values, list) or any(
        not isinstance(value, str) or not re.fullmatch(rf"{prefix}-\d+", value)
        for value in values
    ):
        raise SdlcError(f"Discussion-round manifest has invalid {label} IDs.")
    if len(set(values)) != len(values):
        raise SdlcError(f"Discussion-round manifest has duplicate {label} IDs.")
    return values


def load_discussion_round(
    s: Store, round_id: str
) -> tuple[dict, list[dict], dict]:
    round_id = round_id.upper()
    if not re.fullmatch(r"RD-\d+", round_id):
        raise SdlcError(f"Invalid discussion-round ID {round_id!r}; expected RD-<number>.")
    rounds_root = discussion_round_root(s)
    directory = rounds_root / round_id
    refuse_symlink_components(s.root, directory, "Discussion-round directory")
    if not directory.is_dir():
        raise SdlcError(f"Unknown discussion round {round_id}.")
    manifest_path = directory / "manifest.json"
    refuse_symlink_components(s.root, manifest_path, "Discussion-round manifest")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"Cannot read discussion-round manifest {round_id}: {exc}") from exc
    if not isinstance(manifest, dict):
        raise SdlcError(f"{round_id} manifest must be an object.")
    if manifest.get("version") != 1 or manifest.get("id") != round_id:
        raise SdlcError(f"{round_id} manifest has an unsupported version or mismatched ID.")
    for field in ("label", "captured_at"):
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            raise SdlcError(f"{round_id} manifest needs a non-empty {field}.")
    if not isinstance(manifest.get("summary"), str):
        raise SdlcError(f"{round_id} manifest has an invalid summary.")

    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        raise SdlcError(f"{round_id} manifest needs an artifact hash map.")
    contents = {}
    for source, metadata in artifacts.items():
        source_path = Path(source) if isinstance(source, str) else Path()
        if (
            not isinstance(source, str)
            or not source
            or source_path.is_absolute()
            or PureWindowsPath(source).drive
            or source_path.as_posix() != source
            or any(part in ("", ".", "..") for part in source_path.parts)
        ):
            raise SdlcError(f"{round_id} contains an unsafe artifact path {source!r}.")
        if (
            not isinstance(metadata, dict)
            or not isinstance(metadata.get("sha256"), str)
            or not re.fullmatch(r"[0-9a-f]{64}", metadata["sha256"])
        ):
            raise SdlcError(f"{round_id} has invalid hash metadata for {source}.")
        artifact_path = directory / "files" / source_path
        refuse_symlink_components(directory, artifact_path, "Discussion-round artifact")
        if not artifact_path.is_file():
            raise SdlcError(f"{round_id} artifact is missing: {source}.")
        try:
            content = artifact_path.read_bytes()
        except OSError as exc:
            raise SdlcError(f"Cannot read {round_id} artifact {source}: {exc}") from exc
        if hashlib.sha256(content).hexdigest() != metadata["sha256"]:
            raise SdlcError(f"{round_id} artifact changed: {source}.")
        contents[source] = content
    for required in (REQUIREMENTS_ARTIFACT, DISCUSSION_ARTIFACT):
        if required not in contents:
            raise SdlcError(f"{round_id} is missing required artifact {required}.")
    try:
        requirements = json.loads(contents[REQUIREMENTS_ARTIFACT])
        discussions = json.loads(contents[DISCUSSION_ARTIFACT])
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"{round_id} contains invalid JSON snapshot data: {exc}") from exc
    if not isinstance(requirements, list) or any(
        not isinstance(item, dict) or not isinstance(item.get("id"), str)
        for item in requirements
    ):
        raise SdlcError(f"{round_id} has an invalid requirement-register snapshot.")
    if (
        not isinstance(discussions, dict)
        or not isinstance(discussions.get("questions"), list)
        or not isinstance(discussions.get("decisions"), list)
        or any(
            not isinstance(item, dict) or not isinstance(item.get("id"), str)
            for item in discussions["questions"] + discussions["decisions"]
        )
    ):
        raise SdlcError(f"{round_id} has an invalid question/decision snapshot.")
    req_ids = round_manifest_ids(manifest.get("requirements"), "requirement", "REQ")
    question_ids = round_manifest_ids(manifest.get("questions"), "question", "Q")
    decision_ids = round_manifest_ids(manifest.get("decisions"), "decision", "D")
    if req_ids != sorted(item["id"] for item in requirements):
        raise SdlcError(f"{round_id} requirement links do not match its register snapshot.")
    if question_ids != sorted(
        item.get("id") for item in discussions["questions"] if isinstance(item, dict)
    ):
        raise SdlcError(f"{round_id} question links do not match its discussion snapshot.")
    if decision_ids != sorted(
        item.get("id") for item in discussions["decisions"] if isinstance(item, dict)
    ):
        raise SdlcError(f"{round_id} decision links do not match its discussion snapshot.")
    return manifest, requirements, discussions


def discussion_round_issues(s: Store) -> list[str]:
    errors = []
    try:
        rounds_root = discussion_round_root(s)
    except SdlcError as exc:
        return [str(exc)]
    if not rounds_root.exists():
        return errors
    if not rounds_root.is_dir():
        return [f"Discussion-round path is not a directory: {rounds_root.relative_to(s.root).as_posix()}."]
    manifests = []
    try:
        directories = sorted(rounds_root.iterdir())
    except OSError as exc:
        return [f"Cannot read discussion-round directory {rounds_root}: {exc}"]
    for directory in directories:
        if not directory.name.startswith("RD-"):
            continue
        if not re.fullmatch(r"RD-\d+", directory.name):
            errors.append(f"Invalid discussion-round directory name {directory.name!r}.")
            continue
        try:
            manifest, _, _ = load_discussion_round(s, directory.name)
        except SdlcError as exc:
            errors.append(str(exc))
            continue
        manifests.append(manifest)
    labels = {}
    for manifest in manifests:
        key = manifest["label"].casefold()
        if key in labels:
            errors.append(
                f"Discussion rounds {labels[key]} and {manifest['id']} have duplicate labels."
            )
        else:
            labels[key] = manifest["id"]
    return errors


def cmd_req_round_capture(args) -> int:
    s = open_store(args)
    label = args.label.strip()
    summary = args.summary.strip() if args.summary is not None else ""
    if not label:
        raise SdlcError("Discussion-round label cannot be blank.")
    if args.summary is not None and not summary:
        raise SdlcError("Discussion-round summary cannot be blank when supplied.")
    if issues := discussion_round_issues(s):
        raise SdlcError(issues[0])
    rounds_root = discussion_round_root(s)
    existing = []
    if rounds_root.is_dir():
        for directory in rounds_root.iterdir():
            if re.fullmatch(r"RD-\d+", directory.name):
                manifest, _, _ = load_discussion_round(s, directory.name)
                existing.append(manifest)
    if any(manifest["label"].casefold() == label.casefold() for manifest in existing):
        raise SdlcError(f"Discussion-round label {label!r} is already in use.")
    if issues := discussion_state_issues(s):
        raise SdlcError(issues[0])

    questions, decisions = discussion_records(s)
    if any(not isinstance(item.get("id"), str) for item in s.requirements):
        raise SdlcError("Cannot capture a register with invalid requirement IDs.")
    round_id = next_id([{"id": item["id"]} for item in existing], "RD")
    if (rounds_root / round_id).exists() or (rounds_root / round_id).is_symlink():
        raise SdlcError(f"Discussion round {round_id} already exists; it was not overwritten.")

    contents = {}
    srs_source = s.docs_relative("requirements", "srs.md")
    srs_bytes = round_source_bytes(s, srs_source, optional=True)
    if srs_bytes is not None:
        contents[srs_source] = srs_bytes
    contents[REQUIREMENTS_ARTIFACT] = round_source_bytes(s, REQUIREMENTS_ARTIFACT)
    discussion_bytes = round_source_bytes(s, DISCUSSION_ARTIFACT, optional=True)
    contents[DISCUSSION_ARTIFACT] = (
        discussion_bytes
        if discussion_bytes is not None
        else (json.dumps(s.discussions, indent=2) + "\n").encode("utf-8")
    )
    manifest = {
        "version": 1,
        "id": round_id,
        "label": label,
        "summary": summary,
        "captured_at": now(),
        "requirements": sorted(item["id"] for item in s.requirements),
        "questions": sorted(item["id"] for item in questions),
        "decisions": sorted(item["id"] for item in decisions),
        "artifacts": {
            source: {"sha256": hashlib.sha256(data).hexdigest()}
            for source, data in sorted(contents.items())
        },
    }
    try:
        rounds_root.mkdir(parents=True, exist_ok=True)
        refuse_symlink_components(s.root, rounds_root, "Discussion-round path")
        target = rounds_root / round_id
        if target.exists() or target.is_symlink():
            raise SdlcError(
                f"Discussion round {round_id} already exists; it was not overwritten."
            )
        with tempfile.TemporaryDirectory(prefix=".staging-", dir=rounds_root) as temporary:
            staged = Path(temporary) / round_id
            staged.mkdir()
            for source, data in contents.items():
                destination = staged / "files" / Path(source)
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
            (staged / "manifest.json").write_text(
                json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
            )
            staged.rename(target)
    except SdlcError:
        raise
    except OSError as exc:
        raise SdlcError(f"Cannot capture discussion round {round_id}: {exc}") from exc
    print(f"Captured {round_id} ({label}) at {target.relative_to(s.root).as_posix()}.")
    return 0


def round_requirement_map(records: list[dict]) -> dict[str, dict]:
    return {record["id"]: record for record in records}


def round_linked_ids(requirement_id: str, discussions: dict) -> tuple[list[str], list[str]]:
    questions = [
        item["id"] for item in discussions["questions"]
        if requirement_id in item.get("requirements", [])
    ]
    question_ids = set(questions)
    decisions = [
        item["id"] for item in discussions["decisions"]
        if requirement_id in item.get("requirements", [])
        or question_ids.intersection(item.get("questions", []))
    ]
    return sorted(questions), sorted(decisions)


def discussion_round_diff_markdown(
    old_manifest: dict,
    old_requirements: list[dict],
    old_discussions: dict,
    new_manifest: dict,
    new_requirements: list[dict],
    new_discussions: dict,
) -> str:
    before = round_requirement_map(old_requirements)
    after = round_requirement_map(new_requirements)
    lines = [
        f"# Discussion round diff: {old_manifest['id']} -> {new_manifest['id']}",
        "",
        f"- **Earlier round:** {old_manifest['label']} ({old_manifest['captured_at']})",
        f"- **Later round:** {new_manifest['label']} ({new_manifest['captured_at']})",
        "",
    ]
    missing = object()

    def is_deferred(requirement: dict) -> bool:
        return bool(requirement.get("deferral_reason") and requirement.get("target_release"))

    added_ids = sorted(after.keys() - before.keys())
    removed_ids = sorted(
        (before.keys() - after.keys())
        | {req_id for req_id, req in after.items() if req.get("status") == "removed"}
    )
    deferred_ids = sorted(
        req_id for req_id in before.keys() & after.keys()
        if is_deferred(after[req_id]) and not is_deferred(before[req_id])
        and req_id not in removed_ids
    )
    ignored_fields = {"id", "created_at", "updated_at", "revision", "history", "status"}

    def requirement_fields(req_id: str) -> set[str]:
        return (before[req_id].keys() | after[req_id].keys()) - ignored_fields

    changed_ids = sorted(
        req_id for req_id in before.keys() & after.keys()
        if req_id not in removed_ids and req_id not in deferred_ids
        and any(
            before[req_id].get(field) != after[req_id].get(field)
            for field in requirement_fields(req_id)
        )
    )
    lines.extend(("## Requirements added", ""))
    if not added_ids:
        lines.extend(("_None._", ""))
    for req_id in added_ids:
        record = after[req_id]
        lines.append(f"- **{req_id}**: {markdown_json_value(record.get('title'))}")
        if is_deferred(record):
            lines.append(
                f"  - Deferred to {markdown_json_value(record.get('target_release'))}; "
                f"rationale: {markdown_json_value(record.get('deferral_reason'))}"
            )
    lines.extend(("## Requirements changed", ""))
    if not changed_ids:
        lines.extend(("_None._", ""))
    for req_id in changed_ids:
        lines.extend((f"### {req_id}", ""))
        for field in sorted(requirement_fields(req_id)):
            old_value, new_value = before[req_id].get(field, missing), after[req_id].get(field, missing)
            if old_value == new_value:
                continue
            old_text = "`(not set)`" if old_value is missing else markdown_json_value(old_value)
            new_text = "`(not set)`" if new_value is missing else markdown_json_value(new_value)
            lines.append(f"- **{field}**: old {old_text} -> new {new_text}")
        linked_questions, linked_decisions = round_linked_ids(req_id, new_discussions)
        if linked_questions:
            lines.append(f"- **Linked questions:** {', '.join(linked_questions)}")
        if linked_decisions:
            lines.append(f"- **Linked decisions:** {', '.join(linked_decisions)}")
        lines.append("")
    lines.extend(("## Requirements deferred", ""))
    if not deferred_ids:
        lines.extend(("_None._", ""))
    for req_id in deferred_ids:
        record = after[req_id]
        lines.append(
            f"- **{req_id}** to {markdown_json_value(record.get('target_release'))}; "
            f"rationale: {markdown_json_value(record.get('deferral_reason'))}"
        )
        linked_questions, linked_decisions = round_linked_ids(req_id, new_discussions)
        if linked_questions:
            lines.append(f"  - Linked questions: {', '.join(linked_questions)}")
        if linked_decisions:
            lines.append(f"  - Linked decisions: {', '.join(linked_decisions)}")
    lines.extend(("## Requirements removed", ""))
    if not removed_ids:
        lines.extend(("_None._", ""))
    for req_id in removed_ids:
        record = after.get(req_id, before.get(req_id, {}))
        rationale = record.get("rationale") or "Not recorded"
        lines.append(f"- **{req_id}**: {markdown_json_value(record.get('title'))}")
        lines.append(f"  - Rationale: {markdown_json_value(rationale)}")

    def append_record_changes(
        title: str, old_records: list[dict], new_records: list[dict], id_field: str
    ) -> None:
        old_map = {item[id_field]: item for item in old_records}
        new_map = {item[id_field]: item for item in new_records}
        additions = sorted(new_map.keys() - old_map.keys())
        removals = sorted(old_map.keys() - new_map.keys())
        changes = sorted(
            record_id for record_id in old_map.keys() & new_map.keys()
            if old_map[record_id] != new_map[record_id]
        )
        lines.extend((f"## {title}", ""))
        if not additions and not removals and not changes:
            lines.extend(("_None._", ""))
            return
        for record_id in additions:
            lines.append(f"- **{record_id}** added: {markdown_json_value(new_map[record_id])}")
        for record_id in removals:
            lines.append(f"- **{record_id}** removed: {markdown_json_value(old_map[record_id])}")
        for record_id in changes:
            lines.append(f"- **{record_id}** changed:")
            for field in sorted(old_map[record_id].keys() | new_map[record_id].keys()):
                old_value = old_map[record_id].get(field, missing)
                new_value = new_map[record_id].get(field, missing)
                if old_value == new_value:
                    continue
                old_text = "`(not set)`" if old_value is missing else markdown_json_value(old_value)
                new_text = "`(not set)`" if new_value is missing else markdown_json_value(new_value)
                lines.append(f"  - **{field}**: old {old_text} -> new {new_text}")
        lines.append("")

    append_record_changes(
        "Questions", old_discussions["questions"], new_discussions["questions"], "id"
    )
    append_record_changes(
        "Decisions", old_discussions["decisions"], new_discussions["decisions"], "id"
    )
    return "\n".join(lines).rstrip() + "\n"


def cmd_req_round_diff(args) -> int:
    s = open_store(args)
    old_manifest, old_requirements, old_discussions = load_discussion_round(s, args.old)
    new_manifest, new_requirements, new_discussions = load_discussion_round(s, args.new)
    print(
        discussion_round_diff_markdown(
            old_manifest, old_requirements, old_discussions,
            new_manifest, new_requirements, new_discussions,
        ),
        end="",
    )
    return 0


# ---------------------------------------------------------------------- tasks

def retained_g1_baseline(s: Store) -> str | None:
    gate = s.gate("G1")
    if gate["status"] == "approved":
        return gate.get("baseline")
    if gate["status"] not in ("pending", "rejected"):
        return None
    baseline_id = gate.get("effective_baseline")
    if not baseline_id:
        return None
    if latest_baseline_id(s) != baseline_id:
        raise SdlcError("Retained G1 baseline does not match the latest approved snapshot.")
    latest_request = next(
        (
            event for event in reversed(s.history())
            if event["event"] == "gate-request" and event.get("gate") == "G1"
        ),
        None,
    )
    if latest_request is None or latest_request.get("effective_baseline") != baseline_id:
        raise SdlcError("Retained G1 baseline does not match the pending request history.")
    return baseline_id


def require_requirements_approval(
    s: Store, action: str, allow_retained_baseline: bool = False
) -> None:
    can_use_retained_baseline = (
        allow_retained_baseline
        and retained_g1_baseline(s)
        and any(cr["status"] == "approved" for cr in s.change_requests)
    )
    if not s.approved("G1") and not can_use_retained_baseline:
        raise SdlcError(f"Cannot {action}: G1 (requirements baseline) must be approved.")


def cmd_milestone_add(args) -> int:
    s = open_store(args)
    require_requirements_approval(s, "add a milestone")
    milestone_id = args.id.upper()
    if not re.fullmatch(r"M\d+", milestone_id):
        raise SdlcError("Milestone ID must use the format M<number>, for example M6.")
    if any(m["id"].upper() == milestone_id for m in s.milestones):
        raise SdlcError(f"Milestone {milestone_id} already exists.")
    title = args.title.strip()
    if not title:
        raise SdlcError("Milestone title cannot be empty.")
    due_date = None
    if args.due:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", args.due):
            raise SdlcError("Due date must use YYYY-MM-DD.")
        try:
            due_date = _dt.date.fromisoformat(args.due).isoformat()
        except ValueError as exc:
            raise SdlcError("Due date must be a valid calendar date in YYYY-MM-DD format.") from exc

    milestone = {
        "id": milestone_id,
        "title": title,
        "due_date": due_date,
        "created_at": now(),
    }
    s.milestones.append(milestone)
    s.save_all()
    s.log("milestone-add", id=milestone_id, title=title, due_date=due_date)
    print(f"Added {milestone_id}: {title}" + (f" (due {due_date})" if due_date else ""))
    return 0


def cmd_milestone_list(args) -> int:
    s = open_store(args)
    if not s.milestones:
        print("No milestones defined.")
        return 0
    for milestone in s.milestones:
        milestone_id = milestone["id"]
        counts = {
            status: sum(
                1 for task in s.tasks
                if task.get("milestone") == milestone_id and task["status"] == status
            )
            for status in TASK_STATUSES
        }
        due = f" | due {milestone['due_date']}" if milestone.get("due_date") else ""
        status_counts = " ".join(f"{status}={count}" for status, count in counts.items())
        print(f"{milestone_id:<6} {milestone['title']}{due} | {status_counts}")
    return 0


def cmd_task_add(args) -> int:
    s = open_store(args)
    require_requirements_approval(s, "add a task")
    reqs = [s.find(s.requirements, r, "requirement")["id"] for r in (args.req or [])]
    if args.type in ("feature", "change") and not reqs:
        raise SdlcError("Feature/change tasks must trace to at least one requirement (--req).")
    change_requests = list(dict.fromkeys(
        s.find(s.change_requests, cr_id, "change request")["id"] for cr_id in (args.cr or [])
    ))
    deps = [s.find(s.tasks, d, "task")["id"] for d in (args.depends or [])]
    milestone_id = (
        s.find(s.milestones, args.milestone, "milestone")["id"]
        if args.milestone else None
    )
    task = {
        "id": next_id(s.tasks, "T"),
        "title": args.title,
        "type": args.type,
        "status": "todo",
        "requirements": reqs,
        "change_requests": change_requests,
        "impact_assessments": [],
        "depends_on": deps,
        "milestone": milestone_id,
        "estimate": args.estimate or "",
        "evidence": [],
        "notes": [],
        "created_at": now(),
        "updated_at": now(),
    }
    ui_details = {"ui": args.ui} if args.ui is not None else {}
    task.update(ui_details)
    s.tasks.append(task)
    s.save_all()
    s.log(
        "task-add", id=task["id"], title=args.title,
        requirements=task["requirements"], change_requests=task["change_requests"], **ui_details,
    )
    print(f"Added {task['id']} [{args.type}] {args.title}")
    return 0


def cmd_task_update(args) -> int:
    s = open_store(args)
    if args.autonomous and args.status != "done":
        raise SdlcError("--autonomous can be used only with --status done.")
    if args.milestone or args.cr or args.status in ("in-progress", "review", "done"):
        require_requirements_approval(
            s, "update task planning or work status",
            allow_retained_baseline=(
                args.status in ("in-progress", "review", "done") and not args.cr and not args.milestone
            ),
        )
    task = s.find(s.tasks, args.id, "task")
    autonomy_start = None
    autonomy_completion = None
    apicm_summary = None
    docs_details = {}
    if args.docs_updated:
        paths = list(dict.fromkeys(documentation_update_path(s, path) for path in args.docs_updated))
        docs_details["documentation_outcome"] = {"paths": paths}
    elif args.docs_not_needed is not None:
        reason = args.docs_not_needed.strip()
        if not reason:
            raise SdlcError("Provide a non-empty reason with --docs-not-needed.")
        docs_details["documentation_outcome"] = {"reason": reason}
    task.update(docs_details)
    ui_details = {"ui": args.ui} if args.ui is not None else {}
    task.update(ui_details)
    linked = task.get("change_requests", [])
    if not isinstance(linked, list) or any(not isinstance(cr_id, str) for cr_id in linked):
        raise SdlcError(f"{task['id']} has invalid change-request links.")
    added_change_requests = []
    if args.cr:
        added_change_requests = list(dict.fromkeys(
            s.find(s.change_requests, cr_id, "change request")["id"] for cr_id in args.cr
        ))
        for cr_id in added_change_requests:
            if cr_id not in linked:
                linked.append(cr_id)
        task["change_requests"] = linked
    if args.milestone:
        task["milestone"] = s.find(s.milestones, args.milestone, "milestone")["id"]
    if args.evidence:
        task["evidence"].extend(args.evidence)
    if args.note:
        task["notes"].append(f"{now()} {args.note}")
    if args.status:
        if args.status in ("in-progress", "review", "done") and task["type"] in CODE_TASK_TYPES:
            if not s.approved("G3"):
                raise SdlcError("G3 (delivery plan) must be approved before code work starts.")
        if args.status in ("in-progress", "review", "done"):
            pending = {r["id"] for r in s.requirements if r["status"] == "change-pending"}
            pending_crs = [cr for cr in s.change_requests if cr["status"] == "approved"]
            pending.update(rid for cr in pending_crs for rid in cr["requirements"])
            affected = sorted(pending.intersection(task["requirements"]))
            if affected:
                raise SdlcError(f"{task['id']} is paused until G1 baselines changes to {', '.join(affected)}.")
            linked_changes = sorted(
                cr_id for cr_id in task.get("change_requests", [])
                if any(cr["id"] == cr_id for cr in pending_crs)
            )
            if linked_changes:
                raise SdlcError(
                    f"{task['id']} is paused until G1 baselines linked change request(s): "
                    + ", ".join(linked_changes) + "."
                )
            for cr in pending_crs:
                assessment = latest_task_impact(task, cr["id"])
                if assessment is None:
                    raise SdlcError(
                        f"{task['id']} is paused because impact from {cr['id']} is unresolved; "
                        "record an owner impact assessment first."
                    )
                if assessment.get("decision") != "unrelated":
                    raise SdlcError(
                        f"{task['id']} is paused because impact from {cr['id']} is "
                        f"{assessment.get('decision', 'unresolved')}."
                    )
        if args.status == "in-progress":
            if "ux" in s.project:
                if task["type"] in CODE_TASK_TYPES and "ui" not in task:
                    raise SdlcError(f"{task['id']} needs explicit UI classification (--ui or --no-ui).")
                if task.get("ui") is True and not s.approved("UX"):
                    raise SdlcError(f"{task['id']} requires UX approval for the current G1 baseline.")
            blocked_by = [
                d for d in task.get("depends_on", [])
                if s.find(s.tasks, d, "task")["status"] not in ("done", "cancelled")
            ]
            if blocked_by:
                raise SdlcError(f"{task['id']} depends on unfinished task(s): {', '.join(blocked_by)}")
            if task["status"] != "in-progress":
                task.pop("autonomy_start", None)
                try:
                    autonomy_start = autonomy_task_start_snapshot(s, task)
                except SdlcError as exc:
                    print(
                        f"Autonomous completion is not armed for {task['id']}; "
                        f"the human-review path remains required: {exc}"
                    )
                if autonomy_start is not None:
                    task["autonomy_start"] = autonomy_start
        if (
            args.status in ("review", "done") and task["type"] in CODE_TASK_TYPES
            and documentation_enabled(s) and not has_documentation_outcome(task)
        ):
            raise SdlcError(documentation_outcome_message([task["id"]]))
        if args.status == "done" and not task["evidence"]:
            raise SdlcError("A task can only be done with verification evidence (--evidence).")
        if args.status == "done":
            autonomy = load_autonomy(s)
            if args.autonomous:
                autonomy_completion = autonomy_task_completion(s, task, autonomy)
                task["autonomy_completion"] = autonomy_completion
            elif autonomy["profile"] == "autonomous" and task["status"] != "review":
                raise SdlcError(
                    "In Autonomous, non-bypassed tasks must reach review before completion. "
                    "Use --autonomous only when the approved G3 eligibility checks pass."
                )
        task["status"] = args.status
    task["updated_at"] = now()
    s.save_all()
    s.log(
        "task-update", id=task["id"], status=task["status"],
        milestone=task.get("milestone"), evidence=args.evidence or [],
        change_requests=added_change_requests, **ui_details, **docs_details,
        **({"autonomy_start": autonomy_start} if autonomy_start is not None else {}),
        **({"autonomy_completion": autonomy_completion} if autonomy_completion is not None else {}),
    )
    if autonomy_completion is not None:
        s.log("autonomous-task-completion", id=task["id"], **autonomy_completion)
    print(f"{task['id']} -> {task['status']}")
    if args.status == "review" and task["type"] in CODE_TASK_TYPES:
        apicm_summary = apicm_lifecycle_summary(s)
        if apicm_summary is not None:
            print(format_apicm_lifecycle_summary(apicm_summary))
    return 0


def autonomy_task_start_snapshot(s: Store, task: dict) -> dict | None:
    state = load_autonomy(s)
    if state["profile"] != "autonomous":
        return None
    eligibility_path = autonomy_eligibility_path(s)
    gate = s.gate("G3")
    if not (s.root / eligibility_path).exists() and eligibility_path not in gate.get("artifacts", []):
        return None
    policy = approved_autonomy_policy(s)
    if policy is None:
        return None
    entry = next((item for item in policy["tasks"] if item["id"] == task["id"]), None)
    if entry is None:
        return None
    if task["type"] != entry["type"] or set(task.get("requirements", [])) != set(entry["requirements"]):
        raise SdlcError(f"{task['id']} no longer matches its G3-approved eligibility classification.")
    status = subprocess.run(
        ["git", "-C", str(s.root), "status", "--porcelain=v1", "--untracked-files=all", "-z"],
        capture_output=True,
        check=False,
    )
    if status.returncode != 0:
        raise SdlcError("Cannot verify a clean Git worktree before starting an autonomous-eligible task.")
    ignored = {
        ".sdlc/tasks.json",
        ".sdlc/history.jsonl",
        ".sdlc/autonomy.json",
    }
    dirty_paths = []
    for record in status.stdout.decode("utf-8", errors="surrogateescape").split("\0"):
        if not record:
            continue
        path = record[3:].replace("\\", "/").casefold()
        if path not in ignored:
            dirty_paths.append(path)
    if dirty_paths:
        raise SdlcError(
            "The worktree has pre-existing product changes; commit or review them before "
            "starting autonomous-eligible work."
        )
    revision = subprocess.run(
        ["git", "-C", str(s.root), "rev-parse", "--verify", "HEAD"],
        capture_output=True,
        check=False,
        text=True,
    )
    commit = revision.stdout.strip().lower()
    if revision.returncode != 0 or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit):
        raise SdlcError("Cannot capture a valid Git revision for autonomous scope verification.")
    return {"commit": commit, "history_length": len(s.history())}


def autonomy_changed_paths(s: Store, start_commit: str) -> list[str]:
    diff = subprocess.run(
        ["git", "-C", str(s.root), "diff", "--name-only", "--no-renames", "-z", start_commit, "--"],
        capture_output=True,
        check=False,
    )
    untracked = subprocess.run(
        ["git", "-C", str(s.root), "ls-files", "--others", "--exclude-standard", "-z"],
        capture_output=True,
        check=False,
    )
    if diff.returncode != 0 or untracked.returncode != 0:
        raise SdlcError("Cannot verify changed repository paths for autonomous completion.")
    ignored = {
        ".sdlc/tasks.json",
        ".sdlc/history.jsonl",
        ".sdlc/autonomy.json",
    }
    paths = {
        path.decode("utf-8", errors="surrogateescape").replace("\\", "/")
        for output in (diff.stdout, untracked.stdout)
        for path in output.split(b"\0")
        if path
    }
    return sorted(
        path for path in paths
        if path.casefold() not in ignored
    )


def autonomy_task_completion(s: Store, task: dict, state: dict) -> dict:
    if state["profile"] != "autonomous":
        raise SdlcError("--autonomous completion requires the owner-selected Autonomous profile.")
    if task["status"] != "in-progress":
        raise SdlcError("Autonomous completion can bypass review only from in-progress status.")
    start = task.get("autonomy_start")
    if (
        not isinstance(start, dict)
        or set(start) != {"commit", "history_length"}
        or not isinstance(start.get("commit"), str)
        or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", start["commit"])
        or type(start.get("history_length")) is not int
        or start["history_length"] < 0
    ):
        raise SdlcError("No verified task-start Git snapshot exists; route this task to human review.")
    gate = s.gate("G3")
    policy = approved_autonomy_policy(s)
    if policy is None:
        raise SdlcError("The approved G3 plan has no autonomy eligibility artifact.")
    entry = next((item for item in policy["tasks"] if item["id"] == task["id"]), None)
    if entry is None:
        raise SdlcError(f"{task['id']} is not explicitly allowlisted by the approved G3 plan.")
    if (
        task["type"] != entry["type"]
        or set(task.get("requirements", [])) != set(entry["requirements"])
        or task.get("change_requests")
        or task.get("ui") is True
    ):
        raise SdlcError(f"{task['id']} no longer matches its G3-approved eligibility classification.")
    if not task.get("requirements"):
        raise SdlcError(f"{task['id']} has no complete requirement links.")
    current_requirement_ids = {requirement["id"] for requirement in s.requirements}
    if any(req_id not in current_requirement_ids for req_id in task["requirements"]):
        raise SdlcError(f"{task['id']} has an unresolved requirement link.")
    changed_paths = autonomy_changed_paths(s, start["commit"])
    allowed_paths = set(entry["allowed_paths"])
    out_of_scope = sorted(set(changed_paths) - allowed_paths)
    if out_of_scope:
        raise SdlcError(
            f"{task['id']} changed paths outside its G3 allowlist: {', '.join(out_of_scope)}."
        )
    if not changed_paths:
        raise SdlcError(f"{task['id']} has no repository changes to verify.")
    if not has_documentation_outcome(task):
        raise SdlcError(documentation_outcome_message([task["id"]]))
    if not task.get("evidence"):
        raise SdlcError(f"{task['id']} has no task verification evidence.")

    commands = {command["name"]: command for command in load_verification_commands(s)}
    events = s.history()
    start_index = start["history_length"] + 1
    if start_index > len(events):
        raise SdlcError(f"{task['id']} has an invalid verification history boundary.")
    verified_checks = {}
    for name in entry["required_checks"]:
        command = commands.get(name)
        if command is None or command.get("effects"):
            raise SdlcError(f"Required check {name!r} is missing, changed, or has effects.")
        fingerprint = select_verification_command(s, name)["fingerprint"]
        runs = [event for event in events[start_index:]
                if event.get("event") == "verification-run" and event.get("name") == name]
        if not runs:
            raise SdlcError(f"Required check {name!r} has not run since {task['id']} started.")
        latest = runs[-1]
        if (
            latest.get("result") != "passed"
            or type(latest.get("exit_code")) is not int
            or latest.get("exit_code") != 0
            or latest.get("fingerprint") != fingerprint
        ):
            raise SdlcError(
                f"Required check {name!r} is not passing with the current configuration; "
                "failures, skips, and unsupported results require human review."
            )
        verified_checks[name] = latest["fingerprint"]
    binding = gate["autonomy_binding"]
    return {
        "policy_sha256": binding["sha256"],
        "start_commit": start["commit"],
        "changed_paths": changed_paths,
        "checks": verified_checks,
        "completed_at": now(),
    }


def latest_task_impact(task: dict, cr_id: str) -> dict | None:
    assessments = task.get("impact_assessments", [])
    if not isinstance(assessments, list) or any(
        not isinstance(assessment, dict) for assessment in assessments
    ):
        raise SdlcError(f"{task['id']} has invalid impact assessment records.")
    return next(
        (
            assessment for assessment in reversed(assessments)
            if assessment.get("change_request") == cr_id
        ),
        None,
    )


def cmd_task_impact(args) -> int:
    s = open_store(args)
    task = s.find(s.tasks, args.id, "task")
    cr = s.find(s.change_requests, args.cr, "change request")
    by, rationale = args.by.strip(), args.rationale.strip()
    if not by:
        raise SdlcError("Impact assessment requires a non-blank owner (--by).")
    if not rationale:
        raise SdlcError("Impact assessment requires a non-blank rationale.")
    if cr["status"] != "approved":
        raise SdlcError(f"{cr['id']} must be approved and awaiting G1 before task impact can be assessed.")
    linked_changes = task.get("change_requests", [])
    if not isinstance(linked_changes, list) or any(
        not isinstance(change_id, str) for change_id in linked_changes
    ):
        raise SdlcError(f"{task['id']} has invalid change-request links.")
    if args.decision == "unrelated" and (
        cr["id"] in linked_changes
        or set(cr["requirements"]).intersection(task["requirements"])
    ):
        raise SdlcError(
            f"{task['id']} is directly linked to {cr['id']} or one of its requirements "
            "and cannot be confirmed unrelated."
        )
    at = now()
    assessment = {
        "change_request": cr["id"],
        "decision": args.decision,
        "by": by,
        "rationale": rationale,
        "at": at,
    }
    assessments = task.setdefault("impact_assessments", [])
    if not isinstance(assessments, list):
        raise SdlcError(f"{task['id']} has invalid impact assessment records.")
    assessments.append(assessment)
    s.save_all()
    s.log("task-impact", id=task["id"], **assessment)
    print(f"{task['id']} impact from {cr['id']} recorded as {args.decision} by {by}.")
    return 0


def cmd_task_list(args) -> int:
    s = open_store(args)
    for t in s.tasks:
        if args.status and t["status"] != args.status:
            continue
        reqs = ",".join(t["requirements"]) or "-"
        change_requests = ",".join(t.get("change_requests", [])) or "-"
        impacts = ",".join(
            f"{item['change_request']}={item['decision']}"
            for item in t.get("impact_assessments", [])
            if isinstance(item, dict)
        ) or "-"
        milestone = t.get("milestone") or "-"
        issue = f"  (#{t['issue']})" if t.get("issue") else ""
        source_issue = f"  [source: {t['source_issue']}]" if t.get("source_issue") else ""
        print(
            f"{t['id']:<6} {t['status']:<12} {t['type']:<8} {reqs:<16} "
            f"{milestone:<6} {t['title']}{issue}{source_issue} "
            f"[CRs: {change_requests}; impact: {impacts}]"
        )
    return 0


def load_batch_state(s: Store) -> dict:
    path = s.dir / BATCHES_FILENAME
    if not path.exists():
        return {"version": BATCHES_VERSION, "batches": []}
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {BATCHES_FILENAME}: {exc}") from exc
    if (
        not isinstance(state, dict)
        or set(state) != {"version", "batches"}
        or type(state.get("version")) is not int
        or state["version"] != BATCHES_VERSION
        or not isinstance(state.get("batches"), list)
    ):
        raise SdlcError(f"{BATCHES_FILENAME} must contain version {BATCHES_VERSION} and a batches list.")

    required = {
        "id", "task_ids", "dependency_order", "task_fingerprints", "g3_fingerprint",
        "plan_fingerprint", "status", "created_at", "authorized_by", "authorized_at",
        "started_at", "finished_at", "completed_task_ids", "outstanding_task_ids",
        "outcome", "stop_reason", "task_paths", "worktree_baseline", "active_task_id",
    }
    ids = set()
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    for batch in state["batches"]:
        if not isinstance(batch, dict) or not required.issubset(batch):
            raise SdlcError(f"{BATCHES_FILENAME} contains an incomplete batch record.")
        if not isinstance(batch["id"], str) or not re.fullmatch(r"B-\d{3,}", batch["id"]):
            raise SdlcError(f"{BATCHES_FILENAME} contains an invalid batch ID.")
        if batch["id"] in ids:
            raise SdlcError(f"{BATCHES_FILENAME} contains duplicate batch ID {batch['id']}.")
        ids.add(batch["id"])
        task_ids = batch["task_ids"]
        order = batch["dependency_order"]
        if (
            not isinstance(task_ids, list)
            or not task_ids
            or any(not isinstance(task_id, str) or not re.fullmatch(r"T-\d{3,}", task_id) for task_id in task_ids)
            or len(task_ids) != len(set(task_ids))
            or not isinstance(order, list)
            or any(not isinstance(task_id, str) for task_id in order)
            or len(order) != len(task_ids)
            or set(order) != set(task_ids)
        ):
            raise SdlcError(f"{batch['id']} contains invalid task IDs or dependency order.")
        fingerprints = batch["task_fingerprints"]
        if (
            not isinstance(fingerprints, dict)
            or set(fingerprints) != set(task_ids)
            or any(not isinstance(value, str) or not digest_pattern.fullmatch(value) for value in fingerprints.values())
        ):
            raise SdlcError(f"{batch['id']} contains invalid task fingerprints.")
        task_paths = batch["task_paths"]
        if (
            not isinstance(task_paths, dict)
            or set(task_paths) != set(task_ids)
            or any(
                not isinstance(paths, list)
                or not paths
                or any(not isinstance(path, str) or not path.strip() for path in paths)
                or len(paths) != len(set(paths))
                for paths in task_paths.values()
            )
        ):
            raise SdlcError(f"{batch['id']} contains invalid per-task path scopes.")
        baseline = batch["worktree_baseline"]
        if not isinstance(baseline, dict) or any(
            not isinstance(path, str)
            or not path
            or (digest is not None and (
                not isinstance(digest, str) or not digest_pattern.fullmatch(digest)
            ))
            for path, digest in baseline.items()
        ):
            raise SdlcError(f"{batch['id']} contains an invalid worktree baseline.")
        for path in baseline:
            normalized = validate_repo_relative_path(s.root, path, "batch worktree baseline")
            if (
                normalized != path
                or normalized == ".git"
                or normalized.startswith(".git/")
                or normalized == STATE_DIR
                or normalized.startswith(STATE_DIR + "/")
            ):
                raise SdlcError(f"{batch['id']} contains an unsafe worktree baseline path.")
        if batch["active_task_id"] is not None and batch["active_task_id"] not in task_ids:
            raise SdlcError(f"{batch['id']} references an invalid active task.")
        if any(
            not isinstance(batch[key], str) or not digest_pattern.fullmatch(batch[key])
            for key in ("g3_fingerprint", "plan_fingerprint")
        ):
            raise SdlcError(f"{batch['id']} contains invalid plan fingerprints.")
        if batch["status"] not in BATCH_STATUSES:
            raise SdlcError(f"{batch['id']} has unknown status {batch['status']!r}.")
        if not isinstance(batch["created_at"], str) or not batch["created_at"].strip():
            raise SdlcError(f"{batch['id']} has no creation timestamp.")
        for key in ("authorized_by", "authorized_at", "started_at", "finished_at", "outcome", "stop_reason"):
            if batch[key] is not None and not isinstance(batch[key], str):
                raise SdlcError(f"{batch['id']} has invalid {key}.")
        for key in ("completed_task_ids", "outstanding_task_ids"):
            values = batch[key]
            if (
                not isinstance(values, list)
                or any(not isinstance(task_id, str) or task_id not in task_ids for task_id in values)
                or len(values) != len(set(values))
            ):
                raise SdlcError(f"{batch['id']} has invalid {key}.")
        if set(batch["completed_task_ids"]).intersection(batch["outstanding_task_ids"]):
            raise SdlcError(f"{batch['id']} has tasks marked both completed and outstanding.")
    return state


def task_scope_projection(task: dict) -> dict:
    return {key: task.get(key) for key in TASK_SCOPE_FIELDS}


def batch_task_paths(s: Store, task_ids: list[str], scope_args: list[str]) -> dict[str, list[str]]:
    paths_by_task: dict[str, list[str]] = {task_id: [] for task_id in task_ids}
    for raw_scope in scope_args:
        task_id, separator, raw_path = raw_scope.partition("=")
        canonical_task_id = next(
            (selected_id for selected_id in paths_by_task
             if selected_id.casefold() == task_id.casefold()),
            None,
        )
        if not separator or canonical_task_id is None:
            raise SdlcError(
                f"Invalid --scope {raw_scope!r}; use TASK-ID=REPOSITORY-RELATIVE-FILE "
                "for a selected task."
            )
        path_text = raw_path.replace("\\", "/")
        if any(character in path_text for character in ("*", "?", "[", "]")):
            raise SdlcError(f"Batch scope must name an exact file path, not a pattern: {raw_path!r}.")
        path = validate_repo_relative_path(s.root, path_text, "batch task scope")
        if path == ".git" or path.startswith(".git/") or path == STATE_DIR or path.startswith(STATE_DIR + "/"):
            raise SdlcError(f"Batch task scope cannot include tracker or Git internals: {path}.")
        if path in paths_by_task[canonical_task_id]:
            raise SdlcError(f"{canonical_task_id} repeats scoped path {path}.")
        target = s.root / Path(path)
        if target.exists() and not target.is_file():
            raise SdlcError(f"Batch scope must name a file, not a directory: {path}.")
        paths_by_task[canonical_task_id].append(path)
    missing = [task_id for task_id, paths in paths_by_task.items() if not paths]
    if missing:
        raise SdlcError(
            "Provide at least one exact --scope TASK-ID=PATH for every selected task; missing: "
            + ", ".join(missing)
        )
    return paths_by_task


def current_batch_plan(
    s: Store,
    requested_task_ids: list[str],
    scope_args: list[str] | None = None,
    *,
    existing_task_paths: dict[str, list[str]] | None = None,
    allow_started: bool = False,
) -> dict:
    gate = s.gate("G3")
    if not s.approved("G3"):
        raise SdlcError("G3 must be approved before planning or authorizing a task batch.")
    reuse_gate_evidence(s, "G3", s.history())
    plan_path = s.docs_relative("plan", "delivery-plan.md")
    if plan_path not in gate["artifact_hashes"]:
        raise SdlcError(
            f"Approved G3 does not include {plan_path}; request G3 again with the delivery plan."
        )
    try:
        plan_bytes = artifact_bytes(s, plan_path)
        if artifact_digest(plan_bytes, plan_path) != gate["artifact_hashes"][plan_path]:
            raise SdlcError(f"Approved G3 delivery plan {plan_path} changed during batch planning.")
        plan_text = plan_bytes.decode("utf-8")
    except UnicodeError as exc:
        raise SdlcError(f"Approved G3 delivery plan {plan_path} must be UTF-8.") from exc

    if not requested_task_ids:
        raise SdlcError("Select at least one approved G3 task for a batch.")
    planned_ids = set(re.findall(
        r"^[ \t]*(?:\||[-*+]|\d+[.)])[ \t]+`?(T-\d{3,})`?(?![\w-])",
        plan_text, re.MULTILINE,
    ))
    tasks = []
    task_ids = []
    for requested_id in requested_task_ids:
        task = s.find(s.tasks, requested_id, "task")
        if task["id"] in task_ids:
            raise SdlcError(f"{task['id']} is selected more than once.")
        if task["status"] != "todo" and not allow_started:
            raise SdlcError(f"{task['id']} must be todo before it can enter a batch plan.")
        if allow_started and task["status"] not in (
            "todo", "in-progress", "review", "done", "cancelled", "blocked",
        ):
            raise SdlcError(f"{task['id']} has unsupported batch status {task['status']!r}.")
        if task["id"] not in planned_ids:
            raise SdlcError(f"{task['id']} is not listed in the approved G3 delivery plan.")
        if task["type"] in CODE_TASK_TYPES and not task.get("requirements"):
            raise SdlcError(f"{task['id']} has no requirement links in the approved task scope.")
        task_ids.append(task["id"])
        tasks.append(task)

    selected = set(task_ids)
    completed = {"done", "cancelled"}
    dependencies = {}
    for task in tasks:
        task_dependencies = task.get("depends_on", [])
        if (
            not isinstance(task_dependencies, list)
            or any(not isinstance(dependency, str) for dependency in task_dependencies)
        ):
            raise SdlcError(f"{task['id']} has invalid dependency links.")
        dependencies[task["id"]] = []
        for dependency_id in task_dependencies:
            dependency = s.find(s.tasks, dependency_id, "task")
            if dependency["status"] not in completed and dependency["id"] not in selected:
                raise SdlcError(
                    f"{task['id']} depends on unfinished task {dependency['id']}; "
                    "include it in the batch or complete it first."
                )
            if dependency["id"] in selected:
                dependencies[task["id"]].append(dependency["id"])

    dependency_order = []
    pending = list(task_ids)
    while pending:
        ready = [
            task_id for task_id in pending
            if all(dependency in dependency_order for dependency in dependencies[task_id])
        ]
        if not ready:
            raise SdlcError("Selected tasks contain a dependency cycle.")
        dependency_order.extend(ready)
        pending = [task_id for task_id in pending if task_id not in ready]

    task_paths = existing_task_paths or batch_task_paths(s, task_ids, scope_args or [])
    if set(task_paths) != set(task_ids):
        raise SdlcError("Batch scope does not exactly match the selected task IDs.")
    task_fingerprints = {
        task["id"]: autonomy_digest(task_scope_projection(task))
        for task in tasks
    }
    g3_fingerprint = autonomy_digest({
        "artifact_hashes": dict(sorted(gate["artifact_hashes"].items())),
        "requested_at": gate.get("requested_at"),
        "decided_by": gate["decided_by"],
        "decided_at": gate["decided_at"],
    })
    plan_fingerprint = autonomy_digest({
        "version": BATCHES_VERSION,
        "g3_fingerprint": g3_fingerprint,
        "task_ids": task_ids,
        "dependency_order": dependency_order,
        "task_fingerprints": task_fingerprints,
        "task_paths": task_paths,
    })
    return {
        "task_ids": task_ids,
        "dependency_order": dependency_order,
        "task_fingerprints": task_fingerprints,
        "task_paths": task_paths,
        "g3_fingerprint": g3_fingerprint,
        "plan_fingerprint": plan_fingerprint,
        "tasks": tasks,
    }


def cmd_task_batch_plan(args: argparse.Namespace) -> int:
    s = open_store(args)
    state = load_batch_state(s)
    plan = current_batch_plan(s, args.task, args.scope)
    record = {
        "id": next_id(state["batches"], "B"),
        "task_ids": plan["task_ids"],
        "dependency_order": plan["dependency_order"],
        "task_fingerprints": plan["task_fingerprints"],
        "task_paths": plan["task_paths"],
        "g3_fingerprint": plan["g3_fingerprint"],
        "plan_fingerprint": plan["plan_fingerprint"],
        "status": "planned",
        "created_at": now(),
        "authorized_by": None,
        "authorized_at": None,
        "started_at": None,
        "finished_at": None,
        "completed_task_ids": [],
        "outstanding_task_ids": plan["dependency_order"],
        "outcome": None,
        "stop_reason": None,
        "worktree_baseline": {},
        "active_task_id": None,
    }
    state["batches"].append(record)
    s._save(BATCHES_FILENAME, state)
    s.log(
        "task-batch-plan",
        id=record["id"],
        task_ids=record["task_ids"],
        dependency_order=record["dependency_order"],
        task_paths=record["task_paths"],
        g3_fingerprint=record["g3_fingerprint"],
        plan_fingerprint=record["plan_fingerprint"],
    )
    titles = {task["id"]: task["title"] for task in plan["tasks"]}
    print(json.dumps({
        "id": record["id"],
        "status": record["status"],
        "task_ids": record["task_ids"],
        "dependency_order": record["dependency_order"],
        "task_paths": record["task_paths"],
        "tasks": [{"id": task_id, "title": titles[task_id]} for task_id in record["dependency_order"]],
        "g3_fingerprint": record["g3_fingerprint"],
        "plan_fingerprint": record["plan_fingerprint"],
    }, indent=2))
    return 0


def cmd_task_batch_authorize(args: argparse.Namespace) -> int:
    by = args.by.strip()
    if not by:
        raise SdlcError("Batch authorization requires a non-blank declared owner (--by).")
    s = open_store(args)
    state = load_batch_state(s)
    batch = s.find(state["batches"], args.id, "batch")
    if batch["status"] != "planned":
        raise SdlcError(f"{batch['id']} is not awaiting authorization.")
    assert_current_batch_plan(s, batch)

    print(f"{batch['id']} task order and exact path scopes:")
    for task_id in batch["dependency_order"]:
        print(f"  {task_id}: {', '.join(batch['task_paths'][task_id])}")
    confirm_human(f"AUTHORIZE BATCH {batch['id']} {batch['plan_fingerprint']}")

    s = open_store(args)
    state = load_batch_state(s)
    confirmed = s.find(state["batches"], args.id, "batch")
    if confirmed != batch:
        raise SdlcError(f"{batch['id']} changed during confirmation; nothing was authorized.")
    batch = confirmed
    assert_current_batch_plan(s, batch)

    authorized_at = now()
    batch.update(status="authorized", authorized_by=by, authorized_at=authorized_at)
    s._save(BATCHES_FILENAME, state)
    s.log(
        "task-batch-authorize",
        id=batch["id"],
        task_ids=batch["task_ids"],
        by=by,
        authorized_at=authorized_at,
        plan_fingerprint=batch["plan_fingerprint"],
    )
    print(f"Recorded one-use batch authorization {batch['id']} (declared by {by}).")
    return 0


def assert_current_batch_plan(s: Store, batch: dict) -> None:
    current = current_batch_plan(
        s,
        batch["task_ids"],
        existing_task_paths=batch["task_paths"],
        allow_started=batch["status"] == "running",
    )
    if any(current[key] != batch[key] for key in current if key != "tasks"):
        raise SdlcError(f"{batch['id']} is stale; create a fresh batch plan before authorization.")


def batch_worktree_snapshot(s: Store) -> dict[str, str | None]:
    try:
        result = subprocess.run(
            ["git", "-C", str(s.root), "status", "--porcelain=v1", "-z", "--untracked-files=all"],
            check=False,
            capture_output=True,
        )
    except OSError as exc:
        raise SdlcError(f"Cannot inspect worktree scope with Git: {exc}") from exc
    if result.returncode:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise SdlcError(
            "Cannot inspect batch scope; run this command inside a Git worktree."
            + (f" Git reported: {message}" if message else "")
        )

    fields = result.stdout.split(b"\0")
    paths: set[str] = set()
    index = 0
    while index < len(fields):
        record = fields[index]
        index += 1
        if not record:
            continue
        if len(record) < 4 or record[2:3] != b" ":
            raise SdlcError("Git returned an unsupported worktree status record.")
        status = record[:2]
        path = os.fsdecode(record[3:]).replace("\\", "/")
        paths.add(path)
        if b"R" in status or b"C" in status:
            if index >= len(fields) or not fields[index]:
                raise SdlcError("Git returned an incomplete rename/copy status record.")
            paths.add(os.fsdecode(fields[index]).replace("\\", "/"))
            index += 1

    snapshot = {}
    for path in sorted(paths):
        if path == STATE_DIR or path.startswith(STATE_DIR + "/"):
            continue
        target = s.root / Path(path)
        if target.is_symlink():
            try:
                snapshot[path] = hashlib.sha256(os.readlink(target).encode("utf-8")).hexdigest()
            except OSError as exc:
                raise SdlcError(f"Cannot fingerprint changed symlink {path}: {exc}") from exc
        elif not target.exists():
            snapshot[path] = None
        elif target.is_file():
            try:
                digest = hashlib.sha256()
                with target.open("rb") as source:
                    for chunk in iter(lambda: source.read(1024 * 1024), b""):
                        digest.update(chunk)
                snapshot[path] = digest.hexdigest()
            except OSError as exc:
                raise SdlcError(f"Cannot fingerprint changed path {path}: {exc}") from exc
        else:
            raise SdlcError(f"Changed path is not a regular file: {path}")
    return snapshot


def batch_scope_drift(s: Store, batch: dict) -> list[str]:
    current = batch_worktree_snapshot(s)
    baseline = batch["worktree_baseline"]
    changed = {
        path for path in set(baseline) | set(current)
        if baseline.get(path) != current.get(path)
    }
    permitted = {
        path
        for task_id in (*batch["completed_task_ids"], batch["active_task_id"])
        if task_id is not None
        for path in batch["task_paths"][task_id]
    }
    return sorted(changed - permitted)


def save_batch_state(s: Store, state: dict) -> None:
    s._save(BATCHES_FILENAME, state)


def stop_task_batch(s: Store, state: dict, batch: dict, reason: str) -> None:
    stopped_at = now()
    batch.update(
        status="stopped",
        finished_at=stopped_at,
        outcome="stopped",
        stop_reason=reason,
        outstanding_task_ids=[
            task_id for task_id in batch["dependency_order"]
            if task_id not in batch["completed_task_ids"]
        ],
    )
    save_batch_state(s, state)
    s.log(
        "task-batch-stop",
        id=batch["id"],
        at=stopped_at,
        reason=reason,
        completed_task_ids=batch["completed_task_ids"],
        outstanding_task_ids=batch["outstanding_task_ids"],
    )
    print(f"{batch['id']} stopped: {reason}")
    run_sync_checkpoint_preview(s, "batch")


def batch_status_report(batch: dict) -> dict:
    return {
        key: batch[key] for key in (
            "id", "status", "task_ids", "dependency_order", "task_paths",
            "active_task_id", "completed_task_ids", "outstanding_task_ids",
            "authorized_by", "authorized_at", "started_at", "finished_at",
            "outcome", "stop_reason",
        )
    }


def cmd_task_batch_status(args: argparse.Namespace) -> int:
    s = open_store(args)
    state = load_batch_state(s)
    if args.id:
        batches = [s.find(state["batches"], args.id, "batch")]
    else:
        batches = state["batches"]
    print(json.dumps([batch_status_report(batch) for batch in batches], indent=2))
    return 0


def cmd_task_batch_stop(args: argparse.Namespace) -> int:
    reason = args.reason.strip()
    if not reason:
        raise SdlcError("Provide a non-empty reason when stopping a batch.")
    s = open_store(args)
    state = load_batch_state(s)
    batch = s.find(state["batches"], args.id, "batch")
    if batch["status"] not in ("authorized", "running"):
        raise SdlcError(f"{batch['id']} is not an active batch.")
    stop_task_batch(s, state, batch, reason)
    return 0


def cmd_task_batch_run(args: argparse.Namespace) -> int:
    s = open_store(args)
    state = load_batch_state(s)
    batch = s.find(state["batches"], args.id, "batch")
    if batch["status"] not in ("authorized", "running"):
        raise SdlcError(f"{batch['id']} has no unused authorization to run.")
    try:
        assert_current_batch_plan(s, batch)
        if batch["status"] == "authorized":
            if any(s.find(s.tasks, task_id, "task")["status"] != "todo"
                   for task_id in batch["task_ids"]):
                raise SdlcError("A task changed after authorization; nothing was started.")
            batch["worktree_baseline"] = batch_worktree_snapshot(s)
            batch.update(status="running", started_at=now())

        drift = batch_scope_drift(s, batch)
        if drift:
            stop_task_batch(s, state, batch, "out-of-scope worktree changes: " + ", ".join(drift))
            return 2

        if batch["active_task_id"]:
            active = s.find(s.tasks, batch["active_task_id"], "task")
            if active["status"] == "blocked":
                stop_task_batch(s, state, batch, f"{active['id']} is blocked.")
                return 2
            if active["status"] in ("in-progress", "review"):
                save_batch_state(s, state)
                print(
                    f"{batch['id']} is waiting for {active['id']} to finish its normal "
                    f"task workflow (current status: {active['status']})."
                )
                return 0
            if active["status"] not in ("done", "cancelled"):
                stop_task_batch(s, state, batch, f"{active['id']} left its expected task workflow.")
                return 2
            if active["status"] == "done":
                if not active.get("evidence"):
                    stop_task_batch(s, state, batch, f"{active['id']} has no verification evidence.")
                    return 2
                if (
                    active["type"] in CODE_TASK_TYPES
                    and documentation_enabled(s)
                    and not has_documentation_outcome(active)
                ):
                    stop_task_batch(
                        s, state, batch,
                        f"{active['id']} has no required documentation outcome.",
                    )
                    return 2
            batch["completed_task_ids"].append(active["id"])
            batch["outstanding_task_ids"].remove(active["id"])
            batch["active_task_id"] = None
            save_batch_state(s, state)

        next_task_id = next(
            (task_id for task_id in batch["dependency_order"]
             if task_id in batch["outstanding_task_ids"]),
            None,
        )
        if next_task_id is None:
            run_sync_checkpoint_preview(s, "batch")
            finished_at = now()
            batch.update(
                status="completed",
                finished_at=finished_at,
                outcome="completed",
                stop_reason=None,
            )
            save_batch_state(s, state)
            s.log(
                "task-batch-complete",
                id=batch["id"],
                at=finished_at,
                completed_task_ids=batch["completed_task_ids"],
            )
            print(f"{batch['id']} completed: {', '.join(batch['completed_task_ids'])}")
            return 0

        task = s.find(s.tasks, next_task_id, "task")
        if task["status"] in ("blocked", "review", "in-progress"):
            stop_task_batch(
                s, state, batch,
                f"{task['id']} has status {task['status']}; batch cannot start it.",
            )
            return 2
        if task["status"] != "todo":
            stop_task_batch(s, state, batch, f"{task['id']} has unexpected status {task['status']}.")
            return 2
        unfinished_dependencies = [
            dependency_id for dependency_id in task.get("depends_on", [])
            if s.find(s.tasks, dependency_id, "task")["status"] not in ("done", "cancelled")
        ]
        if unfinished_dependencies:
            stop_task_batch(
                s, state, batch,
                f"{task['id']} has unmet dependencies: {', '.join(unfinished_dependencies)}.",
            )
            return 2

        batch["active_task_id"] = task["id"]
        save_batch_state(s, state)
        update_args = argparse.Namespace(
            root=str(s.root),
            id=task["id"],
            status="in-progress",
            autonomous=False,
            milestone=None,
            cr=None,
            docs_updated=None,
            docs_not_needed=None,
            ui=None,
            evidence=None,
            note=None,
        )
        try:
            cmd_task_update(update_args)
        except SdlcError as exc:
            batch["active_task_id"] = None
            stop_task_batch(s, state, batch, f"Could not start {task['id']}: {exc}")
            raise
        s = open_store(args)
        state = load_batch_state(s)
        batch = s.find(state["batches"], args.id, "batch")
        s.log(
            "task-batch-task-start",
            id=batch["id"],
            task_id=task["id"],
            paths=batch["task_paths"][task["id"]],
        )
        print(
            f"{batch['id']} started {task['id']}. Complete its normal implementation, "
            "verification, documentation, and human-review steps, then run this command again."
        )
        return 0
    except SdlcError as exc:
        if batch["status"] in ("authorized", "running"):
            stop_task_batch(s, state, batch, str(exc))
        raise


# -------------------------------------------------------------- GitHub issues

ISSUE_LABEL = "sdlc"
ISSUE_CLOSED_STATUSES = ("done", "cancelled")
ISSUE_TYPES = ("epic", "feature", "task", "bug", "test", "doc", "chore", "deploy")
GITHUB_ISSUE_IDENTITY = re.compile(
    r"(?P<owner>[A-Za-z0-9-]+)/(?P<repo>[A-Za-z0-9._-]+)#(?P<number>[1-9]\d*)"
)


def github_issue_identity(repository: str, number: int) -> str:
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", repository):
        raise SdlcError("GitHub repository must use OWNER/REPO format.")
    if type(number) is not int or number < 1:
        raise SdlcError("GitHub issue number must be a positive integer.")
    return f"{repository.casefold()}#{number}"


def cmd_issues_import(args) -> int:
    s = open_store(args)
    identity = github_issue_identity(args.repo, args.number)
    existing = next(
        (task for task in s.tasks
         if str(task.get("source_issue", "")).casefold() == identity),
        None,
    )
    if existing:
        print(
            f"{identity} is already imported as {existing['id']} "
            f"[{existing['type']}]: {existing['title']}"
        )
        return 0

    if args.apply:
        if not args.type:
            raise SdlcError("Applying an issue import requires an explicit --type.")
        require_requirements_approval(s, "import a GitHub issue")

    requirements = [
        s.find(s.requirements, req_id, "requirement")
        for req_id in (args.req or [])
    ]
    req_ids = [req["id"] for req in requirements]
    if any(req["status"] == "removed" for req in requirements):
        raise SdlcError("Imported work cannot link to removed requirements.")
    if len(set(req_ids)) != len(req_ids):
        raise SdlcError("Requirement links must be unique.")
    if args.apply and args.type in ("feature", "change") and not req_ids:
        raise SdlcError("Feature/change imports must link to at least one requirement (--req).")

    try:
        issue = json.loads(run_gh([
            "issue", "view", str(args.number), "--repo", args.repo,
            "--json", "number,title,body,state",
        ]))
    except (TypeError, ValueError) as exc:
        raise SdlcError("GitHub returned invalid issue metadata.") from exc
    if (
        not isinstance(issue, dict)
        or type(issue.get("number")) is not int
        or issue["number"] != args.number
        or not isinstance(issue.get("title"), str)
        or not issue["title"].strip()
    ):
        raise SdlcError("GitHub returned incomplete or mismatched issue metadata.")

    title = re.sub(r"[\x00-\x1f\x7f]+", " ", issue["title"]).strip()
    if not title:
        raise SdlcError("GitHub issue title is empty after removing control characters.")
    active_req_ids = {
        req["id"] for req in s.requirements if req["status"] != "removed"
    }
    candidates = sorted({
        req_id.upper()
        for req_id in re.findall(
            r"\bREQ-\d+\b", f"{issue['title']}\n{issue.get('body') or ''}", re.IGNORECASE
        )
        if req_id.upper() in active_req_ids
    })
    state = re.sub(r"[\x00-\x1f\x7f]+", " ", str(issue.get("state") or "unknown")).strip()
    print(f"Issue: {identity} (state: {state or 'unknown'})")
    print(f"Proposed local task: {title}")
    print(f"Candidate requirement links: {', '.join(candidates) if candidates else 'none'}")
    print(f"Owner-selected requirement links: {', '.join(req_ids) if req_ids else 'none'}")
    print(f"Type: {args.type or 'not selected'}")
    if not args.apply:
        print("Preview only; no tracker or GitHub changes made.")
        print(
            f"To apply: issues import --repo {args.repo} --number {args.number} "
            "--apply --type TYPE [--req REQ-001]"
        )
        return 0

    task = {
        "id": next_id(s.tasks, "T"),
        "title": title,
        "type": args.type,
        "status": "todo",
        "requirements": req_ids,
        "depends_on": [],
        "milestone": None,
        "estimate": "",
        "evidence": [],
        "notes": [],
        "source_issue": identity,
        "created_at": now(),
        "updated_at": now(),
    }
    if args.ui is not None:
        task["ui"] = args.ui
    s.tasks.append(task)
    s.save_all()
    s.log(
        "issue-import", id=task["id"], source_issue=identity,
        type=task["type"], requirements=req_ids,
    )
    print(f"Imported {identity} as {task['id']} [{task['type']}] {task['title']}")
    return 0


def issue_type_label(entity_type: str, task: bool = False) -> str:
    if task and entity_type in ("feature", "change"):
        entity_type = "task"
    return f"type:{entity_type}"


def issue_priority_label(s: Store, req_ids: list[str]) -> str | None:
    priorities = {
        requirement["id"]: requirement["priority"]
        for requirement in s.requirements
        if requirement["status"] != "removed"
    }
    linked = [priorities[req_id] for req_id in req_ids if req_id in priorities]
    if not linked:
        return None
    priority = min(linked, key=REQ_PRIORITIES.index)
    return f"priority:{priority}"


def _milestone_description(milestone_id: str) -> str:
    return (
        f"<!-- sdlc:{milestone_id} -->\n"
        "_Managed by `sdlc issues sync`; tracker changes are authoritative._"
    )


def _label_names(issue: dict) -> set[str]:
    return {
        label["name"] if isinstance(label, dict) else label
        for label in issue.get("labels", [])
        if isinstance(label, (dict, str))
    }


def _managed_issue_label(label: str) -> bool:
    return label == ISSUE_LABEL or label.startswith(("sdlc:", "type:", "priority:"))


def run_gh(args: list[str], stdin: str | None = None) -> str:
    if not shutil.which("gh"):
        raise SdlcError("GitHub CLI (gh) not found. Install it and run: gh auth login")
    proc = subprocess.run(
        ["gh", *args], input=stdin, capture_output=True, text=True, encoding="utf-8"
    )
    if proc.returncode != 0:
        raise SdlcError(f"gh {' '.join(args[:2])} failed: {proc.stderr.strip()}")
    return proc.stdout


def issue_marker(entity_id: str) -> str:
    return f"<!-- sdlc:{entity_id} -->"


def issue_title(entity_id: str, title: str) -> str:
    return f"[{entity_id}] {title}"


def issue_body(s: Store, task: dict) -> str:
    lines = [
        issue_marker(task["id"]),
        f"**SDLC task** `{task['id']}` · type: {task['type']} · status: **{task['status']}**"
        + (f" · estimate: {task['estimate']}" if task.get("estimate") else ""),
        "",
    ]
    if task["requirements"]:
        lines.append("### Requirements")
        for req_id in task["requirements"]:
            req = next((r for r in s.requirements if r["id"] == req_id), None)
            lines.append(f"- **{req_id}** {req['title'] if req else '(unknown)'}")
            for criterion in (req or {}).get("acceptance", []):
                lines.append(f"  - [ ] {criterion}")
        lines.append("")
    if task.get("depends_on"):
        lines.append("### Depends on")
        for dep_id in task["depends_on"]:
            dep = next((t for t in s.tasks if t["id"] == dep_id), {})
            ref = f" (#{dep['issue']})" if dep.get("issue") else ""
            lines.append(f"- {dep_id}{ref} {dep.get('title', '')}".rstrip())
        lines.append("")
    if task["evidence"]:
        lines.append("### Verification evidence")
        lines.extend(f"- {e}" for e in task["evidence"])
        lines.append("")
    lines.append(
        "_Managed by `sdlc issues sync`. Change the task with `python sdlc/tools/sdlc.py task update`; "
        "edits to this title or body are overwritten._"
    )
    return "\n".join(lines)


def qa_defects_by_bug_task(s: Store) -> dict[str, dict]:
    state = read_qa_state(s)
    if not state["enabled"]:
        return {}
    bugs = {task["id"] for task in s.tasks if task["type"] == "bug"}
    by_task: dict[str, list[dict]] = {}
    for defect in qa_defects(state):
        for task_id in bugs.intersection(defect["tasks"]):
            by_task.setdefault(task_id, []).append(defect)
    for task_id, defects in sorted(by_task.items()):
        if len(defects) > 1:
            ids = ", ".join(defect["id"] for defect in defects)
            print(
                f"WARNING: QA projection skipped for {task_id}: multiple linked defects ({ids}).",
                file=sys.stderr,
            )
    return {task_id: defects[0] for task_id, defects in by_task.items() if len(defects) == 1}


def project_defect_values(defect: dict) -> dict[str, str]:
    return {
        "Defect Severity": defect["severity"],
        "Defect Priority": defect["priority"],
        "Defect Status": defect["status"],
    }


def project_defect_issue_body(record: dict, issue: dict | None, act: Callable[..., int]) -> str:
    body = record["body"]
    task = record["task"]
    if task is None or task["type"] != "bug":
        return body
    previous = QA_ISSUE_BLOCK.search(_norm(issue.get("body")) if issue else "")
    existing_block = previous.group() if previous else ""
    defect = record.get("qa_defect")
    if defect is None:
        return f"{body}\n\n{existing_block}" if existing_block else body
    values = project_defect_values(defect)
    block = "\n".join([
        "<!-- sdlc:qa-defect -->",
        f"### QA defect `{defect['id']}`",
        *(f"- **{field}:** {value}" for field, value in values.items()),
        "<!-- /sdlc:qa-defect -->",
    ])
    if block != existing_block:
        detail = ", ".join(f"{field}={value}" for field, value in values.items())
        result = f"{body}\n\n{block}"
        if issue:
            postcondition = {
                "kind": "issue-fields",
                "number": issue["number"],
                "fields": {
                    "body_sha256": hashlib.sha256(result.encode("utf-8")).hexdigest(),
                },
            }
        else:
            postcondition = {
                "kind": "issue-create",
                "entity_id": record["id"],
                "title_sha256": hashlib.sha256(record["title"].encode("utf-8")).hexdigest(),
                "body_sha256": hashlib.sha256(result.encode("utf-8")).hexdigest(),
                "labels": sorted(record["labels"]),
                "milestone_title_sha256": (
                    hashlib.sha256(record["milestone"].encode("utf-8")).hexdigest()
                    if record["milestone"] else None
                ),
            }
        record["qa_issue_body_action_index"] = act(
            f"project QA defect {defect['id']} on {task['id']}: {detail}",
            postcondition=postcondition,
        )
        return result
    return f"{body}\n\n{block}"


def issue_parent_map(s: Store) -> dict[str, str]:
    active_requirements = {
        requirement["id"]
        for requirement in s.requirements
        if requirement["status"] != "removed"
    }
    milestone_ids = {milestone["id"] for milestone in s.milestones}
    parents = {}

    for requirement in s.requirements:
        if requirement["id"] not in active_requirements:
            continue
        assigned_tasks = [
            task for task in s.tasks
            if requirement["id"] in task["requirements"]
            and task.get("milestone") in milestone_ids
        ]
        if assigned_tasks:
            earliest = min(
                assigned_tasks,
                key=lambda task: (task.get("created_at", ""), task["id"]),
            )
            parents[requirement["id"]] = earliest["milestone"]

    for task in s.tasks:
        requirements = task["requirements"]
        if requirements and requirements[0] in active_requirements:
            parents[task["id"]] = requirements[0]
        elif not requirements and task.get("milestone") in milestone_ids:
            parents[task["id"]] = task["milestone"]
    return parents


def milestone_rollup_tasks(s: Store, milestone_id: str) -> list[dict]:
    return [task for task in s.tasks if task.get("milestone") == milestone_id]


def requirement_rollup_tasks(s: Store, requirement_id: str) -> list[dict]:
    return [task for task in s.tasks if requirement_id in task["requirements"]]


def issue_rollup_status(tasks: list[dict]) -> str:
    if not tasks:
        return "Todo"
    statuses = [task["status"] for task in tasks]
    if all(status in ISSUE_CLOSED_STATUSES for status in statuses) and "done" in statuses:
        return "Done"
    if "blocked" in statuses:
        return "Blocked"
    if "in-progress" in statuses:
        return "In progress"
    if "review" in statuses:
        return "In review"
    return "Todo"


def project_task_status(task_status: str) -> str:
    return {
        "todo": "Todo",
        "in-progress": "In progress",
        "review": "In review",
        "blocked": "Blocked",
        "done": "Done",
        "cancelled": "Cancelled",
    }[task_status]


def milestone_issue_body(s: Store, milestone: dict) -> str:
    milestone_id = milestone["id"]
    tasks = milestone_rollup_tasks(s, milestone_id)
    status = issue_rollup_status(tasks)
    lines = [
        issue_marker(milestone_id),
        f"**SDLC milestone** `{milestone_id}` · status: **{status}**",
    ]
    if milestone.get("due_date"):
        lines.append(f"Due date: {milestone['due_date']}")
    lines.extend(["", "### Tasks"])
    if tasks:
        lines.extend(
            f"- `{task['id']}` {task['title']} — **{task['status']}**"
            for task in tasks
        )
    else:
        lines.append("- No tasks assigned.")
    lines.extend([
        "",
        "_Managed by `sdlc issues sync`; tracker changes are authoritative._",
    ])
    return "\n".join(lines)


def requirement_issue_body(
    s: Store, requirement: dict
) -> str:
    req_id = requirement["id"]
    tasks = requirement_rollup_tasks(s, req_id)
    status = issue_rollup_status(tasks)
    lines = [
        issue_marker(req_id),
        f"**SDLC requirement** `{req_id}` · priority: **{requirement['priority']}** "
        f"· lifecycle: **{requirement['status']}** · delivery: **{status}**",
        "",
    ]
    if requirement.get("acceptance"):
        lines.append("### Acceptance criteria")
        lines.extend(f"- [ ] {criterion}" for criterion in requirement["acceptance"])
        lines.append("")
    lines.append("### Tasks")
    if tasks:
        lines.extend(
            f"- `{task['id']}` {task['title']} — **{task['status']}**"
            for task in tasks
        )
    else:
        lines.append("- No tasks linked.")
    lines.extend([
        "",
        "_Managed by `sdlc issues sync`; tracker changes are authoritative._",
    ])
    return "\n".join(lines)


def _norm(text: str) -> str:
    return (text or "").replace("\r\n", "\n").strip()


def resolve_sync_repository(args) -> str:
    if args.repo:
        repository = args.repo
    else:
        try:
            repository = json.loads(run_gh(["repo", "view", "--json", "nameWithOwner"])).get("nameWithOwner")
        except (AttributeError, TypeError, ValueError) as exc:
            raise SdlcError("Cannot determine the current GitHub repository for sync authorization.") from exc
    if not isinstance(repository, str) or not re.fullmatch(
        r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", repository
    ):
        raise SdlcError("GitHub repository must use OWNER/REPO format.")
    return repository


def validate_github_sync_grant(
    s: Store, grant_id: str, repository: str, project: str, authorization: str
) -> tuple[dict, dict]:
    state = load_autonomy(s)
    if state["profile"] == "assisted":
        raise SdlcError("GitHub sync grants require the Balanced or Autonomous profile.")
    grant = next(
        (item for item in state["grants"] if item["id"] == grant_id and item["kind"] == "github-sync"),
        None,
    )
    if grant is None:
        raise SdlcError(f"No GitHub sync grant {grant_id!r} exists.")
    disposition = autonomy_grant_status(grant, autonomy_utc(now()))
    if disposition != "recorded":
        raise SdlcError(f"GitHub sync grant {grant_id} is {disposition}; per-run review is required.")
    scope = grant["scope"]
    if scope["repository"].casefold() != repository.casefold():
        raise SdlcError("GitHub sync grant repository does not match the requested target.")
    if scope["project"].casefold() != project.casefold():
        raise SdlcError("GitHub sync grant Project does not match the requested target.")
    if scope["authorization"] != authorization:
        raise SdlcError("GitHub identity or authorization scopes changed; the sync grant is stale.")
    return state, grant


def evaluate_github_sync_grant(actions: list[str], grant: dict, project: str) -> list[str]:
    scope = grant["scope"]
    allowed_fields = set(scope["fields"])
    created_issues = set()
    denials = []
    for action in actions:
        match = re.match(r"^create issue for ([A-Za-z0-9][A-Za-z0-9-]*):", action)
        if match:
            issue_id = match.group(1)
            if not scope["create_issues"]:
                denials.append(f"issue creation for {issue_id} is not granted")
            else:
                created_issues.add(issue_id)
            continue

        match = re.fullmatch(
            r"add planned issue ([A-Za-z0-9][A-Za-z0-9-]*) to GitHub Project ([A-Za-z0-9-]+/[1-9]\d*)",
            action,
        )
        if match:
            issue_id, target = match.groups()
            if issue_id not in created_issues or target.casefold() != project.casefold():
                denials.append(f"Project membership change for {issue_id} is outside managed issue creation")
            continue

        match = re.fullmatch(
            r"set planned issue ([A-Za-z0-9][A-Za-z0-9-]*) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)=.*",
            action,
        )
        if match:
            issue_id, field = match.groups()
            if field in QA_PROJECT_FIELD_OPTIONS:
                denials.append(f"QA Project field {field!r} requires per-run review")
            elif issue_id not in created_issues or f"project:{field}" not in allowed_fields:
                denials.append(f"Project field {field!r} for {issue_id} is not granted")
            continue

        match = re.fullmatch(
            r"update #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\): (issue:title|issue:body)(?:, (issue:title|issue:body))*",
            action,
        )
        if match:
            issue_id = match.group(1)
            fields = set(re.findall(r"issue:(?:title|body)", action.split("): ", 1)[1]))
            denied_fields = sorted(field for field in fields if field not in allowed_fields)
            if denied_fields:
                denials.append(f"Issue fields for {issue_id} are not granted: {', '.join(denied_fields)}")
            continue

        match = re.fullmatch(
            r"(?:set #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\)|"
            r"clear #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\)) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)(?:=.*)?",
            action,
        )
        if match:
            issue_id = match.group(1) or match.group(2)
            field = match.group(3)
            if field in QA_PROJECT_FIELD_OPTIONS:
                denials.append(f"QA Project field {field!r} requires per-run review")
            elif f"project:{field}" not in allowed_fields:
                denials.append(f"Project field {field!r} for {issue_id} is not granted")
            continue

        if action.startswith("remove parent from "):
            denials.append(f"unlink requires per-run review: {action}")
        elif action.startswith(("link ", "move ")):
            denials.append(f"parent-link change requires per-run review: {action}")
        else:
            denials.append(f"operation requires per-run review: {action}")
    return list(dict.fromkeys(denials))


def normalize_sync_action(action: str) -> str:
    patterns = (
        (r"^create issue for ([A-Za-z0-9][A-Za-z0-9-]*):", r"create-issue:\1"),
        (
            r"^add planned issue ([A-Za-z0-9][A-Za-z0-9-]*) to GitHub Project (.+)$",
            r"project-item-add:\1:\2",
        ),
        (
            r"^add #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\) to GitHub Project (.+)$",
            r"project-item-add:\1:\2",
        ),
        (
            r"^set planned issue ([A-Za-z0-9][A-Za-z0-9-]*) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)=(.*)$",
            r"project-field-set:\1:\2=\3",
        ),
        (
            r"^set #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)=(.*)$",
            r"project-field-set:\1:\2=\3",
        ),
        (
            r"^clear #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\) Project field "
            r"([A-Za-z0-9][A-Za-z0-9 _.-]*)$",
            r"project-field-clear:\1:\2",
        ),
    )
    for pattern, replacement in patterns:
        normalized, count = re.subn(pattern, replacement, action)
        if count:
            return normalized
    update = re.fullmatch(
        r"update #\d+ \(([A-Za-z0-9][A-Za-z0-9-]*)\): (issue:title|issue:body)(?:, (issue:title|issue:body))*",
        action,
    )
    if update:
        fields = ",".join(sorted(set(re.findall(r"issue:(?:title|body)", action))))
        return f"issue-update:{update.group(1)}:{fields}"
    return action


def sync_action_ids(actions: list[str]) -> list[str]:
    return sorted({
        autonomy_digest({"action": normalize_sync_action(action)})
        for action in actions
    })


def sync_action_outcome(action: str, postcondition: dict | None = None) -> dict:
    normalized = normalize_sync_action(action)
    return {
        "action_id": autonomy_digest({"action": normalized}),
        "outcome": "unknown",
        "postcondition": postcondition,
    }


def valid_sync_postcondition(value: object) -> bool:
    if value is None:
        return True
    if not isinstance(value, dict) or not isinstance(value.get("kind"), str):
        return False
    kind = value["kind"]

    def digest(item: object) -> bool:
        return isinstance(item, str) and bool(re.fullmatch(r"[0-9a-f]{64}", item))
    if kind == "issue-fields":
        fields = value.get("fields")
        return (
            set(value) == {"kind", "number", "fields"}
            and type(value.get("number")) is int and value["number"] > 0
            and isinstance(fields, dict) and bool(fields)
            and all(name in ("title_sha256", "body_sha256") and digest(item)
                    for name, item in fields.items())
        )
    if kind == "issue-label":
        return (
            set(value) == {"kind", "number", "name_sha256", "present"}
            and type(value.get("number")) is int and value["number"] > 0
            and digest(value.get("name_sha256"))
            and type(value.get("present")) is bool
        )
    if kind == "issue-milestone":
        return (
            set(value) == {"kind", "number", "title_sha256"}
            and type(value.get("number")) is int and value["number"] > 0
            and (value["title_sha256"] is None or digest(value["title_sha256"]))
        )
    if kind == "issue-state":
        return (
            set(value) == {"kind", "number", "state"}
            and type(value.get("number")) is int and value["number"] > 0
            and value.get("state") in ("OPEN", "CLOSED")
        )
    if kind == "issue-parent":
        return (
            set(value) == {"kind", "number", "parent_id"}
            and (value.get("number") is None or (
                type(value.get("number")) is int and value["number"] > 0
            ))
            and (value.get("parent_id") is None or isinstance(value.get("parent_id"), str))
        )
    if kind == "project-field":
        return (
            set(value) == {
                "kind", "project", "issue_number", "field", "value_type", "value_sha256",
            }
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and type(value.get("issue_number")) is int and value["issue_number"] > 0
            and isinstance(value.get("field"), str) and bool(value["field"])
            and value.get("value_type") in ("SINGLE_SELECT", "TEXT")
            and (value["value_sha256"] is None or digest(value["value_sha256"]))
        )
    if kind == "project-item":
        return (
            set(value) == {"kind", "project", "issue_number"}
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and type(value.get("issue_number")) is int and value["issue_number"] > 0
        )
    if kind == "project-field-schema":
        return (
            set(value) == {"kind", "project", "name", "type", "options"}
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and isinstance(value.get("name"), str) and bool(value["name"])
            and isinstance(value.get("type"), str)
            and isinstance(value.get("options"), list)
            and all(isinstance(item, str) for item in value["options"])
        )
    if kind == "project-field-options":
        return (
            set(value) == {"kind", "project", "name", "options"}
            and isinstance(value.get("project"), str)
            and bool(GITHUB_PROJECT_REF.fullmatch(value["project"]))
            and isinstance(value.get("name"), str) and bool(value["name"])
            and isinstance(value.get("options"), list)
            and all(isinstance(item, str) for item in value["options"])
        )
    if kind == "milestone":
        return (
            set(value) == {
                "kind", "repository", "marker", "title_sha256",
                "description_sha256", "due_on",
            }
            and isinstance(value.get("repository"), str)
            and bool(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", value["repository"]))
            and isinstance(value.get("marker"), str)
            and bool(re.fullmatch(r"M\d+", value["marker"]))
            and digest(value.get("title_sha256"))
            and digest(value.get("description_sha256"))
            and (value.get("due_on") is None or isinstance(value.get("due_on"), str))
        )
    if kind == "label":
        return (
            set(value) == {"kind", "repository", "name_sha256"}
            and isinstance(value.get("repository"), str)
            and bool(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", value["repository"]))
            and digest(value.get("name_sha256"))
        )
    if kind == "issue-create":
        return (
            set(value) == {
                "kind", "entity_id", "title_sha256", "body_sha256", "labels",
                "milestone_title_sha256",
            }
            and isinstance(value.get("entity_id"), str)
            and bool(re.fullmatch(r"(?:M\d+|REQ-\d+|T-\d+)", value["entity_id"]))
            and digest(value.get("title_sha256"))
            and digest(value.get("body_sha256"))
            and isinstance(value.get("labels"), list)
            and all(isinstance(item, str) for item in value["labels"])
            and (
                value["milestone_title_sha256"] is None
                or digest(value["milestone_title_sha256"])
            )
        )
    return False


def valid_sync_action_outcome(value: object, action_ids: set[str]) -> bool:
    if not isinstance(value, dict) or set(value) != {
        "action_id", "outcome", "postcondition",
    }:
        return False
    action_id = value.get("action_id")
    return (
        isinstance(action_id, str)
        and action_id in action_ids
        and value.get("outcome") in ("applied", "failed", "unknown")
        and valid_sync_postcondition(value.get("postcondition"))
    )


def mark_sync_actions_applied(action_outcomes: list[dict], action_indexes: list[int]) -> None:
    for action_index in action_indexes:
        if not 0 <= action_index < len(action_outcomes):
            continue
        action_outcome = action_outcomes[action_index]
        if action_outcome["outcome"] == "unknown":
            action_outcome["outcome"] = "applied"


def pending_sync_fingerprint(
    repository: str,
    project: str,
    action_ids: list[str],
    records_sha256: str | None,
    checkpoint: str = "manual",
) -> str:
    return autonomy_digest({
        "repository": repository.casefold(),
        "project": project.casefold(),
        "checkpoint": checkpoint,
        "action_ids": sorted(set(action_ids)),
        "records_sha256": records_sha256,
    })


def load_pending_sync_state(s: Store) -> dict:
    path = s.dir / PENDING_SYNC_FILENAME
    if not path.exists():
        return {"version": PENDING_SYNC_VERSION, "entries": []}
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {PENDING_SYNC_FILENAME}: {exc}") from exc
    if (
        not isinstance(state, dict)
        or set(state) != {"version", "entries"}
        or type(state.get("version")) is not int
        or state["version"] != PENDING_SYNC_VERSION
        or not isinstance(state.get("entries"), list)
    ):
        raise SdlcError(
            f"{PENDING_SYNC_FILENAME} must contain version {PENDING_SYNC_VERSION} and an entries list."
        )
    required = {
        "id", "repository", "project", "checkpoint", "decision", "preview_sha256",
        "records_sha256", "action_ids", "resolved_action_ids", "status", "created_at",
        "resolved_at", "last_sync_sha256",
    }
    ids = set()
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    for entry in state["entries"]:
        if not isinstance(entry, dict) or set(entry) != required:
            raise SdlcError(f"{PENDING_SYNC_FILENAME} contains an incomplete entry.")
        if not isinstance(entry["id"], str) or not re.fullmatch(r"PS-\d{3,}", entry["id"]):
            raise SdlcError(f"{PENDING_SYNC_FILENAME} contains an invalid entry ID.")
        if entry["id"] in ids:
            raise SdlcError(f"{PENDING_SYNC_FILENAME} contains duplicate entry ID {entry['id']}.")
        ids.add(entry["id"])
        if (
            not isinstance(entry["repository"], str)
            or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", entry["repository"])
            or not isinstance(entry["project"], str)
            or (entry["project"] and not GITHUB_PROJECT_REF.fullmatch(entry["project"]))
            or not isinstance(entry["checkpoint"], str)
            or not entry["checkpoint"].strip()
            or entry["decision"] not in ("declined", "failed", "unapplied")
            or not isinstance(entry["preview_sha256"], str)
            or not digest_pattern.fullmatch(entry["preview_sha256"])
            or (
                entry["records_sha256"] is not None
                and (
                    not isinstance(entry["records_sha256"], str)
                    or not digest_pattern.fullmatch(entry["records_sha256"])
                )
            )
        ):
            raise SdlcError(f"{entry['id']} contains invalid target or preview metadata.")
        for key in ("action_ids", "resolved_action_ids"):
            values = entry[key]
            if (
                not isinstance(values, list)
                or any(not isinstance(value, str) or not digest_pattern.fullmatch(value) for value in values)
                or len(values) != len(set(values))
            ):
                raise SdlcError(f"{entry['id']} contains invalid {key}.")
            if key == "action_ids" and entry["status"] == "pending" and not values:
                raise SdlcError(f"{entry['id']} has no unresolved action IDs.")
        if set(entry["action_ids"]).intersection(entry["resolved_action_ids"]):
            raise SdlcError(f"{entry['id']} marks actions both pending and resolved.")
        if entry["status"] not in ("pending", "resolved"):
            raise SdlcError(f"{entry['id']} has unknown status {entry['status']!r}.")
        if not isinstance(entry["created_at"], str) or not entry["created_at"].strip():
            raise SdlcError(f"{entry['id']} has no creation timestamp.")
        if entry["status"] == "pending" and (
            not entry["action_ids"] or entry["resolved_at"] is not None
        ):
            raise SdlcError(f"{entry['id']} has inconsistent pending status.")
        if entry["status"] == "resolved" and (
            entry["action_ids"]
            or not entry["resolved_action_ids"]
            or not isinstance(entry["resolved_at"], str)
        ):
            raise SdlcError(f"{entry['id']} has inconsistent resolved status.")
        for key in ("resolved_at", "last_sync_sha256"):
            if entry[key] is not None and not isinstance(entry[key], str):
                raise SdlcError(f"{entry['id']} has invalid {key}.")
        if entry["last_sync_sha256"] is not None and not digest_pattern.fullmatch(entry["last_sync_sha256"]):
            raise SdlcError(f"{entry['id']} has an invalid successful sync fingerprint.")
        expected = pending_sync_fingerprint(
            entry["repository"], entry["project"],
            [*entry["action_ids"], *entry["resolved_action_ids"]],
            entry["records_sha256"],
            entry["checkpoint"],
        )
        if expected != entry["preview_sha256"]:
            raise SdlcError(f"{entry['id']} preview fingerprint does not match its action scope.")
    return state


def save_pending_sync_state(s: Store, state: dict) -> None:
    s._save(PENDING_SYNC_FILENAME, state)


def record_pending_sync(
    s: Store,
    *,
    repository: str,
    project: str,
    checkpoint: str,
    decision: str,
    action_ids: list[str],
    records_sha256: str | None,
    preview_sha256: str | None = None,
    action_outcomes: list[dict] | None = None,
) -> dict | None:
    if decision not in ("declined", "failed", "unapplied"):
        raise SdlcError(f"Unknown pending sync decision {decision!r}.")
    action_ids = sorted(set(action_ids))
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    if any(not isinstance(action_id, str) or not digest_pattern.fullmatch(action_id) for action_id in action_ids):
        raise SdlcError("Pending sync action IDs must be lowercase SHA-256 fingerprints.")
    if records_sha256 is not None and not digest_pattern.fullmatch(records_sha256):
        raise SdlcError("Pending sync records fingerprint must be a lowercase SHA-256 value.")
    if not action_ids:
        return None
    expected_fingerprint = pending_sync_fingerprint(
        repository, project, action_ids, records_sha256, checkpoint
    )
    if preview_sha256 is not None and preview_sha256 != expected_fingerprint:
        raise SdlcError("Pending sync preview fingerprint does not match the recorded target and actions.")
    state = load_pending_sync_state(s)
    existing = next(
        (entry for entry in state["entries"] if entry["preview_sha256"] == expected_fingerprint),
        None,
    )
    if existing is not None:
        if (
            existing["repository"].casefold() != repository.casefold()
            or existing["project"].casefold() != project.casefold()
            or existing["checkpoint"] != checkpoint
            or existing["decision"] != decision
        ):
            raise SdlcError("This sync preview is already recorded with different outcome metadata.")
        return existing
    at = now()
    entry = {
        "id": next_id(state["entries"], "PS"),
        "repository": repository,
        "project": project,
        "checkpoint": checkpoint,
        "decision": decision,
        "preview_sha256": expected_fingerprint,
        "records_sha256": records_sha256,
        "action_ids": action_ids,
        "resolved_action_ids": [],
        "status": "pending",
        "created_at": at,
        "resolved_at": None,
        "last_sync_sha256": None,
    }
    state["entries"].append(entry)
    save_pending_sync_state(s, state)
    outcomes_by_id = {}
    for outcome in action_outcomes or []:
        if not valid_sync_action_outcome(outcome, set(action_ids)):
            raise SdlcError("Pending sync contains invalid action outcome details.")
        action_id = outcome.get("action_id")
        if action_id not in action_ids:
            continue
        existing_outcome = outcomes_by_id.get(action_id)
        if existing_outcome is None:
            outcomes_by_id[action_id] = outcome
        elif existing_outcome != outcome:
            outcomes_by_id[action_id] = {
                "action_id": action_id,
                "outcome": "unknown",
                "postcondition": None,
            }
    s.log(
        "issues-pending-record",
        entry=entry,
        action_outcomes=[outcomes_by_id[action_id] for action_id in sorted(outcomes_by_id)],
    )
    return entry


def pending_sync_verification_fingerprint(
    entry_id: str,
    repository: str,
    project: str,
    action_results: list[dict],
    at: str,
) -> str:
    return autonomy_digest({
        "entry_id": entry_id,
        "repository": repository.casefold(),
        "project": project.casefold(),
        "action_results": action_results,
        "at": at,
    })


def verify_pending_sync_postcondition(
    repository: str,
    descriptor: dict | None,
    cache: dict,
) -> tuple[bool, str]:
    if not isinstance(descriptor, dict):
        return False, "No supported postcondition descriptor was recorded."
    kind = descriptor.get("kind")

    def issue(number: int) -> dict:
        issues = cache.setdefault("issues", {})
        if number not in issues:
            response = run_gh([
                "issue", "view", str(number), "--repo", repository,
                "--json", "id,number,state,title,body,labels,milestone,parent",
            ])
            try:
                value = json.loads(response)
            except json.JSONDecodeError as exc:
                raise SdlcError("GitHub returned invalid issue metadata during pending verification.") from exc
            if not isinstance(value, dict) or value.get("number") != number:
                raise SdlcError("GitHub returned mismatched issue metadata during pending verification.")
            issues[number] = value
        return issues[number]

    def project(target: str) -> tuple[dict, list[dict]]:
        projects = cache.setdefault("projects", {})
        if target not in projects:
            item = load_github_project(target)
            projects[target] = (item, load_github_project_items(item["id"]))
        return projects[target]

    try:
        if kind == "issue-fields":
            number = descriptor.get("number")
            fields = descriptor.get("fields")
            if type(number) is not int or number < 1 or not isinstance(fields, dict):
                return False, "Issue-field descriptor is incomplete."
            actual = issue(number)
            for name, expected in fields.items():
                if name == "title_sha256":
                    value = actual.get("title")
                elif name == "body_sha256":
                    value = actual.get("body")
                else:
                    return False, "Issue-field descriptor contains an unsupported field."
                if not isinstance(value, str) or hashlib.sha256(value.encode("utf-8")).hexdigest() != expected:
                    return False, "GitHub issue fields do not match the recorded postcondition."
            return True, "Issue fields match the recorded postcondition."

        if kind == "issue-label":
            number = descriptor.get("number")
            label_hash = descriptor.get("name_sha256")
            present = descriptor.get("present")
            if type(number) is not int or number < 1 or not re.fullmatch(r"[0-9a-f]{64}", str(label_hash)):
                return False, "Issue-label descriptor is incomplete."
            if type(present) is not bool:
                return False, "Issue-label descriptor has an invalid presence value."
            labels = _label_names(issue(number))
            found = any(
                hashlib.sha256(label.encode("utf-8")).hexdigest() == label_hash
                for label in labels
            )
            if found != present:
                return False, "GitHub issue label state does not match the recorded postcondition."
            return True, "Issue label state matches the recorded postcondition."

        if kind == "issue-milestone":
            number = descriptor.get("number")
            expected = descriptor.get("title_sha256")
            if type(number) is not int or number < 1 or (
                expected is not None and not re.fullmatch(r"[0-9a-f]{64}", str(expected))
            ):
                return False, "Issue-milestone descriptor is incomplete."
            milestone = issue(number).get("milestone")
            actual_hash = (
                hashlib.sha256(milestone["title"].encode("utf-8")).hexdigest()
                if isinstance(milestone, dict) and isinstance(milestone.get("title"), str)
                else None
            )
            if actual_hash != expected:
                return False, "GitHub issue milestone does not match the recorded postcondition."
            return True, "Issue milestone matches the recorded postcondition."

        if kind == "issue-state":
            number = descriptor.get("number")
            expected = descriptor.get("state")
            if type(number) is not int or number < 1 or expected not in ("OPEN", "CLOSED"):
                return False, "Issue-state descriptor is incomplete."
            if str(issue(number).get("state", "")).upper() != expected:
                return False, "GitHub issue state does not match the recorded postcondition."
            return True, "Issue state matches the recorded postcondition."

        if kind == "issue-parent":
            number = descriptor.get("number")
            expected_parent = descriptor.get("parent_id")
            if type(number) is not int or number < 1 or (
                expected_parent is not None and not isinstance(expected_parent, str)
            ):
                return False, "Issue-parent descriptor is incomplete."
            parent = issue(number).get("parent")
            actual_parent = parent.get("id") if isinstance(parent, dict) else None
            if actual_parent != expected_parent:
                return False, "GitHub issue parent does not match the recorded postcondition."
            return True, "Issue parent matches the recorded postcondition."

        if kind == "project-field":
            target = descriptor.get("project")
            number = descriptor.get("issue_number")
            field_name = descriptor.get("field")
            value_type = descriptor.get("value_type")
            expected_hash = descriptor.get("value_sha256")
            if (
                not isinstance(target, str) or not GITHUB_PROJECT_REF.fullmatch(target)
                or type(number) is not int or number < 1
                or not isinstance(field_name, str) or not field_name
                or value_type not in ("SINGLE_SELECT", "TEXT")
                or (
                    expected_hash is not None
                    and not re.fullmatch(r"[0-9a-f]{64}", str(expected_hash))
                )
            ):
                return False, "Project-field descriptor is incomplete."
            project_data, items = project(target)
            issue_id = issue(number).get("id")
            if not isinstance(issue_id, str) or not issue_id:
                return False, "GitHub issue ID is unavailable for Project verification."
            matching_items = [
                item for item in items
                if (item.get("content") or {}).get("id") == issue_id
            ]
            if len(matching_items) != 1:
                return False, "GitHub Project item is missing or ambiguous."
            fields = (project_data.get("fields") or {}).get("nodes") or []
            matching_fields = [
                field for field in fields
                if field.get("name", "").casefold() == field_name.casefold()
            ]
            if len(matching_fields) != 1:
                return False, "GitHub Project field is missing or ambiguous."
            if project_field_type(matching_fields[0]) != value_type:
                return False, "GitHub Project field type differs from the recorded postcondition."
            value = project_item_field_values(matching_items[0]).get(field_name)
            if expected_hash is None:
                if value is not None:
                    return False, "GitHub Project field is not cleared."
                return True, "Project field is cleared."
            actual = (
                value.get("name") if value_type == "SINGLE_SELECT"
                else value.get("text") if value else None
            ) if value else None
            if not isinstance(actual, str) or hashlib.sha256(actual.encode("utf-8")).hexdigest() != expected_hash:
                return False, "GitHub Project field does not match the recorded postcondition."
            return True, "Project field matches the recorded postcondition."

        if kind == "project-item":
            target = descriptor.get("project")
            number = descriptor.get("issue_number")
            if (
                not isinstance(target, str) or not GITHUB_PROJECT_REF.fullmatch(target)
                or type(number) is not int or number < 1
            ):
                return False, "Project-item descriptor is incomplete."
            _, items = project(target)
            issue_id = issue(number).get("id")
            if not isinstance(issue_id, str) or not issue_id:
                return False, "GitHub issue ID is unavailable for Project verification."
            matches = [
                item for item in items
                if (item.get("content") or {}).get("id") == issue_id
            ]
            if len(matches) != 1:
                return False, "GitHub Project item is missing or ambiguous."
            return True, "GitHub Project item exists."

        if kind in ("project-field-schema", "project-field-options"):
            target = descriptor.get("project")
            name = descriptor.get("name")
            if (
                not isinstance(target, str) or not GITHUB_PROJECT_REF.fullmatch(target)
                or not isinstance(name, str) or not name
            ):
                return False, "Project-schema descriptor is incomplete."
            project_data, _ = project(target)
            fields = (project_data.get("fields") or {}).get("nodes") or []
            matches = [
                field for field in fields
                if field.get("name", "").casefold() == name.casefold()
            ]
            if len(matches) != 1:
                return False, "GitHub Project field is missing or ambiguous."
            field = matches[0]
            expected_options = descriptor.get("options")
            actual_options = sorted(
                option.get("name")
                for option in field.get("options", [])
                if isinstance(option.get("name"), str)
            )
            if kind == "project-field-schema":
                expected_type = descriptor.get("type")
                if project_field_type(field) != expected_type:
                    return False, "GitHub Project field type differs from the recorded postcondition."
            if not isinstance(expected_options, list) or not set(expected_options).issubset(actual_options):
                return False, "GitHub Project field options do not match the recorded postcondition."
            return True, "Project field schema matches the recorded postcondition."

        if kind == "milestone":
            milestone_repository = descriptor.get("repository")
            marker = descriptor.get("marker")
            if (
                not isinstance(milestone_repository, str)
                or not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", milestone_repository)
                or not isinstance(marker, str) or not re.fullmatch(r"M\d+", marker)
            ):
                return False, "Milestone descriptor is incomplete."
            milestones = cache.setdefault("milestones", {})
            if milestone_repository not in milestones:
                response = run_gh([
                    "api", f"repos/{milestone_repository}/milestones?state=all&per_page=100",
                    "--paginate",
                ])
                try:
                    milestones[milestone_repository] = json.loads(response)
                except json.JSONDecodeError as exc:
                    raise SdlcError("GitHub returned invalid milestone metadata during pending verification.") from exc
            matches = [
                item for item in milestones[milestone_repository]
                if re.search(
                    rf"<!-- sdlc:{re.escape(marker)} -->",
                    item.get("description") or "",
                )
            ]
            if len(matches) != 1:
                return False, "GitHub milestone is missing or ambiguous."
            milestone = matches[0]
            title_hash = hashlib.sha256(milestone["title"].encode("utf-8")).hexdigest()
            description_hash = hashlib.sha256(
                (milestone.get("description") or "").encode("utf-8")
            ).hexdigest()
            if (
                title_hash != descriptor.get("title_sha256")
                or description_hash != descriptor.get("description_sha256")
                or milestone.get("due_on") != descriptor.get("due_on")
            ):
                return False, "GitHub milestone does not match the recorded postcondition."
            return True, "Milestone matches the recorded postcondition."

        if kind == "label":
            name_hash = descriptor.get("name_sha256")
            if not re.fullmatch(r"[0-9a-f]{64}", str(name_hash)):
                return False, "Label descriptor is incomplete."
            labels = cache.setdefault("labels", {})
            if repository not in labels:
                response = run_gh([
                    "label", "list", "--repo", repository, "--limit", "1000", "--json", "name",
                ])
                try:
                    labels[repository] = json.loads(response)
                except json.JSONDecodeError as exc:
                    raise SdlcError("GitHub returned invalid label metadata during pending verification.") from exc
            found = any(
                hashlib.sha256(label.get("name", "").encode("utf-8")).hexdigest() == name_hash
                for label in labels[repository]
                if isinstance(label.get("name"), str)
            )
            if not found:
                return False, "GitHub label is absent."
            return True, "GitHub label exists."

        if kind == "issue-create":
            entity_id = descriptor.get("entity_id")
            if not isinstance(entity_id, str) or not re.fullmatch(r"(?:M\d+|REQ-\d+|T-\d+)", entity_id):
                return False, "Issue-creation descriptor is incomplete."
            issue_lists = cache.setdefault("issue_lists", {})
            if repository not in issue_lists:
                response = run_gh([
                    "issue", "list", "--repo", repository, "--label", ISSUE_LABEL,
                    "--state", "all", "--limit", "1000",
                    "--json", "id,number,state,title,body,labels,milestone,parent",
                ])
                try:
                    issue_lists[repository] = json.loads(response)
                except json.JSONDecodeError as exc:
                    raise SdlcError("GitHub returned invalid issue metadata during pending verification.") from exc
            matches = [
                item for item in issue_lists[repository]
                if re.search(
                    rf"<!-- sdlc:{re.escape(entity_id)} -->",
                    item.get("body") or "",
                )
            ]
            if len(matches) != 1:
                return False, "GitHub issue is missing or ambiguous."
            created = matches[0]
            labels = _label_names(created)
            milestone = created.get("milestone")
            milestone_hash = (
                hashlib.sha256(milestone["title"].encode("utf-8")).hexdigest()
                if isinstance(milestone, dict) and isinstance(milestone.get("title"), str)
                else None
            )
            if (
                hashlib.sha256((created.get("title") or "").encode("utf-8")).hexdigest()
                != descriptor.get("title_sha256")
                or hashlib.sha256((created.get("body") or "").encode("utf-8")).hexdigest()
                != descriptor.get("body_sha256")
                or not set(descriptor.get("labels", [])).issubset(labels)
                or milestone_hash != descriptor.get("milestone_title_sha256")
            ):
                return False, "GitHub issue does not match the recorded creation postcondition."
            return True, "Created issue matches the recorded postcondition."
    except SdlcError:
        return False, "Read-only GitHub verification failed; details omitted from the audit."

    return False, "No read-only verifier is available for this action type."


def cmd_issues_pending_verify(args: argparse.Namespace) -> int:
    s = open_store(args)
    state = load_pending_sync_state(s)
    pending = [entry for entry in state["entries"] if entry["status"] == "pending"]
    if not pending:
        print("No pending GitHub sync actions.")
        return 0
    events = s.history()
    updated = False
    cache = {}
    for entry in pending:
        if entry["project"]:
            require_github_project_scope(entry["project"])
        creation_events = [
            event for event in events
            if event.get("event") == "issues-pending-record"
            and (event.get("entry") or {}).get("id") == entry["id"]
        ]
        if len(creation_events) != 1:
            raise SdlcError(f"{entry['id']} has no unique pending-sync creation history.")
        action_outcomes = creation_events[0].get("action_outcomes", [])
        original_action_ids = set(entry["action_ids"]).union(entry["resolved_action_ids"])
        if (
            not isinstance(action_outcomes, list)
            or any(
                not valid_sync_action_outcome(outcome, original_action_ids)
                for outcome in action_outcomes
            )
            or len({
                outcome["action_id"] for outcome in action_outcomes
                if isinstance(outcome, dict) and isinstance(outcome.get("action_id"), str)
            }) != len(action_outcomes)
        ):
            raise SdlcError(f"{entry['id']} has invalid per-action outcome history.")
        outcome_by_id = {
            outcome["action_id"]: outcome
            for outcome in action_outcomes
        }
        verified_ids = []
        action_results = []
        for action_id in entry["action_ids"]:
            action_outcome = outcome_by_id.get(action_id)
            descriptor = (
                action_outcome.get("postcondition")
                if action_outcome else None
            )
            if (
                isinstance(descriptor, dict)
                and isinstance(descriptor.get("project"), str)
                and descriptor["project"].casefold() != entry["project"].casefold()
            ):
                verified, reason = False, "Action Project differs from the recorded pending target."
            elif (
                isinstance(descriptor, dict)
                and isinstance(descriptor.get("repository"), str)
                and descriptor["repository"].casefold() != entry["repository"].casefold()
            ):
                verified, reason = False, "Action repository differs from the recorded pending target."
            else:
                verified, reason = verify_pending_sync_postcondition(
                    entry["repository"], descriptor, cache,
                )
            outcome = action_outcome.get("outcome", "unknown") if action_outcome else "unknown"
            result = {
                "action_id": action_id,
                "outcome": outcome,
                "verified": verified,
                "reason": reason,
            }
            action_results.append(result)
            print(
                f"{entry['id']} {action_id}: {outcome}; "
                f"{'verified' if verified else 'pending'} - {reason}"
            )
            if verified:
                verified_ids.append(action_id)

        at = now()
        verification_sha256 = pending_sync_verification_fingerprint(
            entry["id"],
            entry["repository"],
            entry["project"],
            action_results,
            at,
        )
        s.log(
            "issues-pending-verify",
            id=entry["id"],
            repository=entry["repository"],
            project=entry["project"],
            verification_sha256=verification_sha256,
            verified_action_ids=sorted(verified_ids),
            action_results=action_results,
            at=at,
        )
        if not verified_ids:
            continue
        entry["action_ids"] = [
            action_id for action_id in entry["action_ids"]
            if action_id not in verified_ids
        ]
        entry["resolved_action_ids"] = sorted(
            set(entry["resolved_action_ids"]).union(verified_ids)
        )
        if not entry["action_ids"]:
            entry.update(status="resolved", resolved_at=at)
            print(f"Resolved pending sync entry {entry['id']}.")
        s.log(
            "issues-pending-resolve",
            id=entry["id"],
            verification_sha256=verification_sha256,
            covered_action_ids=sorted(verified_ids),
            remaining_action_ids=entry["action_ids"],
            at=at,
        )
        updated = True
    if updated:
        save_pending_sync_state(s, state)
    return 0


def cmd_issues_pending_record(args: argparse.Namespace) -> int:
    repository = args.repo
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", repository):
        raise SdlcError("GitHub repository must use OWNER/REPO format.")
    project = parse_github_project_ref(args.project) if args.project else ""
    checkpoint = args.checkpoint.strip()
    if not checkpoint:
        raise SdlcError("Provide a non-empty sync checkpoint.")
    action_ids = sorted(set(args.action_id))
    if not action_ids:
        raise SdlcError("Record at least one pending action ID.")
    digest_pattern = re.compile(r"[0-9a-f]{64}")
    if (
        any(not digest_pattern.fullmatch(action_id) for action_id in action_ids)
        or not digest_pattern.fullmatch(args.records_sha256)
        or not digest_pattern.fullmatch(args.preview_sha256)
    ):
        raise SdlcError("Pending preview, records, and action fingerprints must be lowercase SHA-256 values.")
    state = load_pending_sync_state(open_store(args))
    expected = pending_sync_fingerprint(
        repository, project, action_ids, args.records_sha256, checkpoint
    )
    if expected != args.preview_sha256:
        raise SdlcError("Preview fingerprint does not match repository, Project, action IDs, and records hash.")
    if any(entry["preview_sha256"] == expected for entry in state["entries"]):
        raise SdlcError("This sync preview is already recorded.")
    confirm_human(f"RECORD SYNC {args.decision.upper()} {expected}")
    s = open_store(args)
    entry = record_pending_sync(
        s,
        repository=repository,
        project=project,
        checkpoint=checkpoint,
        decision=args.decision,
        action_ids=action_ids,
        records_sha256=args.records_sha256,
        preview_sha256=expected,
    )
    print(f"Recorded pending sync {entry['id']} ({entry['decision']}) in .sdlc/{PENDING_SYNC_FILENAME}.")
    return 0


def cmd_issues_pending_list(args: argparse.Namespace) -> int:
    state = load_pending_sync_state(open_store(args))
    entries = state["entries"]
    if args.status:
        entries = [entry for entry in entries if entry["status"] == args.status]
    print(json.dumps(entries, indent=2))
    return 0


def capture_github_sync_plan(args, repository: str, project: str, state: dict, grant: dict) -> dict:
    global run_gh
    plan_args = argparse.Namespace(**vars(args))
    plan_args.repo = repository
    plan_args.project = project
    plan_args.dry_run = True
    plan_args.grant_id = None
    output = io.StringIO()
    read_fingerprints = []
    original_run_gh = run_gh

    def fingerprinted_run_gh(command: list[str], stdin: str | None = None) -> str:
        result = original_run_gh(command, stdin)
        input_record = {
            "command": command,
            "stdin_sha256": hashlib.sha256((stdin or "").encode("utf-8")).hexdigest(),
            "result_sha256": hashlib.sha256(result.encode("utf-8")).hexdigest(),
        }
        read_fingerprints.append(autonomy_digest(input_record))
        return result

    run_gh = fingerprinted_run_gh
    try:
        with contextlib.redirect_stdout(output):
            result = cmd_issues_sync(plan_args)
    finally:
        run_gh = original_run_gh
    if result != 0 or not hasattr(plan_args, "_sync_plan"):
        raise SdlcError("Could not produce a complete read-only GitHub sync plan.")

    store = open_store(plan_args)
    tracker_fingerprint = autonomy_digest({
        "project": store.project,
        "requirements": store.requirements,
        "tasks": store.tasks,
        "milestones": store.milestones,
    })
    plan = {
        "repository": repository,
        "project": project,
        "authorization": grant["scope"]["authorization"],
        "policy_version": grant["policy_version"],
        "grant": grant["id"],
        "state_sha256": autonomy_digest(state),
        "tracker_sha256": tracker_fingerprint,
        "github_reads": read_fingerprints,
        **plan_args._sync_plan,
    }
    return {
        "sha256": autonomy_digest(plan),
        "actions": plan_args._sync_plan["actions"],
        "output": output.getvalue(),
        "counts": plan_args._sync_plan["counts"],
    }


def cmd_issues_sync_with_grant(args) -> int:
    store = open_store(args)
    target_value = args.project if args.project is not None else store.project.get("github_project")
    if target_value is None:
        raise SdlcError("A GitHub Project target is required for a standing sync grant.")
    project = parse_github_project_ref(target_value)
    repository = resolve_sync_repository(args)
    authorization = github_authorization_fingerprint()
    state, grant = validate_github_sync_grant(
        store, args.grant_id, repository, project, authorization
    )
    state_sha256 = autonomy_digest(state)
    grant_sha256 = autonomy_digest(grant)
    first_plan = capture_github_sync_plan(args, repository, project, state, grant)
    print(first_plan["output"], end="")
    denials = evaluate_github_sync_grant(first_plan["actions"], grant, project)
    if denials:
        if not args.dry_run:
            store.log(
                "autonomy-grant-use", grant_id=grant["id"], outcome="review-required",
                plan_sha256=first_plan["sha256"], operation_count=len(first_plan["actions"]),
            )
        raise SdlcError(
            f"GitHub sync grant {grant['id']} cannot apply this plan; per-run review is required: "
            + "; ".join(denials)
        )
    if args.dry_run:
        print(f"Grant {grant['id']} is in scope; dry-run only, no writes applied.")
        return 0

    fresh_repository = resolve_sync_repository(args)
    fresh_target = args.project if args.project is not None else open_store(args).project.get("github_project")
    if fresh_repository != repository or fresh_target is None or parse_github_project_ref(fresh_target) != project:
        raise SdlcError("GitHub sync target changed after preview; no grant-based writes were applied.")
    fresh_authorization = github_authorization_fingerprint()
    fresh_state, fresh_grant = validate_github_sync_grant(
        open_store(args), args.grant_id, fresh_repository, project, fresh_authorization
    )
    if autonomy_digest(fresh_state) != state_sha256 or autonomy_digest(fresh_grant) != grant_sha256:
        raise SdlcError("GitHub sync grant changed after preview; no grant-based writes were applied.")
    second_plan = capture_github_sync_plan(args, repository, project, fresh_state, fresh_grant)
    if second_plan["sha256"] != first_plan["sha256"]:
        open_store(args).log(
            "autonomy-grant-use", grant_id=grant["id"], outcome="review-required",
            plan_sha256=first_plan["sha256"], operation_count=len(first_plan["actions"]),
        )
        raise SdlcError("GitHub sync plan changed after preview; per-run review is required.")

    def recheck_grant() -> None:
        current_repository = resolve_sync_repository(args)
        current_store = open_store(args)
        current_target = args.project if args.project is not None else current_store.project.get("github_project")
        if (
            current_repository != repository
            or current_target is None
            or parse_github_project_ref(current_target) != project
        ):
            raise SdlcError("GitHub sync target changed during application; stop and review the plan.")
        current_authorization = github_authorization_fingerprint()
        current_state, current_grant = validate_github_sync_grant(
            current_store, args.grant_id, repository, project, current_authorization
        )
        if autonomy_digest(current_state) != state_sha256 or autonomy_digest(current_grant) != grant_sha256:
            raise SdlcError("GitHub sync grant changed during application; stop and review the plan.")

    apply_args = argparse.Namespace(**vars(args))
    apply_args.repo = repository
    apply_args.project = project
    apply_args.dry_run = False
    apply_args.grant_id = None
    apply_args._expected_sync_actions = first_plan["actions"]
    apply_args._sync_action_index = 0
    apply_args._grant_recheck = recheck_grant
    try:
        result = cmd_issues_sync(apply_args)
        if apply_args._sync_action_index != len(first_plan["actions"]):
            raise SdlcError("GitHub sync plan changed during application; stop and review the result.")
    except SdlcError:
        open_store(args).log(
            "autonomy-grant-use", grant_id=grant["id"], outcome="failed",
            plan_sha256=first_plan["sha256"], operation_count=apply_args._sync_action_index,
        )
        raise
    open_store(args).log(
        "autonomy-grant-use", grant_id=grant["id"], outcome="applied",
        plan_sha256=first_plan["sha256"], operation_count=len(first_plan["actions"]),
        counts=apply_args._sync_plan["counts"],
    )
    return result


def _cmd_issues_sync(args) -> int:
    s = open_store(args)
    try:
        qa_defects_by_task = {} if args.skip_qa else qa_defects_by_bug_task(s)
    except SdlcError as exc:
        raise SdlcError(f"Cannot prepare QA projection: {exc} Use --skip-qa to leave QA details untouched.") from exc
    project_ref = (
        args.project if args.project is not None else s.project.get("github_project")
    )
    if project_ref is not None:
        project_ref = parse_github_project_ref(project_ref)
        require_github_project_scope(project_ref)
        print(f"GitHub Project target {project_ref}: authorization scope verified.")
    repo = ["--repo", args.repo] if args.repo else []

    def list_issues() -> list[dict]:
        return json.loads(run_gh([
            "issue", "list", *repo, "--label", ISSUE_LABEL, "--state", "all",
            "--limit", "1000", "--json", "id,number,parent,state,title,body,labels,milestone",
        ]) or "[]")

    listed = list_issues()
    by_number = {i["number"]: i for i in listed}
    by_marker = {}
    for i in listed:
        m = re.search(r"<!-- sdlc:(M\d+|REQ-\d+|T-\d+) -->", i.get("body") or "")
        if m:
            by_marker[m.group(1)] = i
    source_issue_by_task = {}
    imported_tasks = [task for task in s.tasks if task.get("source_issue")]
    if imported_tasks:
        target_repo = args.repo
        if target_repo is None:
            try:
                target_repo = json.loads(
                    run_gh(["repo", "view", "--json", "nameWithOwner"])
                ).get("nameWithOwner")
            except (AttributeError, TypeError, ValueError) as exc:
                raise SdlcError("Cannot determine the current GitHub repository for imported issues.") from exc
        if not isinstance(target_repo, str) or not re.fullmatch(
            r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+", target_repo
        ):
            raise SdlcError("GitHub repository must use OWNER/REPO format.")
        for task in imported_tasks:
            identity = task["source_issue"]
            match = GITHUB_ISSUE_IDENTITY.fullmatch(str(identity))
            if not match:
                raise SdlcError(f"{task['id']} has invalid source issue identity {identity!r}.")
            source_repo = f"{match['owner']}/{match['repo']}"
            if source_repo.casefold() != target_repo.casefold():
                continue
            number = int(match["number"])
            source_issue = by_number.get(number)
            if source_issue is None:
                try:
                    source_issue = json.loads(run_gh([
                        "issue", "view", str(number), "--repo", target_repo,
                        "--json", "number,parent,state,title,body,labels,milestone",
                    ]))
                except (TypeError, ValueError) as exc:
                    raise SdlcError(
                        f"GitHub returned invalid metadata for imported source issue {identity}."
                    ) from exc
                if (
                    not isinstance(source_issue, dict)
                    or type(source_issue.get("number")) is not int
                    or source_issue["number"] != number
                ):
                    raise SdlcError(
                        f"GitHub returned mismatched metadata for imported source issue {identity}."
                    )
                source_issue.setdefault("labels", [])
                source_issue.setdefault("milestone", None)
                by_number[number] = source_issue
            source_issue_by_task[task["id"]] = source_issue

    dry = args.dry_run
    counts = {
        "created": 0, "updated": 0, "closed": 0, "reopened": 0,
        "unchanged": 0, "linked": 0, "unlinked": 0, "milestones_created": 0,
        "milestones_updated": 0, "labels_created": 0, "labels_added": 0,
        "labels_removed": 0, "project_fields_created": 0,
        "project_options_added": 0, "project_items_added": 0,
        "project_fields_set": 0, "project_fields_cleared": 0,
    }
    actions = []
    args._sync_actions = actions
    action_outcomes = []
    args._sync_action_outcomes = action_outcomes

    def act(message: str, *, postcondition: dict | None = None) -> int:
        actions.append(message)
        args._sync_actions = actions
        action_outcomes.append(sync_action_outcome(message, postcondition))
        action_index = len(action_outcomes) - 1
        expected = getattr(args, "_expected_sync_actions", None)
        if expected is not None:
            index = args._sync_action_index
            if (
                index >= len(expected)
                or normalize_sync_action(message) != normalize_sync_action(expected[index])
            ):
                action_outcomes[action_index]["outcome"] = "failed"
                raise SdlcError(
                    "GitHub sync plan changed during application; stop and review before continuing."
                )
            try:
                args._grant_recheck()
            except SdlcError:
                action_outcomes[action_index]["outcome"] = "failed"
                raise
            args._sync_action_index = index + 1
        print(("[dry-run] " if dry else "") + message)
        return action_index

    def mark_applied(action_indexes: list[int]) -> None:
        mark_sync_actions_applied(action_outcomes, action_indexes)

    parents = issue_parent_map(s)
    github_milestones = []
    if s.milestones:
        endpoint = (
            f"repos/{args.repo}/milestones"
            if args.repo
            else "repos/{owner}/{repo}/milestones"
        )
        github_milestones = json.loads(run_gh([
            "api", f"{endpoint}?state=all&per_page=100", "--paginate",
        ]) or "[]")
        milestones_by_marker = {}
        for github_milestone in github_milestones:
            marker = re.search(
                r"<!-- sdlc:(M\d+) -->", github_milestone.get("description") or ""
            )
            if marker:
                milestones_by_marker[marker.group(1)] = github_milestone

        for milestone in s.milestones:
            milestone_id = milestone["id"]
            desired_title = milestone["title"]
            desired_description = _milestone_description(milestone_id)
            desired_due = (
                f"{milestone['due_date']}T00:00:00Z"
                if milestone.get("due_date") else None
            )
            existing = milestones_by_marker.get(milestone_id)
            if not existing:
                due_text = f", due {milestone['due_date']}" if desired_due else ""
                action_index = act(
                    f"create GitHub milestone {milestone_id}: {desired_title}{due_text}",
                    postcondition={
                        "kind": "milestone",
                        "repository": args._sync_repository,
                        "marker": milestone_id,
                        "title_sha256": hashlib.sha256(
                            desired_title.encode("utf-8")
                        ).hexdigest(),
                        "description_sha256": hashlib.sha256(
                            desired_description.encode("utf-8")
                        ).hexdigest(),
                        "due_on": desired_due,
                    },
                )
                counts["milestones_created"] += 1
                if not dry:
                    command = [
                        "api", endpoint, "--method", "POST",
                        "-f", f"title={desired_title}",
                        "-f", f"description={desired_description}",
                    ]
                    if desired_due:
                        command.extend(["-f", f"due_on={desired_due}"])
                    run_gh(command)
                    mark_applied([action_index])
                continue

            changes = (
                existing.get("title") != desired_title
                or (existing.get("description") or "") != desired_description
                or existing.get("due_on") != desired_due
            )
            if changes:
                action_index = act(
                    f"update GitHub milestone {milestone_id}: {desired_title}",
                    postcondition={
                        "kind": "milestone",
                        "repository": args._sync_repository,
                        "marker": milestone_id,
                        "title_sha256": hashlib.sha256(
                            desired_title.encode("utf-8")
                        ).hexdigest(),
                        "description_sha256": hashlib.sha256(
                            desired_description.encode("utf-8")
                        ).hexdigest(),
                        "due_on": desired_due,
                    },
                )
                counts["milestones_updated"] += 1
                if not dry:
                    command = [
                        "api", f"{endpoint}/{existing['number']}", "--method", "PATCH",
                        "-f", f"title={desired_title}",
                        "-f", f"description={desired_description}",
                        "-F", f"due_on={desired_due if desired_due else 'null'}",
                    ]
                    run_gh(command)
                    mark_applied([action_index])

    milestone_by_id = {milestone["id"]: milestone for milestone in s.milestones}

    def milestone_title(milestone_id: str | None) -> str | None:
        milestone = milestone_by_id.get(milestone_id) if milestone_id else None
        return milestone["title"] if milestone else None

    records = []
    records.extend(
        {
            "id": milestone["id"],
            "title": issue_title(milestone["id"], milestone["title"]),
            "body": milestone_issue_body(s, milestone),
            "task": None,
            "tracker_record": milestone,
            "closed": issue_rollup_status(
                milestone_rollup_tasks(s, milestone["id"])
            ) == "Done",
            "labels": [ISSUE_LABEL, issue_type_label("epic")],
            "milestone": None,
        }
        for milestone in s.milestones
    )
    records.extend(
        {
            "id": requirement["id"],
            "title": issue_title(requirement["id"], requirement["title"]),
            "body": requirement_issue_body(s, requirement),
            "task": None,
            "tracker_record": requirement,
            "closed": issue_rollup_status(
                requirement_rollup_tasks(s, requirement["id"])
            ) == "Done",
            "labels": [
                ISSUE_LABEL,
                issue_type_label("feature"),
                issue_priority_label(s, [requirement["id"]]),
            ],
            "milestone": milestone_title(parents.get(requirement["id"])),
        }
        for requirement in s.requirements
        if requirement["status"] != "removed"
    )
    records.extend(
        {
            "id": task["id"],
            "title": issue_title(task["id"], task["title"]),
            "body": issue_body(s, task),
            "task": task,
            "tracker_record": task,
            "closed": task["status"] in ISSUE_CLOSED_STATUSES,
            "labels": [
                ISSUE_LABEL,
                issue_type_label(task["type"], task=True),
                issue_priority_label(s, task["requirements"]),
            ],
            "milestone": milestone_title(task.get("milestone")),
        }
        for task in s.tasks
    )
    for record in records:
        record["labels"] = [label for label in record["labels"] if label]
        task = record["task"]
        if task:
            priority_label = issue_priority_label(s, task["requirements"])
            record["project_values"] = {
                "Status": project_task_status(task["status"]),
                "Type": issue_type_label(task["type"], task=True).split(":", 1)[1],
                "Priority": priority_label.split(":", 1)[1] if priority_label else None,
                "Milestone": task.get("milestone"),
                "Estimate": task.get("estimate") or None,
                "Requirement": ", ".join(task["requirements"]) or None,
            }
            if defect := qa_defects_by_task.get(task["id"]):
                record["qa_defect"] = defect
                record["project_values"].update(project_defect_values(defect))
        elif record["id"] in milestone_by_id:
            record["project_values"] = {
                "Status": issue_rollup_status(
                    milestone_rollup_tasks(s, record["id"])
                ),
                "Type": "epic",
                "Priority": None,
                "Milestone": record["id"],
                "Estimate": None,
                "Requirement": None,
            }
        else:
            requirement = next(
                item for item in s.requirements if item["id"] == record["id"]
            )
            record["project_values"] = {
                "Status": issue_rollup_status(
                    requirement_rollup_tasks(s, record["id"])
                ),
                "Type": "feature",
                "Priority": requirement["priority"],
                "Milestone": parents.get(record["id"]),
                "Estimate": None,
                "Requirement": record["id"],
            }

    required_labels = sorted({label for record in records for label in record["labels"]})
    existing_labels = {
        item["name"] for item in json.loads(run_gh([
            "label", "list", *repo, "--limit", "1000", "--json", "name",
        ]) or "[]")
    }
    label_descriptions = {
        ISSUE_LABEL: ("5319E7", "Tracked by the Agentic SDLC framework"),
    }
    label_descriptions.update(
        (f"type:{issue_type}", ("C5DEF5", f"SDLC issue type: {issue_type}"))
        for issue_type in ISSUE_TYPES
    )
    label_descriptions.update(
        (f"priority:{priority}", ("0E8A16", f"SDLC requirement priority: {priority}"))
        for priority in REQ_PRIORITIES
    )
    for label in required_labels:
        if label in existing_labels:
            continue
        color, description = label_descriptions[label]
        action_index = act(
            f"create label {label}",
            postcondition={
                "kind": "label",
                "repository": args._sync_repository,
                "name_sha256": hashlib.sha256(label.encode("utf-8")).hexdigest(),
            },
        )
        counts["labels_created"] += 1
        if not dry:
            run_gh([
                "label", "create", label, *repo, "--color", color,
                "--description", description,
            ])
            mark_applied([action_index])

    for record in records:
        tracker_record = record["tracker_record"]
        issue = (
            by_number.get(tracker_record.get("issue"))
            or by_marker.get(record["id"])
            or source_issue_by_task.get(record["id"])
        )
        if issue and tracker_record.get("issue") != issue["number"] and not dry:
            tracker_record["issue"] = issue["number"]
        record["issue"] = issue
        record["body"] = project_defect_issue_body(record, issue, act)
        qa_action_index = record.pop("qa_issue_body_action_index", None)
        title, body = record["title"], record["body"]

        if not issue:
            labels_text = ", ".join(record["labels"])
            milestone_text = (
                f", milestone {record['milestone']}" if record["milestone"] else ""
            )
            action_index = act(
                f"create issue for {record['id']}: {title} "
                f"(labels: {labels_text}{milestone_text})",
                postcondition={
                    "kind": "issue-create",
                    "entity_id": record["id"],
                    "title_sha256": hashlib.sha256(title.encode("utf-8")).hexdigest(),
                    "body_sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
                    "labels": sorted(record["labels"]),
                    "milestone_title_sha256": (
                        hashlib.sha256(record["milestone"].encode("utf-8")).hexdigest()
                        if record["milestone"] else None
                    ),
                },
            )
            counts["created"] += 1
            if dry:
                if record["closed"]:
                    act(f"close new issue for {record['id']} (complete or cancelled)")
                    counts["closed"] += 1
                continue
            label_args = [arg for label in record["labels"] for arg in ("--label", label)]
            milestone_args = (
                ["--milestone", record["milestone"]] if record["milestone"] else []
            )
            url = run_gh(
                [
                    "issue", "create", *repo, "--title", title, "--body-file", "-",
                    *label_args, *milestone_args,
                ],
                stdin=body,
            )
            number = int(url.strip().rstrip("/").rsplit("/", 1)[-1])
            applied_indexes = [action_index]
            if isinstance(qa_action_index, int):
                applied_indexes.append(qa_action_index)
            mark_applied(applied_indexes)
            tracker_record["issue"] = number
            issue = {
                "number": number, "state": "OPEN", "title": title, "body": body,
                "labels": [{"name": label} for label in record["labels"]],
                "milestone": {"title": record["milestone"]} if record["milestone"] else None,
            }
            record["issue"] = issue

        number = str(issue["number"])
        changed_fields = []
        if issue["title"] != title:
            changed_fields.append("issue:title")
        if _norm(issue.get("body")) != _norm(body):
            changed_fields.append("issue:body")
        content_changed = bool(changed_fields)
        edit_action_indexes = []
        if content_changed:
            postcondition_fields = {}
            if "issue:title" in changed_fields:
                postcondition_fields["title_sha256"] = hashlib.sha256(
                    title.encode("utf-8")
                ).hexdigest()
            if "issue:body" in changed_fields:
                postcondition_fields["body_sha256"] = hashlib.sha256(
                    body.encode("utf-8")
                ).hexdigest()
            edit_action_indexes.append(act(
                f"update #{number} ({record['id']}): {', '.join(changed_fields)}",
                postcondition={
                    "kind": "issue-fields",
                    "number": int(number),
                    "fields": postcondition_fields,
                },
            ))
            counts["updated"] += 1

        current_labels = _label_names(issue)
        desired_labels = set(record["labels"])
        labels_to_add = sorted(desired_labels - current_labels)
        labels_to_remove = sorted(
            label for label in current_labels
            if _managed_issue_label(label) and label not in desired_labels
        )
        for label in labels_to_add:
            edit_action_indexes.append(act(
                f"add label {label} to #{number} ({record['id']})",
                postcondition={
                    "kind": "issue-label",
                    "number": int(number),
                    "name_sha256": hashlib.sha256(label.encode("utf-8")).hexdigest(),
                    "present": True,
                },
            ))
            counts["labels_added"] += 1
        for label in labels_to_remove:
            edit_action_indexes.append(act(
                f"remove label {label} from #{number} ({record['id']})",
                postcondition={
                    "kind": "issue-label",
                    "number": int(number),
                    "name_sha256": hashlib.sha256(label.encode("utf-8")).hexdigest(),
                    "present": False,
                },
            ))
            counts["labels_removed"] += 1

        current_milestone = issue.get("milestone")
        current_milestone_title = (
            current_milestone.get("title")
            if isinstance(current_milestone, dict) else None
        )
        milestone_changed = current_milestone_title != record["milestone"]
        if milestone_changed:
            if record["milestone"]:
                edit_action_indexes.append(act(
                    f"assign {record['id']} to GitHub milestone {record['milestone']}",
                    postcondition={
                        "kind": "issue-milestone",
                        "number": int(number),
                        "title_sha256": hashlib.sha256(
                            record["milestone"].encode("utf-8")
                        ).hexdigest(),
                    },
                ))
            else:
                edit_action_indexes.append(act(
                    f"remove milestone from #{number} ({record['id']})",
                    postcondition={
                        "kind": "issue-milestone",
                        "number": int(number),
                        "title_sha256": None,
                    },
                ))

        edit_args = ["issue", "edit", number, *repo]
        if content_changed:
            edit_args.extend(["--title", title, "--body-file", "-"])
        for label in labels_to_add:
            edit_args.extend(["--add-label", label])
        for label in labels_to_remove:
            edit_args.extend(["--remove-label", label])
        if milestone_changed:
            if record["milestone"]:
                edit_args.extend(["--milestone", record["milestone"]])
            else:
                edit_args.append("--remove-milestone")
        if (content_changed or labels_to_add or labels_to_remove or milestone_changed) and not dry:
            run_gh(edit_args, stdin=body if content_changed else None)
            if isinstance(qa_action_index, int):
                edit_action_indexes.append(qa_action_index)
            mark_applied(edit_action_indexes)

        changed = content_changed or bool(labels_to_add or labels_to_remove) or milestone_changed
        is_closed = issue["state"].upper() == "CLOSED"
        if record["closed"] and not is_closed:
            action_index = act(
                f"close #{number} ({record['id']} is complete or cancelled)",
                postcondition={
                    "kind": "issue-state",
                    "number": int(number),
                    "state": "CLOSED",
                },
            )
            counts["closed"] += 1
            changed = True
            if not dry:
                run_gh(["issue", "close", number, *repo,
                        "--comment", f"Closed by `sdlc issues sync`: {record['id']} is closed in the tracker."])
                mark_applied([action_index])
        elif not record["closed"] and is_closed:
            action_index = act(
                f"reopen #{number}: {record['id']} is active in the tracker",
                postcondition={
                    "kind": "issue-state",
                    "number": int(number),
                    "state": "OPEN",
                },
            )
            counts["reopened"] += 1
            changed = True
            if not dry:
                run_gh(["issue", "reopen", number, *repo])
                mark_applied([action_index])
        if not changed:
            counts["unchanged"] += 1

    if not dry and counts["created"]:
        refreshed = list_issues()
        by_marker = {}
        for issue in refreshed:
            marker = re.search(r"<!-- sdlc:(M\d+|REQ-\d+|T-\d+) -->", issue.get("body") or "")
            if marker:
                by_marker[marker.group(1)] = issue
        for record in records:
            record["issue"] = by_marker.get(record["id"], record["issue"])

    record_by_id = {record["id"]: record for record in records}
    for record in records:
        child = record.get("issue")
        desired_parent_id = parents.get(record["id"])
        parent_record = record_by_id.get(desired_parent_id) if desired_parent_id else None
        parent = parent_record.get("issue") if parent_record else None
        actual_parent = child.get("parent") if child else None
        actual_parent_id = actual_parent.get("id") if isinstance(actual_parent, dict) else None

        if desired_parent_id:
            if dry:
                if child and parent and actual_parent_id == parent.get("id"):
                    continue
                child_ref = f"#{child['number']}" if child else record["id"]
                parent_ref = f"#{parent['number']}" if parent else desired_parent_id
                action = "move" if actual_parent_id else "link"
                act(
                    f"{action} {child_ref} under {parent_ref}",
                    postcondition={
                        "kind": "issue-parent",
                        "number": child["number"] if child else None,
                        "parent_id": parent.get("id") if parent else None,
                    },
                )
                counts["linked"] += 1
                continue
            if not child or not parent:
                raise SdlcError(
                    f"Cannot link {record['id']} under {desired_parent_id}: "
                    "the GitHub issue could not be resolved."
                )
            parent_id = parent.get("id")
            child_id = child.get("id")
            if not parent_id or not child_id:
                raise SdlcError(f"GitHub did not return issue IDs for {record['id']} or {desired_parent_id}.")
            if actual_parent_id == parent_id:
                continue
            action = "move" if actual_parent_id else "link"
            action_index = act(
                f"{action} #{child['number']} ({record['id']}) under #{parent['number']} ({desired_parent_id})",
                postcondition={
                    "kind": "issue-parent",
                    "number": child["number"],
                    "parent_id": parent_id,
                },
            )
            query = """
                mutation($parentId: ID!, $subIssueId: ID!, $replaceParent: Boolean!) {
                  addSubIssue(input: {
                    issueId: $parentId,
                    subIssueId: $subIssueId,
                    replaceParent: $replaceParent
                  }) {
                    issue { id }
                    subIssue { id }
                  }
                }
            """
            run_gh([
                "api", "graphql", "-f", f"query={query}",
                "-F", f"parentId={parent_id}", "-F", f"subIssueId={child_id}",
                "-F", f"replaceParent={'true' if actual_parent_id else 'false'}",
            ])
            mark_applied([action_index])
            counts["linked"] += 1
        elif actual_parent_id:
            if dry:
                act(
                    f"remove parent from #{child['number']} ({record['id']})",
                    postcondition={
                        "kind": "issue-parent",
                        "number": child["number"],
                        "parent_id": None,
                    },
                )
                counts["unlinked"] += 1
                continue
            parent_id = actual_parent.get("id")
            child_id = child.get("id")
            if not parent_id or not child_id:
                raise SdlcError(f"GitHub did not return parent/child IDs for {record['id']}.")
            action_index = act(
                f"remove parent from #{child['number']} ({record['id']})",
                postcondition={
                    "kind": "issue-parent",
                    "number": child["number"],
                    "parent_id": None,
                },
            )
            query = """
                mutation($parentId: ID!, $subIssueId: ID!) {
                  removeSubIssue(input: {issueId: $parentId, subIssueId: $subIssueId}) {
                    issue { id }
                    subIssue { id }
                  }
                }
            """
            run_gh([
                "api", "graphql", "-f", f"query={query}",
                "-F", f"parentId={parent_id}", "-F", f"subIssueId={child_id}",
            ])
            mark_applied([action_index])
            counts["unlinked"] += 1

    if project_ref is not None:
        sync_github_project(project_ref, records, dry, counts, act, mark_applied)

    record_snapshot = []
    for record in records:
        issue = record.get("issue")
        record_snapshot.append({
            "id": record["id"],
            "title": record["title"],
            "body_sha256": hashlib.sha256(record["body"].encode("utf-8")).hexdigest(),
            "labels": record["labels"],
            "milestone": record["milestone"],
            "closed": record["closed"],
            "project_values": record["project_values"],
            "issue": None if issue is None else {
                "id": issue.get("id"),
                "number": issue.get("number"),
                "state": issue.get("state"),
                "title": issue.get("title"),
                "body_sha256": hashlib.sha256((issue.get("body") or "").encode("utf-8")).hexdigest(),
                "labels": sorted(_label_names(issue)),
                "milestone": (issue.get("milestone") or {}).get("title"),
                "parent_id": (issue.get("parent") or {}).get("id"),
            },
        })
    args._sync_plan = {
        "actions": actions,
        "records_sha256": autonomy_digest({"records": record_snapshot}),
        "counts": dict(counts),
    }

    if not dry:
        s.save_all()
        action_ids = sync_action_ids(actions)
        repository = getattr(args, "_sync_repository", args.repo or "")
        project = getattr(args, "_sync_project", project_ref or "")
        sync_sha256 = pending_sync_fingerprint(
            repository, project, action_ids, args._sync_plan["records_sha256"],
            getattr(args, "checkpoint", "manual"),
        )
        s.log(
            "issues-sync",
            repo=repository,
            project=project,
            checkpoint=getattr(args, "checkpoint", "manual"),
            action_ids=action_ids,
            records_sha256=args._sync_plan["records_sha256"],
            sync_sha256=sync_sha256,
            **counts,
        )
    print(("Dry run: " if dry else "Synced: ") + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


def cmd_issues_sync(args) -> int:
    if args.grant_id:
        return cmd_issues_sync_with_grant(args)
    s = open_store(args)
    target_value = args.project if args.project is not None else s.project.get("github_project")
    project = parse_github_project_ref(target_value) if target_value is not None else ""
    if project:
        require_github_project_scope(project)
    repository = args.repo or resolve_sync_repository(args)
    args._sync_repository = repository
    args._sync_project = project
    args._sync_actions = []
    try:
        result = _cmd_issues_sync(args)
    except SdlcError:
        if not args.dry_run and args._sync_actions:
            action_ids = sync_action_ids(args._sync_actions)
            entry = record_pending_sync(
                s,
                repository=repository,
                project=project,
                checkpoint=getattr(args, "checkpoint", None) or "manual",
                decision="failed",
                action_ids=action_ids,
                records_sha256=None,
                action_outcomes=getattr(args, "_sync_action_outcomes", []),
            )
            if entry is not None:
                print(
                    f"Failed sync actions recorded as pending in "
                    f".sdlc/{PENDING_SYNC_FILENAME} ({entry['id']}).",
                    file=sys.stderr,
                )
        raise

    sync_plan = args._sync_plan
    action_ids = sync_action_ids(sync_plan["actions"])
    preview_sha256 = pending_sync_fingerprint(
        repository, project, action_ids, sync_plan["records_sha256"],
        getattr(args, "checkpoint", "manual"),
    )
    if args.dry_run:
        print(f"Sync preview fingerprint: {preview_sha256}")
        print(f"Sync records fingerprint: {sync_plan['records_sha256']}")
        for action in sorted(set(sync_plan["actions"])):
            action_id = autonomy_digest({"action": normalize_sync_action(action)})
            print(f"Pending action ID: {action_id} | {normalize_sync_action(action)}")
        return result

    return result


def run_sync_checkpoint_preview(s: Store, checkpoint: str) -> None:
    records = [*s.milestones, *s.requirements, *s.tasks]
    has_issue_mappings = any(
        type(record.get("issue")) is int and record["issue"] > 0
        for record in records
    )
    if not s.project.get("github_project") and not has_issue_mappings:
        return

    args = build_parser().parse_args([
        "--root", str(s.root), "issues", "sync", "--dry-run",
        "--checkpoint", checkpoint,
    ])
    if not args.dry_run or args.checkpoint != checkpoint or args.grant_id is not None:
        raise SdlcError(f"Could not prepare a read-only {checkpoint} sync checkpoint preview.")
    if cmd_issues_sync(args) != 0:
        raise SdlcError(f"The {checkpoint} sync checkpoint preview did not complete successfully.")


# ----------------------------------------------------------------- deployment

def cmd_deploy_request(args) -> int:
    s = open_store(args)
    if not s.approved("G4"):
        raise SdlcError("G4 (release readiness) must be approved before requesting a deployment.")
    baseline_id = latest_baseline_id(s)
    pending_requirements = sorted(
        requirement["id"] for requirement in s.requirements
        if requirement["status"] == "change-pending"
    )
    pending_changes = sorted(
        change["id"] for change in s.change_requests if change["status"] == "approved"
    )
    plan = s.rel(args.plan)
    qa_request_checks(s, args, "deployment")
    deps = s.project["deployments"]
    dep = {
        "id": next_id(deps, "D"),
        "env": args.env,
        "version": args.version,
        "plan": plan,
        "baseline_id": baseline_id,
        "status": "requested",
        "requested_at": now(),
    }
    deps.append(dep)
    s.save_all()
    s.log("deploy-request", **dep)
    print(f"{dep['id']} requested: {args.version} -> {args.env}. A human must run:")
    print(f"  Requirement baseline: {baseline_id or 'not recorded (legacy project)'}")
    if pending_requirements or pending_changes:
        print("[warning] Requirement changes are pending G1 re-baselining: "
              f"requirements={', '.join(pending_requirements) or '-'}; "
              f"change requests={', '.join(pending_changes) or '-'}")
    print(f"  python sdlc/tools/sdlc.py deploy approve {dep['id']} --by <name>")
    return 0


def cmd_deploy_approve(args) -> int:
    s = open_store(args)
    dep = s.find(s.project["deployments"], args.id, "deployment")
    by = args.by.strip()
    if not by:
        raise SdlcError(f"{dep['id']} requires a non-blank approver name (--by).")
    if dep["status"] != "requested":
        raise SdlcError(f"{dep['id']} is '{dep['status']}', not requested.")
    print(f"{dep['id']}: version {dep['version']} to {dep['env']} using {dep['plan']}")
    confirm_human(f"DEPLOY {dep['id']} TO {dep['env']}")
    at = now()
    dep.update(status="approved", approved_by=by, approved_at=at)
    s.save_all()
    s.log("deploy-approve", id=dep["id"], by=by, at=at)
    print(f"{dep['id']} approved by {by}.")
    return 0


def deployment_event(events: list[dict], deploy_id: str, kind: str) -> tuple[int, dict]:
    matches = [
        (i, event) for i, event in enumerate(events)
        if event.get("event") == kind and event.get("id") == deploy_id
    ]
    if len(matches) != 1:
        raise SdlcError(
            f"{deploy_id} needs exactly one {kind} event in history.jsonl; found {len(matches)}."
        )
    return matches[0]


def check_supersession_evidence(
    source: dict, replacement: dict, events: list[dict], *, before: int | None = None,
) -> None:
    source_id, replacement_id = source["id"], replacement["id"]
    if source_id == replacement_id:
        raise SdlcError(f"{source_id} cannot supersede itself.")
    if any(source[key] != replacement[key] for key in ("version", "env")):
        raise SdlcError(f"{replacement_id} must match {source_id}'s version and environment.")
    if replacement["status"] != "succeeded":
        raise SdlcError(f"{replacement_id} has not succeeded.")
    if "finished_at" in source or any(
        event.get("event") == "deploy-record" and event.get("id") == source_id
        for event in events
    ):
        raise SdlcError(f"{source_id} already has a recorded deployment outcome.")

    requests = []
    approvals = []
    for deploy in (source, replacement):
        deploy_id = deploy["id"]
        request_index, request = deployment_event(events, deploy_id, "deploy-request")
        if any(request.get(key) != deploy.get(key)
               for key in ("version", "env", "plan", "baseline_id", "requested_at")):
            raise SdlcError(f"{deploy_id} does not match its deploy-request audit event.")
        approval_index, approval = deployment_event(events, deploy_id, "deploy-approve")
        approved_by = deploy.get("approved_by")
        if (not isinstance(approved_by, str) or not approved_by.strip()
                or approval.get("by") != approved_by or request_index >= approval_index):
            raise SdlcError(f"{deploy_id} does not have a matching deploy approval after its request.")
        requests.append(request_index)
        approvals.append(approval_index)
    if requests[0] >= requests[1]:
        raise SdlcError(f"{replacement_id} must have been requested later than {source_id} in history.jsonl.")

    result_index, result = deployment_event(events, replacement_id, "deploy-record")
    cutoff = len(events) if before is None else before
    if (result.get("result") != "succeeded" or result.get("evidence") != replacement.get("evidence")
            or not approvals[1] < result_index < cutoff or approvals[0] >= cutoff):
        raise SdlcError(f"{replacement_id} has no matching successful result before supersession.")


def supersession_candidates(s: Store, source_id: str, replacement_id: str) -> tuple[dict, dict]:
    deployments = s.project["deployments"]
    source = s.find(deployments, source_id, "deployment")
    replacement = s.find(deployments, replacement_id, "replacement deployment")
    for candidate in (source, replacement):
        if sum(d["id"].upper() == candidate["id"].upper() for d in deployments) != 1:
            raise SdlcError(f"{candidate['id']} has ambiguous deployment records.")
    if source["status"] != "approved" or "supersession" in source:
        raise SdlcError(f"{source['id']} is '{source['status']}'; only unused approvals can be superseded.")
    try:
        events = s.history()
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read deployment evidence in history.jsonl: {exc}") from exc
    if any(not isinstance(event, dict) for event in events):
        raise SdlcError("Cannot verify deployment evidence: history.jsonl contains a non-object event.")
    if any(event.get("event") == "deploy-supersede" and event.get("id") == source["id"]
           for event in events):
        raise SdlcError(f"{source['id']} already has a deploy-supersede audit event; run validate.")
    check_supersession_evidence(source, replacement, events)
    return source, replacement


def cmd_deploy_supersede(args) -> int:
    by, reason = args.by.strip(), args.reason.strip()
    if not by or not reason:
        raise SdlcError("Supersession requires a non-blank decision maker (--by) and reason (--reason).")
    s = open_store(args)
    source, replacement = supersession_candidates(s, args.id, args.replacement)
    source_id, replacement_id = source["id"], replacement["id"]
    print(f"Supersede {source_id} with {replacement_id} ({source['version']} -> {source['env']}).")
    print(f"Decision by {by}: {reason}")
    confirm_human(f"SUPERSEDE {source_id} WITH {replacement_id}")

    s = Store(s.root).load_all()
    current, current_replacement = supersession_candidates(s, source_id, replacement_id)
    if current != source or current_replacement != replacement:
        raise SdlcError("Deployment records changed while awaiting confirmation; review and retry.")
    decision = {"replacement_id": replacement_id, "by": by, "reason": reason, "at": now()}
    current.update(status="superseded", supersession=decision)
    try:
        s._save("project.json", s.project)
    except OSError as exc:
        raise SdlcError(f"Could not save supersession of {source_id}: {exc}") from exc
    try:
        s.log("deploy-supersede", id=source_id, **decision)
    except OSError as exc:
        raise SdlcError(
            f"{source_id} was marked superseded but the audit event could not be written: {exc}"
        ) from exc
    print(f"{source_id} superseded by {replacement_id}. No deployment was executed.")
    return 0


def deployment_status_label(deployment: dict) -> str:
    status = deployment["status"]
    if status != "superseded":
        return status
    decision = deployment.get("supersession")
    replacement_id = decision.get("replacement_id") if isinstance(decision, dict) else None
    if not isinstance(replacement_id, str) or not re.fullmatch(r"D-\d+", replacement_id):
        return "superseded (invalid replacement link; run validate)"
    return f"superseded (replaced by {replacement_id})"


def cmd_deploy_check(args) -> int:
    s = open_store(args)
    dep = s.find(s.project["deployments"], args.id, "deployment")
    print(f"{dep['id']}: {deployment_status_label(dep)} ({dep['version']} -> {dep['env']})")
    return 0 if dep["status"] == "approved" else 1


def cmd_deploy_record(args) -> int:
    s = open_store(args)
    dep = s.find(s.project["deployments"], args.id, "deployment")
    if dep["status"] != "approved":
        raise SdlcError(f"{dep['id']} is '{dep['status']}'; only approved deployments can be recorded.")
    dep.update(status=args.result, evidence=args.evidence, finished_at=now())
    s.save_all()
    s.log("deploy-record", id=dep["id"], result=args.result, evidence=args.evidence)
    print(f"{dep['id']} recorded as {args.result}.")
    return 0


def cmd_deploy_list(args) -> int:
    s = open_store(args)
    for d in s.project["deployments"]:
        baseline = d.get("baseline_id") or "unlinked"
        print(f"{d['id']:<6} {deployment_status_label(d):<12} {d['env']:<12} {d['version']:<10} "
              f"{baseline:<10} {d['plan']}")
    return 0


# ---------------------------------------------------------- trace / validate

def trace_markdown(
    s: Store, *, include_qa: bool = True, include_generated: bool = True,
    escape_cells: bool = False,
) -> str:
    cell = markdown_table_cell if escape_cells else str
    lines = [
        f"# Traceability matrix - {cell(s.project['name'])}",
        "",
    ]
    if include_generated:
        lines.extend([f"Generated {now()} by `sdlc trace`.", ""])
    lines.extend([
        "| Requirement | Priority | Status | Implementation tasks | Test tasks | Covered |",
        "|---|---|---|---|---|---|",
    ])
    for r in s.requirements:
        if r["status"] == "removed":
            continue
        linked = [t for t in s.tasks if r["id"] in t["requirements"]]
        impl = [f"{t['id']} ({t['status']})" for t in linked if t["type"] != "test"]
        tests = [f"{t['id']} ({t['status']})" for t in linked if t["type"] == "test"]
        covered = "yes" if linked and all(t["status"] in ("done", "cancelled") for t in linked) else "no"
        lines.append(
            f"| {cell(r['id'])} {cell(r['title'])} | {cell(r['priority'])} | "
            f"{cell(r['status'])} | {cell(', '.join(impl) or '-')} | "
            f"{cell(', '.join(tests) or '-')} | {cell(covered)} |"
        )
    lines.extend([
        "",
        "## Deployment baseline traceability",
        "",
        "| Deployment | Status | Environment | Version | Requirement baseline |",
        "|---|---|---|---|---|",
    ])
    for deployment in s.project["deployments"]:
        baseline = deployment.get("baseline_id") or "not recorded (legacy)"
        lines.append(
            f"| {cell(deployment['id'])} | {cell(deployment_status_label(deployment))} | "
            f"{cell(deployment['env'])} | {cell(deployment['version'])} | {cell(baseline)} |"
        )
    if include_qa:
        try:
            qa_state = read_qa_state(s)
            if qa_state["enabled"]:
                lines.extend(["", qa_coverage_markdown(qa_scoped_requirements(s), qa_state)])
        except SdlcError as exc:
            lines.extend(["", f"QA design coverage unavailable: {markdown_table_cell(str(exc))}"])
    return "\n".join(lines) + "\n"


def cmd_trace(args) -> int:
    s = open_store(args)
    text = trace_markdown(s, include_qa=not args.skip_qa)
    if args.out:
        out = s.project_path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {out.relative_to(s.root).as_posix()}")
    else:
        print(text)
    return 0


def proposal_warnings(s: Store) -> list[str]:
    path = s.project_path("docs/business/proposal.md")
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError) as exc:
        return [f"Proposal could not be read: {exc}"]
    references = {ref.upper() for ref in re.findall(r"\bREQ-\d+\b", text, re.IGNORECASE)}
    requirements = {r["id"]: r for r in s.requirements}
    active_must = {rid for rid, r in requirements.items()
                   if r["priority"] == "must" and r["status"] != "removed"}
    warnings = []
    for rid in sorted(references):
        if rid not in requirements:
            warnings.append(f"Proposal references unknown requirement {rid}.")
        elif requirements[rid]["status"] == "removed":
            warnings.append(f"Proposal references removed requirement {rid}.")
    for rid in sorted(active_must - references):
        warnings.append(f"Proposal omits active must-have requirement {rid}.")
    return warnings


def has_verification_tier_section(text: str) -> bool:
    fence_char = None
    fence_length = 0
    heading = re.compile(r"^#{1,6}[ \t]+Verification[ \t]+tier[ \t]*#*[ \t]*$", re.IGNORECASE)
    for line in text.splitlines():
        fence = re.match(r"^[ \t]*(`{3,}|~{3,})", line)
        if fence:
            marker = fence.group(1)
            if fence_char is None:
                fence_char, fence_length = marker[0], len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_length:
                fence_char, fence_length = None, 0
            continue
        if fence_char is None and heading.match(line):
            return True
    return False


def verification_tier_warnings(s: Store) -> list[str]:
    warnings = []
    for cr in s.change_requests:
        if cr.get("status") == "historical" or cr.get("verification_tier_required") is not True:
            continue
        cr_id = cr.get("id", "Change request")
        document = cr.get("document")
        if not isinstance(document, str) or not document:
            warnings.append(f"{cr_id} has no document to check for a Verification tier section.")
            continue
        if not s.project_path(document).is_file():
            warnings.append(f"{cr_id} document is missing a Verification tier section: {document}.")
            continue
        try:
            text = artifact_bytes(s, document).decode("utf-8")
        except SdlcError as exc:
            warnings.append(f"{cr_id} document could not be checked for a Verification tier section: {exc}")
            continue
        except UnicodeDecodeError:
            warnings.append(f"{cr_id} document must be UTF-8 to check for a Verification tier section.")
            continue
        if not has_verification_tier_section(text):
            warnings.append(f"{cr_id} document is missing a 'Verification tier' section.")
    return warnings


def srs_header_warnings(s: Store) -> list[str]:
    srs_artifact = s.docs_relative("requirements", "srs.md")
    path = s.project_path(srs_artifact)
    if not path.exists():
        return []
    try:
        text = artifact_bytes(s, srs_artifact).decode("utf-8")
    except (SdlcError, UnicodeError) as exc:
        return [f"{srs_artifact} header could not be checked: {exc}"]
    first_section = re.search(r"(?m)^##[ \t]+", text)
    header = text[:first_section.start()] if first_section else text
    statuses = sorted({
        status.casefold() for status in re.findall(r"\b(?:approved|pending|baselined)\b", header, re.IGNORECASE)
    })
    if not statuses:
        return []
    return [
        f"{srs_artifact} header contains approval-status wording ({', '.join(statuses)}); "
        "use status, the baseline manifest, or an approved edition to check approval."
    ]


def file_change_time(root: Path, relative_path: str) -> float | None:
    path = root / relative_path
    if not path.is_file():
        return None
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", relative_path],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if status.returncode == 0 and not status.stdout.strip():
            tracked = subprocess.run(
                ["git", "ls-files", "--error-unmatch", "--", relative_path],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if tracked.returncode == 0:
                commit = subprocess.run(
                    ["git", "log", "-1", "--format=%ct", "--", relative_path],
                    cwd=root,
                    capture_output=True,
                    text=True,
                    timeout=5,
                    check=False,
                )
                value = commit.stdout.strip()
                if commit.returncode == 0 and re.fullmatch(r"\d+", value):
                    return float(value)
    except (OSError, subprocess.TimeoutExpired):
        pass
    try:
        return path.stat().st_mtime
    except OSError:
        return None


def accepted_adr_sources(s: Store, warnings: list[str]) -> list[str]:
    sources = []
    adr_dir = s.project_path("docs/adr")
    if adr_dir.is_dir():
        for path in sorted(adr_dir.glob("*.md")):
            relative_path = path.relative_to(s.root).as_posix()
            try:
                header = "\n".join(path.read_text(encoding="utf-8").splitlines()[:5])
            except (OSError, UnicodeError) as exc:
                warnings.append(
                    f"Could not inspect {relative_path} to determine whether it is an accepted ADR: {exc}"
                )
                continue
            if re.search(r"(?m)^Status:\s*Accepted\b", header, re.IGNORECASE):
                sources.append(relative_path)
    return sources


def instruction_freshness_warnings(
    s: Store,
    instruction_path: str,
    sources: list[str],
    required: bool,
) -> list[str]:
    warnings = []
    instruction = s.root / instruction_path
    if not instruction.is_file():
        if required:
            warnings.append(
                f"{instruction_path} is missing after G3 approval or started/completed work; "
                "create it from approved sources."
            )
        return warnings
    if not sources:
        return warnings

    instruction_time = file_change_time(s.root, instruction_path)
    if instruction_time is None:
        warnings.append(f"Could not determine the modification time of {instruction_path}.")
        return warnings

    source_times = []
    for source in sources:
        source_time = file_change_time(s.root, source)
        if source_time is None:
            warnings.append(f"Could not determine the modification time of freshness source {source}.")
        else:
            source_times.append((source_time, source))
    if source_times:
        newest_time, newest_source = max(source_times)
        if instruction_time < newest_time:
            warnings.append(
                f"{instruction_path} is older than {newest_source}; review and update it from "
                "the approved source."
            )
    return warnings


def product_instruction_warnings(s: Store) -> list[str]:
    warnings = []
    implementation_started = s.approved("G3") or any(
        task["status"] in ("in-progress", "done") for task in s.tasks
    )
    product_path = ".github/instructions/product.instructions.md"
    product_file = s.root / product_path
    sources = []
    if product_file.is_file():
        sources = accepted_adr_sources(s, warnings)
        sources.extend(
            relative_path
            for relative_path in (
                s.docs_relative("design", "architecture.md"),
                s.docs_relative("architecture", "architecture.md"),
            )
            if s.project_path(relative_path).is_file()
        )
    warnings.extend(
        instruction_freshness_warnings(s, product_path, sources, implementation_started)
    )

    if s.project.get("ux") is not None and s.approved("UX"):
        ux_spec = s.docs_relative("ux", "ux-spec.md")
        ux_sources = [ux_spec] if s.project_path(ux_spec).is_file() else []
        warnings.extend(
            instruction_freshness_warnings(
                s,
                ".github/instructions/frontend.instructions.md",
                ux_sources,
                implementation_started,
            )
        )
    return warnings


def discussion_state_issues(s: Store) -> list[str]:
    errors = []
    try:
        questions, decisions = discussion_records(s)
    except SdlcError as exc:
        return [str(exc)]

    requirement_ids = {req.get("id") for req in s.requirements if isinstance(req, dict)}
    question_ids = set()
    decision_ids = set()

    def valid_links(record: dict, key: str, valid_ids: set[str], label: str) -> None:
        links = record.get(key)
        if not isinstance(links, list) or not links:
            errors.append(f"{record.get('id', 'Discussion record')} needs linked {label} IDs.")
            return
        if any(not isinstance(value, str) or not value.strip() for value in links):
            errors.append(f"{record.get('id', 'Discussion record')} has invalid {label} links.")
            return
        if len({value.casefold() for value in links}) != len(links):
            errors.append(f"{record.get('id', 'Discussion record')} has duplicate {label} links.")
        for value in links:
            if value not in valid_ids:
                errors.append(f"{record.get('id', 'Discussion record')} links unknown {label} {value}.")

    for record in questions:
        if not isinstance(record, dict):
            errors.append("Requirement discussion contains an invalid question record.")
            continue
        question_id = record.get("id")
        if not isinstance(question_id, str) or not re.fullmatch(r"Q-\d+", question_id):
            errors.append(f"Question has invalid ID {question_id!r}; expected Q-<number>.")
        elif question_id in question_ids:
            errors.append(f"Duplicate question ID {question_id}.")
        else:
            question_ids.add(question_id)
        for field in ("text", "source", "owner", "created_at"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"{question_id or 'Question'} needs a non-empty {field}.")
        if not isinstance(record.get("blocking"), bool):
            errors.append(f"{question_id or 'Question'} has an invalid blocking flag.")
        valid_links(record, "requirements", requirement_ids, "requirement")
        default = record.get("recommended_default")
        if default is not None and (not isinstance(default, str) or not default.strip()):
            errors.append(f"{question_id or 'Question'} has an invalid recommended default.")
        status = record.get("status")
        if status not in ("open", "answered"):
            errors.append(f"{question_id or 'Question'} has invalid status {status!r}.")
        if status == "open":
            if any(record.get(field) is not None for field in ("answer", "responder", "answered_at")):
                errors.append(f"{question_id or 'Question'} is open but contains answer metadata.")
        elif status == "answered":
            for field in ("answer", "responder", "answered_at"):
                if not isinstance(record.get(field), str) or not record[field].strip():
                    errors.append(f"{question_id or 'Question'} is answered but has no {field}.")

    for record in decisions:
        if not isinstance(record, dict):
            errors.append("Requirement discussion contains an invalid decision record.")
            continue
        decision_id = record.get("id")
        if not isinstance(decision_id, str) or not re.fullmatch(r"D-\d+", decision_id):
            errors.append(f"Decision has invalid ID {decision_id!r}; expected D-<number>.")
        elif decision_id in decision_ids:
            errors.append(f"Duplicate decision ID {decision_id}.")
        else:
            decision_ids.add(decision_id)
        for field in ("outcome", "rationale", "created_by", "created_at", "updated_by", "updated_at"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"{decision_id or 'Decision'} needs a non-empty {field}.")
        if not record.get("requirements") and not record.get("questions"):
            errors.append(f"{decision_id or 'Decision'} needs a linked question or requirement.")
        if record.get("requirements"):
            valid_links(record, "requirements", requirement_ids, "requirement")
        if record.get("questions"):
            valid_links(record, "questions", question_ids, "question")

    events = s.history()
    for records, prefix, label in (
        (questions, "discussion-question-", "question"),
        (decisions, "discussion-decision-", "decision"),
    ):
        by_id = {
            record.get("id"): record for record in records
            if isinstance(record, dict) and isinstance(record.get("id"), str)
        }
        grouped = {}
        for event in events:
            event_type = event.get("event", "")
            if not isinstance(event_type, str) or not event_type.startswith(prefix):
                continue
            snapshot = event.get("record")
            record_id = event.get("id")
            if record_id is None and isinstance(snapshot, dict):
                record_id = snapshot.get("id")
            if not isinstance(record_id, str):
                errors.append(f"History contains a {label} event with an invalid ID.")
                continue
            grouped.setdefault(record_id, []).append(event)
        for record_id, record in by_id.items():
            record_events = grouped.pop(record_id, [])
            if not record_events or record_events[0].get("event") != f"{prefix}add":
                errors.append(f"{record_id} has no matching {label} creation history event.")
                continue
            prior = None
            seen_events = []
            for index, event in enumerate(record_events):
                if event in seen_events:
                    continue
                seen_events.append(event)
                snapshot = event.get("record")
                if not isinstance(snapshot, dict) or snapshot.get("id") != record_id:
                    errors.append(f"{record_id} has an invalid {label} history snapshot.")
                    break
                if prior is None:
                    if "previous" in event:
                        errors.append(f"{record_id} creation history unexpectedly has a previous snapshot.")
                elif event.get("previous") != prior:
                    errors.append(f"{record_id} {label} history does not preserve its prior snapshot.")
                prior = snapshot
            if prior is not None and prior != record:
                errors.append(f"{record_id} does not match its latest {label} history snapshot.")
        for record_id in grouped:
            errors.append(f"History contains {label} {record_id} that is missing from the registry.")
    return errors


def find_issues(s: Store) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    p = s.project
    events = s.history()
    try:
        batches = load_batch_state(s)["batches"]
        batch_events = {}
        for event in events:
            if event.get("event") in (
                "task-batch-plan", "task-batch-authorize", "task-batch-stop",
                "task-batch-complete", "task-batch-task-start",
            ):
                batch_events.setdefault((event["event"], event.get("id")), []).append(event)
        task_ids = {task["id"] for task in s.tasks}
        for batch in batches:
            batch_id = batch["id"]
            if not set(batch["task_ids"]).issubset(task_ids):
                errors.append(f"{batch_id} references unknown tasks.")
            for event_name, details in (
                ("task-batch-plan", {
                    key: batch[key] for key in
                    ("task_ids", "dependency_order", "task_paths", "g3_fingerprint", "plan_fingerprint")
                }),
                ("task-batch-authorize", {
                    "task_ids": batch["task_ids"],
                    "by": batch["authorized_by"],
                    "authorized_at": batch["authorized_at"],
                    "plan_fingerprint": batch["plan_fingerprint"],
                }),
            ):
                matches = batch_events.pop((event_name, batch_id), [])
                if event_name == "task-batch-authorize" and batch["authorized_by"] is None:
                    if not matches and batch["status"] in ("planned", "stopped"):
                        continue
                elif len(matches) == 1 and all(matches[0].get(k) == v for k, v in details.items()):
                    continue
                errors.append(f"{batch_id} does not match its {event_name} history.")
            if batch["status"] == "stopped":
                stop_events = batch_events.pop(("task-batch-stop", batch_id), [])
                if (
                    len(stop_events) != 1
                    or stop_events[0].get("reason") != batch["stop_reason"]
                    or stop_events[0].get("completed_task_ids") != batch["completed_task_ids"]
                    or stop_events[0].get("outstanding_task_ids") != batch["outstanding_task_ids"]
                ):
                    errors.append(f"{batch_id} does not match its task-batch-stop history.")
            elif batch["status"] == "completed":
                completion_events = batch_events.pop(("task-batch-complete", batch_id), [])
                if (
                    len(completion_events) != 1
                    or completion_events[0].get("completed_task_ids") != batch["completed_task_ids"]
                ):
                    errors.append(f"{batch_id} does not match its task-batch-complete history.")
            starts = batch_events.pop(("task-batch-task-start", batch_id), [])
            started_ids = [event.get("task_id") for event in starts]
            if len(started_ids) != len(set(started_ids)) or any(
                task_id not in batch["task_ids"] for task_id in started_ids
            ):
                errors.append(f"{batch_id} contains invalid task-start history.")
            if any(
                event.get("paths") != batch["task_paths"].get(event.get("task_id"))
                for event in starts
            ):
                errors.append(f"{batch_id} task-start history does not match its path scope.")
            expected_started = set(batch["completed_task_ids"])
            if batch["active_task_id"] is not None:
                expected_started.add(batch["active_task_id"])
            if set(started_ids) != expected_started:
                errors.append(f"{batch_id} task-start history does not match its progress.")
            try:
                scoped_paths = batch_task_paths(
                    s,
                    batch["task_ids"],
                    [
                        f"{task_id}={path}"
                        for task_id, paths in batch["task_paths"].items()
                        for path in paths
                    ],
                )
                if scoped_paths != batch["task_paths"]:
                    errors.append(f"{batch_id} task paths are not normalized.")
            except SdlcError as exc:
                errors.append(f"{batch_id}: {exc}")
        for event_name, batch_id in batch_events:
            errors.append(f"{event_name} history for {batch_id} has no batch record.")
    except SdlcError as exc:
        errors.append(str(exc))
    try:
        pending_entries = load_pending_sync_state(s)["entries"]
        record_events = {}
        resolution_events = {}
        verification_events = {}
        successful_syncs = {}
        for event in events:
            if event.get("event") == "issues-pending-record":
                snapshot = event.get("entry")
                if isinstance(snapshot, dict) and isinstance(snapshot.get("id"), str):
                    record_events.setdefault(snapshot["id"], []).append(event)
            elif event.get("event") == "issues-pending-resolve":
                record_id = event.get("id")
                if isinstance(record_id, str):
                    resolution_events.setdefault(record_id, []).append(event)
            elif event.get("event") == "issues-pending-verify":
                entry_id = event.get("id")
                action_results = event.get("action_results")
                verified_action_ids = event.get("verified_action_ids")
                verification_sha256 = event.get("verification_sha256")
                verification_valid = (
                    not isinstance(entry_id, str)
                    or not isinstance(event.get("repository"), str)
                    or not isinstance(event.get("project"), str)
                    or not isinstance(event.get("at"), str)
                    or not isinstance(action_results, list)
                    or not isinstance(verified_action_ids, list)
                    or any(
                        not isinstance(result, dict)
                        or set(result) != {"action_id", "outcome", "verified", "reason"}
                        or not isinstance(result.get("action_id"), str)
                        or not re.fullmatch(r"[0-9a-f]{64}", result["action_id"])
                        or result.get("outcome") not in ("applied", "failed", "unknown")
                        or type(result.get("verified")) is not bool
                        or not isinstance(result.get("reason"), str)
                        for result in action_results or []
                    )
                    or len({
                        result["action_id"] for result in action_results or []
                        if isinstance(result, dict) and isinstance(result.get("action_id"), str)
                    }) != len(action_results or [])
                    or any(
                        not isinstance(action_id, str)
                        or not re.fullmatch(r"[0-9a-f]{64}", action_id)
                        for action_id in verified_action_ids or []
                    )
                    or verified_action_ids != sorted({
                        result["action_id"] for result in action_results or []
                        if isinstance(result, dict) and result.get("verified") is True
                    })
                    or not isinstance(verification_sha256, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", verification_sha256)
                    or pending_sync_verification_fingerprint(
                        entry_id,
                        event["repository"],
                        event["project"],
                        action_results or [],
                        event["at"],
                    ) != verification_sha256
                )
                if verification_valid:
                    errors.append("An issues-pending-verify history event is invalid.")
                elif isinstance(entry_id, str) and isinstance(verification_sha256, str):
                    verification_events.setdefault((entry_id, verification_sha256), []).append(event)
            elif event.get("event") == "issues-sync" and event.get("sync_sha256"):
                sync_digest = event.get("sync_sha256")
                sync_actions = event.get("action_ids")
                sync_valid = (
                    not isinstance(sync_digest, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", sync_digest)
                    or not isinstance(sync_actions, list)
                    or any(not isinstance(action_id, str) for action_id in sync_actions)
                    or len(sync_actions) != len(set(sync_actions))
                    or not isinstance(event.get("repo"), str)
                    or not isinstance(event.get("project"), str)
                    or not isinstance(event.get("checkpoint", "manual"), str)
                    or (
                        event.get("records_sha256") is not None
                        and (
                            not isinstance(event["records_sha256"], str)
                            or not re.fullmatch(r"[0-9a-f]{64}", event["records_sha256"])
                        )
                    )
                    or pending_sync_fingerprint(
                        event["repo"],
                        event["project"],
                        sync_actions,
                        event.get("records_sha256"),
                        event.get("checkpoint", "manual"),
                    ) != event["sync_sha256"]
                )
                if sync_valid:
                    errors.append("An issues-sync history event has an invalid sync fingerprint.")
                elif isinstance(sync_digest, str):
                    successful_syncs.setdefault(sync_digest, []).append(event)
        pending_ids = set()
        for entry in pending_entries:
            entry_id = entry["id"]
            pending_ids.add(entry_id)
            creates = record_events.pop(entry_id, [])
            creation_event = creates[0] if len(creates) == 1 else None
            if len(creates) != 1:
                errors.append(f"{entry_id} has no unique pending-sync creation history.")
                original = None
            else:
                original = creation_event.get("entry")
                if (
                    not isinstance(original, dict)
                    or original.get("preview_sha256") != entry["preview_sha256"]
                    or original.get("repository") != entry["repository"]
                    or original.get("project") != entry["project"]
                    or original.get("checkpoint") != entry["checkpoint"]
                    or original.get("decision") != entry["decision"]
                    or original.get("records_sha256") != entry["records_sha256"]
                ):
                    errors.append(f"{entry_id} does not match its pending-sync creation history.")
                    original = None
            resolves = resolution_events.pop(entry_id, [])
            if original is None:
                continue
            original_ids = original.get("action_ids")
            if (
                not isinstance(original_ids, list)
                or not original_ids
                or any(not isinstance(action_id, str) for action_id in original_ids)
                or len(original_ids) != len(set(original_ids))
                or any(not re.fullmatch(r"[0-9a-f]{64}", action_id) for action_id in original_ids)
            ):
                errors.append(f"{entry_id} has invalid original action history.")
                continue
            action_outcomes = (
                creation_event.get("action_outcomes", [])
                if creation_event is not None else []
            )
            if (
                not isinstance(action_outcomes, list)
                or any(
                    not valid_sync_action_outcome(outcome, set(original_ids))
                    for outcome in action_outcomes or []
                )
                or len({
                    outcome["action_id"] for outcome in action_outcomes or []
                    if isinstance(outcome, dict) and isinstance(outcome.get("action_id"), str)
                }) != len(action_outcomes or [])
            ):
                errors.append(f"{entry_id} has invalid per-action outcome history.")
                continue
            current_original_ids = sorted(
                set(entry["action_ids"]).union(entry["resolved_action_ids"])
            )
            if (
                sorted(original_ids) != current_original_ids
                or pending_sync_fingerprint(
                    entry["repository"],
                    entry["project"],
                    original_ids,
                    entry["records_sha256"],
                    entry["checkpoint"],
                ) != entry["preview_sha256"]
            ):
                errors.append(f"{entry_id} original action scope does not match its preview.")
                continue
            remaining = set(original_ids)
            resolved = set()
            for resolution in resolves:
                covered = resolution.get("covered_action_ids")
                sync_sha = resolution.get("sync_sha256")
                verification_sha = resolution.get("verification_sha256")
                valid_resolution = (
                    not isinstance(covered, list)
                    or not covered
                    or any(not isinstance(action_id, str) for action_id in covered)
                    or len(covered) != len(set(covered))
                    or not set(covered).issubset(remaining)
                )
                if valid_resolution:
                    errors.append(f"{entry_id} has an invalid pending-sync resolution scope.")
                    continue
                if isinstance(verification_sha, str):
                    verification_matches = verification_events.get(
                        (entry_id, verification_sha), []
                    )
                    if (
                        len(verification_matches) != 1
                        or verification_matches[0].get("repository", "").casefold()
                        != entry["repository"].casefold()
                        or verification_matches[0].get("project", "").casefold()
                        != entry["project"].casefold()
                        or not set(covered).issubset(
                            verification_matches[0].get("verified_action_ids", [])
                        )
                    ):
                        errors.append(
                            f"{entry_id} has a resolution not covered by read-only verification."
                        )
                        continue
                else:
                    sync_matches = (
                        successful_syncs.get(sync_sha, [])
                        if isinstance(sync_sha, str) else []
                    )
                    if (
                        len(sync_matches) != 1
                        or not isinstance(sync_matches[0].get("repo"), str)
                        or not isinstance(sync_matches[0].get("project"), str)
                        or sync_matches[0].get("repo", "").casefold()
                        != entry["repository"].casefold()
                        or sync_matches[0].get("project", "").casefold()
                        != entry["project"].casefold()
                        or not set(covered).issubset(sync_matches[0].get("action_ids", []))
                    ):
                        errors.append(
                            f"{entry_id} has a resolution not covered by a successful matching sync."
                        )
                        continue
                remaining.difference_update(covered)
                resolved.update(covered)
                if resolution.get("remaining_action_ids") != sorted(remaining):
                    errors.append(f"{entry_id} resolution history has an inconsistent remainder.")
            if sorted(remaining) != entry["action_ids"] or sorted(resolved) != entry["resolved_action_ids"]:
                errors.append(f"{entry_id} current action state does not match its resolution history.")
            if resolves:
                last_sync_resolution = next(
                    (
                        resolution for resolution in reversed(resolves)
                        if isinstance(resolution.get("sync_sha256"), str)
                    ),
                    None,
                )
                if (
                    entry.get("last_sync_sha256")
                    != (
                        last_sync_resolution.get("sync_sha256")
                        if last_sync_resolution else None
                    )
                    or (
                        entry["status"] == "resolved"
                        and entry.get("resolved_at") != resolves[-1].get("at")
                    )
                ):
                    errors.append(f"{entry_id} resolution metadata does not match its audit history.")
            elif entry["resolved_action_ids"] or entry["last_sync_sha256"] is not None:
                errors.append(f"{entry_id} has resolution metadata without matching history.")
        for orphan_id in record_events:
            errors.append(f"Pending-sync creation history for {orphan_id} has no registry entry.")
        for orphan_id in resolution_events:
            if orphan_id not in pending_ids:
                errors.append(f"Pending-sync resolution history for {orphan_id} has no registry entry.")
        for orphan_id, _ in verification_events:
            if orphan_id not in pending_ids:
                errors.append(f"Pending-sync verification history for {orphan_id} has no registry entry.")
    except SdlcError as exc:
        errors.append(str(exc))
    if documentation_enabled(s) and (missing := missing_documentation_outcomes(s)):
        errors.append(documentation_outcome_message(missing))
    if p.get("synthetic_fixture") is True:
        warnings.append(
            "Project is a synthetic sample fixture; its artifacts and gate decisions are test data, not real project evidence."
        )
    project_ref = p.get("github_project")
    if project_ref is not None and (
        not isinstance(project_ref, str) or not GITHUB_PROJECT_REF.fullmatch(project_ref)
    ):
        errors.append("Configured GitHub Project must use OWNER/NUMBER format.")

    def has_github_issue_number(record: dict) -> bool:
        number = record.get("issue")
        return isinstance(number, int) and not isinstance(number, bool) and number > 0

    sync_records = [*s.milestones, *s.requirements, *s.tasks]
    sync_in_use = project_ref is not None or any(
        has_github_issue_number(record) for record in sync_records
    )
    if sync_in_use:
        for milestone in s.milestones:
            if not has_github_issue_number(milestone):
                warnings.append(
                    f"{milestone.get('id', 'Milestone')} has no GitHub issue number; "
                    "run `issues sync` to reconcile it."
                )
        for requirement in s.requirements:
            if requirement["status"] != "removed" and not has_github_issue_number(requirement):
                warnings.append(
                    f"{requirement['id']} has no GitHub issue number; "
                    "run `issues sync` to reconcile it."
                )
        for task in s.tasks:
            if not has_github_issue_number(task):
                warnings.append(
                    f"{task['id']} has no GitHub issue number; "
                    "run `issues sync` to reconcile it."
                )
    gate_id = PHASE_GATE.get(p["phase"])
    phase_approved = s.approved(gate_id) if gate_id else True
    if gate_id == "G1" and not phase_approved:
        try:
            phase_approved = (
                retained_g1_baseline(s) is not None
                and any(cr["status"] == "approved" for cr in s.change_requests)
            )
        except SdlcError as exc:
            errors.append(str(exc))
    if gate_id and not phase_approved:
        errors.append(f"Phase '{p['phase']}' requires {gate_id} approval, which is '{p['gates'][gate_id]['status']}'.")
    if warning := ux_classification_warning(s):
        warnings.append(warning)
    if p["gates"].get("UX", {}).get("status") == "approved" and not s.approved("UX"):
        warnings.append("UX approval is stale; request UX against the current G1 baseline.")
    for gid in [*GATE_ORDER, *(["UX"] if "UX" in p["gates"] else [])]:
        g = p["gates"][gid]
        if g.get("synthetic") is True:
            warnings.append(f"{gid} is a synthetic sample-fixture decision, not a human approval.")
        if g["status"] == "approved" and "artifact_hashes" not in g:
            warnings.append(f"{gid} approved without artifact hashes (legacy/unbound).")
        if g["status"] in ("pending", "approved"):
            for a in g.get("artifacts", []):
                if not s.project_path(a).exists():
                    errors.append(f"{gid} artifact missing: {a}")
    req_ids = {r["id"] for r in s.requirements}
    cr_ids = {cr["id"] for cr in s.change_requests}
    milestone_ids = set()
    for milestone in s.milestones:
        milestone_id = milestone.get("id", "")
        if not isinstance(milestone_id, str) or not re.fullmatch(r"M\d+", milestone_id):
            errors.append(f"Milestone has invalid ID {milestone_id!r}; expected M<number>.")
        elif milestone_id in milestone_ids:
            errors.append(f"Duplicate milestone ID {milestone_id}.")
        else:
            milestone_ids.add(milestone_id)
        title = milestone.get("title")
        if not isinstance(title, str) or not title.strip():
            errors.append(f"{milestone_id or 'Milestone'} has an empty title.")
        due_date = milestone.get("due_date")
        if due_date:
            try:
                if not isinstance(due_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date):
                    raise ValueError
                _dt.date.fromisoformat(due_date)
            except (TypeError, ValueError):
                errors.append(f"{milestone_id} has invalid due date {due_date!r}; expected YYYY-MM-DD.")
    source_issue_ids = set()
    for t in s.tasks:
        for r in t["requirements"]:
            if r not in req_ids:
                errors.append(f"{t['id']} references unknown requirement {r}")
        task_crs = t.get("change_requests", [])
        if not isinstance(task_crs, list) or any(
            not isinstance(cr_id, str) or cr_id not in cr_ids for cr_id in task_crs
        ):
            errors.append(f"{t['id']} has invalid change-request links.")
            task_crs = []
        if len({cr_id.casefold() for cr_id in task_crs}) != len(task_crs):
            errors.append(f"{t['id']} has duplicate change-request links.")
        assessments = t.get("impact_assessments", [])
        if not isinstance(assessments, list):
            errors.append(f"{t['id']} has invalid impact assessment records.")
            assessments = []
        for assessment in assessments:
            if not isinstance(assessment, dict):
                errors.append(f"{t['id']} has an invalid impact assessment.")
                continue
            if assessment.get("change_request") not in cr_ids:
                errors.append(f"{t['id']} impact assessment references an unknown change request.")
            if assessment.get("decision") not in TASK_IMPACT_DECISIONS:
                errors.append(f"{t['id']} has an invalid impact decision.")
            if not str(assessment.get("by") or "").strip():
                errors.append(f"{t['id']} impact assessment has no owner.")
            if not str(assessment.get("rationale") or "").strip():
                errors.append(f"{t['id']} impact assessment has no rationale.")
            if not str(assessment.get("at") or "").strip():
                errors.append(f"{t['id']} impact assessment has no timestamp.")
        source_issue = t.get("source_issue")
        if source_issue is not None:
            match = (
                GITHUB_ISSUE_IDENTITY.fullmatch(source_issue)
                if isinstance(source_issue, str) else None
            )
            if not match:
                errors.append(f"{t['id']} has invalid source issue identity {source_issue!r}.")
            elif source_issue.casefold() in source_issue_ids:
                errors.append(f"Duplicate source issue identity {source_issue}.")
            else:
                source_issue_ids.add(source_issue.casefold())
        milestone_id = t.get("milestone")
        if milestone_id and (not isinstance(milestone_id, str) or milestone_id not in milestone_ids):
            errors.append(f"{t['id']} references unknown milestone {milestone_id}")
        if t["status"] == "done" and not t["evidence"]:
            errors.append(f"{t['id']} is done without evidence")
        autonomy_start = t.get("autonomy_start")
        if autonomy_start is not None:
            start_events = [
                event for event in events
                if event.get("event") == "task-update"
                and event.get("id") == t["id"]
                and event.get("status") == "in-progress"
            ]
            if (
                not isinstance(autonomy_start, dict)
                or set(autonomy_start) != {"commit", "history_length"}
                or not isinstance(autonomy_start.get("commit"), str)
                or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", autonomy_start["commit"])
                or type(autonomy_start.get("history_length")) is not int
                or autonomy_start["history_length"] < 0
                or not start_events
                or start_events[-1].get("autonomy_start") != autonomy_start
            ):
                errors.append(f"{t['id']} autonomous task-start snapshot does not match history.")
        autonomy_completion = t.get("autonomy_completion")
        if autonomy_completion is not None:
            matching_completion = any(
                event.get("event") == "autonomous-task-completion"
                and event.get("id") == t["id"]
                and all(event.get(key) == value for key, value in autonomy_completion.items())
                for event in events
            ) if isinstance(autonomy_completion, dict) else False
            if (
                not isinstance(autonomy_completion, dict)
                or set(autonomy_completion) != {
                    "policy_sha256", "start_commit", "changed_paths", "checks", "completed_at"
                }
                or not isinstance(autonomy_completion.get("policy_sha256"), str)
                or not re.fullmatch(r"[0-9a-f]{64}", autonomy_completion["policy_sha256"])
                or not isinstance(autonomy_completion.get("start_commit"), str)
                or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", autonomy_completion["start_commit"])
                or not isinstance(autonomy_completion.get("changed_paths"), list)
                or not autonomy_completion["changed_paths"]
                or any(not isinstance(path, str) or not path for path in autonomy_completion["changed_paths"])
                or len(autonomy_completion["changed_paths"]) != len(set(autonomy_completion["changed_paths"]))
                or not isinstance(autonomy_completion.get("checks"), dict)
                or not autonomy_completion["checks"]
                or any(
                    not isinstance(name, str) or not isinstance(digest, str)
                    or not re.fullmatch(r"[0-9a-f]{64}", digest)
                    for name, digest in autonomy_completion["checks"].items()
                )
                or not isinstance(autonomy_completion.get("completed_at"), str)
                or t["status"] != "done"
                or not matching_completion
            ):
                errors.append(f"{t['id']} autonomous completion does not match a valid audit record.")
    for r in s.requirements:
        if r["status"] == "removed":
            continue
        maturity = r.get("maturity")
        if "maturity" in r and (
            not isinstance(maturity, str) or maturity not in REQ_MATURITIES
        ):
            errors.append(f"{r['id']} has invalid maturity {maturity!r}.")
        owners = r.get("owners", [])
        if not isinstance(owners, list) or any(
            not isinstance(owner, str) or not owner.strip() for owner in owners
        ):
            errors.append(f"{r['id']} has invalid owner records.")
            owners = []
        normalized_owners = [owner.strip() for owner in owners]
        if len({owner.casefold() for owner in normalized_owners}) != len(normalized_owners):
            errors.append(f"{r['id']} has duplicate owners.")
        endorsements = r.get("endorsements", [])
        if not isinstance(endorsements, list):
            errors.append(f"{r['id']} has invalid endorsement records.")
            endorsements = []
        latest_endorsements = {}
        for endorsement in endorsements:
            if not isinstance(endorsement, dict):
                errors.append(f"{r['id']} has an invalid owner endorsement.")
                continue
            owner = endorsement.get("owner")
            decision = endorsement.get("decision")
            recorded_at = endorsement.get("at")
            if (
                not isinstance(owner, str)
                or owner.casefold() not in {name.casefold() for name in normalized_owners}
                or decision not in REQ_ENDORSEMENT_DECISIONS
                or not isinstance(recorded_at, str)
                or not recorded_at.strip()
            ):
                errors.append(f"{r['id']} has an invalid owner endorsement.")
                continue
            owner_key = owner.casefold()
            if owner_key in latest_endorsements:
                errors.append(f"{r['id']} has duplicate current endorsements for {owner}.")
            latest_endorsements[owner_key] = decision
        reason = r.get("deferral_reason")
        target_release = r.get("target_release")
        if (reason is None) != (target_release is None) or (
            reason is not None
            and (
                not isinstance(reason, str) or not reason.strip()
                or not isinstance(target_release, str) or not target_release.strip()
            )
        ):
            errors.append(f"{r['id']} has incomplete deferral metadata.")
        if "maturity" in r and maturity == "agreed":
            missing = [
                owner for owner in normalized_owners
                if latest_endorsements.get(owner.casefold()) != "endorsed"
            ]
            if not normalized_owners:
                errors.append(f"{r['id']} cannot be agreed without an assigned owner.")
            elif missing:
                errors.append(
                    f"{r['id']} is agreed without endorsements from: {', '.join(missing)}."
                )
        if r["status"] == "change-pending":
            warnings.append(f"{r['id']} has an unapproved change; re-request G1.")
        acceptance = r.get("acceptance") or []
        if not acceptance:
            warnings.append(f"{r['id']} has no acceptance criteria.")
        terms = {term.casefold() for text in (r["title"], *acceptance)
                 for term in VAGUE_REQ_TERMS.findall(text)}
        for term in sorted(terms):
            warnings.append(f"{r['id']} uses vague term '{term}' in its title or acceptance criteria.")
    for deployment in p["deployments"]:
        if deployment.get("baseline_id") is None:
            warnings.append(
                f"{deployment['id']} has no linked approved requirement baseline (legacy or unrecorded)."
            )
    if s.approved("G3"):
        for r in s.requirements:
            if r["priority"] == "must" and r["status"] != "removed" and not any(
                r["id"] in t["requirements"] for t in s.tasks
            ):
                errors.append(f"Must-have {r['id']} has no task.")
    warnings.extend(proposal_warnings(s))
    warnings.extend(verification_tier_warnings(s))
    warnings.extend(srs_header_warnings(s))
    warnings.extend(product_instruction_warnings(s))
    for baseline_id, event in baseline_events(s).items():
        try:
            manifest, _ = read_baseline(s, baseline_id, event)
        except SdlcError as exc:
            errors.append(str(exc))
            continue
        errors.extend(
            baseline_change_request_issues(s, baseline_id, manifest, event, s.history())
        )
        if warning := approved_edition_drift_warning(s, baseline_id):
            warnings.append(warning)
    errors.extend(audit_issues(s))
    errors.extend(discussion_state_issues(s))
    errors.extend(discussion_round_issues(s))
    errors.extend(clarification_state_issues(s))
    return errors, warnings


def cr_audit_issues(cr: dict, events: list[dict], s: Store | None = None) -> list[str]:
    errors = []
    cr_id = cr["id"]
    if cr.get("status") == "historical":
        imported = [e for e in events if e["event"] == "cr-import" and e.get("id") == cr_id]
        if len(imported) != 1:
            errors.append(f"{cr_id} is historical but history.jsonl has no unique import event.")
        else:
            event = imported[0]
            expected = {
                "title": cr.get("title"),
                "requester": cr.get("requester"),
                "reason": cr.get("reason"),
                "decided_on": cr.get("decided_on"),
                "requirements": cr.get("requirements"),
                "document": cr.get("document"),
                "document_hash": cr.get("document_hash"),
                "source_commit": cr.get("source_commit"),
                "provenance": "Approval recorded outside the tracker; imported for historical traceability only.",
            }
            if any(event.get(key) != value for key, value in expected.items()):
                errors.append(f"{cr_id} does not match its historical import in history.jsonl.")
        if not str(cr.get("requester") or "").strip():
            errors.append(f"{cr_id} has no historical requester.")
        try:
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", str(cr.get("decided_on", ""))):
                raise ValueError
            _dt.date.fromisoformat(cr["decided_on"])
        except ValueError:
            errors.append(f"{cr_id} has an invalid historical decision date.")
        if not cr.get("document_hash"):
            errors.append(f"{cr_id} has no historical document hash.")
        if not isinstance(cr.get("requirements"), list) or not cr["requirements"] or any(
            not isinstance(rid, str) or not re.fullmatch(r"REQ-[0-9]{3,}", rid)
            for rid in cr.get("requirements", [])
        ):
            errors.append(f"{cr_id} has invalid historical requirement IDs.")
        source_commit = cr.get("source_commit")
        if source_commit is not None and not re.fullmatch(r"[0-9a-fA-F]{7,40}", str(source_commit)):
            errors.append(f"{cr_id} has an invalid source commit SHA.")
        if s is not None:
            try:
                document = cr["document"]
                cr_docs_dir = s.docs_relative("requirements", "changes")
                if not isinstance(document, str) or not document.startswith(f"{cr_docs_dir}/") or not re.match(
                    re.escape(cr_id) + r"(?:-|\.md$)", Path(document).name, re.IGNORECASE
                ):
                    raise SdlcError(f"{cr_id} historical document is outside its expected change-request path.")
                if artifact_digest(artifact_bytes(s, document), document) != cr.get("document_hash"):
                    raise SdlcError(f"{cr_id} historical document changed after import.")
            except (KeyError, SdlcError) as exc:
                errors.append(str(exc))
        return errors

    try:
        neutral_classification(cr, events)
    except SdlcError as exc:
        errors.append(str(exc))
    added = next((e for e in events if e["event"] == "cr-add" and e.get("id") == cr_id), {})
    if any(added.get(key) != cr[key] for key in ("title", "requester", "reason", "requirements", "document")):
        errors.append(f"{cr_id} does not match its change registration in history.jsonl.")
    if "verification_tier_required" in added and (
        added.get("verification_tier_required") != cr.get("verification_tier_required")
    ):
        errors.append(f"{cr_id} verification-tier policy does not match its registration event.")
    if cr["status"] in ("proposed", "submitted"):
        registered_status = added.get("status", "proposed")
        if cr["status"] != registered_status:
            errors.append(f"{cr_id} submission status does not match its registration event.")
        if any(e["event"] == "cr-triage" and e.get("id") == cr_id for e in events):
            errors.append(f"{cr_id} has triage history but remains in a submission status.")
        return errors
    if cr["status"] not in (
        "triaged", "deferred", "withdrawn", "approved", "rejected", "baselined", "clarified"
    ):
        return [*errors, f"{cr_id} has invalid status {cr['status']!r}."]

    triage_events = [
        e for e in events if e["event"] == "cr-triage" and e.get("id") == cr_id
    ]
    triage_fields = ("triage_owner", "triaged_at", "priority", "urgency")
    if cr["status"] in ("triaged", "deferred", "withdrawn") and not triage_events:
        errors.append(f"{cr_id} is {cr['status']} but history.jsonl has no triage record.")
    if (
        cr["status"] in ("approved", "rejected", "baselined", "clarified")
        and added.get("status", "proposed") == "submitted"
        and not triage_events
    ):
        errors.append(f"{cr_id} has a formal decision without a preceding triage record.")
    if triage_events:
        latest_triage = triage_events[-1]
        if any(
            latest_triage.get(event_field) != cr.get(record_field)
            for event_field, record_field in zip(
                ("by", "at", "priority", "urgency"), triage_fields
            )
        ):
            errors.append(f"{cr_id} triage details do not match history.jsonl.")
        if latest_triage.get("requirements") != cr.get("requirements"):
            errors.append(f"{cr_id} triage scope does not match history.jsonl.")

    disposition_event = {"deferred": "cr-defer", "withdrawn": "cr-withdraw"}.get(cr["status"])
    if disposition_event:
        if not str(cr.get("disposition_by") or "").strip():
            errors.append(f"{cr_id} {cr['status']} status has no decision owner.")
        if not str(cr.get("disposition_rationale") or "").strip():
            errors.append(f"{cr_id} {cr['status']} status has no rationale.")
        if not any(
            e["event"] == disposition_event
            and e.get("id") == cr_id
            and e.get("by") == cr.get("disposition_by")
            and e.get("at") == cr.get("disposition_at")
            and e.get("rationale") == cr.get("disposition_rationale")
            for e in events
        ):
            errors.append(f"{cr_id} is {cr['status']} but history.jsonl has no matching disposition.")
        return errors

    if cr["status"] == "triaged":
        if not all(str(cr.get(field) or "").strip() for field in triage_fields):
            errors.append(f"{cr_id} is triaged without complete triage details.")
        return errors

    if not str(cr.get("decided_by") or "").strip():
        errors.append(f"{cr_id} has no approver name.")
    decision = "cr-reject" if cr["status"] == "rejected" else "cr-approve"
    if not any(e["event"] == decision and e.get("id") == cr_id and e.get("by") == cr.get("decided_by")
               and e["at"] == cr.get("decided_at") and e.get("note") == cr.get("note")
               and e.get("document_hash") == cr.get("document_hash") for e in events):
        errors.append(f"{cr_id} is {cr['status']} but history.jsonl has no matching human change decision.")
    if cr["status"] == "clarified":
        if not str(cr.get("clarification_id") or "").strip():
            errors.append(f"{cr_id} is clarified without a linked addendum.")
        if not str(cr.get("clarification_by") or "").strip():
            errors.append(f"{cr_id} is clarified without a reviewer.")
        if not str(cr.get("clarification_at") or "").strip():
            errors.append(f"{cr_id} is clarified without a review timestamp.")
        if not any(
            event["event"] == "cr-clarified"
            and event.get("id") == cr_id
            and event.get("addendum") == cr.get("clarification_id")
            and event.get("by") == cr.get("clarification_by")
            and event.get("at") == cr.get("clarification_at")
            and event.get("baseline") == cr.get("clarification_baseline")
            for event in events
        ):
            errors.append(f"{cr_id} is clarified but history.jsonl has no matching addendum closure.")
    return errors


def clarification_state_issues(s: Store) -> list[str]:
    errors = []
    events = s.history()
    addenda_by_id = {}
    addenda_by_cr = {}
    for record in s.clarifications:
        if not isinstance(record, dict):
            errors.append("Clarification registry contains an invalid addendum record.")
            continue
        addendum_id = record.get("id")
        if not isinstance(addendum_id, str) or not re.fullmatch(r"CL-\d+", addendum_id):
            errors.append(f"Clarification has invalid ID {addendum_id!r}; expected CL-<number>.")
            continue
        if addendum_id in addenda_by_id:
            errors.append(f"Duplicate clarification ID {addendum_id}.")
            continue
        addenda_by_id[addendum_id] = record
        cr_id = record.get("change_request")
        baseline_id = record.get("baseline")
        requirements = record.get("requirements")
        if not isinstance(cr_id, str) or not re.fullmatch(r"CR-\d{3,}", cr_id):
            errors.append(f"{addendum_id} has an invalid change-request link.")
            continue
        addenda_by_cr.setdefault(cr_id, []).append(record)
        if not isinstance(baseline_id, str) or not re.fullmatch(r"BL-\d+", baseline_id):
            errors.append(f"{addendum_id} has an invalid baseline link.")
        if not isinstance(requirements, list) or not requirements or any(
            not isinstance(req_id, str) or not re.fullmatch(r"REQ-\d{3,}", req_id)
            for req_id in requirements
        ):
            errors.append(f"{addendum_id} needs valid linked requirement IDs.")
            requirements = []
        elif len(set(requirements)) != len(requirements):
            errors.append(f"{addendum_id} has duplicate requirement links.")
        for field in ("original_context", "clarification", "rationale", "reviewed_by", "reviewed_at"):
            if not isinstance(record.get(field), str) or not record[field].strip():
                errors.append(f"{addendum_id} needs a non-empty {field}.")
        if record.get("no_behavior_change_confirmed") is not True:
            errors.append(f"{addendum_id} has no recorded no-behavior-change confirmation.")
        expected_confirmation = clarification_confirmation_phrase(
            cr_id, requirements, baseline_id
        )
        if record.get("confirmation") != expected_confirmation:
            errors.append(f"{addendum_id} has an invalid human confirmation record.")

        cr = next((item for item in s.change_requests if item.get("id") == cr_id), None)
        if cr is None:
            errors.append(f"{addendum_id} references unknown change request {cr_id}.")
        else:
            if cr.get("status") != "clarified":
                errors.append(f"{addendum_id} exists but {cr_id} is not closed as clarified.")
            if cr.get("clarification_id") != addendum_id:
                errors.append(f"{addendum_id} does not match the clarification linked by {cr_id}.")
            if cr.get("clarification_baseline") != baseline_id:
                errors.append(f"{addendum_id} baseline does not match {cr_id}.")
            cr_scope = cr.get("requirements")
            if not isinstance(cr_scope, list) or any(
                not isinstance(req_id, str) for req_id in cr_scope
            ):
                errors.append(f"{cr_id} has invalid requirement scope.")
            elif set(requirements) != set(cr_scope):
                errors.append(f"{addendum_id} does not cover the full scope of {cr_id}.")

        if isinstance(baseline_id, str) and re.fullmatch(r"BL-\d+", baseline_id):
            try:
                _, baseline_requirements = load_baseline(s, baseline_id)
                baseline_req_ids = {
                    item.get("id") for item in baseline_requirements
                    if isinstance(item, dict) and item.get("status") != "removed"
                }
                if not set(requirements).issubset(baseline_req_ids):
                    errors.append(f"{addendum_id} links requirements outside {baseline_id}.")
            except (SdlcError, OSError, ValueError, KeyError, TypeError) as exc:
                errors.append(f"{addendum_id} has an invalid approved baseline: {exc}")

        docs_dir = s.docs_relative("requirements", "clarifications")
        expected_document = f"{docs_dir}/{addendum_id}.md"
        document = record.get("document")
        if document != expected_document:
            errors.append(f"{addendum_id} document path must be {expected_document}.")
        elif isinstance(record.get("document_hash"), str):
            try:
                document_path = s.project_path(document)
                refuse_symlink_components(s.root, document_path, "Clarification document path")
                if artifact_digest(artifact_bytes(s, document), document) != record["document_hash"]:
                    errors.append(f"{addendum_id} document hash does not match its registry record.")
            except SdlcError as exc:
                errors.append(str(exc))
        else:
            errors.append(f"{addendum_id} has no document hash.")

        add_events = [
            event for event in events
            if event.get("event") == "clarification-add" and event.get("id") == addendum_id
        ]
        if not add_events or any(event.get("record") != record for event in add_events):
            errors.append(f"{addendum_id} has no matching creation event in history.jsonl.")
        if cr is not None and not any(
            event.get("event") == "cr-clarified"
            and event.get("id") == cr_id
            and event.get("addendum") == addendum_id
            and event.get("by") == record.get("reviewed_by")
            and event.get("at") == record.get("reviewed_at")
            and event.get("baseline") == baseline_id
            for event in events
        ):
            errors.append(f"{addendum_id} has no matching CR closure event in history.jsonl.")

    for cr in s.change_requests:
        linked_addenda = addenda_by_cr.get(cr.get("id"), [])
        if cr.get("status") == "clarified" and len(linked_addenda) != 1:
            errors.append(f"{cr['id']} is clarified but does not have exactly one registered addendum.")
        if len(linked_addenda) > 1:
            errors.append(f"{cr['id']} has multiple clarification addenda.")

    try:
        docs_root = s.project_path(s.docs_relative("requirements", "clarifications"))
        refuse_symlink_components(s.root, docs_root, "Clarification document directory")
        if docs_root.exists() and not docs_root.is_dir():
            errors.append(f"Clarification document path is not a directory: {docs_root.relative_to(s.root).as_posix()}.")
        elif docs_root.is_dir():
            try:
                for path in docs_root.glob("CL-*.md"):
                    if re.fullmatch(r"CL-\d+\.md", path.name) and path.stem not in addenda_by_id:
                        errors.append(f"Unregistered clarification document: {path.relative_to(s.root).as_posix()}.")
            except OSError as exc:
                errors.append(f"Cannot inspect clarification documents under {docs_root}: {exc}")
    except SdlcError as exc:
        errors.append(str(exc))
    return errors


def missing_change_records(s: Store, events: list[dict]) -> list[str]:
    registered = {event["id"] for event in events if event["event"] in ("cr-add", "cr-import")}
    present = {cr["id"] for cr in s.change_requests}
    return [f"{cr_id} is missing from the change register but exists in history.jsonl."
            for cr_id in sorted(registered - present)]


def supersession_audit_issues(deployments: list[dict], events: list[dict]) -> list[str]:
    errors = []
    by_id: dict[str, list[dict]] = {}
    for deployment in deployments:
        by_id.setdefault(deployment["id"], []).append(deployment)
    for event in events:
        if event.get("event") != "deploy-supersede":
            continue
        deploy_id = event.get("id")
        records = by_id.get(deploy_id, []) if isinstance(deploy_id, str) else []
        if len(records) != 1 or records[0]["status"] != "superseded":
            errors.append(f"{deploy_id!r} has a deploy-supersede audit event without a unique superseded source.")

    fields = ("replacement_id", "by", "reason", "at")
    for source in deployments:
        source_id = source["id"]
        if source["status"] != "superseded":
            if "supersession" in source:
                errors.append(f"{source_id} has supersession details but is not superseded.")
            continue
        decision = source.get("supersession")
        if not isinstance(decision, dict) or any(
            not isinstance(decision.get(key), str) or not decision[key].strip() for key in fields
        ):
            errors.append(f"{source_id} is superseded but has incomplete supersession details.")
            continue
        replacements = by_id.get(decision["replacement_id"], [])
        if len(replacements) != 1:
            errors.append(f"{source_id} has an unknown or ambiguous replacement {decision['replacement_id']}.")
            continue
        try:
            index, event = deployment_event(events, source_id, "deploy-supersede")
            if any(event.get(key) != decision[key] for key in fields):
                raise SdlcError(f"{source_id} does not match its deploy-supersede audit event.")
            check_supersession_evidence(source, replacements[0], events, before=index)
        except SdlcError as exc:
            errors.append(str(exc))
    return errors


def audit_issues(s: Store) -> list[str]:
    """Decisions must match human or explicitly synthetic audit history."""
    from security_policy import SecurityPolicyError, audit_decisions, read_decision_state

    events = s.history()
    errors = []
    for task in s.tasks:
        assessments = task.get("impact_assessments", [])
        if not isinstance(assessments, list):
            continue
        for assessment in assessments:
            if not isinstance(assessment, dict):
                continue
            if not any(
                event["event"] == "task-impact"
                and event.get("id") == task["id"]
                and event.get("change_request") == assessment.get("change_request")
                and event.get("decision") == assessment.get("decision")
                and event.get("by") == assessment.get("by")
                and event.get("rationale") == assessment.get("rationale")
                and event.get("at") == assessment.get("at")
                for event in events
            ):
                errors.append(
                    f"{task['id']} impact assessment for {assessment.get('change_request')} "
                    "has no matching history.jsonl event."
                )
    ux_events = [event for event in events if event["event"] in (
        "ux-enable", "ux-set-level", "ux-disable",
    )]
    ux = s.project.get("ux")
    if ux != (ux_events[-1].get("configuration") if ux_events else None):
        errors.append("UX gate configuration does not match history.jsonl.")
    if any(not str(event.get("by") or "").strip() for event in ux_events):
        errors.append("UX configuration history has an unnamed decision maker.")
    if ("ux" in s.project) != ("UX" in s.project["gates"]):
        errors.append("UX gate state does not match its configuration.")
    if "ux" in s.project:
        if (
            not isinstance(ux, dict) or ux.get("level") not in UX_LEVELS
            or not isinstance(ux.get("surfaces"), list) or not ux["surfaces"]
            or any(not isinstance(surface, str) or not surface.strip() for surface in ux["surfaces"])
            or len({surface.casefold() for surface in ux["surfaces"]}) != len(ux["surfaces"])
        ):
            errors.append("UX gate configuration requires a valid level and unique non-empty surfaces.")
    synthetic_project = s.project.get("synthetic_fixture") is True
    sample_events = [
        event for event in events
        if event["event"] == "sample-create" and event.get("fixture") == "sdlc-sample-v1"
    ]
    if s.project.get("synthetic_fixture") is not None and not synthetic_project:
        errors.append("Project has an invalid synthetic fixture marker.")
    if synthetic_project and not sample_events:
        errors.append("Project is marked synthetic but history.jsonl has no sample creation event.")
    if sample_events and not synthetic_project:
        errors.append("Sample creation is recorded in history.jsonl but the project is not marked synthetic.")

    for gid in [*GATE_ORDER, *(["UX"] if "UX" in s.project["gates"] else [])]:
        gate = s.project["gates"][gid]
        status = gate["status"]
        if "effective_baseline" in gate:
            if gid != "G1" or status not in ("pending", "rejected"):
                errors.append(f"{gid} has an effective baseline outside a pending G1 re-baseline.")
            elif not isinstance(gate["effective_baseline"], str) or not gate["effective_baseline"]:
                errors.append("G1 has an invalid retained effective baseline.")
            else:
                try:
                    latest = latest_baseline_id(s)
                    latest_request = next(
                        (
                            event for event in reversed(events)
                            if event["event"] == "gate-request" and event.get("gate") == "G1"
                        ),
                        None,
                    )
                    if latest != gate["effective_baseline"]:
                        errors.append("G1 retained effective baseline is not the latest approved snapshot.")
                    if latest_request is None or latest_request.get("effective_baseline") != gate["effective_baseline"]:
                        errors.append("G1 retained effective baseline does not match request history.")
                except SdlcError as exc:
                    errors.append(str(exc))
        synthetic_event = gate_has_synthetic_decision(gid, gate, events)
        if synthetic_event and gate.get("synthetic") is not True:
            errors.append(f"{gid} has a synthetic decision in history.jsonl but is not marked synthetic in state.")
        if "synthetic" in gate and gate.get("synthetic") is not True:
            errors.append(f"{gid} has an invalid synthetic decision marker.")
        if gate.get("synthetic") is True:
            if not synthetic_project:
                errors.append(f"{gid} is marked synthetic outside a synthetic sample project.")
            if status != "approved":
                errors.append(f"{gid} synthetic fixture decision must have approved status.")
            if gate.get("decided_by") != "sample-fixture":
                errors.append(f"{gid} synthetic fixture decision must be attributed to sample-fixture.")
            last_request = max(
                (i for i, event in enumerate(events)
                 if event["event"] == "gate-request" and event.get("gate") == gid),
                default=None,
            )
            if last_request is None:
                errors.append(f"{gid} synthetic decision has no matching fixture request in history.jsonl.")
            else:
                request = events[last_request]
                if request.get("synthetic") is not True or request.get("fixture") != "sdlc-sample-v1":
                    errors.append(f"{gid} synthetic decision request is not identified as fixture data.")
                if request.get("artifact_hashes") != gate.get("artifact_hashes"):
                    errors.append(f"{gid} synthetic decision request does not match its artifact hashes.")
                decision = next((
                    event for event in events[last_request + 1:]
                    if event["event"] == "gate-approve" and event.get("gate") == gid
                    and event.get("by") == "sample-fixture" and event.get("synthetic") is True
                    and event.get("fixture") == "sdlc-sample-v1"
                    and event.get("artifact_hashes") == gate.get("artifact_hashes")
                ), None)
                if decision is None:
                    errors.append(f"{gid} synthetic approval has no matching fixture decision in history.jsonl.")
            continue
        if status not in ("approved", "rejected"):
            continue
        if not str(gate.get("decided_by") or "").strip():
            errors.append(f"{gid} has no approver name.")
        decision = "gate-approve" if status == "approved" else "gate-reject"
        last_request = max(
            (i for i, e in enumerate(events) if e["event"] == "gate-request" and e.get("gate") == gid),
            default=None,
        )
        if last_request is None or not any(
            e["event"] == decision and e.get("gate") == gid and e.get("by") == gate.get("decided_by") and
            e.get("synthetic") is not True and
            all(e.get(key) == gate.get(key) for key in
                ("artifact_hashes", "baseline", "manifest_sha256", "baselined_changes",
                 "requirements_baseline", "autonomy_binding"))
            for e in events[last_request + 1:]
        ):
            errors.append(f"{gid} is {status} but history.jsonl has no matching human decision (state edited by hand?).")
        elif events[last_request].get("artifact_hashes") != gate.get("artifact_hashes"):
            errors.append(f"{gid} artifact hashes do not match its request in history.jsonl.")
        elif gid == "UX" and (
            events[last_request].get("requirements_baseline") != gate.get("requirements_baseline")
            or any(e["event"] == "ux-enable" for e in events[last_request + 1:])
        ):
            errors.append("UX decision does not match the request for the current configuration in history.jsonl.")
    g3 = s.project["gates"]["G3"]
    eligibility_path = autonomy_eligibility_path(s)
    if g3.get("status") == "approved" and (
        (s.root / eligibility_path).exists() or g3.get("autonomy_binding") is not None
    ):
        try:
            reuse_gate_evidence(s, "G3", events)
        except SdlcError as exc:
            errors.append(str(exc))
    requested_deploys = {e.get("id"): e for e in events if e["event"] == "deploy-request"}
    approved_deploys = {e.get("id"): e for e in events if e["event"] == "deploy-approve"}
    for d in s.project["deployments"]:
        baseline_id = d.get("baseline_id")
        if baseline_id is not None and baseline_id not in baseline_events(s):
            errors.append(f"{d['id']} references unknown requirement baseline {baseline_id}.")
        request = requested_deploys.get(d["id"])
        if request is None or request.get("baseline_id") != baseline_id:
            errors.append(f"{d['id']} requirement baseline does not match its deploy-request audit event.")
        if d["status"] == "requested":
            continue
        if not str(d.get("approved_by") or "").strip():
            errors.append(f"{d['id']} has no approver name.")
        approval = approved_deploys.get(d["id"])
        if approval is None or approval.get("by") != d.get("approved_by"):
            errors.append(f"{d['id']} is {d['status']} but history.jsonl has no matching human deploy approval.")
    errors.extend(supersession_audit_issues(s.project["deployments"], events))
    errors.extend(missing_change_records(s, events))
    for cr in s.change_requests:
        errors.extend(cr_audit_issues(cr, events, s))
        recorded = next((e.get("baseline") for e in events if e["event"] == "gate-approve"
                         and e.get("gate") == "G1" and cr["id"] in e.get("baselined_changes", [])), None)
        if (cr["status"] == "baselined") != (recorded is not None) or cr.get("baseline") != recorded:
            errors.append(f"{cr['id']} does not match G1 baseline history.")
    for requirement in s.requirements:
        req_id = requirement["id"]
        entries = [
            {key: event[key] for key in ("revision", "cr", "at", "changes")}
            for event in events
            if event["event"] in (
                "req-add", "req-update", "req-maturity", "req-owner", "req-endorse"
            ) and event.get("id") == req_id and "revision" in event
        ]
        if requirement.get("history", []) != entries or (
            entries and requirement.get("revision") != entries[-1]["revision"]
        ):
            errors.append(f"{req_id} revision history does not match history.jsonl.")
    try:
        decision_state = read_decision_state(s.dir / "security-decisions.json")
    except SecurityPolicyError as exc:
        errors.append(f"security decision state is invalid: {exc}")
    else:
        errors.extend(audit_decisions(decision_state, events))
    return errors


def verification_registry_path(s: Store) -> Path:
    path = s.dir / VERIFICATION_FILENAME
    if path.is_symlink() or path.resolve() != path:
        raise SdlcError(f"{VERIFICATION_FILENAME} must not redirect to another path.")
    return path


def verification_cwd(s: Store, value: object) -> str:
    relative = "." if value == "." else validate_repo_relative_path(s.root, value, "verification cwd")
    if not (s.root / relative).is_dir():
        raise SdlcError(f"Verification cwd is not a directory: {relative}")
    return relative


def verification_entry(s: Store, entry: object) -> dict:
    if not isinstance(entry, dict) or set(entry).difference(
        ("name", "kind", "cwd", "timeout_seconds", "platforms", "environment", "effects")
    ):
        raise SdlcError("Each verification command must be an object with supported fields.")
    name = entry.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name):
        raise SdlcError("Verification command names must use lowercase letters, digits, hyphens or underscores.")
    if entry.get("kind") not in ("build", "test", "lint"):
        raise SdlcError(f"{name}: verification kind must be build, test or lint.")
    timeout = entry.get("timeout_seconds")
    if type(timeout) is not int or not 1 <= timeout <= 3600:
        raise SdlcError(f"{name}: timeout must be an integer from 1 to 3600 seconds.")
    platforms = entry.get("platforms")
    if not isinstance(platforms, dict) or not platforms or set(platforms).difference(VERIFICATION_PLATFORMS):
        raise SdlcError(f"{name}: provide argv for one or more of {', '.join(VERIFICATION_PLATFORMS)}.")
    for platform, variant in platforms.items():
        argv = variant.get("argv") if isinstance(variant, dict) and set(variant) == {"argv"} else None
        if (not isinstance(argv, list) or not argv
                or any(not isinstance(arg, str) or "\0" in arg for arg in argv)
                or not argv[0].strip()):
            raise SdlcError(f"{name}: {platform} argv must be a non-empty array of strings with an executable.")
    environment = entry.get("environment")
    if not isinstance(environment, list) or any(
        not isinstance(var, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", var) for var in environment
    ):
        raise SdlcError(f"{name}: environment must be an array of variable names, not values.")
    effects = entry.get("effects", ["unknown"])
    if not isinstance(effects, list) or any(effect not in VERIFICATION_EFFECTS for effect in effects):
        raise SdlcError(f"{name}: effects must be an array drawn from {', '.join(VERIFICATION_EFFECTS)}.")
    return {**entry, "cwd": verification_cwd(s, entry.get("cwd")), "effects": effects}


def load_verification_commands(s: Store) -> list[dict]:
    path = verification_registry_path(s)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {VERIFICATION_FILENAME}: {exc}") from exc
    if (not isinstance(data, dict) or set(data) != {"version", "commands"}
            or type(data["version"]) is not int or data["version"] != 1
            or not isinstance(data["commands"], list)):
        raise SdlcError(f"{VERIFICATION_FILENAME} must contain version 1 and a commands array.")
    entries = [verification_entry(s, raw) for raw in data["commands"]]
    if len({entry["name"] for entry in entries}) != len(entries):
        raise SdlcError("Verification command names must be unique.")
    return entries


def select_verification_command(s: Store, name: str) -> dict:
    entry = next((entry for entry in load_verification_commands(s) if entry["name"] == name), None)
    if entry is None:
        raise SdlcError(f"Unknown verification command: {name}")
    platform = "windows" if sys.platform == "win32" else sys.platform
    variant = entry["platforms"].get(platform)
    if variant is None:
        raise SdlcError(f"{name}: no verification command configured for {platform}.")
    config = {
        "repository": str(s.root),
        "name": name,
        "kind": entry["kind"],
        "argv": variant["argv"],
        "platform": platform,
        "cwd": entry["cwd"],
        "resolved_cwd": str((s.root / entry["cwd"]).resolve()),
        "timeout_seconds": entry["timeout_seconds"],
        "environment": entry["environment"],
        "effects": entry["effects"],
    }
    fingerprint = hashlib.sha256(json.dumps(config, sort_keys=True).encode("utf-8")).hexdigest()
    return {**config, "fingerprint": fingerprint}


class VerificationIsolationUnavailable(Exception):
    pass


def _verification_history_snapshot(path: Path) -> bytes:
    retained = []
    ignored_events = {"autonomy-owner-decision", "autonomy-grant-use", "verification-run"}
    try:
        with path.open(encoding="utf-8") as source:
            for line in source:
                event = json.loads(line)
                if not isinstance(event, dict):
                    raise ValueError("history entry is not an object")
                if event.get("event") not in ignored_events:
                    retained.append(json.dumps(event, sort_keys=True, separators=(",", ":")))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot fingerprint verification inputs: invalid tracker history ({exc}).") from exc
    return ("\n".join(retained) + ("\n" if retained else "")).encode("utf-8")


def verification_tree_fingerprint(
    root: Path, repository: bool = False, candidate_inputs: bool = False
) -> str:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise SdlcError("Verification input root is not a directory.")
    digest = hashlib.sha256()
    digest.update(os.path.normcase(str(root)).encode("utf-8"))
    input_count = 0
    total_bytes = 0
    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        relative_directory = current_path.relative_to(root)
        retained_directories = []
        for name in sorted(directories):
            directory_path = current_path / name
            if (
                name == ".git"
                or (candidate_inputs and relative_directory == Path(".") and name == ".sdlc")
                or (repository and relative_directory == Path(".sdlc") and name == "cache")
            ):
                continue
            metadata = directory_path.lstat()
            if (
                stat.S_ISLNK(metadata.st_mode)
                or getattr(metadata, "st_file_attributes", 0) & 0x400
            ):
                raise SdlcError("Verification inputs contain a link or reparse point.")
            if not stat.S_ISDIR(metadata.st_mode):
                raise SdlcError("Verification inputs contain a non-directory path component.")
            input_count += 1
            if input_count > VERIFICATION_INPUT_MAX_FILES:
                raise SdlcError("Verification input inventory exceeds the entry-count limit.")
            retained_directories.append(name)
            digest.update(b"D\0")
            digest.update(directory_path.relative_to(root).as_posix().encode("utf-8"))
            digest.update(b"\0")
        directories[:] = retained_directories

        for name in sorted(filenames):
            path = current_path / name
            relative_path = path.relative_to(root)
            if candidate_inputs and relative_path in (Path(".git"), Path(".sdlc")):
                continue
            if repository and relative_path == Path(".sdlc") / AUTONOMY_FILENAME:
                continue
            metadata = path.lstat()
            if (
                stat.S_ISLNK(metadata.st_mode)
                or getattr(metadata, "st_file_attributes", 0) & 0x400
                or not stat.S_ISREG(metadata.st_mode)
            ):
                raise SdlcError("Verification inputs contain a link, reparse point or special file.")
            input_count += 1
            if input_count > VERIFICATION_INPUT_MAX_FILES:
                raise SdlcError("Verification input inventory exceeds the entry-count limit.")
            relative_text = relative_path.as_posix()
            if repository and relative_path == Path(".sdlc") / "history.jsonl":
                content = _verification_history_snapshot(path)
                total_bytes += len(content)
                if total_bytes > VERIFICATION_INPUT_MAX_BYTES:
                    raise SdlcError("Verification input inventory exceeds the size limit.")
                content_hash = hashlib.sha256(content).digest()
                content_size = len(content)
            else:
                content_digest = hashlib.sha256()
                content_size = 0
                with path.open("rb") as source:
                    while True:
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        content_size += len(chunk)
                        total_bytes += len(chunk)
                        if total_bytes > VERIFICATION_INPUT_MAX_BYTES:
                            raise SdlcError("Verification input inventory exceeds the size limit.")
                        content_digest.update(chunk)
                content_hash = content_digest.digest()
            digest.update(b"F\0")
            digest.update(relative_text.encode("utf-8"))
            digest.update(b"\0")
            digest.update(str(content_size).encode("ascii"))
            digest.update(b"\0")
            digest.update(content_hash)
    return digest.hexdigest()


def verification_candidate_revision(root: Path) -> str | None:
    root = root.resolve(strict=True)
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--verify", "HEAD"],
            cwd=root, capture_output=True, text=True, timeout=5, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    revision = (result.stdout or "").strip().lower()
    if not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision):
        raise SdlcError("Git returned an invalid candidate revision.")
    return revision


def verification_candidate_binding(s: Store) -> tuple[str | None, str]:
    return (
        verification_candidate_revision(s.root),
        verification_tree_fingerprint(s.root, repository=True, candidate_inputs=True),
    )


def verification_result_freshness(s: Store, evidence: dict) -> str:
    result = evidence.get("result")
    if result == "stale-input":
        return "stale"
    if result != "passed":
        return "failed"
    stage = evidence.get("stage", "focused")
    if stage == "focused":
        return "focused"
    if stage != "release":
        return "unsupported"
    revision = evidence.get("candidate_revision")
    input_fingerprint = evidence.get("relevant_input_fingerprint")
    if (
        not isinstance(revision, str)
        or not re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", revision)
        or not isinstance(input_fingerprint, str)
        or not re.fullmatch(r"[0-9a-f]{64}", input_fingerprint)
    ):
        return "unsupported"
    try:
        command = select_verification_command(s, evidence.get("name", ""))
    except SdlcError:
        return "stale"
    if command["fingerprint"] != evidence.get("fingerprint"):
        return "stale"
    try:
        candidate_revision, input_fingerprint = verification_candidate_binding(s)
    except (OSError, SdlcError):
        return "unsupported"
    if candidate_revision is None:
        return "unsupported"
    if (
        candidate_revision != revision
        or input_fingerprint != evidence["relevant_input_fingerprint"]
    ):
        return "stale"
    return "current"


def verification_executable(command: dict) -> Path:
    argv = command["argv"]
    executable = argv[0]
    path = Path(executable)
    cwd = Path(command["resolved_cwd"])
    if path.drive or path.parent != Path(".") or executable.startswith((".", "\\")):
        if not path.is_absolute():
            path = cwd / path
        resolved = path.resolve()
    else:
        found = shutil.which(executable, path=os.environ.get("PATH", os.defpath))
        if not found:
            raise SdlcError("Verification executable is not available on the current PATH.")
        resolved = Path(found).resolve()
    if resolved.suffix.lower() not in (".exe", ".com") or not resolved.is_file():
        raise SdlcError("Reusable Windows verification requires an existing native .exe or .com executable.")
    return resolved


def verification_input_fingerprint(s: Store, command: dict) -> str:
    if sys.platform != "win32" or command["platform"] != "windows":
        raise SdlcError("Reusable verification fingerprints require the Windows Sandbox backend.")
    sandbox_executable = shutil.which("WindowsSandbox.exe")
    if not sandbox_executable:
        raise SdlcError("Windows Sandbox is unavailable; configured commands require per-run consent.")
    executable = verification_executable(command)
    repository_fingerprint = verification_tree_fingerprint(s.root, repository=True)
    root = s.root.resolve(strict=True)
    windows_root = Path(os.environ.get("WINDIR", r"C:\Windows")).resolve()
    runtime_roots = []
    if not executable.is_relative_to(root) and not executable.is_relative_to(windows_root):
        runtime_roots.append(executable.parent)
    if executable == Path(sys.executable).resolve():
        base_prefix = Path(sys.base_prefix).resolve()
        if base_prefix != executable.parent and executable.parent.is_relative_to(base_prefix):
            runtime_roots = [base_prefix] if runtime_roots else []
        elif base_prefix != executable.parent and runtime_roots:
            runtime_roots.append(base_prefix)
    runtime_fingerprints = [
        {
            "root": os.path.normcase(str(root.resolve(strict=True))),
            "fingerprint": verification_tree_fingerprint(root),
        }
        for root in sorted(set(runtime_roots), key=lambda item: os.path.normcase(str(item)))
    ]
    try:
        windows_version = tuple(sys.getwindowsversion()) if sys.platform == "win32" else ()
    except AttributeError:
        windows_version = ()
    payload = {
        "command": command["fingerprint"],
        "repository": repository_fingerprint,
        "executable": os.path.normcase(str(executable)),
        "sandbox": _verification_file_fingerprint(Path(sandbox_executable)),
        "runtime": runtime_fingerprints,
        "windows_version": windows_version,
        "sandbox_policy": 1,
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _verification_file_fingerprint(path: Path) -> str:
    metadata = path.lstat()
    if (
        stat.S_ISLNK(metadata.st_mode)
        or getattr(metadata, "st_file_attributes", 0) & 0x400
        or not stat.S_ISREG(metadata.st_mode)
    ):
        raise SdlcError("Verification executable or sandbox is not a regular file.")
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as source:
        while True:
            chunk = source.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > VERIFICATION_INPUT_MAX_BYTES:
                raise SdlcError("Verification executable exceeds the fingerprint size limit.")
            digest.update(chunk)
    return digest.hexdigest()


def verification_command_for_fingerprint(s: Store, fingerprint: str) -> dict:
    for entry in load_verification_commands(s):
        try:
            command = select_verification_command(s, entry["name"])
        except SdlcError:
            continue
        if command["fingerprint"] == fingerprint:
            return command
    raise SdlcError(
        "Command fingerprint does not match a configured command on this platform; "
        "run `verify fingerprint <name>` and review the result."
    )


def _verification_copy_ignore(directory: str, names: list[str]) -> list[str]:
    path = Path(directory)
    ignored = {name for name in names if name == ".git"}
    if path.name == ".sdlc":
        ignored.update(name for name in names if name in {"cache", AUTONOMY_FILENAME})
    return sorted(ignored)


def _verification_history_for_sandbox(path: Path) -> None:
    path.write_bytes(_verification_history_snapshot(path))


def windows_sandbox_reason(s: Store, command: dict) -> str | None:
    if sys.platform != "win32":
        return "Windows Sandbox is only supported on Windows."
    if not shutil.which("WindowsSandbox.exe"):
        return "Windows Sandbox is not installed or is not available on PATH."
    if command["effects"]:
        return "Commands with declared or unknown effects still require per-run authorization."
    if command["environment"]:
        return "Commands that depend on host environment variables cannot reuse a verification grant."
    try:
        executable = verification_executable(command)
        root = s.root.resolve(strict=True)
        if executable.is_relative_to(root):
            return None
        windows_root = Path(os.environ.get("WINDIR", r"C:\Windows")).resolve()
        if executable.is_relative_to(windows_root):
            return None
        program_roots = [
            Path(value).resolve()
            for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
            if (value := os.environ.get(key))
        ]
        if not any(executable.is_relative_to(program_root) for program_root in program_roots):
            return "The executable is outside the repository and protected Windows program directories."
        profile_roots = [
            Path(value).resolve()
            for key in ("USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP")
            if (value := os.environ.get(key))
        ]
        if any(executable.is_relative_to(profile_root) for profile_root in profile_roots):
            return "The executable is within a user or temporary directory."
        if executable == Path(sys.executable).resolve():
            base_prefix = Path(sys.base_prefix).resolve()
            if base_prefix != executable.parent:
                if not executable.parent.is_relative_to(base_prefix):
                    return "The Python runtime is split across directories that cannot be safely mapped."
                if (
                    not any(base_prefix.is_relative_to(program_root) for program_root in program_roots)
                    or any(base_prefix.is_relative_to(profile_root) for profile_root in profile_roots)
                ):
                    return "The Python runtime dependencies are outside protected Windows program directories."
    except (OSError, SdlcError, ValueError):
        return "The executable or repository path cannot be safely resolved."
    return None


def verification_grant_reason(
    s: Store, grant_id: str, session_id: str, command: dict, input_fingerprint: str
) -> str | None:
    state = load_autonomy(s)
    if state["profile"] == "assisted":
        return "The current autonomy profile does not permit verification grant use."
    grant = next((item for item in state["grants"] if item["id"] == grant_id), None)
    if grant is None or grant["kind"] != "verification":
        return "No active verification grant matches the selected ID."
    status = autonomy_grant_status(grant, autonomy_utc(now()))
    if status != "recorded":
        return f"The verification grant is {status}."
    scope = grant["scope"]
    worktree = hashlib.sha256(os.path.normcase(str(s.root)).encode("utf-8")).hexdigest()
    if scope["session"] != session_id:
        return "The verification grant belongs to a different work session."
    if scope["worktree"] != worktree:
        return "The verification grant belongs to a different repository worktree."
    if scope["command"] != command["fingerprint"]:
        return "The configured verification command changed after the grant was issued."
    if scope["inputs"] != input_fingerprint:
        return "Trusted verification inputs changed after the grant was issued."
    if command["effects"]:
        return "Commands with declared or unknown effects require per-run authorization."
    return None


def _windows_sandbox_executable_mapping(s: Store, command: dict) -> tuple[str, str | None]:
    executable = verification_executable(command)
    root = s.root.resolve(strict=True)
    if executable.is_relative_to(root):
        guest_root = PureWindowsPath(r"C:\SdlcWork\repo")
        guest_path = guest_root.joinpath(*executable.relative_to(root).parts)
        return str(guest_path), None
    windows_root = Path(os.environ.get("WINDIR", r"C:\Windows")).resolve()
    if executable.is_relative_to(windows_root):
        return str(executable), None
    program_roots = [
        Path(value).resolve()
        for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
        if (value := os.environ.get(key))
    ]
    if not any(executable.is_relative_to(program_root) for program_root in program_roots):
        raise VerificationIsolationUnavailable(
            "The executable runtime cannot be mapped without exposing a user directory."
        )
    runtime_root = executable.parent
    if executable == Path(sys.executable).resolve():
        base_prefix = Path(sys.base_prefix).resolve()
        if base_prefix != executable.parent:
            if not executable.parent.is_relative_to(base_prefix):
                raise VerificationIsolationUnavailable(
                    "The Python runtime is split across directories that cannot be safely mapped."
                )
            program_roots = [
                Path(value).resolve()
                for key in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432")
                if (value := os.environ.get(key))
            ]
            profile_roots = [
                Path(value).resolve()
                for key in ("USERPROFILE", "APPDATA", "LOCALAPPDATA", "TEMP", "TMP")
                if (value := os.environ.get(key))
            ]
            if (
                not any(base_prefix.is_relative_to(program_root) for program_root in program_roots)
                or any(base_prefix.is_relative_to(profile_root) for profile_root in profile_roots)
            ):
                raise VerificationIsolationUnavailable(
                    "The Python runtime dependencies cannot be mapped without exposing a user directory."
                )
            runtime_root = base_prefix
    return str(executable), str(runtime_root)


def run_windows_sandbox(
    s: Store, command: dict, grant_id: str, session_id: str, input_fingerprint: str
) -> tuple[str, int | None, int]:
    reason = windows_sandbox_reason(s, command)
    if reason:
        raise VerificationIsolationUnavailable(reason)
    sandbox_executable = shutil.which("WindowsSandbox.exe")
    if not sandbox_executable:
        raise VerificationIsolationUnavailable("Windows Sandbox executable was not found.")
    try:
        current_fingerprint = verification_input_fingerprint(s, command)
    except (OSError, SdlcError) as exc:
        raise VerificationIsolationUnavailable(
            f"Trusted verification inputs cannot be fingerprinted: {exc}"
        ) from exc
    if current_fingerprint != input_fingerprint:
        raise VerificationIsolationUnavailable("Trusted verification inputs changed before staging.")
    guest_executable, runtime_folder = _windows_sandbox_executable_mapping(s, command)
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="sdlc-verify-") as temporary:
        temporary_root = Path(temporary)
        control = temporary_root / "control"
        repo_copy = temporary_root / "repository"
        scratch = temporary_root / "scratch"
        control.mkdir()
        scratch.mkdir()
        try:
            shutil.copytree(s.root, repo_copy, ignore=_verification_copy_ignore)
            history_copy = repo_copy / STATE_DIR / "history.jsonl"
            if history_copy.is_file():
                _verification_history_for_sandbox(history_copy)
        except (OSError, SdlcError) as exc:
            raise VerificationIsolationUnavailable(
                f"Could not stage a safe verification workspace: {exc}"
            ) from exc
        try:
            staged_fingerprint = verification_input_fingerprint(s, command)
        except (OSError, SdlcError) as exc:
            raise VerificationIsolationUnavailable(
                f"Trusted verification inputs changed or became unavailable while staging: {exc}"
            ) from exc
        if staged_fingerprint != input_fingerprint:
            raise VerificationIsolationUnavailable("Trusted verification inputs changed while staging.")
        if select_verification_command(s, command["name"]) != command:
            raise VerificationIsolationUnavailable("Verification configuration changed while staging.")
        grant_reason = verification_grant_reason(
            s, grant_id, session_id, command, input_fingerprint
        )
        if grant_reason:
            raise VerificationIsolationUnavailable(grant_reason)

        guest_root = PureWindowsPath(r"C:\SdlcWork\repo")
        guest_cwd = guest_root.joinpath(*Path(command["cwd"]).parts)
        rewritten_arguments = []
        host_root = str(s.root.resolve())
        for argument in command["argv"][1:]:
            rewritten_arguments.append(
                re.sub(
                    re.escape(host_root), lambda _match: str(guest_root),
                    argument, flags=re.IGNORECASE,
                )
            )
        argument_line = subprocess.list2cmdline(rewritten_arguments)
        nonce = uuid.uuid4().hex
        specification = {
            "executable": guest_executable,
            "arguments": argument_line,
            "cwd": str(guest_cwd),
            "timeout_ms": command["timeout_seconds"] * 1000,
            "nonce": nonce,
        }
        (control / "spec.json").write_text(
            json.dumps(specification, separators=(",", ":")), encoding="utf-8"
        )
        runner_script = r"""
$ErrorActionPreference = 'Stop'
$spec = Get-Content -LiteralPath 'C:\SdlcControl\spec.json' -Raw | ConvertFrom-Json
$process = $null
$exitCode = 125
$timedOut = $false
try {
    Set-Location -LiteralPath $spec.cwd
    $startInfo = New-Object System.Diagnostics.ProcessStartInfo
    $startInfo.FileName = [string]$spec.executable
    $startInfo.Arguments = [string]$spec.arguments
    $startInfo.WorkingDirectory = [string]$spec.cwd
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.EnvironmentVariables['TEMP'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['TMP'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['USERPROFILE'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['HOME'] = 'C:\SdlcScratch'
    $startInfo.EnvironmentVariables['PYTHONDONTWRITEBYTECODE'] = '1'
    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $startInfo
    if (-not $process.Start()) { throw 'Could not start configured verification.' }
    $stdoutDrain = $process.StandardOutput.BaseStream.CopyToAsync([System.IO.Stream]::Null)
    $stderrDrain = $process.StandardError.BaseStream.CopyToAsync([System.IO.Stream]::Null)
    if (-not $process.WaitForExit([int]$spec.timeout_ms)) {
        $timedOut = $true
        $process.Kill()
        $process.WaitForExit()
        $exitCode = 124
    } else {
        $process.WaitForExit()
        $stdoutDrain.Wait()
        $stderrDrain.Wait()
        $exitCode = $process.ExitCode
    }
} catch {
    $exitCode = 125
}
$record = @{ nonce = [string]$spec.nonce; exit_code = [int]$exitCode; timed_out = [bool]$timedOut }
$json = ConvertTo-Json -InputObject $record -Compress
[System.IO.File]::WriteAllText('C:\SdlcControl\result.json', $json, [System.Text.Encoding]::UTF8)
Start-Process -FilePath "$env:WINDIR\System32\shutdown.exe" -ArgumentList @('/s', '/t', '0') -WindowStyle Hidden
"""
        (control / "runner.ps1").write_text(runner_script.strip() + "\n", encoding="utf-8")

        configuration = ET.Element("Configuration")
        ET.SubElement(configuration, "Networking").text = "Disable"
        ET.SubElement(configuration, "ClipboardRedirection").text = "Disable"
        ET.SubElement(configuration, "PrinterRedirection").text = "Disable"
        mapped_folders = ET.SubElement(configuration, "MappedFolders")
        control_mapping = ET.SubElement(mapped_folders, "MappedFolder")
        ET.SubElement(control_mapping, "HostFolder").text = str(control)
        ET.SubElement(control_mapping, "SandboxFolder").text = r"C:\SdlcControl"
        ET.SubElement(control_mapping, "ReadOnly").text = "false"
        repository_mapping = ET.SubElement(mapped_folders, "MappedFolder")
        ET.SubElement(repository_mapping, "HostFolder").text = str(repo_copy)
        ET.SubElement(repository_mapping, "SandboxFolder").text = r"C:\SdlcWork\repo"
        ET.SubElement(repository_mapping, "ReadOnly").text = "true"
        scratch_mapping = ET.SubElement(mapped_folders, "MappedFolder")
        ET.SubElement(scratch_mapping, "HostFolder").text = str(scratch)
        ET.SubElement(scratch_mapping, "SandboxFolder").text = r"C:\SdlcScratch"
        ET.SubElement(scratch_mapping, "ReadOnly").text = "false"
        if runtime_folder:
            runtime_mapping = ET.SubElement(mapped_folders, "MappedFolder")
            ET.SubElement(runtime_mapping, "HostFolder").text = runtime_folder
            ET.SubElement(runtime_mapping, "SandboxFolder").text = runtime_folder
            ET.SubElement(runtime_mapping, "ReadOnly").text = "true"
        logon = ET.SubElement(configuration, "LogonCommand")
        ET.SubElement(logon, "Command").text = (
            r"powershell.exe -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass "
            r"-File C:\SdlcControl\runner.ps1"
        )
        config_path = temporary_root / "verification.wsb"
        ET.ElementTree(configuration).write(config_path, encoding="utf-8", xml_declaration=True)

        try:
            process = subprocess.Popen(
                [sandbox_executable, str(config_path)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                shell=False,
            )
        except OSError as exc:
            raise VerificationIsolationUnavailable(
                f"Windows Sandbox could not be started (OS error {exc.errno})."
            ) from exc

        result_path = control / "result.json"
        deadline = time.monotonic() + command["timeout_seconds"] + 90
        while time.monotonic() < deadline and not result_path.is_file():
            if process.poll() is not None:
                break
            time.sleep(0.1)
        if not result_path.is_file():
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
            if time.monotonic() >= deadline:
                return "timed-out", None, round((time.monotonic() - started) * 1000)
            raise VerificationIsolationUnavailable("Windows Sandbox exited without a verification result.")
        try:
            result = json.loads(result_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise VerificationIsolationUnavailable("Windows Sandbox returned an invalid result.") from exc
        if (
            not isinstance(result, dict)
            or result.get("nonce") != nonce
            or type(result.get("exit_code")) is not int
            or type(result.get("timed_out")) is not bool
        ):
            raise VerificationIsolationUnavailable("Windows Sandbox returned an unverified result.")
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        try:
            current_fingerprint = verification_input_fingerprint(s, command)
        except (OSError, SdlcError):
            return "stale-input", None, round((time.monotonic() - started) * 1000)
        if current_fingerprint != input_fingerprint:
            return "stale-input", None, round((time.monotonic() - started) * 1000)
        if result["timed_out"]:
            return "timed-out", None, round((time.monotonic() - started) * 1000)
        status = "passed" if result["exit_code"] == 0 else "failed"
        return status, result["exit_code"], round((time.monotonic() - started) * 1000)


def authorize_verification_command(s: Store, name: str, authorized: set[str]) -> dict:
    command = select_verification_command(s, name)
    fingerprint = command["fingerprint"]
    if fingerprint not in authorized or command["effects"]:
        print(json.dumps(command, indent=2))
        if command["effects"]:
            print("Fresh authorization is required for the displayed effects and scope.")
        confirm_human(f"RUN {name} {fingerprint}")
        if select_verification_command(s, name) != command:
            raise SdlcError("Verification configuration changed during authorization; review it again.")
        authorized.add(fingerprint)
    return command


def record_verification_result(
    s: Store, command: dict, result: str, exit_code: int | None, duration_ms: int,
    grant: dict | None = None, input_fingerprint: str | None = None,
    task_id: str | None = None, stage: str = "focused",
    candidate_revision: str | None = None,
    relevant_input_fingerprint: str | None = None,
) -> dict:
    evidence = {
        key: command[key] for key in ("name", "fingerprint", "cwd", "platform")
    }
    evidence.update(
        result=result, exit_code=exit_code, duration_ms=duration_ms,
        stage=stage, candidate_revision=candidate_revision,
        relevant_input_fingerprint=relevant_input_fingerprint,
    )
    freshness = verification_result_freshness(s, evidence)
    if stage == "release" and result == "passed" and freshness != "current":
        result = "stale-input"
        evidence["result"] = result
        freshness = "stale"
    evidence["freshness"] = freshness
    if task_id is not None:
        evidence["task_id"] = task_id
    if grant is not None:
        evidence.update(
            grant_id=grant["id"], input_fingerprint=input_fingerprint,
            isolation="windows-sandbox",
        )
    s.log("verification-run", **evidence)
    if grant is not None:
        s.log(
            "autonomy-grant-use", grant_id=grant["id"],
            outcome="applied" if result == "passed" else "failed",
            command_sha256=command["fingerprint"], input_sha256=input_fingerprint,
            runner="windows-sandbox", result=result, exit_code=exit_code,
        )
    if result != "passed" and task_id is not None:
        try:
            batch_state = load_batch_state(s)
        except SdlcError:
            raise
        active_batch = next(
            (
                batch for batch in batch_state["batches"]
                if batch["status"] == "running" and batch["active_task_id"] == task_id
            ),
            None,
        )
        if active_batch is not None:
            stop_task_batch(
                s,
                batch_state,
                active_batch,
                f"verification {command['name']} for {task_id} returned {result}.",
            )
    print(json.dumps(evidence, indent=2))
    if result == "stale-input":
        if stage == "release":
            print(
                "Release verification became stale because the command or candidate binding "
                "changed; rerun against the current candidate."
            )
        else:
            print(
                "Trusted inputs changed during isolated execution; this result is not verified. "
                "Rerun without --grant for per-run authorization."
            )
    elif stage == "focused" and (
        candidate_revision is None or relevant_input_fingerprint is None
    ):
        print(
            "Focused verification ran without a complete candidate binding and cannot "
            "serve as release regression evidence."
        )
    return evidence


def run_named_verification(
    s: Store, name: str, grant_id: str | None, session: str | None,
    task_id: str | None = None, stage: str = "focused",
) -> dict:
    if stage not in ("focused", "release"):
        raise SdlcError("Verification stage must be focused or release.")
    if session and not grant_id:
        raise SdlcError("A work-session ID may be supplied only with --grant.")
    if grant_id and not session:
        raise SdlcError("--session is required when using a verification grant.")
    if grant_id and session:
        command = select_verification_command(s, name)
        isolation_reason = windows_sandbox_reason(s, command)
        input_fingerprint = None
        grant = None
        reason = isolation_reason
        if reason is None:
            try:
                input_fingerprint = verification_input_fingerprint(s, command)
            except (OSError, SdlcError) as exc:
                reason = f"Trusted input verification is unavailable: {exc}"
        if reason is None:
            if input_fingerprint is None:
                raise SdlcError("Verification grant use requires a trusted input fingerprint.")
            reason = verification_grant_reason(
                s, grant_id, session, command, input_fingerprint
            )
            if reason is None:
                state = load_autonomy(s)
                grant = next(item for item in state["grants"] if item["id"] == grant_id)
                try:
                    candidate_revision, relevant_input_fingerprint = verification_candidate_binding(s)
                except (OSError, SdlcError) as exc:
                    if stage == "release":
                        raise SdlcError(
                            f"Release verification requires readable candidate inputs: {exc}"
                        ) from exc
                    candidate_revision, relevant_input_fingerprint = None, None
                if stage == "release" and candidate_revision is None:
                    raise SdlcError(
                        "Release verification requires a Git candidate revision; "
                        "focused verification remains available."
                    )
                try:
                    result, exit_code, duration_ms = run_windows_sandbox(
                        s, command, grant_id, session, input_fingerprint
                    )
                except VerificationIsolationUnavailable as exc:
                    reason = str(exc)
                else:
                    return record_verification_result(
                        s, command, result, exit_code, duration_ms, grant, input_fingerprint,
                        task_id, stage, candidate_revision, relevant_input_fingerprint,
                    )
        if re.fullmatch(r"AG-\d{3}", grant_id):
            s.log(
                "autonomy-grant-use", grant_id=grant_id, outcome="review-required",
                command_sha256=command["fingerprint"],
                input_sha256=input_fingerprint if input_fingerprint else None,
                reason_code="verification-grant-not-applicable",
            )
        print(f"Verification grant not applied: {reason} Per-run authorization is required.")
        command = authorize_verification_command(s, name, set())
    else:
        command = authorize_verification_command(s, name, set())

    cwd = Path(command["resolved_cwd"])
    if cwd != cwd.resolve() or not cwd.is_relative_to(s.root):
        raise SdlcError("Verification working directory changed after authorization.")
    try:
        candidate_revision, relevant_input_fingerprint = verification_candidate_binding(s)
    except (OSError, SdlcError) as exc:
        if stage == "release":
            raise SdlcError(
                f"Release verification requires readable candidate inputs: {exc}"
            ) from exc
        candidate_revision, relevant_input_fingerprint = None, None
    if stage == "release" and candidate_revision is None:
        raise SdlcError(
            "Release verification requires a Git candidate revision; "
            "focused verification remains available."
        )
    environment = {
        key: os.environ[key] for key in ("PATH", "SYSTEMROOT", *command["environment"])
        if key in os.environ
    }
    argv = command["argv"]
    executable = argv[0]
    if command["platform"] == "windows":
        # Windows can dispatch batch files through a shell even when shell=False.
        path = Path(executable)
        if path.drive or path.parent != Path(".") or executable.startswith((".", "\\")):
            executable = str((cwd / path).resolve())
        else:
            executable = shutil.which(executable, path=environment.get("PATH", os.defpath)) or ""
        if not executable or Path(executable).suffix.lower() not in (".exe", ".com"):
            raise SdlcError("On Windows, verification requires a native executable (.exe or .com), not a batch file.")
    started = time.monotonic()
    exit_code = None
    try:
        completed = subprocess.run(
            argv, executable=executable, cwd=cwd, env=environment, shell=False, check=False,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=command["timeout_seconds"],
        )
        exit_code = completed.returncode
        result = "passed" if exit_code == 0 else "failed"
    except subprocess.TimeoutExpired:
        result = "timed-out"
    except OSError as exc:
        result = "launch-failed"
        print(f"Cannot start verification command (OS error {exc.errno}). Check the executable and cwd.",
              file=sys.stderr)
    return record_verification_result(
        s, command, result, exit_code, round((time.monotonic() - started) * 1000),
        task_id=task_id, stage=stage, candidate_revision=candidate_revision,
        relevant_input_fingerprint=relevant_input_fingerprint,
    )


def cmd_verification_run(args) -> int:
    s = open_store(args)
    active_batches = [
        batch for batch in load_batch_state(s)["batches"]
        if batch["status"] == "running" and batch["active_task_id"] is not None
    ]
    if args.stage == "release" and (active_batches or args.task is not None):
        raise SdlcError(
            "Release-stage verification must run outside an active batch and cannot be "
            "linked to an in-progress task."
        )
    if active_batches and args.task is None:
        raise SdlcError(
            "A verification run during an active batch must identify its task with --task."
        )
    if args.task is not None:
        task = s.find(s.tasks, args.task, "task")
        if task["status"] != "in-progress":
            raise SdlcError(f"Verification can be linked only to an in-progress task; {task['id']} is {task['status']}.")
        if active_batches and all(batch["active_task_id"] != task["id"] for batch in active_batches):
            raise SdlcError(f"{task['id']} is not the active task in the current batch.")
    evidence = run_named_verification(
        s, args.name, args.grant_id, args.session,
        task["id"] if args.task is not None else None,
        args.stage,
    )
    return 0 if evidence["result"] == "passed" else 1


def cmd_verification_registry(args) -> int:
    s = open_store(args)
    entries = load_verification_commands(s)
    if args.action == "fingerprint":
        command = select_verification_command(s, args.name)
        reason = windows_sandbox_reason(s, command)
        if reason:
            raise SdlcError(
                f"Reusable verification is unavailable: {reason} Continue with per-run consent."
            )
        print(json.dumps({
            "name": command["name"],
            "command_fingerprint": command["fingerprint"],
            "input_fingerprint": verification_input_fingerprint(s, command),
            "runner": "windows-sandbox",
        }, indent=2))
        return 0
    if args.action == "list":
        print(json.dumps({"version": 1, "commands": entries}, indent=2))
        return 0
    if args.action == "add":
        platforms = {}
        for platform, encoded in args.argv:
            if platform in platforms:
                raise SdlcError(f"Duplicate verification platform: {platform}")
            try:
                platforms[platform] = {"argv": json.loads(encoded)}
            except ValueError as exc:
                raise SdlcError(f"{platform} argv must be a JSON array of strings.") from exc
        if any(entry["name"] == args.name for entry in entries):
            raise SdlcError(f"Verification command already exists: {args.name}")
        entries.append(verification_entry(s, {
            "name": args.name, "kind": args.kind, "cwd": args.cwd, "timeout_seconds": args.timeout,
            "platforms": platforms, "environment": args.env,
            "effects": [] if args.no_effects else args.effect or ["unknown"],
        }))
    else:
        entry = next((entry for entry in entries if entry["name"] == args.name), None)
        if entry is None:
            raise SdlcError(f"Unknown verification command: {args.name}")
        entries.remove(entry)
    try:
        # An exclusively created staging file avoids following a pre-existing temporary-file link.
        with tempfile.TemporaryDirectory(dir=s.dir) as staging:
            pending = Path(staging) / VERIFICATION_FILENAME
            pending.write_text(json.dumps({"version": 1, "commands": entries}, indent=2) + "\n", encoding="utf-8")
            pending.replace(verification_registry_path(s))
    except OSError as exc:
        raise SdlcError(f"Cannot update {VERIFICATION_FILENAME}: {exc}") from exc
    print(f"Verification command {args.name}: {args.action} complete.")
    return 0


def external_evidence_registry_path(s: Store) -> Path:
    path = s.dir / EXTERNAL_EVIDENCE_FILENAME
    if path.is_symlink() or path.resolve() != path:
        raise SdlcError(f"{EXTERNAL_EVIDENCE_FILENAME} must not redirect to another path.")
    return path


def external_evidence_entry(s: Store, entry: object) -> dict:
    fields = {
        "id", "kind", "source", "url", "source_revision", "run_id", "source_reported_result",
        "provenance_status", "recorded_by", "recorded_at", "crs", "tasks", "deployments",
    }
    if not isinstance(entry, dict) or set(entry) != fields:
        raise SdlcError("Each external evidence entry must contain the supported version 1 fields.")

    def text_field(name: str, *, optional: bool = False, limit: int = 256) -> str | None:
        value = entry[name]
        if optional and value is None:
            return None
        if (not isinstance(value, str) or not value.strip() or len(value) > limit
                or any(ord(char) < 32 for char in value)):
            qualifier = "optional " if optional else ""
            raise SdlcError(f"External evidence {qualifier}{name.replace('_', ' ')} must be non-empty text.")
        return value.strip()

    credential_value = re.compile(
        r"\b(?:bearer\s+\S+|(?:access[_-]?token|refresh[_-]?token|token|password|secret|"
        r"api[_-]?key|client[_-]?secret|authorization)\s*[:=]\s*\S+)",
        re.IGNORECASE,
    )

    entry_id = text_field("id")
    if not re.fullmatch(r"EV-[0-9]{3,}", entry_id):
        raise SdlcError("External evidence IDs must use the EV-001 format.")
    kind = text_field("kind", limit=64)
    source = text_field("source", limit=128)
    url = text_field("url", limit=2048)
    try:
        parsed_url = urlsplit(url)
        hostname = parsed_url.hostname
        parsed_url.port
    except ValueError as exc:
        raise SdlcError("External evidence URL must be a valid HTTPS URL.") from exc
    if (parsed_url.scheme.lower() != "https" or not hostname
            or parsed_url.username is not None or parsed_url.password is not None or parsed_url.fragment):
        raise SdlcError("External evidence URL must use HTTPS and must not contain credentials or fragments.")
    sensitive_query_names = ("token", "secret", "password", "credential", "authorization",
                             "authentication", "apikey", "accesskey", "signature", "jwt")
    query_names = (re.sub(r"[^a-z0-9]", "", key.casefold())
                   for key, _ in parse_qsl(parsed_url.query, keep_blank_values=True))
    if any(name in ("auth", "key", "sig", "code") or any(term in name for term in sensitive_query_names)
           for name in query_names):
        raise SdlcError("External evidence URL must not contain credential-like query parameters.")

    source_revision = text_field("source_revision")
    run_id = text_field("run_id", optional=True)
    source_result = text_field("source_reported_result", optional=True)
    provenance_status = text_field("provenance_status", limit=16)
    if provenance_status not in ("observed", "unverified"):
        raise SdlcError("External evidence provenance status must be observed or unverified.")
    recorded_by = text_field("recorded_by", limit=128)
    recorded_at = text_field("recorded_at", limit=64)
    if any(
        credential_value.search(value)
        for value in (kind, source, source_revision, run_id, source_result, recorded_by)
        if value is not None
    ):
        raise SdlcError("External evidence metadata must not contain credentials.")
    try:
        timestamp = _dt.datetime.fromisoformat(recorded_at.replace("Z", "+00:00"))
        if timestamp.tzinfo is None:
            raise ValueError
    except ValueError as exc:
        raise SdlcError("External evidence recorded_at must be an ISO 8601 timestamp with a timezone.") from exc

    links = {}
    for field, records, kind_name in (
        ("crs", s.change_requests, "change request"),
        ("tasks", s.tasks, "task"),
        ("deployments", s.project["deployments"], "deployment"),
    ):
        values = entry[field]
        if (not isinstance(values, list) or any(not isinstance(value, str) or not value.strip() for value in values)
                or len({value.casefold() for value in values}) != len(values)):
            raise SdlcError(f"External evidence {field} must be a list of unique IDs.")
        links[field] = [s.find(records, value, kind_name)["id"] for value in values]

    return {
        "id": entry_id,
        "kind": kind,
        "source": source,
        "url": url,
        "source_revision": source_revision,
        "run_id": run_id,
        "source_reported_result": source_result,
        "provenance_status": provenance_status,
        "recorded_by": recorded_by,
        "recorded_at": recorded_at,
        **links,
    }


def load_external_evidence(s: Store) -> list[dict]:
    path = external_evidence_registry_path(s)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {EXTERNAL_EVIDENCE_FILENAME}: {exc}") from exc
    if (not isinstance(data, dict) or set(data) != {"version", "entries"}
            or type(data["version"]) is not int or data["version"] != 1
            or not isinstance(data["entries"], list)):
        raise SdlcError(f"{EXTERNAL_EVIDENCE_FILENAME} must contain version 1 and an entries array.")
    entries = [external_evidence_entry(s, raw) for raw in data["entries"]]
    if len({entry["id"] for entry in entries}) != len(entries):
        raise SdlcError("External evidence IDs must be unique.")
    return entries


def cmd_external_evidence(args) -> int:
    s = open_store(args)
    entries = load_external_evidence(s)
    if args.action == "list":
        print(json.dumps({"version": 1, "entries": entries}, indent=2))
        return 0

    record = external_evidence_entry(s, {
        "id": next_id(entries, "EV"),
        "kind": args.kind,
        "source": args.source,
        "url": args.url,
        "source_revision": args.source_revision,
        "run_id": args.run_id,
        "source_reported_result": args.source_reported_result,
        "provenance_status": args.provenance_status,
        "recorded_by": args.recorded_by,
        "recorded_at": now(),
        "crs": args.cr,
        "tasks": args.task,
        "deployments": args.deployment,
    })
    entries.append(record)
    try:
        with tempfile.TemporaryDirectory(dir=s.dir) as staging:
            pending = Path(staging) / EXTERNAL_EVIDENCE_FILENAME
            pending.write_text(json.dumps({"version": 1, "entries": entries}, indent=2) + "\n", encoding="utf-8")
            pending.replace(external_evidence_registry_path(s))
    except OSError as exc:
        raise SdlcError(f"Cannot update {EXTERNAL_EVIDENCE_FILENAME}: {exc}") from exc
    print(f"Recorded external evidence {record['id']} in .sdlc/{EXTERNAL_EVIDENCE_FILENAME}.")
    return 0


_RECONCILE_MISSING = object()


def _reconcile_same(left: object, right: object) -> bool:
    return (
        left is _RECONCILE_MISSING and right is _RECONCILE_MISSING
    ) or (
        left is not _RECONCILE_MISSING
        and right is not _RECONCILE_MISSING
        and left == right
    )


def _reconcile_merge_value(
    base: object,
    ours: object,
    theirs: object,
    path: str,
    conflicts: list[str],
    *,
    atomic: bool = False,
) -> object:
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    if not atomic and isinstance(ours, dict) and isinstance(theirs, dict):
        base_object = base if isinstance(base, dict) else {}
        keys = dict.fromkeys((*base_object, *ours, *theirs))
        merged = {}
        for key in keys:
            value = _reconcile_merge_value(
                base_object.get(key, _RECONCILE_MISSING),
                ours.get(key, _RECONCILE_MISSING),
                theirs.get(key, _RECONCILE_MISSING),
                f"{path}.{key}",
                conflicts,
            )
            if value is not _RECONCILE_MISSING:
                merged[key] = value
        return merged
    conflicts.append(f"{path} changed differently on both branches.")
    return ours


def _reconcile_record_map(records: object, path: str, key: str) -> dict[str, dict]:
    if not isinstance(records, list):
        raise SdlcError(f"{path} must be an array of records.")
    result = {}
    for record in records:
        if (
            not isinstance(record, dict)
            or not isinstance(record.get(key), str)
            or not record[key].strip()
        ):
            raise SdlcError(f"{path} contains a record without a valid {key}.")
        record_id = record[key]
        if record_id in result:
            raise SdlcError(f"{path} contains duplicate {key} {record_id}.")
        result[record_id] = record
    return result


def _reconcile_merge_records(
    base: object,
    ours: object,
    theirs: object,
    path: str,
    conflicts: list[str],
    *,
    key: str = "id",
    atomic: bool = False,
) -> object:
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    base_records = [] if base is _RECONCILE_MISSING else base
    ours_records = [] if ours is _RECONCILE_MISSING else ours
    theirs_records = [] if theirs is _RECONCILE_MISSING else theirs
    base_by_id = _reconcile_record_map(base_records, path, key)
    ours_by_id = _reconcile_record_map(ours_records, path, key)
    theirs_by_id = _reconcile_record_map(theirs_records, path, key)
    merged_by_id = {}
    all_ids = dict.fromkeys((*base_by_id, *ours_by_id, *theirs_by_id))
    for record_id in all_ids:
        before = base_by_id.get(record_id, _RECONCILE_MISSING)
        left = ours_by_id.get(record_id, _RECONCILE_MISSING)
        right = theirs_by_id.get(record_id, _RECONCILE_MISSING)
        if (
            before is _RECONCILE_MISSING
            and left is not _RECONCILE_MISSING
            and right is not _RECONCILE_MISSING
            and not _reconcile_same(left, right)
        ):
            conflicts.append(
                f"{path}:{record_id} was added differently on both branches (ID collision)."
            )
            continue
        merged = _reconcile_merge_value(
            before, left, right, f"{path}:{record_id}", conflicts, atomic=atomic
        )
        if merged is not _RECONCILE_MISSING:
            merged_by_id[record_id] = merged

    base_order = list(base_by_id)
    ours_order = list(ours_by_id)
    theirs_order = list(theirs_by_id)

    def base_record_order(side_order: list[str]) -> list[str]:
        return [record_id for record_id in side_order if record_id in base_by_id]

    ours_base_order = base_record_order(ours_order)
    theirs_base_order = base_record_order(theirs_order)
    expected_ours_order = [record_id for record_id in base_order if record_id in ours_by_id]
    expected_theirs_order = [record_id for record_id in base_order if record_id in theirs_by_id]
    ours_reordered = ours_base_order != expected_ours_order
    theirs_reordered = theirs_base_order != expected_theirs_order
    if ours_reordered and theirs_reordered and ours_base_order != theirs_base_order:
        conflicts.append(f"{path} record order changed differently on both branches.")
    chosen_order = (
        ours_base_order if ours_reordered
        else theirs_base_order if theirs_reordered
        else base_order
    )
    ordered_ids = [record_id for record_id in chosen_order if record_id in merged_by_id]
    ordered_ids.extend(
        record_id for record_id in base_order
        if record_id in merged_by_id and record_id not in ordered_ids
    )
    ordered_ids.extend(
        record_id for record_id in (*ours_order, *theirs_order)
        if record_id not in base_by_id and record_id in merged_by_id
        and record_id not in ordered_ids
    )
    return [merged_by_id[record_id] for record_id in ordered_ids]


def _reconcile_merge_mapping(
    base: object,
    ours: object,
    theirs: object,
    path: str,
    conflicts: list[str],
    *,
    atomic: bool = False,
) -> object:
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    base_map = {} if base is _RECONCILE_MISSING else base
    ours_map = {} if ours is _RECONCILE_MISSING else ours
    theirs_map = {} if theirs is _RECONCILE_MISSING else theirs
    if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
        conflicts.append(f"{path} is not a supported record mapping.")
        return ours
    merged = {}
    keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
    for record_id in keys:
        before = base_map.get(record_id, _RECONCILE_MISSING)
        left = ours_map.get(record_id, _RECONCILE_MISSING)
        right = theirs_map.get(record_id, _RECONCILE_MISSING)
        if (
            before is _RECONCILE_MISSING
            and left is not _RECONCILE_MISSING
            and right is not _RECONCILE_MISSING
            and not _reconcile_same(left, right)
        ):
            conflicts.append(
                f"{path}:{record_id} was added differently on both branches (ID collision)."
            )
            continue
        value = _reconcile_merge_value(
            before, left, right, f"{path}:{record_id}", conflicts, atomic=atomic
        )
        if value is not _RECONCILE_MISSING:
            merged[record_id] = value
    return merged


def _reconcile_merge_json(
    path: str,
    kind: str,
    base: object,
    ours: object,
    theirs: object,
    conflicts: list[str],
) -> object:
    if kind == "sync":
        states = (base, ours, theirs)
        for state in states:
            if state is _RECONCILE_MISSING:
                continue
            if (
                not isinstance(state, dict)
                or type(state.get("version")) is not int
                or state.get("version") != PENDING_SYNC_VERSION
                or not isinstance(state.get("entries"), list)
            ):
                conflicts.append(
                    f"{path} must contain version {PENDING_SYNC_VERSION} and an entries list."
                )
                return ours
        base_records = [] if base is _RECONCILE_MISSING else base["entries"]
        ours_records = [] if ours is _RECONCILE_MISSING else ours["entries"]
        theirs_records = [] if theirs is _RECONCILE_MISSING else theirs["entries"]
        return {
            "version": PENDING_SYNC_VERSION,
            "entries": _reconcile_merge_records(
                base_records,
                ours_records,
                theirs_records,
                f"{path}.entries",
                conflicts,
                atomic=True,
            ),
        }
    if kind == "batches":
        states = (base, ours, theirs)
        for state in states:
            if state is _RECONCILE_MISSING:
                continue
            if (
                not isinstance(state, dict)
                or type(state.get("version")) is not int
                or state.get("version") != BATCHES_VERSION
                or not isinstance(state.get("batches"), list)
            ):
                conflicts.append(
                    f"{path} must contain version {BATCHES_VERSION} and a batches list."
                )
                return ours
        base_records = [] if base is _RECONCILE_MISSING else base["batches"]
        ours_records = [] if ours is _RECONCILE_MISSING else ours["batches"]
        theirs_records = [] if theirs is _RECONCILE_MISSING else theirs["batches"]
        return {
            "version": BATCHES_VERSION,
            "batches": _reconcile_merge_records(
                base_records,
                ours_records,
                theirs_records,
                f"{path}.batches",
                conflicts,
                atomic=True,
            ),
        }
    if kind == "records":
        return _reconcile_merge_records(
            base, ours, theirs, path, conflicts,
            atomic=path == f"{STATE_DIR}/{CR_FILENAME}",
        )
    if kind == "discussions":
        if _reconcile_same(ours, theirs):
            return ours
        if _reconcile_same(ours, base):
            return theirs
        if _reconcile_same(theirs, base):
            return ours
        states = (base, ours, theirs)
        base_map = {} if base is _RECONCILE_MISSING else base
        ours_map = {} if ours is _RECONCILE_MISSING else ours
        theirs_map = {} if theirs is _RECONCILE_MISSING else theirs
        if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
            conflicts.append(f"{path} is not a supported discussion registry.")
            return ours
        for state in states:
            if state is not _RECONCILE_MISSING and any(
                not isinstance(state.get(field), list)
                for field in ("questions", "decisions")
            ):
                conflicts.append(
                    f"{path} must contain question and decision lists."
                )
                return ours
        merged = {}
        keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
        keys.update(dict.fromkeys(("questions", "decisions")))
        for field in keys:
            before = (
                [] if base is _RECONCILE_MISSING else base_map.get(field, _RECONCILE_MISSING)
            )
            left = (
                [] if ours is _RECONCILE_MISSING else ours_map.get(field, _RECONCILE_MISSING)
            )
            right = (
                [] if theirs is _RECONCILE_MISSING else theirs_map.get(field, _RECONCILE_MISSING)
            )
            if field in ("questions", "decisions"):
                value = _reconcile_merge_records(
                    before, left, right, f"{path}.{field}", conflicts
                )
            else:
                value = _reconcile_merge_value(
                    before, left, right, f"{path}.{field}", conflicts
                )
            if value is not _RECONCILE_MISSING:
                merged[field] = value
        return merged
    if kind == "project":
        if _reconcile_same(ours, theirs):
            return ours
        if _reconcile_same(ours, base):
            return theirs
        if _reconcile_same(theirs, base):
            return ours
        base_map = base if isinstance(base, dict) else {}
        ours_map = ours if isinstance(ours, dict) else {}
        theirs_map = theirs if isinstance(theirs, dict) else {}
        if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
            conflicts.append(f"{path} is not a supported project object.")
            return ours
        merged = {}
        keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
        for field in keys:
            before = base_map.get(field, _RECONCILE_MISSING)
            left = ours_map.get(field, _RECONCILE_MISSING)
            right = theirs_map.get(field, _RECONCILE_MISSING)
            if field == "gates":
                value = _reconcile_merge_mapping(
                    before, left, right, f"{path}.gates", conflicts, atomic=True
                )
            elif field == "deployments":
                value = _reconcile_merge_records(
                    before, left, right, f"{path}.deployments", conflicts, atomic=True
                )
            else:
                value = _reconcile_merge_value(
                    before, left, right, f"{path}.{field}", conflicts
                )
            if value is not _RECONCILE_MISSING:
                merged[field] = value
        return merged

    record_field = {
        "verification": "commands",
        "evidence": "entries",
        "security": "decisions",
    }[kind]
    if _reconcile_same(ours, theirs):
        return ours
    if _reconcile_same(ours, base):
        return theirs
    if _reconcile_same(theirs, base):
        return ours
    base_map = base if isinstance(base, dict) else {}
    ours_map = ours if isinstance(ours, dict) else {}
    theirs_map = theirs if isinstance(theirs, dict) else {}
    if not all(isinstance(value, dict) for value in (base_map, ours_map, theirs_map)):
        conflicts.append(f"{path} is not a supported versioned registry.")
        return ours
    merged = {}
    keys = dict.fromkeys((*base_map, *ours_map, *theirs_map))
    for field in keys:
        before = base_map.get(field, _RECONCILE_MISSING)
        left = ours_map.get(field, _RECONCILE_MISSING)
        right = theirs_map.get(field, _RECONCILE_MISSING)
        if field == record_field:
            value = _reconcile_merge_records(
                before, left, right, f"{path}.{field}", conflicts,
                key="name" if kind == "verification" else "id",
                atomic=kind == "security",
            )
        else:
            value = _reconcile_merge_value(
                before, left, right, f"{path}.{field}", conflicts
            )
        if value is not _RECONCILE_MISSING:
            merged[field] = value
    return merged


def _reconcile_parse_json(raw: object, path: str) -> object:
    if raw is _RECONCILE_MISSING:
        return _RECONCILE_MISSING
    if not isinstance(raw, bytes):
        raise SdlcError(f"{path} state bytes are malformed.")
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"{path} contains invalid JSON: {exc}") from exc


def _reconcile_event_scope(event: dict) -> tuple[str, str] | None:
    name = event.get("event")
    if isinstance(name, str) and name.startswith("gate-"):
        return ("gate", str(event.get("gate", "")))
    if name in ("cr-approve", "cr-reject"):
        return ("change-request", str(event.get("id", "")))
    if name in ("deploy-approve", "deploy-supersede"):
        return ("deployment", str(event.get("id", "")))
    if name in ("security-risk-decision", "security-incomplete-ack"):
        decision = event.get("decision")
        if isinstance(decision, dict):
            scope_id = decision.get("finding_id") or decision.get("run_id")
            return ("security", str(scope_id or ""))
    if isinstance(name, str) and name.startswith("ux-"):
        return ("ux", "configuration")
    return None


def _reconcile_parse_history(raw: object, path: str) -> list[dict]:
    if raw is _RECONCILE_MISSING:
        return []
    return [event for event, _ in _reconcile_history_lines(raw, path)]


def _reconcile_history_lines(raw: bytes, path: str) -> list[tuple[dict, bytes]]:
    if not isinstance(raw, bytes):
        raise SdlcError(f"{path} state bytes are malformed.")
    try:
        lines = raw.splitlines(keepends=True)
        events = []
        for line in lines:
            if not line.strip():
                continue
            event = json.loads(line.decode("utf-8"))
            events.append((event, line))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SdlcError(f"{path} contains invalid JSONL: {exc}") from exc
    if any(not isinstance(event, dict) for event, _ in events):
        raise SdlcError(f"{path} must contain only JSON objects.")
    return events


def _reconcile_merge_history(
    base_raw: object,
    ours_raw: object,
    theirs_raw: object,
    path: str,
    conflicts: list[str],
) -> bytes:
    base_lines = [] if base_raw is _RECONCILE_MISSING else _reconcile_history_lines(base_raw, path)
    ours_lines = [] if ours_raw is _RECONCILE_MISSING else _reconcile_history_lines(ours_raw, path)
    theirs_lines = [] if theirs_raw is _RECONCILE_MISSING else _reconcile_history_lines(theirs_raw, path)
    base = [event for event, _ in base_lines]
    ours = [event for event, _ in ours_lines]
    theirs = [event for event, _ in theirs_lines]
    if ours[:len(base)] != base or theirs[:len(base)] != base:
        conflicts.append(f"{path} is not append-only from the common history prefix.")
        return b""
    ours_tail, theirs_tail = ours_lines[len(base):], theirs_lines[len(base):]
    ours_scopes = {}
    theirs_scopes = {}
    for lines, scopes in ((ours_tail, ours_scopes), (theirs_tail, theirs_scopes)):
        for event, _ in lines:
            scope = _reconcile_event_scope(event)
            if scope is not None:
                scopes.setdefault(scope, []).append(event)
    for scope in ours_scopes.keys() & theirs_scopes.keys():
        if ours_scopes[scope] != theirs_scopes[scope]:
            conflicts.append(
                f"{path} has different human decision events for {scope[0]} {scope[1]}."
            )

    merged_tail = []
    left_index = right_index = 0
    while left_index < len(ours_tail) or right_index < len(theirs_tail):
        if left_index >= len(ours_tail):
            event, raw_line = theirs_tail[right_index]
            right_index += 1
        elif right_index >= len(theirs_tail):
            event, raw_line = ours_tail[left_index]
            left_index += 1
        elif str(ours_tail[left_index][0].get("at", "")) <= str(theirs_tail[right_index][0].get("at", "")):
            event, raw_line = ours_tail[left_index]
            left_index += 1
        else:
            event, raw_line = theirs_tail[right_index]
            right_index += 1
        merged_tail.append(raw_line if raw_line.endswith((b"\n", b"\r")) else raw_line + b"\n")
    prefix = base_raw if isinstance(base_raw, bytes) else b""
    if prefix and not prefix.endswith((b"\n", b"\r")):
        prefix += b"\n"
    return prefix + b"".join(merged_tail)


def _reconcile_git_output(root: Path, *args: str, allow_failure: bool = False) -> bytes:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            text=False,
        )
    except OSError as exc:
        raise SdlcError(f"Cannot run Git for state reconciliation: {exc}") from exc
    if proc.returncode != 0 and not allow_failure:
        detail = proc.stderr.decode("utf-8", errors="replace").strip()
        raise SdlcError(f"Git {args[0]} failed during state reconciliation: {detail}")
    return proc.stdout


def _reconcile_tree_files(root: Path, revision: str) -> dict[str, bytes]:
    raw_paths = _reconcile_git_output(
        root, "ls-tree", "-r", "--name-only", "-z", revision, "--", STATE_DIR
    )
    paths = [path.decode("utf-8") for path in raw_paths.split(b"\0") if path]
    result = {}
    for path in paths:
        result[path] = _reconcile_git_output(root, "show", f"{revision}:{path}")
    return result


def _reconcile_git_context(s: Store) -> tuple[str, str, str]:
    top_level = _reconcile_git_output(
        s.root, "rev-parse", "--show-toplevel"
    ).decode("utf-8").strip()
    if os.path.normcase(str(Path(top_level).resolve())) != os.path.normcase(str(s.root.resolve())):
        raise SdlcError("State reconciliation must run from the Git repository root.")
    git_path = _reconcile_git_output(
        s.root, "rev-parse", "--git-path", "MERGE_HEAD"
    ).decode("utf-8").strip()
    merge_head_path = Path(git_path)
    if not merge_head_path.is_absolute():
        merge_head_path = s.root / merge_head_path
    try:
        merge_heads = [
            line.strip()
            for line in merge_head_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
    except FileNotFoundError as exc:
        raise SdlcError("No Git merge is in progress; state reconcile is read-only and merge-only.") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise SdlcError(f"Cannot read Git merge state: {exc}") from exc
    if len(merge_heads) != 1 or not re.fullmatch(r"[0-9a-fA-F]{40,64}", merge_heads[0]):
        raise SdlcError("State reconciliation supports one Git merge head at a time.")
    ours = _reconcile_git_output(s.root, "rev-parse", "--verify", "HEAD").decode("ascii").strip()
    theirs = merge_heads[0]
    base = _reconcile_git_output(s.root, "merge-base", ours, theirs).decode("ascii").strip()
    return base, ours, theirs


def _reconcile_semantic_value(path: str, raw: bytes) -> object:
    if path == RECONCILE_HISTORY_PATH:
        return _reconcile_parse_history(raw, path)
    return _reconcile_parse_json(raw, path)


def _reconcile_conflict_worktree_matches(
    s: Store, path: str, stages: dict[int, bytes], current: bytes
) -> bool:
    if 2 not in stages or 3 not in stages:
        return False
    lines = current.splitlines()
    ours_headers = [line for line in lines if line.startswith(b"<<<<<<< ")]
    theirs_headers = [line for line in lines if line.startswith(b">>>>>>> ")]
    base_headers = [line for line in lines if line.startswith(b"||||||| ")]
    if not ours_headers or not theirs_headers:
        return False
    labels = [
        ours_headers[0][8:],
        base_headers[0][8:] if base_headers else b"BASE",
        theirs_headers[-1][8:],
    ]
    marker_size = len(ours_headers[0]) - len(ours_headers[0].lstrip(b"<"))
    if marker_size < 7 or any(not label or len(label) > 256 for label in labels):
        return False
    style = _reconcile_git_output(
        s.root, "config", "--get", "merge.conflictStyle", allow_failure=True
    ).decode("utf-8", errors="replace").strip() or "merge"
    style_flags = {
        "merge": [],
        "diff3": ["--diff3"],
        "zdiff3": ["--zdiff3"],
    }
    if style not in style_flags:
        return False
    style_order = [style, *(candidate for candidate in style_flags if candidate != style)]
    try:
        with tempfile.TemporaryDirectory(prefix="sdlc-conflict-check-") as temp:
            root = Path(temp)
            ours_path, base_path, theirs_path = (
                root / "ours",
                root / "base",
                root / "theirs",
            )
            ours_path.write_bytes(stages[2])
            base_path.write_bytes(stages.get(1, b""))
            theirs_path.write_bytes(stages[3])
            for candidate_style in style_order:
                try:
                    proc = subprocess.run(
                        [
                            "git", "-C", str(s.root), "merge-file", "-p",
                            *style_flags[candidate_style],
                            f"--marker-size={marker_size}",
                            "-L", labels[0].decode("utf-8", errors="strict"),
                            "-L", labels[1].decode("utf-8", errors="strict"),
                            "-L", labels[2].decode("utf-8", errors="strict"),
                            str(ours_path), str(base_path), str(theirs_path),
                        ],
                        capture_output=True,
                        text=False,
                    )
                except OSError:
                    return False
                if proc.returncode in (0, 1) and (
                    proc.stdout.replace(b"\r\n", b"\n")
                    == current.replace(b"\r\n", b"\n")
                ):
                    return True
    except (OSError, UnicodeDecodeError):
        return False
    return False


def _reconcile_plan(s: Store) -> tuple[dict[str, bytes | None], list[str], set[str], str, str, str]:
    base_ref, ours_ref, theirs_ref = _reconcile_git_context(s)
    base_files = _reconcile_tree_files(s.root, base_ref)
    ours_files = _reconcile_tree_files(s.root, ours_ref)
    theirs_files = _reconcile_tree_files(s.root, theirs_ref)
    conflicts = []
    known_paths = set(RECONCILE_STATE_FILES) | {RECONCILE_HISTORY_PATH}
    tracked_paths = set(base_files) | set(ours_files) | set(theirs_files)
    for path in known_paths:
        target = s.root / Path(path)
        if target.is_symlink():
            conflicts.append(f"{path} is a symbolic link; refusing to reconcile it.")
        elif target.exists() and path not in tracked_paths:
            conflicts.append(f"{path} exists in the worktree but is not tracked by Git.")
    for path in tracked_paths:
        if path in known_paths:
            continue
        if not (
            base_files.get(path) == ours_files.get(path) == theirs_files.get(path)
        ):
            conflicts.append(f"{path} changed but has no supported reconciliation schema.")

    outputs: dict[str, bytes | None] = {}
    all_paths = set(base_files) | set(ours_files) | set(theirs_files)
    for path in sorted(all_paths & known_paths):
        base_raw = base_files.get(path, _RECONCILE_MISSING)
        ours_raw = ours_files.get(path, _RECONCILE_MISSING)
        theirs_raw = theirs_files.get(path, _RECONCILE_MISSING)
        if path == RECONCILE_HISTORY_PATH:
            outputs[path] = _reconcile_merge_history(
                base_raw, ours_raw, theirs_raw, path, conflicts
            )
            continue
        kind = RECONCILE_STATE_FILES[path]
        merged = _reconcile_merge_json(
            path,
            kind,
            _reconcile_parse_json(base_raw, path),
            _reconcile_parse_json(ours_raw, path),
            _reconcile_parse_json(theirs_raw, path),
            conflicts,
        )
        if merged is _RECONCILE_MISSING:
            outputs[path] = None
        else:
            outputs[path] = (json.dumps(merged, indent=2) + "\n").encode("utf-8")

    for required in (
        f"{STATE_DIR}/project.json",
        f"{STATE_DIR}/requirements.json",
        f"{STATE_DIR}/tasks.json",
        RECONCILE_HISTORY_PATH,
    ):
        if outputs.get(required) is None:
            conflicts.append(f"Required tracker state {required} cannot be deleted.")

    unmerged_output = _reconcile_git_output(
        s.root, "ls-files", "-u", "-z", "--", STATE_DIR
    )
    unmerged_stages: dict[str, dict[int, bytes]] = {}
    for entry in unmerged_output.split(b"\0"):
        if not entry:
            continue
        try:
            metadata, raw_path = entry.split(b"\t", 1)
            stage = int(metadata.split()[-1])
            path = raw_path.decode("utf-8")
        except (IndexError, ValueError, UnicodeDecodeError) as exc:
            raise SdlcError("Git returned an unsupported unmerged tracker path.") from exc
        unmerged_stages.setdefault(path, {})[stage] = _reconcile_git_output(
            s.root, "show", f":{stage}:{path}"
        )
    unmerged_paths = set(unmerged_stages)

    untracked_output = _reconcile_git_output(
        s.root, "ls-files", "--others", "-z", "--", STATE_DIR
    )
    untracked = [path.decode("utf-8") for path in untracked_output.split(b"\0") if path]
    if untracked:
        conflicts.append(
            "Untracked tracker state prevents reconciliation: " + ", ".join(sorted(untracked))
        )
    for path in unmerged_paths:
        if path not in known_paths:
            conflicts.append(f"{path} has an unresolved conflict with no supported schema.")
            continue
        expected_stages = {
            1: base_files.get(path),
            2: ours_files.get(path),
            3: theirs_files.get(path),
        }
        for stage, content in unmerged_stages[path].items():
            if expected_stages.get(stage) != content:
                conflicts.append(
                    f"{path} index stage {stage} differs from its Git merge source."
                )
        target = s.root / Path(path)
        if target.is_symlink():
            conflicts.append(f"{path} is a symbolic link; refusing to replace it.")
            continue
        try:
            current = target.read_bytes()
        except OSError as exc:
            conflicts.append(f"{path} cannot be read from the worktree: {exc}")
            continue
        if not _reconcile_conflict_worktree_matches(
            s, path, unmerged_stages[path], current
        ):
            conflicts.append(
                f"{path} worktree conflict differs from Git's merge output; resolve it through "
                "tracker operations first."
            )

    index_entries = _reconcile_git_output(
        s.root, "ls-files", "--stage", "-z", "--", STATE_DIR
    )
    stage_zero_paths = set()
    for entry in index_entries.split(b"\0"):
        if not entry:
            continue
        try:
            metadata, raw_path = entry.split(b"\t", 1)
            stage = metadata.split()[-1]
            if stage == b"0":
                stage_zero_paths.add(raw_path.decode("utf-8"))
        except (IndexError, UnicodeDecodeError) as exc:
            raise SdlcError("Git returned an unsupported tracker index entry.") from exc
    for path in sorted((set(outputs) & stage_zero_paths) - unmerged_paths):
        target = s.root / Path(path)
        if target.is_symlink():
            conflicts.append(f"{path} is a symbolic link; refusing to reconcile it.")
            continue
        try:
            worktree = target.read_bytes()
            index = _reconcile_git_output(s.root, "show", f":{path}")
            if _reconcile_semantic_value(path, worktree) != _reconcile_semantic_value(path, index):
                conflicts.append(f"{path} has unstaged worktree edits; refusing to overwrite them.")
                continue
            planned = outputs[path]
            if planned is None or _reconcile_semantic_value(path, index) != _reconcile_semantic_value(path, planned):
                conflicts.append(
                    f"{path} differs from the conflict-free merge plan; refusing to overwrite staged state."
                )
        except (OSError, SdlcError, UnicodeDecodeError, ValueError) as exc:
            conflicts.append(f"{path} index/worktree state is invalid: {exc}")
    return outputs, conflicts, unmerged_paths, base_ref, ours_ref, theirs_ref


def _validate_reconcile_candidate(
    s: Store, outputs: dict[str, bytes | None]
) -> tuple[list[str], list[str]]:
    try:
        with tempfile.TemporaryDirectory(prefix="sdlc-reconcile-") as staging:
            candidate_dir = Path(staging) / STATE_DIR
            shutil.copytree(s.dir, candidate_dir)
            for path, content in outputs.items():
                target = candidate_dir / Path(path).name
                if content is None:
                    target.unlink(missing_ok=True)
                else:
                    target.write_bytes(content)
            candidate = Store(s.root)
            candidate.dir = candidate_dir
            candidate.load_all()
            errors, warnings = find_issues(candidate)
            try:
                load_verification_commands(candidate)
            except SdlcError as exc:
                errors.append(str(exc))
            try:
                load_external_evidence(candidate)
            except SdlcError as exc:
                errors.append(str(exc))
            return errors, warnings
    except (OSError, SdlcError, ValueError, KeyError, TypeError) as exc:
        return [f"Cannot validate reconciled tracker state: {exc}"], []


def _apply_reconcile_outputs(
    s: Store, outputs: dict[str, bytes | None], paths: set[str]
) -> list[str]:
    changed = []
    for path in sorted(paths):
        if path not in outputs:
            continue
        target = s.root / Path(path)
        current = target.read_bytes() if target.exists() else None
        if current != outputs[path]:
            changed.append(path)
    if not changed:
        return []
    if s.dir.is_symlink():
        raise SdlcError("The .sdlc directory is a symbolic link; refusing to write reconciled state.")
    replaced = []
    backups = {}
    try:
        with tempfile.TemporaryDirectory(prefix=".state-reconcile-", dir=s.dir) as staging:
            staging_dir = Path(staging)
            for index, path in enumerate(changed):
                target = s.root / Path(path)
                if target.is_symlink():
                    raise SdlcError(f"{path} is a symbolic link; refusing to replace it.")
                backups[path] = target.read_bytes() if target.exists() else None
                content = outputs[path]
                if content is None:
                    if target.exists():
                        target.unlink()
                else:
                    pending = staging_dir / f"pending-{index}.json"
                    pending.write_bytes(content)
                    os.replace(pending, target)
                replaced.append(path)
    except (OSError, SdlcError) as exc:
        rollback_errors = []
        for index, path in enumerate(reversed(replaced)):
            target = s.root / Path(path)
            original = backups[path]
            try:
                if original is None:
                    if target.exists():
                        target.unlink()
                else:
                    with tempfile.TemporaryDirectory(
                        prefix=".state-reconcile-rollback-", dir=s.dir
                    ) as restore_dir:
                        restore_path = Path(restore_dir) / f"restore-{index}.json"
                        restore_path.write_bytes(original)
                        os.replace(restore_path, target)
            except OSError as rollback_exc:
                rollback_errors.append(f"{path}: {rollback_exc}")
        if rollback_errors:
            raise SdlcError(
                f"Reconciliation write failed ({exc}); rollback also failed for "
                + "; ".join(rollback_errors)
            ) from exc
        raise SdlcError(f"Reconciliation write failed; prior files were restored: {exc}") from exc
    return changed


def cmd_state_reconcile(args) -> int:
    root = Path(args.root).resolve() if args.root else find_root(Path.cwd().resolve())
    s = Store(root)
    if not (s.dir / "project.json").is_file():
        raise SdlcError("No SDLC project found. Run `sdlc init` before reconciliation.")
    outputs, conflicts, unmerged_paths, base_ref, ours_ref, theirs_ref = _reconcile_plan(s)
    print(f"Merge base: {base_ref}")
    print(f"Current branch: {ours_ref}")
    print(f"Merging branch: {theirs_ref}")
    for path, content in sorted(outputs.items()):
        if content is None:
            print(f"Plan: delete {path}")
        else:
            print(f"Plan: reconcile {path} ({len(content)} bytes)")
    for conflict in conflicts:
        print(f"CONFLICT: {conflict}")
    if conflicts:
        print("No tracker files were changed.")
        return 1

    errors, warnings = _validate_reconcile_candidate(s, outputs)
    for error in errors:
        print(f"ERROR: {error}")
    for warning in warnings:
        print(f"WARNING: {warning}")
    if errors:
        print("No tracker files were changed.")
        return 1
    if not args.apply:
        print("Preview only; no tracker files or Git index entries were changed.")
        return 0

    changed = _apply_reconcile_outputs(s, outputs, unmerged_paths)
    if not changed:
        print("No unresolved tracker files required changes.")
        return 0
    print("Reconciled " + ", ".join(changed) + ".")
    print("Stage the reviewed results with git add; this command does not stage or commit.")
    return 0


def autonomy_digest(state: dict) -> str:
    return hashlib.sha256(json.dumps(state, sort_keys=True).encode("utf-8")).hexdigest()


def autonomy_event_digest(event: dict) -> str:
    return autonomy_digest({key: value for key, value in event.items() if key != "event_sha256"})


def autonomy_utc(value: object) -> _dt.datetime:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|\+00:00)", value):
        raise SdlcError("Autonomy timestamps must use UTC, e.g. 2026-12-21T18:00:00Z.")
    try:
        return _dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise SdlcError("Invalid autonomy UTC timestamp.") from exc


def autonomy_scope(kind: str, scope: object) -> None:
    def matches(key: str, pattern: str) -> bool:
        value = scope.get(key)
        return isinstance(value, str) and re.fullmatch(pattern, value) is not None

    digest = r"[0-9a-f]{64}"
    if isinstance(scope, dict) and kind == "github-sync":
        fields = scope.get("fields")
        if (
            set(scope) == {"repository", "project", "create_issues", "fields", "authorization"}
            and matches("repository", r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
            and matches("project", r"[A-Za-z0-9-]+/[1-9][0-9]*")
            and matches("authorization", digest)
            and type(scope["create_issues"]) is bool
            and isinstance(fields, list)
            and all(isinstance(field, str) and re.fullmatch(r"issue:(title|body)|project:[A-Za-z0-9][A-Za-z0-9 _.-]*", field)
                    for field in fields)
            and len(fields) == len(set(fields))
            and (scope["create_issues"] or fields)
        ):
            return
    elif isinstance(scope, dict) and kind == "verification":
        if (
            set(scope) == {"command", "inputs", "session", "worktree"}
            and matches("command", digest)
            and matches("inputs", digest)
            and matches("worktree", digest)
            and matches("session", r"[A-Za-z0-9_-]{1,128}")
        ):
            return
    raise SdlcError("Invalid autonomy grant scope. Use exact targets/fields and SHA-256 fingerprints, not credentials.")


def validate_autonomy_state(state: object) -> None:
    if (
        not isinstance(state, dict)
        or state.keys() != {"version", "revision", "owner", "profile", "grants"}
        or type(state["version"]) is not int or state["version"] != 1
        or type(state["revision"]) is not int or state["revision"] < 0
        or (state["revision"] == 0 and state["owner"] is not None)
        or (state["revision"] > 0 and (not isinstance(state["owner"], str) or not state["owner"].strip()))
        or state["profile"] not in AUTONOMY_PROFILES
        or not isinstance(state["grants"], list)
    ):
        raise SdlcError("Invalid or unsupported autonomy state.")
    for i, grant in enumerate(state["grants"], 1):
        if (
            not isinstance(grant, dict)
            or grant.keys() != {"id", "kind", "scope", "issued_at", "expires_at", "revoked", "policy_version"}
            or grant["id"] != f"AG-{i:03d}"
            or type(grant["revoked"]) is not bool
            or type(grant["policy_version"]) is not int or grant["policy_version"] < 1
        ):
            raise SdlcError("Invalid autonomy grant record.")
        autonomy_scope(grant["kind"], grant["scope"])
        issued = autonomy_utc(grant["issued_at"])
        expires = autonomy_utc(grant["expires_at"])
        if issued >= expires or (grant["kind"] == "github-sync" and expires - issued > _dt.timedelta(days=30)):
            raise SdlcError("Invalid autonomy grant lifetime.")


def replay_autonomy_decisions(events: list[dict]) -> dict:
    state = {"version": 1, "revision": 0, "owner": None, "profile": "assisted", "grants": []}
    previous_event_sha256 = "0" * 64
    legacy_fields = {
        "at", "event", "action", "subject", "by", "human_confirmed", "revision",
        "state_sha256", "grant", "reason",
    }
    chained_fields = {
        "at", "event", "action", "subject", "by", "human_confirmed", "revision",
        "previous_event_sha256", "previous_state_sha256", "state_sha256", "grant", "reason",
        "event_sha256",
    }
    for revision, event in enumerate(events, 1):
        legacy = isinstance(event, dict) and event.keys() == legacy_fields
        if (
            not isinstance(event, dict)
            or (not legacy and event.keys() != chained_fields)
            or event.get("event") != "autonomy-owner-decision"
            or event.get("revision") != revision
            or event.get("human_confirmed") is not True
            or not isinstance(event.get("by"), str)
            or not event["by"].strip()
            or (
                not legacy and (
                    event.get("previous_event_sha256") != previous_event_sha256
                    or event.get("previous_state_sha256") != autonomy_digest(state)
                    or event.get("event_sha256") != autonomy_event_digest(event)
                )
            )
        ):
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")
        autonomy_utc(event["at"])
        if state["owner"] is not None and event["by"] != state["owner"]:
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")

        action = event["action"]
        subject = event["subject"]
        grant = event["grant"]
        reason = event["reason"]
        if action == "set-profile":
            if subject not in AUTONOMY_PROFILES or grant is not None or reason is not None:
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            state["owner"] = event["by"]
            state["profile"] = subject
        elif action in {"grant-sync", "grant-verify"}:
            expected_kind = "github-sync" if action == "grant-sync" else "verification"
            if (
                state["owner"] is None or state["profile"] == "assisted"
                or not isinstance(grant, dict) or grant.get("id") != f"AG-{len(state['grants']) + 1:03d}"
                or grant.get("kind") != expected_kind or subject != grant.get("id") or reason is not None
            ):
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            state["grants"].append(grant)
        elif action == "revoke":
            existing = next((item for item in state["grants"] if item["id"] == subject), None)
            if (
                existing is None or existing["revoked"] or not isinstance(grant, dict)
                or not isinstance(reason, str) or not reason.strip() or not reason.isprintable()
            ):
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            revoked = dict(existing)
            revoked["revoked"] = True
            if revoked != grant:
                raise SdlcError("Autonomy state does not match the recorded owner decisions.")
            state["grants"][state["grants"].index(existing)] = revoked
        else:
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")

        state["revision"] = revision
        validate_autonomy_state(state)
        if event.get("state_sha256") != autonomy_digest(state):
            raise SdlcError("Autonomy state does not match the recorded owner decisions.")
        previous_event_sha256 = autonomy_event_digest(event)
    return state


def load_autonomy(s: Store) -> dict:
    path = s.dir / AUTONOMY_FILENAME
    try:
        decision_paths = (path, path.with_suffix(".json.tmp"), s.dir / "history.jsonl")
        if s.dir.resolve() != s.dir or any(p.is_symlink() for p in decision_paths):
            raise SdlcError("Autonomy state must not be loaded through a symlink.")
        history = s.history()
        if any(not isinstance(event, dict) for event in history):
            raise SdlcError("Cannot verify autonomy state: invalid tracker history.")
        events = [event for event in history if event.get("event") == "autonomy-owner-decision"]
        try:
            state = s._load(AUTONOMY_FILENAME)
        except FileNotFoundError:
            if events:
                raise SdlcError("Autonomy state is missing but owner decisions exist in tracker history.")
            return {"version": 1, "revision": 0, "owner": None, "profile": "assisted", "grants": []}
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read autonomy state or tracker history: {exc}") from exc
    validate_autonomy_state(state)
    if not events or len(events) != state["revision"] or replay_autonomy_decisions(events) != state:
        raise SdlcError("Autonomy state does not match the recorded owner decisions.")
    return state


def log_autonomy_decision(s: Store, **details) -> None:
    events = [event for event in s.history() if event.get("event") == "autonomy-owner-decision"]
    details.update({
        "at": now(),
        "event": "autonomy-owner-decision",
        "previous_event_sha256": autonomy_event_digest(events[-1]) if events else "0" * 64,
    })
    details["event_sha256"] = autonomy_event_digest(details)
    with (s.dir / "history.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(details) + "\n")


def autonomy_grant_status(grant: dict, at: _dt.datetime) -> str:
    if grant["revoked"]:
        return "revoked"
    policy_version = (
        VERIFICATION_GRANT_POLICY_VERSION
        if grant["kind"] == "verification"
        else AUTONOMY_POLICY_VERSION
    )
    if grant["policy_version"] != policy_version:
        return "stale-policy"
    if at < autonomy_utc(grant["issued_at"]):
        return "not-yet-valid"
    if at >= autonomy_utc(grant["expires_at"]):
        return "expired"
    return "recorded"


def cmd_autonomy(args) -> int:
    s = open_store(args)
    state = load_autonomy(s)
    at = autonomy_utc(now())
    if args.action == "status":
        print(
            f"Autonomy: {state['profile'].capitalize()} "
            "(sync grants require --grant; verification reuse requires a matching --grant and Windows Sandbox)"
        )
        if state["owner"] is not None:
            print(f"Recorded owner: {json.dumps(state['owner'])}")
        for grant in state["grants"]:
            disposition = autonomy_grant_status(grant, at)
            print(f"{grant['id']} {grant['kind']}: {disposition}, expires {grant['expires_at']}; "
                  f"{json.dumps(grant['scope'], sort_keys=True)}")
        return 0

    before = autonomy_digest(state)
    owner = args.by.strip()
    if not owner or not owner.isprintable():
        raise SdlcError("A printable, non-blank owner name is required.")
    if state["owner"] is not None and owner != state["owner"]:
        raise SdlcError("Only the recorded owner can change autonomy decisions.")
    reason = None
    grant = None
    verification_binding = None
    if args.action == "set-profile":
        subject = args.profile
        state["profile"] = subject
    elif args.action == "revoke":
        subject = args.grant_id
        grant = next((item for item in state["grants"] if item["id"] == subject), None)
        if not grant or grant["revoked"]:
            raise SdlcError("Select an existing, unrevoked autonomy grant.")
        reason = args.reason.strip()
        if not reason or not reason.isprintable():
            raise SdlcError("A printable, non-blank revocation reason is required.")
        grant["revoked"] = True
    else:
        if state["profile"] == "assisted":
            raise SdlcError("Select Balanced or Autonomous before recording an autonomy grant.")
        kind = "github-sync" if args.action == "grant-sync" else "verification"
        if kind == "github-sync":
            scope = {
                "repository": args.repository, "project": args.project,
                "create_issues": args.create_issues, "fields": args.field,
                "authorization": args.authorization_fingerprint or "0" * 64,
            }
            expires = at + _dt.timedelta(days=30)
        else:
            scope = {"command": args.command_fingerprint, "inputs": args.input_fingerprint,
                     "session": args.session,
                     "worktree": hashlib.sha256(os.path.normcase(str(s.root)).encode("utf-8")).hexdigest()}
            expires = autonomy_utc(args.expires_at)
            if expires <= at:
                raise SdlcError("The verification grant expiry must be in the future.")
            command = verification_command_for_fingerprint(s, args.command_fingerprint)
            isolation_reason = windows_sandbox_reason(s, command)
            if isolation_reason:
                raise SdlcError(
                    f"Cannot issue a reusable verification grant: {isolation_reason} "
                    "Continue with per-run consent."
                )
            current_inputs = verification_input_fingerprint(s, command)
            if args.input_fingerprint != current_inputs:
                raise SdlcError(
                    "The supplied trusted-input fingerprint does not match the current repository "
                    "and execution inputs. Run `verify fingerprint <name>` again."
                )
            verification_binding = (command["name"], command["fingerprint"], current_inputs)
        autonomy_scope(kind, scope)
        if kind == "github-sync":
            current_fingerprint = github_authorization_fingerprint()
            if args.authorization_fingerprint and args.authorization_fingerprint != current_fingerprint:
                raise SdlcError(
                    "The supplied authorization fingerprint does not match the active GitHub identity and scopes."
                )
            scope["authorization"] = current_fingerprint
        subject = f"AG-{len(state['grants']) + 1:03d}"
        policy_version = (
            VERIFICATION_GRANT_POLICY_VERSION
            if kind == "verification"
            else AUTONOMY_POLICY_VERSION
        )
        grant = {"id": subject, "kind": kind, "scope": scope, "issued_at": at.isoformat(),
                 "expires_at": expires.isoformat(), "revoked": False,
                 "policy_version": policy_version}
        print("Proposed grant: " + json.dumps(grant, sort_keys=True))
        state["grants"].append(grant)
        if verification_binding is not None:
            print("Verification command bound to this grant:")
            print(json.dumps(command, indent=2))
            print(f"Trusted-input fingerprint: {verification_binding[2]}")

    print(f"Autonomy decision: {args.action} {subject} for {json.dumps(owner)} in {json.dumps(str(s.root))}.")
    confirm_human(f"AUTONOMY {args.action.upper()} {subject}")
    if autonomy_digest(load_autonomy(s)) != before:
        raise SdlcError("Autonomy decisions changed during confirmation; review and retry.")
    if verification_binding is not None:
        command_name, command_fingerprint, input_fingerprint = verification_binding
        current_command = select_verification_command(s, command_name)
        isolation_reason = windows_sandbox_reason(s, current_command)
        if (
            isolation_reason
            or current_command["fingerprint"] != command_fingerprint
            or verification_input_fingerprint(s, current_command) != input_fingerprint
        ):
            raise SdlcError(
                "Verification command, isolation or trusted inputs changed during confirmation; "
                "review and retry."
            )
    if args.action.startswith("grant-") and autonomy_utc(now()) >= expires:
        raise SdlcError("The grant expired during confirmation; nothing was changed.")
    state["owner"] = owner
    state["revision"] += 1
    s._save(AUTONOMY_FILENAME, state)
    log_autonomy_decision(
        s, action=args.action, subject=subject, by=owner, human_confirmed=True,
        revision=state["revision"], previous_state_sha256=before,
        state_sha256=autonomy_digest(state), grant=grant, reason=reason,
    )
    print(f"Recorded {args.action} {subject}.")
    return 0


def validation_snapshot(s: Store) -> dict:
    errors, warnings = find_issues(s)
    try:
        load_verification_commands(s)
    except SdlcError as exc:
        errors.append(str(exc))
    try:
        load_external_evidence(s)
    except SdlcError as exc:
        errors.append(str(exc))
    try:
        autonomy = load_autonomy(s)
        at = autonomy_utc(now())
        for grant in autonomy["grants"]:
            disposition = autonomy_grant_status(grant, at)
            if disposition in {"expired", "not-yet-valid", "stale-policy"}:
                errors.append(f"Autonomy grant {grant['id']} is {disposition}; retire it with `autonomy revoke`.")
    except SdlcError as exc:
        errors.append(str(exc))
    return {
        "exit_code": 1 if errors else 0,
        "errors": errors,
        "warnings": warnings,
    }


def cmd_validate(args) -> int:
    report = validation_snapshot(open_store(args))
    errors = report["errors"]
    warnings = report["warnings"]
    for e in errors:
        print(f"ERROR   {e}")
    for w in warnings:
        print(f"WARNING {w}")
    if not errors and not warnings:
        print("OK - state is consistent.")
    return 1 if errors else 0


# -------------------------------------------------------------- security policy

def _project_path(s: Store, path: str) -> Path:
    value = Path(path)
    return value if value.is_absolute() else s.root / value


def _security_report_context(s: Store, report_path: str):
    from security_policy import (
        SecurityPolicyError,
        audit_decisions,
        read_decision_state,
        read_sarif_file,
    )

    try:
        report, report_sha256 = read_sarif_file(_project_path(s, report_path))
        decisions = read_decision_state(s.dir / "security-decisions.json")
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    audit_errors = audit_decisions(decisions, s.history())
    if audit_errors:
        raise SdlcError("; ".join(audit_errors))
    return report, report_sha256, decisions


def _load_profile(path: Path):
    from security_profile import ProfileError, load_profile

    try:
        return load_profile(path)
    except (OSError, ProfileError) as exc:
        raise SdlcError(str(exc)) from exc


def _require_enforcement_profile(s: Store, profile_path: str) -> None:
    profile = _load_profile(_project_path(s, profile_path))
    if not profile.enabled or profile.mode != "enforcement":
        raise SdlcError(
            "Human security decisions require an enabled profile with "
            "security.mode set to enforcement."
        )


def _save_security_decision(s: Store, decisions: dict, decision: dict) -> None:
    decisions["decisions"].append(decision)
    s._save("security-decisions.json", decisions)
    event = (
        "security-risk-decision"
        if decision["kind"] == "risk-acceptance"
        else "security-incomplete-ack"
    )
    s.log(event, decision=decision)


def cmd_security_decision_record(args) -> int:
    from security_policy import (
        SecurityPolicyError,
        confirmation_phrase,
        new_risk_decision,
    )

    s = open_store(args)
    _require_enforcement_profile(s, args.profile)
    report, _, decisions = _security_report_context(s, args.report)
    try:
        decision = new_risk_decision(
            report=report,
            decision_id=next_id(decisions["decisions"], "SD"),
            finding_id=args.finding,
            owner=args.owner,
            rationale=args.rationale,
            mitigation=args.mitigation,
            approver=args.by,
            expires_on=args.expires,
            recorded_at=now(),
        )
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    print(
        f"Risk acceptance: {decision['severity'].title()} finding "
        f"{decision['finding_id']}; owner {decision['owner']}; "
        f"expires {decision['expires_on']}; approver {decision['approver']}."
    )
    confirm_human(confirmation_phrase("risk", decision["finding_id"]))
    _save_security_decision(s, decisions, decision)
    print(f"Recorded {decision['id']} in .sdlc/security-decisions.json and history.jsonl.")
    return 0


def cmd_security_decision_acknowledge_incomplete(args) -> int:
    from security_policy import (
        SecurityPolicyError,
        confirmation_phrase,
        new_incomplete_ack,
    )

    s = open_store(args)
    _require_enforcement_profile(s, args.profile)
    report, report_sha256, decisions = _security_report_context(s, args.report)
    try:
        decision = new_incomplete_ack(
            report=report,
            decision_id=next_id(decisions["decisions"], "SD"),
            report_sha256=report_sha256,
            owner=args.owner,
            rationale=args.rationale,
            approver=args.by,
            recorded_at=now(),
        )
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    print(
        f"Acknowledging incomplete run {decision['run_id']!r} for this exact report only. "
        "The scan status remains incomplete."
    )
    confirm_human(confirmation_phrase("incomplete", decision["run_id"]))
    _save_security_decision(s, decisions, decision)
    print(f"Recorded {decision['id']} in .sdlc/security-decisions.json and history.jsonl.")
    return 0


def cmd_security_policy_check(args) -> int:
    from security_policy import SecurityPolicyError, evaluate_policy

    s = open_store(args)
    profile = _load_profile(_project_path(s, args.profile))
    report, report_sha256, decisions = _security_report_context(s, args.report)
    try:
        result = evaluate_policy(
            enabled=profile.enabled,
            mode=profile.mode,
            report=report,
            decisions=decisions,
            report_sha256=report_sha256,
        )
    except SecurityPolicyError as exc:
        raise SdlcError(str(exc)) from exc
    for message in result.messages:
        print(message)
    return result.exit_code


# ------------------------------------------------------------------------ cli

def cmd_handover_plan(args: argparse.Namespace) -> int:
    from handover import HandoverError, plan_blocked, write_preview

    store = open_store(args)
    try:
        path, plan = write_preview(
            store.root, args.out, args.destination, args.include, args.exclude, args.review_reference,
        )
    except (HandoverError, OSError) as exc:
        raise SdlcError(str(exc)) from exc
    for item in plan["files"]:
        print(f'{item["decision"]:9} {item["path"]!r}: {item["reason"]}')
    print(f"Plan {plan['plan_sha256']} (commit {plan['commit']}) saved to {path}. No export written.")
    if plan["receipt_issue"]:
        print(plan["receipt_issue"])
    if plan["unmatched_patterns"]:
        print(f"Unmatched selection patterns: {plan['unmatched_patterns']!r}")
    for item in plan["dependencies"]:
        print(f'{item["severity"]}: {item["path"]!r} -> {item["reference"]!r} [{item["id"]}]')
    if plan["unmatched_reviews"]:
        print(f"Unmatched reference review IDs: {plan['unmatched_reviews']!r}")
    if plan_blocked(plan):
        print("Resolve the reported entries and generate a new plan before exporting.")
        return 1
    return 0


def cmd_handover_export(args: argparse.Namespace) -> int:
    from handover import HandoverError, export_plan

    def confirm_export(expected: str) -> None:
        print(f"Confirm the reviewed local handover plan at {args.plan}.")
        confirm_human(expected)

    try:
        destination = export_plan(open_store(args).root, Path(args.plan), confirm_export)
    except (HandoverError, OSError) as exc:
        raise SdlcError(str(exc)) from exc
    print(f"Exported the reviewed product snapshot to {destination}.")
    return 0


def cmd_handover_verify(args: argparse.Namespace) -> int:
    from handover import HandoverError, verify_delivery

    try:
        report, passed = verify_delivery(open_store(args).root, Path(args.plan), args.report)
    except (HandoverError, OSError) as exc:
        raise SdlcError(str(exc)) from exc
    print(f"Export inventory {'verified' if passed else 'failed verification'}; local report: {report}.")
    return 0 if passed else 1


def add_qa_readiness_scope(p: argparse.ArgumentParser) -> None:
    p.add_argument("--qa-build", help="Candidate QA build identifier")
    p.add_argument("--qa-environment", help="Candidate QA evidence environment")
    p.add_argument("--qa-plan", help="Regression plan ID for candidate suite evidence")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdlc", description="Agentic SDLC state tracker")
    parser.add_argument("--root", help="Project root (default: search upward for .sdlc/)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="Initialize .sdlc/ state and docs folders")
    p.add_argument("--name", required=True)
    p.add_argument("--requirements", action="append", help="Requirement document path (repeatable)")
    p.add_argument("--adopt", action="store_true", help="Initialize in brownfield adoption mode")
    p.add_argument("--docs-dir", default=DEFAULT_DOCS_ROOT, help="Repository-relative documentation root")
    p.add_argument(
        "--requirements-dir",
        default=DEFAULT_REQUIREMENTS_ROOT,
        help="Repository-relative requirements root",
    )
    p.set_defaults(func=cmd_init)

    sample = sub.add_parser("sample", help="Create reusable synthetic sample projects")
    sample_commands = sample.add_subparsers(dest="action", required=True)
    p = sample_commands.add_parser("create", help="Create an isolated sample project at a lifecycle phase")
    p.add_argument("--dir", required=True, help="Empty destination directory (or a new child of an existing parent)")
    p.add_argument("--phase", choices=tuple(SAMPLE_PHASES), required=True)
    p.set_defaults(func=cmd_sample_create)

    p = sub.add_parser("status", help="Show phase, gates, counts and the next step")
    p.set_defaults(func=cmd_status)

    ux = sub.add_parser("ux", help="Configure the optional UX design gate")
    ux_commands = ux.add_subparsers(dest="action", required=True)
    p = ux_commands.add_parser("check", help="Check UX tokens and prototype offline")
    p.set_defaults(func=cmd_ux_check)
    reference = ux_commands.add_parser("reference", help="Register or list UX design references offline")
    reference_commands = reference.add_subparsers(dest="reference_action", required=True)
    p = reference_commands.add_parser("add", help="Register a local UX reference asset")
    p.add_argument("--id", required=True, help="Stable reference ID, e.g. REF-001")
    p.add_argument("--type", choices=UX_REFERENCE_TYPES, required=True)
    p.add_argument(
        "--source", required=True,
        help="Original HTTP(S) URL without credentials/query/fragment, or owner-supplied description",
    )
    p.add_argument("--license", default="", help="Licence or permission statement")
    p.add_argument("--fidelity", choices=UX_REFERENCE_FIDELITIES, required=True)
    p.add_argument("--req", action="append", default=[], help="Requirement ID informed by this reference")
    p.add_argument("--screen", action="append", default=[], help="Prototype screen informed by this reference")
    p.add_argument("--path", required=True, help="Existing asset path inside the reference folder")
    p.set_defaults(func=cmd_ux_reference_add)
    p = reference_commands.add_parser("list", help="List registered UX references offline")
    p.set_defaults(func=cmd_ux_reference_list)
    p = ux_commands.add_parser("enable", help="Enable UX for named UI surfaces (human only)")
    p.add_argument("--surfaces", required=True, help="Comma-separated UI surfaces, e.g. web,mobile")
    p.add_argument("--level", choices=UX_LEVELS, default="standard")
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_ux_configure)
    p = ux_commands.add_parser("set-level", help="Change the UX level (human only)")
    p.add_argument("--level", choices=UX_LEVELS, required=True)
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_ux_configure)
    p = ux_commands.add_parser("disable", help="Disable UX (human only)")
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_ux_configure)

    docs = sub.add_parser("docs", help="Configure optional product documentation")
    docs_commands = docs.add_subparsers(dest="action", required=True)
    p = docs_commands.add_parser("status", help="Show documentation status and missing outcomes")
    p.set_defaults(func=cmd_docs_status)
    p = docs_commands.add_parser("enable", help="Enable documentation (human only)")
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_docs_configure)
    p = docs_commands.add_parser("disable", help="Disable documentation (human only)")
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_docs_configure)

    qa_commands = sub.add_parser("qa", help="Use the optional QA toolkit").add_subparsers(
        dest="action", required=True
    )
    p = qa_commands.add_parser("status", help="Show QA integration status and recorded skips")
    p.set_defaults(func=cmd_qa_status)
    for action in ("enable", "disable"):
        p = qa_commands.add_parser(action, help=f"{action.capitalize()} QA integration (human only)")
        p.add_argument("--by", required=True, help="Name of the project owner")
        p.set_defaults(func=cmd_qa_configure)
    p = qa_commands.add_parser("skip", help="Record a QA step as skipped, not passed")
    p.add_argument("step", help="QA step being skipped")
    p.add_argument("--by", required=True, help="Name of the person recording the skip")
    p.add_argument("--reason", help="Concise, redacted reason for skipping")
    p.set_defaults(func=cmd_qa_skip)
    p = qa_commands.add_parser("review", help="Review requirement testability on demand")
    p.add_argument("--req", action="append", help="Requirement ID to review (repeatable; default: all active)")
    p.add_argument("--register", action="store_true", help="Record stable IDs for reviewed criterion text")
    p.add_argument("--by", help="Name of the person registering criterion IDs")
    p.set_defaults(func=cmd_qa_review)
    p = qa_commands.add_parser("coverage", help="Report covered, partial, and uncovered test design")
    p.add_argument("--req", action="append", help="Requirement ID to report (repeatable; default: all active)")
    p.set_defaults(func=cmd_qa_coverage)
    case_commands = qa_commands.add_parser("case", help="Manage QA test case designs").add_subparsers(
        dest="action", required=True
    )
    p = case_commands.add_parser("add", help="Register a test case and its criterion links")
    p.add_argument("--title", required=True)
    p.add_argument("--ac", action="append", required=True, help="Registered criterion ID (repeatable)")
    p.add_argument("--coverage", choices=("full", "partial"), default="partial")
    p.add_argument("--level", required=True, choices=QA_CASE_LEVELS)
    p.add_argument("--type", required=True, choices=QA_CASE_TYPES)
    p.add_argument("--priority", required=True, choices=QA_CASE_PRIORITIES)
    p.add_argument("--precondition", action="append", default=[], help="Case precondition (repeatable)")
    p.add_argument("--step", action="append", required=True, help="Step to execute (repeatable)")
    p.add_argument("--expected", required=True)
    p.add_argument("--verify-command", help="Existing named verification command; does not execute it")
    p.add_argument("--by", required=True, help="Name of the person registering the test case")
    p.set_defaults(func=cmd_qa_case_add)
    p = case_commands.add_parser("list", help="List test case designs without running them")
    p.add_argument("id", nargs="?", help="Optional test case ID")
    p.set_defaults(func=cmd_qa_case_list)
    plan_commands = qa_commands.add_parser("plan", help="Declare verification targets and test data").add_subparsers(
        dest="action", required=True
    )
    for action in ("add", "update"):
        p = plan_commands.add_parser(action, help=f"{action.capitalize()} a QA test plan")
        if action == "add":
            p.add_argument("--req", required=True, help="Requirement being planned")
        else:
            p.add_argument("id", help="Test plan ID, for example QP-001")
        p.add_argument("--method", choices=REQ_VERIFICATION_METHODS)
        p.add_argument("--target", help="Observable target or measurable threshold")
        p.add_argument("--tool", help="Tool name (not a command to execute)")
        p.add_argument("--environment", help="Environment identifier")
        p.add_argument("--build", help="Build identifier")
        p.add_argument("--configuration", help="Configuration identifier, not its contents")
        p.add_argument("--data", choices=QA_DATA_KINDS, help="Data classification, never data contents")
        p.add_argument("--by", required=True, help="Name of the person recording the declaration")
        p.set_defaults(func=cmd_qa_plan_save)
    p = plan_commands.add_parser("list", help="Report test plans and missing inputs")
    p.add_argument("id", nargs="?", help="Optional test plan ID")
    p.set_defaults(func=cmd_qa_plan_list)
    run_commands = qa_commands.add_parser("run", help="Track per-build QA test runs").add_subparsers(
        dest="action", required=True
    )
    for action, handler in (("record", cmd_qa_run_record), ("execute", cmd_qa_run_execute)):
        p = run_commands.add_parser(action, help=f"{action.capitalize()} a QA test run")
        p.add_argument("--case", action="append", default=[], help="Registered case ID (repeatable)")
        p.add_argument("--suite", help="Optional suite identifier")
        p.add_argument("--build", required=True)
        p.add_argument("--environment", required=True)
        p.add_argument("--by", required=True, help="Name of the person recording the run")
        if action == "record":
            p.add_argument("--result", required=True, choices=QA_MANUAL_RESULTS)
            p.add_argument("--evidence", required=True, help="Concise redacted reference")
        else:
            p.add_argument("--verify-command", required=True, help="Existing named verification command")
            p.add_argument("--grant", dest="grant_id", help="Existing scoped verification grant")
            p.add_argument("--session", help="Work-session identifier matching the verification grant")
        p.set_defaults(func=handler)
    p = run_commands.add_parser("list", help="Summarize recorded runs without executing tests")
    p.add_argument("--build", help="Show only runs for this build")
    p.add_argument("--environment", help="Show only runs for this environment")
    p.set_defaults(func=cmd_qa_run_list)

    regression_commands = qa_commands.add_parser("regression", help="Plan advisory regression testing").add_subparsers(
        dest="action", required=True
    )
    p = regression_commands.add_parser("plan", help="Record a tier and suite scope from impact candidates")
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--cr", help="Change request ID")
    source.add_argument("--bug", help="Bug task ID")
    p.add_argument("--tier", choices=QA_REGRESSION_TIERS, required=True)
    p.add_argument("--suite", action="append", required=True, help="Suite identifier (repeatable)")
    p.add_argument("--case", action="append", default=[], help="Optional planned case ID (repeatable)")
    p.add_argument("--path", action="append", default=[], help="Repository-relative impact candidate (repeatable)")
    p.add_argument("--build", required=True)
    p.add_argument("--environment", required=True)
    p.add_argument("--rationale", required=True, help="Why this tier and scope were selected")
    p.add_argument("--by", required=True, help="Name of the person recording the plan")
    p.set_defaults(func=cmd_qa_regression_plan)
    p = regression_commands.add_parser("list", help="Show regression plans and their recorded run scope")
    p.add_argument("id", nargs="?", help="Optional regression plan ID")
    p.set_defaults(func=cmd_qa_regression_list)

    p = qa_commands.add_parser("metrics", help="Report scoped QA metrics without running tests")
    p.add_argument("--build", action="append", required=True, help="Build identifier (repeatable for comparison)")
    p.add_argument("--environment", required=True)
    p.add_argument("--from", dest="start", required=True, help="First UTC day included (YYYY-MM-DD)")
    p.add_argument("--until", required=True, help="First UTC day excluded (YYYY-MM-DD)")
    p.add_argument("--release", help="Declared release cohort for leakage and removal efficiency")
    p.add_argument("--plan", help="Regression plan ID for execution progress")
    p.add_argument("--loc", type=int, help="Measured source LOC for a single selected build")
    p.add_argument("--loc-evidence", help="Concise redacted reference for the LOC measurement")
    p.set_defaults(func=cmd_qa_metrics)

    p = qa_commands.add_parser("readiness", help="Review QA readiness on demand without requesting a gate")
    add_qa_readiness_scope(p)
    p.add_argument("--check", choices=QA_READINESS_CHECKS, help="Run only the selected check")
    p.add_argument("--skip", choices=QA_READINESS_CHECKS, help="Audit a skip instead of running this check")
    p.add_argument("--by", help="Name of the person recording the skip")
    p.add_argument("--reason", help="Redacted skip reason")
    p.set_defaults(func=cmd_qa_readiness)
    p = qa_commands.add_parser("strict", help="Change one strict readiness check (human only)")
    p.add_argument("--boundary", choices=QA_READINESS_BOUNDARIES, required=True)
    p.add_argument("--check", choices=QA_READINESS_CHECKS, required=True)
    toggle = p.add_mutually_exclusive_group(required=True)
    toggle.add_argument("--on", action="store_true", dest="on")
    toggle.add_argument("--off", action="store_false", dest="on")
    p.add_argument("--by", required=True, help="Name of the owner deciding the policy")
    p.add_argument("--reason", required=True, help="Concise redacted decision reason")
    p.set_defaults(func=cmd_qa_strict)

    quarantines = qa_commands.add_parser("quarantine", help="Track case quarantines").add_subparsers(
        dest="action", required=True
    )
    for action in ("add", "resolve", "list"):
        p = quarantines.add_parser(action)
        if action in ("add", "resolve"):
            p.add_argument("--by", required=True)
            p.add_argument("--reason", required=True)
        if action == "add":
            p.add_argument("--case", required=True, help="Registered case ID")
            p.add_argument("--owner", required=True, help="Person responsible for reviewing the quarantine")
            p.add_argument("--until", required=True, help="Expiry at midnight UTC on this date (YYYY-MM-DD)")
        elif action == "resolve":
            p.add_argument("id", help="Quarantine ID, for example QN-001")
        p.set_defaults(func=cmd_qa_quarantine)

    deferrals = qa_commands.add_parser("deferral", help="Track build-specific deferred QA defects").add_subparsers(
        dest="action", required=True
    )
    for action in ("propose", "accept", "list"):
        p = deferrals.add_parser(action)
        if action != "list":
            p.add_argument("defect", help="Existing QA defect ID")
            p.add_argument("--build", required=True)
            p.add_argument("--by", required=True)
            p.add_argument("--reason", required=True)
        p.set_defaults(func=cmd_qa_deferral)

    for kind, label in (("uat", "UAT"), ("explore", "exploratory testing")):
        sessions = qa_commands.add_parser(kind, help=f"Track optional {label} sessions").add_subparsers(
            dest="action", required=True
        )
        p = sessions.add_parser("plan", help=f"Plan a manual {label} session")
        p.add_argument("--build", required=True)
        p.add_argument("--environment", required=True)
        p.add_argument("--by", required=True)
        if kind == "uat":
            p.add_argument("--scope", required=True, help="Business scenario")
            p.add_argument("--step", action="append", required=True, help="Sign-off script step (repeatable)")
            p.add_argument("--expected", required=True, help="Expected business outcome")
        else:
            p.add_argument("--charter", required=True, help="Exploratory objective and scope")
            p.add_argument("--minutes", type=int, required=True, help="Planned time box in minutes")
        p.set_defaults(func=cmd_qa_session_plan, session_kind=kind)
        p = sessions.add_parser("record", help=f"Append a manual {label} outcome")
        p.add_argument("id", help=f"Session ID, for example {QA_SESSION_PREFIX[kind]}-001")
        p.add_argument("--result", required=True, choices=QA_SESSION_RESULTS[kind])
        p.add_argument("--by", required=True, help="Name of the person who made the declaration")
        p.add_argument("--note", required=True, help="Concise redacted outcome, findings, or skip reason")
        p.add_argument("--defect", action="append", default=[], help="Linked QA defect ID (repeatable)")
        p.set_defaults(func=cmd_qa_session_record, session_kind=kind)
        p = sessions.add_parser("list", help=f"Show {label} plans and outcomes")
        p.add_argument("id", nargs="?", help="Optional session ID")
        p.set_defaults(func=cmd_qa_session_list, session_kind=kind)

    defect_commands = qa_commands.add_parser("defect", help="Manage QA defect records").add_subparsers(
        dest="action", required=True
    )
    for action, handler in (("add", cmd_qa_defect_add), ("update", cmd_qa_defect_update)):
        creating = action == "add"
        p = defect_commands.add_parser(action, help=f"{action.capitalize()} a QA defect")
        p.add_argument("--title", required=creating)
        p.add_argument("--severity", required=creating, choices=QA_DEFECT_SEVERITIES)
        p.add_argument("--priority", required=creating, choices=QA_DEFECT_PRIORITIES)
        p.add_argument("--root-cause", choices=QA_ROOT_CAUSES)
        p.add_argument("--release", help="Declared release identifier; pair with --release-phase")
        p.add_argument("--release-phase", choices=QA_RELEASE_PHASES, help="Pre/post-release discovery classification")
        p.add_argument("--req", action="append", help="Linked requirement ID (repeat for multiple)")
        p.add_argument("--task", action="append", help="Linked task ID (repeat for multiple)")
        p.add_argument("--test", action="append", help="Linked test task or QA case ID (repeat for multiple)")
        p.add_argument("--by", required=True, help="Name of the person recording the change")
        if creating:
            p.add_argument("--environment", required=True)
            p.add_argument("--found-build", required=True)
        else:
            p.add_argument("id", help="Defect ID, for example DEF-001")
            p.add_argument("--status", choices=tuple(QA_DEFECT_TRANSITIONS.values()))
            p.add_argument("--fixed-build", help="Build containing the fix")
        p.set_defaults(func=handler)
    p = defect_commands.add_parser("list", help="Show defects and their recorded status history")
    p.add_argument("id", nargs="?", help="Optional defect ID")
    p.set_defaults(func=cmd_qa_defect_list)
    p = defect_commands.add_parser("verify", help="Record a retest by a different declared actor")
    p.add_argument("id", help="Defect ID, for example DEF-001")
    p.add_argument("--result", required=True, choices=tuple(QA_RETEST_STATUSES))
    p.add_argument("--build", required=True, help="Build that was retested")
    p.add_argument("--by", required=True, help="Declared tester name; not authenticated")
    p.set_defaults(func=cmd_qa_defect_verify)

    apicm_commands = sub.add_parser("apicm", help="Local product intelligence").add_subparsers(
        dest="action", required=True
    )
    p = apicm_commands.add_parser("status", help="Show whether APICM is enabled")
    p.set_defaults(func=cmd_apicm_configure)
    p = apicm_commands.add_parser("discover", help="List local repository paths without reading file contents")
    p.add_argument("--path", default=".", help="Repository-relative directory to inventory")
    p.set_defaults(func=cmd_apicm_discover)
    p = apicm_commands.add_parser("context", help="Retrieve bounded product context for a task brief")
    p.add_argument(
        "--task", required=True,
        help="Task brief used for lexical record and path matching",
    )
    p.add_argument(
        "--budget", type=int, default=None,
        help="Approximate context-token budget (default: 2000)",
    )
    p.add_argument(
        "--path", default=".",
        help="Repository-relative directory for path-only fallback context",
    )
    p.set_defaults(func=cmd_apicm_context)
    p = apicm_commands.add_parser("validate", help="Validate accepted knowledge records")
    p.add_argument(
        "--path", default="docs/product-knowledge/records",
        help="Repository-relative directory containing accepted record JSON files",
    )
    p.set_defaults(func=cmd_apicm_validate)
    p = apicm_commands.add_parser("refresh", help="Incrementally refresh the local APICM index")
    p.add_argument(
        "--path", default="docs/product-knowledge/records",
        help="Repository-relative directory containing accepted record JSON files",
    )
    p.add_argument(
        "--force-fallback", action="store_true",
        help="Use deterministic standard-library search instead of FTS5",
    )
    p.set_defaults(func=cmd_apicm_refresh)
    p = apicm_commands.add_parser(
        "report", help="Report APICM freshness, pending proposals, and requirement coverage"
    )
    p.set_defaults(func=cmd_apicm_report)
    p = apicm_commands.add_parser(
        "impact", help="Find relationship-linked impact candidates for a tracker task"
    )
    p.add_argument("--task", required=True, help="Tracker task ID, for example T-123")
    p.set_defaults(func=cmd_apicm_impact)
    proposal = apicm_commands.add_parser(
        "proposal", help="Review local APICM knowledge-update proposals"
    ).add_subparsers(dest="action", required=True)
    p = proposal.add_parser("list", help="List local APICM proposals")
    p.add_argument(
        "--status",
        choices=("accepted", "accepting", "deferred", "pending", "rejected", "superseded"),
        help="Filter proposals by review status",
    )
    p.set_defaults(func=cmd_apicm_proposal)
    p = proposal.add_parser("show", help="Show a local APICM proposal")
    p.add_argument("id")
    p.set_defaults(func=cmd_apicm_proposal)
    p = proposal.add_parser(
        "create", help="Create a pending proposal from a repository-relative draft record"
    )
    p.add_argument("--record", required=True, help="Repository-relative JSON draft record path")
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.set_defaults(func=cmd_apicm_proposal)
    p = proposal.add_parser(
        "repair", help="Propose a repair to a pending invalidation"
    )
    p.add_argument("id", help="Pending invalidation proposal ID")
    p.add_argument("--record", required=True, help="Repository-relative JSON draft record path")
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.set_defaults(func=cmd_apicm_proposal)
    p = proposal.add_parser(
        "review-batch",
        help="Preview and accept citation-refresh proposals in one owner-confirmed batch",
    )
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.add_argument(
        "--exclude",
        action="append",
        default=[],
        help="Exclude a citation-refresh proposal from this batch",
    )
    p.set_defaults(func=cmd_apicm_proposal)
    p = proposal.add_parser(
        "defer", help="Defer a pending proposal with an owner/delegate rationale"
    )
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
    p.add_argument("--reason", required=True, help="Why this proposal is deferred")
    p.set_defaults(func=cmd_apicm_proposal)
    for action in ("accept", "reject"):
        p = proposal.add_parser(action, help="Human only; interactive confirmation required")
        p.add_argument("id")
        p.add_argument("--by", required=True, help="Configured APICM owner or delegate")
        if action == "reject":
            p.add_argument("--note", required=True, help="Reason for rejecting the proposal")
        p.set_defaults(func=cmd_apicm_proposal)
    p = apicm_commands.add_parser("enable", help="Enable APICM (human only)")
    p.add_argument("--by", required=True, help="Name of the product owner")
    p.add_argument("--delegate", action="append", default=[], help="Name a knowledge-review delegate")
    p.add_argument("--exclude", action="append", default=[], help="Exclude a repository-relative path")
    p.set_defaults(func=cmd_apicm_configure)
    p = apicm_commands.add_parser("disable", help="Disable APICM (human only)")
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_apicm_configure)

    p = sub.add_parser("phase", help="Move to a lifecycle phase (gate-checked)")
    p.add_argument("phase", choices=PHASES)
    p.set_defaults(func=cmd_phase)

    gate = sub.add_parser("gate", help="Human approval gates").add_subparsers(dest="action", required=True)
    p = gate.add_parser("request")
    p.add_argument("gate")
    p.add_argument("--artifact", action="append", required=True, help="Evidence file for review (repeatable)")
    p.add_argument("--summary", required=True)
    add_qa_readiness_scope(p)
    p.add_argument("--skip-qa", action="store_true", help="Skip advisory QA for a G4 request; cannot skip strict checks")
    p.add_argument("--qa-by", help="Name of the person recording the advisory QA skip")
    p.set_defaults(func=cmd_gate_request)
    for name, func in (("approve", cmd_gate_approve), ("reject", cmd_gate_reject)):
        p = gate.add_parser(name, help="Human only; interactive confirmation required")
        p.add_argument("gate")
        p.add_argument("--by", required=True)
        p.add_argument("--note", required=(name == "reject"))
        p.set_defaults(func=func)
    p = gate.add_parser("check", help="Exit 0 only if the gate is approved")
    p.add_argument("gate")
    p.set_defaults(func=cmd_gate_check)
    p = gate.add_parser("evidence", help="Generate a deterministic, read-only gate evidence packet")
    p.add_argument("gate")
    p.add_argument("--out", help="Output directory inside the project")
    p.set_defaults(func=cmd_gate_evidence)

    baseline = sub.add_parser("baseline", help="Inspect approved G1 requirement snapshots").add_subparsers(
        dest="action", required=True
    )
    p = baseline.add_parser("list")
    p.set_defaults(func=cmd_baseline_list)
    p = baseline.add_parser("show")
    p.add_argument("id")
    p.set_defaults(func=cmd_baseline_show)
    p = baseline.add_parser("edition", help="Generate an approved SRS edition from a verified baseline")
    p.add_argument("id")
    p.set_defaults(func=cmd_baseline_edition)
    p = baseline.add_parser("diff")
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--format", choices=("json", "md", "business"), default="json")
    p.set_defaults(func=cmd_baseline_diff)

    cr = sub.add_parser("cr", help="Track and review requirement changes").add_subparsers(
        dest="action", required=True
    )
    p = cr.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--requester", required=True)
    p.add_argument("--reason", required=True)
    p.add_argument("--req", action="append", required=True, help="Affected or planned requirement ID (repeatable)")
    p.set_defaults(func=cmd_cr_add)
    p = cr.add_parser("import", help="Import a pre-registry change request as historical")
    p.add_argument("id")
    p.add_argument("--requester", required=True)
    p.add_argument("--decided-on", required=True)
    p.add_argument("--req", action="append", required=True, help="Affected requirement ID (repeatable)")
    p.add_argument("--commit", help="Optional source Git commit SHA")
    p.set_defaults(func=cmd_cr_import)
    p = cr.add_parser("list")
    p.set_defaults(func=cmd_cr_list)
    p = cr.add_parser("triage", help="Record BA triage for a submitted or deferred request")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named BA triage owner")
    p.add_argument("--priority", required=True, help="Triage priority label")
    p.add_argument("--urgency", required=True, help="Triage urgency label")
    p.set_defaults(func=cmd_cr_triage)
    for action in ("defer", "withdraw"):
        p = cr.add_parser(action, help=f"{action.capitalize()} a triaged change request")
        p.add_argument("id")
        p.add_argument("--by", required=True, help="Named disposition owner")
        p.add_argument("--rationale", required=True, help="Why the request is deferred or withdrawn")
        p.set_defaults(func=cmd_cr_disposition, action=action)
    p = cr.add_parser("impact")
    p.add_argument("id")
    p.add_argument("--path", action="append", default=[], metavar="REPO_PATH",
                   help="Include a repository-relative source or test file (repeatable)")
    p.add_argument("--gate-impact", action="append", nargs=2, metavar=("GATE", "IMPACT"), default=[],
                   help="G1, G2 or G3, followed by unchanged, affected or unknown (repeatable)")
    p.add_argument("--rationale", help="Document the artifact and risk assessment for this approved change")
    p.set_defaults(func=cmd_cr_impact)
    p = cr.add_parser("timing", help="Report recorded cycle-time intervals without inferring missing durations")
    p.add_argument("id", help="Change request ID")
    p.add_argument("--out", help="Repository-relative Markdown report path")
    p.set_defaults(func=cmd_cr_timing)
    p = cr.add_parser("classify", help="Human only; classify an approved CR as requirement-neutral")
    p.add_argument("id")
    p.add_argument("--classification", choices=["requirement-neutral"], required=True)
    p.add_argument("--by", required=True)
    p.add_argument("--rationale", required=True)
    p.set_defaults(func=cmd_cr_classify)
    for action in ("approve", "reject"):
        p = cr.add_parser(action, help="Human only; interactive confirmation required")
        p.add_argument("id")
        p.add_argument("--by", required=True)
        p.add_argument("--note", required=action == "reject")
        p.set_defaults(func=cmd_cr_decide)

    clarification = sub.add_parser(
        "clarification", help="Record behavior-preserving requirement addenda"
    ).add_subparsers(dest="action", required=True)
    p = clarification.add_parser("add", help="Record an immutable, human-confirmed addendum")
    p.add_argument("--cr", required=True, help="Human-approved clarification-only change request")
    p.add_argument("--req", action="append", required=True, help="Requirement in the complete CR scope")
    p.add_argument("--baseline", required=True, help="Approved baseline containing the requirements")
    p.add_argument("--original-context", required=True, help="Original wording and context")
    p.add_argument("--clarification", required=True, help="Clarifying wording that preserves behavior")
    p.add_argument("--rationale", required=True, help="Why intent, scope and acceptance behavior are unchanged")
    p.add_argument("--by", required=True, help="Named human reviewer")
    p.set_defaults(func=cmd_clarification_add)
    p = clarification.add_parser("list", help="List integrity-verified clarification addenda")
    p.set_defaults(func=cmd_clarification_list)

    req = sub.add_parser("req", help="Requirements register").add_subparsers(dest="action", required=True)
    p = req.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--id")
    p.add_argument("--type", choices=REQ_TYPES, default="functional")
    p.add_argument("--priority", choices=REQ_PRIORITIES, default="must")
    p.add_argument("--source", help="Where it came from, e.g. requirements/spec.md#login")
    p.add_argument("--area", help="Optional requirement subject area")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.add_argument("--rationale", help="Why this requirement is needed")
    p.add_argument("--verification", choices=REQ_VERIFICATION_METHODS, help="How this requirement will be verified")
    p.add_argument("--acceptance", action="append", help="Acceptance criterion (repeatable)")
    p.set_defaults(func=cmd_req_add)
    p = req.add_parser("update")
    p.add_argument("id")
    p.add_argument("--title")
    p.add_argument("--type", choices=REQ_TYPES)
    p.add_argument("--priority", choices=REQ_PRIORITIES)
    p.add_argument("--source")
    p.add_argument("--area", help="Set the requirement subject area")
    p.add_argument("--rationale", help="Why this requirement is needed")
    p.add_argument("--verification", choices=REQ_VERIFICATION_METHODS, help="How this requirement will be verified")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.add_argument("--status", choices=["removed"])
    acceptance = p.add_mutually_exclusive_group()
    acceptance.add_argument("--acceptance", action="append", help="Append an acceptance criterion (repeatable)")
    acceptance.add_argument("--replace-acceptance", action="append", help="Replace acceptance criteria (repeatable)")
    p.set_defaults(func=cmd_req_update)
    p = req.add_parser("maturity", help="Set requirement maturity and deferral metadata")
    p.add_argument("id")
    p.add_argument("--value", choices=REQ_MATURITIES, required=True)
    p.add_argument("--defer-reason", help="Rationale for deferring the requirement")
    p.add_argument("--target-release", help="Target release for the deferred requirement")
    p.add_argument("--clear-deferral", action="store_true", help="Reactivate a deferred requirement")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.set_defaults(func=cmd_req_maturity)
    p = req.add_parser("owner", help="Assign or remove a requirement owner")
    p.add_argument("id")
    owner_action = p.add_mutually_exclusive_group(required=True)
    owner_action.add_argument("--add", help="Add an owner")
    owner_action.add_argument("--remove", help="Remove an owner")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.set_defaults(func=cmd_req_owner)
    p = req.add_parser("endorse", help="Record an assigned owner's endorsement or change request")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Assigned requirement owner")
    p.add_argument("--decision", choices=REQ_ENDORSEMENT_DECISIONS, required=True)
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.set_defaults(func=cmd_req_endorse)
    p = req.add_parser("list")
    p.add_argument("--status", choices=REQ_STATUSES)
    p.add_argument("--area", help="Filter by subject area (case-insensitive)")
    p.set_defaults(func=cmd_req_list)
    p = req.add_parser("history")
    p.add_argument("id")
    p.set_defaults(func=cmd_req_history)
    p = req.add_parser("report", help="Generate the requirements history report")
    p.add_argument("--out", default=REQUIREMENTS_HISTORY_REPORT,
                   help=f"Markdown output path relative to the project root (default: {REQUIREMENTS_HISTORY_REPORT})")
    p.set_defaults(func=cmd_req_report)
    rounds = req.add_parser(
        "round", help="Capture immutable requirement discussion rounds and compare them"
    ).add_subparsers(dest="round_action", required=True)
    p = rounds.add_parser("capture", help="Capture the current requirements discussion state")
    p.add_argument("--label", required=True, help="Unique, human-readable discussion-round label")
    p.add_argument("--summary", help="Optional summary of the discussion round")
    p.set_defaults(func=cmd_req_round_capture)
    p = rounds.add_parser("diff", help="Compare two integrity-verified discussion rounds")
    p.add_argument("old", help="Earlier round ID, for example RD-001")
    p.add_argument("new", help="Later round ID, for example RD-002")
    p.set_defaults(func=cmd_req_round_diff)

    discussion = sub.add_parser(
        "discussion", help="Manage requirement questions and decisions"
    ).add_subparsers(dest="discussion_type", required=True)
    questions = discussion.add_parser("question", help="Manage linked requirement questions").add_subparsers(
        dest="action", required=True
    )
    p = questions.add_parser("add")
    p.add_argument("--text", required=True)
    p.add_argument("--req", action="append", required=True, help="Affected requirement ID (repeatable)")
    p.add_argument("--source", required=True, help="Source of the question, e.g. meeting or workshop")
    p.add_argument("--owner", required=True, help="Named person responsible for resolving the question")
    blocking = p.add_mutually_exclusive_group(required=True)
    blocking.add_argument("--blocking", dest="blocking", action="store_true")
    blocking.add_argument("--non-blocking", dest="blocking", action="store_false")
    p.add_argument("--default", help="Optional recommended answer; not an accepted assumption")
    p.set_defaults(func=cmd_discussion_question_add)
    p = questions.add_parser("answer")
    p.add_argument("id")
    p.add_argument("--answer", required=True)
    p.add_argument("--by", required=True, help="Named responder")
    p.set_defaults(func=cmd_discussion_question_answer)
    p = questions.add_parser("reopen")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named owner reopening the question")
    p.add_argument("--rationale", required=True)
    p.set_defaults(func=cmd_discussion_question_reopen)
    p = questions.add_parser("list")
    p.set_defaults(func=cmd_discussion_question_list)
    decisions = discussion.add_parser("decision", help="Manage linked requirement decisions").add_subparsers(
        dest="action", required=True
    )
    p = decisions.add_parser("add")
    p.add_argument("--outcome", required=True)
    p.add_argument("--rationale", required=True)
    p.add_argument("--by", required=True, help="Named decision maker")
    p.add_argument("--req", action="append", default=[], help="Affected requirement ID (repeatable)")
    p.add_argument("--question", action="append", default=[], help="Related question ID (repeatable)")
    p.set_defaults(func=cmd_discussion_decision_add)
    p = decisions.add_parser("update")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named decision maker recording the update")
    p.add_argument("--outcome")
    p.add_argument("--rationale")
    p.set_defaults(func=cmd_discussion_decision_update)
    p = decisions.add_parser("list")
    p.set_defaults(func=cmd_discussion_decision_list)

    milestone = sub.add_parser("milestone", help="Delivery milestone tracking").add_subparsers(
        dest="action", required=True
    )
    p = milestone.add_parser("add", help="Add a delivery milestone")
    p.add_argument("--id", required=True, help="Stable milestone ID, for example M6")
    p.add_argument("--title", required=True)
    p.add_argument("--due", help="Optional due date (YYYY-MM-DD)")
    p.set_defaults(func=cmd_milestone_add)
    p = milestone.add_parser("list", help="List milestones and task counts by status")
    p.set_defaults(func=cmd_milestone_list)

    task = sub.add_parser("task", help="Backlog and task tracking").add_subparsers(dest="action", required=True)
    p = task.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--type", choices=TASK_TYPES, default="feature")
    p.add_argument("--req", action="append", help="Requirement id (repeatable)")
    p.add_argument("--cr", action="append", help="Related change request ID (repeatable)")
    p.add_argument("--depends", action="append", help="Task id this depends on (repeatable)")
    p.add_argument("--milestone", help="Delivery milestone ID")
    p.add_argument("--estimate")
    p.add_argument("--ui", action=argparse.BooleanOptionalAction, help="Classify as UI or non-UI work")
    p.set_defaults(func=cmd_task_add)
    p = task.add_parser("update")
    p.add_argument("id")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.add_argument("--cr", action="append", help="Add a related change request ID (repeatable)")
    p.add_argument("--milestone", help="Assign the task to a delivery milestone")
    p.add_argument("--evidence", action="append", help="Verification evidence, e.g. test command + result")
    p.add_argument(
        "--autonomous", action="store_true",
        help="Complete without review only when the current G3 eligibility checks pass",
    )
    p.add_argument("--note")
    docs_outcome = p.add_mutually_exclusive_group()
    docs_outcome.add_argument("--docs-updated", action="append", metavar="PATH",
                              help="Updated repository-relative documentation file (repeatable)")
    docs_outcome.add_argument("--docs-not-needed", metavar="REASON",
                              help="Reason no documentation update is needed")
    p.add_argument("--ui", action=argparse.BooleanOptionalAction, help="Classify as UI or non-UI work")
    p.set_defaults(func=cmd_task_update)
    p = task.add_parser("impact", help="Record an owner assessment of a task and approved change request")
    p.add_argument("id")
    p.add_argument("--cr", required=True, help="Approved change request ID")
    p.add_argument("--decision", choices=TASK_IMPACT_DECISIONS, required=True)
    p.add_argument("--by", required=True, help="Named owner making the impact assessment")
    p.add_argument("--rationale", required=True, help="Reason for the assessment")
    p.set_defaults(func=cmd_task_impact)
    p = task.add_parser("list")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.set_defaults(func=cmd_task_list)
    batch = task.add_parser("batch", help="Plan and authorize one-use task batches")
    batch_actions = batch.add_subparsers(dest="batch_action", required=True)
    p = batch_actions.add_parser("plan", help="Create a batch plan bound to the approved G3 scope")
    p.add_argument("--task", action="append", required=True, help="Approved task ID (repeatable)")
    p.add_argument(
        "--scope", action="append", required=True, metavar="TASK=PATH",
        help="Exact repository-relative file path for a selected task (repeatable per task)",
    )
    p.set_defaults(func=cmd_task_batch_plan)
    p = batch_actions.add_parser("authorize", help="Authorize one batch after typed confirmation")
    p.add_argument("id")
    p.add_argument("--by", required=True, help="Named owner authorizing this batch")
    p.set_defaults(func=cmd_task_batch_authorize)
    p = batch_actions.add_parser("run", help="Start or advance one task in an authorized batch")
    p.add_argument("id")
    p.set_defaults(func=cmd_task_batch_run)
    p = batch_actions.add_parser("status", help="Show batch progress and exact file scopes")
    p.add_argument("id", nargs="?")
    p.set_defaults(func=cmd_task_batch_status)
    p = batch_actions.add_parser("stop", help="Stop an active batch and preserve outstanding work")
    p.add_argument("id")
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_task_batch_stop)

    project = sub.add_parser(
        "project", help="Configure the optional GitHub Project v2 target"
    ).add_subparsers(dest="action", required=True)
    p = project.add_parser("set", help="Save the default GitHub Project target")
    p.add_argument("target", help="OWNER/NUMBER")
    p.set_defaults(func=cmd_project_set)
    p = project.add_parser("show", help="Show the saved GitHub Project target")
    p.set_defaults(func=cmd_project_show)
    p = project.add_parser("clear", help="Clear the saved GitHub Project target")
    p.set_defaults(func=cmd_project_clear)

    dep = sub.add_parser("deploy", help="Deployment approvals").add_subparsers(dest="action", required=True)
    p = dep.add_parser("request")
    p.add_argument("--env", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--plan", required=True, help="Deployment plan document")
    add_qa_readiness_scope(p)
    p.add_argument("--skip-qa", action="store_true", help="Skip advisory QA for this request; cannot skip strict checks")
    p.add_argument("--qa-by", help="Name of the person recording the advisory QA skip")
    p.set_defaults(func=cmd_deploy_request)
    p = dep.add_parser("approve", help="Human only; interactive confirmation required")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_deploy_approve)
    p = dep.add_parser("supersede", help="Retire an unused approval; human confirmation required")
    p.add_argument("id")
    p.add_argument("--replacement", required=True, help="Later successful deployment ID")
    p.add_argument("--by", required=True)
    p.add_argument("--reason", required=True)
    p.set_defaults(func=cmd_deploy_supersede)
    p = dep.add_parser("check", help="Exit 0 only if the deployment is approved")
    p.add_argument("id")
    p.set_defaults(func=cmd_deploy_check)
    p = dep.add_parser("record")
    p.add_argument("id")
    p.add_argument("--result", choices=DEPLOY_RESULTS, required=True)
    p.add_argument("--evidence", required=True)
    p.set_defaults(func=cmd_deploy_record)
    p = dep.add_parser("list")
    p.set_defaults(func=cmd_deploy_list)

    issues = sub.add_parser("issues", help="Mirror SDLC work to GitHub (needs gh)").add_subparsers(
        dest="action", required=True
    )
    p = issues.add_parser(
        "import", help="Preview or import an explicitly selected GitHub issue"
    )
    p.add_argument("--repo", required=True, help="OWNER/REPO")
    p.add_argument("--number", required=True, type=int, help="GitHub issue number")
    p.add_argument("--apply", action="store_true", help="Create a local task after confirming its mapping")
    p.add_argument("--type", choices=TASK_TYPES, help="Owner-selected local task type")
    p.add_argument("--req", action="append", help="Owner-selected requirement link (repeatable)")
    p.add_argument("--ui", action=argparse.BooleanOptionalAction, help="Classify as UI or non-UI work")
    p.set_defaults(func=cmd_issues_import)

    p = issues.add_parser(
        "sync", help="Reconcile GitHub issues, labels and milestones from the tracker"
    )
    p.add_argument("--repo", help="OWNER/REPO (default: the current git remote)")
    p.add_argument(
        "--project", help="GitHub Project OWNER/NUMBER (overrides the saved project target)"
    )
    p.add_argument("--dry-run", action="store_true", help="Show what would change without touching GitHub")
    p.add_argument("--checkpoint", default="manual", help="Sync checkpoint label recorded with pending outcomes")
    p.add_argument("--skip-qa", action="store_true", help="Leave QA defect details untouched for this run")
    p.add_argument("--grant", dest="grant_id", metavar="AG-ID", help="Apply a fresh in-scope plan under this GitHub sync grant")
    p.set_defaults(func=cmd_issues_sync)
    pending = issues.add_parser(
        "pending", help="Record and inspect unresolved GitHub sync actions"
    ).add_subparsers(dest="pending_action", required=True)
    p = pending.add_parser(
        "record", help="Record a declined or unapplied dry-run preview without applying it"
    )
    p.add_argument("--repo", required=True, help="OWNER/REPO")
    p.add_argument("--project", default="", help="GitHub Project OWNER/NUMBER, if applicable")
    p.add_argument("--checkpoint", required=True, help="Batch, G4, deployment, or other checkpoint")
    p.add_argument("--decision", choices=("declined", "unapplied"), required=True)
    p.add_argument("--preview-sha256", required=True)
    p.add_argument("--records-sha256", required=True)
    p.add_argument("--action-id", action="append", required=True, help="Pending action ID from the dry-run")
    p.set_defaults(func=cmd_issues_pending_record)
    p = pending.add_parser("list", help="List pending and resolved sync outcomes")
    p.add_argument("--status", choices=("pending", "resolved"))
    p.set_defaults(func=cmd_issues_pending_list)
    p = pending.add_parser(
        "verify",
        help="Read-only verify pending sync postconditions and resolve only confirmed actions",
    )
    p.set_defaults(func=cmd_issues_pending_verify)

    state = sub.add_parser("state", help="Manage local tracker state").add_subparsers(
        dest="action", required=True
    )
    p = state.add_parser(
        "reconcile", help="Preview or apply a conflict-safe tracker merge"
    )
    p.add_argument(
        "--apply",
        action="store_true",
        help="Write the validated conflict-free result to the worktree without staging it",
    )
    p.set_defaults(func=cmd_state_reconcile)

    p = sub.add_parser("handover", help="Plan a local product handover")
    handover_sub = p.add_subparsers(dest="action", required=True)
    p = handover_sub.add_parser("plan", help="Preview a committed snapshot without exporting")
    p.add_argument("--out", required=True, help="New plan file outside the source repository")
    p.add_argument("--destination", required=True, help="New export directory outside the source repository")
    p.add_argument("--include", action="append", default=[], help="Explicit include path or glob (repeatable)")
    p.add_argument("--exclude", action="append", default=[], help="Explicit exclude path or glob (repeatable)")
    p.add_argument("--review-reference", action="append", default=[],
                   help="Owner-reviewed uncertain dependency ID from a prior preview (repeatable)")
    p.set_defaults(func=cmd_handover_plan)
    p = handover_sub.add_parser("export", help="Confirm and write a reviewed product snapshot")
    p.add_argument("--plan", required=True, help="Reviewed external plan file")
    p.set_defaults(func=cmd_handover_export)
    p = handover_sub.add_parser("verify", help="Verify an exported product against its plan")
    p.add_argument("--plan", required=True, help="Reviewed external plan file")
    p.add_argument("--report", required=True, help="New report file outside the source and export")
    p.set_defaults(func=cmd_handover_verify)

    p = sub.add_parser("trace", help="Requirement -> task -> test traceability matrix")
    p.add_argument("--out", help="Write markdown to this path (relative to project root)")
    p.add_argument("--skip-qa", action="store_true", help="Omit optional QA design coverage for this report")
    p.set_defaults(func=cmd_trace)

    verify = sub.add_parser("verify", help="Manage product verification commands").add_subparsers(
        dest="action", required=True
    )
    p = verify.add_parser("add", help="Register a command without executing it")
    p.add_argument("name")
    p.add_argument("--kind", choices=("build", "test", "lint"), required=True)
    p.add_argument("--argv", nargs=2, metavar=("PLATFORM", "JSON"), action="append", required=True)
    p.add_argument("--cwd", default=".")
    p.add_argument("--timeout", type=int, default=600)
    p.add_argument("--env", action="append", default=[], metavar="NAME")
    effects = p.add_mutually_exclusive_group()
    effects.add_argument("--effect", choices=VERIFICATION_EFFECTS, action="append")
    effects.add_argument("--no-effects", action="store_true", help="Declare no known side effects")
    p.set_defaults(func=cmd_verification_registry)
    verify.add_parser("list").set_defaults(func=cmd_verification_registry)
    p = verify.add_parser(
        "fingerprint", help="Fingerprint a configured command and its trusted inputs for isolated reuse"
    )
    p.add_argument("name")
    p.set_defaults(func=cmd_verification_registry)
    p = verify.add_parser("remove")
    p.add_argument("name")
    p.set_defaults(func=cmd_verification_registry)
    p = verify.add_parser("run", help="Run a configured command with per-run authorization or a valid isolated grant")
    p.add_argument("name")
    p.add_argument("--grant", dest="grant_id", metavar="AG-ID")
    p.add_argument("--session", help="Work-session ID bound to the verification grant")
    p.add_argument("--task", help="Link this result to an in-progress task and active batch")
    p.add_argument(
        "--stage", choices=("focused", "release"), default="focused",
        help="Keep implementation checks focused or bind a release regression to the current candidate",
    )
    p.set_defaults(func=cmd_verification_run)

    autonomy = sub.add_parser("autonomy", help="Manage owner-controlled profiles and scoped grants")
    autonomy_sub = autonomy.add_subparsers(dest="action", required=True)
    autonomy_sub.add_parser("status", help="Show the profile and recorded grants").set_defaults(func=cmd_autonomy)
    p = autonomy_sub.add_parser("set-profile")
    p.add_argument("profile", choices=AUTONOMY_PROFILES)
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_autonomy)
    p = autonomy_sub.add_parser("grant-sync")
    p.add_argument("--repository", required=True, metavar="OWNER/REPO")
    p.add_argument("--project", required=True, metavar="OWNER/NUMBER")
    p.add_argument("--authorization-fingerprint", help="Must match the active GitHub identity and scopes; omit to capture them")
    p.add_argument("--create-issues", action="store_true")
    p.add_argument("--field", action="append", default=[], metavar="ISSUE_OR_PROJECT:FIELD")
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_autonomy)
    p = autonomy_sub.add_parser("grant-verify")
    p.add_argument("--command-fingerprint", required=True)
    p.add_argument("--input-fingerprint", required=True)
    p.add_argument("--session", required=True, help="Non-secret work-session identifier")
    p.add_argument("--expires-at", required=True, help="UTC cutoff; does not extend the work session")
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_autonomy)
    p = autonomy_sub.add_parser("revoke")
    p.add_argument("grant_id")
    p.add_argument("--reason", required=True)
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_autonomy)

    evidence = sub.add_parser("evidence", help="Manage external CI/CD evidence references").add_subparsers(
        dest="action", required=True
    )
    p = evidence.add_parser("add", help="Record an external evidence reference without fetching it")
    p.add_argument("--kind", required=True, help="Evidence kind, e.g. build, test or deployment")
    p.add_argument("--source", required=True, help="Provider or source label")
    p.add_argument("--url", required=True, help="HTTPS link without embedded credentials")
    p.add_argument("--source-revision", required=True, help="Exact source revision associated with the evidence")
    p.add_argument("--provenance-status", choices=("observed", "unverified"), required=True)
    p.add_argument("--recorded-by", required=True, help="Person recording or observing the source evidence")
    p.add_argument("--run-id", help="Optional provider run identifier")
    p.add_argument("--source-result", dest="source_reported_result", help="Optional source-reported result")
    p.add_argument("--cr", action="append", default=[], help="Related change request ID (repeatable)")
    p.add_argument("--task", action="append", default=[], help="Related task ID (repeatable)")
    p.add_argument("--deployment", action="append", default=[], help="Related deployment ID (repeatable)")
    p.set_defaults(func=cmd_external_evidence)
    evidence.add_parser("list", help="List recorded external evidence references").set_defaults(
        func=cmd_external_evidence
    )

    p = sub.add_parser("validate", help="Check state consistency; exit 1 on errors")
    p.set_defaults(func=cmd_validate)

    security = sub.add_parser("security", help="Security policy and human risk decisions")
    security_sub = security.add_subparsers(dest="security_command", required=True)
    decision = security_sub.add_parser("decision", help="Record a human security decision")
    decision_sub = decision.add_subparsers(dest="decision_command", required=True)
    p = decision_sub.add_parser("record", help="Accept a specific High/Critical finding")
    p.add_argument("--profile", required=True, help="Enforcement profile YAML path")
    p.add_argument("--report", required=True, help="SARIF report containing the finding")
    p.add_argument("--finding", required=True, help="Normalized finding fingerprint")
    p.add_argument("--owner", required=True)
    p.add_argument("--rationale", required=True)
    p.add_argument("--mitigation", required=True)
    p.add_argument("--expires", required=True, help="Expiry date (YYYY-MM-DD)")
    p.add_argument("--by", required=True, help="Human approver")
    p.set_defaults(func=cmd_security_decision_record)
    p = decision_sub.add_parser(
        "acknowledge-incomplete",
        help="Acknowledge an incomplete scan for one exact report",
    )
    p.add_argument("--profile", required=True, help="Enforcement profile YAML path")
    p.add_argument("--report", required=True, help="Incomplete SARIF report")
    p.add_argument("--owner", required=True)
    p.add_argument("--rationale", required=True)
    p.add_argument("--by", required=True, help="Human approver")
    p.set_defaults(func=cmd_security_decision_acknowledge_incomplete)

    policy = security_sub.add_parser("policy", help="Evaluate configured security policy")
    policy_sub = policy.add_subparsers(dest="policy_command", required=True)
    p = policy_sub.add_parser("check", help="Check a SARIF report against the profile")
    p.add_argument("--profile", required=True, help="Security profile YAML path")
    p.add_argument("--report", required=True, help="SARIF report path")
    p.set_defaults(func=cmd_security_policy_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except SdlcError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
