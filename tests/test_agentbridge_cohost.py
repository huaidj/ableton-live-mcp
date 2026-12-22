"""Exercise the co-host installer entirely on disposable files, without Live."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parents[1] / "integration" / "agentbridge"
TEST_CORE = (
    b"class Core:\n    def start(self):\n        self.server.start()\n\n"
    b"    def stop(self):\n        self.server.stop()\n"
)


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


deploy = module("deploy")
host = module("fullapi_host")


@pytest.fixture
def library(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "User Library"
    bridge = root / "Remote Scripts" / "AgentBridge"
    bridge.mkdir(parents=True)
    remote = bridge.parent / "AbletonMCP"
    remote.mkdir()
    for f in ("__init__.py", "lom_runtime.py", "lom_catalog.py", "lom_schema.json"):
        part = "remote_script" if f == "__init__.py" else ""
        (remote / f).write_bytes((deploy.PACKAGE / part / f).read_bytes())
    (bridge / "core.py").write_bytes(TEST_CORE)
    monkeypatch.setattr(deploy, "ORIGINAL", deploy.sha(TEST_CORE))
    monkeypatch.setattr(
        deploy, "PATCHED", "16f07cb72920343a467192925f159d6e29220b6c6c83aadb2f95c604fbf5827e"
    )
    return root, bridge, remote


def test_explicit_target_and_read_only_default(library):
    root, bridge, _ = library
    with pytest.raises(SystemExit):
        deploy.main([])
    with pytest.raises(ValueError, match="absolute"):
        deploy.deploy(Path("relative"), "apply")
    deploy.main(["--user-library", str(root)])
    assert [p.name for p in bridge.iterdir()] == ["core.py"]
    assert (bridge / "core.py").read_bytes() == TEST_CORE


def test_idempotent_install_restore_independent_of_mcp_state(library):
    root, bridge, remote = library
    for action in ("apply", "check", "apply"):
        deploy.deploy(root, action)
        assert (bridge / deploy.BACKUP).read_bytes() == TEST_CORE
        assert deploy.sha((bridge / "core.py").read_bytes()) == deploy.PATCHED
        assert deploy.sha((bridge / "fullapi_host.py").read_bytes()) == deploy.ADAPTER
    (remote / "lom_runtime.py").write_bytes(b"newer upstream")
    for _ in range(2):
        deploy.deploy(root, "restore")
        assert (bridge / "core.py").read_bytes() == TEST_CORE
        assert not (bridge / "fullapi_host.py").exists()
        assert (bridge / deploy.BACKUP).read_bytes() == TEST_CORE


@pytest.mark.parametrize("name", ["core.py", "fullapi_host.py", deploy.BACKUP])
@pytest.mark.parametrize("mode", ["apply", "restore"])
def test_preserves_drift(library, name, mode):
    root, bridge, _ = library
    if mode == "restore":
        deploy.deploy(root, "apply")
    (bridge / name).write_bytes(b"preserve this change")
    before = {p: p.read_bytes() for p in bridge.iterdir()}
    with pytest.raises(ValueError):
        deploy.deploy(root, mode)
    assert before == {p: p.read_bytes() for p in bridge.iterdir()}


def test_mismatch_in_mcp_helpers_blocks_install(library):
    root, bridge, remote = library
    (remote / "lom_schema.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="lom_schema"):
        deploy.deploy(root, "apply")
    assert [p.name for p in bridge.iterdir()] == ["core.py"]


def test_rejected_replace_preserves_original(library, monkeypatch):
    root, bridge, _ = library

    def busy(*args):
        raise PermissionError("busy")

    monkeypatch.setattr(deploy.os, "replace", busy)
    with pytest.raises(PermissionError):
        deploy.deploy(root, "apply")
    assert not (bridge / "fullapi_host.py").exists()
    assert (bridge / "core.py").read_bytes() == (bridge / deploy.BACKUP).read_bytes() == TEST_CORE


def test_refuses_linked_target(library):
    root, bridge, _ = library
    target = root / "personal"
    target.write_bytes(b"keep")
    try:
        (bridge / "fullapi_host.py").symlink_to(target)
    except OSError:
        pytest.skip("Creating a symlink is unavailable here")
    with pytest.raises(ValueError):
        deploy.deploy(root, "apply")
    assert target.read_bytes() == b"keep"


def test_main_thread_dispatch_stops_on_close():
    queue = []
    ran = []
    core = SimpleNamespace(control=queue, app=lambda: None, song=lambda: None)

    class Commands:
        def ping(self):
            self.schedule_message(0, lambda: ran.append("ok"))

    adapter = host.Hosted(core, Commands)
    adapter.running = True
    adapter.server = SimpleNamespace(close=lambda: None)
    adapter.ping()
    assert not ran
    queue.pop()()
    adapter.ping()
    adapter.close()
    queue.pop()()
    assert ran == ["ok"]


def test_version_mismatch_prevents_listener(monkeypatch):
    monkeypatch.setitem(sys.modules, "_huaidj_fullapi2", SimpleNamespace(BRIDGE_VERSION="older"))
    with pytest.raises(RuntimeError, match="Unexpected"):
        host.attach(None)
