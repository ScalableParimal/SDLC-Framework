#!/usr/bin/env python3
"""sdlc - persistent lifecycle state for the Agentic SDLC framework.

Tracks phase, human approval gates, requirements, tasks, deployments and an
audit history under `.sdlc/`. Standard library only.

    python sdlc/tools/sdlc.py --help
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

STATE_DIR = ".sdlc"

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
REQ_STATUSES = ["draft", "baselined", "change-pending", "removed"]
TASK_TYPES = ["feature", "change", "bug", "test", "doc", "chore", "deploy"]
TASK_STATUSES = ["todo", "in-progress", "review", "done", "blocked", "cancelled"]
CODE_TASK_TYPES = {"feature", "change", "bug"}
DEPLOY_RESULTS = ["succeeded", "failed", "rolled-back"]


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
        return self

    def save_all(self) -> None:
        self._save("project.json", self.project)
        self._save("requirements.json", self.requirements)
        self._save("tasks.json", self.tasks)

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
        "requirement_sources": sources,
        "gates": {g: {"status": "not-requested"} for g in GATE_ORDER},
        "deployments": [],
    }
    store.requirements = []
    store.tasks = []
    store.save_all()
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
    if gate_id and not s.approved(gate_id):
        raise SdlcError(f"Cannot enter '{phase}': gate {gate_id} ({GATES[gate_id][0]}) is not approved.")
    old = s.project["phase"]
    s.project["phase"] = phase
    s.save_all()
    s.log("phase", old=old, new=phase)
    print(f"Phase: {old} -> {phase}")
    return 0


# ---------------------------------------------------------------------- gates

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
    artifacts = [s.rel(a) for a in args.artifact]
    gate.clear()
    gate.update(
        status="pending", summary=args.summary, artifacts=artifacts, requested_at=now()
    )
    s.save_all()
    s.log("gate-request", gate=gate_id, artifacts=artifacts, summary=args.summary)
    print(f"{gate_id} requested. A human must review {', '.join(artifacts)} and run:")
    print(f"  python sdlc/tools/sdlc.py gate approve {gate_id} --by <name>   (or gate reject)")
    return 0


def _decide(args, decision: str) -> int:
    s = open_store(args)
    gate_id = args.gate.upper()
    gate = s.gate(gate_id)
    if gate["status"] != "pending":
        raise SdlcError(f"{gate_id} is '{gate['status']}', not pending. Request it first.")
    print(f"{gate_id} {GATES[gate_id][0]}: {gate.get('summary', '')}")
    print("Artifacts: " + ", ".join(gate.get("artifacts", [])))
    confirm_human(f"{decision.upper()} {gate_id}")
    gate.update(
        status="approved" if decision == "approve" else "rejected",
        decided_by=args.by,
        decided_at=now(),
        note=args.note or "",
    )
    if decision == "approve" and gate_id == "G1":
        for r in s.requirements:
            if r["status"] in ("draft", "change-pending"):
                r["status"] = "baselined"
    s.save_all()
    s.log(f"gate-{decision}", gate=gate_id, by=args.by, note=args.note or "")
    print(f"{gate_id} {gate['status']} by {args.by}.")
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


# --------------------------------------------------------------- requirements

def cmd_req_add(args) -> int:
    s = open_store(args)
    req_id = args.id.upper() if args.id else next_id(s.requirements, "REQ")
    if any(r["id"] == req_id for r in s.requirements):
        raise SdlcError(f"{req_id} already exists")
    baselined = s.approved("G1")
    req = {
        "id": req_id,
        "title": args.title,
        "type": args.type,
        "priority": args.priority,
        "status": "change-pending" if baselined else "draft",
        "source": args.source or "",
        "acceptance": args.acceptance or [],
        "created_at": now(),
    }
    s.requirements.append(req)
    s.save_all()
    s.log("req-add", id=req_id, title=args.title)
    print(f"Added {req_id} [{req['status']}] {args.title}")
    if baselined:
        print("Baseline is approved: record a change request and re-request G1 (see /sdlc-change).")
    return 0


def cmd_req_update(args) -> int:
    s = open_store(args)
    req = s.find(s.requirements, args.id, "requirement")
    changed = []
    for field in ("title", "priority", "type", "source"):
        value = getattr(args, field)
        if value is not None:
            req[field] = value
            changed.append(field)
    if args.acceptance:
        req["acceptance"] = list(req.get("acceptance", [])) + args.acceptance
        changed.append("acceptance")
    if args.status:
        req["status"] = args.status
        changed.append("status")
    elif changed and req["status"] == "baselined":
        req["status"] = "change-pending"
    if not changed:
        raise SdlcError("Nothing to update")
    s.save_all()
    s.log("req-update", id=req["id"], fields=changed)
    print(f"Updated {req['id']} ({', '.join(changed)}) -> status {req['status']}")
    return 0


def cmd_req_list(args) -> int:
    s = open_store(args)
    for r in s.requirements:
        if args.status and r["status"] != args.status:
            continue
        print(f"{r['id']:<8} {r['priority']:<6} {r['status']:<14} {r['type']:<14} {r['title']}")
    return 0


# ---------------------------------------------------------------------- tasks

def cmd_task_add(args) -> int:
    s = open_store(args)
    reqs = [s.find(s.requirements, r, "requirement")["id"] for r in (args.req or [])]
    if args.type in ("feature", "change") and not reqs:
        raise SdlcError("Feature/change tasks must trace to at least one requirement (--req).")
    deps = [s.find(s.tasks, d, "task")["id"] for d in (args.depends or [])]
    task = {
        "id": next_id(s.tasks, "T"),
        "title": args.title,
        "type": args.type,
        "status": "todo",
        "requirements": reqs,
        "depends_on": deps,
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
    task = s.find(s.tasks, args.id, "task")
    if args.evidence:
        task["evidence"].extend(args.evidence)
    if args.note:
        task["notes"].append(f"{now()} {args.note}")
    if args.status:
        if args.status in ("in-progress", "review", "done") and task["type"] in CODE_TASK_TYPES:
            if not s.approved("G3"):
                raise SdlcError("G3 (delivery plan) must be approved before code work starts.")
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
    s.log("task-update", id=task["id"], status=task["status"], evidence=args.evidence or [])
    print(f"{task['id']} -> {task['status']}")
    return 0


def cmd_task_list(args) -> int:
    s = open_store(args)
    for t in s.tasks:
        if args.status and t["status"] != args.status:
            continue
        reqs = ",".join(t["requirements"]) or "-"
        issue = f"  (#{t['issue']})" if t.get("issue") else ""
        print(f"{t['id']:<6} {t['status']:<12} {t['type']:<8} {reqs:<16} {t['title']}{issue}")
    return 0


# -------------------------------------------------------------- GitHub issues

ISSUE_LABEL = "sdlc"
ISSUE_CLOSED_STATUSES = ("done", "cancelled")


def run_gh(args: list[str], stdin: str | None = None) -> str:
    if not shutil.which("gh"):
        raise SdlcError("GitHub CLI (gh) not found. Install it and run: gh auth login")
    proc = subprocess.run(
        ["gh", *args], input=stdin, capture_output=True, text=True, encoding="utf-8"
    )
    if proc.returncode != 0:
        raise SdlcError(f"gh {' '.join(args[:2])} failed: {proc.stderr.strip()}")
    return proc.stdout


def issue_marker(task_id: str) -> str:
    return f"<!-- sdlc:{task_id} -->"


def issue_title(task: dict) -> str:
    return f"[{task['id']}] {task['title']}"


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


def _norm(text: str) -> str:
    return (text or "").replace("\r\n", "\n").strip()


def cmd_issues_sync(args) -> int:
    s = open_store(args)
    repo = ["--repo", args.repo] if args.repo else []
    listed = json.loads(run_gh([
        "issue", "list", *repo, "--label", ISSUE_LABEL, "--state", "all",
        "--limit", "1000", "--json", "number,state,title,body",
    ]) or "[]")
    by_number = {i["number"]: i for i in listed}
    by_marker = {}
    for i in listed:
        m = re.search(r"<!-- sdlc:(T-\d+) -->", i.get("body") or "")
        if m:
            by_marker[m.group(1)] = i

    dry = args.dry_run
    labels_ready = False
    counts = {"created": 0, "updated": 0, "closed": 0, "reopened": 0, "unchanged": 0, "skipped": 0}

    def ensure_labels() -> None:
        nonlocal labels_ready
        if labels_ready or dry:
            return
        run_gh(["label", "create", ISSUE_LABEL, *repo, "--color", "5319E7",
                "--description", "Tracked by the Agentic SDLC framework", "--force"])
        for t in TASK_TYPES:
            run_gh(["label", "create", f"sdlc:{t}", *repo, "--color", "C5DEF5", "--force"])
        labels_ready = True

    def act(message: str) -> None:
        print(("[dry-run] " if dry else "") + message)

    for task in s.tasks:
        want_closed = task["status"] in ISSUE_CLOSED_STATUSES
        issue = by_number.get(task.get("issue")) or by_marker.get(task["id"])
        if issue and task.get("issue") != issue["number"]:
            task["issue"] = issue["number"]
            s.save_all()
        title, body = issue_title(task), issue_body(s, task)
        labels = ["--label", ISSUE_LABEL, "--label", f"sdlc:{task['type']}"]

        if not issue:
            if want_closed and not args.include_closed:
                counts["skipped"] += 1
                continue
            act(f"create issue for {task['id']}: {title}")
            counts["created"] += 1
            if dry:
                continue
            ensure_labels()
            url = run_gh(["issue", "create", *repo, "--title", title, "--body-file", "-", *labels], stdin=body)
            number = int(url.strip().rstrip("/").rsplit("/", 1)[-1])
            task["issue"] = number
            s.save_all()
            issue = {"number": number, "state": "OPEN", "title": title, "body": body}

        number = str(issue["number"])
        changed = False
        if issue["title"] != title or _norm(issue.get("body")) != _norm(body):
            act(f"update #{number} ({task['id']})")
            counts["updated"] += 1
            changed = True
            if not dry:
                ensure_labels()
                run_gh(["issue", "edit", number, *repo, "--title", title, "--body-file", "-",
                        "--add-label", ISSUE_LABEL, "--add-label", f"sdlc:{task['type']}"], stdin=body)
        is_closed = issue["state"].upper() == "CLOSED"
        if want_closed and not is_closed:
            act(f"close #{number} ({task['id']} is {task['status']})")
            counts["closed"] += 1
            changed = True
            if not dry:
                run_gh(["issue", "close", number, *repo, "--comment",
                        f"Closed by `sdlc issues sync`: {task['id']} is {task['status']}."])
        elif not want_closed and is_closed:
            act(f"reopen #{number}: {task['id']} is still {task['status']} in the tracker "
                "(mark it done with evidence via `task update` if it is really finished)")
            counts["reopened"] += 1
            changed = True
            if not dry:
                run_gh(["issue", "reopen", number, *repo])
        if not changed:
            counts["unchanged"] += 1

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
    if dep["status"] != "requested":
        raise SdlcError(f"{dep['id']} is '{dep['status']}', not requested.")
    print(f"{dep['id']}: version {dep['version']} to {dep['env']} using {dep['plan']}")
    confirm_human(f"DEPLOY {dep['id']} TO {dep['env']}")
    dep.update(status="approved", approved_by=args.by, approved_at=now())
    s.save_all()
    s.log("deploy-approve", id=dep["id"], by=args.by)
    print(f"{dep['id']} approved by {args.by}.")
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


def find_issues(s: Store) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    p = s.project
    gate_id = PHASE_GATE.get(p["phase"])
    if gate_id and not s.approved(gate_id):
        errors.append(f"Phase '{p['phase']}' requires {gate_id} approval, which is '{p['gates'][gate_id]['status']}'.")
    for gid in GATE_ORDER:
        g = p["gates"][gid]
        if g["status"] in ("pending", "approved"):
            for a in g.get("artifacts", []):
                if not (s.root / a).exists():
                    errors.append(f"{gid} artifact missing: {a}")
    req_ids = {r["id"] for r in s.requirements}
    for t in s.tasks:
        for r in t["requirements"]:
            if r not in req_ids:
                errors.append(f"{t['id']} references unknown requirement {r}")
        if t["status"] == "done" and not t["evidence"]:
            errors.append(f"{t['id']} is done without evidence")
    for r in s.requirements:
        if r["status"] == "change-pending":
            warnings.append(f"{r['id']} has an unapproved change; re-request G1.")
        if not r.get("acceptance") and r["status"] != "removed":
            warnings.append(f"{r['id']} has no acceptance criteria.")
    if s.approved("G3"):
        for r in s.requirements:
            if r["priority"] == "must" and r["status"] != "removed" and not any(
                r["id"] in t["requirements"] for t in s.tasks
            ):
                errors.append(f"Must-have {r['id']} has no task.")
    errors.extend(audit_issues(s))
    return errors, warnings


def audit_issues(s: Store) -> list[str]:
    """Decisions in state must match a human decision in history.jsonl (catches hand-edited state)."""
    from security_policy import SecurityPolicyError, audit_decisions, read_decision_state

    events = s.history()
    errors = []
    for gid in GATE_ORDER:
        status = s.project["gates"][gid]["status"]
        if status not in ("approved", "rejected"):
            continue
        decision = "gate-approve" if status == "approved" else "gate-reject"
        last_request = max(
            (i for i, e in enumerate(events) if e["event"] == "gate-request" and e.get("gate") == gid),
            default=None,
        )
        if last_request is None or not any(
            e["event"] == decision and e.get("gate") == gid for e in events[last_request + 1:]
        ):
            errors.append(f"{gid} is {status} but history.jsonl has no matching human decision (state edited by hand?).")
    approved_deploys = {e.get("id") for e in events if e["event"] == "deploy-approve"}
    for d in s.project["deployments"]:
        if d["status"] != "requested" and d["id"] not in approved_deploys:
            errors.append(f"{d['id']} is {d['status']} but history.jsonl has no human deploy approval.")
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

    req = sub.add_parser("req", help="Requirements register").add_subparsers(dest="action", required=True)
    p = req.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--id")
    p.add_argument("--type", choices=REQ_TYPES, default="functional")
    p.add_argument("--priority", choices=REQ_PRIORITIES, default="must")
    p.add_argument("--source", help="Where it came from, e.g. requirements/spec.md#login")
    p.add_argument("--acceptance", action="append", help="Acceptance criterion (repeatable)")
    p.set_defaults(func=cmd_req_add)
    p = req.add_parser("update")
    p.add_argument("id")
    p.add_argument("--title")
    p.add_argument("--type", choices=REQ_TYPES)
    p.add_argument("--priority", choices=REQ_PRIORITIES)
    p.add_argument("--source")
    p.add_argument("--status", choices=REQ_STATUSES)
    p.add_argument("--acceptance", action="append")
    p.set_defaults(func=cmd_req_update)
    p = req.add_parser("list")
    p.add_argument("--status", choices=REQ_STATUSES)
    p.set_defaults(func=cmd_req_list)

    task = sub.add_parser("task", help="Backlog and task tracking").add_subparsers(dest="action", required=True)
    p = task.add_parser("add")
    p.add_argument("--title", required=True)
    p.add_argument("--type", choices=TASK_TYPES, default="feature")
    p.add_argument("--req", action="append", help="Requirement id (repeatable)")
    p.add_argument("--depends", action="append", help="Task id this depends on (repeatable)")
    p.add_argument("--estimate")
    p.set_defaults(func=cmd_task_add)
    p = task.add_parser("update")
    p.add_argument("id")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.add_argument("--evidence", action="append", help="Verification evidence, e.g. test command + result")
    p.add_argument("--note")
    p.set_defaults(func=cmd_task_update)
    p = task.add_parser("list")
    p.add_argument("--status", choices=TASK_STATUSES)
    p.set_defaults(func=cmd_task_list)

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

    issues = sub.add_parser("issues", help="Mirror tasks to GitHub Issues (needs gh)").add_subparsers(
        dest="action", required=True
    )
    p = issues.add_parser("sync", help="Create/update/close one issue per task; the tracker is the source of truth")
    p.add_argument("--repo", help="OWNER/REPO (default: the current git remote)")
    p.add_argument("--dry-run", action="store_true", help="Show what would change without touching GitHub")
    p.add_argument("--include-closed", action="store_true", help="Also create issues for done/cancelled tasks")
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
