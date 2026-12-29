# Ableton Live · MCP、CLI 与 Skill

[English](README.md) · **简体中文** · [下载 Agent 版](https://github.com/huaidj/ableton-live-mcp/releases/tag/v1.8.1-fullapi.2-agent.1) · [工具清单](TOOLS.md) · [实机记录](NATIVE_VALIDATION.md)

> **当前分支是 Live 13 预览版** · 下方下载链接指向稳定版。要测试本分支，在源码目录运行 `uv venv --python 3.12` 和 `uv pip install .`，在独立测试库中配套使用同一版本的远程脚本与 Max 文件。Live 13 实机验证待完成。
>
> 编辑前检查 `clip_kind` 和 `notes_supported`。[Live 13 更新说明](https://www.ableton.com/en/release-notes/live-13-beta/)列出了 `midi_clip_type`。编号暂参考[社区实现](https://github.com/ahujasid/ableton-mcp/blob/main/MCP_Server/server.py)，0 为钢琴卷帘，1 为步进音序。步进片段和未知类型会阻止音符操作。旧版 Live 缺少此属性时沿用原有 MIDI 接口。
>
> 新版 Max 面板显示本机端口和连接数。请保留同一版本的七个文件。面板仍待 Live 实机验收。

用一句话查看当前 Live 工程的速度、轨道和设备，或在终端批量检查已保存的工程。接入后可以编辑 MIDI、自动化和设备参数。首次写入请用工程副本。

| 入口 | 适合的任务 | 从这里开始 |
| --- | --- | --- |
| MCP | 让助手调用当前启用的工具 | `uv run --no-sync python scripts/agent.py` 输出本机配置 |
| CLI | 在脚本中执行查询、预览和回读 | `ableton-live-mcp list` 和 `describe TOOL` |
| [Agent Skill](.agents/skills/huaidj-ableton-live-mcp/SKILL.md) | 让 Agent 根据工具清单选择合适的操作 | [按权限查看工具](.agents/skills/huaidj-ableton-live-mcp/references/tools.md) |

完整目录有 175 个工具。CLI 可执行其中 172 个，保留保存与撤销保护。项目基于 [wstierhout/ableton-live-mcp](https://github.com/wstierhout/ableton-live-mcp)，使用 Python Remote Script 和可选的 Max for Live 设备访问 [Live 对象模型](https://docs.cycling74.com/apiref/lom/)。

## 先做一次离线查询

准备 Git、[uv](https://docs.astral.sh/uv/) 和 Python 3.10 或更高版本。使用下方固定版本获取 HuaiDJ 分支。PyPI 同名包属于上游。

```sh
git clone --branch v1.8.1-fullapi.2-agent.1 --depth 1 https://github.com/huaidj/ableton-live-mcp.git
cd ableton-live-mcp
uv sync --frozen --no-editable
uv run --no-sync ableton-live-mcp call lom_describe --args '{"object_type":"Song","member":"tempo"}'
uv run --no-sync python scripts/agent.py
```

第一条查询返回 Song 的 tempo 定义，无需启动 Live。最后一条打印本机 MCP 配置。使用项目内 Skill 的客户端会在 `.agents/skills` 中发现它。需要复制到 Codex 的个人目录时，运行 `uv run --no-sync python scripts/agent.py --skills-dir ~/.codex/skills`。已有同名 Skill 会保留。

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

运行 `uv run --no-sync ableton-live-mcp install-max`。保持生成的七个文件在同一目录，从用户库的 `Presets/MIDI Effects/LOM API Bridge` 把一个 `LOM_API_Bridge.amxd` 放到目标工程的 MIDI 轨上。需要 Max for Live。若已安装别的版本，用 `--destination` 指向独立目录，再加载那个目录里的设备。同一时间只能有一个实例监听 9878。[设备与通信说明](max_bridge/README.md)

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

下面的例子会写入鼓点。请在独立工程里确认第 1 轨是 MIDI 轨且第 1 个槽位为空。**已有音符会被替换**。轨道、场景和设备编号从 0 开始，音乐位置以拍为单位。

```sh
uv run --no-sync ableton-live-mcp call get_track_info --args '{"track_index":0}'
uv run --no-sync ableton-live-mcp call write_drum_grid --write --args '{"track_index":0,"clip_index":0,"grid":"kick: X...X...X...X...\nsnare: ....x.......x..."}'
uv run --no-sync ableton-live-mcp call get_clip_snapshot --args '{"track_index":0,"clip_index":0}'
```

| 命令 | 用途 |
|---|---|
| `list`、`describe TOOL` | 离线查询工具、参数和调用限制 |
| `call TOOL --args JSON` 或 `--stdin` | 单次调用。写入需要 `--write`。支持预览的工具还需传入 `"dry_run":false` 才会执行修改 |
| `session`、`session --write` | 每行输入一个 JSON，按顺序返回。输入结束或首次失败时退出。订阅必须在同一个进程内完成 |
| 退出码 | 0 表示调用成功，2 表示参数错误或操作被拦截，1 表示执行失败。写入后仍需回读 |

连续会话的两行输入示例

```jsonl
{"id":1,"tool":"get_session_info","arguments":{}}
{"id":2,"tool":"lom_resolve","arguments":{"backend":"python","object_type":"Song","path":"live_set"}}
```

在同一后端把返回的 `target.identity` 传给 `expected_identity`。用 `lom_observe` 建立订阅后，在同一进程里用返回的订阅 ID 调用 `lom_poll` 和 `lom_unobserve`。切工程或重载后重新获取身份。超时后先检查实际结果，直接重发可能写入两次。

## 使用边界

- 命令行拦截 `save_set`、`undo` 和 `redo`。Windows 保存回退可能发送快捷键，远程撤销存在历史记录风险。手动保存后可用 `verify_saved_set` 核对文件。
- `record_section` 实时录制。先停止播放，关闭循环和打入打出，解除所有轨道的录音待命。使用名称唯一的内部音轨或 Resampling。工具会设置播放头与起点，录音末尾带少量余量，请检查返回的实际起止拍。保留录音片段时 Live 可能锁定文件。
- 第三方插件仅能控制 Live 已公开的参数。电表读数、音频文件测量和人工听感分别记录。硬件和听感未认证。
- 本机端口没有登录认证，只应监听回环地址。仅允许可信客户端连接。详见[安全说明](SECURITY.md)。

## 开发与复核

更新工具后重新安装，在检查前运行 `uv run --no-sync python scripts/agent.py --sync` 更新 Skill 索引。

```sh
uv sync --frozen --no-editable --extra dev
uv run --no-sync python scripts/agent.py --check
uv run --no-sync pytest -q
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync python scripts/audit_lom_coverage.py --check
node --test max_bridge/tests/runtime.test.js
```

[接口目录](api/full_lom_coverage.json) 包含 45 个类、588 个成员和 1,107 项操作。175 个工具中有 9 个通用 LOM 工具负责这些接口。配套桥版本为 `1.8.1+fullapi.2`，复现 CLI 版本请固定 Git 提交。本分支没有发布到 PyPI 或 MCP Registry。

感谢原作者 Siddharth Ahuja 和 Wouter Stierhout。项目采用 [MIT 许可证](LICENSE)。Ableton 和 Live 是 Ableton AG 的商标，本项目独立开发，未经 Ableton AG 官方背书。
