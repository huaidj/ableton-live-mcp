"""Exercise installed entry points with a local mock in place of the Live bridge."""

import asyncio
import json
import os
import shutil
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


def test_three_interfaces(tmp_path):
    executable = shutil.which("ableton-live-mcp")
    assert executable
    env = dict(
        os.environ,
        ABLETON_TOOLSETS="all",
        ABLETON_HOST="127.0.0.1",
        ABLETON_PORT="1",
        ABLETON_MAX_PORT="1",
    )
    # Guard against accidental bridge connections in the subprocesses.
    (tmp_path / "sitecustomize.py").write_text(
        "import sys\ndef offline(event, args):\n"
        "    if event == 'socket.connect' and args[1] == ('127.0.0.1', 1):\n"
        "        raise RuntimeError('offline mock')\n"
        "sys.addaudithook(offline)\n",
        encoding="utf-8",
    )
    env["PYTHONPATH"] = str(tmp_path)

    def run(*args):
        return json.loads(subprocess.check_output(args, env=env, timeout=60))

    catalog = run(executable, "catalog")["result"]
    assert catalog["profile"] == "read-only" and catalog["writesAllowed"] is False
    assert all(t["cliPolicy"] == "read" for t in catalog["tools"])
    assert catalog["version"] == version("mcp-server-ableton-live")
    exported = tmp_path / "skill.json"
    subprocess.run(
        [sys.executable, str(ROOT / "scripts/export_tool_catalog.py"), "--output", str(exported)],
        env=env,
        check=True,
        timeout=60,
    )
    skill = json.loads(exported.read_text(encoding="utf-8"))
    for item in skill["tools"]:
        assert item.pop("group")
        if item["annotations"] == {}:
            del item["annotations"]
    assert skill == catalog
    schema = json.loads((ROOT / "ableton_live_mcp/lom_schema.json").read_text(encoding="utf-8"))
    lom = catalog["lom"]
    assert lom["enabledOperations"] == ["get"]
    assert lom["targetLiveVersion"] == "12.4.17" and lom["runtimeVerified"] is False
    assert lom["documentationLiveVersion"] == schema["documentation_live_version"]
    assert lom["members"] == {
        obj: {name: member["access"] for name, member in spec["members"].items()}
        for obj, spec in schema["objects"].items()
    }
    assert sum(map(len, lom["members"].values())) == 588
    assert catalog["toolCount"] == len(catalog["tools"]) == 54
    assert [t["name"] for t in catalog["tools"]] == run(executable, "list")["result"]
    description = run(executable, "call", "lom_describe")["result"]

    async def exercise():
        async with stdio_client(StdioServerParameters(command=executable, env=env)) as streams:
            async with ClientSession(*streams) as session:
                await session.initialize()
                resource = await session.read_resource("ableton://catalog/v1")
                assert json.loads(resource.contents[0].text) == catalog
                wire = (await session.list_tools()).tools
                assert sorted(
                    [
                        item.model_dump(mode="json", by_alias=True, exclude_none=True)
                        for item in wire
                    ],
                    key=lambda item: item["name"],
                ) == [{k: v for k, v in t.items() if k != "cliPolicy"} for t in catalog["tools"]]
                response = await session.call_tool("lom_describe", {})
                assert not response.isError and json.loads(response.content[0].text) == description

    asyncio.run(asyncio.wait_for(exercise(), timeout=60))
    env["ABLETON_TOOLSETS"] = "session"
    subset = run(executable, "catalog")["result"]
    assert "lom" not in subset
    assert 0 < subset["toolCount"] < catalog["toolCount"]
    limited = run(sys.executable, str(ROOT / "scripts/export_tool_catalog.py"))
    assert "lom" not in limited and limited["profile"] == "read-only"
    assert [t["name"] for t in limited["tools"]] == [t["name"] for t in subset["tools"]]
