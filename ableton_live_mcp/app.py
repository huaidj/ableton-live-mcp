"""FastMCP application instance and server lifecycle."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import anyio.to_thread
from mcp.server.fastmcp import FastMCP

from .catalog import READ_TOOLS, allowed
from .connection import disconnect_ableton


class ReadOnlyMCP(FastMCP):
    """Keep full definitions for offline audits. Never expose a writable profile."""

    async def registered_definitions(self):
        """Internal inventory, intentionally absent from MCP tools and resources."""
        return await super().list_tools()

    async def list_tools(self):
        return [tool for tool in await self.registered_definitions() if allowed(tool)]

    async def call_tool(self, name, arguments):
        # Direct calls need not be preceded by tools/list. Check before dispatch.
        if name not in READ_TOOLS or not any(
            item.name == name and allowed(item) for item in await self.registered_definitions()
        ):
            raise PermissionError("read-only profile: tool denied")
        return await super().call_tool(name, arguments)


@asynccontextmanager
async def server_lifespan(server: FastMCP) -> AsyncIterator[dict[str, Any]]:
    """Connect lazily so discovery and rejected calls never touch the bridge."""
    try:
        yield {}
    finally:
        from .lom_backend import cleanup

        await anyio.to_thread.run_sync(cleanup)
        disconnect_ableton()


INSTRUCTIONS = """Read-only profile. Only tools listed for this session are available.
Never attempt edits, LOM function calls, subscriptions, batches or transport changes. Empty
results grant no permission. Resolve targets again after a Set or selection change.
Offline .als tools work with Live closed.

Conventions:

- ALL indices are 0-based: track_index, clip_index (session slot), scene_index,
  return_index (0 = Return A), device_index (position in the track's chain).
- Times, lengths, and positions are in BEATS (quarter notes), floats allowed.
- Volume faders are Live's normalized 0.0-1.0 range where 0.85 = 0 dB unity.
  Device parameters use each parameter's native range - call get_device_parameters
  to read min/max/display values.
- MIDI notes: pitch 0-127 (60 = C3 in Live's naming), velocity 1-127,
  start_time/duration in beats relative to clip start.
"""


mcp = ReadOnlyMCP("Ableton Live MCP Server", lifespan=server_lifespan, instructions=INSTRUCTIONS)


@mcp.resource("ableton://catalog/v1", mime_type="application/json")
async def interface_catalog() -> str:
    """Enabled tools, CLI guard policies and documented LOM permissions."""
    import json

    from .catalog import contract

    return json.dumps(contract(await mcp.list_tools()), allow_nan=False)
