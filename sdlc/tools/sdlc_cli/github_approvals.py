"""Opt-in GitHub-native approval evidence: settings, approver mapping, audit and read-only
verification of PR reviews, CODEOWNERS authority, artifact digests and environment approvals
(REQ-078, ADR-028). Every GitHub call is a GET through ``seams.run_gh``; nothing is written."""
from __future__ import annotations

import base64
import binascii
import json
import re
from urllib.parse import quote

from . import gates, seams, state_store, verification_runner
from .core import GITHUB_APPROVERS_FILENAME, SdlcError

APPROVERS_VERSION = 1
REPOSITORY_PATTERN = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9._-]+")
LOGIN_PATTERN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}")
SHA_PATTERN = re.compile(r"[0-9a-f]{40}")
REVISION_PATTERN = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
SETTING_EVENTS = (
    "github-approvals-enable", "github-approvals-disable", "approver-map", "approver-unmap",
)
# GitHub uses the first CODEOWNERS file found in this order.
CODEOWNERS_PATHS = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")
MAX_REVIEW_PAGES = 30


def default_settings() -> dict:
    return {
        "version": APPROVERS_VERSION, "enabled": False, "repository": None, "environments": {},
        "approvers": {}, "changed_by": None, "changed_at": None,
    }


def load_settings(s: state_store.Store) -> dict | None:
    path = s.dir / GITHUB_APPROVERS_FILENAME
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SdlcError(f"Cannot read {GITHUB_APPROVERS_FILENAME}: {exc}") from exc
    if not isinstance(data, dict):
        raise SdlcError(f"{GITHUB_APPROVERS_FILENAME} must contain an object.")
    return data


def settings(s: state_store.Store) -> dict:
    return load_settings(s) or default_settings()


def github_approvals_enabled(s: state_store.Store) -> bool:
    data = load_settings(s)
    return data is not None and data.get("enabled") is True


def save_settings(s: state_store.Store, data: dict) -> None:
    s._save(GITHUB_APPROVERS_FILENAME, data)


def require_name(value: str, what: str) -> str:
    value = (value or "").strip()
    if not value:
        raise SdlcError(f"Provide a non-blank {what}.")
    return value


def require_login(value: str) -> str:
    login = (value or "").strip().lstrip("@")
    if not LOGIN_PATTERN.fullmatch(login):
        raise SdlcError(f"Invalid GitHub login {value!r}.")
    return login


def parse_environments(values: list[str]) -> dict:
    environments = {}
    for value in values or []:
        tracker_env, sep, github_env = value.partition("=")
        tracker_env, github_env = tracker_env.strip(), github_env.strip()
        if not sep or not tracker_env or not github_env or len(github_env) > 255 or any(
            ord(ch) < 32 for ch in tracker_env + github_env
        ):
            raise SdlcError("Use --environment TRACKER_ENV=GITHUB_ENVIRONMENT with non-blank names.")
        if tracker_env in environments:
            raise SdlcError(f"Environment {tracker_env!r} is mapped more than once.")
        environments[tracker_env] = github_env
    return environments


def github_environment(data: dict, tracker_env: str) -> str:
    return data.get("environments", {}).get(tracker_env, tracker_env)


def mapped_login(data: dict, by: str) -> str:
    login = data.get("approvers", {}).get(by.strip())
    if not login:
        raise SdlcError(
            f"No GitHub login is mapped to approver {by.strip()!r}; a human must run "
            "`approvers map` first. No tracker-only fallback while GitHub approval evidence is on."
        )
    return login


def replay_settings(events: list[dict]) -> dict | None:
    """Rebuild the settings from audit history; None if no setting change was ever recorded."""
    data = None
    for event in events:
        kind = event.get("event")
        if kind not in SETTING_EVENTS:
            continue
        data = dict(data or default_settings())
        data["approvers"] = dict(data["approvers"])
        if kind == "github-approvals-enable":
            data.update(enabled=True, repository=event.get("repository"),
                        environments=dict(event.get("environments") or {}))
        elif kind == "github-approvals-disable":
            data["enabled"] = False
        elif kind == "approver-map":
            data["approvers"][event.get("name")] = event.get("login")
        else:
            data["approvers"].pop(event.get("name"), None)
        data.update(changed_by=event.get("by"), changed_at=event.get("at"))
    return data


def github_approvals_issues(s: state_store.Store) -> list[str]:
    """The settings file must equal the replay of its human-confirmed audit events."""
    try:
        data = load_settings(s)
    except SdlcError as exc:
        return [str(exc)]
    expected = replay_settings(s.history())
    if data is None and expected is None:
        return []
    if data != expected:
        return [f"{GITHUB_APPROVERS_FILENAME} does not match its audit history in history.jsonl."]
    return []


def github_status_lines(s: state_store.Store) -> list[str]:
    if not github_approvals_enabled(s):
        return []
    data = settings(s)
    return [
        f"GitHub approval evidence: on for {data['repository']} "
        f"({len(data['approvers'])} approver(s) mapped); approvals need --github-pr or --github-run"
    ]


def apply_change(s: state_store.Store, event: str, confirmation: str, change) -> dict:
    """Confirm, reload, apply one setting change and record it in the audit history."""
    before = settings(s)
    seams.confirm_human(confirmation)
    s.load_all()
    data = settings(s)
    if data != before:
        raise SdlcError("GitHub approval settings changed during confirmation. Run the command again.")
    details = change(data)
    data.update(changed_by=details["by"], changed_at=details["at"])
    save_settings(s, data)
    s.log(event, **details)
    return data


def cmd_github_approvals(args) -> int:
    s = state_store.open_store(args)
    data = settings(s)
    if args.action == "status":
        if not data["enabled"]:
            print("GitHub approval evidence: disabled (typed-confirmation approvals apply)")
        else:
            print(f"GitHub approval evidence: enabled for {data['repository']} "
                  f"by {data['changed_by']} at {data['changed_at']}")
        for tracker_env, github_env in sorted(data["environments"].items()):
            print(f"  environment {tracker_env} -> {github_env}")
        for name, login in sorted(data["approvers"].items()):
            print(f"  approver {name} -> @{login}")
        if not data["approvers"]:
            print("  no approvers mapped")
        return 0
    by = require_name(args.by, "decision maker name (--by)")
    if args.action == "enable":
        if data["enabled"]:
            raise SdlcError("GitHub approval evidence is already enabled; disable it first to change settings.")
        repository = (args.repo or "").strip()
        if not REPOSITORY_PATTERN.fullmatch(repository):
            raise SdlcError("--repo must use OWNER/REPO format.")
        environments = parse_environments(args.environment)
        print(f"Enabling requires a verified GitHub PR review (--github-pr) for gate, CR and change-review "
              f"approvals, and a GitHub environment approval (--github-run) for deployments, in {repository}.")
        print("Approvals are refused when evidence is missing or unverifiable; there is no tracker-only fallback.")

        def change(current: dict) -> dict:
            current.update(enabled=True, repository=repository, environments=environments)
            return {"repository": repository, "environments": environments, "by": by, "at": seams.now()}

        apply_change(s, "github-approvals-enable", "ENABLE GITHUB APPROVALS", change)
        print(f"GitHub approval evidence: enabled for {repository}")
        return 0
    if not data["enabled"]:
        raise SdlcError("GitHub approval evidence is already disabled.")

    def disable(current: dict) -> dict:
        current["enabled"] = False
        return {"by": by, "at": seams.now()}

    apply_change(s, "github-approvals-disable", "DISABLE GITHUB APPROVALS", disable)
    print("GitHub approval evidence: disabled")
    return 0


def cmd_approvers(args) -> int:
    s = state_store.open_store(args)
    data = settings(s)
    by = require_name(args.by, "decision maker name (--by)")
    name = require_name(args.name, "approver name (--name)")
    if args.action == "map":
        login = require_login(args.login)
        if data["approvers"].get(name) == login:
            raise SdlcError(f"{name} is already mapped to @{login}.")
        if other := [n for n, mapped in data["approvers"].items() if mapped.lower() == login.lower() and n != name]:
            raise SdlcError(f"@{login} is already mapped to {other[0]}; one login per approver name.")

        def change(current: dict) -> dict:
            current["approvers"][name] = login
            return {"name": name, "login": login, "by": by, "at": seams.now()}

        apply_change(s, "approver-map", f"MAP {name} TO {login}", change)
        print(f"Approver {name} mapped to @{login}.")
        return 0
    current_login = data["approvers"].get(name)
    if current_login is None:
        raise SdlcError(f"{name} has no GitHub login mapping.")
    if args.login is not None and require_login(args.login).lower() != current_login.lower():
        raise SdlcError(f"{name} is mapped to @{current_login}, not @{args.login.lstrip('@')}.")

    def unmap(current: dict) -> dict:
        current["approvers"].pop(name)
        return {"name": name, "login": current_login, "by": by, "at": seams.now()}

    apply_change(s, "approver-unmap", f"UNMAP {name}", unmap)
    print(f"Approver {name} unmapped.")
    return 0


# ----------------------------------------------------------------- verification

def unverifiable(reason: str) -> SdlcError:
    return SdlcError(f"GitHub approval evidence refused: {reason} No tracker-only fallback while the mode is on.")


def gh_get(endpoint: str) -> object:
    """One read-only GitHub API GET; any failure (including gh missing or unauthenticated) refuses."""
    try:
        output = seams.run_gh(["api", endpoint])
    except SdlcError as exc:
        raise unverifiable(f"cannot read {endpoint.split('?')[0]} ({exc}).") from exc
    try:
        return json.loads(output)
    except ValueError as exc:
        raise unverifiable(f"{endpoint.split('?')[0]} returned invalid JSON.") from exc


def gh_file(repository: str, path: str, ref: str) -> bytes | None:
    """File bytes at ``ref``, or None when GitHub reports it does not exist (HTTP 404)."""
    endpoint = f"repos/{repository}/contents/{quote(path, safe='/')}?ref={ref}"
    try:
        output = seams.run_gh(["api", endpoint])
    except SdlcError as exc:
        if "HTTP 404" in str(exc):
            return None
        raise unverifiable(f"cannot read {path} at {ref[:12]} ({exc}).") from exc
    try:
        data = json.loads(output)
    except ValueError as exc:
        raise unverifiable(f"{path} at {ref[:12]} returned invalid JSON.") from exc
    if not isinstance(data, dict) or data.get("type") != "file" or data.get("encoding") != "base64":
        raise unverifiable(f"{path} at {ref[:12]} is not a readable file (too large or not a file).")
    try:
        return base64.b64decode(str(data.get("content") or ""), validate=False)
    except (binascii.Error, ValueError) as exc:
        raise unverifiable(f"{path} at {ref[:12]} has undecodable content.") from exc


def codeowners_regex(pattern: str) -> re.Pattern | None:
    """Translate a CODEOWNERS pattern (gitignore subset GitHub supports) to a path regex."""
    body = pattern.strip("/")
    if not body or pattern.startswith("!") or "[" in pattern or "\\" in pattern:
        return None
    anchored = pattern.startswith("/") or "/" in pattern.rstrip("/")
    out, i = "", 0
    while i < len(body):
        if body.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif body.startswith("/**", i) and i + 3 == len(body):
            out, i = out + "/.*", i + 3
        elif body.startswith("**", i):
            out, i = out + ".*", i + 2
        elif body[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif body[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(body[i]), i + 1
    if pattern.endswith("/"):
        suffix = "/.*"
    elif body.split("/")[-1] == "*":
        suffix = ""  # GitHub: `docs/*` owns files directly in docs/, not nested ones.
    else:
        suffix = "(?:/.*)?"
    return re.compile(("" if anchored else "(?:.*/)?") + out + suffix)


def parse_codeowners(text: str) -> list[tuple[re.Pattern, list[str]]]:
    rules = []
    for line in text.splitlines():
        tokens = line.strip().split()
        if not tokens or tokens[0].startswith("#"):
            continue
        owners = []
        for token in tokens[1:]:
            if token.startswith("#"):
                break
            owners.append(token)
        regex = codeowners_regex(tokens[0])
        if regex is not None:
            rules.append((regex, owners))
    return rules


def codeowners_authority(repository: str, commit: str, login: str, paths: list[str]) -> str:
    """Require the last matching CODEOWNERS rule for every path to name ``login``."""
    for location in CODEOWNERS_PATHS:
        content = gh_file(repository, location, commit)
        if content is not None:
            break
    else:
        raise unverifiable(f"no CODEOWNERS file at reviewed commit {commit[:12]}.")
    try:
        rules = parse_codeowners(content.decode("utf-8"))
    except UnicodeError as exc:
        raise unverifiable(f"{location} at {commit[:12]} is not UTF-8.") from exc
    for path in paths:
        owners = None
        for regex, rule_owners in rules:
            if regex.fullmatch(path):
                owners = rule_owners
        if not owners:
            raise unverifiable(f"{path} has no CODEOWNERS owner in {location} at {commit[:12]}.")
        users = [owner[1:].lower() for owner in owners if owner.startswith("@") and "/" not in owner]
        if login.lower() in users:
            continue
        if not users:
            raise unverifiable(
                f"{path} is owned only by team or email owners ({', '.join(owners)}); "
                "team membership cannot be verified. Add an individual owner."
            )
        raise unverifiable(f"{path} CODEOWNERS owners ({', '.join(owners)}) do not include @{login}.")
    return location


def latest_review(repository: str, pr: int, login: str) -> dict:
    reviews = []
    for page in range(1, MAX_REVIEW_PAGES + 1):
        batch = gh_get(f"repos/{repository}/pulls/{pr}/reviews?per_page=100&page={page}")
        if not isinstance(batch, list):
            raise unverifiable(f"PR #{pr} reviews are not a list.")
        reviews.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise unverifiable(f"PR #{pr} has too many reviews to verify.")
    mine = [
        review for review in reviews
        if isinstance(review, dict)
        and str((review.get("user") or {}).get("login") or "").lower() == login.lower()
        and review.get("state") not in ("DISMISSED", "PENDING")
    ]
    if not mine:
        raise unverifiable(f"PR #{pr} has no submitted, non-dismissed review by @{login}.")
    review = mine[-1]
    if review.get("state") != "APPROVED":
        raise unverifiable(f"the latest review by @{login} on PR #{pr} is {review.get('state')}, not APPROVED.")
    commit = str(review.get("commit_id") or "").lower()
    if not SHA_PATTERN.fullmatch(commit) or type(review.get("id")) is not int:
        raise unverifiable(f"the approving review on PR #{pr} has no usable review ID or commit.")
    return {**review, "commit_id": commit}


def verify_pr_review(repository: str, pr: int, login: str, artifacts: dict[str, str]) -> dict:
    """Read-only PR, review, CODEOWNERS and artifact-digest verification (ADR-028 decision 2)."""
    pull = gh_get(f"repos/{repository}/pulls/{pr}")
    base = ((pull.get("base") or {}).get("repo") or {}) if isinstance(pull, dict) else {}
    if not isinstance(pull, dict) or pull.get("number") != pr or str(
        base.get("full_name") or ""
    ).lower() != repository.lower():
        raise unverifiable(f"PR #{pr} does not belong to {repository}.")
    review = latest_review(repository, pr, login)
    commit = review["commit_id"]
    codeowners_authority(repository, commit, login, sorted(artifacts))
    for path, expected in sorted(artifacts.items()):
        content = gh_file(repository, path, commit)
        if content is None:
            raise unverifiable(f"{path} is not present at reviewed commit {commit[:12]}.")
        try:
            digest = gates.artifact_digest(content, path)
        except SdlcError as exc:
            raise unverifiable(f"{exc} (at reviewed commit {commit[:12]}).") from exc
        if digest != expected:
            raise unverifiable(
                f"{path} at reviewed commit {commit[:12]} does not match the requested hash; "
                "the reviewer approved different content."
            )
    return {
        "method": "github-pr-review", "repository": repository, "pull_request": pr, "login": login,
        "review_id": review["id"], "url": review.get("html_url"), "reviewed_commit": commit,
        "verified_at": seams.now(),
    }


def require_pr_evidence(s: state_store.Store, args, by: str, artifacts: dict[str, str]) -> dict | None:
    """Evidence for a gate, CR or change-review approval; None (no check) while the mode is off."""
    pr = getattr(args, "github_pr", None)
    if not github_approvals_enabled(s):
        if pr is not None:
            raise SdlcError("GitHub approval evidence is disabled; omit --github-pr.")
        return None
    if pr is None:
        raise unverifiable("provide --github-pr <number> for the pull request reviewed by the approver.")
    if pr <= 0:
        raise unverifiable("--github-pr must be a positive pull request number.")
    if not artifacts or not all(isinstance(value, str) for value in artifacts.values()):
        raise unverifiable("the request has no recorded artifact hashes to compare; request it again.")
    data = settings(s)
    return verify_pr_review(data["repository"], pr, mapped_login(data, by), artifacts)


def verify_environment_approval(repository: str, run: int, login: str, environment: str, revision: str) -> dict:
    """Read-only check of a workflow run's environment approval (ADR-028 decision 3)."""
    data = gh_get(f"repos/{repository}/actions/runs/{run}")
    owner = ((data.get("repository") or {}).get("full_name") or "") if isinstance(data, dict) else ""
    if not isinstance(data, dict) or data.get("id") != run or str(owner).lower() != repository.lower():
        raise unverifiable(f"workflow run {run} does not belong to {repository}.")
    head = str(data.get("head_sha") or "").lower()
    if head != revision.lower():
        raise unverifiable(
            f"workflow run {run} ran {head[:12] or 'an unknown commit'}, not the deployment's "
            f"candidate revision {revision[:12]}."
        )
    approvals = gh_get(f"repos/{repository}/actions/runs/{run}/approvals")
    if not isinstance(approvals, list):
        raise unverifiable(f"workflow run {run} approvals are not a list.")
    decisions = [
        entry for entry in approvals
        if isinstance(entry, dict) and any(
            isinstance(env, dict) and str(env.get("name") or "").lower() == environment.lower()
            for env in entry.get("environments") or []
        )
    ]
    if any(entry.get("state") != "approved" for entry in decisions):
        raise unverifiable(f"workflow run {run} has a non-approved decision for environment {environment}.")
    if not any(str((entry.get("user") or {}).get("login") or "").lower() == login.lower() for entry in decisions):
        raise unverifiable(f"workflow run {run} has no approval by @{login} for environment {environment}.")
    return {
        "method": "github-environment-approval", "repository": repository, "run_id": run,
        "environment": environment, "login": login, "url": data.get("html_url"),
        "head_sha": head, "verified_at": seams.now(),
    }


def candidate_revision(s: state_store.Store) -> str | None:
    """The commit a deployment request is bound to while the mode is on; None while off."""
    if not github_approvals_enabled(s):
        return None
    revision = verification_runner.verification_candidate_revision(s.root)
    if not revision or not REVISION_PATTERN.fullmatch(revision):
        raise unverifiable("the repository HEAD commit is unavailable, so the deployment cannot be bound "
                           "to a candidate revision.")
    return revision


def require_run_evidence(s: state_store.Store, args, dep: dict) -> dict | None:
    run = getattr(args, "github_run", None)
    if not github_approvals_enabled(s):
        if run is not None:
            raise SdlcError("GitHub approval evidence is disabled; omit --github-run.")
        return None
    if run is None:
        raise unverifiable("provide --github-run <run-id> for the release run approved in the GitHub environment.")
    if run <= 0:
        raise unverifiable("--github-run must be a positive workflow run ID.")
    revision = dep.get("candidate_revision")
    if not isinstance(revision, str) or not REVISION_PATTERN.fullmatch(revision):
        raise unverifiable(f"{dep['id']} has no recorded candidate revision; request the deployment again.")
    data = settings(s)
    return verify_environment_approval(
        data["repository"], run, mapped_login(data, args.by), github_environment(data, dep["env"]), revision,
    )