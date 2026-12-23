"""APICM command integration for the tracker CLI."""
from __future__ import annotations

import importlib
import json
from pathlib import Path
from types import ModuleType

from . import requirement_register, seams, state_store
from .core import SdlcError


def cmd_apicm_configure(args) -> int:
    s = state_store.open_store(args)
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
        seams.confirm_human("ENABLE APICM" if enabled else "DISABLE APICM")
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
    s: state_store.Store,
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


def apicm_lifecycle_summary(s: state_store.Store) -> dict | None:
    configuration = s.project.get("apicm")
    if not isinstance(configuration, dict) or configuration.get("enabled") is not True:
        return None
    try:
        settings, _, apicm_index = _require_apicm_enabled(s)
        records_path = state_store.validate_repo_relative_path(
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
    s = state_store.open_store(args)
    settings, apicm, _ = _require_apicm_enabled(s)
    try:
        relative_path = (
            "." if args.path == "." else
            state_store.validate_repo_relative_path(s.root, args.path, "APICM discovery path")
        )
        result = apicm.discover(s.root, relative_path, settings["excluded_paths"])
    except ValueError as exc:
        raise SdlcError(str(exc)) from exc
    print(json.dumps(result, indent=2))
    return 0


def cmd_apicm_context(args) -> int:
    s = state_store.open_store(args)
    settings, apicm, apicm_index = _require_apicm_enabled(s)
    budget = args.budget if args.budget is not None else apicm.DEFAULT_CONTEXT_BUDGET
    try:
        relative_path = (
            "." if args.path == "." else
            state_store.validate_repo_relative_path(s.root, args.path, "APICM discovery path")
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
    s = state_store.open_store(args)
    _, apicm, _ = _require_apicm_enabled(s)
    try:
        relative = state_store.validate_repo_relative_path(s.root, args.path, "APICM records path")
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
    s = state_store.open_store(args)
    settings, _, apicm_index = _require_apicm_enabled(s)
    try:
        relative = state_store.validate_repo_relative_path(s.root, args.path, "APICM records path")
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
        and requirement_register.effective_requirement_maturity(requirement) == "agreed"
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
    s = state_store.open_store(args)
    settings, _, apicm_index = _require_apicm_enabled(s)
    try:
        relative = state_store.validate_repo_relative_path(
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
    s = state_store.open_store(args)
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
    s = state_store.open_store(args)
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
            seams.confirm_human(f"ACCEPT APICM CITATION BATCH {preview['batch_id']}")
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
            seams.confirm_human(f"DEFER APICM PROPOSAL {args.id}")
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
            seams.confirm_human(f"{args.action.upper()} APICM PROPOSAL {args.id}")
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
