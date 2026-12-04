---
name: codex-loop
description: Use the codex-loop-mac connected app for explicitly requested work on the user's Mac, including project files, locally approved workflows, and resuming existing Codex Loop tasks.
---

# Codex Loop

Use the **@codex-loop-mac** connected app for this workflow. Confirm availability and approved project aliases with `loop_runtime_status`. If the app is unavailable, ask the user to start the desktop command and select **@codex-loop-mac**. Use only a project the user authorized for this request. Use `sandbox` for disposable tests.

When the user explicitly asks to authorize a folder, call `loop_grant_workspace` with its exact path, access (read-only or read/write) and duration (temporary or permanent). Use the returned task ID for a temporary grant. A permanent grant returns a project alias for future tasks. Follow Gemini's confirmation prompt.

Before starting or resuming, call `loop_runtime_status` with the project when known. If an existing task matches the request, use its `task_id` and call `loop_status`. For progress requests, report from this read-only status. When the user asks to continue an active task in `execute` mode, use the same task ID directly and check prior tool results before repeating any interrupted action. Call `loop_resume` only when `continuation.resume_required` is true (paused, blocked, or awaiting the user after a milestone), or when a new explicit user instruction needs to be recorded as `steer`. Bootstrap unrelated work with `loop_start`, using the exact request and the same `request_id` on admission retries.

For work spanning multiple modules or write batches, finish one verifiable milestone per turn. Save routine milestones with `loop_checkpoint(pause_for_report=false)`. End the turn with the task ID, files written, checks actually run and the next step. Set `pause_for_report=true` only when the next step requires a user decision or approval. After an interruption, inspect recorded writes and the last tool event before retrying. Mark unobserved results as uncertain.

Write directly inside the granted folder: put all files of a step in one `loop_write_files` call; use `loop_edit_file` for small changes. Never ask the user to paste files or scripts into Terminal instead. For execution, use a workflow listed by `loop_workflows`. Keep its request ID across retries. If its result is uncertain, inspect the existing result and effects before continuing.

Check the result against the request. Call `loop_finish` with concise evidence. Report completion only when the requested result has been checked and the runtime returns `PASS`. Report any remaining blocker plainly.
