"""Dependency-free MCP JSON-RPC 2.0 stdio server for AssetaGuard (32 read-only tools)."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO

from .catalog import get_tool_names, to_mcp_tool_definitions
from .client import AssetaGuardMcpClient, AssetaGuardMcpError, DEFAULT_PROTOCOL_VERSION
from .local_store import LocalLedgerStore

SERVER_NAME = "assetaguard-mcp-client"
SERVER_VERSION = "0.2.0"


class McpStdioBridgeServer:
    """Expose AssetaGuard's 32 read-only tools over MCP stdio.

    Execution modes:
    - Live on-premises mode: when `client` is provided (via ASSETAGUARD_MCP_URL/BASE_URL + TOKEN),
      forwards read-only tool calls to the licensed AssetaGuard `/integration-api/external/mcp` endpoint.
    - Local standalone mode (default): executes all 32 read-only tools directly in-process against
      `local_store` (a user-supplied JSON ledger via `ASSETAGUARD_LEDGER_PATH` or the bundled
      anonymized synthetic demo ledger).
    """

    def __init__(
        self,
        client: AssetaGuardMcpClient | None = None,
        local_store: LocalLedgerStore | None = None,
    ) -> None:
        self._client = client
        self._local_store = local_store if local_store is not None else LocalLedgerStore.from_default()
        self._initialized_upstream = False
        self._allowlist = get_tool_names()
        self._static_tools = to_mcp_tool_definitions()

    def _ensure_upstream_initialized(self) -> None:
        if self._client is not None and not self._initialized_upstream:
            self._client.initialize()
            self._initialized_upstream = True

    def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        """Process one JSON-RPC 2.0 request/notification; return None for notifications."""
        if not isinstance(message, dict):
            return self._error_response(None, -32600, "Invalid Request")

        method = message.get("method")
        req_id = message.get("id")
        is_notification = "id" not in message
        params = message.get("params") if isinstance(message.get("params"), dict) else {}

        if not isinstance(method, str):
            if is_notification:
                return None
            return self._error_response(req_id, -32600, "Invalid Request: missing method")

        if method == "notifications/initialized" or method.startswith("notifications/"):
            return None

        if method == "initialize":
            client_proto = params.get("protocolVersion")
            negotiated = (
                client_proto
                if isinstance(client_proto, str) and client_proto.strip()
                else DEFAULT_PROTOCOL_VERSION
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": negotiated,
                    "capabilities": {
                        "tools": {"listChanged": False},
                    },
                    "serverInfo": {
                        "name": SERVER_NAME,
                        "version": SERVER_VERSION,
                    },
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            if self._client is not None:
                try:
                    self._ensure_upstream_initialized()
                    upstream_result = self._client.list_tools()
                    return {"jsonrpc": "2.0", "id": req_id, "result": upstream_result}
                except AssetaGuardMcpError as exc:
                    return self._error_response(req_id, -32000, str(exc))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": self._static_tools},
            }

        if method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments")
            if not isinstance(tool_name, str) or not tool_name:
                return self._error_response(req_id, -32602, "Missing tool name")
            if arguments is None:
                arguments = {}
            if not isinstance(arguments, dict):
                return self._error_response(req_id, -32602, "Tool arguments must be an object")

            if tool_name not in self._allowlist:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": (
                                    f"Tool '{tool_name}' is not allowed. "
                                    "AssetaGuard MCP only exposes 32 strictly read-only tools."
                                ),
                            }
                        ],
                        "isError": True,
                    },
                }

            if self._client is None:
                local_result = self._local_store.execute(tool_name, arguments)
                return {"jsonrpc": "2.0", "id": req_id, "result": local_result}

            try:
                self._ensure_upstream_initialized()
                upstream_result = self._client.call_tool(tool_name, arguments)
                return {"jsonrpc": "2.0", "id": req_id, "result": upstream_result}
            except (AssetaGuardMcpError, ValueError) as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": str(exc)}],
                        "isError": True,
                    },
                }

        if is_notification:
            return None
        return self._error_response(req_id, -32601, f"Method not found: {method}")

    @staticmethod
    def _error_response(req_id: Any, code: int, message: str) -> dict[str, Any]:
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": code, "message": message},
        }

    def serve(
        self,
        stdin: TextIO | None = None,
        stdout: TextIO | None = None,
    ) -> None:
        """Run the line-delimited JSON-RPC stdio loop until EOF."""
        in_stream = stdin if stdin is not None else sys.stdin
        out_stream = stdout if stdout is not None else sys.stdout

        for stream in (in_stream, out_stream):
            reconfigure = getattr(stream, "reconfigure", None)
            if callable(reconfigure):
                try:
                    reconfigure(encoding="utf-8")
                except Exception:
                    pass

        for raw_line in in_stream:
            line = raw_line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                response = self._error_response(None, -32700, "Parse error")
            else:
                response = self.handle_message(message)

            if response is not None:
                out_stream.write(json.dumps(response, ensure_ascii=False) + "\n")
                out_stream.flush()
