"""Static read-only 32-tool schema catalog for AssetaGuard MCP Server."""

from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Any

_CATALOG_RELATIVE_PATH = ("data", "tools_catalog_32.json")

_READ_ONLY_ANNOTATIONS: dict[str, bool] = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, Any]:
    """Load and return the bundled 32-tool AssetaGuard MCP catalog."""
    resource = resources.files("assetaguard_mcp").joinpath(*_CATALOG_RELATIVE_PATH)
    data = json.loads(resource.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("tools"), list):
        raise ValueError("Bundled AssetaGuard MCP catalog has an invalid format.")
    return data


def list_tools() -> list[dict[str, Any]]:
    """Return a list copy of the 32 catalog tool descriptors."""
    return [dict(tool) for tool in load_catalog()["tools"]]


@lru_cache(maxsize=1)
def get_tool_names() -> frozenset[str]:
    """Return the immutable allowlist of the 32 read-only MCP tool names."""
    return frozenset(str(tool["name"]) for tool in load_catalog()["tools"])


def _map_csharp_type_to_schema(param: dict[str, Any]) -> dict[str, Any]:
    """Convert a C# parameter descriptor from the catalog into JSON Schema."""
    raw_type = str(param.get("type") or "string").strip()
    is_nullable = bool(param.get("nullable")) or raw_type.endswith("?")
    base_type = raw_type.rstrip("?").strip()
    lower = base_type.lower()

    schema: dict[str, Any]
    if lower == "string":
        schema = {"type": "string"}
    elif lower in ("int", "int32", "int64", "long"):
        schema = {"type": "integer"}
    elif lower in ("decimal", "double", "float", "number"):
        schema = {"type": "number"}
    elif lower in ("bool", "boolean"):
        schema = {"type": "boolean"}
    elif lower == "guid":
        schema = {"type": "string", "format": "uuid"}
    elif lower in ("datetime", "datetimeoffset"):
        schema = {"type": "string", "format": "date-time"}
    else:
        # Upstream C# enum type (e.g., AssetClass, MaintenanceStatus).
        schema = {
            "type": "string",
            "description": f"Enum value ({base_type}).",
        }

    default_raw = param.get("default")
    if default_raw is not None and str(default_raw).lower() != "null":
        if schema.get("type") == "integer":
            try:
                schema["default"] = int(default_raw)
            except (TypeError, ValueError):
                pass
        elif schema.get("type") == "boolean":
            schema["default"] = str(default_raw).lower() == "true"
        elif schema.get("type") == "number":
            try:
                schema["default"] = float(default_raw)
            except (TypeError, ValueError):
                pass
        else:
            schema["default"] = default_raw

    if is_nullable:
        schema["nullable"] = True

    return schema


def to_mcp_tool_definitions() -> list[dict[str, Any]]:
    """Convert the 32 catalog entries into standard MCP tools/list definitions."""
    definitions: list[dict[str, Any]] = []
    for tool in load_catalog()["tools"]:
        properties: dict[str, Any] = {}
        required: list[str] = []

        for param in tool.get("parameters", []):
            name = str(param["name"])
            properties[name] = _map_csharp_type_to_schema(param)
            raw_type = str(param.get("type") or "")
            is_nullable = bool(param.get("nullable")) or raw_type.endswith("?")
            has_default = param.get("default") is not None
            if not is_nullable and not has_default:
                required.append(name)

        input_schema: dict[str, Any] = {
            "type": "object",
            "properties": properties,
            "additionalProperties": False,
        }
        if required:
            input_schema["required"] = required

        definitions.append(
            {
                "name": str(tool["name"]),
                "description": str(tool.get("description_zh") or ""),
                "inputSchema": input_schema,
                "annotations": dict(_READ_ONLY_ANNOTATIONS),
            }
        )
    return definitions
