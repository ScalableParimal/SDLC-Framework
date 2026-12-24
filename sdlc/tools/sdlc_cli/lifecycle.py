"""Project initialization, synthetic samples, status and phase transitions."""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from . import apicm_cli, github_approvals, requirement_register, risk_routing, seams, state_store, ux_workflow
from .core import (
    CR_FILENAME, DEFAULT_DOCS_ROOT, DEFAULT_REQUIREMENTS_ROOT, DOC_DIRS, GATE_ORDER, GATES,
    PHASE_GATE, SAMPLE_DOCUMENTS, SAMPLE_PHASES, SdlcError, STATE_DIR,
)


# ---------------------------------------------------------------- init/status

def cmd_init(args) -> int:
    root = Path(args.root or ".").resolve()
    store = state_store.Store(root)
    if (store.dir / "project.json").exists():
        raise SdlcError(f"Already initialized: {store.dir}")
    paths = {
        "docs": state_store.validate_repo_relative_path(root, args.docs_dir, "docs path"),
        "requirements": state_store.validate_repo_relative_path(root, args.requirements_dir, "requirements path"),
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
        "created_at": seams.now(),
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


def validate_sample_target(raw_target: Path) -> Path:
    if raw_target.is_symlink():
        raise SdlcError("Sample destination must not be a symbolic link.")
    target = raw_target.resolve()
    framework_root = Path(__file__).resolve().parents[3]
    if state_store.path_is_within(target, framework_root):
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

    sample_dir = Path(__file__).resolve().parents[2] / "samples"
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

    store = state_store.Store(root)
    store.project = {
        "name": "SDLC Sample Project",
        "created_at": seams.now(),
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
        decided_at = seams.now()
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


def next_step(store: state_store.Store) -> str:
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


def cmd_status(args) -> int:
    s = state_store.open_store(args)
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
    if warning := ux_workflow.ux_classification_warning(s):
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
    for line in risk_routing.risk_status_lines(s):
        print(line)
    for line in github_approvals.github_status_lines(s):
        print(line)
    apicm_summary = apicm_cli.apicm_lifecycle_summary(s)
    if apicm_summary is not None:
        print(apicm_cli.format_apicm_lifecycle_summary(apicm_summary))
    return 0


# ---------------------------------------------------------------------- phase

def cmd_phase(args) -> int:
    s = state_store.open_store(args)
    phase = args.phase
    gate_id = PHASE_GATE.get(phase)
    if gate_id:
        requirement_register.require_requirements_approval(s, f"enter '{phase}'")
    if gate_id and not s.approved(gate_id):
        raise SdlcError(f"Cannot enter '{phase}': gate {gate_id} ({GATES[gate_id][0]}) is not approved.")
    old = s.project["phase"]
    s.project["phase"] = phase
    s.save_all()
    s.log("phase", old=old, new=phase)
    print(f"Phase: {old} -> {phase}")
    return 0
