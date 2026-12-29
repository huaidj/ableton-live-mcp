"""Use the installed stdio server with counted, in-process fake bridge endpoints."""

import asyncio
import json
import os
import shutil
import subprocess
import textwrap

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import ToolAnnotations

from ableton_live_mcp import tools  # noqa: F401
from ableton_live_mcp.app import ReadOnlyMCP, mcp
from ableton_live_mcp.catalog import READ_TOOLS


def test_annotations_cannot_authorize_new_tools_or_conflicting_metadata():
    server = ReadOnlyMCP("policy test")

    def unexpected():
        raise AssertionError("denied tool was dispatched")

    server.add_tool(unexpected, name="new_read", annotations=ToolAnnotations(readOnlyHint=True))
    server.add_tool(unexpected, name="get_session_info")
    server.add_tool(unexpected, name="lom_get", annotations=ToolAnnotations(readOnlyHint=False))
    server.add_tool(
        unexpected,
        name="lom_resolve",
        annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=True),
    )

    async def exercise():
        assert await server.list_tools() == []
        for item in await server.registered_definitions():
            try:
                await server.call_tool(item.name, {})
            except PermissionError:
                continue
            raise AssertionError(item.name)

    asyncio.run(exercise())


def test_stdio_zero_bridge_calls_and_reconnect(tmp_path):
    executable = shutil.which("ableton-live-mcp")
    assert executable
    log = tmp_path / "bridge.log"
    log.touch()
    # Install before the tool modules bind their imported connection factories.
    # Refuse real sockets as a backstop and verify instrumentation via a positive read.
    (tmp_path / "sitecustomize.py").write_text(
        textwrap.dedent("""
        import os, sys
        from pathlib import Path

        def record(event):
            with Path(os.environ["TEST_BRIDGE_LOG"]).open("a", encoding="utf-8") as stream:
                print(event, file=stream)

        def guard(event, args):
            if event == "socket.connect" and args[1] == ("127.0.0.1", 1):
                record("unexpected socket")
                raise RuntimeError("real connections disabled")
        sys.addaudithook(guard)

        from ableton_live_mcp import connection, max_connection

        class Fake:
            def send_command(self, name, *args, **kwargs):
                record(name)
                return {}
            def request(self, *args, **kwargs):
                record("max request")
                return {}

        def connect(*args, **kwargs):
            record("connect")
            return Fake()
        connection.get_ableton_connection = connect
        max_connection.get_max_connection = connect
    """),
        encoding="utf-8",
    )
    env = dict(
        os.environ,
        PYTHONPATH=str(tmp_path),
        TEST_BRIDGE_LOG=str(log),
        ABLETON_TOOLSETS="all",
        ABLETON_LOG_LEVEL="ERROR",
        ABLETON_HOST="127.0.0.1",
        ABLETON_PORT="1",
        ABLETON_MAX_PORT="1",
    )
    registered = {item.name for item in asyncio.run(mcp.registered_definitions())}
    denied = registered - READ_TOOLS
    assert len(denied) == 121
    expected = []

    def check():
        assert log.read_text(encoding="utf-8").splitlines() == expected

    async def reject(session, name, arguments):
        result = await session.call_tool(name, arguments)
        assert result.isError and "read-only profile" in result.content[0].text, name
        check()

    async def exercise():
        for cycle in range(2):
            params = StdioServerParameters(command=executable, env=env)
            async with stdio_client(params) as streams:
                async with ClientSession(*streams) as session:
                    await session.initialize()
                    # No prior list or client-side authorization is required to attempt a call.
                    await reject(session, "set_tempo", {"tempo": 122})
                    listed = (await session.list_tools()).tools
                    assert {t.name for t in listed} == READ_TOOLS
                    for name in sorted(denied | {"unknown_tool"}):
                        await reject(session, name, {})
                    await reject(
                        session,
                        "batch_commands",
                        {"commands": [{"type": "set_tempo", "params": {"tempo": 122}}]},
                    )
                    await reject(
                        session,
                        "lom_set",
                        {
                            "path": "live_set",
                            "object_type": "Song",
                            "member": "tempo",
                            "value": 122,
                            "backend": "max",
                            "expected_identity": "max:x:y",
                            "dry_run": False,
                        },
                    )
                    check()
                    result = await session.call_tool("get_session_info", {})
                    assert not result.isError and json.loads(result.content[0].text) == {}
                    expected.extend(["connect", "get_session_info"])
                    check()
                    await reject(session, "set_tempo", {"tempo": 122})
            check()
            print(
                f"stdio cycle {cycle + 1}: {len(denied)} hidden tools denied, "
                "0 bridge calls for denials, 1 empty read"
            )

    asyncio.run(asyncio.wait_for(exercise(), timeout=100))
    for args in (
        ["call", "set_tempo", "--args", '{"tempo":122}'],
        ["call", "set_tempo", "--write"],
        ["session", "--write"],
    ):
        proc = subprocess.run(
            [executable, *args], input=b"", capture_output=True, env=env, timeout=60
        )
        assert proc.returncode == 2 and not json.loads(proc.stdout)["ok"]
        check()
