"""Unit tests for the bundled 32-tool AssetaGuard MCP catalog."""

from assetaguard_mcp.catalog import (
    get_tool_names,
    list_tools,
    load_catalog,
    to_mcp_tool_definitions,
)

FORBIDDEN_WRITE_PREFIXES = (
    "create_",
    "update_",
    "delete_",
    "remove_",
    "set_",
    "write_",
    "patch_",
    "approve_",
    "reject_",
    "submit_",
    "execute_",
)


def test_catalog_exact_counts_and_read_only():
    catalog = load_catalog()
    tools = list_tools()
    names = get_tool_names()

    assert catalog["tool_count"] == 32
    assert len(tools) == 32
    assert len(names) == 32
    assert sum(1 for t in tools if t.get("paged_guarded")) == 18
    assert sum(1 for t in tools if not t.get("paged_guarded")) == 14

    for tool in tools:
        assert tool["read_only"] is True
        assert not tool["name"].startswith(FORBIDDEN_WRITE_PREFIXES)


def test_mcp_tool_definitions_valid_schema():
    defs = to_mcp_tool_definitions()
    assert len(defs) == 32

    by_name = {d["name"]: d for d in defs}
    for name, tool_def in by_name.items():
        assert tool_def["inputSchema"]["type"] == "object"
        assert tool_def["inputSchema"]["additionalProperties"] is False
        assert tool_def["annotations"]["readOnlyHint"] is True
        assert tool_def["annotations"]["destructiveHint"] is False
        assert isinstance(tool_def["description"], str) and tool_def["description"]

    # Spot-check Guid required parameter and zero-param tool.
    assert "id" in by_name["get_asset"]["inputSchema"]["required"]
    assert by_name["get_asset"]["inputSchema"]["properties"]["id"]["format"] == "uuid"
    assert by_name["list_asset_categories"]["inputSchema"]["properties"] == {}
    assert "required" not in by_name["list_asset_categories"]["inputSchema"]
    # Spot-check enum mapping.
    assert by_name["list_assets"]["inputSchema"]["properties"]["assetClass"]["type"] == "string"
