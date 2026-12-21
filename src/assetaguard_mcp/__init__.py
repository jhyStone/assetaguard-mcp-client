"""Official MIT-licensed read-only MCP stdio bridge client for AssetaGuard."""

from .catalog import get_tool_names, list_tools, load_catalog, to_mcp_tool_definitions
from .client import AssetaGuardMcpClient, AssetaGuardMcpError, resolve_mcp_url
from .server import McpStdioBridgeServer

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "AssetaGuardMcpClient",
    "AssetaGuardMcpError",
    "McpStdioBridgeServer",
    "get_tool_names",
    "list_tools",
    "load_catalog",
    "resolve_mcp_url",
    "to_mcp_tool_definitions",
]
