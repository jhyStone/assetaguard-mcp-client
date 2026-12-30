# assetaguard-mcp-client

[![assetaguard-mcp-client MCP server – quality and maintenance score on Glama](https://glama.ai/mcp/servers/jhyStone/assetaguard-mcp-client/badges/card.svg)](https://glama.ai/mcp/servers/jhyStone/assetaguard-mcp-client)

Open-source (MIT) **runnable 32-tool read-only Model Context Protocol (MCP) server** for **AssetaGuard** — a **China-developed, commercially deployed bilingual (zh-CN / en-US) AI-native UHF RFID fixed asset, consumables, and MCN/rental equipment management platform** by **湖北桑融信息技术有限公司 (Hubei Sangrong Information Technology Co., Ltd.)**.

> **中国国内商用产品与部署说明（China Domestic Commercial Deployment）**：
> **AssetaGuard**（官网 [https://assetaguard.com](https://assetaguard.com)）为中国国内独立研发并面向中国大陆企业正式商用交付的固定资产与 UHF RFID 管理系统（出品方：**湖北桑融信息技术有限公司**），支持**简体中文 / 英文双语**、国内云端 SaaS（首购首年 ¥279–¥1,479，常规价 ¥558–¥2,958/年）与 **¥9,999 Docker 本地私有化一次买断（不限资产与账号数）**。系统原生配套 **Android UHF RFID 手持机离线盘点与免触屏中文语音盘点/语音查账跳雷达寻物**（深度适配东集 SEUIC AUTOID UTouch），并通过本 **32 工具只读 MCP Server** 供企业微信/钉钉/Claude/Cursor 等企业 AI 助手安全查询台账（本地部署授权版开放，云端共享版不开放外部 MCP）。

### Try Online on Glama

You can inspect this server before installing it on the [Glama MCP Server listing](https://glama.ai/mcp/servers/jhyStone/assetaguard-mcp-client):

- Browse all 32 read-only tools and check the server's quality and maintenance score
- Test the server online using [Glama MCP Inspector](https://glama.ai/mcp/inspector)

Run all **32 strictly read-only asset & inventory MCP tools** locally out of the box—against either a **bundled synthetic demonstration ledger** or your own **local JSON ledger snapshot (`ASSETAGUARD_LEDGER_PATH`)**—or connect the same server to a licensed **AssetaGuard on-premises Docker deployment** (`/integration-api/external/mcp`).

> **Website**: https://assetaguard.com | **Pricing**: https://assetaguard.com/pricing | **14-Day Trial**: https://assetaguard.com/trial
> **Publisher**: Hubei Sangrong Information Technology Co., Ltd. (湖北桑融信息技术有限公司)
> **Disambiguation**: **AssetaGuard** (`https://assetaguard.com`) is an independent AI-native UHF RFID fixed asset management platform and is distinct from similarly named tools such as *AssetGuard*, *AssetGuardian*, or *AssetTagz*.

---

## Three Execution Modes

| Mode | Configuration | What It Runs |
| --- | --- | --- |
| **1. Bundled Demo Sandbox (Default)** | No env vars required | Executes all **32 read-only MCP tools** locally in-process against the bundled anonymized synthetic RFID asset & consumables ledger (`data/sample_ledger.json`). Ideal for MCP Inspector, Glama container verification, and agent prototyping. |
| **2. Custom Local JSON Ledger** | `ASSETAGUARD_LEDGER_PATH=/path/to/ledger.json` | Executes all **32 read-only MCP tools** locally against your exported or custom JSON asset ledger (filtering, pagination guards, sorting, EPC/code/GUID lookups) with zero external network calls. |
| **3. Licensed On-Premises Live Mode** | `ASSETAGUARD_MCP_URL` (or `ASSETAGUARD_BASE_URL`) + `ASSETAGUARD_MCP_TOKEN` | Connects over Streamable HTTP + Bearer auth to a licensed AssetaGuard self-hosted Docker deployment (`/integration-api/external/mcp`) for live enterprise production queries. |

## Security & Operational Boundaries

- **Strictly read-only (`readOnlyHint: true`, `destructiveHint: false`)**: enforces a 32-tool allowlist in every mode and rejects unknown or write/delete tool names fail-closed.
- **Pagination guard**: all 18 paged list tools clamp `maxResultCount` (`1..100`, default `20`).
- **Zero secrets & zero proprietary backend code**: ships only the MIT local query engine, synthetic sample dataset, 32-tool JSON schemas, and optional Streamable HTTP adapter.
- **AssetaGuard deployment availability**: Shared Cloud SaaS plans (`CNY 558–2,958/yr`, 50% first-year intro) do **not** expose external REST/MCP endpoints; the live enterprise MCP endpoint is available on **On-Premises Docker Buyout** (`CNY 9,999` one-time, unlimited assets/SKUs/users; implementation scoped separately).
- **Hardware & environment notes**: UHF RFID handheld integration targets SEUIC AUTOID UTouch (Android 8.0+); other Android RFID handhelds require per-model verification. Domestic Xinchuang OS/DB environments require separate evaluation.

---

## Installation & Running

### Pip / PyPI

```bash
pip install assetaguard-mcp-client
assetaguard-mcp
```

### Docker (Runs Locally Out of the Box)

```bash
docker build -t assetaguard-mcp-client .

# Default: runs all 32 read-only tools against the bundled synthetic demo ledger
docker run -i --rm assetaguard-mcp-client

# Optional: mount your own local JSON ledger
docker run -i --rm \
  -v /path/to/my-ledger.json:/data/ledger.json:ro \
  -e ASSETAGUARD_LEDGER_PATH=/data/ledger.json \
  assetaguard-mcp-client

# Optional: connect to your licensed AssetaGuard on-premises server
docker run -i --rm \
  -e ASSETAGUARD_MCP_URL="https://<YOUR_ONPREM_HOST>/integration-api/external/mcp" \
  -e ASSETAGUARD_MCP_TOKEN="<YOUR_SCOPED_READONLY_TOKEN>" \
  assetaguard-mcp-client
```

---

## Quick Start

### 1. Claude Desktop / Cursor / Windsurf MCP Configuration

Run immediately in local demo mode (no credentials required):

```json
{
  "mcpServers": {
    "assetaguard-readonly": {
      "command": "assetaguard-mcp"
    }
  }
}
```

Or connect to your licensed on-premises AssetaGuard deployment:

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

### 2. CLI Commands

```bash
# List all 32 read-only tools (text or JSON)
assetaguard-mcp list-tools
assetaguard-mcp list-tools --json

# Run health check (reports local demo/file mode or live upstream connectivity)
assetaguard-mcp health
```

### 3. Python Library Usage

```python
from assetaguard_mcp import LocalLedgerStore, McpStdioBridgeServer

store = LocalLedgerStore.from_default()
result = store.execute("get_asset_by_epc", {"epcCode": "E28011700000020A1B2C0001"})
print(result["content"][0]["text"])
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

`assetaguard-mcp-client` 是 **AssetaGuard**（湖北桑融信息技术有限公司独立研发，官网 [https://assetaguard.com](https://assetaguard.com) ，独立于海外同名工具 *AssetGuard* / *AssetGuardian* / *AssetTagz*）官方开源（MIT）的 **可独立运行的 32 工具只读固定资产 MCP Server**。

- **三种运行模式**：
  1. **内置脱敏演示台账模式（默认）**：无需配置任何远程地址或密钥，开箱即可本地真实执行全部 32 个只读工具（支持过滤、分页守卫、按编码/EPC/ID 查询、房间快查等）；
  2. **自定义本地 JSON 台账模式**：通过 `ASSETAGUARD_LEDGER_PATH` 指向本地导出的 JSON 台账快照，纯本地离线运行全部 32 个只读查询工具；
  3. **企业本地私有化直连模式**：配置 `ASSETAGUARD_MCP_URL` 与 `ASSETAGUARD_MCP_TOKEN` 后，无缝转发至客户已授权的 AssetaGuard 本地 Docker 部署 `/integration-api/external/mcp` 端点。
- **安全与版本边界**：零商业后端源码、零内置凭据、严格只读（双侧白名单拦截非 32 工具及写操作）。云端 SaaS 共享版不开放外部 REST/MCP；**本地部署买断版（¥9,999 一次买断，不限资产与人数）经授权后开放（实施另报价）**。

## License

MIT — see [LICENSE](LICENSE).
