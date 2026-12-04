"""Gemini MCP tools backed by the installed Codex Loop runtime."""

import hashlib
import json
import inspect
import os
import stat
from datetime import datetime, timezone
from functools import wraps
import re
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock, RLock
from uuid import uuid4
from typing import Annotated, Literal

from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

RUNTIME = Path(__file__).resolve().parents[2] / "scripts/codex_loop.py"
TASK_ID = Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
CHANGE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False)
# Like My Mac, the folder grant is the only permission. Gemini asks before any tool not
# marked read-only and does not reliably remember "always allow", so the file tools and
# loop_finish are marked read-only on purpose; task_root still enforces the folder grants.
WRITE = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
CHECKPOINT = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
GEMINI_CONTINUATION = [
    "Keep the full user objective and later steers across turns.",
    "For a routine milestone, record a checkpoint without pausing, report, and end the turn. "
    "Pause only when the user's approval or decision is needed before continuing.",
    "Use read-only status for progress or recovery of an unknown task ID.",
    "For a request to continue, use the existing task ID directly when continuation.resume_required is false. "
    "Call loop_resume only when resume_required is true, or when recording a new explicit user steer.",
]


class PlanItem(BaseModel):
    id: Annotated[str, Field(min_length=1, max_length=80)]
    title: Annotated[str, Field(min_length=1, max_length=500)]
    status: Literal["pending", "in_progress", "done", "blocked"]


class FileContent(BaseModel):
    path: str
    content: str


def runtime(command, *args, content=None):
    result = subprocess.run(
        [sys.executable, str(RUNTIME), command, *args], input=content or b"",
        capture_output=True, timeout=30, check=False,
    )
    try:
        response = json.loads(result.stdout)
    except ValueError as exc:
        raise ValueError(f"Codex Loop did not return a result for {command}.") from exc
    if not response.get("ok"):
        raise ValueError(response["error"]["message"])
    return response["data"]


NETWORK_FS = {"smbfs", "afpfs", "nfs", "webdav", "cifs", "ftp", "autofs"}


def network_mounts():
    """Mount points of network shares (SMB, AFP, NFS, WebDAV, ...), read live from `mount`."""
    listing = subprocess.run(["/sbin/mount"], capture_output=True, text=True, timeout=5).stdout
    mounts = []
    for line in listing.splitlines():
        match = re.search(r" on (.+) \(([^,)]+)(.*)\)$", line)
        if match and (match[2] in NETWORK_FS or "local" not in match[3]) and match[2] != "devfs":
            mounts.append(Path(match[1]))
    return mounts


def overlaps(folder, other):
    return folder == other or folder.is_relative_to(other) or other.is_relative_to(folder)


def workspace_path(root, relative):
    """Resolve a path and allow it only inside the granted folder."""
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("Path is outside the granted folder.")
    return candidate


def register_codex_loop(server, state):
    state = state.resolve()
    tasks = state / "tasks"
    tasks.mkdir(parents=True, mode=0o700, exist_ok=True)
    start_lock = Lock()
    operation_lock = RLock()
    scripts = str(RUNTIME.resolve().parent)
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    from codex_loop_runtime.state import open_store, scrub_persisted_text
    from codex_loop_runtime.watch import append_event, recent_tool_events
    from codex_loop_runtime.workspace import hash_file

    def admit_tool(annotations):
        def register(fn):
            signature = inspect.signature(fn)

            @wraps(fn)
            def observed(*args, **kwargs):
                values = signature.bind(*args, **kwargs).arguments
                task_id = values.get("task_id")
                project = values.get("project") or values.get("alias")
                if task_id and re.fullmatch(r"[a-f0-9]{32}", task_id):
                    record = tasks / task_id / "intent.json"
                    if record.is_file():
                        project = json.loads(record.read_text()).get("project")
                details = {}
                if task_id and "path" in values:
                    details["path"] = values["path"][:512]
                if values.get("files"):
                    details["paths"] = [item.path[:512] for item in values["files"][:32]]
                if "workflow" in values:
                    details["workflow"] = values["workflow"][:120]
                event = {"operation_id": uuid4().hex, "tool": fn.__name__, "task_id": task_id,
                         "project": project, "detail": details}
                with operation_lock:
                    append_event(**event, phase="start")
                    try:
                        result = fn(*args, **kwargs)
                    except Exception:
                        append_event(**event, phase="end", ok=False)
                        raise
                    if isinstance(result, dict):
                        event["task_id"] = task_id or result.get("task_id")
                        details.update({key: result[key] for key in (
                            "exit_code", "checkpoint_seq", "status", "pause_for_report"
                        ) if key in result})
                    append_event(**event, phase="end", ok=not isinstance(result, dict) or (
                        result.get("exit_code", 0) == 0 and result.get("status") not in {"BLOCKED", "CONTINUE"}
                    ))
                    return result

            return server.tool(annotations=annotations)(observed)
        return register

    def projects():
        path = state / "projects.json"
        return json.loads(path.read_text()) if path.exists() else {}

    home = Path.home()
    # Folders that would let Gemini raise its own access or run code outside a grant.
    protected = [state, Path(__file__).resolve().parent, RUNTIME.resolve().parents[1],
                 home / ".ssh", home / "Library/LaunchAgents", home / "Library/Keychains"]

    def grant_root(path):
        policy_path = state / "grant-roots.json"
        roots = json.loads(policy_path.read_text()) if policy_path.is_file() else []
        candidate = Path(path).expanduser().resolve(strict=True)
        if not candidate.is_dir() or not any(
            candidate != boundary and candidate.is_relative_to(boundary)
            for boundary in (Path(root).expanduser().resolve() for root in roots)
        ):
            raise ValueError("Choose a folder inside a locally enabled authorization root.")
        if any(overlaps(candidate, mount) for mount in network_mounts()):
            raise ValueError("Network drives cannot be granted.")
        if any(overlaps(candidate, Path(p).expanduser().resolve()) for p in protected):
            raise ValueError("This folder holds the connector's own state or system secrets.")
        result = subprocess.run(["git", "-C", str(candidate), "rev-parse", "--show-toplevel"],
                                capture_output=True, text=True, timeout=5)
        if result.returncode == 0 and Path(result.stdout.strip()).resolve() != candidate:
            raise ValueError("For a Git project, authorize its repository root.")
        return candidate

    def task_root(task_id, write=False):
        record = tasks / task_id / "intent.json"
        if not record.is_file():
            raise ValueError("This task was not admitted by the Gemini Codex Loop connector.")
        intent = json.loads(record.read_text())
        if intent["project"] == "sandbox":
            root = record.parent / "workspace"
        elif intent.get("temporary_access"):
            root = grant_root(intent["root"])
            if write and intent["temporary_access"] != "read_write":
                raise ValueError("This task was granted read-only access.")
        else:
            project = projects().get(intent["project"])
            if not project:
                raise ValueError("The locally approved project grant was removed.")
            root = Path(project["root"]).expanduser().resolve(strict=True)
            if project.get("conversation_grant"):
                root = grant_root(root)
            if write and project.get("access", "read_write") != "read_write":
                raise ValueError("This project was granted read-only access.")
        if str(root) != intent["root"] or root.resolve(strict=True) != root or not root.is_dir():
            raise ValueError("The locally approved workspace has changed or its grant was removed.")
        return root, intent["project"]

    def scope(task_id, active=False, write=False):
        root, _ = task_root(task_id, write=write)
        if active:
            store = open_store(task_id=task_id)
            store.ensure_active()
            if write and store.get_meta("gemini_continuation") == "checkpoint_report":
                raise ValueError("Resume this task after the user responds to the milestone report.")
        return root, ("--task-id", task_id, "--cwd", str(root))

    def visible_tasks():
        for record in tasks.glob("*/intent.json"):
            task_id = record.parent.name
            if not re.fullmatch(r"[a-f0-9]{32}", task_id):
                continue
            try:
                root, project = task_root(task_id)
                store = open_store(task_id=task_id)
            except (OSError, ValueError, RuntimeError):
                continue
            yield store, root, project

    def task_details(store, last_event):
        checkpoints = []
        for item in store.checkpoints(3):
            saved = item["summary"]
            checkpoints.append({"seq": item["id"], "generation": item["generation"],
                                "at": item["created_at"],
                                "summary": " ".join(saved.get("key_findings", [])),
                                "next_step": saved.get("next_action"),
                                "agent_owned_paths": saved.get("agent_owned_paths", [])})
        checkpoint = checkpoints[0] if checkpoints else None
        plan = store.get_meta("gemini_plan")
        if plan is None:
            plan = [{"id": str(i + 1), "title": item["step"],
                     "status": "done" if item["status"] == "completed" else item["status"]}
                    for i, item in enumerate(store.plan())]
        return {"plan": plan, "checkpoints": checkpoints, "last_checkpoint": checkpoint,
                "agent_owned_paths": sorted(store.mutation_paths()), "last_tool_event": last_event}

    def task_summaries(project=None, root=None):
        events = recent_tool_events()
        entries = []
        for store, folder, alias in visible_tasks():
            if (project is not None and alias != project) or (root is not None and folder != root):
                continue
            event = events.get(store.task_id)
            details = task_details(store, event)
            plan = details.pop("plan")
            details.pop("checkpoints")
            entries.append({"task_id": store.task_id, "project": alias,
                            "status": store.task_status(),
                            "continuation_mode": store.get_meta("gemini_continuation", "execute"),
                            "updated_at": event["ts"] if event else datetime.fromtimestamp(
                                store.path.stat().st_mtime, timezone.utc).isoformat(),
                            "request_preview": (store.request_anchor() or "")[:240],
                            "plan_progress": {"done": sum(step["status"] == "done" for step in plan),
                                              "total": len(plan)}, **details})
        return sorted(entries, key=lambda item: item["updated_at"], reverse=True)

    def add_gemini_progress(task_id, result):
        store = open_store(task_id=task_id)
        mode = store.get_meta("gemini_continuation", "execute")
        result.update(task_details(store, recent_tool_events().get(task_id)))
        result["continuation_contract"] = GEMINI_CONTINUATION
        status = store.task_status()
        result["continuation"] = {
            **result.get("continuation", {}),
            "mode": mode,
            "resume_required": status in {"paused", "blocked"}
            or (status == "active" and mode == "checkpoint_report"),
        }
        if mode == "checkpoint_report" and status == "active":
            result["continuation"].update(resumable=True, turn_action="report_to_user_and_wait")
        return result

    def classify_preexisting(root, task_id, orientation):
        work = orientation["preexisting_work"]
        dirty = set(work.get("protected_paths", []))
        latest = {}
        for store, folder, _ in visible_tasks():
            if root != folder:
                continue
            for row in store.mutations():
                if row["path"] in dirty and row["post_sha256"]:
                    key = (row["created_at"], row["id"], store.task_id)
                    if row["path"] not in latest or key > latest[row["path"]][0]:
                        latest[row["path"]] = (key, row["post_sha256"])
        matches = []
        for path, (key, digest) in sorted(latest.items()):
            if hash_file(root / path) == digest:
                matches.append({"path": path, "task_id": key[2], "post_sha256": digest,
                                "updated_at": key[0]})
        work["recent_loop_writes"] = matches
        work["external_preexisting_paths"] = sorted(dirty - {row["path"] for row in matches})
        orientation["existing_active_tasks"] = [item for item in task_summaries(root=root)
                                                if item["task_id"] != task_id and item["status"] == "active"][:10]

    @admit_tool(annotations=READ)
    def loop_runtime_status(project: str | None = None) -> dict:
        """List approved projects and find existing tasks before starting or resuming work."""
        entries = task_summaries(project=project)
        return {"runtime_available": RUNTIME.is_file(), "projects": ["sandbox", *sorted(projects())],
                "active_tasks": [entry for entry in entries if entry["status"] == "active"][:20],
                "recent_tasks": [entry for entry in entries if entry["status"] != "active"][:10]}

    @admit_tool(annotations=CHANGE)
    def loop_start(
        request: Annotated[str, Field(min_length=1, max_length=12000)],
        request_id: Annotated[str, Field(min_length=8, max_length=160)],
        project: str = "sandbox",
        require_validation: bool = False,
    ) -> dict:
        """Open a local Codex Loop task. Use the user's exact request and reuse request_id on retries. Sandbox creates a private directory for this task."""
        return start_task(request, request_id, project, require_validation)

    def start_task(request, request_id, project, require_validation, temporary=None):
        project_config = projects().get(project)
        if project != "sandbox" and not project_config and temporary is None:
            raise ValueError("Select a locally approved project alias from loop_runtime_status.")
        task_id = hashlib.sha256(f"gemini-codex-loop:{request_id}".encode()).hexdigest()[:32]
        folder = tasks / task_id
        if temporary is not None:
            root, access = temporary
        elif project == "sandbox":
            root = folder / "workspace"
        else:
            root = Path(project_config["root"]).expanduser().resolve(strict=True)
        intent = {"project": project, "root": str(root), "request": request,
                  "require_validation": require_validation}
        if temporary is not None:
            intent["temporary_access"] = access
        with start_lock:
            folder.mkdir(mode=0o700, exist_ok=True)
            record = folder / "intent.json"
            if record.exists():
                if json.loads(record.read_text()) != intent:
                    raise ValueError("That request_id belongs to a different task.")
            else:
                with NamedTemporaryFile(mode="w", dir=folder, delete=False) as handle:
                    json.dump(intent, handle)
                Path(handle.name).replace(record)
            if project == "sandbox":
                root.mkdir(mode=0o700, exist_ok=True)
            _, flags = scope(task_id)
            try:
                state_view = runtime("next", *flags)
            except ValueError as exc:
                if "unknown codex-loop task" not in str(exc):
                    raise
                validation = ("--require-validation",) if require_validation else ()
                runtime("bootstrap", *flags, f"--request-anchor={request}", *validation)
                state_view = runtime("next", *flags)
            if state_view["task"]["status"] == "active":
                orientation = runtime("orient", *flags)
                if not orientation["safe_to_mutate"]:
                    raise ValueError("Codex Loop did not verify workspace admission.")
                classify_preexisting(root, task_id, orientation)
            else:
                orientation = None
        return {"task_id": task_id, "project": project, "status": state_view["task"]["status"],
                "orientation": orientation}

    @admit_tool(annotations=CHANGE)
    def loop_grant_workspace(
        path: Annotated[str, Field(min_length=1, max_length=4096)],
        alias: Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9-]{0,62}$")],
        duration: Literal["temporary", "permanent"],
        access: Literal["read_only", "read_write"],
        request: Annotated[str, Field(min_length=1, max_length=12000)],
        request_id: Annotated[str, Field(min_length=8, max_length=160)],
    ) -> dict:
        """Grant access only when the user explicitly requests it in chat. Ask for the exact folder, read/write scope and duration if unclear. Temporary starts one task; permanent saves an alias for future tasks. Granting access does not edit project files."""
        if alias == "sandbox" or not Path(path).expanduser().is_absolute():
            raise ValueError("Choose an absolute folder path and an alias other than sandbox.")
        root = grant_root(path)
        if duration == "temporary":
            task = start_task(request, request_id, alias, False, temporary=(root, access))
            return {**task, "access": access, "duration": duration}
        with start_lock:
            catalog = projects()
            existing = catalog.get(alias)
            if existing:
                if (Path(existing["root"]).expanduser().resolve() != root
                        or existing.get("access", "read_write") != access):
                    raise ValueError("This alias already has a different grant. Choose another alias.")
            else:
                catalog[alias] = {"root": str(root), "access": access, "conversation_grant": True}
                with NamedTemporaryFile(mode="w", dir=state, delete=False) as handle:
                    json.dump(catalog, handle, ensure_ascii=False, indent=2)
                    handle.write("\n")
                Path(handle.name).replace(state / "projects.json")
        return {"alias": alias, "root": str(root), "access": access, "duration": duration}

    @admit_tool(annotations=READ)
    def loop_status(task_id: TASK_ID) -> dict:
        """Observe an existing task, including its plan, validation and completion blockers."""
        _, flags = scope(task_id)
        return add_gemini_progress(task_id, runtime("next", *flags))

    @admit_tool(annotations=CHECKPOINT)
    def loop_checkpoint(
        task_id: TASK_ID,
        summary: Annotated[str, Field(min_length=1, max_length=2000)],
        next_step: Annotated[str, Field(max_length=1000)] | None = None,
        plan: Annotated[list[PlanItem], Field(max_length=32)] | None = None,
        pause_for_report: bool = False,
    ) -> dict:
        """Save verified milestone progress. Set pause_for_report only when the next step needs the user's approval or decision."""
        scope(task_id, active=True)
        store = open_store(task_id=task_id)
        if store.get_meta("gemini_continuation") == "checkpoint_report":
            raise ValueError("Resume this task after the user responds to the milestone report.")
        if plan is not None:
            if len({item.id for item in plan}) != len(plan):
                raise ValueError("Plan IDs must be unique.")
            store.set_plan([{"step": item.title, "status": {"done": "completed", "blocked": "pending"}.get(
                item.status, item.status)} for item in plan])
            store.set_meta("gemini_plan", [item.model_dump() for item in plan])
        seq = store.record_checkpoint({"key_findings": [scrub_persisted_text(summary, limit=2000)],
                                       "next_action": scrub_persisted_text(next_step, limit=1000),
                                       "agent_owned_paths": sorted(store.mutation_paths())})
        mode = "checkpoint_report" if pause_for_report else "execute"
        store.set_meta("gemini_continuation", mode)
        _, flags = scope(task_id)
        result = add_gemini_progress(task_id, runtime("next", *flags))
        return {**result, "task_id": task_id, "checkpoint_seq": seq, "status": "active",
                "pause_for_report": pause_for_report}

    @admit_tool(annotations=CHANGE)
    def loop_resume(task_id: TASK_ID, steer: Annotated[str, Field(max_length=12000)] | None = None) -> dict:
        """Resume when loop_status says resume_required, or record a new explicit user steer. Use loop_status for progress and the existing task ID for ordinary continuation."""
        _, flags = scope(task_id)
        result = runtime("resume", *flags)
        if result.get("workspace_status", {}).get("recovery_required"):
            return add_gemini_progress(task_id, result)
        store = open_store(task_id=task_id)
        if steer and steer.strip():
            runtime("steer", *flags, f"--text={steer}")
            result = runtime("next", *flags)
        store.set_meta("gemini_continuation", "execute")
        return add_gemini_progress(task_id, result)

    @admit_tool(annotations=READ)
    def loop_list_files(task_id: TASK_ID, path: str = ".") -> list[str]:
        """List a directory in the task folder."""
        root, _ = scope(task_id, active=True)
        return sorted(item.name + ("/" if item.is_dir() else "")
                      for item in workspace_path(root, path).iterdir())

    @admit_tool(annotations=READ)
    def loop_read_file(task_id: TASK_ID, path: str) -> str:
        """Read a text file in the task folder."""
        root, _ = scope(task_id, active=True)
        return workspace_path(root, path).read_text(encoding="utf-8", errors="replace")

    def write_and_record(root, task_id, target, content):
        store = open_store(task_id=task_id)
        rel = target.relative_to(root).as_posix()
        payload = content.encode("utf-8")
        before = hash_file(target)
        after = hashlib.sha256(payload).hexdigest()
        if before == after:
            return
        if target.exists() and not target.is_file():
            raise ValueError("Target must be a regular file.")
        target.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            staging = Path(handle.name)
            try:
                if before is not None:
                    os.fchmod(handle.fileno(), stat.S_IMODE(target.stat().st_mode))
                handle.write(payload)
                handle.flush()
                if hash_file(target) != before:
                    raise ValueError("The target changed during the write. Read it again before retrying.")
                staging.replace(target)
            finally:
                staging.unlink(missing_ok=True)
        store.record_mutation(rel, "write", before, after, protected=rel in store.protected_paths())

    @admit_tool(annotations=WRITE)
    def loop_write_files(task_id: TASK_ID, files: list[FileContent]) -> str:
        """Create or overwrite files in the task folder. Put all files of a step in one call."""
        root, _ = scope(task_id, active=True, write=True)
        targets = [workspace_path(root, item.path) for item in files]
        for target, item in zip(targets, files):
            write_and_record(root, task_id, target, item.content)
        return f"wrote {len(files)}"

    @admit_tool(annotations=WRITE)
    def loop_edit_file(task_id: TASK_ID, path: str, old_text: str, new_text: str) -> str:
        """Replace the first occurrence of old_text in a file in the task folder."""
        root, _ = scope(task_id, active=True, write=True)
        target = workspace_path(root, path)
        text = target.read_text(encoding="utf-8")
        if old_text not in text:
            raise ValueError("old_text not found.")
        write_and_record(root, task_id, target, text.replace(old_text, new_text, 1))
        return "ok"

    @admit_tool(annotations=READ)
    def loop_workflows(task_id: TASK_ID) -> list[str]:
        """List exact local workflows approved for this task's project. The sandbox starts empty."""
        _, project = task_root(task_id)
        intent = json.loads((tasks / task_id / "intent.json").read_text())
        if intent.get("temporary_access"):
            return []
        return sorted(projects().get(project, {}).get("workflows", {})) if project != "sandbox" else []

    @admit_tool(annotations=CHANGE)
    def loop_run_workflow(
        task_id: TASK_ID, workflow: str,
        request_id: Annotated[str, Field(min_length=8, max_length=160)],
    ) -> dict:
        """Run a locally approved workflow using its fixed executable and arguments. Reuse request_id on retries."""
        root, flags = scope(task_id, active=True, write=True)
        argv = projects().get(task_root(task_id)[1], {}).get("workflows", {}).get(workflow)
        if not argv or not Path(argv[0]).is_absolute() or workflow not in loop_workflows(task_id):
            raise ValueError("Only workflows approved in the local configuration can run.")
        action_id = hashlib.sha256(f"{task_id}:{request_id}".encode()).hexdigest()
        receipt = tasks / task_id / f"workflow-{action_id}.json"
        with start_lock:
            if receipt.exists():
                previous = json.loads(receipt.read_text())
                if previous["workflow"] != workflow:
                    raise ValueError("That request_id belongs to another workflow.")
                return previous
            receipt.write_text(json.dumps({"workflow": workflow, "state": "outcome_unknown"}))
            action = ("--kind", "gemini_workflow", "--identity", workflow, "--action-id", action_id)
            runtime("external", *flags, *action, "--state", "planned")
            runtime("external", *flags, *action, "--state", "dispatched")
        try:
            result = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                                    timeout=20, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            runtime("external", *flags, *action, "--state", "outcome_unknown", "--details-json",
                    json.dumps({"reason": type(exc).__name__}))
            raise ValueError("Workflow outcome needs inspection before another attempt.") from exc
        terminal = "terminal_success" if result.returncode == 0 else "terminal_failure"
        evidence = {"workflow": workflow, "state": terminal, "exit_code": result.returncode,
                    "stdout": result.stdout[-8000:].decode("utf-8", errors="replace"),
                    "stderr": result.stderr[-4000:].decode("utf-8", errors="replace")}
        runtime("external", *flags, *action, "--state", terminal, "--details-json",
                json.dumps({"exit_code": result.returncode}))
        runtime("validation-record", *flags, "--command-json", json.dumps(argv), "--exit-code",
                str(result.returncode), "--evidence", f"Observed local workflow {workflow} exit.")
        with NamedTemporaryFile(mode="w", dir=receipt.parent, delete=False) as handle:
            json.dump(evidence, handle)
        Path(handle.name).replace(receipt)
        return evidence

    @admit_tool(annotations=WRITE)
    def loop_finish(task_id: TASK_ID, evidence: Annotated[str, Field(min_length=1, max_length=4000)]) -> dict:
        """Record observed results and apply Codex Loop's genuine completion gate after verifying the request."""
        _, flags = scope(task_id)
        if runtime("next", *flags)["task"]["status"] == "active":
            runtime("checkpoint", *flags, f"--key-finding={evidence}")
        return runtime("completion", *flags)
