# Codex Loop

Codex Loop is a ChatGPT Skill that gives every selected objective one lightweight Codex-style lifecycle while keeping ChatGPT as the host for reasoning, tools, approvals, connectors, and conversation state.

Selection always requires lifecycle admission. For a new objective, lifecycle bootstrap is the first task action; if the host cannot enter the runtime, Codex Loop fails closed instead of silently running the objective outside the lifecycle. Simple work stays lightweight because plans, workspace binding, checkpoints, persistence, extra review, managed processes, and external-action bookkeeping are activated only when needed—not because the lifecycle itself is optional.

## Same-host Local Worktree Collaboration

For Local worktree coordination, `codex_loop.py collab` provides an adaptive host-local SQLite DAG: workers atomically publish new task groups and revise unclaimed tasks, filter producer-independent reviews and excluded workers, and recover stale claims after 600 seconds of unreported tool activity while preserving old worktrees and automatically transferring task-owned commits, staged and unstaged changes, and nonignored untracked files into each successor's separate worktree. Checkpoints are optional. The registry supports identical launch prompts, queued messages, atomic lease generations, and last-finisher integration election. An idle planned worker may use `collab claim --wait --poll-interval 30 --max-wait-seconds 60` to heartbeat separately while waiting for Ready tasks, returning a bounded `waiting` result for the same Chat to retry or `done` to exit. Each new Local DAG Slot also enters the existing per-lifecycle Logical Isolation (entry failures leave ownership recoverable by the same worker, not orphaned or released): the first claim returns its projected context, repeated claims reuse its isolation, and an auto-claimed next Slot starts a fresh isolation after the previous Slot completes. Pure research/review and writable tasks share this mechanism; strict semantic stages use the existing `semantic-work-finish` authority. This is behavioral isolation, not a new Chat context. The 600-second claimed-task lease stays unchanged. `collab activity` supports scoped connector preflight: inspect inbox/control on each tool call, renew an active lease at most once per minute, and block operations after a `stop_task` notice. Verified late finishes can replace unfinished successors, while finished results remain immutable. The elected Chat performs Git cherry-pick/conflict resolution/testing in the sole authorized target-branch checkout. For a planned Run with `--serial-tail-file`, successful `integration-complete` atomically assigns the frozen consecutive serial work to that same task_id and returns `continue_now=true`; after executing its plan-defined gates in the same Chat, call `collab serial-complete` to record the clean final commit and release the lifecycle blocker. There is no new Slot, coordinator handoff, or background scheduler for this tail. A separate daemon or Drive staging is not needed; an inactive Chat is not awakened by local messages. Read [the Local collaboration contract](references/local-worktree-collaboration.md) for commands, permission boundaries, detached-vs-private-branch selection, and recovery. This is available only on the selected Local computer, never across independently isolated Web workspaces or via OneDrive-synced SQLite.

## Runtime control plane v2

Codex Loop separates repeatable control-plane mechanics from host/model reasoning. The current runtime adds coordinated surfaces for **Execution Outcome Separation** (`workload != process != cleanup`), a unified **Private Host Profile** with Cloud-Browser-first interaction preference, deterministic **Durable Resume**, and split Skill distribution profiles: repository-neutral consumer packages plus explicit maintainer provenance packages. These are thin ChatGPT-host adaptations; existing upstream host gaps remain explicitly labeled rather than being promoted to false parity.

Key references: `references/execution-supervision.md`, `references/host-profile.md`, `references/persistence-resume.md`, and `references/deployment-provenance.md`.

## Consumer quick start

For normal use in ChatGPT, install Codex Loop and start using it. **You do not need GitHub, Google Drive, RDC, a local checkout, or access to the maintainer repository.** The maintainer repository is not a consumer repository binding.

Add integrations only when the task needs them:

- GitHub: repository reads/source acquisition/Actions/publication.
- Google Drive: verified binary staging for Web -> GitHub publication and Web -> local/Mac synchronization. All temporary Drive material lives under the fixed `ChatGPT-Temporary` root; only retained archives belong under top-level Skill-named folders.
- Custom local file/shell MCP: for local files and native Git; RDC is the fallback. Browser/GUI interaction needs its own supported capability.
- WSL MCP: an optional Linux terminal connection from ChatGPT web/phone to a Windows computer's WSL through OpenAI Secure MCP Tunnel. See [setup](integrations/wsl-mcp/README.md). It provides command execution and process observation independently of RDC, with locally registered projects and conversation-scoped project grants with three-day idle expiry for additional directories.

See `references/consumer-onboarding.md` for the staged setup checklist and exact permission boundaries. Codex Loop should disclose only the dependencies required by the current task and can preflight those capabilities before substantive work.

**Want ChatGPT to work on your own computer?** Follow the [local MCP setup tutorial / 本地 MCP 配置教程](references/local-mcp-tutorial.md). It walks through the macOS setup we verified: Desktop Commander → Secure MCP Tunnel → a ChatGPT custom app → Codex Loop. It covers restricted API keys, stopping at payment requirements, real file/terminal verification, private connection priorities, saved Web/computer defaults, a local HTTP backend with a double-click launcher, automatic idle-session cleanup, plain-text tools without optional widgets, and troubleshooting empty MCP environment variables. Existing local MCP users can skip to step 5; ordinary Web use needs none of this setup.

## What it can do

**Using Gemini on a Mac?** Follow the [Gemini → Mac / Codex Loop tutorial / Gemini 接入教程](integrations/gemini-mcp/README.md) to use the local runtime through a standalone Gemini Skill and an OAuth-protected MCP connector over Tailscale Funnel. Gemini handles the conversation. The Mac runs the task lifecycle, works in approved directories, and records verification. Once paired, select the `codex-loop` Skill to use the connector.

**Using Perplexity ordinary Q&A on a Mac?** The optional [Perplexity → Mac / Codex Loop tutorial](references/perplexity-mcp-tutorial.md) covers the verified authenticated HTTPS setup, a local multi-round conversation driver, scoped automatic confirmations, and saved project settings so daily tasks can be as short as `/write …` in the provided launcher. All model reasoning stays in Perplexity. This is a separate adapter, not a claim that Perplexity Search loads ChatGPT Skills or provides the full Epi Prose production runtime. Source and launchers are in [integrations/perplexity-mcp](integrations/perplexity-mcp/).

Use Codex Loop for objectives such as:

- staged research or analysis that moves from evidence gathering to synthesis, drafting, and audit;
- scientific or long-form writing workflows where source fidelity, revisions, and completion criteria must survive several stages;
- document, slide, spreadsheet, and other artifact workflows that include build, render/inspect, QA, and export;
- cross-tool operational work where later actions depend on earlier observed state;
- implementing features and refactors;
- fixing bugs, tests, and CI failures;
- investigating or reviewing a codebase;
- running repository-native validation;
- remembering stable local workspace aliases without turning remembered paths into standing access permission;
- keeping repository `workspace_mode` independent from browser/computer `interaction_target`;
- controlling a user's local Chrome through a supported Browser/Chrome bridge attached to the current conversation, with separate host-health and session-capability recovery;
- prewarming the exact GitHub, Drive upload/delete, and selected local write permissions needed by the task with safe live operations at task start;
- publishing Web-mode workspace source through verified Drive staging + GitHub Actions, or Local-mode source through native Git;
- packaging ChatGPT Skills;
- packaging an updated Codex Loop workspace into an official validated `skill.zip`, then exposing the same bytes as `codex-loop.zip` through a fresh current-conversation artifact;
- synchronizing a verified local GitHub commit back into the current ChatGPT workspace;
- degrading requested reviewer/researcher/tester delegation to a bounded logical isolation when native subagents are unavailable.

Codex Loop is not Codex CLI and does not contain a model runtime. ChatGPT remains the execution host.

## Install as a ChatGPT Skill

This repository is the Skill source. Codex Loop does not install or update itself.

After any Codex Loop source update, finish validation/review and produce a complete official validated `skill.zip`. If the user also requested publication, prove the source push first, then package the updated workspace. Copy the finished `skill.zip` byte-for-byte to `codex-loop.zip`, verify the SHA-256 is unchanged, and expose that exact `codex-loop.zip` as a **fresh current-conversation download artifact**. Do not use a presumed Library object or reuse an old attachment/reference.

The user installs or replaces the Skill manually through `Plugins -> Plugin Directory -> Skills -> Create -> Upload from your computer`. `SKILL_PACKAGED` proves the archive bytes; a downloadable artifact requires a current host-provided file reference, and neither one proves installation.

## Quick start

Codex Loop is designed for **implicit invocation**. In normal use, you should not need to type `@Codex Loop` or name the Skill. Once selected, lifecycle admission is mandatory: after the Skill entrypoint is loaded, a new objective bootstraps before any substantive task action and keeps the returned `task_id` authoritative across continuation. If the host cannot invoke the runtime entrypoint, Codex Loop fails closed rather than silently continuing as ordinary chat/tool execution. Planning, workspace binding, validation bookkeeping, delegation, checkpoints, cross-chat persistence, and managed-process machinery remain lazy and activate only when the objective needs them.

Short follow-ups such as `continue`, `继续`, `revise`, `verify`, `export`, `push`, `sync`, or `open this in Chrome` continue the existing lifecycle when the active objective is clear. A continuation first inspects the retained lifecycle state and current external reality; it does not create a replacement lifecycle or redo completed work. Automatic invocation does **not** bypass permissions: side-effect permissions are resolved when the task actually reaches that boundary.

For repository or Skill-development requests, a new conversation uses its explicit target or saved execution default, otherwise **Web mode**. Pure research, writing, analysis, artifact, or operations objectives do not need Web/Local repository routing unless a later step actually becomes development-location-sensitive.

**Built-in default:** keep ordinary repository development in the ChatGPT/chatbox workspace and connect that Web workspace to GitHub when publication is needed. Users can instead save a specific computer as their default; see the private settings below. This is usually faster and simpler than Local mode because it avoids the extra RDC hop, host-filesystem authorization, native-Git host state, and local-host-to-workspace synchronization steps.

Repository work now enters through `repository-enter`: **HOT -> WARM -> COLD**. If the existing real Git workspace is still valid, Codex Loop reuses it directly and ordinary edit/commit/push remains incremental. If the temporary workspace disappeared, Codex Loop restores a verified Workspace Cache (when unpublished state was explicitly preserved) or the `published-source-<run_id>` Git bundle emitted by the last successful Web publish. Only when neither HOT nor WARM Git state exists does it enter the cold Workspace Download/source-acquisition path. Remote HEAD movement means incremental fetch/fast-forward/rebase/merge, not “download the repository again.”

For Skill maintenance, normal source choices are user upload, Google Drive, or GitHub. An installed Skill is deployment state and is **not** an automatic source fallback. It may be copied read-only into a fresh workspace only when you explicitly tell Codex Loop to use that installed copy as source in the current conversation; current/latest claims still require exact remote equality, while an explicitly accepted older revision is labeled historical rather than silently upgraded.

Example prompts (explicit Skill naming is optional):

```text
Review these papers, synthesize the evidence, draft the grant section, and audit it against the sources.
Turn this outline into a slide deck, render it, inspect the output, and fix layout issues.
Analyze this spreadsheet, build the requested model and charts, then verify the final workbook.
Fix this bug and run the relevant tests.
Push the current workspace to GitHub and verify the remote commit.
Use my local Chrome to verify this signed-in flow.
```

You do not need Remote Desktop Commander for ordinary Web-mode repository work. However, Web mode may still use RDC for **interaction-only** tasks such as controlling your local Chrome or macOS UI; that does not move the repository source of truth onto the Mac.

If you ask to push, Codex Loop intercepts the publication intent before literal Git, resolves Web versus Local, then uses the selected mode's canonical path. Web mode uses the verified Google Drive -> GitHub Actions exact-identity path. Local mode uses native Git from the bound worktree; clean terminal push success is accepted directly, with targeted remote readback only when the outcome is ambiguous. Ordinary target repositories do not need to contain Codex Loop runtime files. If Codex Loop itself was edited, a successful requested source push is followed by packaging the updated workspace into the official validated `skill.zip` and byte-identical `codex-loop.zip`.

**Local mode is a first-class mode after explicit user selection or a saved Local default.** Use it when a task genuinely needs persistent files or tools on a connected local computer, or when you deliberately want that local checkout to be the repository source of truth. macOS is the verified reference host. Windows repository Local mode is also allowed on a best-effort/beta basis: unsupported Windows-specific primitives degrade to host-visible execution or fail only the affected operation. For ordinary development Local mode is usually slower than the Web workspace + GitHub path because each task can add RDC and permission checks, native-host coordination, and extra push/synchronization round trips.

To override the default with **Local mode**, explicitly select it:

```text
Use local development for this repository.
Use Codex Loop locally under /Users/alice/PiWork and fix this bug.
Use Codex Loop locally under C:\Users\Alice\PiWork and fix this bug.
```

Once Local mode is selected, later repository tasks in the same conversation keep using that local repository as the baseline unless you explicitly switch back to Web mode. **That does not carry forward permission to modify local source.** Each task that would edit/create/delete/overwrite local source files must explicitly authorize local mutation again, for example: `Fix this locally and push.` A generic `push`, read-only inspection, RDC availability, or earlier local edits do not authorize new source changes. A new conversation resolves the saved execution default, otherwise Web.

## Adaptive progress visibility

Codex Loop uses the host’s standard progress cadence for substantive multi-step work, with concise material findings and blockers. An explicit enhanced preference uses an approximate **15-second / 3-substantive-tool-call** cadence. Lightweight tasks remain low-noise. This is host-facing guidance: ChatGPT owns actual message timing and tool dispatch.

Progress preferences live in the connected user's Drive Host Profile. The controller temporarily imports them under CODEX_LOOP_PROFILE_HOME; progress-config edits this session copy and requires a verified update of the original Drive file before they become durable. Mac/WSL runtimes retain no separate preference copy. The supported modes are enhanced, standard and quiet. See references/progress-visibility.md.

The host config is private runtime state outside the repository and outside `skill.zip`. It may coexist with non-sensitive workspace locators/preferences, but it does not store current `workspace_mode`, `interaction_target`, or `deployment_target`; those live in the conversation routing file. Host config must never contain credentials, approval/session tokens, or other secrets.

Lifecycle task databases and the workspace-to-task pointer live on the lifecycle's execution surface at `~/.codex-loop/runtime` (or `CODEX_LOOP_HOME/runtime`). Web/default objectives use the ChatGPT host runtime. A resolved Local objective bootstraps and resumes through the selected connection on the local Codex Loop runtime, so the authoritative state is the Mac's `~/.codex-loop/runtime`, not the transient ChatGPT host filesystem. The local runtime code itself is cached separately under `~/.codex-loop/runtime-src`; project checkouts are never lifecycle authority. If the local runtime/state is temporarily unavailable, Codex Loop fails closed rather than creating a host-side replacement lifecycle. Conversation routing state remains separate and temporary.

## Optional cross-conversation persistence

Web conversations and ephemeral workspaces are not a durable storage contract. Codex Loop therefore separates two optional, default-off Drive recovery layers. `state_only` stores a small schema-whitelisted lifecycle/reconciliation manifest. **Workspace Cache** stores an immutable 7-day Git/worktree capsule so a later conversation can restore the actual development workspace.

`python3 scripts/codex_loop.py workspace-cache-create --cwd REPO --repository OWNER/REPO --output /PRIVATE/TEMP/workspace-cache.tar.gz` preserves the exact HEAD commit/tree plus staged, unstaged, and non-ignored untracked state. It excludes ignored build/runtime material, Git config/hooks, and credentials. Upload the returned binary privately to `ChatGPT-Temporary/codex-loop/workspace-cache` through the Drive connector.

On restore, verify the externally retained capsule SHA-256, run `workspace-cache-validate`, restore into a fresh directory with `workspace-cache-restore`, and require exact HEAD/tree + state fingerprint before binding the new workspace. After success, upload the small consumed receipt and delete the exact capsule. If deletion fails, the restore remains successful and cleanup becomes `CACHE_CLEANUP_PENDING`; every later cache create/list/restore operation opportunistically scans only the bounded cache folder and retries cleanup of consumed or >=7-day exact owned objects. Consumed cache IDs are excluded from automatic restore selection even when their capsule could not be deleted.

State-only manifests retain their separate TTL/reconciliation rules and always resume into a new freshness domain. They preserve `active | paused | blocked | complete | cancelled`, the concrete blocked reason when applicable, and the optional three-state plan, but historical validation never becomes current proof. Drive is recovery transport, not a second mutable truth source. See `references/persistence.md` and `references/persistence-resume.md`.

## Architecture fidelity governance

Codex Loop tracks not only source lineage but also behavioral/control-plane alignment with upstream Codex. `references/architecture-fidelity.yaml` records watched upstream surfaces and whether Codex Loop is aligned, partial, host-gapped, or intentionally divergent, together with the degradation and upgrade path. Upstream audits review **Source Delta + Control-plane Delta + Concept Delta**; unresolved `NEEDS_REVIEW` entries fail the audit. The governing rule is semantic parity before implementation parity.

## Local mode requirements

Local mode requires a connected file/shell MCP app. Codex Loop prefers registered custom MCPs in configured order, then uses Remote Desktop Commander (RDC) when no custom connection is usable. A manually selected connection is exact and never silently falls back. The end-to-end verified reference path is macOS + RDC + native Git. Windows + RDC + native Git is explicitly allowed as a best-effort/beta repository host even before full parity testing; Windows-only gaps must be surfaced per operation instead of rejecting Local mode globally.

Choose one absolute default workspace directory for each execution environment (keep Mac, Windows, and each WSL distribution separate). Codex Loop calls this `LOCAL_ROOT`. For example:

```text
/Users/alice/PiWork
C:\Users\Alice\PiWork
```

LOCAL_ROOT is a runtime placeholder, not a path baked into the Skill. Persist its per-environment default only in the connected user's Drive Host Profile. The selected connection must independently verify the concrete directory and current-task authorization; no local host.json is used.

A root locator alone does not select Local mode. Save `execution.default_target` as `web`, `local` (automatic computer selection), or a configured computer ID to initialize new conversation routes. Current-task Web/computer/connection wording overrides that preference; an existing lifecycle keeps its original computer.

You should not edit the Skill to replace another user's home directory. Different users can choose different roots.

Keep repositories, worktrees, scratch data, and release staging that Codex Loop operates on inside `LOCAL_ROOT`. Paths outside it require separate explicit authorization.

See `references/local-mode-setup.md` for the exact agent-side resolution and safety contract.

## Private execution settings

Start with the [local MCP setup tutorial](references/local-mcp-tutorial.md) to connect and verify your computer. Then register the connection and choose a default below. The tutorial distinguishes the observed no-top-up setup from any guarantee about other accounts or future pricing.

The connected user's Google Drive Host Profile is the single persistent store of connection priorities, default environment, and per-environment project/runtime/state locators. The controller imports it once per conversation into a private session profile, resolves execution, then passes the chosen connection and project snapshot to Mac/WSL. No local persistent Host Profile is consulted. Controller preference edits must update and verify the same Drive file; current-task path grants remain separate.

```bash
python3 scripts/codex_loop.py host-config set execution.connections '[
  {"name":"my-mac","computer":"mac","connector":"My Mac","kind":"mcp"},
  {"name":"backup-mac","computer":"mac","connector":"My other MCP","kind":"mcp"},
  {"name":"rdc-mac","computer":"mac","connector":"Remote Desktop Commander","kind":"rdc"}
]'
python3 scripts/codex_loop.py host-config set workspace.environments '{"mac":{"default_root":"/absolute/path/to/work"}}'
python3 scripts/codex_loop.py host-config set execution.default_target mac
python3 scripts/codex_loop.py execution-resolve --connection backup-mac \
  --available-connections-json '["backup-mac"]'
```

Custom MCPs precede RDC even if an RDC entry is earlier in the array; array order breaks ties within each kind. Named-computer defaults never choose another machine, and unavailable manual selections report an error. Missing defaults mean Web. Live capabilities must be observed separately; after an operation is dispatched, reconcile its outcome before changing transport. See `references/local-connections.md` for profile discovery from ChatGPT, exact CLI flags, and the single-machine RDC path without registration. File/shell MCPs do not automatically provide browser/GUI control.

## Setting up Local mode

1. Connect your custom local file/shell MCP app (or RDC) to ChatGPT and authorize your chosen `LOCAL_ROOT` directory. Register its locator in the private profile as described in `references/local-connections.md`.
2. Put or clone the repositories you want Codex Loop to edit under that root.
3. In a new ChatGPT conversation, explicitly select Local mode and provide the root if it has not already been established, for example: `Use local development under /Users/alice/PiWork.` or `Use local development under C:\Users\Alice\PiWork.`
4. Codex Loop binds each repository task to one canonical Git working tree under that root. It does not treat copied archives, installed Skills, or release staging folders as later development baselines.
5. If you want to push to GitHub, make sure native Git on the selected local host is authenticated. The verified path uses native Git; credentials remain host-owned, and remote readback is reserved for ambiguous push outcomes.

For GitHub CLI authentication, an interactive setup can use:

```bash
gh auth login --web --git-protocol https
```

Do not paste tokens or credentials into ChatGPT. Let Git, `gh`, the OS credential helper, or the host integration consume them normally.

If `LOCAL_ROOT` is missing or the selected connector has not authorized it, Local mode fails closed instead of guessing another directory. On Windows, prefer host-visible PowerShell/native Git for shell and Git actions. Managed interactive/background sessions remain host-visible, and guarded replacement of an existing file may use the selected connector's host-visible file/edit path when the bundled atomic compare-exchange primitive is unavailable; re-observe the resulting file hash/change set afterward rather than weakening the guarded-write guarantee.

### Remembering `LOCAL_ROOT` across conversations

Save each environment's default root in `workspace.environments` in the private Host Profile, then follow Drive synchronization for cross-chat recovery:

```json
{
  "schema_version": 4,
  "workspace": {
    "environments": {
      "laptop": {
        "default_root": "/absolute/path/to/work",
        "git_metadata_root": "/absolute/path/to/host-local-git-metadata"
      }
    }
  }
}
```

Current-task authorized directories and explicitly named saved projects override this default. For a registered shared project, `git_metadata_root` maps project alias `NAME` to `<git_metadata_root>/NAME`; Codex Loop consults it only after a normal Git probe fails, so repeated same-host access stays on the ordinary fast path. Profiles contain locators, never grants or observed capability claims. Keep all personal configuration outside repositories and Skill packages; an older profile requires an explicit private-profile update.

### Remembering local projects

Save a frequently used project in the current private Host Profile, then synchronize
that same Drive file through `references/host-profile-drive.md`:

```bash
CODEX_LOOP_HOME=SESSION_PRIVATE_HOME python3 scripts/codex_loop.py host-project set \
  --computer laptop --name epiagent --path "/absolute/path/to/EpiAgent"
```

This changes only `workspace.environments.laptop.projects.epiagent` and preserves
other settings, including the Web default. A later chat can resolve this alias
without asking for its path again. Saved locations do not grant access or move a
running lifecycle. The local workspace registry is only a temporary conversation
lookup derived from the current profile, never a long-term location source. See
`references/workspace-registry.md`.

## Workspace mode versus interaction target

Codex Loop treats **where the repository lives**, **which computer/browser is being controlled**, and **where a Skill should be deployed** as separate axes. These values live in a private conversation-scoped routing JSON file created by `route-init`, rather than being reconstructed from long conversation context:

```text
workspace_mode:      web | local
interaction_target:  none | cloud_browser | local_chrome | local_mac_gui
deployment_target:   unresolved | artifact_only | chatgpt_web_skill | local_codex_skill
```

A new routing session resolves explicit choice, then `execution.default_target`, then Web for workspace mode, with its selected `local_connection`; `interaction_target=none`, and unresolved deployment target. In ChatGPT Web, initialize with `python3 scripts/codex_loop.py route-init --host-surface chatgpt_web`. Before a repository, browser/computer, installation, or publication host action, use `route-check`; local/cross-surface changes go through `route-transition` only after host-observed current-user selection, recorded with `--current-user-selection-observed` plus audit evidence. Evidence text alone cannot switch the file-backed route. Current-task permissions are not persisted by the routing file.

For example, `workspace_mode=web` plus `interaction_target=local_chrome` means the repository remains in the current ChatGPT workspace while ChatGPT uses your Mac only to interact with your signed-in local Chrome. Using RDC for that interaction does not make the Mac checkout authoritative.

Likewise, `workspace_mode=web` does not by itself determine installation destination. A bare Skill `install` on `host_surface=chatgpt_web` deterministically targets `chatgpt_web_skill`; selecting `local_codex_skill` from that host requires an explicit deployment transition, and the actual local install still requires current-task authorization. This prevents Mac/RDC history from becoming an accidental deployment instruction.

For `local_chrome`, Codex Loop keeps ChatGPT as the reasoning authority and does not launch a local Codex agent. Browser Control requires an official/supported host-exposed Chrome/Computer Use executor or native bridge that is actually attached to the current conversation. RDC/AppleScript, Chrome `execute javascript`, generic screenshot/mouse/keyboard automation, and private Browser/Codex sockets are not Browser Control fallbacks and must not be reported as Browser capability success.

**Computer use is opt-in per task.** Codex Loop must not interact with local Chrome or the macOS GUI until you explicitly authorize computer use for that task, for example: `Use my local Chrome to verify this signed-in flow.` A connected RDC/Chrome session, prior computer-use success, or the agent deciding that browser interaction would be useful is not authorization. Once authorized, low-risk actions within that task scope can continue without asking before every individual click/tab action; host-required sensitive confirmations still apply.

Codex Loop distinguishes `browser_host_health` (Chrome, extension, native host) from `browser_session_health` (whether this conversation has a callable Browser executor). A healthy host with no attached executor is `SESSION_BROWSER_CAPABILITY_MISSING`, not a broken Chrome installation. See `references/browser-control-recovery.md`.

### Native macOS Computer Use (`local_mac_gui`)

For native macOS UI tasks, `local_mac_gui` is a separate explicitly authorized Computer Use path. It does not require Mac Codex and does not change `workspace_mode`: a Web-workspace task can use the Mac GUI for interaction while source remains in the ChatGPT workspace.

The verified control pattern is **semantic target -> dynamic geometry -> real mouse event -> independent readback**. Codex Loop prefers Accessibility (`AXRole`/`AXIdentifier`) to locate the intended control, derives click coordinates from the element's live position/size, dispatches the minimum CoreGraphics mouse move/down/up event when a real click is needed, and then verifies the resulting application state through Accessibility or another structured surface. It restores transient cursor/focus state after smoke tests when practical. Global keystrokes are a last resort and require freshly verified target focus.

A Calculator smoke test verified this end to end: resolve `AllClear`/`Two`/`Add`/`Equals` from the live Accessibility tree, click `AC -> 2 -> + -> 2 -> =` with real mouse events, then read back `4` from Calculator's current result view. The coordinates are intentionally not part of the contract and must be resolved dynamically each time.

This path is **not Browser Control** and does not satisfy Browser capability checks. It must not be used to disguise a missing Browser executor. Silent/background, locked-Mac, screenshot-only, and cross-display behavior remain unverified. See `references/local-mac-gui.md`.

## Capability and permission preflight

Codex Loop runs bounded **live** permission probes for capabilities already implied by the authorized task at admission, immediately after its lifecycle and route are resolved and before lengthy implementation. If the exact target becomes known only after a small metadata lookup, probe it as soon as it is known. Do not check unrelated integrations or treat a connected indicator as write permission.

When the bundled runtime is available, the host can make that stage explicit:

```bash
python3 scripts/codex_loop.py permission-preflight-plan \
  --session-id ROUTING_SESSION \
  --capability github_push \
  --capability github_actions \
  --capability google_drive_write
```

The command only plans probes; it does **not** grant or persist permission. ChatGPT must then execute each probe through the live host integration. Seeing a connector in the tool list, reading its schema, or observing a cached `connected=true`-style flag does not count.

Typical probes are deliberately low-risk: Local GitHub publication uses `git push --dry-run`; Web GitHub publication combines live push-capable repository permission readback with one Git-database create-blob/write-object call containing fixed empty content that remains unreferenced, so no tree/commit/ref or source is changed; GitHub Actions uses only an audited read-only/ref-nonmutating workflow job (for this repository, `Workspace Download`, never `Workspace Import`); Drive write access creates one uniquely named non-sensitive sentinel, reads back its exact ID/metadata, and deletes that exact sentinel immediately. A repository permission readback alone may prove read access, but cannot prove the later host write boundary. A requested Drive deletion additionally probes `google_drive_delete` by calling the real `delete_file` API on a freshly created disposable sentinel; a local edit probes `local_project_write` via the selected My Mac/RDC/WSL file-write or shell tool in the exact authorized project, then verifies cleanup. These safe operations are intended to trigger the host's permission prompt early; a 'this conversation' approval option is host-controlled and may not be offered.

For push-triggered Web publication, the common early host-permission set is `github_push + google_drive_write`; GitHub Actions is proved after the request push by observing the matching run/receipt rather than by requiring a separate Actions write probe. For tasks that do not publish, Codex Loop does not request those permissions just because the integrations exist. Live successful observations may be reused during the current task/session while they remain valid.

Preflight is early permission discovery, not a security bypass. A later sensitive action can still require a fresh ChatGPT/OS/provider confirmation. Credentials, OAuth tokens, approval tokens, and claims of permanent authorization are never stored in Codex Loop's local config or runtime state. See `references/capability-preflight.md` for the full probe contract.

## Web mode versus Local mode

Web and Local are distinct first-class execution modes. A new conversation uses its explicit or saved execution location, otherwise Web; a resolved Local choice makes the selected local checkout authoritative. RDC availability or an existing checkout never selects Local by itself, and neither mode may silently replace the other to escape a blocker.

```text
new conversation
  -> Web mode

explicit local-development request
  -> Local mode
  -> remains Local for later repository tasks in this conversation

explicit switch back to Web
  -> Web mode

new conversation
  -> Web mode again
```

A generic `push` request does not silently move a Web-mode task onto your computer. Local mode must have been explicitly selected in the current conversation first.

Codex Loop treats repository development-mode selection as a **pre-tool routing gate**. Before it searches a repository, mutates files, packages a release, runs Git, or transfers/synchronizes source, it resolves whether the conversation is in Web mode or in resolved Local mode (explicit choice or saved default). A connected local host, a visible local checkout, an RDC request, or the absence of an obvious Web write bridge is never enough to switch modes. Interaction-only RDC/Chrome/macOS work is routed independently and may run while the repository remains in Web mode; it must not inspect the local checkout unless Local development was separately selected.

If you explicitly ask to fix something in the current ChatGPT workspace, push it, **then** save/sync it to your local host, the ordering is fixed: Web edit/validate/review -> verified Web publish -> `web-local-sync-plan` -> exact self-contained Git bundle -> Google Drive staging -> selected local connector download to the authorized local path -> local hash/bundle verification. The local copy is downstream synchronization state, not the source baseline for that already-audited Web change.

For every push, the bundled Codex Loop controller resolves the routing state before transport; `publish-enter --controller-abi 1` is its deterministic helper, not a file required from the target repository. Web mode may reuse fresh publish-only evidence and invoke FAST_PUBLISH; Local mode uses native Git. Low-level `web-publish-*` commands remain implementation/debugging primitives. A missing `scripts/codex_loop.py` in an ordinary target repo is never a blocker; only a failure of the bundled controller/runtime itself can block this entry step.

If FAST_PUBLISH fails closed, Codex Loop still exposes only the router's modeled recovery choices; it never silently jumps modes or invents a transport. GitHub not already containing the audited source commit object is **not** a failure condition: the verified Git bundle carries that exact object to the importer. See `references/publication-router.md` and `references/web-mode-publish.md`.

When you ask to save/synchronize the current Web repository to a Mac/local host, the transfer path is fixed: exact self-contained Git bundle -> Google Drive binary staging -> selected local connector download to the explicitly authorized local path -> local size/SHA-256 + `git bundle verify` -> staging cleanup. This uses the separate `local_transfer` route and keeps `workspace_mode=web`; it does not make the local checkout authoritative. GitHub artifacts, direct unmodeled bridges, model relay, and source regeneration are not automatic alternatives. See `references/web-to-local-handoff.md`.

Each durable runtime task still has its own repository/worktree binding even though the development-location choice persists for the conversation.

## Acquiring GitHub source into Web mode

For “pull this repository into the Web workspace”, “open the GitHub version here”, or “sync this exact commit into ChatGPT”, Codex Loop preserves Git identity end to end:

```text
exact GitHub commit
  -> .github/workflows/workspace-download.yml
  -> commit-bound Git bundle artifact
  -> GitHub Connector artifact download
  -> artifact ZIP digest verification
  -> bundle SHA-256/size + logged commit/tree verification
  -> git bundle verify
  -> fresh real Git repository
  -> exact restored HEAD commit/tree verification
```

The workflow supports push-triggered packaging and `workflow_dispatch`. Codex Loop binds the selected run to the exact `head_sha`; choosing the newest artifact is not enough. If one specialized query cannot observe the relevant trigger, Codex Loop continues through compatible read-only Actions-run observations within the same GitHub authority and checks exact receipt-bound published-source artifacts. It reports the acquisition blocker only after those direct paths are exhausted, instead of falling back to shell `git clone`, per-file reconstruction, or source-only archives.

Installed Skills are excluded from normal source resolution. Only an explicit current-conversation instruction such as “use the installed Codex Loop as this workspace source” invokes the read-only copy exception. See `references/source-acquisition.md`.

## Publishing from Web mode

For a repository developed in the current ChatGPT Web workspace, publication now preserves the **audited Git commit object itself**:

```text
ChatGPT Web Git workspace
  -> validated clean audited commit/tree
  -> verified Git bundle + exact size/SHA-256
  -> Google Drive `ChatGPT-Temporary/codex-loop/github-staging` via binary file_uri
  -> tiny GitHub import-request trigger commit
  -> audited `.github/workflows/workspace-import.yml`
  -> bundle verify + source commit/tree + ancestry verification
  -> bounded force-with-lease replacing only that trigger commit
  -> remote branch points to the original audited commit
  -> importer verifies exact published commit/tree and emits authoritative receipt
  -> clean up the exact temporary Drive bundle through the shared Drive cleanup adapter
```

The GitHub Connector remains control plane only; source Git objects travel through the Drive binary bridge. The staging folder is a temporary anyone-with-link trust boundary for the GitHub-hosted runner. If that is unacceptable for the source, stop rather than invent another transport.

`publish-enter --controller-abi 1` is the normal publication entry and delegates to the controller-owned Web planner. `web-publish-bundle` creates the exact bundle. A verified remote base may be supplied as a Git bundle prerequisite when an acquired Web workspace intentionally lacks older history; the prerequisite must be an exact ancestor of audited HEAD. The remote short-circuit is valid only when **both** commit and tree already equal the audited source; the remote does not need to contain the source commit object beforehand because the bundle introduces it.

The importer is allowed one narrowly scoped non-fast-forward action: it may use `force-with-lease` only to remove the single request trigger commit it just received, after proving that trigger's parent equals the previously observed branch base and its only file delta is the request JSON. Any branch concurrency, extra trigger delta, ancestry failure, bundle mismatch, or lease failure stops publication. This is not general force-push permission.

Repository setup therefore needs Actions enabled, `contents: write` for the audited importer, and branch policy that permits this exact lease-guarded trigger replacement. The workflow never creates a new source commit; its own audited readback is bound into the terminal receipt, so the host does not repeat the same remote readback after clean success. See `references/web-mode-publish.md`.

## Publishing from Local mode

This section documents Local publication after explicit or saved Local selection. Native Git is the canonical Local transport, not a fallback.

For a local repository, the bundled controller selects Codex Loop's verified native-Git publication path; the target repository itself does not need Codex Loop runtime files:

```text
LOCAL_ROOT repository
  -> validate / review
  -> git commit
  -> native git push through the selected local connection
  -> clean terminal push success is authoritative; targeted remote reconciliation only if outcome is ambiguous
```

Source bytes stay in Git's data plane. GitHub connector/object APIs, model-carried Base64, copied source trees, and release ZIP contents are not fallback publication transports.

Example prompts:

```text
Modify this locally and push.
Commit these local changes and push them to main.
```

If native Git fails because of authentication, network access, permissions, branch protection, or divergence, Codex Loop reports that exact blocker rather than silently switching transports.

## Optional post-push sync back to ChatGPT

After a verified local push, Codex Loop can offer to synchronize that exact commit into the current ChatGPT workspace. Synchronization is opt-in; a push does not automatically download the repository back into ChatGPT.

The verified path is:

```text
verified pushed commit
  -> GitHub Actions Git bundle artifact
  -> GitHub Connector artifact download
  -> artifact digest + bundle SHA-256/size verification
  -> git bundle verify
  -> fresh real Git repository
  -> exact restored HEAD commit/tree verification
```

The workflow run must be bound to the exact pushed `head_sha`. The target repository needs `.github/workflows/workspace-download.yml` or an explicitly equivalent audited workflow. This repository contains a working example.

Example:

```text
Sync the pushed commit back to this workspace.
```

Workspace synchronization works for ordinary repositories as well as Skills. It is not the same as installing a Skill.

## Skill packaging and installation

Source publication, workspace synchronization, and Skill packaging are separate states.

```text
SOURCE_PUSHED      GitHub matches the exact audited source commit/tree
WORKSPACE_SYNCED   that exact commit has been verified in the ChatGPT workspace
SKILL_PACKAGED     a validated skill.zip exists; consumer packages are repository-neutral
```

When packaging Codex Loop as a ChatGPT Skill, build the runtime-only archive rather than zipping the whole development repository:

```bash
python3 tools/build_skill_zip.py --source . --output /tmp/skill.zip
```

The default build is a **consumer** package: its build-generated manifest uses `repository_binding=none` and contains no `source.repository`, commit, or tree fields. The maintainer repository therefore remains maintainer/release context, not an installation-time repository requirement. Use `--distribution-profile maintainer --source-repository ... --source-commit ... --source-tree ...` only for an explicit provenance artifact.

The builder emits exactly one top-level `codex-loop/` directory and includes only runtime Skill files (`SKILL.md`, `agents/`, `assets/`, `references/`, `scripts/`, plus license/attribution files). It excludes `.github/`, `tests/`, `README.md`, repository tooling, `__pycache__`, and compiled Python caches. This separation matters because a repository-valid ZIP is not necessarily a ChatGPT-installable Skill package.

For every Codex Loop update, validate the resulting Skill with Skill Creator so the canonical package is `skill.zip`. Then run `python3 scripts/prepare_codex_loop_download.py --source /path/to/skill.zip --output /path/to/codex-loop.zip`, which copies the file without recompression and verifies byte identity. Expose only that exact `codex-loop.zip` as a fresh current-conversation artifact; its SHA-256 must equal the official `skill.zip` SHA-256. Never synthesize or reuse a Library URL/reference for the generated package. The user then installs it manually through `Plugins -> Plugin Directory -> Skills -> Create -> Upload from your computer`.

## Useful prompts

```text
Use Codex Loop to implement this feature and test it.
Keep the repository in Web mode, but use my local Chrome to verify the signed-in flow.
Preflight every integration this task will need before you start changing files.
Use local development under /Users/alice/PiWork for this repository.
Fix this locally and push.
Sync the pushed commit back to the current workspace.
Package this repository as a ChatGPT Skill.
Switch back to Web mode for the next task.
```

## How Codex Loop works

Once Codex Loop is selected, the runtime first creates or resumes the durable task identity and retains the exact request plus steers. Lifecycle status is explicit (`active | paused | blocked | complete | cancelled`) but remains separate from the optional plan. Repository work may then bind a workspace. Ordinary reasoning, editing, tool use, testing, and repair stay host-native; optional capability state such as external-action reconciliation or durable validation exists only when the task actually needs it.

The normal lifecycle is:

```text
mandatory admission -> active continuation -> optional orient/plan -> host-native inspect/act/observe/test/repair -> requirement/evidence semantic acceptance -> deterministic completion -> complete
```

For meaningfully multi-step work, the model may keep a concise durable plan with only `pending | in_progress | completed`; `next` derives a task board (`doing | pending | done`) from that same plan. If task-owned work is already live, continuation exposes a verified-wait handle so the model observes it instead of starting a duplicate. A user can still simply say `continue` / `resume` / `继续`: the internal `resume` path reuses the same task, reactivates paused/blocked work as a fresh attempt, and refuses to revive terminal complete/cancelled tasks.

Domain Skills may run their own required workflows/state machines inside that lifecycle; Codex Loop does not replace them.

For implementation details, start with `SKILL.md`. Deeper contracts live under `references/`, and executable runtime code lives under `scripts/`.

## Safety boundaries

- Preserve pre-existing user changes and untracked files.
- Treat selected local host roots as capability ceilings. Once a repository task is bound, keep filesystem/search/process access inside that canonical worktree or an explicitly named task-owned path; sibling repositories remain out of scope unless separately granted.
- Never read credential files directly.
- Accept one authoritative publication proof at the owning boundary: clean native Git push success in Local mode, or the importer-owned exact-identity terminal receipt in Web mode. Re-read remote state only for ambiguity, reconciliation, concurrency, or an explicit current-state request.
- Treat the public-read Google Drive staging folder as a temporary publication trust boundary and clean up staged Git bundles after verified success.
- Do not invent a binary transfer route when no verified bridge exists.
- Never edit an installed Skill in place or treat it as ongoing source authority. An installed Skill may bootstrap a fresh workspace only after explicit current-conversation source authorization; downloaded artifacts and copied release folders remain transport/release material rather than development baselines.
- Materialize GitHub source into Web mode through the exact-commit `workspace-download.yml` Actions artifact path, not shell `git clone` or per-file reconstruction.

## Troubleshooting

**Chrome extension is installed but Browser Control is unavailable.** First distinguish host health from session health. If the native messaging host is missing/invalid, use `ChatGPT / Codex -> Settings -> Computer use -> Google Chrome -> Manage / Reconnect`, then recheck. Do not hand-create the manifest or use AppleScript/internal sockets as a substitute. If host health is good but the current conversation still has no Browser executor, classify `SESSION_BROWSER_CAPABILITY_MISSING` and retry from a Browser-capable conversation rather than repairing Chrome again.

**Codex Loop is trying to use the wrong local path.** Explicitly state your absolute connector-authorized workspace root when entering Local mode. The distributed Skill should contain no author-specific home-directory path.

**RDC cannot access the repository.** Confirm that the repository is under the directory you authorized in Remote Desktop Commander and that the integration is connected.

**A Web-mode push does not start.** Confirm Google Drive is connected, `ChatGPT-Temporary/codex-loop/github-staging` is anyone-with-link readable, the target repository has Actions enabled, and workflow permissions allow read/write.

**`git push` fails.** Fix the reported native Git authentication/network/permission/divergence problem on the selected local host. Codex Loop intentionally does not switch to a different source-upload transport.

**A pushed commit is not visible in ChatGPT.** Git push updates GitHub, not the current ChatGPT workspace. Ask to sync the pushed commit and make sure the repository has the audited workspace-download workflow.

**GitHub source cannot be materialized into the Web workspace.** Confirm the repository has the audited `workspace-download.yml`, locate or produce a run bound to the exact target `head_sha`, and verify the artifact can be downloaded through the GitHub Connector. If one query surface cannot observe a push-triggered run, classify that as an observability limitation and continue through a compatible read-only Actions-runs endpoint within the same GitHub authority; also inspect successful import-run receipts for an exact receipt-bound published-source artifact. Do not conclude that the workflow failed or the direct artifact is absent merely from an empty incompatible query.

**Installing a returned Codex Loop package.** Download the fresh `codex-loop.zip` artifact from the current conversation, then use `Plugins -> Plugin Directory -> Skills -> Create -> Upload from your computer`. `codex-loop.zip` is byte-identical to the official Skill Creator `skill.zip`; package generation and artifact delivery are not installation. Do not route the generated package through a presumed Library deep link.

**Local mode disappeared in a new chat.** Check `execution.default_target` in the canonical private profile. Web is the built-in default; remembered computer preferences must be read from their actual owner. Path grants and live capabilities are still checked anew.

## Development

Run repository-native tests from the repository root. The compatibility suite lives under `tests/compat/`. Source-fidelity checks are required only when upstream-derived resources or their audited mappings change; README and local configuration documentation are local extensions.

See `ATTRIBUTION.md`, `LICENSE`, and `NOTICE` for provenance and licensing information.

### Preferences across new chats

At the first Codex Loop invocation in each new chat, connected Google Drive restores preferences from the fixed private path **My Drive → `codex-loop/settings/host-profile.json`**, then selects Web or the saved computer. Names are fixed; only the connected user's Drive and settings differ. With no Drive or no saved profile, Web uses defaults. Recovery failures and duplicate files are reported. Tasks are never automatically resumed by preference recovery. See [setup, recovery, and save verification](references/host-profile-drive.md). Local user settings and credentials are excluded from Git and Skill packages.

Private Host Profile schema v4 uses `workspace.environments[computer]` for directory locators and `interaction.language` for language preference. Empty profiles default to Web with no connections or workspace paths. Local directory-dependent work blocks without a task directory or environment default, and all chosen paths still require current task authority and actual connector access. See [host-profile.md](references/host-profile.md) for the configuration contract.


### Local Worktree delegation and early permission probes

Same-host workers can delegate subtasks inside their existing Codex Loop run using
`collab delegate`, `delegation-accept`, `delegation-reject`, `delegation-reoffer`,
`delegation-cancel`, and `delegation-complete`. An unassigned offer can be claimed
by a newly registered local worker; unresolved offers prevent final integration.
See [`references/local-worktree-collaboration.md`](references/local-worktree-collaboration.md).

For tasks that will publish through GitHub or upload to Drive, admission-time
preflight uses the **actual future write tools** before any code changes.
The approved same-SHA Git ref operation and unreferenced Git objects leave the
target branch unchanged; an authenticated Drive sentinel upload is verified
and cleaned up. The host—not this skill—controls approval dialogs; API success
does not establish when a dialog was shown.
