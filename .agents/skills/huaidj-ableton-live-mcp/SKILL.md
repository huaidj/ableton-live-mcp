---
name: huaidj-ableton-live-mcp
description: Inspect Ableton Live state and discover read-only tools through the local MCP server or Python CLI.
---

See the [generated read index](references/tools.md) for all eligible reads.

Run `ableton-live-mcp catalog` offline and inspect its JSON `result`, or read
`ableton://catalog/v1` over MCP. Compare `version` and `contractVersion` with
the generated index. Require contract version 1, `profile` equal to `read-only`
and `writesAllowed` equal to false. Stop on any mismatch. Use only listed
tools with `cliPolicy` equal to `read` and their exact schemas. To export this
profile with group labels, run `python scripts/export_tool_catalog.py --output catalog.json`
from the repository. Toolsets may further narrow access. Recheck after reconnecting.

Check `lom.enabledOperations` before consulting `lom.members[objectType][member]`.
The latter records documented access only. Only get is enabled for member access.
Do not attempt writes, previews, subscriptions, batches, transport changes,
direct bridge requests or LOM function calls. The CLI rejects `--write`.
If asked for edits, explain that this profile permits inspection only.

For `get_session_snapshot`, a CLI failure (nonzero exit or `ok: false`) or MCP
`isError` means the Set state is unknown. Report a connection failure as such.
Do not substitute empty tracks. A successful snapshot with `track_count: 0`
and `tracks: []` describes zero regular tracks. Missing fields leave the state
unknown. Neither result changes permissions.

Report unsupported reads. An empty result grants no permission. Preserve scalar
zero, distinguish null and never target object ID 0. Resolve again after a Set,
selection or backend change. Read only files and Sets authorized by the user.

Live 12.4.17 is a validation target with a pinned 12.4.5 reference. No Live 13
capabilities are assumed. After a stable release, review member access and
schemas, rerun offline parity and obtain separate host acceptance.
