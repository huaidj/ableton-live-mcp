"""Transport and identity guards shared by the CLI and MCP recorder."""

import math

from ..lom_backend import dispatch


def _lom(operation, path="live_set", object_type="Song", **fields):
    reply = dispatch(dict(op=operation, path=path, object_type=object_type, **fields), "python")
    if reply.get("status") != "ok":
        raise RuntimeError(f"Cannot verify {path} {fields.get('member', operation)}: {reply}")
    return reply


def identity(index=None):
    if index is None:
        return _lom("resolve")["target"]["identity"]
    return _lom("resolve", f"live_set tracks {index}", "Track")["target"]["identity"]


def verify(song_id, index=None, track_id=None):
    if identity() != song_id or (index is not None and identity(index) != track_id):
        raise RuntimeError("Set or capture track changed. Inspect transport before continuing.")


def read(member):
    return _lom("get", member=member)["value"]


def prepare(conn, start, source):
    song_id = identity()
    for member in ("is_playing", "record_mode", "session_record", "loop", "punch_in", "punch_out"):
        if read(member):
            raise ValueError(f"Disable {member} before recording")
    tracks = conn.send_command("get_session_snapshot")["tracks"]
    if any(t.get("armed", True) for t in tracks):
        raise ValueError("Disarm all other tracks before recording")
    if source != "Resampling" and sum(t["name"] == source for t in tracks) != 1:
        raise ValueError("Use Resampling or a unique internal track name")
    if source in {"Ext. In", "No Input", "Main", "Master", "Bounce"}:
        raise ValueError("Choose an internal track, or Resampling")
    verify(song_id)
    conn.send_command("set_current_song_time", {"time": start})
    previous = read("start_time")
    if not math.isclose(previous, start, rel_tol=0, abs_tol=1e-5):
        _lom(
            "set",
            member="start_time",
            value=start,
            expected_identity=song_id,
            expected_value=previous,
            dry_run=False,
        )
    check_position(start)
    return song_id, len(tracks)


def check_position(start):
    for member in ("start_time", "current_song_time"):
        if not math.isclose(read(member), start, rel_tol=0, abs_tol=1e-5):
            raise RuntimeError(f"{member} is not at the requested start. Recording refused.")
