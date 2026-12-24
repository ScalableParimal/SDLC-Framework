"""Read-only single-record views for tasks, change requests and requirements (REQ-080)."""
from __future__ import annotations

import json

from . import state_store


def print_record(record: dict) -> int:
    print(json.dumps(record, indent=2))
    return 0


def cmd_task_show(args) -> int:
    s = state_store.open_store(args)
    return print_record(s.find(s.tasks, args.id, "task"))


def cmd_cr_show(args) -> int:
    s = state_store.open_store(args)
    return print_record(s.find(s.change_requests, args.id, "change request"))


def cmd_req_show(args) -> int:
    s = state_store.open_store(args)
    return print_record(s.find(s.requirements, args.id, "requirement"))
