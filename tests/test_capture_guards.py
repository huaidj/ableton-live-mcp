"""Regressions found during isolated Live testing. No host required."""

import json

import pytest

from ableton_live_mcp import lom_backend
from ableton_live_mcp.tools import audio, session
from ableton_live_mcp.tools import bounce_guard as guard


class Fake:
    def __init__(self):
        self.calls = []
        self.capture = False
        self.position = 48
        self.start = 48
        self.armed = False

    def send_command(self, name, params=None):
        self.calls.append(name)
        if name == "get_session_info":
            return {"tempo": 120}
        if name == "get_session_snapshot":
            tracks = [{"index": 0, "name": "Tone", "armed": self.armed}]
            if self.capture:
                tracks.append({"index": 1, "name": "Bounce", "armed": True})
            return {"tracks": tracks}
        if name == "create_audio_track":
            self.capture = True
            return {"index": 1}
        if name == "set_current_song_time":
            self.position = params["time"]
        if name == "get_track_routing":
            return {"input_routing_type": {"display_name": "Tone"}, "monitoring": 2}
        if name == "get_track_info":
            return {"name": "Bounce", "clip_slots": []}
        if name == "get_arrangement_clips":
            return {
                "clips": [
                    {
                        "file_path": "take.wav",
                        "start_time": 240,
                        "end_time": 244,
                        "is_audio_clip": True,
                    }
                ]
            }
        return {}


@pytest.fixture
def host(monkeypatch):
    fake = Fake()

    def dispatch(payload, backend):
        assert backend == "python"
        if payload["op"] == "resolve":
            return {"status": "ok", "target": {"identity": payload["path"]}}
        if payload["op"] == "set":
            assert payload["member"] == "start_time"
            assert payload["expected_value"] == fake.start
            assert payload["expected_identity"] == "live_set"
            fake.start = payload["value"]
            return {"status": "ok"}
        v = {"start_time": fake.start, "current_song_time": fake.position}.get(
            payload["member"], False
        )
        return {"status": "ok", "value": v}

    monkeypatch.setattr(guard, "dispatch", dispatch)
    monkeypatch.setattr(audio, "get_ableton_connection", lambda: fake)
    monkeypatch.setattr(audio.time, "sleep", lambda seconds: None)
    return fake


def test_start_time_and_playhead_are_distinct(host):
    result = json.loads(audio.record_section(None, 240, 243, "Tone"))
    assert host.position == host.start == 240
    assert result["cleaned_up"] and result["end_time"] == 244
    assert host.calls.index("set_track_monitoring") < host.calls.index("set_track_arm")
    assert host.calls.count("set_record_mode") == 2
    assert host.calls.index("stop_playback") < host.calls.index("delete_track")


def test_no_record_when_position_did_not_move(host, monkeypatch):
    original = guard.read
    monkeypatch.setattr(guard, "read", lambda key: 48 if key == "start_time" else original(key))
    with pytest.raises(RuntimeError, match="start_time"):
        audio.record_section(None, 240, 243, "Tone")
    assert "create_audio_track" not in host.calls


@pytest.mark.parametrize("source", ["Ext. In", "Unknown", "Tone"])
def test_no_external_or_armed_track(host, source):
    host.armed = source == "Tone"
    with pytest.raises(ValueError):
        audio.record_section(None, 240, 243, source)
    assert "set_current_song_time" not in host.calls


def test_stop_on_interrupted_capture(host, monkeypatch):
    def interrupt(_):
        raise TimeoutError()

    monkeypatch.setattr(audio.time, "sleep", interrupt)
    with pytest.raises(TimeoutError):
        audio.record_section(None, 240, 243, "Tone")
    assert host.calls[-3:] == ["set_record_mode", "stop_playback", "set_track_arm"]
    assert "delete_track" not in host.calls


def test_no_cleanup_on_changed_track(host):
    with pytest.raises(RuntimeError, match="changed"):
        guard.verify("live_set", 1, "other")


def test_empty_midi_buffer_does_not_claim_success(monkeypatch):
    monkeypatch.setattr(lom_backend, "dispatch", lambda *a: {"status": "ok", "value": False})
    monkeypatch.setattr(session, "get_ableton_connection", lambda: pytest.fail("capture sent"))
    assert json.loads(session.capture_midi(None))["written"] is False
