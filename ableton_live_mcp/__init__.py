"""Ableton Live integration through the Model Context Protocol."""

__version__ = "1.8.1+fullapi.2.agent.1"

from .connection import AbletonConnection, get_ableton_connection  # noqa: F401

# Agent-only updates keep the byte-identical Live payload compatible.
BRIDGE_VERSION = "1.8.1+fullapi.2"
