# Ableton Live integrations compared · Ableton Live 接入方式对照

[English](#english) · [中文](#中文)

## English

Which API actually edits a Live Set? In this repository, the [Python Remote Script](ableton_live_mcp/remote_script/__init__.py) schedules work on Live’s main thread. The [Max companion](max_bridge/max_lom_runtime.js) uses Cycling ’74’s [LiveAPI](https://docs.cycling74.com/apiref/js/liveapi/) to access the [Live Object Model](https://docs.cycling74.com/apiref/lom/). These are two separate routes to Live.

The [Ableton Extensions SDK](https://www.ableton.com/en/live/extensions) provides a JavaScript API for Live extensions. [Ableton Link](https://github.com/Ableton/link#readme) synchronizes musical timing across applications. The [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk#readme) exposes tools to clients through [FastMCP](ableton_live_mcp/app.py). An MCP connection alone tells you little about which Live objects a tool can edit.

The examples below come from source inspection. The links point to specific revisions of independent projects. We did not run these projects in Live or verify their compatibility.

### Extensions SDK

| Project | What the code does | Design lesson |
| --- | --- | --- |
| [Ableton MCP Extension](https://github.com/idx3d/ableton-mcp-extension) | The [SDK adapter][idx] reads tempo and tracks, then exposes typed operations such as `createMidiTrack()` and `createAudioTrack()`. | Keep host-specific types in one adapter so tools can use a simpler interface. |
| [Ableton SDK MCP](https://github.com/jasper-zheng/ableton-sdk-mcp) | The [extension][jasper-start] initializes the SDK and opens a local WebSocket. Its [audio handler][jasper-audio] checks the track type before calling `renderPreFxAudio()` for a beat range. | Label the signal path explicitly. Pre-effects audio and the master mix answer different questions. |
| [Loophole](https://github.com/OthmanAdi/loophole) | Its [tempo setter][loop] validates BPM, queues the assignment, then reads the song overview. | Return the state Live reports after an edit. Test undo behavior separately. |

### Max for Live and Python Remote Scripts

| Project | What the code does | Design lesson |
| --- | --- | --- |
| [Producer Pal](https://github.com/adamjmurray/producer-pal) | Its [LiveAPI factory][pal] treats the hosting device separately and checks that a cached target still exists before reuse. | Distinguish the device running the bridge from the musical object being edited. |
| [Ableton DJ MCP](https://github.com/gpulga/ableton-dj-mcp) | Its [object cache][dj] indexes handles by object ID and evicts handles with an empty path. | After a track moves or disappears, resolve the destination again before writing. |
| [Ableton MCP](https://github.com/ahujasid/ableton-mcp) | Its [Python control surface][remote] drains a command queue in `update_display()` and checks cancellation before continuing deferred work. | Keep socket I/O separate from Live operations. Recheck the target after a timeout. |

## 中文

判断一个项目用哪套接口，要看它在哪一层读写 Live 工程。本仓库的 [Python Remote Script](ableton_live_mcp/remote_script/__init__.py) 把操作调度到 Live 主线程。[Max 配套设备](max_bridge/max_lom_runtime.js) 通过 Cycling ’74 的 [LiveAPI](https://docs.cycling74.com/apiref/js/liveapi/) 访问 [Live 对象模型（LOM）](https://docs.cycling74.com/apiref/lom/)。

[Ableton Extensions SDK](https://www.ableton.com/en/live/extensions) 提供开发 Live 扩展的 JavaScript 接口。[Ableton Link](https://github.com/Ableton/link#readme) 负责跨应用同步节拍和速度。[MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk#readme) 通过 [FastMCP](ableton_live_mcp/app.py) 向客户端提供工具。要判断某个工具能否修改工程，还要检查 Live 端的具体实现。

下表依据独立项目的指定源码版本整理。我们没有在 Live 中运行这些外部项目，也没有验证它们的兼容性。

### 使用 Extensions SDK 的项目

| 项目 | 实现方式 | 可借鉴之处 |
| --- | --- | --- |
| [Ableton MCP Extension](https://github.com/idx3d/ableton-mcp-extension) | [SDK 适配器][idx] 读取速度和轨道，分别用 `createMidiTrack()` 和 `createAudioTrack()` 创建 MIDI 轨与音频轨。 | 把宿主相关的类型和操作集中在适配器里，简化工具接口。 |
| [Ableton SDK MCP](https://github.com/jasper-zheng/ableton-sdk-mcp) | [扩展入口][jasper-start] 初始化 SDK，并启动本地 WebSocket。[音频处理函数][jasper-audio] 确认目标是音频轨后，用 `renderPreFxAudio()` 按拍数范围渲染。 | 标明取音位置。检查效果器前的素材与检查总线混音需要不同的音频。 |
| [Loophole](https://github.com/OthmanAdi/loophole) | [速度设置函数][loop] 检查 BPM，将写入排队，完成后重新读取工程概况。 | 写入后返回 Live 的实际状态，撤销行为另行验收。 |

### 使用 Max for Live 或 Python Remote Script 的项目

| 项目 | 实现方式 | 可借鉴之处 |
| --- | --- | --- |
| [Producer Pal](https://github.com/adamjmurray/producer-pal) | [LiveAPI 对象管理代码][pal] 单独处理桥接设备，复用缓存前检查目标是否仍然存在。 | 区分运行桥接程序的设备和音乐编辑目标。 |
| [Ableton DJ MCP](https://github.com/gpulga/ableton-dj-mcp) | [对象缓存][dj] 按对象 ID 索引，发现路径为空时移除失效引用。 | 移动或删除轨道后，写入前重新定位目标。 |
| [Ableton MCP](https://github.com/ahujasid/ableton-mcp) | [Python 控制脚本][remote] 在 `update_display()` 处理队列，继续执行延后任务前检查取消状态。 | 网络收发与 Live 操作分开，超时后先回读目标。 |

[idx]: https://github.com/idx3d/ableton-mcp-extension/blob/37ec2cb0a3d3577d36d47110d6010f1d9acd8c62/src/adapters/sdk-1.0/sdk-adapter.ts#L142-L249
[jasper-start]: https://github.com/jasper-zheng/ableton-sdk-mcp/blob/f74fa5088cec3ff35b36cfab45b56caf93359de6/kernel/src/extension.ts#L29-L48
[jasper-audio]: https://github.com/jasper-zheng/ableton-sdk-mcp/blob/f74fa5088cec3ff35b36cfab45b56caf93359de6/kernel/src/handlers.ts#L48-L59
[loop]: https://github.com/OthmanAdi/loophole/blob/2c41fd7fd7e0bf074fa9dd61ee8d0eb9e8b9e761/packages/extension/src/adapter/live-bridge.ableton.ts#L316-L329
[pal]: https://github.com/adamjmurray/producer-pal/blob/cb5d81d127ac19abbe35de992ed2affdd5a3049a/src/live-api-adapter/live-api-build.ts#L154-L198
[dj]: https://github.com/gpulga/ableton-dj-mcp/blob/387792dc32d7059c0a0288a29afa0cdb9848da07/src/live-api-adapter/live-api-object-cache.ts#L66-L99
[remote]: https://github.com/ahujasid/ableton-mcp/blob/b13266a772236970ee9b8b7610cbaae58e11863f/AbletonMCP_Remote_Script/__init__.py#L713-L733
