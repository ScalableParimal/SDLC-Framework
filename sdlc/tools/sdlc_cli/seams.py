"""Side-effect seams: clock, human confirmation and GitHub CLI access.

Other modules call these through the module (``seams.now()``) so a single patch
target controls each seam."""
from __future__ import annotations

import datetime as _dt
import shutil
import subprocess
import sys

from .core import SdlcError


def now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat()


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


def run_gh(args: list[str], stdin: str | None = None) -> str:
    if not shutil.which("gh"):
        raise SdlcError("GitHub CLI (gh) not found. Install it and run: gh auth login")
    proc = subprocess.run(
        ["gh", *args], input=stdin, capture_output=True, text=True, encoding="utf-8"
    )
    if proc.returncode != 0:
        raise SdlcError(f"gh {' '.join(args[:2])} failed: {proc.stderr.strip()}")
    return proc.stdout
