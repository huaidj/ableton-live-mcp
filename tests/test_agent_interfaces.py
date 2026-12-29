"""Test a packaged CLI, real MCP stdio and installed Skill outside the source tree."""

import asyncio
import json
import re
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import get_default_environment, stdio_client

ROOT = Path(__file__).resolve().parents[1]
OFFLINE = "lom_describe"
ARGUMENTS = {"object_type": "Song", "member": "tempo"}


async def probe(config, env, workdir):
    params = StdioServerParameters(**config, env=env, cwd=workdir)
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as session:
            await session.initialize()
            tools = {t.name: t for t in (await session.list_tools()).tools}
            reply = await session.call_tool(OFFLINE, ARGUMENTS)
            assert not reply.isError
            return tools, json.loads(reply.content[0].text)


def test_packaged_interfaces(tmp_path):
    env = get_default_environment()
    env.update(PYTHONUTF8="1")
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
    expected = re.search(
        r'^version = "([^"]+)"$', (ROOT / "pyproject.toml").read_text(encoding="utf-8"), re.M
    )[1]
    assert listed["version"] == run(cli, "--version").decode().strip() == expected
    assert version("mcp-server-ableton-live") == expected
    tools, result = asyncio.run(probe(config, env, tmp_path))
    assert sorted(names) == listed["result"] == sorted(tools)
    assert len(names) == listed["count"] == 175
    described = json.loads(run(cli, "describe", OFFLINE))
    assert described["result"]["inputSchema"] == tools[OFFLINE].inputSchema
    assert described["cliPolicy"] == "read"
    called = json.loads(run(cli, "call", OFFLINE, "--args", json.dumps(ARGUMENTS)))
    assert called["ok"] and result == called["result"]
    run(cli, "install", "--user-library", str(tmp_path))
    assert (tmp_path / "Remote Scripts/AbletonMCP/__init__.py").is_file()
    run(cli, "install-max", "--user-library", str(tmp_path))
    folder = tmp_path / "Presets/MIDI Effects/LOM API Bridge"
    for name in (
        "LOM_API_Bridge.amxd",
        "bridge_panel.js",
        "node_bridge.js",
        "lom_schema.json",
        "max_lom_runtime.js",
    ):
        assert (folder / name).stat().st_size > 0


def test_stale_package_is_rejected_before_skill_copy(tmp_path):
    shadow = tmp_path / "ableton_live_mcp"
    shadow.mkdir()
    (shadow / "__init__.py").write_text('__version__ = "1.8.1+fullapi.2"', encoding="utf-8")
    dest = tmp_path / "skills"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/agent.py"), "--skills-dir", str(dest)],
        cwd=tmp_path,
        env={**get_default_environment(), "PYTHONPATH": str(tmp_path)},
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 2 and not result.stdout and not dest.exists()
    assert b"Version mismatch" in result.stderr
