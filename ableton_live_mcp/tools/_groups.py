"""Single source of truth for the toolset groups (ABLETON_TOOLSETS).

A group is a *domain*, which may span several tool modules (e.g. the `generators`
domain covers the basic, advanced, and motif generators). Both the module loader
(`tools/__init__.py`) and `describe_capabilities` (`analysis.py`) read from here,
so adding a module means editing one place and the two stay in sync.
"""

import inspect
import sys

# group -> the tool modules that implement it.
GROUP_MODULES = {
    "lom": ["lom"],
    "session": ["session"],
    "tracks": ["tracks"],
    "clips": ["clips"],
    "devices": ["devices", "device_kb"],
    "browser": ["browser"],
    "arrangement": ["arrangement"],
    "generators": ["generators", "generators_advanced", "motif"],
    "audio": ["audio"],
    "analysis": ["analysis", "keys", "audio_analysis", "test_interfaces"],
    "offline": ["offline", "offline_racks"],
    "recipes": ["recipes"],
    "prompts": ["prompts"],
}


def tool_groups():
    """Index module-defined functions without importing disabled toolsets."""
    result = {}
    for group, modules in GROUP_MODULES.items():
        for name in modules:
            module = sys.modules.get(f"{__package__}.{name}")
            if module is None:
                continue
            for key, value in vars(module).items():
                if inspect.isfunction(value) and value.__module__ == module.__name__:
                    result[key] = group
    return result
