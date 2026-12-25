"""Unit tests for McpStdioBridgeServer, LocalLedgerStore (all 32 tools), and CLI."""

import io
import json
import os
import subprocess
import sys

import httpx

from assetaguard_mcp.catalog import get_tool_names
from assetaguard_mcp.client import AssetaGuardMcpClient
from assetaguard_mcp.local_store import LocalLedgerStore
from assetaguard_mcp.server import McpStdioBridgeServer

_ALL_32_TOOL_CALLS = {
    "list_assets": {"keyword": "Workstation", "maxResultCount": 5},
    "get_asset": {"id": "66666666-6666-4666-8666-666666666601"},
    "get_asset_by_code": {"assetCode": "AS-2026-0001"},
    "get_asset_by_epc": {"epcCode": "E28011700000020A1B2C0001"},
    "list_companies": {"isActive": True},
    "list_departments": {"keyword": "Studio"},
    "list_rooms": {"roomType": "Studio"},
    "lookup_rooms": {"keyword": "Workshop"},
    "list_users": {"filter": "Alice"},
    "list_dictionaries": {"types": "asset-status,lending-status"},
    "list_asset_categories": {},
    "list_procurements": {"requestCode": "PR-2026"},
    "get_procurement": {"id": "77777777-7777-4777-8777-777777777701"},
    "list_asset_transfers": {"keyword": "TR-2026"},
    "get_asset_transfer": {"id": "88888888-8888-4888-8888-888888888801"},
    "list_asset_lendings": {"keyword": "Alice"},
    "get_asset_lending": {"id": "99999999-9999-4999-8999-999999999901"},
    "list_inventory_tasks": {"taskCode": "INV-2026"},
    "get_inventory_task": {"id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaa01"},
    "get_inventory_task_records": {"taskId": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaa01"},
    "list_rental_vouchers": {"startDate": "2026-12-01"},
    "list_depreciation_periods": {"sorting": "periodCode desc"},
    "list_maintenance_tasks": {"isOverdue": True},
    "get_maintenance_task": {"id": "eeeeeeee-eeee-4eee-8eee-eeeeeeeeee01"},
    "list_maintenance_anomalies": {"severity": "High"},
    "get_maintenance_anomaly": {"id": "ffffffff-ffff-4fff-8fff-ffffffffff01"},
    "list_maintenance_repairs": {"status": "InRepair"},
    "get_maintenance_repair": {"id": "12121212-1212-4121-8121-121212121201"},
    "list_material_items": {"keyword": "Anti-Metal"},
    "get_material_item": {"id": "13131313-1313-4131-8131-131313131301"},
    "list_material_inbound_records": {"itemId": "13131313-1313-4131-8131-131313131301"},
    "list_material_outbound_records": {"keyword": "Bob"},
}


def test_all_32_tools_execute_in_local_demo_mode():
    assert set(_ALL_32_TOOL_CALLS.keys()) == set(get_tool_names())
    server = McpStdioBridgeServer(client=None)

    for idx, (tool_name, args) in enumerate(_ALL_32_TOOL_CALLS.items(), start=1):
        res = server.handle_message(
            {
                "jsonrpc": "2.0",
                "id": idx,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": args},
            }
        )
        assert res is not None, tool_name
        assert res["result"]["isError"] is False, f"{tool_name}: {res}"
        payload = json.loads(res["result"]["content"][0]["text"])
        assert payload["mode"] == "bundled-demo"
        assert payload["tool"] == tool_name
        assert payload["data"] is not None


def test_stdio_server_local_mode_and_write_guard():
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
    assert len(responses) == 5
    assert responses[0]["result"]["serverInfo"]["name"] == "assetaguard-mcp-client"
    assert responses[0]["result"]["serverInfo"]["version"] == "0.2.1"
    assert responses[1]["result"] == {}
    assert len(responses[2]["result"]["tools"]) == 32
    assert all(t["annotations"]["readOnlyHint"] is True for t in responses[2]["result"]["tools"])
    assert responses[3]["result"]["isError"] is False
    categories = json.loads(responses[3]["result"]["content"][0]["text"])["data"]
    assert len(categories) == 3
    assert responses[4]["result"]["isError"] is True
    assert "not allowed" in responses[4]["result"]["content"][0]["text"]


def test_local_ledger_custom_json_file(tmp_path, monkeypatch):
    custom = tmp_path / "custom.json"
    custom.write_text(
        json.dumps({"assets": [{"id": "00000000-0000-4000-8000-000000000001", "assetCode": "CUST-01", "epcCode": "EPC-CUST-01", "name": "Custom Scanner"}]}),
        encoding="utf-8",
    )
    monkeypatch.setenv("ASSETAGUARD_LEDGER_PATH", str(custom))
    store = LocalLedgerStore.from_default()
    res = store.execute("get_asset_by_code", {"assetCode": "CUST-01"})
    assert res["isError"] is False
    payload = json.loads(res["content"][0]["text"])
    assert payload["mode"] == "file:custom.json"
    assert payload["data"]["name"] == "Custom Scanner"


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


def test_all_32_tools_have_rich_english_descriptions_and_full_param_docs():
    from assetaguard_mcp.catalog import to_mcp_tool_definitions

    defs = to_mcp_tool_definitions()
    assert len(defs) == 32
    for d in defs:
        desc = d["description"]
        assert len(desc) >= 80, f"{d['name']} description too short: {desc}"
        assert "(只读)" not in desc and "(read-only)" not in desc.lower(), d["name"]
        props = d["inputSchema"]["properties"]
        for pname, pschema in props.items():
            assert pschema.get("description") and len(pschema["description"]) >= 15, f"{d['name']}.{pname} missing description"
            if pname == "maxResultCount":
                assert pschema.get("minimum") == 1 and pschema.get("maximum") == 100
            if pname == "skipCount":
                assert pschema.get("minimum") == 0
