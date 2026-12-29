# Ableton Live · MCP, CLI and Agent Skill

**English** · [简体中文](README.zh-CN.md) · [Download the Agent build](https://github.com/huaidj/ableton-live-mcp/releases/tag/v1.8.1-fullapi.2-agent.1) · [Tool list](TOOLS.md) · [Live test results](NATIVE_VALIDATION.md)

> **Live 13 preview on this branch** · The release links below point to the stable build. For this preview, run `uv venv --python 3.12` and `uv pip install .` from this checkout. Keep its Remote Script and Max files together in an isolated test library. Live 13 host testing is pending.
>
> Inspect `clip_kind` and `notes_supported` before editing. The [Live 13 notes](https://www.ableton.com/en/release-notes/live-13-beta/) document `midi_clip_type`. The provisional values 0 for piano roll and 1 for step sequencer follow a [community implementation](https://github.com/ahujasid/ableton-mcp/blob/main/MCP_Server/server.py). Step sequences and unknown types block note operations. Earlier hosts can use legacy MIDI when the property is absent.
>
> The compact Max panel shows the listener port and client count. Keep all seven device files together. The panel still needs a Live host check.

Ask an agent for the tempo, tracks and devices in a Live Set, or inspect saved projects from a terminal. Once connected, you can edit MIDI, automation and device parameters. Use a copy of the Set for first writes.

| Interface | Use it for | Start here |
| --- | --- | --- |
| MCP | Give a local assistant access to the enabled tools | `uv run --no-sync python scripts/agent.py` prints the host config |
| CLI | Query, preview and verify from scripts | `ableton-live-mcp list` and `describe TOOL` |
| [Agent Skill](.agents/skills/huaidj-ableton-live-mcp/SKILL.md) | Choose operations and check write permissions | [Tools by policy](.agents/skills/huaidj-ableton-live-mcp/references/tools.md) |

The full registry has 175 tools. The CLI permits 172, with safeguards for save and undo history. This HuaiDJ branch builds on [wstierhout/ableton-live-mcp](https://github.com/wstierhout/ableton-live-mcp). It uses a Python Remote Script and an optional Max for Live device to access the [Live Object Model](https://docs.cycling74.com/apiref/lom/).

## Try an offline query

Use Git, [uv](https://docs.astral.sh/uv/) and Python 3.10 or newer. The tag below pins the HuaiDJ build. The PyPI package belongs to the upstream project.

```sh
git clone --branch v1.8.1-fullapi.2-agent.1 --depth 1 https://github.com/huaidj/ableton-live-mcp.git
cd ableton-live-mcp
uv sync --frozen --no-editable
uv run --no-sync ableton-live-mcp call lom_describe --args '{"object_type":"Song","member":"tempo"}'
uv run --no-sync python scripts/agent.py
```

The first query returns the definition of Song.tempo with Live closed. The last command prints MCP settings for this computer. Hosts with repository Skill discovery use `.agents/skills`. To copy the Skill into a personal Codex folder, run `uv run --no-sync python scripts/agent.py --skills-dir ~/.codex/skills`. Existing Skills are preserved.

Connect to local Live on Windows, Intel Macs or Apple silicon Macs. Linux and the [cloud development container](.devcontainer/devcontainer.json) support agent tools, offline queries and simulations. The [four-platform workflow](.github/workflows/agent-interfaces.yml) boots MCP from a wheel and checks all three interfaces. The [native evidence](api/native_evidence.csv) records earlier tests on Windows with Live 12.4.16.

## Connect to Live locally

```sh
uv run --no-sync ableton-live-mcp install
```

1. If Live uses a custom library, pass `--user-library` and its full absolute directory to both `install` and `doctor`. Review any existing version before using `--replace`. The installer keeps recovery copies.
2. After saving your work, restart Live. In **Settings → Tempo & MIDI → MIDI**, select **AbletonMCP** in a free Control Surface row. Set Input and Output to **None**.
3. Open a test Set, then run the two checks below. A successful doctor checks the installed files and running version. The second command reads actual transport and track counts.

```sh
uv run --no-sync ableton-live-mcp doctor --json
uv run --no-sync ableton-live-mcp call get_session_info
```

Already using [AgentBridge](https://github.com/huaidj/live-agent-bridge)? An [optional Windows co-host](integration/agentbridge/README.md) can run the Python handlers under a compatible AgentBridge 1.0.0. Choose one owner for port 9877. When co-hosting, leave the additional control surface unassigned.

### Optional Max backend

Run `uv run --no-sync ableton-live-mcp install-max`. Keep the seven companion files together. Load **one** `LOM_API_Bridge.amxd` from User Library → Presets → MIDI Effects → LOM API Bridge on a MIDI track in the target Set. This needs Max for Live. If another version is installed, use `--destination` with an unused directory and load that exact copy. Only one instance can own port 9878. [Device and protocol](max_bridge/README.md)

## Connect an agent

Use the absolute executable from this checkout. Running it **without arguments** starts the MCP stdio server. This example uses a Windows path. On macOS use the executable in `.venv/bin/`.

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

Restart the client after updating the server. To narrow the tool list, set the client environment variable `ABLETON_TOOLSETS` to a comma-separated list such as `session,tracks,clips,lom`. Saved-file analysis works with Live closed.

**First prompt to try**

> Use the Ableton MCP to read get_test_context and get_session_snapshot. Tell me the tempo, track names and devices. Leave playback, selection and musical content unchanged.

## Use the CLI

Run these from the checkout. JSON examples work in PowerShell 7 and POSIX shells. Use `--stdin` for file input or shell quoting problems.

```sh
uv run --no-sync ableton-live-mcp describe get_clip_snapshot
uv run --no-sync ableton-live-mcp call get_test_context
uv run --no-sync ableton-live-mcp call get_session_snapshot
uv run --no-sync ableton-live-mcp call lom_get --args '{"backend":"max","path":"live_set","object_type":"Song","member":"tempo"}'
```

For a write, first verify that track 0 is a MIDI track and slot 0 is empty in a throwaway Set. The grid command **replaces notes** in an occupied slot. Indices start at zero. Musical positions use beats.

```sh
uv run --no-sync ableton-live-mcp call get_track_info --args '{"track_index":0}'
uv run --no-sync ableton-live-mcp call write_drum_grid --write --args '{"track_index":0,"clip_index":0,"grid":"kick: X...X...X...X...\nsnare: ....x.......x..."}'
uv run --no-sync ableton-live-mcp call get_clip_snapshot --args '{"track_index":0,"clip_index":0}'
```

| Mode | Behavior |
|---|---|
| `list` / `describe TOOL` | Inspect the enabled names, JSON Schema and CLI policy offline. |
| `call TOOL --args JSON` or `--stdin` | One request. Commands that change Live require `--write`. For preview tools also pass `"dry_run":false` to apply. |
| `session` / `session --write` | One JSON object per line. Keep the process open for subscriptions. Stops on EOF or first failure. |
| Exit status | 0 success, 2 invalid or blocked request, 1 execution failure. Check the returned fields and read back state. |

Example input for `session`

```jsonl
{"id":1,"tool":"get_session_info","arguments":{}}
{"id":2,"tool":"lom_resolve","arguments":{"backend":"python","object_type":"Song","path":"live_set"}}
```

Use the returned `target.identity` as `expected_identity` on the same backend. For observations send `lom_observe`, then `lom_poll` and `lom_unobserve` with the returned subscription ID in that process. Resolve again after a Set change or reload. A timeout can follow an applied edit. Inspect the result before issuing another command.

## Operating limits

- The CLI blocks `save_set`, `undo` and `redo`. The Windows save fallback can send a shortcut. Remote undo history can be unsafe. Save manually and use `verify_saved_set` for file verification.
- `record_section` uses real-time playback. Stop Live, disable loop and punch, disarm every track and use a unique internal source or Resampling. It moves both transport positions and records a short tail. Inspect the returned boundaries. Live may lock the WAV while the clip is retained.
- Only exposed plug-in parameters are available. Meter values, file samples and listening tests measure different things. No hardware or listening certification is claimed.
- Keep the unauthenticated local ports on loopback. Trust the MCP client as you would a local editor. [Security notes](SECURITY.md)

## Development

After changing tools, reinstall the checkout and run `uv run --no-sync python scripts/agent.py --sync` to update the Skill index before checking it.

```sh
uv sync --frozen --no-editable --extra dev
uv run --no-sync python scripts/agent.py --check
uv run --no-sync pytest -q
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync python scripts/audit_lom_coverage.py --check
node --test max_bridge/tests/runtime.test.js
```

The pinned [catalogue](api/full_lom_coverage.json) describes 45 classes, 588 members and 1,107 operations. Nine generic LOM tools expose this API within the 175-tool catalogue. `1.8.1+fullapi.2` identifies the paired bridge protocol build. Pin a Git commit for the CLI revision. No PyPI or MCP Registry release of this fork is implied.

Based on work by Siddharth Ahuja and Wouter Stierhout. [MIT license](LICENSE). Ableton and Live are trademarks of Ableton AG. This independent project has no affiliation with or endorsement from Ableton AG.
