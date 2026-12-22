# Live 12.4.16 validation · 实机验收

[English](#english) · [中文](#中文) · [175 tools](TOOLS.md) · [1,107 evidence rows](api/native_evidence.csv) · [Offline routing audit](api/full_lom_coverage.json)

## English

**Partial native validation.** Windows, Live 12.4.16 Suite, paired Full LOM bridge 1.8.1+fullapi.2. The run used a disposable Set, the Python handlers co-hosted by AgentBridge 1.0.0 and a separate instance of the Max companion. The catalogue is pinned to documentation for Live 12.4.5. Raw traces and Sets remain private. These results combine multiple probes and include fixes made during the run.

| Evidence | Result | What the test established |
|---|---:|---|
| Tool discovery | 175/175 | The default MCP server and CLI exposed the same names. |
| Tool requests | 173/175 | Includes offline analysis, dry runs, refusals and failed requests. No native undo or redo. |
| Object resolution | 44/45 | At least one backend resolved a target. The tuning system was absent. |
| Get | 414/422 | A backend returned OK. Python covered 395 and Max 412, with overlap. A valid null is possible. |
| Observe | 304/313 | Subscription and unsubscription returned OK. Only tempo had a controlled event and callback check. |
| Set | 203/209 | Includes 194 same-value responses, typed previews and two directly logged successful setters. |
| Call | 150/163 | 33 returned OK after invocation. The remaining 117 only reached preview. |

The CSV keys use the declaring class. Evidence labels can overlap. A high-level tool can mutate a value without issuing a generic `lom_set`. The CSV counts direct gateway evidence only. An unverified row may represent missing hardware, a missing fixture, an unsupported member or a deliberately unexecuted operation. It is unsafe to convert the table to a single pass rate.

### Findings and fixes

- Both backends passed tempo preview, write, event delivery, polling, restoration and stale-identity checks. The command-line session also delivered real callbacks and restored tempo. A listener on a track without a rack initially returned a partial detach. The Python client now checks the target before registering. A rack and a non-rack were rechecked. The earlier native listener's final release was not independently established.
- MIDI tests checked note identity, timing and inverse readback. Max returned 0.7820000312187813 beats for 0.782, within one single-precision step. Python returned the original fingerprint after restoration. Twelve generators or grid writers changed note content. A fixture without recent MIDI exposed a misleading success response. The updated tool rejects an unavailable capture buffer.
- EQ Eight automation read back 1 at beats 0, 0.01, 1 and 3.5, then 0 at 4.5 and 7.5. Clearing the envelope returned it to absent. DeviceIO readings used an actual Max MIDI input bus. The Max backend read all five properties. For routing previews use the inner dictionary with a string identifier. Actual routing edits were checked separately using display names.
- Moving only the playhead to beat 240 left Live’s start marker at 48. The recorder now checks both positions, routing, monitoring and armed tracks. A separate dry 440 Hz tone recorded from beat 288 decoded as stereo 44.1 kHz, 24-bit, with 440 Hz measured over the central 0.6 seconds. Requested end beat 290, actual end about 290.914. Temporary track removal was verified. An earlier retained clip had a meter signal but the WAV was locked. A processed take was deliberately excluded from the frequency check.
- Arrangement and Session launch, internal MIDI recording, scenes, routing, sends, track and return creation, sample replacement, rack chains, a short three-track recipe and subsequent state reads were exercised. Plug-in editor control was previewed only. Link stayed off. Audio meters and decoded samples do not establish listening quality.

### Open items

No native save/reopen, cold launch, external hardware, external synchronization, live MPE preservation or listening acceptance. The test Set lacked a foldable group, a tuning system, a suitable controller and a banked Max device for some checks. The Wavetable target-name signature remains unverified. Avoid remote undo/redo and unsafe bank operations. The fork has not been validated on macOS or on other editions. The older Live 12.4.1 run also rejected clearing a groove by zero-ID reference. Do not assume a nullable schema guarantees host acceptance.

## 中文

**实机验收部分通过。** 环境为 Windows 和 Live 12.4.16 Suite。Python 命令由 AgentBridge 1.0.0 共用宿主加载，另在独立测试工程加载一个 Max 设备。两端配套版本为 1.8.1+fullapi.2。目录以 Live 12.4.5 的接口文档为基准。原始工程与日志不公开，表中汇总了多轮实测和修复后的复核结果。

| 项目 | 结果 | 证据含义 |
|---|---:|---|
| 工具发现 | 175/175 | MCP 与命令行默认工具名称一致 |
| 实际发出工具请求 | 173/175 | 含离线分析、预览、拒绝和失败。未实机调用撤销和重做 |
| 对象解析 | 44/45 | 至少一个后端取得目标。缺少调律系统 |
| 读取 | 414/422 | Python 395 项，Max 412 项，去重后 414 项。合法返回值可能为空 |
| 订阅 | 304/313 | 注册和解除返回成功。只有速度做了受控变化和事件回读 |
| 设置 | 203/209 | 含 194 项同值检查、参数预览和两项直接记录的成功写入 |
| 方法调用 | 150/163 | 33 项实际调用返回成功，另外 117 项只完成预览 |

CSV 按成员的声明类统计。同一行可有多种证据。专用工具执行的修改可能不经过通用接口，因此表中只计算直接的 LOM 调用。未验证的原因可能是缺少设备、缺少测试条件、宿主不支持或有意避开危险操作。各项不能相加作为总通过率。

### 发现与修复

- 两个后端均验证速度预览、写入、回调、轮询、还原和旧身份拒绝。命令行连续会话也实测收到事件。没有 Rack 的轨道曾返回监听器解除不完整。现已增加订阅前检查，并在有、无 Rack 的轨道上复核。早期出错的监听器是否最终释放，缺少独立证据。
- MIDI 验证包括音符 ID、时间和反向修改后的回读。Max 的微小时间误差在单精度一个步长内，Python 还原后指纹相同。12 项生成或鼓点写入均回读到音符变化。没有近期 MIDI 时，旧版曾返回误导性的成功提示，修复后会拒绝空缓冲区。
- EQ Eight 包络在第 0、0.01、1、3.5 拍读到 1，在第 4.5、7.5 拍读到 0，清除后确认包络消失。通过真实 Max MIDI 输入总线读到 DeviceIO 的五项属性。路由预览使用内层字典，编号转为字符串。实际路由切换另用显示名称验证。
- 实测发现播放头移到第 240 拍时，录音起点仍可能在第 48 拍。已增加两个位置、输入路由、监听和待命轨检查。独立干声从第 288 拍开始录制，文件为 44.1 kHz、24 位、双声道，中央 0.6 秒测到 440 Hz，与输入相同。要求结束在第 290 拍，实际约为 290.914 拍。临时轨已验证移除。早先保留的片段能读到电平，但 WAV 被 Live 锁定。带效果器的一次录音未用于干声频率验收。
- 已检查编曲和 Session 触发、内部 MIDI 录制、场景、路由、发送量、普通轨和返回轨、替换采样、Rack 内设备及三轨生成。插件窗口只做预览，Link 始终关闭。电表和解码结果不能代替听感验收。

### 尚未完成

未验收保存重开、冷启动、外部硬件、外部同步、实机 MPE 表情保留和人工听感。当前工程缺少可折叠组轨、调律系统、适配的控制器和带参数库的 Max 设备。Wavetable 调制目标名称的方法签名仍需核对。避免通过桥接执行撤销、重做或危险的设备参数库操作。尚未验证 macOS 或其他版本。早期 Live 12.4.1 也曾拒绝通过零 ID 清除 Groove 引用。
