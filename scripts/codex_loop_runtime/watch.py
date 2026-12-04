"""Local observation stream for tools invoked by the Gemini bridge."""

import argparse
import json
import os
import time
from datetime import datetime, timezone

from .workspace_registry import codex_loop_home


def append_event(**fields):
    path = codex_loop_home() / "events.jsonl"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    event = {"ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), **fields}
    data = (json.dumps(event, ensure_ascii=True) + "\n").encode()
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        os.write(fd, data)
    finally:
        os.close(fd)


def decode(line):
    try:
        return json.loads(line)
    except (ValueError, UnicodeError):
        return None


def recent_tool_events():
    path = codex_loop_home() / "events.jsonl"
    latest = {}
    if path.is_file():
        with path.open("rb") as stream:
            stream.seek(max(0, path.stat().st_size - 1024 * 1024))
            for line in stream:
                event = decode(line)
                if event and event.get("task_id") and event.get("tool") != "loop_status":
                    latest[event["task_id"]] = event
    return latest


def run_watch(argv):
    parser = argparse.ArgumentParser(prog="codex-loop watch", description=__doc__)
    parser.add_argument("project", nargs="?")
    parser.add_argument("--once", action="store_true", help="Print existing events and exit")
    args = parser.parse_args(argv)
    path = codex_loop_home() / "events.jsonl"
    start_at_end = path.is_file() and not args.once
    try:
        while not path.is_file():
            if args.once:
                return 0
            time.sleep(.15)
        with path.open("rb") as stream:
            if start_at_end:
                stream.seek(0, os.SEEK_END)
            while True:
                offset = stream.tell()
                line = stream.readline()
                if not line.endswith(b"\n"):
                    if args.once:
                        break
                    stream.seek(offset)
                    time.sleep(.15)
                    continue
                event = decode(line)
                if not event or (args.project and event.get("project") != args.project):
                    continue
                icon = "▸" if event["phase"] == "start" else "✓" if event.get("ok") else "✗"
                detail = event.get("detail") or {}
                print(f"[{event['ts']}] {event.get('project') or '-'} "
                      f"({(event.get('task_id') or '-')[:8]}) {icon} {event['tool']} "
                      f"{json.dumps(detail, ensure_ascii=False) if detail else ''}", flush=True)
    except KeyboardInterrupt:
        pass
    return 0
