"""Approved requirement baselines, editions and baseline differences."""
from __future__ import annotations

import datetime as _dt
import difflib
import hashlib
import json
import re
import tempfile
from pathlib import Path

from . import gates, requirement_register, state_store, tracker_validation
from .core import CR_ARTIFACT, REQUIREMENTS_ARTIFACT, SdlcError


# -------------------------------------------------------------- approved baselines

def baseline_events(s: state_store.Store) -> dict[str, dict]:
    return {e["baseline"]: e for e in s.history()
            if e["event"] == "gate-approve" and e.get("gate") == "G1" and e.get("baseline")}


def latest_baseline_id(s: state_store.Store) -> str | None:
    baselines = baseline_events(s)
    if not baselines:
        return None
    try:
        baseline_id = max(baselines, key=lambda value: int(value.rsplit("-", 1)[1]))
    except (IndexError, ValueError) as exc:
        raise SdlcError("G1 history contains an invalid requirement baseline ID.") from exc
    load_baseline(s, baseline_id)
    return baseline_id


def snapshot_baseline(s: state_store.Store, gate: dict, contents: dict[str, bytes], by: str, at: str, changes: list[dict]) -> dict:
    baseline_dir = s.docs_relative("requirements", "baselines")
    directory = s.root / baseline_dir
    if directory.resolve() != directory:
        raise SdlcError(f"Baseline directory must not redirect to another path: {baseline_dir}")
    baseline_id = state_store.next_id([{"id": key} for key in baseline_events(s)], "BL")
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


def read_baseline(s: state_store.Store, baseline_id: str, event: dict) -> tuple[dict, list[dict]]:
    prefix = f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}"
    raw_manifest = gates.artifact_bytes(s, f"{prefix}/manifest.json")
    if hashlib.sha256(raw_manifest).hexdigest() != event.get("manifest_sha256"):
        raise SdlcError(f"{baseline_id} manifest does not match the approval in history.jsonl.")
    manifest = json.loads(raw_manifest)
    register = None
    for source, hashes in manifest["artifacts"].items():
        content = gates.artifact_bytes(s, f"{prefix}/files/{source}")
        if hashlib.sha256(content).hexdigest() != hashes["bytes_sha256"]:
            raise SdlcError(f"{baseline_id} snapshot file changed: {source}")
        if source == REQUIREMENTS_ARTIFACT:
            register = json.loads(content)
    if register is None:
        raise SdlcError(f"{baseline_id} has no requirements register.")
    return manifest, register


def cmd_baseline_list(args) -> int:
    s = state_store.open_store(args)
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


def load_baseline(s: state_store.Store, baseline_id: str) -> tuple[dict, list[dict]]:
    baseline_id = baseline_id.upper()
    event = baseline_events(s).get(baseline_id)
    if event is None:
        raise SdlcError(f"Unknown baseline {baseline_id}.")
    return read_baseline(s, baseline_id, event)


def cmd_baseline_show(args) -> int:
    manifest, _ = load_baseline(state_store.open_store(args), args.id)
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


def baseline_revision_history(s: state_store.Store, target_manifest: dict) -> list[dict]:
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
        if issues := gates.baseline_change_request_issues(s, baseline_id, manifest, event, audit_events):
            raise SdlcError(issues[0])
        manifest_crs = manifest.get("change_requests", [])
        cr_registry_path = (
            f"{s.docs_relative('requirements', 'baselines')}/{baseline_id}/files/{CR_ARTIFACT}"
        )
        snapshot_crs = {}
        if CR_ARTIFACT in manifest.get("artifacts", {}):
            snapshot_crs = {
                cr["id"]: cr for cr in json.loads(gates.artifact_bytes(s, cr_registry_path))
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
        if issues := tracker_validation.cr_audit_issues(cr, audit_events, s):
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


def approved_edition_path(s: state_store.Store, baseline_id: str) -> str:
    baseline_id = baseline_id.upper()
    baseline_number(baseline_id)
    return s.docs_relative("requirements", "approved", f"SRS-{baseline_id}.md")


def approved_edition_content(s: state_store.Store, baseline_id: str) -> str:
    manifest, requirements = load_baseline(s, baseline_id)
    baseline_id = manifest["id"]
    event = baseline_events(s)[baseline_id]
    srs_artifact = s.docs_relative("requirements", "srs.md")
    if srs_artifact not in manifest["artifacts"]:
        raise SdlcError(f"{baseline_id} does not contain a snapshot of {srs_artifact}.")
    srs_snapshot = gates.artifact_bytes(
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
    s = state_store.open_store(args)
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


def approved_edition_drift_warning(s: state_store.Store, baseline_id: str) -> str | None:
    relative = approved_edition_path(s, baseline_id)
    target = s.project_path(relative)
    if not target.exists() and not target.is_symlink():
        return None
    try:
        actual = gates.artifact_bytes(s, relative).decode("utf-8")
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
    s: state_store.Store, old_manifest: dict, new_manifest: dict,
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
            gates.artifact_bytes(
                s, f"{s.docs_relative('requirements', 'baselines')}/{old_id}/files/{source}"
            ).decode("utf-8")
            if source in old_artifacts else ""
        )
        new_content = (
            gates.artifact_bytes(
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


def approved_baseline_change_requests(s: state_store.Store, manifest: dict) -> dict[str, dict]:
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
        records = json.loads(gates.artifact_bytes(s, relative))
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
    s: state_store.Store,
    old_manifest: dict,
    old_register: list[dict],
    new_manifest: dict,
    new_register: list[dict],
) -> str:
    if issues := tracker_validation.clarification_state_issues(s):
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
        if issues := gates.baseline_change_request_issues(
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
        delta = requirement_register.baseline_cr_requirements(cr_id, old_records, new_records)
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
    s = state_store.open_store(args)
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
