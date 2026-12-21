"""Unit tests for McpStdioBridgeServer and CLI."""

import io
import json
import os
import subprocess
import sys

import httpx

from assetaguard_mcp.client import AssetaGuardMcpClient
from assetaguard_mcp.server import McpStdioBridgeServer


def test_stdio_server_offline_inspection_mode():
    server = McpStdioBridgeServer(client=None)
    requests = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "ping"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "list_asset_categories", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "delete_asset", "arguments": {}}},
    ]
    stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
    stdout = io.StringIO()
    server.serve(stdin=stdin, stdout=stdout)

    responses = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
    assert len(responses) == 5  # notification produces no response
    assert responses[0]["result"]["serverInfo"]["name"] == "assetaguard-mcp-client"
    assert responses[1]["result"] == {}
    assert len(responses[2]["result"]["tools"]) == 32
    assert all(t["annotations"]["readOnlyHint"] is True for t in responses[2]["result"]["tools"])
    assert responses[3]["result"]["isError"] is True
    assert "ASSETAGUARD_MCP_URL" in responses[3]["result"]["content"][0]["text"]
    assert responses[4]["result"]["isError"] is True
    assert "not allowed" in responses[4]["result"]["content"][0]["text"]


def test_stdio_server_live_proxy_forwarding():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if body.get("method") == "initialize":
            return httpx.Response(
                200,
                json={"jsonrpc": "2.0", "id": body["id"], "result": {"protocolVersion": "2025-03-26"}},
            )
        if body.get("method") == "notifications/initialized":
            return httpx.Response(202, text="")
        if body.get("method") == "tools/call":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "content": [{"type": "text", "text": f"proxied:{body['params']['name']}"}],
                        "isError": False,
                    },
                },
            )
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": {"tools": []}})

    client = AssetaGuardMcpClient(
        mcp_url="https://example.invalid/integration-api/external/mcp",
        token="test-readonly-token",
        transport=httpx.MockTransport(handler),
    )
    server = McpStdioBridgeServer(client=client)
    res = server.handle_message(
        {
            "jsonrpc": "2.0",
            "id": 9,
            "method": "tools/call",
            "params": {"name": "list_assets", "arguments": {"maxResultCount": 5}},
        }
    )
    client.close()
    assert res is not None
    assert res["result"]["isError"] is False
    assert res["result"]["content"][0]["text"] == "proxied:list_assets"


def test_cli_list_tools_json_subprocess():
    pkg_src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
    env = dict(os.environ)
    env["PYTHONPATH"] = pkg_src
    proc = subprocess.run(
        [sys.executable, "-m", "assetaguard_mcp.cli", "list-tools", "--json"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["tool_count"] == 32
    assert len(payload["tools"]) == 32
