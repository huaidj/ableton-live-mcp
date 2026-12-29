"""Test a packaged CLI, real MCP stdio and installed Skill outside the source tree."""

import asyncio
import json
import platform
import re
import subprocess
import sys
import textwrap
from importlib.metadata import version
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

ROOT = Path(__file__).resolve().parents[1]
OFFLINE = "lom_describe"
ARGUMENTS = {"object_type": "Song", "member": "tempo"}


MAX_READ = {**ARGUMENTS, "path": "live_set", "backend": "max"}


async def probe(config, env, workdir, catalog, capabilities):
    params = StdioServerParameters(**config, env=env, cwd=workdir)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = {t.name: t for t in (await session.list_tools()).tools}
            reply = await session.call_tool(OFFLINE, ARGUMENTS)
            assert not reply.isError
            info = await session.call_tool("describe_capabilities", {})
            assert not info.isError and json.loads(info.content[0].text) == capabilities
            if "MOCK_SNAPSHOT" in env:
                read = await session.call_tool("lom_get", MAX_READ)
                assert not read.isError
                assert json.loads(read.content[0].text) == json.loads(env["MOCK_MAX_REPLY"])
            snapshot = await session.call_tool("get_session_snapshot", {})
            denied = await session.call_tool("set_tempo", {"tempo": 120})
            assert denied.isError and "read-only profile" in denied.content[0].text
            resource = await session.read_resource("ableton://catalog/v1")
            assert json.loads(resource.contents[0].text) == catalog
            return tools, json.loads(reply.content[0].text), snapshot


def test_packaged_interfaces(tmp_path):
    env = get_default_environment()
    env.update(PYTHONUTF8="1", ABLETON_HOST="127.0.0.1", ABLETON_MAX_HOST="127.0.0.1")
    # Run the installed entry points without ever opening a bridge socket.
    (tmp_path / "sitecustomize.py").write_text(
        textwrap.dedent("""
        import json, os, sys
        def offline(event, args):
            if event == "socket.connect" and args[1] == ("127.0.0.1", 1):
                raise RuntimeError("unexpected socket")
        sys.addaudithook(offline)
        from ableton_live_mcp import connection, max_connection

        class Mock:
            def send_command(self, command):
                assert command == "get_session_snapshot"
                return json.loads(os.environ["MOCK_SNAPSHOT"])

        def connect():
            if "MOCK_SNAPSHOT" not in os.environ:
                raise connection.AbletonNotConnectedError("mock bridge unavailable")
            return Mock()

        class Max:
            def request(self, payload):
                assert payload["op"] == "get" and payload["object_type"] == "Song"
                assert payload["path"] == "live_set" and payload["member"] == "tempo"
                return json.loads(os.environ["MOCK_MAX_REPLY"])

        connection.get_ableton_connection = connect
        max_connection.get_max_connection = Max
    """),
        encoding="utf-8",
    )
    env["PYTHONPATH"] = str(tmp_path)
    env.update(
        ABLETON_MCP_WARMUP="0",
        AGENT_BRIDGE_WARMUP="0",
        AGENT_BRIDGE_DATA_DIR=str(tmp_path / "data"),
        ABLETON_USER_LIBRARY=str(tmp_path),
        ABLETON_PORT="1",
        AGENT_BRIDGE_PORT="1",
        ABLETON_MAX_PORT="1",
    )

    def run(*command):
        return subprocess.run(
            command, check=True, stdout=subprocess.PIPE, timeout=60, cwd=tmp_path, env=env
        ).stdout

    skills = tmp_path / "Agent Skills"
    setup = [sys.executable, str(ROOT / "scripts/agent.py")]
    config = json.loads(run(*setup, "--skills-dir", str(skills)))["mcpServers"]["AbletonMCP"]
    cli = config["command"]
    folder = skills / "huaidj-ableton-live-mcp"
    assert "references/tools.md" in (folder / "SKILL.md").read_text(encoding="utf-8")
    index = (folder / "references/tools.md").read_text(encoding="utf-8")
    names = re.findall(r"^- `(\w+)`$", index, re.MULTILINE)
    listed = json.loads(run(cli, "list"))
    catalog = json.loads(run(cli, "catalog"))["result"]
    metadata = json.loads(index.split("```json", 1)[1].split("```", 1)[0])
    assert metadata == {
        "version": version("mcp-server-ableton-live"),
        "contractVersion": 1,
        "profile": "read-only",
        "writesAllowed": False,
    }
    assert metadata == {key: catalog[key] for key in metadata}
    assert listed["version"] == catalog["version"]
    capabilities = json.loads(run(cli, "call", "describe_capabilities"))["result"]
    assert capabilities["agentPlatform"] == {
        "system": platform.system(),
        "machine": platform.machine(),
    }
    assert {key: capabilities[key] for key in metadata} == metadata
    assert capabilities["toolCount"] == len(names)
    assert sorted(
        name for group in capabilities["groups"].values() for name in group.split(", ")
    ) == sorted(names)
    assert capabilities["lom"] == {k: v for k, v in catalog["lom"].items() if k != "members"}
    assert capabilities["lom"]["enabledOperations"] == ["get"]
    tools, result, failed = asyncio.run(probe(config, env, tmp_path, catalog, capabilities))
    assert failed.isError and "mock bridge unavailable" in failed.content[0].text
    failure = subprocess.run(
        [cli, "call", "get_session_snapshot"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        timeout=60,
    )
    error = json.loads(failure.stdout)
    assert failure.returncode == 1 and error["ok"] is False and "result" not in error
    assert error["error"]["code"] == "execution_failed"
    assert "mock bridge unavailable" in error["error"]["message"]

    blank = {
        "snapshot_scope": "mock",
        "tempo": 120.0,
        "time_signature": "4/4",
        "is_playing": False,
        "track_count": 0,
        "scene_count": 1,
        "return_tracks": [],
        "tracks": [],
    }
    env["MOCK_SNAPSHOT"] = json.dumps(blank)
    max_reply = {
        "status": "ok",
        "target": {
            "backend": "max",
            "path": "live_set",
            "object_type": "Song",
            "identity": "max:mock:1",
        },
        "value": blank["tempo"],
    }
    env["MOCK_MAX_REPLY"] = json.dumps(max_reply)
    response = json.loads(run(cli, "call", "lom_get", "--args", json.dumps(MAX_READ)))
    assert response["ok"] and response["result"] == max_reply
    _, _, snapshot = asyncio.run(probe(config, env, tmp_path, catalog, capabilities))
    assert not snapshot.isError and json.loads(snapshot.content[0].text) == blank
    read = json.loads(run(cli, "call", "get_session_snapshot"))
    assert read["ok"] and read["result"] == blank
    assert json.loads(run(cli, "catalog"))["result"] == catalog
    assert sorted(names) == listed["result"] == sorted(tools)
    assert len(names) == listed["count"] == 54
    described = json.loads(run(cli, "describe", OFFLINE))
    assert described["result"]["inputSchema"] == tools[OFFLINE].inputSchema
    assert described["cliPolicy"] == "read"
    called = json.loads(run(cli, "call", OFFLINE, "--args", json.dumps(ARGUMENTS)))
    assert called["ok"] and result == called["result"]
    run(cli, "install", "--user-library", str(tmp_path))
    assert (tmp_path / "Remote Scripts/AbletonMCP/__init__.py").is_file()
    run(cli, "install-max", "--user-library", str(tmp_path))
    folder = tmp_path / "Presets/MIDI Effects/LOM API Bridge"
    for name in ("LOM_API_Bridge.amxd", "node_bridge.js", "lom_schema.json", "max_lom_runtime.js"):
        assert (folder / name).stat().st_size > 0
