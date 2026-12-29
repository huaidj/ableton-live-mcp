---
name: huaidj-ableton-live-mcp
description: Inspect or edit Ableton Live Sets with HuaiDJ Full LOM, including MIDI, tracks and device parameters, or inspect saved ALS and ADG files offline. Use for AbletonMCP, Live 工程, 轨道 and Full LOM tasks.
---

# Ableton Live · Full LOM

Use the configured AbletonMCP tools first. For a terminal use the checkout's `.venv/bin/ableton-live-mcp` on macOS/Linux or `.venv\Scripts\ableton-live-mcp.exe` on Windows. If installed separately use the matching CLI from the agent config. The upstream PyPI executable can have the same name and lack Full LOM. Check that `describe lom_get` has a `backend` parameter.

- Run `list` for enabled tools and `describe TOOL` for the current input schema and CLI policy. The [generated index](references/tools.md) covers the complete checkout. A host can restrict discovery with `ABLETON_TOOLSETS`.
- Check a cloud or offline install with `call lom_describe --args '{"object_type":"Song","member":"tempo"}'`. Saved-file tools require a path available to that host. Keep Live sockets on loopback.
- On the Live computer read `get_session_info` and inspect the target with `get_session_snapshot` or `get_test_context`. Verify the Set, transport, recording and zero-based target indices before editing. Use `call get_session_info` for the same CLI read.
- For Max LiveAPI use `lom_get` with `{"backend":"max","object_type":"Song","path":"live_set","member":"tempo"}`. This requires a loaded LOM API Bridge. Resolve identities on the same backend and verify the expected value before a change.
- Use `call TOOL --stdin` for UTF-8 JSON. Keep observations in one `session` process using one `{"id":1,"tool":"get_session_info","arguments":{}}` per line. Check both the outer response and the tool result.
- Confirm the requested scope and preserve originals. Preview supported operations with `dry_run=true`. Only apply authorized changes, using `--write` in the CLI and explicitly clearing dry-run where required. Verify with a fresh read. Stop on partial or uncertain writes and inspect before further action. Never replay an uncertain operation through the other backend.
