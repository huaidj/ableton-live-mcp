"""Optional Windows co-host for AgentBridge 1.0.0. Default operation is inspection."""

import argparse
import hashlib
import os
import stat
import sys
import tempfile
from pathlib import Path

ORIGINAL = "d7fc014b46560ddd5418b71c2a7b8cffaee111e632f95ef00ea5dc4f200e9867"
PATCHED = "59ef094c4c8b5e82aa38588f01372989349e03da0830c9354e2bcd99b6cca333"
ADAPTER = "c18db8ef80656b38b53bf4897142c02c939298e942ee2ca29a91ce56a9067fc5"
HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parents[1] / "ableton_live_mcp"
BACKUP = "core.py.pre-fullapi2.bak"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, *, optional=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        if optional:
            return None
        raise
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError(f"Expected a regular file: {path}")
    return path.read_bytes()


def require(path, digest):
    data = read(path)
    if sha(data) != digest:
        raise ValueError(f"Unexpected SHA-256 for {path.name}. Preserve it and review the version.")
    return data


def check_payload(remote):
    for name in ("__init__.py", "lom_runtime.py", "lom_catalog.py", "lom_schema.json"):
        source = PACKAGE / ("remote_script" if name == "__init__.py" else "") / name
        if read(remote / name).replace(b"\r\n", b"\n") != read(source).replace(b"\r\n", b"\n"):
            raise ValueError(f"AbletonMCP/{name} does not match this checkout")


def patch(original):
    data = original.replace(
        b"    def stop(self):",
        b"""    def stop(self):
        if getattr(self, "_full_lom", None) is not None:
            try:
                self._full_lom.close()
            except Exception as exc:
                self.log("Full LOM close error: " + str(exc))
            self._full_lom = None""",
    ).replace(
        b"        self.server.start()",
        b"""        self.server.start()
        try:
            from .fullapi_host import attach
            self._full_lom = attach(self)
        except Exception as exc:
            self.log("Full LOM unavailable: " + str(exc))""",
    )
    if sha(data) != PATCHED:
        raise ValueError("Unexpected AgentBridge patch result")
    compile(data, "core.py", "exec")
    return data


def create(path, data):
    with path.open("xb") as stream:
        stream.write(data)
    require(path, sha(data))


def replace_core(core, before, data):
    # Publish the entry point last. Keep the known original backup across re-installs.
    with tempfile.TemporaryDirectory(dir=core.parent) as staging:
        temp = Path(staging) / core.name
        create(temp, data)
        require(core, before)
        os.replace(temp, core)
        require(core, sha(data))


def deploy(library, mode):
    if mode not in {"check", "apply", "restore"}:
        raise ValueError("Unknown action")
    if not library.is_absolute():
        raise ValueError("Provide the absolute path of your User Library")
    scripts = library / "Remote Scripts"
    ag = scripts / "AgentBridge"
    remote = scripts / "AbletonMCP"
    for directory in (library, scripts, ag, *((remote,) if mode != "restore" else ())):
        if not directory.is_dir() or directory.resolve(strict=True) != directory:
            raise ValueError(f"Expected a real directory, without links: {directory}")
    core, adapter, backup = ag / "core.py", ag / "fullapi_host.py", ag / BACKUP
    current = read(core)
    digest = sha(current)
    if digest not in (ORIGINAL, PATCHED):
        raise ValueError("Unknown AgentBridge core.py. Refusing to overwrite it.")
    present = read(adapter, optional=True)
    if present is not None and sha(present) != ADAPTER:
        raise ValueError("Unmanaged or edited fullapi_host.py. Preserve it for review.")
    if present is not None or digest == PATCHED or read(backup, optional=True) is not None:
        require(backup, ORIGINAL)

    if mode == "restore":
        if digest == PATCHED:
            replace_core(core, PATCHED, require(backup, ORIGINAL))
        if present is not None:
            require(adapter, ADAPTER)
            adapter.unlink()
        require(core, ORIGINAL)
        return "Original core verified. Any recovery copy is retained."

    check_payload(remote)
    source = read(HERE / adapter.name).replace(b"\r\n", b"\n")
    if sha(source) != ADAPTER:
        raise ValueError("Local adapter SHA-256 mismatch")
    compile(source, adapter.name, "exec")
    if digest == PATCHED and present is not None:
        return "Co-host installed. File checks passed."
    if digest == PATCHED or present is not None:
        raise ValueError("Incomplete install. Use --restore before re-installing.")
    updated = patch(current)
    if mode == "check":
        return "Compatible files. No changes made."
    if not backup.exists():
        create(backup, current)
    require(backup, ORIGINAL)
    create(adapter, source)
    try:
        replace_core(core, ORIGINAL, updated)
    except Exception:
        if read(core) == current and read(adapter) == source:
            adapter.unlink()
        raise
    return f"Co-host installed. Retain {backup} for recovery."


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-library", required=True, type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", dest="mode", action="store_const", const="apply")
    action.add_argument("--restore", dest="mode", action="store_const", const="restore")
    parser.set_defaults(mode="check")
    options = parser.parse_args(argv)
    if sys.platform != "win32" and options.mode != "check":
        parser.error("This co-host requires Windows.")
    try:
        print(deploy(options.user_library.expanduser(), options.mode))
    except (OSError, SyntaxError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
