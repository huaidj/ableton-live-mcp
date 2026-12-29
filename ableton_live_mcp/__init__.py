"""Ableton Live integration through the Model Context Protocol."""

__version__ = "1.8.1+fullapi.2.live13.1"

from .connection import AbletonConnection, get_ableton_connection  # noqa: F401

# Match only the Remote Script with the Live 13 clip guards.
BRIDGE_VERSION = "1.8.1+fullapi.2.live13.1"
