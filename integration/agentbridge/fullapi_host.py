"""Local Full LOM co-host. No extra MIDI surface or preference edits."""

import importlib.util
import os
import socket
import sys
import threading


def attach(core):
    path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "AbletonMCP", "__init__.py")
    key = "_huaidj_fullapi2"
    if key not in sys.modules:
        spec = importlib.util.spec_from_file_location(key, path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        try:
            spec.loader.exec_module(mod)
        except Exception:
            sys.modules.pop(key, None)
            raise
    mod = sys.modules[key]
    if mod.BRIDGE_VERSION != "1.8.1+fullapi.2.live13.1":
        raise RuntimeError("Unexpected Full LOM revision")
    host = Hosted(core, mod.AbletonMCP)
    host.start()
    return host


class Hosted:
    def __init__(self, core, handlers):
        self._core = core
        self._handlers = handlers
        self._main_thread = threading.current_thread()
        self._song = core.song()
        self.application = core.app
        self.client_threads = []
        self.client_sockets = []
        self.running = False

    def __getattr__(self, key):
        # Reuse only this revision's own commands, never a second ControlSurface instance.
        member = vars(self._handlers).get(key)
        if member is None or key.startswith("__"):
            raise AttributeError(key)
        return member.__get__(self, self._handlers) if hasattr(member, "__get__") else member

    def log_message(self, message):
        if threading.current_thread() is self._main_thread and "error" in message.lower():
            self._core.log("Full LOM: " + message)

    def show_message(self, message):
        pass

    def schedule_message(self, delay, fn):
        def run():
            if self.running:
                fn()

        if self.running:
            self._core.control.append(run)

    def start(self):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            listener.bind(("127.0.0.1", 9877))
            listener.listen(5)
            self.server = listener
            self.running = True
            self.server_thread = threading.Thread(target=self._server_thread, daemon=True)
            self.server_thread.start()
        except Exception:
            self.running = False
            listener.close()
            raise
        self._core.log("Full LOM co-host 1.8.1+fullapi.2.live13.1 ready on 127.0.0.1:9877")

    def close(self):
        self.running = False
        self.server.close()
        for client in self.client_sockets[:]:
            try:
                client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            client.close()
        runtime = getattr(self, "_lom_runtime", None)
        if runtime is not None:
            runtime.close()
