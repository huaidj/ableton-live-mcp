"""Offline coverage for the in-process FastMCP CLI client."""

import io
import json
import sys

import pytest

from ableton_live_mcp import cli, connection, lom_backend
from ableton_live_mcp.app import mcp


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def unexpected(*args):
        pytest.fail("CLI tests must not connect to Live or Max")

    monkeypatch.setattr(connection.AbletonConnection, "connect", unexpected)
    monkeypatch.setattr(lom_backend, "get_max_connection", unexpected)


@pytest.fixture
def calls(monkeypatch):
    calls = []

    async def invoke(name, arguments):
        calls.append((name, arguments))
        return [], {"result": '{"status":"ok"}'}

    monkeypatch.setattr(mcp, "call_tool", invoke)
    return calls


def test_real_catalog_and_offline_call(capsys):
    assert cli.run(["list"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(set(payload["result"])) == payload["count"] == 54
    for name, policy in (
        ("get_session_info", "read"),
        ("lom_get", "read"),
    ):
        assert cli.run(["describe", name]) == 0
        info = json.loads(capsys.readouterr().out)
        assert info["result"]["name"] == name
        assert info["result"]["inputSchema"]["type"] == "object"
        assert info["cliPolicy"] == policy
    for name in ("lom_observe", "set_tempo", "lom_set", "undo"):
        assert cli.run(["describe", name]) == 2
        assert not json.loads(capsys.readouterr().out)["ok"]
    args = json.dumps({"object_type": "Song", "member": "tempo"})
    assert cli.run(["call", "lom_describe", "--args", args]) == 0
    assert json.loads(capsys.readouterr().out)["result"]["name"] == "tempo"


@pytest.mark.parametrize(
    "argv",
    [
        ["describe", "missing"],
        ["call", "missing"],
        ["call", "lom_poll", "--args", '{"subscription_id":"python:1"}'],
        ["call", "get_session_info", "--args", "null"],
        ["call", "get_session_info", "--args", '{"x":1,"x":2}'],
        ["call", "get_session_info", "--args", '{"x":NaN}'],
        ["call", "get_session_info", "--write"],
        ["call", "get_session_info", "--args", "[]"],
        ["call", "get_session_info", "--args", '{"bogus":0}'],
        ["call", "set_tempo", "--write"],
        ["call", "set_tempo", "--write", "--args", '{"tempo":"150"}'],
        ["call", "set_tempo", "--write", "--args", '{"tempo":NaN}'],
        ["call", "set_tempo", "--write", "--args", '{"tempo":1e999}'],
        ["call", "set_tempo", "--write", "--args", '{"tempo":120,"tempo":140}'],
        ["call", "set_tempo", "--args", '{"tempo":140}'],
        ["call", "undo", "--write"],
        ["call", "redo", "--write"],
        ["call", "save_set", "--write"],
        [
            "call",
            "lom_call",
            "--write",
            "--args",
            '{"path":"live_set","object_type":"Song","member":"undo","dry_run":false}',
        ],
    ],
)
def test_denied_before_call(calls, capsys, argv):
    assert cli.run(argv) == 2
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "invalid_request"
    assert not calls


@pytest.mark.parametrize(
    "kind",
    ["save_set", "try_save_project", "undo", "redo", "batch", "batch_commands", "lom_request"],
)
def test_batch_no_overrides(kind, calls):
    args = {"commands": [{"type": "set_tempo", "params": {"tempo": 120}}, {"type": kind}]}
    assert cli.run(["call", "batch_commands", "--write", "--args", json.dumps(args)]) == 2
    assert not calls


def test_argparse_errors_are_json(capsys, calls):
    for params in (["--write", "--stdin", "--args", "{}"], ["--wr"]):
        with pytest.raises(SystemExit) as exc:
            cli.run(["call", "get_session_info", *params])
        assert exc.value.code == 2
        assert not json.loads(capsys.readouterr().out)["ok"]
    assert not calls


def test_previews_and_lom_effects(calls):
    args = {
        "path": "live_set",
        "object_type": "Song",
        "member": "tempo",
        "value": 123,
        "expected_identity": "python:x:y",
    }
    assert cli.run(["call", "lom_set", "--args", json.dumps(args)]) == 2
    args["dry_run"] = False
    assert cli.run(["call", "lom_set", "--args", json.dumps(args)]) == 2
    assert cli.run(["call", "lom_set", "--args", json.dumps(args), "--write"]) == 2
    args.pop("value")
    args["member"] = "start_playing"
    assert cli.run(["call", "lom_call", "--args", json.dumps(args)]) == 2
    args["member"] = "get_current_beats_song_time"
    assert cli.run(["call", "lom_call", "--args", json.dumps(args)]) == 2
    args["dry_run"] = "false"
    assert cli.run(["call", "lom_call", "--args", json.dumps(args)]) == 2
    assert not calls


def test_stdin_unicode(calls, monkeypatch):
    raw = '{"query": "人声"}'.encode("utf-8-sig")
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw), encoding="ascii"))
    assert cli.run(["call", "search_browser", "--stdin"]) == 0
    assert calls == [("search_browser", {"query": "人声"})]


def test_session_stop_and_release(calls, monkeypatch, capsys):
    closed = []
    monkeypatch.setattr(lom_backend, "cleanup", lambda: closed.append("subscriptions"))
    monkeypatch.setattr(connection, "disconnect_ableton", lambda: closed.append("socket"))
    stream = io.StringIO(
        '{"id":1,"tool":"get_session_info","arguments":{}}\n'
        '{"id":2,"tool":"set_tempo","arguments":{"tempo":126}}\n'
        '{"id":3,"tool":"get_session_info"}\n'
    )
    monkeypatch.setattr(sys, "stdin", stream)
    assert cli.run(["session"]) == 2
    assert calls == [("get_session_info", {})]
    first, second = map(json.loads, capsys.readouterr().out.splitlines())
    assert first["id"] == 1 and first["ok"]
    assert second["id"] == 2 and not second["ok"]
    assert closed == ["subscriptions", "socket"]


def test_stop_on_partial_write(monkeypatch, capsys):
    result = {"status": "partial", "write_may_have_occurred": True, "error": "readback failed"}

    async def invoke(name, arguments):
        return [], {"result": json.dumps(result)}

    monkeypatch.setattr(mcp, "call_tool", invoke)
    assert cli.run(["call", "get_session_info"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["result"] == result and payload["error"]["code"] == "partial"


def test_runtime_failure_once(monkeypatch, capsys):
    calls = []

    async def invoke(name, arguments):
        calls.append(name)
        raise TimeoutError("unable to establish result")

    monkeypatch.setattr(mcp, "call_tool", invoke)
    assert cli.run(["call", "get_session_info"]) == 1
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "execution_failed"
    assert calls == ["get_session_info"]


def test_doctor_reports_line_endings_separately_from_content(tmp_path, monkeypatch, capsys):
    from ableton_live_mcp import BRIDGE_VERSION

    cli.install(tmp_path)
    capsys.readouterr()
    monkeypatch.setattr(cli, "_probe", lambda: {"tempo": 120, "bridge_version": BRIDGE_VERSION})
    script = cli._target(tmp_path)
    raw = script.read_bytes()
    alt = raw.replace(b"\r\n", b"\n") if b"\r\n" in raw else raw.replace(b"\n", b"\r\n")
    script.write_bytes(alt)
    assert cli.doctor(tmp_path, json_output=True) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["script_matches_package"] and not status["script_byte_exact"]
    assert script.read_bytes() == alt
    script.write_bytes(alt + b"# modified")
    assert cli.doctor(tmp_path, json_output=True) == 1
