#!/usr/bin/env python3
"""sdlc - persistent lifecycle state for the Agentic SDLC framework.

Tracks phase, human approval gates, requirements, tasks, deployments and an
audit history under `.sdlc/`. Standard library only.

    python sdlc/tools/sdlc.py --help
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STATE_DIR = ".sdlc"
BASELINE_DIR = "docs/requirements/baselines"
REQUIREMENTS_ARTIFACT = f"{STATE_DIR}/requirements.json"
CR_FILENAME = "change_requests.json"
CR_ARTIFACT = f"{STATE_DIR}/{CR_FILENAME}"
CR_DOCS_DIR = "docs/requirements/changes"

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
GATE_ORDER = list(GATES)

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

REQ_PRIORITIES = ["must", "should", "could", "wont"]
REQ_TYPES = ["functional", "non-functional", "constraint"]
REQ_VERIFICATION_METHODS = ("test", "inspection", "analysis", "demonstration")
VAGUE_REQ_TERMS = re.compile(r"\b(?:fast|user-friendly|etc|tbd|as appropriate|and/or)\b", re.IGNORECASE)
REQ_STATUSES = ["draft", "baselined", "change-pending", "removed"]
TASK_TYPES = ["feature", "change", "bug", "test", "doc", "chore", "deploy"]
TASK_STATUSES = ["todo", "in-progress", "review", "done", "blocked", "cancelled"]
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


class Store:
    def __init__(self, root: Path):
        self.root = root
        self.dir = root / STATE_DIR

    def _load(self, name: str):
        return json.loads((self.dir / name).read_text(encoding="utf-8"))

    def _save(self, name: str, data) -> None:
        path = self.dir / name
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        tmp.replace(path)

    def load_all(self):
        self.project = self._load("project.json")
        self.requirements = self._load("requirements.json")
        self.tasks = self._load("tasks.json")
        try:
            self.change_requests = self._load(CR_FILENAME)
        except FileNotFoundError:
            self.change_requests = []
        milestones_path = self.dir / "milestones.json"
        self.milestones = (
            json.loads(milestones_path.read_text(encoding="utf-8"))
            if milestones_path.exists()
            else []
        )
        return self

    def save_all(self) -> None:
        self._save("project.json", self.project)
        self._save("requirements.json", self.requirements)
        self._save("tasks.json", self.tasks)
        self._save("milestones.json", self.milestones)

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
            path = self.root / path
        if not path.exists():
            raise SdlcError(f"File not found: {path_str}")
        try:
            return path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            raise SdlcError(f"File must be inside the project: {path_str}")

    def gate(self, gate_id: str) -> dict:
        gate_id = gate_id.upper()
        if gate_id not in GATES:
            raise SdlcError(f"Unknown gate {gate_id}. Valid: {', '.join(GATE_ORDER)}")
        return self.project["gates"][gate_id]

    def approved(self, gate_id: str) -> bool:
        return self.project["gates"][gate_id]["status"] == "approved"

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


def analyze_project_fields(fields: list[dict], field_names: dict[str, str]) -> list[dict]:
    operations = []
    names = {}
    for field in fields:
        name = field.get("name")
        if isinstance(name, str):
            names.setdefault(name.casefold(), []).append(field)

    for key, kind in PROJECT_FIELDS.items():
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
                    for option in PROJECT_FIELD_OPTIONS[key]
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
        if any(len(option_names.get(option.casefold(), [])) > 1 for option in PROJECT_FIELD_OPTIONS[key]):
            raise SdlcError(f"GitHub Project field {name!r} has ambiguous option names.")
        missing = [
            option for option in PROJECT_FIELD_OPTIONS[key]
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
) -> None:
    project = load_github_project(target)
    fields = project.get("fields", {}).get("nodes") or []
    field_names = {name: name for name in PROJECT_FIELDS}
    field_names["Type"] = "Tracker Type"
    for name, existing_type in (("Milestone", "MILESTONE"), ("Estimate", "NUMBER")):
        if any(
            field.get("name") == name and project_field_type(field) == existing_type
            for field in fields
        ):
            field_names[name] = f"Tracker {name}"
    field_operations = analyze_project_fields(fields, field_names)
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

    for operation in field_operations:
        if operation["action"] == "create":
            detail = ""
            if operation.get("options"):
                detail = "; options: " + ", ".join(
                    option["name"] for option in operation["options"]
                )
            act(f"create Project field {operation['name']} ({operation['type']}{detail})")
            counts["project_fields_created"] += 1
        else:
            act(
                f"add options to Project field {operation['name']}: "
                + ", ".join(operation["added_options"])
            )
            counts["project_options_added"] += len(operation["added_options"])

    if not dry and field_operations:
        apply_project_field_operations(project["id"], field_operations)
        project = load_github_project(target)
        fields = project.get("fields", {}).get("nodes") or []
        remaining = analyze_project_fields(fields, field_names)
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
                act(f"add {issue_ref} to GitHub Project {target}")
                counts["project_items_added"] += 1
                project_item = {"id": project_item_id, "fieldValues": {"nodes": []}}

        current_values = project_item_field_values(project_item) if project_item else {}
        for key, kind in PROJECT_FIELDS.items():
            field_name = field_names[key]
            desired = record["project_values"].get(key)
            current = current_values.get(field_name)
            field = fields_by_name.get(field_name)

            if desired is None:
                if current is None:
                    continue
                act(f"clear {issue_ref} Project field {field_name}")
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
            act(f"set {issue_ref} Project field {field_name}={desired}")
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
    for d in DOC_DIRS:
        (root / d).mkdir(parents=True, exist_ok=True)

    sources = list(args.requirements or [])
    if not sources:
        sources = [
            p.relative_to(root).as_posix()
            for p in sorted((root / "requirements").iterdir())
            if p.is_file() and p.name.lower() not in {"readme.md", ".gitkeep"}
        ]
    store.dir.mkdir(parents=True, exist_ok=True)
    sources = [store.rel(s) for s in sources]

    store.project = {
        "name": args.name,
        "created_at": now(),
        "phase": "intake",
        "github_project": None,
        "requirement_sources": sources,
        "gates": {g: {"status": "not-requested"} for g in GATE_ORDER},
        "deployments": [],
    }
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
        print("No requirement document found yet. Put it in requirements/ and run /sdlc-intake.")
    return 0


def next_step(store: Store) -> str:
    p = store.project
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


def cmd_status(args) -> int:
    s = open_store(args)
    p = s.project
    print(f"Project : {p['name']}")
    print(f"Phase   : {p['phase']}")
    print(f"Sources : {', '.join(p['requirement_sources']) or '(none)'}")
    print("Gates   :")
    for gate_id in GATE_ORDER:
        g = p["gates"][gate_id]
        extra = f" by {g['decided_by']} {g['decided_at']}" if g.get("decided_by") else ""
        print(f"  {gate_id} {GATES[gate_id][0]:<36} {g['status']}{extra}")

    def counts(items, key):
        out: dict[str, int] = {}
        for it in items:
            out[it[key]] = out.get(it[key], 0) + 1
        return ", ".join(f"{k}={v}" for k, v in sorted(out.items())) or "none"

    print(f"Reqs    : {len(s.requirements)} ({counts(s.requirements, 'status')})")
    print(f"Tasks   : {len(s.tasks)} ({counts(s.tasks, 'status')})")
    print(f"Deploys : {len(p['deployments'])} ({counts(p['deployments'], 'status')})")
    print(f"Next    : {next_step(s)}")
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
    if s.rel(artifact) != artifact:
        raise SdlcError(f"Artifact no longer resolves to its reviewed path: {artifact}")
    path = s.root / artifact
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
    for cr in s.change_requests:
        ids = applied.get(cr["id"])
        if cr["status"] != "approved" or not ids:
            continue
        if issues := cr_audit_issues(cr, events):
            raise SdlcError(issues[0])
        missing = sorted(set(cr["requirements"]) - ids)
        if missing:
            raise SdlcError(f"{cr['id']} is partially applied; finish changes for {', '.join(missing)} before requesting G1.")
        changes.append(cr)
    return changes


def verify_cr_document(cr: dict, data: bytes) -> None:
    if artifact_digest(data, cr["document"]) != cr.get("document_hash"):
        raise SdlcError(f"{cr['id']} document changed after approval. Submit a new change request.")


def cmd_gate_request(args) -> int:
    s = open_store(args)
    gate_id = args.gate.upper()
    gate = s.gate(gate_id)
    for earlier in GATE_ORDER[: GATE_ORDER.index(gate_id)]:
        if not s.approved(earlier):
            raise SdlcError(f"{earlier} must be approved before requesting {gate_id}.")
    if gate_id == "G1" and not [r for r in s.requirements if r["status"] != "removed"]:
        raise SdlcError("Register requirements (req add) before requesting G1.")
    if gate_id == "G3" and not s.tasks:
        raise SdlcError("Add planned tasks (task add) before requesting G3.")
    if gate_id == "G4":
        open_tasks = [t["id"] for t in s.tasks if t["status"] not in ("done", "cancelled")]
        if open_tasks:
            raise SdlcError("All tasks must be done or cancelled before G4. Open: " + ", ".join(open_tasks))
    changes = changes_for_baseline(s) if gate_id == "G1" else []
    sources = [*args.artifact, REQUIREMENTS_ARTIFACT, *(cr["document"] for cr in changes)] if gate_id == "G1" else args.artifact
    artifacts = list(dict.fromkeys(s.rel(a) for a in sources))
    contents = {artifact: artifact_bytes(s, artifact) for artifact in artifacts}
    for cr in changes:
        verify_cr_document(cr, contents[cr["document"]])
    if gate_id == "G1" and CR_ARTIFACT not in contents:
        if not (s.root / CR_ARTIFACT).exists():
            s._save(CR_FILENAME, [])
        contents[CR_ARTIFACT] = artifact_bytes(s, CR_ARTIFACT)
        artifacts.append(CR_ARTIFACT)
    hashes = {artifact: artifact_digest(data, artifact) for artifact, data in contents.items()}
    gate.clear()
    gate.update(
        status="pending", summary=args.summary, artifacts=artifacts, artifact_hashes=hashes, requested_at=now()
    )
    s._save("project.json", s.project)
    s.log("gate-request", gate=gate_id, artifacts=artifacts, artifact_hashes=hashes, summary=args.summary)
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
    if decision == "approve":
        contents = verify_gate_artifacts(s, gate_id, gate)
        if gate_id == "G1":
            if REQUIREMENTS_ARTIFACT not in contents or CR_ARTIFACT not in contents:
                raise SdlcError("G1 request does not include the requirements and CR registers. Request G1 again.")
            if json.loads(contents[REQUIREMENTS_ARTIFACT]) != s.requirements:
                raise SdlcError("G1 requirements changed while being read. Request G1 again.")
            if json.loads(contents[CR_ARTIFACT]) != s.change_requests:
                raise SdlcError("G1 change requests changed while being read. Request G1 again.")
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
    s._save("project.json", s.project)
    s.log(f"gate-{decision}", gate=gate_id, by=by, note=args.note or "", at=decided_at,
          artifact_hashes=gate.get("artifact_hashes"), **baseline)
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
    print(f"{gate_id}: {status}")
    return 0 if status == "approved" else 1


# -------------------------------------------------------------- approved baselines

def baseline_events(s: Store) -> dict[str, dict]:
    return {e["baseline"]: e for e in s.history()
            if e["event"] == "gate-approve" and e.get("gate") == "G1" and e.get("baseline")}


def snapshot_baseline(s: Store, gate: dict, contents: dict[str, bytes], by: str, at: str, changes: list[dict]) -> dict:
    directory = s.root / BASELINE_DIR
    if directory.resolve() != directory:
        raise SdlcError(f"Baseline directory must not redirect to another path: {BASELINE_DIR}")
    baseline_id = next_id([{"id": key} for key in baseline_events(s)], "BL")
    target = directory / baseline_id
    manifest = {
        "version": 1,
        "id": baseline_id,
        "approved_by": by,
        "approved_at": at,
        "change_requests": [{key: cr[key] for key in ("id", "decided_by", "decided_at")} for cr in changes],
        "artifacts": {
            path: {"sha256": gate["artifact_hashes"][path], "bytes_sha256": hashlib.sha256(data).hexdigest()}
            for path, data in contents.items()
        },
    }
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    try:
        directory.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".staging-", dir=directory) as staging:
            snapshot = Path(staging) / baseline_id
            snapshot.mkdir()
            # Keep reviewed bytes stable across Git checkout settings.
            (snapshot / ".gitattributes").write_bytes(b"* -text -filter -ident !working-tree-encoding !eol\n")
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
    return {"baseline": baseline_id, "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
            "baselined_changes": [cr["id"] for cr in changes]}


def read_baseline(s: Store, baseline_id: str, event: dict) -> tuple[dict, list[dict]]:
    prefix = f"{BASELINE_DIR}/{baseline_id}"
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
        print(f"{baseline_id} approved by {manifest['approved_by']} {manifest['approved_at']}")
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


def baseline_requirements(requirements: list[dict]) -> dict[str, dict]:
    bookkeeping = {"status", "created_at", "updated_at", "revision", "history"}
    return {r["id"]: {key: value for key, value in r.items() if key not in bookkeeping}
            for r in requirements if r["status"] != "removed"}


def cmd_baseline_diff(args) -> int:
    s = open_store(args)
    _, old = load_baseline(s, args.old)
    _, new = load_baseline(s, args.new)
    before, after = baseline_requirements(old), baseline_requirements(new)
    changes = {rid: {"old": before.get(rid), "new": after.get(rid)}
               for rid in sorted(before.keys() | after.keys()) if before.get(rid) != after.get(rid)}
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
    reserved = [{"id": match[0].upper()} for path in (s.root / CR_DOCS_DIR).glob("*.md")
                if (match := re.match(r"CR-[0-9]+(?=-|\.md$)", path.name, re.IGNORECASE))]
    cr_id = next_id(s.change_requests + reserved, "CR")
    cr = {
        "id": cr_id, "title": title, "requester": requester, "reason": reason,
        "requirements": requirements, "document": f"{CR_DOCS_DIR}/{cr_id}.md",
        "status": "proposed", "created_at": now(),
    }
    s.change_requests.append(cr)
    s._save(CR_FILENAME, s.change_requests)
    s.log("cr-add", **cr)
    print(f"Added {cr_id} [proposed] {title}. Document: {cr['document']}")
    return 0


def cmd_cr_list(args) -> int:
    s = open_store(args)
    for cr in s.change_requests:
        print(f"{cr['id']} [{cr['status']}] {cr['title']}")
    if not s.change_requests:
        print("No tracked change requests.")
    return 0


def cmd_cr_impact(args) -> int:
    s = open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    ids = set(cr["requirements"])
    refs = re.compile(r"\bREQ-[0-9]+\b", re.IGNORECASE)
    test_refs = re.compile(r"(?<![A-Za-z0-9])req_([0-9]+)(?![A-Za-z0-9])", re.IGNORECASE)
    docs, tests, adrs, unreadable = [], [], [], []
    test_paths = (set((s.root / "tests").rglob("*")) | set((s.root / "test").rglob("*"))
                  | set((s.root / "sdlc" / "tools").glob("test_*.py")))
    paths = (set((s.root / "docs").rglob("*.md")) | set((s.root / "requirements").rglob("*.md"))
             | test_paths)
    for path in sorted(set(paths)):
        name = path.relative_to(s.root).as_posix()
        if (name.startswith(f"{BASELINE_DIR}/") or name == "docs/pm/traceability.md"
                or not path.is_file() or path.suffix not in (".md", ".py", ".js", ".ts", ".cs", ".java")
                or not path.resolve().is_relative_to(s.root)):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            unreadable.append(name)
            continue
        mentions = {ref.upper() for ref in refs.findall(text)}
        if path in test_paths:
            mentions.update(f"REQ-{number}" for number in test_refs.findall(text))
        if mentions & ids:
            group = adrs if name.startswith("docs/adr/") else tests if path in test_paths else docs
            group.append(name)
    known = {r["id"]: r for r in s.requirements}
    print(json.dumps({
        "change_request": cr["id"],
        "requirements": {rid: known.get(rid, {"status": "not-registered"}) for rid in sorted(ids)},
        "tasks_by_status": {status: [t["id"] for t in s.tasks if t["status"] == status
                                     and ids.intersection(t["requirements"])] for status in TASK_STATUSES},
        "candidate_tests": tests,
        "candidate_adrs": adrs,
        "candidate_documents": docs,
        "unreadable_candidates": unreadable,
        "deployments_to_review": s.project["deployments"],
    }, indent=2))
    return 0


def cmd_cr_decide(args) -> int:
    s = open_store(args)
    cr = s.find(s.change_requests, args.id, "change request")
    by = args.by.strip()
    if not by:
        raise SdlcError(f"{cr['id']} requires a non-blank approver name (--by).")
    if cr["status"] != "proposed":
        raise SdlcError(f"{cr['id']} is '{cr['status']}', not proposed.")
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
        "source": args.source or "",
        "acceptance": args.acceptance or [],
        "created_at": now(),
    }
    for field in ("rationale", "verification"):
        value = getattr(args, field)
        if value is not None:
            req[field] = value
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
    if args.acceptance:
        req["acceptance"] = list(req.get("acceptance", [])) + args.acceptance
    elif args.replace_acceptance:
        req["acceptance"] = args.replace_acceptance
    if args.status:
        req["status"] = args.status
    elif cr_id and req != old and req["status"] == "baselined":
        req["status"] = "change-pending"
    changed = record_requirement_revision(s, req, old, cr_id, "req-update")
    print(f"Updated {req['id']} ({', '.join(changed)}) -> status {req['status']}")
    return 0


def cmd_req_list(args) -> int:
    s = open_store(args)
    for r in s.requirements:
        if args.status and r["status"] != args.status:
            continue
        print(f"{r['id']:<8} {r['priority']:<6} {r['status']:<14} {r['type']:<14} {r['title']}")
    return 0


def cmd_req_history(args) -> int:
    s = open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    print(json.dumps({"id": req["id"], "revision": req.get("revision", 1),
                      "history": req.get("history", [])}, indent=2))
    return 0


# ---------------------------------------------------------------------- tasks

def require_requirements_approval(s: Store, action: str) -> None:
    if not s.approved("G1"):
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
        "depends_on": deps,
        "milestone": milestone_id,
        "estimate": args.estimate or "",
        "evidence": [],
        "notes": [],
        "created_at": now(),
        "updated_at": now(),
    }
    s.tasks.append(task)
    s.save_all()
    s.log("task-add", id=task["id"], title=args.title)
    print(f"Added {task['id']} [{args.type}] {args.title}")
    return 0


def cmd_task_update(args) -> int:
    s = open_store(args)
    if args.milestone or args.status in ("in-progress", "review", "done"):
        require_requirements_approval(s, "update task planning or work status")
    task = s.find(s.tasks, args.id, "task")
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
            pending.update(rid for cr in s.change_requests if cr["status"] == "approved"
                           for rid in cr["requirements"])
            affected = sorted(pending.intersection(task["requirements"]))
            if affected:
                raise SdlcError(f"{task['id']} is paused until G1 baselines changes to {', '.join(affected)}.")
        if args.status == "in-progress":
            blocked_by = [
                d for d in task.get("depends_on", [])
                if s.find(s.tasks, d, "task")["status"] not in ("done", "cancelled")
            ]
            if blocked_by:
                raise SdlcError(f"{task['id']} depends on unfinished task(s): {', '.join(blocked_by)}")
        if args.status == "done" and not task["evidence"]:
            raise SdlcError("A task can only be done with verification evidence (--evidence).")
        task["status"] = args.status
    task["updated_at"] = now()
    s.save_all()
    s.log(
        "task-update", id=task["id"], status=task["status"],
        milestone=task.get("milestone"), evidence=args.evidence or [],
    )
    print(f"{task['id']} -> {task['status']}")
    return 0


def cmd_task_list(args) -> int:
    s = open_store(args)
    for t in s.tasks:
        if args.status and t["status"] != args.status:
            continue
        reqs = ",".join(t["requirements"]) or "-"
        milestone = t.get("milestone") or "-"
        issue = f"  (#{t['issue']})" if t.get("issue") else ""
        print(
            f"{t['id']:<6} {t['status']:<12} {t['type']:<8} {reqs:<16} "
            f"{milestone:<6} {t['title']}{issue}"
        )
    return 0


# -------------------------------------------------------------- GitHub issues

ISSUE_LABEL = "sdlc"
ISSUE_CLOSED_STATUSES = ("done", "cancelled")
ISSUE_TYPES = ("epic", "feature", "task", "bug", "test", "doc", "chore", "deploy")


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


def descendant_tasks(s: Store, entity_id: str, parents: dict[str, str]) -> list[dict]:
    return [
        task for task in s.tasks
        if parents.get(task["id"]) == entity_id
        or parents.get(parents.get(task["id"], "")) == entity_id
    ]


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


def milestone_issue_body(s: Store, milestone: dict, parents: dict[str, str]) -> str:
    milestone_id = milestone["id"]
    tasks = descendant_tasks(s, milestone_id, parents)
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
    s: Store, requirement: dict, parents: dict[str, str]
) -> str:
    req_id = requirement["id"]
    tasks = descendant_tasks(s, req_id, parents)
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


def cmd_issues_sync(args) -> int:
    s = open_store(args)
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

    dry = args.dry_run
    counts = {
        "created": 0, "updated": 0, "closed": 0, "reopened": 0,
        "unchanged": 0, "linked": 0, "unlinked": 0, "milestones_created": 0,
        "milestones_updated": 0, "labels_created": 0, "labels_added": 0,
        "labels_removed": 0, "project_fields_created": 0,
        "project_options_added": 0, "project_items_added": 0,
        "project_fields_set": 0, "project_fields_cleared": 0,
    }

    def act(message: str) -> None:
        print(("[dry-run] " if dry else "") + message)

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
                act(f"create GitHub milestone {milestone_id}: {desired_title}{due_text}")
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
                continue

            changes = (
                existing.get("title") != desired_title
                or (existing.get("description") or "") != desired_description
                or existing.get("due_on") != desired_due
            )
            if changes:
                act(f"update GitHub milestone {milestone_id}: {desired_title}")
                counts["milestones_updated"] += 1
                if not dry:
                    command = [
                        "api", f"{endpoint}/{existing['number']}", "--method", "PATCH",
                        "-f", f"title={desired_title}",
                        "-f", f"description={desired_description}",
                        "-F", f"due_on={desired_due if desired_due else 'null'}",
                    ]
                    run_gh(command)

    milestone_by_id = {milestone["id"]: milestone for milestone in s.milestones}

    def milestone_title(milestone_id: str | None) -> str | None:
        milestone = milestone_by_id.get(milestone_id) if milestone_id else None
        return milestone["title"] if milestone else None

    records = []
    records.extend(
        {
            "id": milestone["id"],
            "title": issue_title(milestone["id"], milestone["title"]),
            "body": milestone_issue_body(s, milestone, parents),
            "task": None,
            "closed": issue_rollup_status(descendant_tasks(s, milestone["id"], parents)) == "Done",
            "labels": [ISSUE_LABEL, issue_type_label("epic")],
            "milestone": None,
        }
        for milestone in s.milestones
    )
    records.extend(
        {
            "id": requirement["id"],
            "title": issue_title(requirement["id"], requirement["title"]),
            "body": requirement_issue_body(s, requirement, parents),
            "task": None,
            "closed": issue_rollup_status(descendant_tasks(s, requirement["id"], parents)) == "Done",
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
        elif record["id"] in milestone_by_id:
            record["project_values"] = {
                "Status": issue_rollup_status(
                    descendant_tasks(s, record["id"], parents)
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
                    descendant_tasks(s, record["id"], parents)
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
        act(f"create label {label}")
        counts["labels_created"] += 1
        if not dry:
            run_gh([
                "label", "create", label, *repo, "--color", color,
                "--description", description,
            ])

    for record in records:
        task = record["task"]
        issue = (by_number.get(task.get("issue")) if task else None) or by_marker.get(record["id"])
        if issue and task and task.get("issue") != issue["number"] and not dry:
            task["issue"] = issue["number"]
        record["issue"] = issue
        title, body = record["title"], record["body"]

        if not issue:
            labels_text = ", ".join(record["labels"])
            milestone_text = (
                f", milestone {record['milestone']}" if record["milestone"] else ""
            )
            act(
                f"create issue for {record['id']}: {title} "
                f"(labels: {labels_text}{milestone_text})"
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
            if task:
                task["issue"] = number
            issue = {
                "number": number, "state": "OPEN", "title": title, "body": body,
                "labels": [{"name": label} for label in record["labels"]],
                "milestone": {"title": record["milestone"]} if record["milestone"] else None,
            }
            record["issue"] = issue

        number = str(issue["number"])
        content_changed = issue["title"] != title or _norm(issue.get("body")) != _norm(body)
        if content_changed:
            act(f"update #{number} ({record['id']})")
            counts["updated"] += 1

        current_labels = _label_names(issue)
        desired_labels = set(record["labels"])
        labels_to_add = sorted(desired_labels - current_labels)
        labels_to_remove = sorted(
            label for label in current_labels
            if _managed_issue_label(label) and label not in desired_labels
        )
        for label in labels_to_add:
            act(f"add label {label} to #{number} ({record['id']})")
            counts["labels_added"] += 1
        for label in labels_to_remove:
            act(f"remove label {label} from #{number} ({record['id']})")
            counts["labels_removed"] += 1

        current_milestone = issue.get("milestone")
        current_milestone_title = (
            current_milestone.get("title")
            if isinstance(current_milestone, dict) else None
        )
        milestone_changed = current_milestone_title != record["milestone"]
        if milestone_changed:
            if record["milestone"]:
                act(f"assign {record['id']} to GitHub milestone {record['milestone']}")
            else:
                act(f"remove milestone from #{number} ({record['id']})")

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

        changed = content_changed or bool(labels_to_add or labels_to_remove) or milestone_changed
        is_closed = issue["state"].upper() == "CLOSED"
        if record["closed"] and not is_closed:
            act(f"close #{number} ({record['id']} is complete or cancelled)")
            counts["closed"] += 1
            changed = True
            if not dry:
                run_gh(["issue", "close", number, *repo,
                        "--comment", f"Closed by `sdlc issues sync`: {record['id']} is closed in the tracker."])
        elif not record["closed"] and is_closed:
            act(f"reopen #{number}: {record['id']} is active in the tracker")
            counts["reopened"] += 1
            changed = True
            if not dry:
                run_gh(["issue", "reopen", number, *repo])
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
                act(f"{action} {child_ref} under {parent_ref}")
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
            act(f"{action} #{child['number']} ({record['id']}) under #{parent['number']} ({desired_parent_id})")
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
            counts["linked"] += 1
        elif actual_parent_id:
            if dry:
                act(f"remove parent from #{child['number']} ({record['id']})")
                counts["unlinked"] += 1
                continue
            parent_id = actual_parent.get("id")
            child_id = child.get("id")
            if not parent_id or not child_id:
                raise SdlcError(f"GitHub did not return parent/child IDs for {record['id']}.")
            act(f"remove parent from #{child['number']} ({record['id']})")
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
            counts["unlinked"] += 1

    if project_ref is not None:
        sync_github_project(project_ref, records, dry, counts, act)

    if not dry:
        s.save_all()
        s.log("issues-sync", repo=args.repo or "", **counts)
    print(("Dry run: " if dry else "Synced: ") + ", ".join(f"{k}={v}" for k, v in counts.items()))
    return 0


# ----------------------------------------------------------------- deployment

def cmd_deploy_request(args) -> int:
    s = open_store(args)
    if not s.approved("G4"):
        raise SdlcError("G4 (release readiness) must be approved before requesting a deployment.")
    plan = s.rel(args.plan)
    deps = s.project["deployments"]
    dep = {
        "id": next_id(deps, "D"),
        "env": args.env,
        "version": args.version,
        "plan": plan,
        "status": "requested",
        "requested_at": now(),
    }
    deps.append(dep)
    s.save_all()
    s.log("deploy-request", **dep)
    print(f"{dep['id']} requested: {args.version} -> {args.env}. A human must run:")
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


def cmd_deploy_check(args) -> int:
    s = open_store(args)
    dep = s.find(s.project["deployments"], args.id, "deployment")
    print(f"{dep['id']}: {dep['status']} ({dep['version']} -> {dep['env']})")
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
        print(f"{d['id']:<6} {d['status']:<12} {d['env']:<12} {d['version']:<10} {d['plan']}")
    return 0


# ---------------------------------------------------------- trace / validate

def trace_markdown(s: Store) -> str:
    lines = [
        f"# Traceability matrix - {s.project['name']}",
        "",
        f"Generated {now()} by `sdlc trace`.",
        "",
        "| Requirement | Priority | Status | Implementation tasks | Test tasks | Covered |",
        "|---|---|---|---|---|---|",
    ]
    for r in s.requirements:
        if r["status"] == "removed":
            continue
        linked = [t for t in s.tasks if r["id"] in t["requirements"]]
        impl = [f"{t['id']} ({t['status']})" for t in linked if t["type"] != "test"]
        tests = [f"{t['id']} ({t['status']})" for t in linked if t["type"] == "test"]
        covered = "yes" if linked and all(t["status"] in ("done", "cancelled") for t in linked) else "no"
        lines.append(
            f"| {r['id']} {r['title']} | {r['priority']} | {r['status']} | "
            f"{', '.join(impl) or '-'} | {', '.join(tests) or '-'} | {covered} |"
        )
    return "\n".join(lines) + "\n"


def cmd_trace(args) -> int:
    s = open_store(args)
    text = trace_markdown(s)
    if args.out:
        out = s.root / args.out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(text)
    return 0


def proposal_warnings(s: Store) -> list[str]:
    path = s.root / "docs" / "business" / "proposal.md"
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


def find_issues(s: Store) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    p = s.project
    project_ref = p.get("github_project")
    if project_ref is not None and (
        not isinstance(project_ref, str) or not GITHUB_PROJECT_REF.fullmatch(project_ref)
    ):
        errors.append("Configured GitHub Project must use OWNER/NUMBER format.")
    gate_id = PHASE_GATE.get(p["phase"])
    if gate_id and not s.approved(gate_id):
        errors.append(f"Phase '{p['phase']}' requires {gate_id} approval, which is '{p['gates'][gate_id]['status']}'.")
    for gid in GATE_ORDER:
        g = p["gates"][gid]
        if g["status"] == "approved" and "artifact_hashes" not in g:
            warnings.append(f"{gid} approved without artifact hashes (legacy/unbound).")
        if g["status"] in ("pending", "approved"):
            for a in g.get("artifacts", []):
                if not (s.root / a).exists():
                    errors.append(f"{gid} artifact missing: {a}")
    req_ids = {r["id"] for r in s.requirements}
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
    for t in s.tasks:
        for r in t["requirements"]:
            if r not in req_ids:
                errors.append(f"{t['id']} references unknown requirement {r}")
        milestone_id = t.get("milestone")
        if milestone_id and (not isinstance(milestone_id, str) or milestone_id not in milestone_ids):
            errors.append(f"{t['id']} references unknown milestone {milestone_id}")
        if t["status"] == "done" and not t["evidence"]:
            errors.append(f"{t['id']} is done without evidence")
    for r in s.requirements:
        if r["status"] == "removed":
            continue
        if r["status"] == "change-pending":
            warnings.append(f"{r['id']} has an unapproved change; re-request G1.")
        acceptance = r.get("acceptance") or []
        if not acceptance:
            warnings.append(f"{r['id']} has no acceptance criteria.")
        terms = {term.casefold() for text in (r["title"], *acceptance)
                 for term in VAGUE_REQ_TERMS.findall(text)}
        for term in sorted(terms):
            warnings.append(f"{r['id']} uses vague term '{term}' in its title or acceptance criteria.")
    if s.approved("G3"):
        for r in s.requirements:
            if r["priority"] == "must" and r["status"] != "removed" and not any(
                r["id"] in t["requirements"] for t in s.tasks
            ):
                errors.append(f"Must-have {r['id']} has no task.")
    warnings.extend(proposal_warnings(s))
    for baseline_id, event in baseline_events(s).items():
        try:
            read_baseline(s, baseline_id, event)
        except SdlcError as exc:
            errors.append(str(exc))
    errors.extend(audit_issues(s))
    return errors, warnings


def cr_audit_issues(cr: dict, events: list[dict]) -> list[str]:
    errors = []
    cr_id = cr["id"]
    added = next((e for e in events if e["event"] == "cr-add" and e.get("id") == cr_id), {})
    if any(added.get(key) != cr[key] for key in ("title", "requester", "reason", "requirements", "document")):
        errors.append(f"{cr_id} does not match its change registration in history.jsonl.")
    if cr["status"] == "proposed":
        return errors
    if cr["status"] not in ("approved", "rejected", "baselined"):
        return [*errors, f"{cr_id} has invalid status {cr['status']!r}."]
    if not str(cr.get("decided_by") or "").strip():
        errors.append(f"{cr_id} has no approver name.")
    decision = "cr-reject" if cr["status"] == "rejected" else "cr-approve"
    if not any(e["event"] == decision and e.get("id") == cr_id and e.get("by") == cr.get("decided_by")
               and e["at"] == cr.get("decided_at") and e.get("note") == cr.get("note")
               and e.get("document_hash") == cr.get("document_hash") for e in events):
        errors.append(f"{cr_id} is {cr['status']} but history.jsonl has no matching human change decision.")
    return errors


def missing_change_records(s: Store, events: list[dict]) -> list[str]:
    registered = {event["id"] for event in events if event["event"] == "cr-add"}
    present = {cr["id"] for cr in s.change_requests}
    return [f"{cr_id} is missing from the change register but exists in history.jsonl."
            for cr_id in sorted(registered - present)]


def audit_issues(s: Store) -> list[str]:
    """Decisions in state must match a human decision in history.jsonl (catches hand-edited state)."""
    from security_policy import SecurityPolicyError, audit_decisions, read_decision_state

    events = s.history()
    errors = []
    for gid in GATE_ORDER:
        gate = s.project["gates"][gid]
        status = gate["status"]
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
            all(e.get(key) == gate.get(key) for key in
                ("artifact_hashes", "baseline", "manifest_sha256", "baselined_changes"))
            for e in events[last_request + 1:]
        ):
            errors.append(f"{gid} is {status} but history.jsonl has no matching human decision (state edited by hand?).")
        elif events[last_request].get("artifact_hashes") != gate.get("artifact_hashes"):
            errors.append(f"{gid} artifact hashes do not match its request in history.jsonl.")
    approved_deploys = {e.get("id"): e for e in events if e["event"] == "deploy-approve"}
    for d in s.project["deployments"]:
        if d["status"] == "requested":
            continue
        if not str(d.get("approved_by") or "").strip():
            errors.append(f"{d['id']} has no approver name.")
        approval = approved_deploys.get(d["id"])
        if approval is None or approval.get("by") != d.get("approved_by"):
            errors.append(f"{d['id']} is {d['status']} but history.jsonl has no matching human deploy approval.")
    errors.extend(missing_change_records(s, events))
    for cr in s.change_requests:
        errors.extend(cr_audit_issues(cr, events))
        recorded = next((e.get("baseline") for e in events if e["event"] == "gate-approve"
                         and e.get("gate") == "G1" and cr["id"] in e.get("baselined_changes", [])), None)
        if (cr["status"] == "baselined") != (recorded is not None) or cr.get("baseline") != recorded:
            errors.append(f"{cr['id']} does not match G1 baseline history.")
    for requirement in s.requirements:
        req_id = requirement["id"]
        entries = [
            {key: event[key] for key in ("revision", "cr", "at", "changes")}
            for event in events
            if event["event"] in ("req-add", "req-update") and event.get("id") == req_id and "revision" in event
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


def cmd_validate(args) -> int:
    s = open_store(args)
    errors, warnings = find_issues(s)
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

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sdlc", description="Agentic SDLC state tracker")
    parser.add_argument("--root", help="Project root (default: search upward for .sdlc/)")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="Initialize .sdlc/ state and docs folders")
    p.add_argument("--name", required=True)
    p.add_argument("--requirements", action="append", help="Requirement document path (repeatable)")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("status", help="Show phase, gates, counts and the next step")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("phase", help="Move to a lifecycle phase (gate-checked)")
    p.add_argument("phase", choices=PHASES)
    p.set_defaults(func=cmd_phase)

    gate = sub.add_parser("gate", help="Human approval gates").add_subparsers(dest="action", required=True)
    p = gate.add_parser("request")
    p.add_argument("gate")
    p.add_argument("--artifact", action="append", required=True, help="Evidence file for review (repeatable)")
    p.add_argument("--summary", required=True)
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

    baseline = sub.add_parser("baseline", help="Inspect approved G1 requirement snapshots").add_subparsers(
        dest="action", required=True
    )
    p = baseline.add_parser("list")
    p.set_defaults(func=cmd_baseline_list)
    p = baseline.add_parser("show")
    p.add_argument("id")
    p.set_defaults(func=cmd_baseline_show)
    p = baseline.add_parser("diff")
    p.add_argument("old")
    p.add_argument("new")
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
    p = cr.add_parser("list")
    p.set_defaults(func=cmd_cr_list)
    p = cr.add_parser("impact")
    p.add_argument("id")
    p.set_defaults(func=cmd_cr_impact)
    for action in ("approve", "reject"):
        p = cr.add_parser(action, help="Human only; interactive confirmation required")
        p.add_argument("id")
        p.add_argument("--by", required=True)
        p.add_argument("--note", required=action == "reject")
        p.set_defaults(func=cmd_cr_decide)

    req = sub.add_parser("req", help="Requirements register").add_subparsers(dest="action", required=True)
    p = req.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--id")
    p.add_argument("--type", choices=REQ_TYPES, default="functional")
    p.add_argument("--priority", choices=REQ_PRIORITIES, default="must")
    p.add_argument("--source", help="Where it came from, e.g. requirements/spec.md#login")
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
    p.add_argument("--rationale", help="Why this requirement is needed")
    p.add_argument("--verification", choices=REQ_VERIFICATION_METHODS, help="How this requirement will be verified")
    p.add_argument("--cr", help="Approved change request ID (required after first G1)")
    p.add_argument("--status", choices=["removed"])
    acceptance = p.add_mutually_exclusive_group()
    acceptance.add_argument("--acceptance", action="append", help="Append an acceptance criterion (repeatable)")
    acceptance.add_argument("--replace-acceptance", action="append", help="Replace acceptance criteria (repeatable)")
    p.set_defaults(func=cmd_req_update)
    p = req.add_parser("list")
    p.add_argument("--status", choices=REQ_STATUSES)
    p.set_defaults(func=cmd_req_list)
    p = req.add_parser("history")
    p.add_argument("id")
    p.set_defaults(func=cmd_req_history)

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
    p.add_argument("--depends", action="append", help="Task id this depends on (repeatable)")
    p.add_argument("--milestone", help="Delivery milestone ID")
    p.add_argument("--estimate")
    p.set_defaults(func=cmd_task_add)
    p = task.add_parser("update")
    p.add_argument("id")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.add_argument("--milestone", help="Assign the task to a delivery milestone")
    p.add_argument("--evidence", action="append", help="Verification evidence, e.g. test command + result")
    p.add_argument("--note")
    p.set_defaults(func=cmd_task_update)
    p = task.add_parser("list")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.set_defaults(func=cmd_task_list)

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
    p.set_defaults(func=cmd_deploy_request)
    p = dep.add_parser("approve", help="Human only; interactive confirmation required")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    p.set_defaults(func=cmd_deploy_approve)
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
        "sync", help="Reconcile GitHub issues, labels and milestones from the tracker"
    )
    p.add_argument("--repo", help="OWNER/REPO (default: the current git remote)")
    p.add_argument(
        "--project", help="GitHub Project OWNER/NUMBER (overrides the saved project target)"
    )
    p.add_argument("--dry-run", action="store_true", help="Show what would change without touching GitHub")
    p.set_defaults(func=cmd_issues_sync)

    p = sub.add_parser("trace", help="Requirement -> task -> test traceability matrix")
    p.add_argument("--out", help="Write markdown to this path (relative to project root)")
    p.set_defaults(func=cmd_trace)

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
