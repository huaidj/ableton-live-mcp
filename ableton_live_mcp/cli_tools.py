"""One-shot and line-oriented clients for the same tools registered by FastMCP."""

import asyncio
import json
import math
import sys

from . import __version__
from .catalog import allowed
from .catalog import cli_policy as _policy


class UsageError(ValueError):
    """No request was dispatched for this input."""


def _emit(**payload):
    # ASCII escapes make JSONL round-trip on legacy Windows consoles too.
    print(json.dumps(payload, allow_nan=False, separators=(",", ":")), flush=True)


def _error(code, message, **details):
    _emit(ok=False, error={"code": code, "message": str(message)}, **details)
    return 2 if code == "invalid_request" else 1


def _object(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate argument {key!r}")
            result[key] = value
        return result

    def number(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ValueError("Expected a finite JSON number")
        return parsed

    try:
        value = json.loads(raw, object_pairs_hook=pairs, parse_constant=number, parse_float=number)
    except (ValueError, RecursionError) as exc:
        raise UsageError(f"Invalid JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise UsageError("Expected a JSON object")
    return value


def _check(tool, args):
    from jsonschema import Draft202012Validator

    if not allowed(tool):
        raise UsageError("read-only profile: tool denied")
    if not isinstance(args, dict):
        raise UsageError("arguments must be a JSON object")
    schema = dict(tool.inputSchema, additionalProperties=False)
    error = next(Draft202012Validator(schema).iter_errors(args), None)
    if error:
        raise UsageError(f"{error.json_path}: {error.message}")


def _decode(response):
    # FastMCP returns (content, structuredContent) for annotated str tools.
    if isinstance(response, tuple):
        response = response[1]
    if isinstance(response, dict):
        value = response["result"] if response.keys() == {"result"} else response
    else:
        if len(response) != 1 or not hasattr(response[0], "text"):
            raise RuntimeError("Unexpected MCP response format")
        value = response[0].text
    if isinstance(value, str) and value.lstrip().startswith(("{", "[")):
        try:
            return json.loads(value)
        except ValueError:
            pass  # Preserve human-readable tool messages verbatim.
    return value


def _failure(value):
    if not isinstance(value, dict):
        return None
    status = value.get("status")
    if status in (
        "error",
        "unsupported",
        "partial",
        "batch_failed",
        "apply_failed",
        "readback_failed",
        "verification_failed",
        "failed",
    ):
        return status
    if value.get("error") or any(
        value.get(key) is False for key in ("ok", "verified", "expected_hash_matches")
    ):
        return "tool_error"
    return None


async def _invoke(mcp, catalog, request):
    name = request.get("tool")
    context = {"tool": name}
    if "id" in request:
        context["id"] = request["id"]
    try:
        if request.keys() - {"tool", "arguments", "id"}:
            raise UsageError("Session fields are tool, arguments and optional id")
        if not isinstance(name, str) or name not in catalog:
            raise UsageError(f"Unknown or disabled tool: {name!r}")
        args = request.get("arguments", {})
        _check(catalog[name], args)
    except UsageError as exc:
        return _error("invalid_request", exc, **context)
    try:
        value = _decode(await mcp.call_tool(name, args))
        failure = _failure(value)
        if failure:
            reason = value.get("detail") or value.get("reason") or value.get("error") or failure
            return _error(failure, reason, result=value, **context)
        _emit(ok=True, result=value, **context)
        return 0
    except Exception as exc:
        # A transport error does not establish whether a write reached Live.
        return _error("execution_failed", exc, **context)


async def _run(command, tool=None, args=None, stdin=False, write=False):
    from . import tools  # noqa: F401  Registers the selected tool groups.
    from .app import mcp
    from .connection import disconnect_ableton
    from .lom_backend import cleanup

    if write:
        raise UsageError("read-only profile: --write is disabled")
    catalog = {item.name: item for item in await mcp.list_tools()}
    if command == "catalog":
        from .catalog import contract

        _emit(ok=True, result=contract(catalog.values()))
        return 0
    if command == "list":
        _emit(ok=True, version=__version__, count=len(catalog), result=sorted(catalog))
        return 0
    if command == "describe":
        if tool not in catalog:
            raise UsageError(f"Unknown or disabled tool: {tool!r}")
        item = catalog[tool]
        _emit(
            ok=True,
            version=__version__,
            cliPolicy=_policy(item),
            result=item.model_dump(mode="json", by_alias=True, exclude_none=True),
        )
        return 0
    try:
        if command == "call":
            raw = args if args is not None else "{}"
            if stdin:
                raw = getattr(sys.stdin, "buffer", sys.stdin).read()
            arguments = _object(raw)
            return await _invoke(mcp, catalog, {"tool": tool, "arguments": arguments})
        # Stop at the first failure: later commands may depend on the previous edit.
        stream = getattr(sys.stdin, "buffer", sys.stdin)
        while line := await asyncio.to_thread(stream.readline):
            if line.strip():
                status = await _invoke(mcp, catalog, _object(line))
                if status:
                    return status
        return 0
    finally:
        try:
            cleanup()
        finally:
            disconnect_ableton()


def run_tools(**options):
    try:
        return asyncio.run(_run(**options))
    except UsageError as exc:
        return _error("invalid_request", exc)
    except Exception as exc:
        return _error("client_error", exc)
