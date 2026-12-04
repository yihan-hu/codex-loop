"""Gemini MCP tools backed by the installed Codex Loop runtime."""

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Annotated

from mcp.types import ToolAnnotations
from pydantic import Field

RUNTIME = Path(__file__).resolve().parents[2] / "scripts/codex_loop.py"
TASK_ID = Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]
HASH = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
CHANGE = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=False)
TEXT_LIMIT = 65536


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


def workspace_path(root, relative):
    path = Path(relative)
    if path.is_absolute() or any(part.startswith(".") for part in path.parts):
        raise ValueError("Use a visible relative path inside the authorized workspace.")
    candidate = root
    for part in path.parts:
        candidate = candidate / part
        if candidate.is_symlink():
            raise ValueError("Symbolic links are outside the Gemini project grant.")
    return candidate


def register_codex_loop(server, state):
    state = state.resolve()
    tasks = state / "tasks"
    tasks.mkdir(parents=True, mode=0o700, exist_ok=True)
    start_lock = Lock()

    def projects():
        path = state / "projects.json"
        return json.loads(path.read_text()) if path.exists() else {}

    def task_root(task_id):
        record = tasks / task_id / "intent.json"
        if not record.is_file():
            raise ValueError("This task was not admitted by the Gemini Codex Loop connector.")
        intent = json.loads(record.read_text())
        if intent["project"] == "sandbox":
            root = record.parent / "workspace"
        else:
            project = projects().get(intent["project"])
            if not project:
                raise ValueError("The locally approved project grant was removed.")
            root = Path(project["root"]).expanduser().resolve(strict=True)
        if str(root) != intent["root"] or root.resolve(strict=True) != root or not root.is_dir():
            raise ValueError("The locally approved workspace has changed or its grant was removed.")
        return root, intent["project"]

    def scope(task_id, active=False):
        root, _ = task_root(task_id)
        flags = ("--task-id", task_id, "--cwd", str(root))
        if active and runtime("next", *flags)["task"]["status"] != "active":
            raise ValueError("Resume the original active Codex Loop task before working on files.")
        return root, flags

    @server.tool(annotations=READ)
    def loop_runtime_status() -> dict:
        """Check the local Codex Loop installation and list locally approved project aliases."""
        return {"runtime_available": RUNTIME.is_file(), "projects": ["sandbox", *sorted(projects())]}

    @server.tool(annotations=CHANGE)
    def loop_start(
        request: Annotated[str, Field(min_length=1, max_length=12000)],
        request_id: Annotated[str, Field(min_length=8, max_length=160)],
        project: str = "sandbox",
        require_validation: bool = False,
    ) -> dict:
        """Open a local Codex Loop task. Use the user's exact request and reuse request_id on retries. Sandbox creates a private directory for this task."""
        project_config = projects().get(project)
        if project != "sandbox" and not project_config:
            raise ValueError("Select a locally approved project alias from loop_runtime_status.")
        task_id = hashlib.sha256(f"gemini-codex-loop:{request_id}".encode()).hexdigest()[:32]
        folder = tasks / task_id
        root = (folder / "workspace" if project == "sandbox"
                else Path(project_config["root"]).expanduser().resolve(strict=True))
        intent = {"project": project, "root": str(root), "request": request,
                  "require_validation": require_validation}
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
            else:
                orientation = None
        return {"task_id": task_id, "project": project, "status": state_view["task"]["status"],
                "orientation": orientation}

    @server.tool(annotations=READ)
    def loop_status(task_id: TASK_ID) -> dict:
        """Observe an existing task, including its plan, validation and completion blockers."""
        _, flags = scope(task_id)
        return runtime("next", *flags)

    @server.tool(annotations=CHANGE)
    def loop_resume(task_id: TASK_ID) -> dict:
        """Resume the existing Codex Loop task after an interruption. Keep the same task_id."""
        _, flags = scope(task_id)
        return runtime("resume", *flags)

    @server.tool(annotations=READ)
    def loop_list_files(task_id: TASK_ID, path: str = ".") -> list[str]:
        """List visible files and directories inside the task workspace."""
        root, _ = scope(task_id, active=True)
        directory = workspace_path(root, path)
        return sorted(item.name + ("/" if item.is_dir() else "")
                      for item in directory.iterdir()
                      if not item.name.startswith(".") and not item.is_symlink())[:250]

    @server.tool(annotations=READ)
    def loop_read_file(task_id: TASK_ID, path: str) -> dict:
        """Read a UTF-8 project file and get its current SHA-256 for a guarded edit."""
        root, _ = scope(task_id, active=True)
        target = workspace_path(root, path)
        if not target.is_file() or target.stat().st_size > TEXT_LIMIT:
            raise ValueError("Choose a regular text file smaller than 64 KiB.")
        with target.open("rb") as handle:
            content = handle.read(TEXT_LIMIT + 1)
        if len(content) > TEXT_LIMIT:
            raise ValueError("Choose a text file smaller than 64 KiB.")
        return {"path": path, "content": content.decode("utf-8"),
                "sha256": hashlib.sha256(content).hexdigest()}

    @server.tool(annotations=CHANGE)
    def loop_write_file(task_id: TASK_ID, path: str, content: str, expected_sha256: HASH | None = None) -> dict:
        """Create a UTF-8 project file, or replace it with its last observed SHA-256 as a precondition."""
        root, flags = scope(task_id, active=True)
        target = workspace_path(root, path)
        body = content.encode("utf-8")
        if len(body) > TEXT_LIMIT:
            raise ValueError("UTF-8 payload exceeds 64 KiB.")
        preimage = ("--expected-sha256", expected_sha256) if expected_sha256 else ()
        return runtime("write", *flags, "--path", str(target), *preimage, content=body)

    @server.tool(annotations=CHANGE)
    def loop_verify_file(task_id: TASK_ID, path: str, expected_text: str) -> dict:
        """Compare a local file with expected UTF-8 text and record the real outcome in Codex Loop."""
        root, flags = scope(task_id, active=True)
        target = workspace_path(root, path)
        if not target.is_file():
            raise ValueError("Select an existing regular file to verify.")
        actual = runtime("hash", *flags, "--path", str(target))["sha256"]
        expected = hashlib.sha256(expected_text.encode("utf-8")).hexdigest()
        evidence = {"path": path, "actual_sha256": actual, "expected_sha256": expected,
                    "matches": actual == expected}
        recorded = runtime("validation-record", *flags, "--command-json",
                           json.dumps(["gemini.loop_verify_file", path]), "--exit-code",
                           "0" if evidence["matches"] else "1", "--evidence", json.dumps(evidence))
        return {**evidence, "validation": recorded}

    @server.tool(annotations=READ)
    def loop_workflows(task_id: TASK_ID) -> list[str]:
        """List exact local workflows approved for this task's project. The sandbox starts empty."""
        _, project = task_root(task_id)
        return sorted(projects().get(project, {}).get("workflows", {})) if project != "sandbox" else []

    @server.tool(annotations=CHANGE)
    def loop_run_workflow(
        task_id: TASK_ID, workflow: str,
        request_id: Annotated[str, Field(min_length=8, max_length=160)],
    ) -> dict:
        """Run a locally approved workflow using its fixed executable and arguments. Reuse request_id on retries."""
        root, flags = scope(task_id, active=True)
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

    @server.tool(annotations=CHANGE)
    def loop_finish(task_id: TASK_ID, evidence: Annotated[str, Field(min_length=1, max_length=4000)]) -> dict:
        """Record observed results and apply Codex Loop's genuine completion gate after verifying the request."""
        _, flags = scope(task_id)
        if runtime("next", *flags)["task"]["status"] == "active":
            runtime("checkpoint", *flags, f"--key-finding={evidence}")
        return runtime("completion", *flags)
