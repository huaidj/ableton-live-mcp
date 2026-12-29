"""Cross-check public evidence labels against the pinned catalogue and current tools."""

import asyncio
import csv
import json
import re
from pathlib import Path

import pytest

from ableton_live_mcp import lom_backend, tools  # noqa: F401
from ableton_live_mcp.app import mcp
from ableton_live_mcp.cli_tools import _policy

ROOT = Path(__file__).resolve().parents[1]


def test_every_operation_has_one_evidence_row():
    schema = json.loads((ROOT / "max_bridge/lom_schema.json").read_text(encoding="utf8"))
    declared = {
        (k, n, op)
        for k, obj in schema["objects"].items()
        for n, member in obj["members"].items()
        for op in member["declared_operations"]
    }
    with (ROOT / "api/native_evidence.csv").open(encoding="utf8") as f:
        rows = list(csv.reader(f))[1:]
    assert len(rows) == len(declared) == 1107
    assert {tuple(row[:3]) for row in rows} == declared
    allowed = {
        "get": {"python_read", "max_read"},
        "observe": {"attached_detached", "callback"},
        "set": {"no_change", "set_ok", "preview"},
        "call": {"preview", "called"},
    }
    for _, _, op, label in rows:
        assert set(label.split("+")) <= allowed[op] | {"unverified"}


def test_public_cli_policy_matches_registered_catalog(monkeypatch):
    monkeypatch.delenv("ABLETON_TOOLSETS", raising=False)
    rows = re.findall(
        r"^\| `(\w+)` \| (\w+) \| (\w+) \|$", (ROOT / "TOOLS.md").read_text(encoding="utf8"), re.M
    )
    assert len(rows) == 175
    assert {n: p for n, p, _ in rows} == {
        t.name: _policy(t) for t in asyncio.run(mcp.registered_definitions())
    }


@pytest.mark.parametrize("rack", [False, True])
def test_track_chains_preflight(monkeypatch, rack):
    calls = []

    class Conn:
        def send_command(self, cmd, p):
            calls.append(p["op"])
            if p.get("member") == "can_show_chains":
                return {"status": "ok", "value": False}
            if p.get("member") == "devices":
                return {
                    "status": "ok",
                    "target": {"identity": "python:x:1"},
                    "value": [{"object_type": "RackDevice"}] if rack else [],
                }
            return {"status": "ok"}

    monkeypatch.setattr(lom_backend, "get_ableton_connection", Conn)
    result = lom_backend.dispatch(
        dict(
            op="observe",
            path="live_set tracks 0",
            object_type="Track",
            member="is_showing_chains",
            expected_identity="python:x:1",
        ),
        "python",
    )
    assert result["status"] == ("ok" if rack else "unsupported")
    assert ("observe" in calls) == rack
