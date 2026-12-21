"""Unit tests for AssetaGuardMcpClient Streamable HTTP handling."""

import json

import httpx
import pytest

from assetaguard_mcp.client import (
    DEFAULT_MCP_PATH,
    AssetaGuardMcpClient,
    AssetaGuardMcpError,
    resolve_mcp_url,
)


def test_resolve_mcp_url_appends_default_path():
    assert resolve_mcp_url(base_url="https://example.invalid/") == (
        f"https://example.invalid{DEFAULT_MCP_PATH}"
    )
    assert resolve_mcp_url(
        base_url=f"https://example.invalid{DEFAULT_MCP_PATH}"
    ) == f"https://example.invalid{DEFAULT_MCP_PATH}"
    assert resolve_mcp_url(mcp_url="https://example.invalid/custom/mcp/") == (
        "https://example.invalid/custom/mcp"
    )


def test_client_json_session_and_allowlist():
    captured_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_requests.append(request)
        body = json.loads(request.content.decode("utf-8"))
        method = body.get("method")
        if method == "initialize":
            return httpx.Response(
                200,
                headers={"mcp-session-id": "sess-123"},
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "protocolVersion": "2025-03-26",
                        "serverInfo": {"name": "assetaguard-test", "version": "1.0"},
                    },
                },
            )
        if method == "notifications/initialized":
            return httpx.Response(202, text="")
        if method == "tools/call":
            assert request.headers.get("mcp-session-id") == "sess-123"
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "content": [{"type": "text", "text": "ok"}],
                        "isError": False,
                    },
                },
            )
        return httpx.Response(
            200,
            json={"jsonrpc": "2.0", "id": body["id"], "result": {"tools": []}},
        )

    transport = httpx.MockTransport(handler)
    with AssetaGuardMcpClient(
        mcp_url="https://example.invalid/integration-api/external/mcp",
        token="test-readonly-token",
        transport=transport,
    ) as client:
        init_res = client.initialize()
        assert init_res["protocolVersion"] == "2025-03-26"
        call_res = client.call_tool("list_asset_categories", {})
        assert call_res["isError"] is False
        assert captured_requests[0].headers["authorization"] == "Bearer test-readonly-token"

        with pytest.raises(ValueError, match="allowlist"):
            client.call_tool("delete_asset", {"id": "00000000-0000-0000-0000-000000000000"})

        health = client.health_check()
        assert health["ok"] is True
        assert health["visibleToolCount"] == 0


def test_client_parses_sse_response_and_http_error():
    def sse_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if body.get("method") == "tools/list":
            payload = json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {"tools": [{"name": "list_assets"}]},
                }
            )
            return httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                text=f"event: message\ndata: {payload}\n\n",
            )
        return httpx.Response(401, text="Unauthorized")

    transport = httpx.MockTransport(sse_handler)
    with AssetaGuardMcpClient(
        mcp_url="https://example.invalid/integration-api/external/mcp",
        token="test-readonly-token",
        transport=transport,
    ) as client:
        tools_res = client.list_tools()
        assert tools_res["tools"][0]["name"] == "list_assets"

        with pytest.raises(AssetaGuardMcpError, match="HTTP 401"):
            client.initialize()
