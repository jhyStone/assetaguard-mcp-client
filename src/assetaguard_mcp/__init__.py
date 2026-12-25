"""Official MIT-licensed runnable 32-tool read-only MCP server for AssetaGuard."""

from .catalog import get_tool_names, list_tools, load_catalog, to_mcp_tool_definitions
from .client import AssetaGuardMcpClient, AssetaGuardMcpError, resolve_mcp_url
from .local_store import LocalLedgerStore
from .server import McpStdioBridgeServer

__version__ = "0.2.1"

__all__ = [
    "__version__",
    "AssetaGuardMcpClient",
    "AssetaGuardMcpError",
    "LocalLedgerStore",
    "McpStdioBridgeServer",
    "get_tool_names",
    "list_tools",
    "load_catalog",
    "resolve_mcp_url",
    "to_mcp_tool_definitions",
]
