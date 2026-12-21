"""Streamable HTTP JSON-RPC 2.0 client for AssetaGuard read-only MCP endpoints."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

from .catalog import get_tool_names

DEFAULT_MCP_PATH = "/integration-api/external/mcp"
DEFAULT_PROTOCOL_VERSION = "2025-03-26"
DEFAULT_TIMEOUT_SECONDS = 30.0


class AssetaGuardMcpError(RuntimeError):
    """Raised when an upstream MCP request fails or returns a protocol error."""


def resolve_mcp_url(
    mcp_url: str | None = None,
    base_url: str | None = None,
) -> str:
    """Resolve the full AssetaGuard MCP endpoint URL without modifying paths unnecessarily."""
    candidate = (mcp_url or os.getenv("ASSETAGUARD_MCP_URL") or "").strip()
    if candidate:
        return candidate.rstrip("/")

    base = (base_url or os.getenv("ASSETAGUARD_BASE_URL") or "").strip().rstrip("/")
    if base:
        if base.endswith(DEFAULT_MCP_PATH):
            return base
        return f"{base}{DEFAULT_MCP_PATH}"

    return ""


def _parse_mcp_payload(response: httpx.Response) -> dict[str, Any]:
    """Parse either application/json or text/event-stream MCP HTTP responses."""
    content_type = (response.headers.get("content-type") or "").lower()
    if "text/event-stream" in content_type:
        last_payload: dict[str, Any] | None = None
        for line in response.text.splitlines():
            stripped = line.strip()
            if not stripped.startswith("data:"):
                continue
            raw_json = stripped[5:].strip()
            if not raw_json or raw_json == "[DONE]":
                continue
            parsed = json.loads(raw_json)
            if isinstance(parsed, dict):
                last_payload = parsed
        if last_payload is None:
            raise AssetaGuardMcpError("Empty or unparseable SSE response from MCP endpoint.")
        return last_payload

    try:
        parsed = response.json()
    except json.JSONDecodeError as exc:
        raise AssetaGuardMcpError("Invalid JSON response from MCP endpoint.") from exc

    if not isinstance(parsed, dict):
        raise AssetaGuardMcpError("Expected a JSON object response from MCP endpoint.")
    return parsed


class AssetaGuardMcpClient:
    """Read-only Streamable HTTP client targeting a licensed AssetaGuard on-prem /mcp endpoint."""

    def __init__(
        self,
        mcp_url: str | None = None,
        token: str | None = None,
        *,
        base_url: str | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        verify_ssl: bool = True,
        protocol_version: str = DEFAULT_PROTOCOL_VERSION,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        resolved_url = resolve_mcp_url(mcp_url=mcp_url, base_url=base_url)
        if not resolved_url:
            raise ValueError(
                "Missing MCP endpoint URL. Provide mcp_url/base_url or set "
                "ASSETAGUARD_MCP_URL / ASSETAGUARD_BASE_URL."
            )
        if not resolved_url.startswith(("https://", "http://")):
            raise ValueError("MCP endpoint URL must start with http:// or https://.")

        resolved_token = (
            token if token is not None else os.getenv("ASSETAGUARD_MCP_TOKEN") or ""
        ).strip()
        if not resolved_token:
            raise ValueError(
                "Missing Bearer token. Provide token or set ASSETAGUARD_MCP_TOKEN."
            )

        self.mcp_url = resolved_url
        self._token = resolved_token
        self.protocol_version = protocol_version
        self._session_id: str | None = None
        self._next_id = 1
        self._allowlist = get_tool_names()
        self._client = httpx.Client(
            timeout=timeout,
            verify=verify_ssl,
            transport=transport,
        )

    @classmethod
    def from_env(
        cls,
        *,
        timeout: float | None = None,
        verify_ssl: bool | None = None,
    ) -> AssetaGuardMcpClient | None:
        """Build a client from environment variables, or return None if unconfigured."""
        url = resolve_mcp_url()
        token = (os.getenv("ASSETAGUARD_MCP_TOKEN") or "").strip()
        if not url or not token:
            return None

        resolved_timeout = timeout
        if resolved_timeout is None:
            env_timeout = (os.getenv("ASSETAGUARD_TIMEOUT") or "").strip()
            try:
                resolved_timeout = float(env_timeout) if env_timeout else DEFAULT_TIMEOUT_SECONDS
            except ValueError:
                resolved_timeout = DEFAULT_TIMEOUT_SECONDS

        resolved_verify = verify_ssl
        if resolved_verify is None:
            env_verify = (os.getenv("ASSETAGUARD_VERIFY_SSL") or "true").strip().lower()
            resolved_verify = env_verify not in ("0", "false", "no", "off")

        return cls(
            mcp_url=url,
            token=token,
            timeout=resolved_timeout,
            verify_ssl=resolved_verify,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> AssetaGuardMcpClient:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self._token}",
        }
        if self._session_id:
            headers["Mcp-Session-Id"] = self._session_id
        return headers

    def _rpc(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        req_id = self._next_id
        self._next_id += 1
        body: dict[str, Any] = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": method,
        }
        if params is not None:
            body["params"] = params

        try:
            response = self._client.post(self.mcp_url, headers=self._headers(), json=body)
        except httpx.HTTPError as exc:
            raise AssetaGuardMcpError(
                f"Network error calling {method} on MCP endpoint ({type(exc).__name__})."
            ) from exc

        session_header = response.headers.get("mcp-session-id")
        if session_header:
            self._session_id = session_header

        if response.status_code >= 400:
            raise AssetaGuardMcpError(
                f"Upstream MCP server returned HTTP {response.status_code} for {method}."
            )

        payload = _parse_mcp_payload(response)
        if "error" in payload and payload["error"] is not None:
            err = payload["error"]
            if isinstance(err, dict):
                code = err.get("code", "unknown")
                message = err.get("message", "Unknown MCP error")
                raise AssetaGuardMcpError(f"MCP error {code}: {message}")
            raise AssetaGuardMcpError(f"MCP error: {err}")

        result = payload.get("result")
        if not isinstance(result, dict):
            return {"raw": result}
        return result

    def _notify(self, method: str, params: dict[str, Any] | None = None) -> None:
        body: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        try:
            response = self._client.post(self.mcp_url, headers=self._headers(), json=body)
            session_header = response.headers.get("mcp-session-id")
            if session_header:
                self._session_id = session_header
        except httpx.HTTPError:
            # Best-effort notification; do not break session init if server ignores it.
            return

    def initialize(self) -> dict[str, Any]:
        """Perform the MCP initialize handshake and send notifications/initialized."""
        result = self._rpc(
            "initialize",
            {
                "protocolVersion": self.protocol_version,
                "capabilities": {},
                "clientInfo": {
                    "name": "assetaguard-mcp-client",
                    "version": "0.1.0",
                },
            },
        )
        self._notify("notifications/initialized")
        return result

    def list_tools(self) -> dict[str, Any]:
        """Query tools/list on the upstream licensed AssetaGuard MCP Server."""
        return self._rpc("tools/list")

    def call_tool(
        self,
        name: str,
        arguments: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Invoke a strictly read-only allowlisted MCP tool on the upstream server."""
        if name not in self._allowlist:
            raise ValueError(
                f"Tool '{name}' is not in the 32-tool read-only AssetaGuard allowlist."
            )
        return self._rpc(
            "tools/call",
            {
                "name": name,
                "arguments": arguments if arguments is not None else {},
            },
        )

    def health_check(self) -> dict[str, Any]:
        """Run initialize + tools/list and return a sanitized connectivity summary."""
        init_result = self.initialize()
        tools_result = self.list_tools()
        tools = tools_result.get("tools") if isinstance(tools_result, dict) else []
        tool_count = len(tools) if isinstance(tools, list) else 0
        return {
            "ok": True,
            "endpoint": self.mcp_url,
            "protocolVersion": init_result.get("protocolVersion"),
            "serverInfo": init_result.get("serverInfo"),
            "visibleToolCount": tool_count,
        }
