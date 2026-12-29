# Ableton Live · MCP、CLI 与 Skill

[English](README.md) · **简体中文** · [历史 Agent 版本](https://github.com/huaidj/ableton-live-mcp/releases/tag/v1.8.1-fullapi.2-agent.1) · [工具清单](TOOLS.md) · [实机记录](NATIVE_VALIDATION.md)

**只读模式** · MCP、CLI 和 Skill 共用最多 54 个经核对的读取工具。服务端在发现和调用时分别检查权限。默认拒绝未分类工具、编辑、预览、批处理、播放控制和订阅，重连或传入 `--write` 均不能授权。

| 入口 | 适合的任务 | 从这里开始 |
| --- | --- | --- |
| MCP | 让助手调用当前启用的工具 | `uv run --no-sync python scripts/agent.py` 输出本机配置 |
| CLI | 在脚本中执行只读查询 | `ableton-live-mcp list` 和 `describe TOOL` |
| [Agent Skill](.agents/skills/huaidj-ableton-live-mcp/SKILL.md) | 让 Agent 根据工具清单选择合适的操作 | [按权限查看工具](.agents/skills/huaidj-ableton-live-mcp/references/tools.md) |

内部保留 175 个工具定义。项目基于 [wstierhout/ableton-live-mcp](https://github.com/wstierhout/ableton-live-mcp)，使用 Python Remote Script 和可选的 Max for Live 设备访问 [Live 对象模型](https://docs.cycling74.com/apiref/lom/)。

## 先做一次离线查询

在本分支目录中使用 uv 和 Python 3.10 以上版本。连接客户端前确认目录返回的 `profile` 为 `read-only`。历史版本没有此限制。

```sh
uv sync --frozen --no-editable
uv run --no-sync ableton-live-mcp catalog
uv run --no-sync ableton-live-mcp call lom_describe --args '{"object_type":"Song","member":"tempo"}'
uv run --no-sync python scripts/agent.py
```

目录列出当前可用的读取工具。下一条查询返回 Song 的 tempo 定义，无需启动 Live。最后一条打印本机 MCP 配置。使用项目内 Skill 的客户端会在 `.agents/skills` 中发现它。需要复制到 Codex 的个人目录时，运行 `uv run --no-sync python scripts/agent.py --skills-dir ~/.codex/skills`。已有同名 Skill 会保留。

Windows、Intel Mac 和 Apple Silicon Mac 可连接本机 Live。Linux 和[云端开发容器](.devcontainer/devcontainer.json)可运行 Agent、离线查询和模拟测试。[四平台检查](.github/workflows/agent-interfaces.yml)从 wheel 启动 MCP 并比对三端工具。历史 Windows Live 12.4.16 的[逐项实机记录](api/native_evidence.csv)单独保留。

## 连接本机 Live

```sh
uv run --no-sync ableton-live-mcp install
```

1. 如果移动过用户库，在 `install` 和 `doctor` 后面都加上 `--user-library` 和用户库的完整绝对路径。已有不同版本时，先检查再选择是否使用 `--replace`。安装器会保留被替换文件的恢复副本。
2. 保存手头工作后重启 Live。打开「设置 → Tempo & MIDI → MIDI」，在空闲的控制界面栏选择 **AbletonMCP**，输入和输出都选 **None**。
3. 打开一个独立测试工程，运行下面两条命令。第一条核对安装文件和运行版本，第二条读取实际速度、播放状态和轨道数量。

```sh
uv run --no-sync ableton-live-mcp doctor --json
uv run --no-sync ableton-live-mcp call get_session_info
```

**已经在用 [AgentBridge](https://github.com/huaidj/live-agent-bridge)？** Windows 上兼容的 1.0.0 版本可选用[共用宿主方案](integration/agentbridge/README.md)。共用时保留 AgentBridge，额外的控制界面留空。端口 9877 只能由一套服务占用。

### 需要 Max 后端时

运行 `uv run --no-sync ableton-live-mcp install-max`。保持生成的六个文件在同一目录，从用户库的 `Presets/MIDI Effects/LOM API Bridge` 把一个 `LOM_API_Bridge.amxd` 放到目标工程的 MIDI 轨上。需要 Max for Live。若已安装别的版本，用 `--destination` 指向独立目录，再加载那个目录里的设备。同一时间只能有一个实例监听 9878。[设备与通信说明](max_bridge/README.md)

## 接入 Agent

把示例路径换成本分支生成的可执行文件绝对路径。无参数启动时提供 MCP 标准输入输出服务。macOS 的可执行文件位于 `.venv/bin/`。

```json
{
  "mcpServers": {
    "AbletonMCP": {
      "command": "D:/MusicTools/ableton-live-mcp/.venv/Scripts/ableton-live-mcp.exe",
      "args": []
    }
  }
}
```

更新服务后重启对应的 MCP 客户端。若只需要部分工具，可将客户端环境变量 `ABLETON_TOOLSETS` 设成 `session,tracks,clips,lom` 等分组。分析已保存的文件时可以关闭 Live。

**可直接复制给 Agent**

> 请连接 Ableton MCP，先调用 get_test_context 和 get_session_snapshot，告诉我工程速度、轨道名称和设备列表。只读取，不改变播放、选择或音乐内容。

## 命令行用法

以下示例在项目目录运行，适用于 PowerShell 7 和常见的 macOS 终端。遇到引号转义问题，可以通过 `--stdin` 传入 UTF-8 JSON。

```sh
uv run --no-sync ableton-live-mcp describe get_clip_snapshot
uv run --no-sync ableton-live-mcp call get_test_context
uv run --no-sync ableton-live-mcp call get_session_snapshot
uv run --no-sync ableton-live-mcp call lom_get --args '{"backend":"max","path":"live_set","object_type":"Song","member":"tempo"}'
```

| 命令 | 用途 |
|---|---|
| `list`、`describe TOOL` | 离线查询工具、参数和调用限制 |
| `call TOOL --args JSON` 或 `--stdin` | 单次只读请求 |
| `session` | 每行一个 JSON，输入结束或首次失败时退出 |
| 退出码 | 0 成功，2 请求无效或被拒绝，1 执行失败 |

连续会话的两行输入示例

```jsonl
{"id":1,"tool":"get_session_info","arguments":{}}
{"id":2,"tool":"lom_resolve","arguments":{"backend":"python","object_type":"Song","path":"live_set"}}
```

切换工程或选区后重新解析目标。`lom.members` 记录文档能力，实际可用操作见 `lom.enabledOperations` 和当前工具列表。

## 使用边界

- 第三方插件仅能控制 Live 已公开的参数。电表读数、音频文件测量和人工听感分别记录。硬件和听感未认证。
- 本机端口没有登录认证，只应监听回环地址。仅允许可信客户端连接。详见[安全说明](SECURITY.md)。

## 开发与复核

更新工具后重新安装，在检查前运行 `uv run --no-sync python scripts/agent.py --sync` 更新 Skill 索引。

```sh
uv sync --frozen --no-editable --extra dev --reinstall-package mcp-server-ableton-live
uv run --no-sync python scripts/agent.py --check
uv run --no-sync pytest -q
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync python scripts/audit_lom_coverage.py --check
node --test max_bridge/tests/runtime.test.js
```

[接口目录](api/full_lom_coverage.json) 包含 45 个类、588 个成员和 1,107 项操作。175 个内部定义含 9 个 LOM 网关，只读模式仅开放 describe、resolve、get 和 capabilities。配套桥版本为 `1.8.1+fullapi.2`，复现 CLI 版本请固定 Git 提交。本分支没有发布到 PyPI 或 MCP Registry。

感谢原作者 Siddharth Ahuja 和 Wouter Stierhout。项目采用 [MIT 许可证](LICENSE)。Ableton 和 Live 是 Ableton AG 的商标，本项目独立开发，未经 Ableton AG 官方背书。
