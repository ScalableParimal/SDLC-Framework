"""Spec Kit v1.5.1 feature-folder import and export (REQ-081, ADR-030).

Spec Kit content is untrusted data parsed against fixed structure rules. Import is preview-first
and writes only proposed items after typed owner confirmation; export writes an approved baseline
to a new destination only.
"""
from __future__ import annotations

import hashlib
import json
import re
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import baseline_records, gates, requirement_discussion, requirement_register, seams, state_store
from .core import SdlcError, STATE_DIR

SPECKIT_VERSION = "1.5.1"
CACHE_DIR = Path(STATE_DIR) / "cache" / "speckit"
MAX_SOURCE_BYTES = 1_000_000
FEATURE_FILES = ("spec.md", "plan.md", "tasks.md")

CLARIFICATION = re.compile(r"\[NEEDS CLARIFICATION:\s*([^\]]+?)\s*\]")
SPEC_TITLE = re.compile(r"# Feature Specification: (.+)")
PLAN_TITLE = re.compile(r"# Implementation Plan: (.+)")
TASKS_TITLE = re.compile(r"# Tasks: (.+)")
STORY = re.compile(r"User Story (\d+) - (.+?) \(Priority: P(\d+)\)(?:\s+\S.*)?")
FR_LINE = re.compile(r"- \*\*FR-(\d{3})\*\*: (.+)")
SCENARIO = re.compile(r"\d+\. (.+)")
WHY = re.compile(r"\*\*Why this priority\*\*: (.+)")
TASK_LINE = re.compile(r"- \[( |x|X)\] (T\d{3}) (\[P\] )?(?:\[US(\d+)\] )?(.+)")
MANDATORY = re.compile(r"\s*\*\(mandatory\)\*\s*$")
KEYWORD_PRIORITY = (("MUST", "must"), ("SHOULD", "should"), ("MAY", "could"))


@dataclass
class Parsed:
    rel_dir: str
    hashes: dict[str, str] = field(default_factory=dict)
    feature: str = ""
    requirements: list[dict] = field(default_factory=list)
    tasks: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    unlinked: list[str] = field(default_factory=list)


def plain(text: str) -> str:
    return re.sub(r"\*\*([^*]+)\*\*", r"\1", text).strip()


def source_lines(text: str) -> list[tuple[int, str]]:
    """Return (line number, text) pairs outside front matter, HTML comments and code fences."""
    lines = text.splitlines()
    result = []
    index = 0
    if lines and lines[0].strip() == "---":
        index = next((i + 1 for i in range(1, len(lines)) if lines[i].strip() == "---"), len(lines))
    in_comment = in_fence = False
    for number in range(index, len(lines)):
        line = lines[number]
        if in_fence:
            in_fence = not line.lstrip().startswith("```")
            continue
        if line.lstrip().startswith("```") and not in_comment:
            in_fence = True
            continue
        kept = ""
        rest = line
        while rest:
            if in_comment:
                end = rest.find("-->")
                if end < 0:
                    rest = ""
                else:
                    in_comment, rest = False, rest[end + 3:]
            else:
                start = rest.find("<!--")
                if start < 0:
                    kept, rest = kept + rest, ""
                else:
                    kept, rest, in_comment = kept + rest[:start], rest[start + 4:], True
        result.append((number + 1, kept.rstrip()))
    return result


def first_heading(lines: list[tuple[int, str]]) -> tuple[int, str] | None:
    return next(((n, t) for n, t in lines if t.strip()), None)


def read_source(path: Path, parsed: Parsed, name: str) -> str | None:
    if path.is_symlink() or not path.is_file():
        parsed.errors.append(f"{parsed.rel_dir}/{name}: must be a regular file, not a link.")
        return None
    data = path.read_bytes()
    if len(data) > MAX_SOURCE_BYTES:
        parsed.errors.append(f"{parsed.rel_dir}/{name}: larger than {MAX_SOURCE_BYTES} bytes.")
        return None
    parsed.hashes[name] = hashlib.sha256(data).hexdigest()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        parsed.errors.append(f"{parsed.rel_dir}/{name}: not UTF-8 text.")
        return None


def clarifications(text: str, where: str, parsed: Parsed) -> list[str]:
    found = [plain(match) for match in CLARIFICATION.findall(text)]
    if text.count("[NEEDS CLARIFICATION") != len(found):
        parsed.errors.append(f"{where}: unterminated or empty [NEEDS CLARIFICATION: ...] marker.")
    return found


def keyword_priority(text: str) -> str:
    for keyword, priority in KEYWORD_PRIORITY:
        if re.search(rf"\b{keyword}\b", text):
            return priority
    return "must"


def parse_spec(text: str, parsed: Parsed) -> None:
    path = f"{parsed.rel_dir}/spec.md"
    lines = source_lines(text)
    title = first_heading(lines)
    match = SPEC_TITLE.fullmatch(title[1].strip()) if title else None
    if match is None:
        parsed.errors.append(f"{path}:{title[0] if title else 1}: expected '# Feature Specification: <name>'.")
        return
    parsed.feature = match.group(1).strip()
    h2 = h3 = ""
    seen_h2 = set()
    story = None
    in_scenarios = False
    stories: dict[str, dict] = {}
    frs: dict[str, dict] = {}
    for number, line in lines:
        where = f"{path}:{number}"
        stripped = line.strip()
        if line.startswith("## "):
            h2, h3, story, in_scenarios = MANDATORY.sub("", line[3:]).strip(), "", None, False
            seen_h2.add(h2)
            continue
        if line.startswith("### "):
            h3, story, in_scenarios = MANDATORY.sub("", line[4:]).strip(), None, False
            if h2 == "User Scenarios & Testing" and h3.startswith("User Story"):
                story_match = STORY.fullmatch(h3)
                if story_match is None:
                    parsed.errors.append(f"{where}: user story heading must be "
                                         "'### User Story <n> - <title> (Priority: P<n>)'.")
                    continue
                key = f"US{int(story_match.group(1))}"
                if key in stories:
                    parsed.errors.append(f"{where}: duplicate {key}.")
                    continue
                priority = int(story_match.group(3))
                story = {
                    "key": key, "line": number, "heading": h3,
                    "title": f"User Story {int(story_match.group(1))}: {plain(story_match.group(2))}",
                    "priority": "must" if priority == 1 else "should" if priority == 2 else "could",
                    "acceptance": [], "rationale": None,
                    "questions": clarifications(h3, where, parsed),
                }
                stories[key] = story
            continue
        if story is not None:
            if stripped == "**Acceptance Scenarios**:":
                in_scenarios = True
            elif (why := WHY.fullmatch(stripped)) is not None:
                story["rationale"] = plain(why.group(1))
                story["questions"] += clarifications(stripped, where, parsed)
            elif in_scenarios and (scenario := SCENARIO.fullmatch(stripped)) is not None:
                story["acceptance"].append(plain(scenario.group(1)))
                story["questions"] += clarifications(stripped, where, parsed)
            elif stripped.startswith("**") or stripped == "---":
                in_scenarios = False
            elif "[NEEDS CLARIFICATION" in stripped:
                story["questions"] += clarifications(stripped, where, parsed)
            continue
        if h2 == "Requirements" and h3 == "Functional Requirements" and "FR-" in stripped:
            fr = FR_LINE.fullmatch(stripped)
            if fr is None:
                parsed.errors.append(f"{where}: functional requirement must be '- **FR-nnn**: <text>'.")
                continue
            key = f"FR-{fr.group(1)}"
            if key in frs:
                parsed.errors.append(f"{where}: duplicate {key}.")
                continue
            body = fr.group(2).strip()
            frs[key] = {
                "key": key, "line": number, "heading": "Functional Requirements",
                "title": plain(body), "priority": keyword_priority(body), "acceptance": [],
                "rationale": None, "questions": clarifications(body, where, parsed),
            }
            continue
        if "[NEEDS CLARIFICATION" in stripped:
            clarifications(stripped, where, parsed)
            parsed.unlinked.append(where)
    for required in ("User Scenarios & Testing", "Requirements"):
        if required not in seen_h2:
            parsed.errors.append(f"{path}: missing required section '## {required}'.")
    for item in stories.values():
        if not item["acceptance"]:
            parsed.errors.append(f"{path}:{item['line']}: {item['key']} has no acceptance scenarios.")
    if not stories and not frs:
        parsed.errors.append(f"{path}: no user stories or functional requirements found.")
    for item in [*stories.values(), *frs.values()]:
        item["source"] = f"{path}#{item['key']}"
        item["questions"] = list(dict.fromkeys(item["questions"]))
        parsed.requirements.append(item)


def parse_plan(text: str, parsed: Parsed) -> None:
    path = f"{parsed.rel_dir}/plan.md"
    lines = source_lines(text)
    title = first_heading(lines)
    if title is None or PLAN_TITLE.fullmatch(title[1].strip()) is None:
        parsed.errors.append(f"{path}:{title[0] if title else 1}: expected '# Implementation Plan: <name>'.")
        return
    if not any(line.strip() == "## Summary" for _, line in lines):
        parsed.errors.append(f"{path}: missing required section '## Summary'.")
    for number, line in lines:
        if "[NEEDS CLARIFICATION" in line:
            clarifications(line, f"{path}:{number}", parsed)
            parsed.unlinked.append(f"{path}:{number}")


def parse_tasks(text: str, parsed: Parsed) -> None:
    path = f"{parsed.rel_dir}/tasks.md"
    lines = source_lines(text)
    title = first_heading(lines)
    if title is None or TASKS_TITLE.fullmatch(title[1].strip()) is None:
        parsed.errors.append(f"{path}:{title[0] if title else 1}: expected '# Tasks: <name>'.")
        return
    stories = {item["key"] for item in parsed.requirements if item["key"].startswith("US")}
    phase = ""
    seen = set()
    for number, line in lines:
        stripped = line.strip()
        if line.startswith("## "):
            phase = line[3:].strip()
            continue
        if not re.match(r"- \[[ xX]\] ", stripped):
            continue
        match = TASK_LINE.fullmatch(stripped)
        if match is None:
            parsed.errors.append(f"{path}:{number}: task must be '- [ ] Tnnn [P] [USn] <description>'.")
            continue
        task_id = match.group(2)
        if task_id in seen:
            parsed.errors.append(f"{path}:{number}: duplicate {task_id}.")
            continue
        seen.add(task_id)
        story = f"US{int(match.group(4))}" if match.group(4) else None
        if story is not None and story not in stories:
            parsed.errors.append(f"{path}:{number}: {task_id} references {story}, which spec.md does not define.")
            continue
        parsed.tasks.append({
            "key": task_id, "description": plain(match.group(5)), "parallel": bool(match.group(3)),
            "story": story, "checked": match.group(1) != " ", "phase": phase,
            "source": f"{path}#{task_id}", "line": number,
        })


def feature_directory(s: state_store.Store, value: str) -> tuple[Path, str]:
    raw = Path(value)
    target = raw if raw.is_absolute() else s.root / raw
    for candidate in (target, *target.parents):
        if candidate == s.root or candidate in s.root.parents:
            break
        if candidate.is_symlink():
            raise SdlcError(f"Spec Kit folder must not be reached through a link: {value}")
    resolved = target.resolve()
    if not resolved.is_relative_to(s.root) or resolved == s.root:
        raise SdlcError(f"Spec Kit folder must be inside the repository: {value}")
    if not resolved.is_dir():
        raise SdlcError(f"Spec Kit folder not found: {value}")
    return resolved, resolved.relative_to(s.root).as_posix()


def parse_feature(s: state_store.Store, value: str) -> Parsed:
    folder, rel_dir = feature_directory(s, value)
    parsed = Parsed(rel_dir)
    if not (folder / "spec.md").exists():
        raise SdlcError(f"{rel_dir}/spec.md is required for a Spec Kit v{SPECKIT_VERSION} import.")
    for name, parser in (("spec.md", parse_spec), ("plan.md", parse_plan), ("tasks.md", parse_tasks)):
        path = folder / name
        if name != "spec.md" and not path.exists():
            continue
        text = read_source(path, parsed, name)
        if text is not None:
            parser(text, parsed)
    if parsed.errors:
        raise SdlcError(
            f"Unsupported or ambiguous Spec Kit v{SPECKIT_VERSION} structure; nothing was imported:\n  "
            + "\n  ".join(parsed.errors)
        )
    return parsed


def draft_document(parsed: Parsed) -> dict:
    return {
        "speckit_version": SPECKIT_VERSION,
        "source_dir": parsed.rel_dir,
        "source_hashes": dict(sorted(parsed.hashes.items())),
        "feature": parsed.feature,
        "requirements": parsed.requirements,
        "tasks": parsed.tasks,
        "unlinked_clarifications": parsed.unlinked,
    }


def fingerprint(document: dict) -> str:
    return hashlib.sha256(json.dumps(document, sort_keys=True).encode("utf-8")).hexdigest()


def cache_folder(s: state_store.Store, rel_dir: str) -> Path:
    key = hashlib.sha256(rel_dir.encode("utf-8")).hexdigest()[:16]
    return s.root / CACHE_DIR / key


def write_cache(s: state_store.Store, rel_dir: str, name: str, document: dict) -> str:
    root = s.root / CACHE_DIR
    root.mkdir(parents=True, exist_ok=True)
    ignore = root / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    folder = cache_folder(s, rel_dir)
    folder.mkdir(exist_ok=True)
    path = folder / name
    tmp = path.with_name(name + ".tmp")
    tmp.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path.relative_to(s.root).as_posix()


def classify(s: state_store.Store, document: dict) -> tuple[list[dict], list[tuple[dict, dict]], list[tuple[dict, dict]]]:
    by_source = {req.get("source"): req for req in s.requirements}
    new, same, changed = [], [], []
    for item in document["requirements"]:
        existing = by_source.get(item["source"])
        if existing is None:
            new.append(item)
        elif existing.get("title") == item["title"] and existing.get("acceptance", []) == item["acceptance"]:
            same.append((item, existing))
        else:
            changed.append((item, existing))
    return new, same, changed


def question_source(item: dict) -> str:
    return f"Spec Kit v{SPECKIT_VERSION} import: {item['source']}"


def allocate_ids(s: state_store.Store, count: int) -> list[str]:
    taken = list(s.requirements)
    ids = []
    for _ in range(count):
        req_id = state_store.next_id(taken, "REQ")
        ids.append(req_id)
        taken.append({"id": req_id})
    return ids


def cmd_speckit_import(args) -> int:
    s = state_store.open_store(args)
    parsed = parse_feature(s, args.source)
    document = draft_document(parsed)
    digest = fingerprint(document)
    new, same, changed = classify(s, document)
    ids = allocate_ids(s, len(new))
    planned = {"ids": ids, "new": [item["key"] for item in new]}
    if not args.apply:
        cache = write_cache(s, parsed.rel_dir, "draft.json", {**document, "fingerprint": digest, "planned": planned})
        print(f"Spec Kit v{SPECKIT_VERSION} import preview for {parsed.rel_dir} (no tracker changes).")
        print(f"Feature: {parsed.feature}")
        for name, value in document["source_hashes"].items():
            print(f"  {name} sha256 {value}")
        print(f"New proposed requirements ({len(new)}):")
        for req_id, item in zip(ids, new):
            print(f"  {req_id} <- {item['source']} [{item['priority']}] {item['title']} "
                  f"({len(item['acceptance'])} acceptance criteria)")
            for text in item["questions"]:
                print(f"    open blocking question: {text}")
        for item, existing in same:
            print(f"  already imported: {existing['id']} <- {item['source']}")
        for item, existing in changed:
            print(f"  changed since import, not updated: {existing['id']} <- {item['source']}")
        print(f"Draft task proposals ({len(document['tasks'])}) stay in the ignored cache; "
              "they never enter the approved plan.")
        for where in document["unlinked_clarifications"]:
            print(f"  not imported: clarification marker without a linked item at {where}")
        print(f"Draft: {cache}")
        print(f"Draft fingerprint: {digest}")
        if new:
            print("Imported items are proposed only; nothing is endorsed, agreed or baselined.")
            print("To apply, the owner runs in an interactive terminal: python sdlc/tools/sdlc.py "
                  f'speckit import --from {parsed.rel_dir} --apply --by "<name>"'
                  + (" --cr <approved CR covering " + ", ".join(ids) + ">"
                     if s.approved("G1") or s.project["gates"]["G1"].get("baseline") else ""))
        return 0

    by = (args.by or "").strip()
    if not by or not by.isprintable():
        raise SdlcError("--apply needs --by with the named owner confirming the import.")
    cached_path = cache_folder(s, parsed.rel_dir) / "draft.json"
    try:
        cached = json.loads(cached_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SdlcError("No import preview found; run `speckit import --from <folder>` first.")
    if cached.get("fingerprint") != digest:
        raise SdlcError("The Spec Kit sources changed since the preview; preview again.")
    if not new:
        print(f"Nothing to import from {parsed.rel_dir}; every item is already imported or changed "
              "(changed items are never updated automatically).")
        return 0
    if cached.get("planned") != planned:
        raise SdlcError("Tracker requirements changed since the preview; preview again.")
    cr_id = None
    for req_id in ids:
        cr_id = requirement_register.authorize_requirement_edit(s, req_id, args.cr)
    seams.confirm_human(f"IMPORT SPECKIT {digest[:12]}")
    questions, _ = requirement_discussion.discussion_records(s)
    created_questions = []
    for req_id, item in zip(ids, new):
        req = {
            "id": req_id, "title": item["title"], "type": "functional", "priority": item["priority"],
            "status": "change-pending" if cr_id else "draft", "maturity": "proposed",
            "owners": [], "endorsements": [], "deferral_reason": None, "target_release": None,
            "source": item["source"], "acceptance": list(item["acceptance"]), "created_at": seams.now(),
        }
        if item["rationale"]:
            req["rationale"] = item["rationale"]
        requirement_register.record_requirement_revision(s, req, {}, cr_id, "req-add")
        for text in item["questions"]:
            source = question_source(item)
            if any(q.get("source") == source and q.get("text") == text for q in questions):
                continue
            question = {
                "id": state_store.next_id(questions, "Q"), "text": text, "blocking": True,
                "requirements": [req_id], "source": source, "recommended_default": None,
                "owner": by, "status": "open", "answer": None, "responder": None,
                "created_at": seams.now(), "answered_at": None,
            }
            questions.append(question)
            s.log("discussion-question-add", record=question)
            created_questions.append(question["id"])
    s.save_discussions()
    links = {item["key"]: req_id for req_id, item in zip(ids, new)}
    links.update({item["key"]: existing["id"] for item, existing in same})
    tasks_cache = write_cache(s, parsed.rel_dir, "draft-tasks.json", {
        "speckit_version": SPECKIT_VERSION, "fingerprint": digest, "source_dir": parsed.rel_dir,
        "status": "draft-proposal-not-in-plan",
        "tasks": [{**task, "requirement": links.get(task["story"])} for task in document["tasks"]],
    })
    s.log("speckit-import", source_dir=parsed.rel_dir, speckit_version=SPECKIT_VERSION,
          fingerprint=digest, source_hashes=document["source_hashes"], requirements=ids,
          questions=created_questions, cr=cr_id, by=by)
    print(f"Imported {len(ids)} proposed requirement(s) ({', '.join(ids)}) and "
          f"{len(created_questions)} open question(s) from {parsed.rel_dir}.")
    print(f"Draft task proposals kept in {tasks_cache}; they are not part of any approved plan.")
    return 0


# ------------------------------------------------------------------------ export

def one_line(value: object) -> str:
    return " ".join(str(value).split())


def export_requirements(register: list[dict]) -> list[dict]:
    return sorted(
        (r for r in register
         if r.get("status") != "removed" and not (r.get("deferral_reason") and r.get("target_release"))),
        key=lambda r: int(r["id"].rsplit("-", 1)[1]),
    )


def export_spec(feature: str, baseline_id: str, requirements: list[dict]) -> tuple[str, dict[str, str]]:
    keyword = {"must": "MUST", "should": "SHOULD", "could": "MAY", "wont": "WILL NOT"}
    level = {"must": 1, "should": 2, "could": 3, "wont": 4}
    stories = [r for r in requirements if r.get("acceptance")]
    others = [r for r in requirements if not r.get("acceptance")]
    story_of: dict[str, str] = {}
    lines = [
        f"# Feature Specification: {feature}", "",
        f"**Source**: SDLC framework approved baseline {baseline_id} (Spec Kit v{SPECKIT_VERSION} layout)", "",
        "## User Scenarios & Testing", "",
    ]
    for number, req in enumerate(stories, 1):
        story_of[req["id"]] = f"US{number}"
        priority = level.get(req.get("priority"), 2)
        lines += [f"### User Story {number} - {req['id']} {one_line(req['title'])} (Priority: P{priority})", ""]
        if req.get("rationale"):
            lines += [f"**Why this priority**: {one_line(req['rationale'])}", ""]
        lines += ["**Acceptance Scenarios**:", ""]
        lines += [f"{index}. {one_line(text)}" for index, text in enumerate(req["acceptance"], 1)]
        lines += ["", "---", ""]
    lines += ["## Requirements", "", "### Functional Requirements", ""]
    for number, req in enumerate(others, 1):
        word = keyword.get(req.get("priority"), "SHOULD")
        lines.append(f"- **FR-{number:03d}**: {req['id']} {word}: {one_line(req['title'])}")
    if not others:
        lines.append("All baseline requirements are listed as user stories above.")
    return "\n".join(lines) + "\n", story_of


def approved_plan_artifacts(s: state_store.Store, gate: dict) -> tuple[dict[str, bytes], dict[str, str]]:
    """Return G3 artifacts whose current bytes still match the approval, plus omitted ones with reasons."""
    hashes = gate.get("artifact_hashes")
    artifacts = gate.get("artifacts", [])
    if not artifacts or not isinstance(hashes, dict) or set(hashes) != set(artifacts):
        raise SdlcError("G3 has no complete artifact hashes; the approved plan cannot be identified.")
    contents: dict[str, bytes] = {}
    omitted: dict[str, str] = {}
    for artifact in artifacts:
        try:
            data = gates.artifact_bytes(s, artifact)
            matches = gates.artifact_digest(data, artifact) == hashes[artifact]
        except SdlcError as exc:
            omitted[artifact] = str(exc)
            continue
        if matches:
            contents[artifact] = data
        else:
            omitted[artifact] = "changed since G3 approval"
    if not contents:
        raise SdlcError("No G3 plan artifact still matches its approval; request G3 again before exporting.")
    return contents, omitted


def export_plan(feature: str, baseline_id: str, gate: dict, contents: dict[str, bytes],
                omitted: dict[str, str]) -> str:
    lines = [
        f"# Implementation Plan: {feature}", "",
        "## Summary", "",
        f"Approved G3 plan exported with requirement baseline {baseline_id}. "
        f"G3 approved by {gate.get('decided_by', '-')} at {gate.get('decided_at', '-')}. "
        "Only artifacts whose current content matches the G3 approval are included.", "",
    ]
    if omitted:
        lines += ["Omitted (no longer the approved content):", ""]
        lines += [f"- {path}: {reason}" for path, reason in omitted.items()]
        lines.append("")
    for path, data in contents.items():
        lines += [f"## Approved plan artifact: {path}", "",
                  f"sha256 (approved): {gate['artifact_hashes'][path]}", "", "````markdown",
                  data.decode("utf-8").replace("\r\n", "\n").rstrip("\n"), "````", ""]
    return "\n".join(lines)


def export_tasks(feature: str, tasks: list[dict], story_of: dict[str, str]) -> tuple[str, list[str]]:
    lines = [f"# Tasks: {feature}", ""]
    exported = []
    milestone = None
    phase = 0
    for task in tasks:
        number = len(exported) + 1
        if number > 999:
            raise SdlcError("Spec Kit task IDs allow at most 999 tasks; export a smaller baseline.")
        if task.get("milestone") != milestone or phase == 0:
            milestone, phase = task.get("milestone"), phase + 1
            lines += [f"## Phase {phase}: {milestone or 'Unassigned'}", ""]
        story = next((story_of[r] for r in task.get("requirements", []) if r in story_of), None)
        mark = "x" if task["status"] == "done" else " "
        tag = f"[{story}] " if story else ""
        lines.append(f"- [{mark}] T{number:03d} {tag}{task['id']} {one_line(task['title'])}")
        exported.append(task["id"])
    if not exported:
        lines.append("No planned tasks are linked to the exported requirements.")
    return "\n".join(lines) + "\n", exported


def export_destination(s: state_store.Store, value: str) -> Path:
    raw = Path(value)
    target = raw if raw.is_absolute() else s.root / raw
    if target.exists() or target.is_symlink():
        raise SdlcError(f"Export destination already exists; choose a new folder: {value}")
    parent = target.parent
    if not parent.is_dir():
        raise SdlcError(f"Export destination parent folder not found: {parent}")
    resolved = parent.resolve() / target.name
    state_dir = (s.root / STATE_DIR).resolve()
    if resolved == s.root or resolved.is_relative_to(state_dir):
        raise SdlcError(f"Export destination must not be the repository root or inside {STATE_DIR}/: {value}")
    return resolved


def cmd_speckit_export(args) -> int:
    s = state_store.open_store(args)
    baseline_id = args.baseline.upper()
    manifest, register = baseline_records.load_baseline(s, baseline_id)
    event = baseline_records.baseline_events(s)[baseline_id]
    gate = s.gate("G3")
    if gate.get("status") != "approved":
        raise SdlcError("Export needs an approved G3 plan; G3 is not approved.")
    plan_contents, omitted = approved_plan_artifacts(s, gate)
    requirements = export_requirements(register)
    if not requirements:
        raise SdlcError(f"{baseline_id} has no active requirements to export.")
    destination = export_destination(s, args.out)
    feature = one_line(s.project.get("name") or "Project")
    req_ids = {r["id"] for r in requirements}
    linked = sorted(
        (t for t in s.tasks
         if t.get("status") != "cancelled" and req_ids.intersection(t.get("requirements", []))),
        key=lambda t: int(t["id"].rsplit("-", 1)[1]),
    )
    spec, story_of = export_spec(feature, baseline_id, requirements)
    files = {
        "spec.md": spec,
        "plan.md": export_plan(feature, baseline_id, gate, plan_contents, omitted),
    }
    files["tasks.md"], task_ids = export_tasks(feature, linked, story_of)
    encoded = {name: text.encode("utf-8") for name, text in files.items()}
    plan_hash = hashlib.sha256(
        json.dumps(gate["artifact_hashes"], sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    export_manifest = {
        "version": 1,
        "speckit_version": SPECKIT_VERSION,
        "baseline": baseline_id,
        "baseline_manifest_sha256": event.get("manifest_sha256"),
        "baseline_artifacts": manifest["artifacts"],
        "plan": {
            "gate": "G3",
            "approved_by": gate.get("decided_by"),
            "approved_at": gate.get("decided_at"),
            "artifact_hashes": gate["artifact_hashes"],
            "plan_sha256": plan_hash,
            "included": sorted(plan_contents),
            "omitted": omitted,
        },
        "requirements": [r["id"] for r in requirements],
        "tasks": task_ids,
        "files": {name: hashlib.sha256(data).hexdigest() for name, data in encoded.items()},
        "generated_at": seams.now(),
    }
    encoded["sdlc-export.json"] = (json.dumps(export_manifest, indent=2) + "\n").encode("utf-8")
    try:
        with tempfile.TemporaryDirectory(prefix=".speckit-export-", dir=destination.parent) as staging:
            folder = Path(staging) / destination.name
            folder.mkdir()
            for name, data in encoded.items():
                (folder / name).write_bytes(data)
            if destination.exists() or destination.is_symlink():
                raise SdlcError(f"Export destination already exists; nothing was written: {args.out}")
            folder.rename(destination)
    except OSError as exc:
        raise SdlcError(f"Cannot write the export: {exc}") from exc
    print(f"Exported {baseline_id} ({len(requirements)} requirement(s), {len(task_ids)} task(s)) "
          f"in Spec Kit v{SPECKIT_VERSION} layout to {destination}")
    print(f"Manifest: {destination / 'sdlc-export.json'} (plan sha256 {plan_hash[:12]})")
    for path, reason in omitted.items():
        print(f"Omitted G3 artifact {path}: {reason}")
    current = s.gate("G1").get("baseline")
    if current and current != baseline_id:
        print(f"Note: {baseline_id} is not the current baseline ({current}); the plan is the current approved G3 plan.")
    print("No tracker state, source files or Git history were changed.")
    return 0