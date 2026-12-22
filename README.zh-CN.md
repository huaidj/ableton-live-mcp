# Ableton Live MCP 与命令行工具 · Full LOM

[English](README.md) · [175 个工具](TOOLS.md) · [实机验收](NATIVE_VALIDATION.md) · [同类项目](RELATED_PROJECTS.md) · [许可证](LICENSE)

让 AI 读取工程、写鼓点、按音符 ID 微调节奏、绘制自动化，或者把工程内某条轨道录成 WAV。支持 MCP 的 Agent 可以直接连接，脚本也能通过命令行调用同一套工具。

这是 HuaiDJ 基于 [wstierhout/ableton-live-mcp](https://github.com/wstierhout/ableton-live-mcp) 开发的独立分支。Live 端使用 **Python MIDI Remote Script**，可选配 **Max for Live LiveAPI** 设备。两条路径都能访问 [Live 对象模型（LOM）](https://docs.cycling74.com/apiref/lom/)。Ableton 另有一套运行 JavaScript 扩展的 [Extensions SDK](https://www.ableton.com/en/live/extensions/)，本分支没有使用那套 SDK。

在 Windows 版 Live 12.4.16 Suite 上做过实机验证。命令行可查询 175 个工具，其中 172 个允许通过单次调用或连续会话执行。不同设备、工程和硬件的能力各有差异，详见[逐项记录](api/native_evidence.csv)。

## 安装

准备 Git、[uv](https://docs.astral.sh/uv/) 和 Python 3.10 以上版本。请从本分支安装。PyPI 上的同名包属于上游，功能会有区别。

```sh
git clone --branch feat/full-lom-api --single-branch https://github.com/huaidj/ableton-live-mcp.git
cd ableton-live-mcp
uv sync --frozen
uv run --frozen ableton-live-mcp list
uv run --frozen ableton-live-mcp install
```

1. 如果移动过用户库，在 `install` 和 `doctor` 后面都加上 `--user-library` 和用户库的完整绝对路径。已有不同版本时，先检查再选择是否使用 `--replace`。安装器会保留被替换文件的恢复副本。
2. 保存手头工作后重启 Live。打开「设置 → Tempo & MIDI → MIDI」，在空闲的控制界面栏选择 **AbletonMCP**，输入和输出都选 **None**。
3. 打开一个独立测试工程，运行下面两条命令。第一条核对安装文件和运行版本，第二条读取实际速度、播放状态和轨道数量。

```sh
uv run --frozen ableton-live-mcp doctor --json
uv run --frozen ableton-live-mcp call get_session_info
```

**已经在用 [AgentBridge](https://github.com/huaidj/live-agent-bridge)？** Windows 上兼容的 1.0.0 版本可选用[共用宿主方案](integration/agentbridge/README.md)。共用时保留 AgentBridge，额外的控制界面留空。端口 9877 只能由一套服务占用。

### 需要 Max 后端时

运行 `uv run --frozen ableton-live-mcp install-max`。保持生成的六个文件在同一目录，从用户库的 `Presets/MIDI Effects/LOM API Bridge` 把一个 `LOM_API_Bridge.amxd` 放到目标工程的 MIDI 轨上。需要 Max for Live。若已安装别的版本，用 `--destination` 指向独立目录，再加载那个目录里的设备。同一时间只能有一个实例监听 9878。[设备与通信说明](max_bridge/README.md)

## 接入 Agent

把示例路径换成本分支生成的可执行文件绝对路径。无参数启动时提供 MCP 标准输入输出服务。macOS 的可执行文件位于 `.venv/bin/`。

```json
{
  "mcpServers": {
    "ableton": {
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
uv run --frozen ableton-live-mcp describe get_clip_snapshot
uv run --frozen ableton-live-mcp call get_test_context
uv run --frozen ableton-live-mcp call get_session_snapshot
uv run --frozen ableton-live-mcp call lom_get --args '{"backend":"max","path":"live_set","object_type":"Song","member":"tempo"}'
```

下面的例子会写入鼓点。请在独立工程里确认第 1 轨是 MIDI 轨且第 1 个槽位为空。**已有音符会被替换**。轨道、场景和设备编号从 0 开始，音乐位置以拍为单位。

```sh
uv run --frozen ableton-live-mcp call get_track_info --args '{"track_index":0}'
uv run --frozen ableton-live-mcp call write_drum_grid --write --args '{"track_index":0,"clip_index":0,"grid":"kick: X...X...X...X...\nsnare: ....x.......x..."}'
uv run --frozen ableton-live-mcp call get_clip_snapshot --args '{"track_index":0,"clip_index":0}'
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

```sh
uv sync --frozen --extra dev
uv run --frozen --extra dev pytest -q
uv run --frozen --extra dev ruff check .
uv run --frozen --extra dev ruff format --check .
uv run --frozen python scripts/audit_lom_coverage.py --check
node --test max_bridge/tests/runtime.test.js
```

[接口目录](api/full_lom_coverage.json) 包含 45 个类、588 个成员和 1,107 项操作。175 个工具中有 9 个通用 LOM 工具负责这些接口。配套桥版本为 `1.8.1+fullapi.2`，复现 CLI 版本请固定 Git 提交。本分支没有发布到 PyPI 或 MCP Registry。

感谢原作者 Siddharth Ahuja 和 Wouter Stierhout。项目采用 [MIT 许可证](LICENSE)。Ableton 和 Live 是 Ableton AG 的商标，本项目独立开发，未经 Ableton AG 官方背书。
