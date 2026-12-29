"""Export the enabled read-only tool contract as deterministic JSON, without connecting to Live."""

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ableton_live_mcp import tools  # noqa: E402, F401
from ableton_live_mcp.app import mcp  # noqa: E402
from ableton_live_mcp.catalog import contract  # noqa: E402
from ableton_live_mcp.tools._groups import tool_groups  # noqa: E402


def catalogue():
    groups = tool_groups()
    result = contract(asyncio.run(mcp.list_tools()))
    for tool in result["tools"]:
        tool["group"] = groups[tool["name"]]
        tool.setdefault("annotations", {})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    payload = json.dumps(catalogue(), indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(payload, encoding="utf-8", newline="\n")
    else:
        print(payload, end="")
