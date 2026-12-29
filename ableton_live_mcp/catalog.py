"""Offline contract shared by stdio, CLI and the agent skill."""

from . import __version__
from .lom_catalog import LomCatalog

# Reviewed names only. New tools stay inaccessible even if annotated as reads.
READ_TOOLS = frozenset(
    {
        "adg_analyze",
        "adg_edition",
        "adg_summary",
        "als_details",
        "als_detect_key",
        "als_diff",
        "als_extract_midi",
        "als_find_unfinished",
        "als_list_tracks",
        "als_summary",
        "analyze_audio_file",
        "analyze_mix",
        "describe_capabilities",
        "describe_device",
        "detect_clip_key",
        "detect_session_key",
        "detect_track_key",
        "get_arrangement_clips",
        "get_browser_items_at_path",
        "get_browser_tree",
        "get_clip_automation_snapshot",
        "get_clip_info",
        "get_clip_notes",
        "get_clip_snapshot",
        "get_device_parameters",
        "get_device_routing",
        "get_device_test_state",
        "get_drum_pads",
        "get_grooves",
        "get_group_info",
        "get_locators",
        "get_master_device_parameters",
        "get_master_meters",
        "get_max_device_info",
        "get_parameter_samples",
        "get_rack_chains",
        "get_return_device_parameters",
        "get_return_tracks",
        "get_scale_info",
        "get_session_info",
        "get_session_snapshot",
        "get_test_context",
        "get_track_info",
        "get_track_meters",
        "get_track_routing",
        "list_known_devices",
        "list_recipes",
        "lom_capabilities",
        "lom_describe",
        "lom_get",
        "lom_resolve",
        "search_browser",
        "session_diff",
        "verify_saved_set",
    }
)
PROFILE = "read-only"


def allowed(tool):
    hints = tool.annotations
    return (
        tool.name in READ_TOOLS
        and hints is not None
        and hints.readOnlyHint is True
        and hints.destructiveHint is not True
    )


BLOCKED = {"undo", "redo", "save_set"}
_PREVIEW = {
    "lom_call",
    "lom_set",
    "modify_notes_by_id",
    "set_test_device_parameter",
    "set_plugin_editor_state",
}
_SUBSCRIPTIONS = {"lom_observe", "lom_poll", "lom_unobserve"}


def cli_policy(tool):
    if tool.name in BLOCKED:
        return "blocked"
    if tool.name in _PREVIEW:
        return "preview"
    if tool.name in _SUBSCRIPTIONS:
        return "session"
    if allowed(tool):
        return "read"
    return "write"


def contract(items):
    entries = [
        {
            **item.model_dump(mode="json", by_alias=True, exclude_none=True),
            "cliPolicy": cli_policy(item),
        }
        for item in sorted(items, key=lambda item: item.name)
        if allowed(item)
    ]
    result = {
        "contractVersion": 1,
        "profile": PROFILE,
        "writesAllowed": False,
        "version": __version__,
        "toolCount": len(entries),
        "tools": entries,
    }
    if any(item["name"] == "lom_describe" for item in entries):
        schema = LomCatalog().schema
        result["lom"] = {
            "source": schema["source"],
            "documentationLiveVersion": schema["documentation_live_version"],
            "targetLiveVersion": "12.4.17",
            "runtimeVerified": False,
            "enabledOperations": ["get"] if any(t["name"] == "lom_get" for t in entries) else [],
            "members": {
                object_type: {name: member["access"] for name, member in obj["members"].items()}
                for object_type, obj in schema["objects"].items()
            },
        }
    return result
