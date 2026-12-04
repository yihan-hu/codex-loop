# 用 Gemini 调用 Mac 上的 Codex Loop

Gemini 负责理解任务和选择工具。上传到 Gemini 的 [`codex-loop` Skill](codex-loop/SKILL.md) 是一份工作流指令。它让 Gemini 调用 `codex-loop-mac` 关联应用。实际的任务状态、文件读写、验证和完成检查由 Mac 上的 Codex Loop runtime 处理。

```mermaid
flowchart LR
    S[Gemini codex-loop Skill] --> G[Gemini 选择工具]
    G --> C[独立关联应用 codex-loop-mac]
    C --> F[Tailscale Funnel 固定 HTTPS 地址]
    F --> B[Mac 上的 OAuth MCP 桥接]
    B --> R[本机 Codex Loop runtime]
    R --> P[当前任务的授权目录]
```

首次配置完成后，在 Gemini Mac 里只选 `@codex-loop` 即可。实测只发送「请确认这台 Mac 上的 Codex Loop 运行时是否可用，并回复实际返回的项目别名」，Gemini 就调用了独立连接器并返回 `sandbox`。另通过 MCP 验证了测试文件写入、读回、校验和 Codex Loop `PASS`。Gemini 是否需要确认写操作，由客户端的提示决定。

## 1. 准备 Mac

- 取得 Codex Loop 源码，并在 Mac 上安装 Python 3.11 或以上、Git 和 Tailscale CLI。
- 在 Gemini Mac 登录，并确认「自定义 → 关联应用」里有添加自定义 MCP 的入口。账号和地区资格见 [Google 自定义应用帮助](https://support.google.com/gemini/answer/17209137?hl=en)。
- 登录 Tailscale，按 [Funnel 文档](https://tailscale.com/docs/features/tailscale-funnel) 启用 MagicDNS、HTTPS 和 Funnel。Gemini 需要访问公网 HTTPS，所以此教程使用 Funnel。

在 Codex Loop 源码根目录运行以下命令。Python 环境、OAuth 状态和工作目录存放在本机私有目录下。

```sh
state="$HOME/Library/Application Support/Gemini Codex Loop"
mkdir -p -m 700 "$state"
python3 -m venv "$state/.venv"
"$state/.venv/bin/python" -m pip install -r integrations/gemini-mcp/requirements.txt
```

## 2. 启动独立桥接

```sh
./integrations/gemini-mcp/Start.command
```

终端会显示 `MCP URL` 和本次启动的配对码。记下两者，配对码只填入你自己的 MCP 服务器配对页。这个启动器在前台运行，使用时保留终端窗口。要从桌面打开，可以在访达给 `Start.command` 制作替身并放到桌面。

默认使用 Funnel 的 HTTPS `8443` 端口，转发到 Mac 的 `127.0.0.1:18765`。同一台 Mac 上已有的工具可以继续使用同一 Tailscale 域名的 HTTPS `443` 端口。各连接器使用独立的 MCP 地址和 OAuth 授权。如果默认端口已被占用，可在终端以 `GEMINI_LOOP_HTTPS_PORT` 和 `GEMINI_LOOP_LOCAL_PORT` 设置空闲端口。Funnel 支持的公网端口见 [Tailscale CLI 文档](https://tailscale.com/docs/reference/tailscale-cli/funnel)。

正常重启桥接时，域名和端口固定，已保存的 OAuth 授权可以继续使用。桥接按需启动。按 `Ctrl+C` 停止本地服务。如需同时关闭该公网转发，默认端口使用 `tailscale funnel --https=8443 off`，自定义端口时只关闭你给 Codex Loop 分配的端口。

## 3. 关联 Gemini 账号并安装 Skill

1. 在 Gemini 的「自定义 → 关联应用」添加 MCP，粘贴启动器显示的完整 URL，将应用保存为 `codex-loop-mac`。
2. 打开该应用的详情，选择「关联」。在 Google 账号授权流程中继续，直到看到 **Connect Gemini to Codex Loop Mac**。核对地址来自自己的 Tailscale 域名和端口，再填入本机终端里的配对码，点 **Allow Gemini**，然后点 **Continue to Google**。
3. 如果 Mac 客户端只保存了应用，聊天中仍看不到可调用的连接器，到 [Gemini 网页版的关联应用](https://gemini.google.com/apps) 打开同名应用并完成 Google 账号配对。实测网页版完成 OAuth 后，Mac 客户端即可调用。
4. 在 Gemini 的「自定义 → 技能 → 创建 → 上传」导入 [`codex-loop/SKILL.md`](codex-loop/SKILL.md)。如果你用了其他连接器名称，在 Skill 里同步修改引用。

技能上传步骤见 [Google Skills 帮助](https://support.google.com/gemini/answer/17094296?hl=en)。

## 4. 验证与使用

在新对话中只选 `@codex-loop`，然后发送：

```text
请执行一次只读连通测试，确认这台 Mac 上的 Codex Loop 运行时是否可用，并回复实际返回的项目别名。
```

预期结果为 `runtime_available: true`，初始项目别名为 `sandbox`。若 Gemini 没有选中工具，可单独点选 `@codex-loop-mac` 诊断，同时确认桌面启动命令仍在运行。

测试写入时，可以要求在 `sandbox` 新建一个 UTF-8 文件，读回后核对内容，并让 Codex Loop 完成任务。沙盒为每个任务创建独立目录。继续原任务时使用原 `task_id`，读取现有状态再决定下一步。

## 5. 在 Gemini 会话里授权目录

先在 Mac 上创建私有状态目录里的 `grant-roots.json`，登记你允许 Gemini 在对话中申请访问的父目录。默认状态目录为 `~/Library/Application Support/Gemini Codex Loop`，自定义安装以 `GEMINI_LOOP_STATE_DIR` 为准。

```json
["/absolute/path/to/approved-parent"]
```

然后在 Gemini 选 `@codex-loop`，给出实际子目录的绝对路径、权限和期限。例如：

```text
临时授权 /absolute/path/to/approved-parent/example-project，允许本次任务读写。
永久授权 /absolute/path/to/approved-parent/example-project，登记为 example-project，只读。
```

- **临时授权**只用于返回的任务 ID。任务结束后访问随之结束，项目列表里不会留下别名。
- **永久授权**保存为项目别名，后续任务可以复用。删除 `projects.json` 里的对应别名即可撤销。
- **只读或读写**由桥接检查。它也会检查解析后的路径确实位于已登记的父目录下。Git 项目须使用仓库根目录作为目标。按 Gemini 界面提示确认工具调用。

两种授权即时生效，无需重启。已有安装升级到含 `loop_grant_workspace` 的版本时，重启一次桥接以加载新工具。从 `grant-roots.json` 移除某个父目录后，在该范围内通过会话建立的授权随即失效，前提是没有其他已登记父目录覆盖它。

## 6. 本机登记固定工作流程

也可以在私有状态目录的 `projects.json` 中直接登记项目和固定命令。下面的值都是占位示例。

```json
{
  "example-project": {
    "root": "/absolute/path/to/approved-project",
    "workflows": {
      "count-lines": ["/usr/bin/wc", "-l", "input.txt"]
    }
  }
}
```

`workflows` 可以省略。已登记的流程以 Mac 用户权限执行固定的可执行文件和参数，单次等待最多 20 秒。只登记你信任且愿意让这个连接器运行的命令。任务文件操作限制在授权目录内，真实项目的流程权限由 macOS 用户本身决定。`sandbox` 保留给测试。

私有状态目录含 OAuth 授权和任务数据。发布教程或分享安装方法时，只分享仓库里的说明和源码，保留实际域名、配对码、授权文件、项目路径和材料在本机。
