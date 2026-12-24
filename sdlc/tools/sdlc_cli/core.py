"""Shared constants and the tracker error type."""
from __future__ import annotations

import re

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
CHANGE_REVIEW_FILENAME = "change_reviews.json"
# Deliberately not reconciled: divergent approval-evidence settings stop `reconcile` (fail closed).
GITHUB_APPROVERS_FILENAME = "github-approvers.json"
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
    f"{STATE_DIR}/{CHANGE_REVIEW_FILENAME}": "records",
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
