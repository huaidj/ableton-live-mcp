# Optional AgentBridge co-host for Windows

Use this source-checkout helper if you already run [AgentBridge 1.0.0](https://github.com/huaidj/live-agent-bridge) and want both Python listeners on one Live control surface. For a standalone installation use the [main setup](../../README.md).

## Before you start

1. Install both Remote Scripts in the same User Library. Use the AbletonMCP payload from this checkout (Full LOM `1.8.1+fullapi.2`). Keep only **AgentBridge** selected for these two scripts in Live. Leave its input and output set to None.
2. Save your work and quit Live. Run the following commands from the repository root with Python 3.10 or newer. Replace the example path with your actual User Library directory.

```powershell
$library = 'D:\Music\Ableton\User Library'
python integration/agentbridge/deploy.py --user-library $library
python integration/agentbridge/deploy.py --user-library $library --apply
```

The first command inspects the files. The second saves the original AgentBridge `core.py` as `core.py.pre-fullapi2.bak`, adds `fullapi_host.py` and updates the start/stop hooks. Keep the backup until you restore the original. The helper checks all four AbletonMCP files against this checkout and accepts the original AgentBridge core only at SHA-256 `d7fc014b46560ddd5418b71c2a7b8cffaee111e632f95ef00ea5dc4f200e9867`. Stop if a file differs. An upgrade or earlier manual patch may need separate recovery.

3. Start Live with a disposable Set. Run `ableton-live-mcp doctor --json` and `live-agent-bridge doctor`. Confirm both tools read the expected Set before editing. The installer itself never starts or reloads Live.

## Limits and rollback

AgentBridge keeps its own listener (default 9890). The co-host dispatches Full LOM commands through AgentBridge's main-thread queue and binds exclusively to IPv4 loopback on port 9877. Use a trusted local computer. Keep these unauthenticated ports private. Do not also select AbletonMCP as a separate control surface. A Max backend still requires a [separate device](../../max_bridge/README.md). Use a single instance for port 9878 and keep other companion versions in separate folders.

The adapter was exercised with Live 12.4.16 on Windows in a running host. The helper's file installation and restoration were tested on copies. Cold startup and other host versions still need verification. Reinstalling AgentBridge may overwrite the hooks.

To remove the hooks, quit Live and run the following command in the same checkout.

```powershell
python integration/agentbridge/deploy.py --user-library $library --restore
```

Restoration checks the backup, restores the original core and removes the matching adapter. It preserves the backup and both original Remote Scripts. It refuses to overwrite edited files. Retain any differing files for review.
