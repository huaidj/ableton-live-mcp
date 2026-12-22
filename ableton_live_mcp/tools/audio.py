"""Capture internal audio to a file without the GUI Export dialog.

`record_section` uses only the Live API: it creates a temporary audio track,
routes its input to the master (Resampling) or another track, arms it, and records
the arrangement over a time range in real time. The resulting clip exposes its WAV
path so the agent can hear an internal signal-chain point, not just the final
master export.
"""

import json
import math
import time

from mcp.server.fastmcp import Context
from mcp.types import ToolAnnotations

from ..app import mcp
from ..connection import get_ableton_connection
from . import bounce_guard as guard

# Real-time recording blocks a server worker for its whole duration; refuse
# anything that would sleep unreasonably long (a typo'd end_beat at 82 BPM can
# otherwise block for hours).
MAX_RECORD_SECONDS = 300.0


@mcp.tool(annotations=ToolAnnotations(destructiveHint=True))
def record_section(
    ctx: Context,
    start_beat: float,
    end_beat: float,
    source: str = "Resampling",
    cleanup: bool = True,
) -> str:
    """Bounce a section of the arrangement to an audio file WITHOUT the Export
    dialog, so you can hear an internal signal. Creates a temporary audio track,
    routes its input to `source` ("Resampling" = the master output, or a track's
    name for that track's output). Stop transport, disarm other tracks and disable
    loop and punch first. Record in real time for up to five minutes, with a
    short tail for host latency. The file may remain locked by Live. Set
    cleanup=False to keep the recording track. Moves both transport positions.
    Inspect any retained track after a failure before another attempt."""
    if not (math.isfinite(start_beat) and math.isfinite(end_beat) and 0 <= start_beat < end_beat):
        raise ValueError("Require 0 <= start_beat < end_beat, both finite")
    conn = get_ableton_connection()
    send = conn.send_command
    duration = (end_beat - start_beat) * 60.0 / send("get_session_info")["tempo"]
    if duration > MAX_RECORD_SECONDS:
        raise ValueError(f"Recording exceeds {MAX_RECORD_SECONDS} seconds")
    song_id, index = guard.prepare(conn, start_beat, source)
    guard.verify(song_id)
    created = send("create_audio_track", {"index": -1})
    if created.get("index", created.get("track_count", 0) - 1) != index:
        raise RuntimeError("Unexpected track position. Inspect the new audio track.")
    track_id = guard.identity(index)

    def verify():
        guard.verify(song_id, index, track_id)

    track = {"track_index": index}
    result = dict(track, source=source)
    started = armed = False
    try:
        verify()
        send("set_track_name", dict(track, name="Bounce"))
        send("set_track_monitoring", dict(track, state=2))
        send("set_track_routing", dict(track, field="input_routing_type", display_name=source))
        routing = send("get_track_routing", track)
        if routing["monitoring"] != 2 or routing["input_routing_type"]["display_name"] != source:
            raise RuntimeError("Capture routing or monitoring mismatch")
        verify()
        armed = True
        send("set_track_arm", dict(track, arm=True))
        tracks = send("get_session_snapshot")["tracks"]
        if [t["index"] for t in tracks if t["armed"]] != [index]:
            raise RuntimeError("Unexpected record arms")
        guard.check_position(start_beat)
        verify()
        started = True
        send("set_record_mode", {"enabled": True})
        send("start_playback")
        time.sleep(duration + 0.4)
    finally:
        # Never perform an index-based cleanup after a Set switch.
        guard.verify(song_id)
        if started:
            try:
                send("set_record_mode", {"enabled": False})
            finally:
                send("stop_playback")
        verify()
        if armed:
            send("set_track_arm", dict(track, arm=False))
    clips = send("get_arrangement_clips", track)["clips"]
    captured = [c for c in clips if c.get("is_audio_clip") and c.get("file_path")]
    if len(captured) != 1 or abs(captured[0]["start_time"] - start_beat) > 0.05:
        raise RuntimeError("Capture missing or misaligned. Track retained for inspection.")
    result.update(
        file_path=captured[0]["file_path"],
        start_time=captured[0]["start_time"],
        end_time=captured[0].get("end_time"),
        requested_end=end_beat,
    )
    if (captured[0].get("end_time") or 0) < end_beat - 0.05:
        raise RuntimeError("Short capture. Track retained for inspection.")
    if cleanup:
        verify()
        info = send("get_track_info", track)
        if info.get("name") != "Bounce" or any(slot.get("has_clip") for slot in info["clip_slots"]):
            raise RuntimeError("Capture track was edited. Retained for inspection.")
        verify()
        send("delete_track", track)
        result["cleaned_up"] = True
    return json.dumps(result, indent=2)
