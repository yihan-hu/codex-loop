# Codex Loop Architecture

```mermaid
flowchart TD
  U[Codex Loop selected + exact user request] --> A[Mandatory lifecycle admission]
  A --> DRIVE[First invocation: current connected user My Drive]
  DRIVE --> PROFILE[Fixed codex-loop/settings/host-profile.json]
  PROFILE --> PREFER[Validate account and restore controller-only session profile]
  SAVE[User asks to remember a project] --> EDIT[host-project edits one source locator on controller]
  PREFER --> EDIT
  EDIT -->|Drive-backed| UPDATE[Export and update original Drive file ID + readback]
  UPDATE --> PROFILE
  PREFER --> RESOLVE[Controller selects connector using session profile]
  RESOLVE --> SNAP[One validated execution snapshot per conversation]
  SNAP --> LOOKUP[Selected environment locator from snapshot]
  LOOKUP --> CACHE[Selected connector verifies and materializes conversation cache]
  CACHE --> GRANT[Exact path authority + connector boundary]
  GRANT --> ACCESS
  GRANT -. WSL extra project .-> WREG[Owner-only local project allowlist]
  WREG --> WGRANT[Explicit user scope: idle-expiring bearer grant]
  WGRANT --> ACCESS
  WGRANT -. expiry or explicit revoke .-> WKILL[Stop grant commands; retain project files]
  DRIVE -->|Missing or unconnected| PROFILEFAIL
  PROFILE -->|Error or duplicate| PROFILEFAIL[Report recovery failure]
  PREFER --> S{Explicit target / saved default / Web}
  S -->|Web/default| HR[Installed ChatGPT runtime]
  S -->|Local computer| MCP[Explicit connector or ordered custom MCPs then RDC]
  MCP --> OBS[Host-observed file/shell capability + computer identity]
  OBS -. My Mac first admission .-> MG[Private Codex Loop runtime: route-init and bootstrap/resume; no project grant yet]
  MG --> LR
  MG -. explicit unrevoked authorization earlier in current chat; no task ID required .-> WG[workspace-admit: verify scoped root, materialize + grant current session]
  WG --> ROUTEGATE[Named My Mac route checks current session project grant]
  ROUTEGATE --> ACCESS
  ROUTEGATE -. missing or stale grant .-> REPAIR
  MCP -. first-time setup only .-> GUIDE[Local MCP setup tutorial]
  PU[Explicit optional Perplexity Q&A adapter] --> PP[Locally saved project scope + short task]
  PP --> PD[Native Mac conversation driver]
  PD --> PQ[Perplexity subscription Q&A model]
  PQ --> PH[Authenticated HTTPS MCP bridge]
  PH --> PM[Existing My Mac HTTP backend]
  PH --> PL[Explicitly configured local Loop runtime]
  PQ -->|Visible current-round result| PD
  PD -->|Actual artifact check + lifecycle finish| PL
  PU -. setup and limits .-> PG[Perplexity MCP tutorial]
  GU[Optional Gemini codex-loop Skill] --> GM[Gemini selects tools]
  GM --> GF[Independent authenticated MCP over Tailscale Funnel]
  GF --> GL[Same local Codex Loop runtime CLI]
  GL --> GPW[Task workspace and validation]
  GF --> GEV[Local tool event log and watch command]
  GL --> GCP[Task discovery, recorded writes, and milestone checkpoints]
  ROUTE --> DISPATCH[route-check uses snapshot and current task permissions]
  DISPATCH --> LR[Same connector: selected computer runtime cache]
  OBS -->|temporary transport failure| REPAIR[Same-chat scoped technical recovery]
  REPAIR -->|re-observe original connection| OBS
  REPAIR -->|grant or route rebuilt + verified| DISPATCH
  REPAIR -->|genuine external or authorization blocker| Z[Fail closed]
  REPAIR -. incident details .-> REPORT[Summarize fixed and unresolved errors at completion]
  OBS --> LOC[Controller supplies selected environment and project paths]
  LOC --> ROUTE[Private temporary route pins connection and environment, no native profile]
  ROUTE -. directory-dependent work .-> ROOT[Task directory / named project / environment default]
  ROOT -->|missing or denied| Z
  ROOT --> ACCESS[Host verifies task authority + real directory + connector roots]
  ACCESS --> DISPATCH
  DISPATCH -. transient failure or lost session .-> REPAIR
  HR --> L[bootstrap -> task_id]
  LR --> L
  A -->|known lifecycle| L
  A -->|identity/context lost| RR[resume same lifecycle]
  A -->|runtime temporarily unavailable| REPAIR

  L --> RQ[Retained exact request + steers]
  L --> PRE[Immediate live host write probes BEFORE source work: GitHub blob/tree/commit/ref, Drive upload/delete, local files]
  PRE --> LS{Lifecycle status}
  PRE -. recoverable permission or connector error .-> REPAIR
  LS -->|active| CC[Continuation contract]
  LS -->|paused| PA[Wait for explicit continuation]
  LS -->|blocked| BL[Wait for user/external change]
  LS -->|complete / cancelled| TERM[Terminal: never silently revive]
  PA -->|resume / continue| RR
  BL -->|resume / continue| RR
  RR --> RE[Reactivate resumable lifecycle
retain prior blocker for recheck]
  RE --> CC

  CC -. repo/filesystem work .-> O[One cheap orient]
  O --> GP{Normal Git probe succeeds?}
  GP -->|yes| RI[Root-to-cwd repo instructions]
  GP -->|yes| PW[Pre-existing dirty/protected paths]
  GP -->|no + registered project mapping| GMR[Validate host-local git metadata from Host Profile]
  GMR --> FIX[Repair shared .git pointer once + retry original probe]
  FIX --> RI
  FIX --> PW
  GP -->|no usable mapping| RI
  CC --> DS{Domain Skill owns workflow?}
  DS -->|no| H[Host-native agent loop]
  DS -->|yes| DW[Domain Skill-owned workflow/state]
  DW --> DG{Domain transition permitted?}
  DG -->|yes: Skill command only| H
  DG -->|BLOCKED / USER_INPUT_REQUIRED / runtime-only exhausted| BK
  DW -. owns declared output paths .-> OWN[Host cannot alter domain deliverables, status or archives]
  OWN -. final gate remains domain-owned .-> F
  RI --> H
  PW --> H

  H <--> T[Inspect / act / observe / test / repair]
  H -. same-host local parallel development .-> LC[Local Worktree DAG Collaboration]
  LC --> REG[Host-local SQLite: runs, workers, editors, guidance, tasks/pools/deps, receipts]
  LC --> EDITOR[Run Editor Chat: explicit Run management authorization, no Slot]
  EDITOR --> CONTEXT[Read current decisions and graph revision]
  REG --> CONTEXT
  LC --> CW[Git: one authorized worktree per Chat task_id]
  REG --> OWNERS[Generation pools reserved for native workers]
  REG --> REVIEWS[Publish overdue health review on next active claim]
  REVIEWS --> READY
  OWNERS --> QUAL
  REG --> READY[Compute Ready tasks from completed upstream keys]
  REG --> MUT[Worker lease or authorized Run Editor publishes/revises available tasks]
  CONTEXT --> MUT
  MUT --> REG
  REG --> GUIDANCE[Merge current Run guidance into claimed and resumed task projections]
  GUIDANCE --> ISOIN
  GUIDANCE -->|Policy changes| MCPHB
  MUT --> READY
  READY --> QUAL[Filter exclusions, operator ownership and producer self-review]
  REG --> RES[Optional run resource caps: shared groups across GPU pools]
  QUAL --> CAP[Atomic capacity filter: skip resource-full task pools]
  RES --> CAP
  EXEC -->|Resource acquisition failed before work| RB[Verify clean input HEAD; abort old isolation and atomically requeue]
  RB --> LEARN[Learn live peer concurrency; short zero-peer cooldown]
  LEARN --> RES
  CAP --> FAIR[One atomic snapshot: Ready + leases idle at least 600s; operator and resource filters]
  FAIR -->|Idle at least 1800s: oldest eligible stale first| RC[Reclaim only selected stale assignment; preserve old worktree]
  FAIR -->|600-1799s: all missing DAG prerequisites stale and Pool under-served| RC
  FAIR -->|Otherwise eligible Ready| LEASE[Atomic owner generation + 600 second last_seen lease]
  FAIR -->|No Ready: eligible stale at least 600s| RC
  FAIR -->|No eligible task| IDLE[Bounded wait: idle heartbeat every 30s, no claimed Slot]
  IDLE -->|Poll and check Ready| READY
  IDLE -->|Run closed / all tasks done| IDLEDONE[Idle Chat exits]
  CW --> FAIR
  LEASE --> RECOVER{Reclaimed task?}
  RECOVER -->|No| ISOIN[Existing Logical Isolation: Run guidance plus exact Slot instructions]
  RECOVER -->|Yes| SNAP[Snapshot old HEAD, Git index, tracked patches and nonignored task files]
  SNAP -->|Consistent and conflict-free| RESTORE[Restore commits, staged edits and rebased internal links in NEW worktree]
  RESTORE --> ISOIN
  ISOIN -->|Ready, including full Slot instructions| EXEC[One Chat executes scoped work; review_of defaults read-only]
  ISOIN -->|Entry fails after claim| ISOHOLD[Keep claimed Slot and materialized files; retry same Run/task_id]
  ISOHOLD --> ISOIN
  SNAP -->|Changed/missing/conflicting| STOPREC[Pause recovery for manual reconciliation; preserve both worktrees]
  EXEC --> MCPHB[Scoped My Mac / WSL call: check inbox/control, heartbeat at most once per minute]
  MCPHB --> LEASE
  MCPHB -->|stop_task| STOPWORK[Block next operation, preserve worktree]
  LEASE -. expired; considered at next fair claim .-> FAIR
  RC --> LEASE
  RC -. verified original finishes first .-> LATE[Atomic late finish: accept verified Git commit and send STOP]
  LATE --> STOPWORK
  LEASE -. explicit authorized force .-> RC
  EXEC -. activity .-> HB[Heartbeat / checkpoint]
  HB --> LEASE
  EXEC --> FIN[finish verifies own commit delta + Git cleanliness]
  FIN --> ISOEND[Writable closes on verified Git; read-only needs isolate-finish; strict semantic needs semantic-work-finish]
  ISOEND -->|Auto-claimed next Slot; retry recovers entire next-task scope| ISOIN
  FIN --> UNLOCK[Mark done and unlock downstream tasks immediately]
  UNLOCK --> READY
  FIN --> NEXT{Another eligible Ready or stale claim candidate?}
  NEXT -->|Yes| FAIR
  NEXT -->|No eligible claim and not Integrator| IDLE
  UNLOCK --> DEPS[Cross-worker dependency Git materialization: verified task deltas]
  DEPS --> ISOIN
  FIN --> ELECTION{All DAG tasks and delegations done?}
  ELECTION -->|No| READY
  ELECTION -->|Yes; atomic last-finisher| INTEG[Topological own-delta cherry-pick into clean target + tests]
  INTEG -. owner inactive, clean target verified .-> IRC[Reclaim integration / serial owner; no blind Git replay]
  IRC --> INTEG
  INTEG --> SERIAL{Prewritten serial tail registered?}
  SERIAL -->|Yes| AUTO[Atomic owner assignment to same Integrator task_id]
  AUTO --> STEPS[Same Chat executes full serial chain and distinct planned gates]
  STEPS --> GATE{All gates passed and target checkout clean?}
  GATE -->|No| HOLDTAIL[Keep owner active, repair via prewritten branch or block]
  HOLDTAIL --> STEPS
  GATE -->|Yes| CLOSE[serial-complete records final HEAD; unblocks lifecycle]
  CLOSE --> F
  SERIAL -->|No| F
  H -. live task-owned work .-> VW[Verified wait: observe existing handle]
  VW --> H
  H -. multi-step work only .-> P[Optional 3-state plan]
  P -. read-only projection .-> TB[Task board: doing / pending / done]
  H -. large/risky change only .-> Q[One Codex-style review]
  Q -->|finding| H
  Q -->|clean| F[Requirement -> current evidence
semantic acceptance]
  H --> F
  F -->|material work remains| H
  F -->|genuine impasse| BK[block --reason]
  BK --> BL
  F -->|requirements proven| CROOT{Completion root selection}
  CROOT -->|explicit cwd| EXROOT[Resolve caller-supplied repository]
  CROOT -->|omitted cwd + bound task| BROOT[Use task-pinned canonical root]
  CROOT -->|unbound task| LROOT[Lifecycle-only state]
  EXROOT --> D[One deterministic completion check]
  BROOT --> D
  LROOT --> D
  D -->|machine blocker| H
  D -->|PASS| E[status = complete]

  L -. cheap state-only query .-> N[next]
  N -. no status mutation / no reconciliation .-> LS
  L -. explicit correction .-> ST[Record exact steer]
  ST --> RQ
  L -. long/noisy transition only .-> C[Checkpoint / persistence]
  C -. restores same status + plan .-> LS

  DW -. authoritative semantic stage .-> SE[semantic-work-enter]
  SE --> LI[logical_isolation]
  LI --> SF[semantic-work-finish]
  SF --> SR[semantic_result_id
bound to consumer + stage + optional work_id;<br/>input/instruction hashes as provenance;<br/>request + generation still checked]
  SR --> DW

  H -. Local GitHub publication .-> GITAUTH[Apply saved nonsecret Git credential source to native push]
  PROFILE -. git_auth preference .-> GITAUTH
  GITAUTH --> GITPUSH[Push directly on selected host]
  GITPUSH -->|success + missing or stale source| GITSAVE[Controller export + update original Drive Host Profile + readback]
  GITSAVE --> PROFILE
  GITPUSH -->|clear auth failure| GITREPAIR[Diagnose then same-host credential fallback]
  GITREPAIR --> GITPUSH
  GITPUSH -->|ambiguous outcome| GITVERIFY[Inspect exact remote ref before retry]
  GITVERIFY --> GITPUSH
  GITPUSH --> G
  H -. consequential side effect .-> G[Routing / approvals / external-action reconciliation]
  G --> X[GitHub / Drive / Local / deployment]
  C -. durability/high-risk only .-> HD[Heavy baseline / fingerprints / durable validation / release lineage]
```


## Boundaries

- **Native Git authentication is host-owned.** The Drive Host Profile records the last successful nonsecret Git credential source for each environment. Native publication applies that source without preflight; clear authentication failures may select an already available same-host alternative. Only an authoritative successful push triggers Host Profile update and Drive readback, never token storage. Neither Git tokens nor SSH keys are retrieved or stored by Codex Loop.

- **Local collaboration is an adaptive DAG scheduler with a bounded lease, not a background Chat runtime.** The initial verified Git baseline and task identities remain stable. Active Workers and authorized non-Slot Run Editors can publish tasks/pools and revise available task definitions with a checked graph revision. Run Editors require an active lifecycle, current-session Run authorization, pinned connector and matching repository grant. Publishers read one live Run guidance record in SQLite; claims and active Slot re-entry project current guidance into instructions, while policy updates replace older unread guidance notices in the existing inbox. SQLite filters explicit worker exclusions and producer self-review before assigning a ready task. An optional run-scoped shared-resource cap filters GPU-consuming pools before atomic fair selection, using the current claimed Slot count across all grouped pools. This does not interrupt existing claims, does not impose generic per-Pool quotas, and releases capacity when a Slot finishes or is reclaimed. Each worker has a private stable Worktree; no physical Slot path is reused after reclaim. A bounded foreground idle wait records separate SQLite waiter heartbeats and checks Ready every 30 seconds; it cannot wake or prove the liveness of a stopped Chat. No waiting heartbeat refreshes a claimed-task lease. A claim transaction uses one task snapshot to compare Ready and expired claims (600 seconds without activity), checking each worker's eligibility once. At 1800 seconds of inactivity an eligible expired claim outranks Ready, oldest first. At 600-1799 seconds, stale work can outrank Ready only if every unfinished direct prerequisite in a blocked dependency fan-in is stale and that downstream Pool is under-served; otherwise Ready wins. With no Ready, eligible stale work can be reclaimed. Only the selected lease is revoked. Shared resource caps continue to block new Ready reservations at the claimed limit, but replacement of a stale claim is allowed when functioning Workers are below the cap, including after a cap reduction. Explicit force recovery still preserves the former Worktree, auditable ownership generation, and any verified checkpoint. The new owner must reconcile uncertain Git/external effects before repeating them. An installed My Mac/WSL MCP hook reports scoped host-tool activity, checks unread control, and throttles SQLite lease writes to one per 60 seconds. Uninstrumented tools and model thinking still need explicit activity reports. A reclaimed original worker may submit a verified late result if the successor remains unfinished; completed successor results are never overwritten. Last-finisher integration and tracked delegations remain protected by verified own-commit deltas and dependency ordering. An inactive integrator/serial owner can be reassigned after target Git state verification without blindly replaying interrupted merges. No daemon, cross-computer SQLite synchronization, authorization transfer or stopped-Chat wakeup is implied.

- **Detached HEAD continuity has explicit provenance.** Workers may use detached HEAD only when the recorded target branch is supported by verified source provenance; the workspace lease distinguishes `branch` (intended target) from `checked_out_branch` (None on detached workers). Unverified detached work is never silently promoted to HOT mutation authority.

- **The connected user Drive profile is the only persistent preference authority.** Each new conversation imports and verifies that profile exactly once on the controller. The controller resolves the selected connector and environment/project locators, passes an explicit execution snapshot to the local runtime, and the private conversation route pins it. Native runtime/task state is independent; no native host preference file participates.
- **Permission checks are early live operations, not connector status checks.** The GitHub Web publishing path should prewarm each actual write tool (`create_blob`, nonempty `create_tree`, unreferenced `create_commit`, same-SHA `update_ref`) before source changes; Drive upload/delete uses the actual `upload_file` and `delete_file` tools. UI popup timing remains host-owned, not inferable from API responses. After bootstrap/resume and route resolution, probe the access classes already required by the objective before substantive work. In particular, Drive deletion calls the real delete API only on a disposable newly created sentinel; local edits use the selected RDC/My Mac/My WSL write tool to create and clean up a file in the exact authorized project. Actual approval prompts and session-wide choices remain host-owned, and later sensitive actions may require fresh approval.
- **Technical errors remain visible after recovery.** Report distinct errors with cause certainty, repair, verified retry outcome and follow-up in the final task report; significant recurring errors also enter a normal checkpoint if one is needed. Reporting never pauses execution.
- **Recoverable technical faults do not end authorized work.** The agent re-observes the original selected connector, refreshes missing route/grant state from explicit unrevoked same-conversation authorization, resumes the existing lifecycle, verifies the original operation, and retries it safely. No new controller or persistent recovery service is introduced. Only a confirmed external dependency, revoked/absent authorization, or exhausted safe recovery path may block. Ambiguous side effects are reconciled before any replay.
- **My Mac admission grants are current-chat scoped.** Once `route-init` supplies a real session ID, an explicitly authorized project is admitted through one private-runtime `workspace-admit` command before ordinary project tools. Consent from any earlier user message in the current conversation remains effective for its exact project and action scope until revoked or narrowed; a missing technical grant is silently re-established under that consent, not re-asked. It checks the canonical path against a host-observed connector root, records a session-only grant, and needs no task ID. A continuation still resumes its existing lifecycle; no grant is silently inherited from an earlier conversation. The named connector retains its own access enforcement.
- **WSL temporary directories stay host-enforced.** The optional adapter has a private local project allowlist, separate from Host Profile locators. After explicit user authorization, the conversation receives a bearer grant reusable across tasks; only commands carrying that capability mount the extra project. Grant-backed execution/polling renews three days of idle validity; optional task labels do not bind authorization. The backend cannot identify the web chat, so the chat must retain its private capability. Protocol reconnection does not clear an unexpired grant, backend restart does. Expiry/revocation stops dependent commands and preserves durable files. Chat identity is not independently authenticated, and grants never enter saved preferences or shared task state. See `integrations/wsl-mcp/README.md`.
- **Lifecycle admission remains mandatory.** Once selected, Codex Loop must create or resume its lifecycle before any substantive task action. This invariant is not optimized away.
- **Exact user authority is canonical.** The initial request plus later steers define what the agent is authorized to do. A model-written task objective or acceptance restatement is not created for the same task.
- **Lifecycle status is explicit but thin.** `active | paused | blocked | complete | cancelled` controls whether work may proceed; it is separate from plan state. `paused` is user-driven, `blocked` requires a concrete impasse, and terminal states never silently resume.
- **The active loop is host-native.** After admission and any required one-time `orient`, ordinary inspection, editing, shell commands, tests, and repairs go directly through host tools. Codex Loop is not a workflow engine and does not sit between normal tool calls.
- **Domain workflows remain domain-owned.** If another selected Skill requires a workflow/state machine, Codex Loop keeps its lifecycle around that workflow but does not flatten or replace the Skill's states/transitions.
- **Authoritative domain semantic work has one execution path.** A coupled domain Skill may declare a stage as authoritative semantic work. That stage must enter `semantic-work-enter`, execute inside `logical_isolation`, and finish through `semantic-work-finish`. Only that path mints a `semantic_result_id`; generic delegation results, caller-authored PASS JSON, hashes, receipts, or domain helper scripts cannot substitute for it.
- **Semantic results are work-ID-bound and fresh.** Results minted with a runtime-issued `work_id` use consumer, stage and work ID as identity; differing input/instruction hashes are returned as provenance differences, not rejected. Results minted without a work ID retain exact-hash binding. Effective user-request, worktree integrity and generation checks remain as before. `semantic-result` fails closed on a work-ID mismatch, on workspace mutation or user steer during isolation, or after a later mutation/steer makes the result stale.
- **Semantic-result persistence is structurally lossless.** Authoritative semantic JSON is sanitized without list/dict truncation, then checked against the total semantic-result byte limit. Oversized semantic results fail closed instead of silently dropping items; bounded structural scrubbing remains only for non-authoritative diagnostic/runtime state.
- **Logical isolation keeps its existing meaning.** It remains behavioral rather than physical context isolation. The new semantic authority contract does not claim cryptographic proof of cognition; it removes the domain-runtime bypass by making logical isolation the only Codex Loop path that can mint authoritative semantic work.
- **Normal model-facing context is authority-first and low-noise.** It contains the exact request/steers, a short continuation contract, lifecycle status, minimal workspace identity, real machine blockers/live work, and an optional short plan/task-board projection. Hashes, generations, validation history, changed-path inventories, receipts, and diagnostics remain runtime-side unless explicitly pulled or required by a capability.
- **`orient` is cheap.** Repository tasks establish repo identity, current branch/HEAD/status, applicable instructions, and pre-existing dirty paths without a full content fingerprint or repository-wide baseline.
- **Shared-worktree Git repair is bounded and failure-triggered.** A normal Git probe always runs first. Only when it fails, and only when the current path belongs to a Host Profile registered project whose environment defines `git_metadata_root`, Codex Loop validates `<git_metadata_root>/<project-alias>` as Git metadata for that exact worktree, updates its `core.worktree`, replaces the shared `.git` entry with the current-host pointer, preserves a conflicting synced `.git` directory outside the worktree, and retries the original probe once. My Mac/My WSL remain unchanged and repeated same-host Git access takes the normal fast path.
- **Scoped instructions are stable authority.** Load root-to-cwd instructions during orientation and load a deeper scope only before first touching it. Do not rediscover instructions as a heartbeat.
- **`next` is state-only.** It exposes status, plan/task-board state, and known live work without changing `paused`/`blocked`, reconciling the repository, hashing workspace content, rediscovering instructions, or suggesting that the model should finish. Use it only when a cheap lifecycle-state read is useful.
- **`resume` owns real re-entry and user continuation.** Active stays active; paused/blocked are reactivated as a new attempt to advance the same objective, with the prior blocker returned for mandatory re-observation; complete/cancelled cannot resume. After re-entry, re-observe the bound workspace, live work, and applicable instructions. Historical summaries or validation never outrank current reality.
- **Workspace recovery keeps the same lifecycle.** If a stale/legacy binding lacks enough Git identity to prove a move, `source-acquisition-verify --task-id` records stronger exact repository/commit/tree/origin evidence and `orient --rebind-verified` consumes it. Never bootstrap a replacement task or manually rewrite lifecycle state just to escape a workspace mismatch.
- **Plan is optional durable working memory.** Its only states are `pending | in_progress | completed`; the task board is a pure read-only projection of that same plan. Neither is authority or a deterministic completion blocker.
- **Validation is direct by default.** The host runs the smallest relevant test/build/lint check. Durable validation receipts exist only for explicit high-risk/durable workflows such as release/publication/persistence.
- **One semantic acceptance, one machine completion transition.** The model treats completion as unproven, derives material requirements from the request, and verifies them against current evidence. Only then does `completion` check machine-observable blockers; `PASS` transitions `active -> complete` without pretending the runtime certified semantic correctness.
- **Heavy reconciliation is lazy.** Full file baselines, ignored-file watches, workspace fingerprints, generation-based freshness, release lineage, and persistence are activated only when durable reconstruction or high-risk publication actually requires them.
- **Deterministic governance stays at real side-effect boundaries.** Non-idempotent external actions, routing, sandbox/approval, protected user work where durable tracking is active, workspace identity, and task-owned process cleanup remain explicit machine checks.
- **Drive temporary storage has one root.** All ChatGPT-created temporary Drive objects live under `ChatGPT-Temporary`; top-level Skill-named folders are reserved for intentionally retained archive content.
- **The host owns model sampling and normal tool execution.** Codex Loop does not recreate Codex's session runtime, token/budget manager, native multi-agent runtime, Plan Mode, Guardian/approval engine, tool dispatcher, or automatic idle-turn scheduler. No Composer DAG is introduced; the host-native agent loop remains the dynamic execution graph.

Host Profile recovery is independent of task resume. The host Drive connector owns authenticated transport; `host-profile` validates/imports/exports account-bound preference envelopes. Saved changes require provider read-back before claiming cross-chat durability. Fixed folder/file names are constants; private IDs never enter the Skill.

Local lifecycle dispatch has its own `local_lifecycle` route check, including bootstrap and resume. The host supplies the actual owning connector before dispatch; mismatches fail. This validates caller-provided identity, not interception of arbitrary host tool calls. Initialization recovery stays on the selected connector; only explicit user transition can change a pinned transport.

Environment identifiers represent distinct filesystems. Native runtimes do not independently restore or read Host Profile preferences. Missing or unreachable Drive profile blocks admission; no local/default preference fallback exists. Workspace project lookups read the route snapshot, and permissions remain separately scoped to this conversation. Project path changes take effect in a new conversation.

## Optional Perplexity Mac adapter

```mermaid
flowchart LR
  SHORT[Short task + saved project scope] --> DRIVER[Local native UI driver]
  DRIVER --> PARENT[Perplexity Q&A parent]
  DRIVER --> ACTOR[Independent Incognito role conversations]
  PARENT --> MCP[Authenticated HTTPS MCP]
  ACTOR --> MCP
  MCP --> MAC[Existing My Mac backend]
  MCP --> SKILL[Registered original Skill scripts + pinned Python]
  MCP --> LOOP[One outer Codex Loop lifecycle]
  MAC --> FILES[Authorized project files / operations]
  SKILL --> FILES
  DRIVER -->|Real identities and metadata only| PARENT
  DRIVER -->|Actual artifacts and completion| LOOP
```

`integrations/perplexity-mcp/` is a source-installed Mac adapter, separate from the ChatGPT runtime and Drive Host Profile. `configure.py` creates private machine configuration and compiles the Accessibility helper. `shortcut.py` saves explicit project scopes and registers existing local Skill roots, original Python entrypoints and fixed source-fetch/extraction helpers. Existing external resource symlinks are pinned read-only at registration; arbitrary or retargeted links remain outside the grant. Explicit `@epi prose` activation loads the original installed instructions and needed resources through lossless paginated `skill_read`; `skill_run` pins the registered interpreter and literal argv. Trusted Skill code retains local-user privileges; this is not an OS sandbox.

`conversation.py` owns one outer Loop task and advances actual Perplexity responses. It approves only current-task/current-round granted actions. `actors.py` creates independent Incognito conversations, passes full runtime packets/manifest references, preserves role-specific reuse and actual identities, and returns only paths/read receipts to the parent. B/T contexts remain distinct. Epi Prose's existing native backend accepts these actual host actors (historical flag `--codex-native`); no Codex model is invoked and no substitute scientific workflow is introduced. Original runtime finalizers own Current production. The bridge rejects native identities not issued by completed actors in this lifecycle.

`server.mjs` enforces project grants including reads; `source_io.py` preserves public source bytes/provenance and extracts actual text. `manage.py` owns only this adapter's HTTP service and HTTPS tunnel. The client must remain available, and Incognito contexts may expire; missing contexts require truthful new identities. Actual tests cover local Skill loading/help, independent native context transport, and public-source extraction, not full manuscript production quality. Optional adapter source, machine config, credentials and state are excluded from the consumer runtime ZIP; the tutorial is packaged as a reference.

## Optional Gemini Mac adapter

`integrations/gemini-mcp/` provides a Gemini instruction Skill and an independent OAuth-protected MCP bridge. Its launcher publishes a dedicated HTTPS port on a Tailscale node and starts the bridge on local loopback. Gemini owns tool selection. As with My Mac, the folder grant is the only permission: Gemini confirms a grant once, and file reads, writes and `loop_finish` inside the granted folder then run without prompts. The bridge enforces the folder boundary, read-only grants, a Mac-side grant root, and a refusal of network drives and of folders that would let the connector raise its own access. The bridge calls the same local `codex_loop.py` lifecycle for task state and completion and keeps connector state private. A fresh task can use an isolated test directory. Fixed workflows are approved on the Mac. The adapter and Gemini instruction file are installed from the source checkout.

The Gemini bridge projects task discovery, write hashes and milestone checkpoints from local lifecycle state. A routine milestone saves progress and yields the conversation turn while the task stays ready to continue. An explicit milestone pause blocks further project writes until the user responds and Gemini resumes the same task. The local `codex-loop watch` command tails bridge events independently of Gemini’s response display.
