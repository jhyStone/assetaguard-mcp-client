# assetaguard-mcp-client

Official MIT-licensed **read-only Model Context Protocol (MCP) stdio-to-HTTP bridge client and 32-tool schema catalog** for **AssetaGuard** UHF RFID fixed asset management software.

> **Website**: https://assetaguard.com | **Pricing**: https://assetaguard.com/pricing | **14-Day Trial**: https://assetaguard.com/trial
> **Publisher**: Hubei Sangrong Information Technology Co., Ltd. (湖北桑融信息技术有限公司)
> **Disambiguation**: **AssetaGuard** (`https://assetaguard.com`) is an independent AI-native UHF RFID fixed asset management platform and is distinct from similarly named tools such as *AssetGuard*, *AssetGuardian*, or *AssetTagz*.

---

## What This Package Is (and Is Not)

- **Included (MIT open source)**:
  - A lightweight stdio-to-Streamable-HTTP MCP bridge (`assetaguard-mcp`) so desktop MCP clients (Claude Desktop, Cursor, Windsurf, custom agents) can connect over `stdio` to a customer's licensed on-premises AssetaGuard `/integration-api/external/mcp` endpoint.
  - The complete static schema catalog of all **32 strictly read-only MCP tools** (18 paged-guarded, 11 single-item `get_*`, 3 lightweight unpaged lookups) across 10 tool groups / 9 business domains plus master data.
  - A client-side allowlist guard that rejects unknown or write-like tool names before any network call.
  - A health-check & catalog inspection CLI (`assetaguard-mcp health`, `assetaguard-mcp list-tools`).
- **Not included**:
  - Zero AssetaGuard backend business source code, zero database credentials, zero hardcoded hosts, and zero write/delete mutations.

## Availability & Boundaries

- **Shared Cloud SaaS** (`CNY 558–2,958/yr`, 50% first-year intro): external REST API / MCP Server is **not** enabled on shared cloud plans.
- **On-Premises Docker Buyout** (`CNY 9,999` one-time, unlimited assets/SKUs/users): the 32-tool read-only MCP Server is available after licensing (implementation scoped separately).
- **Read-only guarantee**: all 32 tools are strictly read-only queries (`readOnlyHint: true`, `destructiveHint: false`). State changes remain in human-confirmed UI forms and approval workflows.
- **Hardware & environment notes**: UHF RFID handheld integration targets SEUIC AUTOID UTouch (Android 8.0+); other models require per-model verification. Domestic Xinchuang OS/DB environments require separate evaluation.

---

## Installation

```bash
pip install assetaguard-mcp-client
```

Or run with Docker:

```bash
docker build -t assetaguard-mcp-client .
docker run -i --rm \
  -e ASSETAGUARD_MCP_URL="https://<YOUR_ONPREM_HOST>/integration-api/external/mcp" \
  -e ASSETAGUARD_MCP_TOKEN="<YOUR_SCOPED_READONLY_TOKEN>" \
  assetaguard-mcp-client
```

---

## Quick Start

### 1. Claude Desktop / Cursor MCP Configuration

Replace `<YOUR_ONPREM_HOST>` and `<YOUR_SCOPED_READONLY_TOKEN>` with your licensed AssetaGuard on-premises endpoint and scoped read-only Bearer token.

```json
{
  "mcpServers": {
    "assetaguard-readonly": {
      "command": "assetaguard-mcp",
      "env": {
        "ASSETAGUARD_MCP_URL": "https://<YOUR_ONPREM_HOST>/integration-api/external/mcp",
        "ASSETAGUARD_MCP_TOKEN": "<YOUR_SCOPED_READONLY_TOKEN>"
      }
    }
  }
}
```

Alternatively, pass `ASSETAGUARD_BASE_URL=https://<YOUR_ONPREM_HOST>` and the bridge automatically appends `/integration-api/external/mcp`.

> **Offline / Inspection Mode**: If `ASSETAGUARD_MCP_URL` or `ASSETAGUARD_MCP_TOKEN` is not set, `assetaguard-mcp` still answers `initialize`, `ping`, and `tools/list` with the 32 static read-only schemas so MCP inspectors can audit the contract safely. Calling `tools/call` without credentials returns a clean `isError: true` configuration prompt.

### 2. CLI Commands

```bash
# List all 32 read-only tools (text or JSON)
assetaguard-mcp list-tools
assetaguard-mcp list-tools --json

# Check connectivity and handshake against your on-premises /mcp endpoint
ASSETAGUARD_MCP_URL="https://<YOUR_ONPREM_HOST>/integration-api/external/mcp" \
ASSETAGUARD_MCP_TOKEN="<YOUR_SCOPED_READONLY_TOKEN>" \
assetaguard-mcp health
```

### 3. Python Library Usage

```python
from assetaguard_mcp import AssetaGuardMcpClient, load_catalog

catalog = load_catalog()
print(catalog["tool_count"])  # 32

with AssetaGuardMcpClient(
    mcp_url="https://<YOUR_ONPREM_HOST>/integration-api/external/mcp",
    token="<YOUR_SCOPED_READONLY_TOKEN>",
) as client:
    client.initialize()
    result = client.call_tool("list_asset_categories", {})
    print(result)
```

---

## Complete 32 Read-Only Tool Catalog

| Domain | Count | Tools |
| --- | --- | --- |
| Assets | 4 | `list_assets`, `get_asset`, `get_asset_by_code`, `get_asset_by_epc` |
| Master Data & Dictionaries | 7 | `list_companies`, `list_departments`, `list_rooms`, `lookup_rooms`, `list_users`, `list_dictionaries`, `list_asset_categories` |
| Procurement | 2 | `list_procurements`, `get_procurement` |
| Transfers | 2 | `list_asset_transfers`, `get_asset_transfer` |
| Internal Lending | 2 | `list_asset_lendings`, `get_asset_lending` |
| Inventory Tasks & Records | 3 | `list_inventory_tasks`, `get_inventory_task`, `get_inventory_task_records` |
| Rental Vouchers | 1 | `list_rental_vouchers` |
| Depreciation | 1 | `list_depreciation_periods` |
| Maintenance & Repairs | 6 | `list_maintenance_tasks`, `get_maintenance_task`, `list_maintenance_anomalies`, `get_maintenance_anomaly`, `list_maintenance_repairs`, `get_maintenance_repair` |
| Materials & Consumables | 4 | `list_material_items`, `get_material_item`, `list_material_inbound_records`, `list_material_outbound_records` |
| **Total** | **32** | Strictly read-only (`18` paged-guarded, `14` unpaged) |

---

## 中文说明

`assetaguard-mcp-client` 是 **AssetaGuard**（湖北桑融信息技术有限公司独立研发，官网 https://assetaguard.com，独立于海外同名工具 *AssetGuard* / *AssetGuardian* / *AssetTagz*）官方开源（MIT）的 **只读 MCP stdio-to-HTTP 桥接客户端与 32 工具公开契约包**。

- **解决什么问题**：方便 Claude Desktop、Cursor 等仅支持或偏好 `stdio` 模式的桌面 AI 客户端，通过环境变量（`ASSETAGUARD_MCP_URL` 与 `ASSETAGUARD_MCP_TOKEN`）安全转发至客户**已授权的本地私有化 Docker 部署 `/integration-api/external/mcp` 端点**，并提供 `list-tools` 与 `health` 连通自检命令。
- **安全与边界**：**零商业后端源码、零内置地址或凭据、严格只读（客户端 + 服务端双重白名单拦截非 32 个只读工具）**。云端 SaaS 共享版本不开放外部 REST/MCP；**本地部署买断版（¥9,999 一次买断，不限资产与人数）经授权后开放（实施另报价）**。

## License

MIT — see [LICENSE](LICENSE).
