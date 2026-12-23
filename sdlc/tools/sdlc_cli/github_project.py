"""GitHub Project configuration, GraphQL access and Project field sync."""
from __future__ import annotations

import hashlib
import json

from . import seams, state_store
from .core import (
    GITHUB_PROJECT_REF, PROJECT_FIELD_OPTIONS, PROJECT_FIELDS, QA_PROJECT_FIELD_OPTIONS,
    SdlcError,
)


def parse_github_project_ref(value: str) -> str:
    if not isinstance(value, str) or not GITHUB_PROJECT_REF.fullmatch(value):
        raise SdlcError(
            "GitHub Project must use OWNER/NUMBER format, for example octocat/42."
        )
    return value


def cmd_project_set(args) -> int:
    s = state_store.open_store(args)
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
    s = state_store.open_store(args)
    target = s.project.get("github_project")
    print(f"GitHub Project default: {target}" if target else "GitHub Project is not configured.")
    return 0


def cmd_project_clear(args) -> int:
    s = state_store.open_store(args)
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
    output = seams.run_gh([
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
    output = seams.run_gh([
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
    response_text = seams.run_gh(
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
