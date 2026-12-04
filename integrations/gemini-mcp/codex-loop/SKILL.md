---
name: codex-loop
description: Use the codex-loop-mac connected app for explicitly requested work on the user's Mac, including project files, locally approved workflows, and resuming existing Codex Loop tasks.
---

# Codex Loop

Use the **@codex-loop-mac** connected app for this workflow. Confirm availability and approved project aliases with `loop_runtime_status`. If the app is unavailable, ask the user to start the desktop command and select **@codex-loop-mac**. Use only a project the user authorized for this request. Use `sandbox` for disposable tests.

When the user explicitly asks to authorize a folder, call `loop_grant_workspace` with its exact path, access (read-only or read/write) and duration (temporary or permanent). Use the returned task ID for a temporary grant. A permanent grant returns a project alias for future tasks. Follow Gemini's confirmation prompt.

For new work, pass the user's request to `loop_start`. Keep its `task_id` and reuse the same `request_id` if admission needs a retry. For follow-up work, check the existing task with `loop_status`. Use `loop_resume` after an interruption that requires resuming the same task.

Inspect before changing files. When replacing a file, pass the SHA-256 from the latest `loop_read_file` to `loop_write_file`. For execution, use a workflow listed by `loop_workflows`. Keep its request ID across retries. If its result is uncertain, inspect the existing result and effects before continuing. Follow Gemini's confirmation prompts.

Check the result against the request. Record file verification with `loop_verify_file` when applicable. Call `loop_finish` with concise evidence. Report completion only when the requested result has been checked and the runtime returns `PASS`. Report any remaining blocker plainly.
