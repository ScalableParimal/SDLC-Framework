#!/usr/bin/env python3
"""Install (or upgrade) the Agentic SDLC framework into another repository.

    python sdlc/tools/install.py <target-dir> [--requirements spec.md] [--name "Project"] [--git-init]

Only framework-owned files are copied. Your docs/, .sdlc/ state and requirement documents are
never touched. Existing files that differ are skipped unless --force is given.
Standard library only.
"""
from __future__ import annotations

import argparse
import filecmp
import shutil
import subprocess
import sys
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2]

# Framework-owned files and folders, relative to the repository root.
MANIFEST = [
    "AGENTS.md",
    ".github/copilot-instructions.md",
    ".github/agents/sdlc.agent.md",
    ".github/prompts",
    ".github/workflows/sdlc-governance.yml",
    ".github/workflows/security-scan.yml",
    "security",
    "sdlc",
    "requirements/README.md",
]
GITIGNORE_LINES = [
    "__pycache__/",
    "*.pyc",
    ".sdlc/*.tmp",
    ".env",
    ".env.*",
    "security-output/",
]
SKIP_PARTS = {"__pycache__"}


def framework_files() -> list[Path]:
    files: list[Path] = []
    for entry in MANIFEST:
        path = SOURCE / entry
        if path.is_dir():
            files.extend(
                p for p in sorted(path.rglob("*"))
                if p.is_file() and not SKIP_PARTS & set(p.parts) and p.suffix != ".pyc"
            )
        elif path.is_file():
            files.append(path)
        else:
            raise SystemExit(f"error: framework file missing from source: {entry}")
    return files


def merge_gitignore(target: Path, dry: bool) -> str:
    path = target / ".gitignore"
    existing = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    missing = [line for line in GITIGNORE_LINES if line not in existing]
    if not missing:
        return "unchanged"
    if not dry:
        text = "\n".join(existing + ([""] if existing else []) + ["# Agentic SDLC framework", *missing]) + "\n"
        path.write_text(text, encoding="utf-8")
    return f"added {len(missing)} line(s)"


def install(target: Path, force: bool = False, dry: bool = False) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {"added": [], "updated": [], "unchanged": [], "skipped": []}
    for src in framework_files():
        rel = src.relative_to(SOURCE)
        dst = target / rel
        if not dst.exists():
            kind = "added"
        elif filecmp.cmp(src, dst, shallow=False):
            result["unchanged"].append(rel.as_posix())
            continue
        elif force:
            kind = "updated"
        else:
            result["skipped"].append(rel.as_posix())
            continue
        result[kind].append(rel.as_posix())
        if not dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="install", description=__doc__.splitlines()[0])
    parser.add_argument("target", help="Repository folder to install into (created if missing)")
    parser.add_argument("--force", action="store_true", help="Overwrite framework files that differ (upgrade)")
    parser.add_argument("--dry-run", action="store_true", help="Show what would change")
    parser.add_argument("--requirements", action="append", default=[],
                        help="Requirement document to copy into requirements/ (repeatable)")
    parser.add_argument("--name", help="Also initialize the SDLC project with this name")
    parser.add_argument("--git-init", action="store_true", help="Run 'git init -b main' if the target is not a git repo")
    args = parser.parse_args(argv)

    target = Path(args.target).resolve()
    if target == SOURCE:
        print("error: target is the framework source itself", file=sys.stderr)
        return 2
    docs = [Path(r).resolve() for r in args.requirements]
    for doc in docs:
        if not doc.is_file():
            print(f"error: requirement document not found: {doc}", file=sys.stderr)
            return 2
    if (target / ".sdlc" / "project.json").exists() and args.name:
        print("error: target already has an SDLC project; omit --name", file=sys.stderr)
        return 2

    prefix = "[dry-run] " if args.dry_run else ""
    if not args.dry_run:
        target.mkdir(parents=True, exist_ok=True)
    result = install(target, force=args.force, dry=args.dry_run)
    for kind in ("added", "updated", "skipped"):
        for rel in result[kind]:
            note = "  (differs; rerun with --force to overwrite)" if kind == "skipped" else ""
            print(f"{prefix}{kind:<8} {rel}{note}")
    print(f"{prefix}.gitignore: {merge_gitignore(target, args.dry_run) if target.exists() else 'would be created'}")

    for doc in docs:
        dst = target / "requirements" / doc.name
        if dst.exists() and not filecmp.cmp(doc, dst, shallow=False):
            print(f"{prefix}skipped  requirements/{doc.name}  (a different file with this name exists)")
            continue
        print(f"{prefix}copied   requirements/{doc.name}")
        if not args.dry_run:
            shutil.copy2(doc, dst)

    if args.dry_run:
        print("Dry run: nothing was written.")
        return 0

    if args.git_init and not (target / ".git").exists():
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=target, check=True)
        print("git      initialized (branch main)")

    if args.name:
        code = subprocess.run(
            [sys.executable, "sdlc/tools/sdlc.py", "init", "--name", args.name], cwd=target
        ).returncode
        if code != 0:
            return code

    counts = ", ".join(f"{k}={len(v)}" for k, v in result.items())
    print(f"\nInstalled Agentic SDLC framework into {target} ({counts}).")
    print("Next: open the folder in VS Code, put your requirement document in requirements/ "
          "(if not done) and run /sdlc-start in Copilot Chat.")
    return 1 if result["skipped"] else 0


if __name__ == "__main__":
    sys.exit(main())
