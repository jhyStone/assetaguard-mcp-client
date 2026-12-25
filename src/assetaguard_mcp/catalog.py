"""Static read-only 32-tool schema catalog for AssetaGuard MCP Server."""

from __future__ import annotations

import json
from functools import lru_cache
from importlib import resources
from typing import Any

_CATALOG_RELATIVE_PATH = ("data", "tools_catalog_32.json")

_READ_ONLY_ANNOTATIONS: dict[str, bool] = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}

_TOOL_DESCRIPTIONS_EN: dict[str, str] = {
    "list_assets": (
        "List fixed assets with pagination and multi-axis filtering across keyword, company, department, room, "
        "category, asset class, and external lease status. Returns totalCount and paged asset summaries including "
        "assetCode, epcCode, name, status, custody, and location. Resolve GUID filters via list_departments, "
        "lookup_rooms, or list_asset_categories first; use get_asset, get_asset_by_code, or get_asset_by_epc for "
        "exact single-asset lookups."
    ),
    "get_asset": (
        "Retrieve full details for a single fixed asset by its UUID (id), including specifications, RFID EPC tag, "
        "custodian, room assignment, lifecycle status, and valuation fields. Use get_asset_by_code when you have "
        "a human-readable assetCode, or get_asset_by_epc when you have a scanned UHF RFID EPC hex string."
    ),
    "get_asset_by_code": (
        "Retrieve full details for a single fixed asset by its exact business assetCode (for example, AS-2026-0001). "
        "Prefer this over list_assets when the caller supplies an exact asset code; use get_asset for UUIDs or "
        "get_asset_by_epc for UHF RFID EPC strings."
    ),
    "get_asset_by_epc": (
        "Retrieve full details for a single fixed asset by its exact UHF RFID EPC hex code (for example, "
        "E28011700000020A1B2C0001). Use this for RFID handheld scan resolution; use get_asset_by_code for printed "
        "asset codes or get_asset for internal UUIDs."
    ),
    "list_companies": (
        "List enterprise legal entities / companies with pagination and optional keyword or active-status filters. "
        "Returns company UUIDs, codes, and names needed as companyId inputs for list_assets and list_users."
    ),
    "list_departments": (
        "List organizational departments with pagination and optional keyword or active-status filters. "
        "Returns department UUIDs, codes, and names needed as departmentId filters for list_assets, list_rooms, "
        "list_users, and list_procurements."
    ),
    "list_rooms": (
        "List physical storage rooms, offices, studios, and warehouses with full pagination, sorting, and "
        "departmentId, roomType, or isActive filters. Use this for structured directory browsing; prefer "
        "lookup_rooms for fast, lightweight autocomplete-style room ID resolution by partial name."
    ),
    "lookup_rooms": (
        "Perform a fast unpaged room lookup by partial room name or code to resolve a room UUID quickly. "
        "Returns a compact list of matching room IDs and names for AI entity disambiguation before calling "
        "list_assets or list_inventory_tasks; use list_rooms when you need pagination or department/type filters."
    ),
    "list_users": (
        "List enterprise personnel and asset custodians with pagination and optional name/username filter, "
        "companyId, departmentId, and active-status filters. Returns user UUIDs and department bindings needed "
        "as borrowerId in list_asset_lendings or custodian cross-checks."
    ),
    "list_dictionaries": (
        "Retrieve system enumeration dictionaries for fixed asset status, health status, asset type, asset class, "
        "source type, lending status, room type, transfer status, and transfer type. Pass a comma-separated types "
        "string or omit to fetch all dictionaries; use list_asset_categories specifically for hierarchical asset "
        "category master records (categoryId/categoryName)."
    ),
    "list_asset_categories": (
        "Retrieve all active fixed asset category master records (categoryId, code, and categoryName) with no "
        "parameters required. Use this to resolve categoryId filters for list_assets; use list_dictionaries for "
        "status/type enumerations such as asset-status or lending-status."
    ),
    "list_procurements": (
        "List asset procurement requests with pagination and optional requestCode, title, and departmentId filters. "
        "Returns paged procurement headers and approval states; call get_procurement with a specific UUID to "
        "inspect full line items and vendor references."
    ),
    "get_procurement": (
        "Retrieve complete details for a single procurement request by its UUID (id), including requester, "
        "department, approval status, line items, and estimated totals. Obtain the id from list_procurements."
    ),
    "list_asset_transfers": (
        "List inter-department or cross-room asset transfer slips with pagination and optional keyword, assetId, "
        "sourceRoomId, and targetRoomId filters. Returns paged transfer summaries; call get_asset_transfer with "
        "an id for full item-level handover details."
    ),
    "get_asset_transfer": (
        "Retrieve full details for a single asset transfer slip by its UUID (id), including source/target rooms, "
        "handover timestamps, approval state, and transferred asset items. Obtain the id from list_asset_transfers."
    ),
    "list_asset_lendings": (
        "List internal asset lending and checkout slips with pagination and optional keyword, assetId, and "
        "borrowerId filters. Returns paged loan summaries including due dates and return status; call "
        "get_asset_lending with an id for full checkout/return details."
    ),
    "get_asset_lending": (
        "Retrieve full details for a single internal asset lending slip by its UUID (id), including borrower, "
        "checked-out items, expected return date, and return completion state. Obtain the id from list_asset_lendings."
    ),
    "list_inventory_tasks": (
        "List scheduled or historical RFID/barcode physical inventory audit tasks with pagination and optional "
        "taskCode, taskName, and roomId filters. Returns paged task summaries and completion counts; call "
        "get_inventory_task for task metadata or get_inventory_task_records for per-asset scan discrepancies."
    ),
    "get_inventory_task": (
        "Retrieve metadata and summary counts for a single inventory audit task by its UUID (id), including scope "
        "room, status, and scheduled window. Call get_inventory_task_records with the same taskId to inspect "
        "per-asset scanned, missing, surplus, or misplaced line records."
    ),
    "get_inventory_task_records": (
        "List per-asset scan and reconciliation records belonging to a specific inventory audit task (taskId is "
        "required), with pagination and optional assetId filtering. Returns expected vs actual room, scan status, "
        "and discrepancy classification for each audited asset."
    ),
    "list_rental_vouchers": (
        "List external commercial asset lease / rental accounting vouchers with pagination and optional ISO-8601 "
        "startDate and endDate filtering. Returns paged voucher headers, settlement amounts, and billing dates."
    ),
    "list_depreciation_periods": (
        "List fixed asset depreciation accounting periods with pagination and optional sorting. Returns period "
        "codes, posting status, and aggregated depreciation period summaries for finance reconciliation."
    ),
    "list_maintenance_tasks": (
        "List scheduled preventive maintenance and inspection tasks with pagination and optional filter text, "
        "task status, teamId, and isOverdue filters. Returns paged task headers; call get_maintenance_task for "
        "full checklist details or list_maintenance_anomalies to inspect reported defects."
    ),
    "get_maintenance_task": (
        "Retrieve full details for a single scheduled preventive maintenance task by its UUID (id), including "
        "target assets, assigned team, execution status, and due schedule. Obtain the id from list_maintenance_tasks."
    ),
    "list_maintenance_anomalies": (
        "List equipment inspection anomalies and defects discovered during maintenance with pagination and "
        "optional status, severity, taskId, and assetId filters. Returns paged anomaly summaries; call "
        "get_maintenance_anomaly for full inspection notes or list_maintenance_repairs for linked repair orders."
    ),
    "get_maintenance_anomaly": (
        "Retrieve full details for a single maintenance anomaly by its UUID (id), including severity, affected "
        "asset, linked inspection task, and lock/disposition status. Obtain the id from list_maintenance_anomalies."
    ),
    "list_maintenance_repairs": (
        "List equipment fault repair work orders with pagination and optional keyword, repair status, and assetId "
        "filters. Returns paged repair headers and vendor progress; call get_maintenance_repair for full fault "
        "diagnostics and cost/outcome details."
    ),
    "get_maintenance_repair": (
        "Retrieve full details for a single equipment repair work order by its UUID (id), including fault "
        "description, repair status, service provider, and completion outcome. Obtain the id from "
        "list_maintenance_repairs."
    ),
    "list_material_items": (
        "List low-value consumables and spare-part material SKUs with current stock levels using pagination and "
        "optional keyword filtering. Returns paged SKU records (code, name, unit, on-hand quantity, safety stock); "
        "call get_material_item for one SKU or list_material_inbound_records / list_material_outbound_records for "
        "stock movement ledgers."
    ),
    "get_material_item": (
        "Retrieve full master record and current stock summary for a single consumable material SKU by its UUID "
        "(id). Obtain the id from list_material_items before querying inbound or outbound ledger movements."
    ),
    "list_material_inbound_records": (
        "List consumable material stock-in and return-to-warehouse ledger entries with pagination and optional "
        "keyword or itemId filtering. Returns inbound quantities, timestamps, and batch/reference details; "
        "use list_material_outbound_records for stock issuances and consumption."
    ),
    "list_material_outbound_records": (
        "List consumable material stock-out and requisition issuance ledger entries with pagination and optional "
        "keyword or itemId filtering. Returns issued quantities, recipients, and timestamps; use "
        "list_material_inbound_records for restocking and warehouse returns."
    ),
}

_PARAM_DESCRIPTIONS_EN: dict[str, str] = {
    "id": "Target record UUID (RFC 4122 format) identifying the specific resource to fetch.",
    "keyword": "Optional case-insensitive free-text search string matched against code, name, title, or remarks.",
    "filter": "Optional case-insensitive search filter matched against name, username, code, or description.",
    "assetCode": "Exact business asset code printed on the asset label (for example, AS-2026-0001).",
    "epcCode": "Exact UHF RFID EPC hexadecimal tag identifier scanned from the asset (for example, E28011700000020A1B2C0001).",
    "companyId": "Optional company UUID filter; resolve via list_companies first.",
    "departmentId": "Optional department UUID filter; resolve via list_departments first.",
    "roomId": "Optional room/location UUID filter; resolve via lookup_rooms or list_rooms first.",
    "categoryId": "Optional asset category UUID filter; resolve via list_asset_categories first.",
    "assetId": "Optional fixed asset UUID filter; resolve via list_assets, get_asset_by_code, or get_asset_by_epc first.",
    "sourceRoomId": "Optional source room UUID filter for asset transfers; resolve via lookup_rooms first.",
    "targetRoomId": "Optional destination room UUID filter for asset transfers; resolve via lookup_rooms first.",
    "borrowerId": "Optional borrower user UUID filter for internal lending records; resolve via list_users first.",
    "taskId": "Inventory or maintenance task UUID; resolve via list_inventory_tasks or list_maintenance_tasks first.",
    "teamId": "Optional maintenance team UUID filter.",
    "itemId": "Optional consumable material SKU UUID filter; resolve via list_material_items first.",
    "skipCount": "Number of records to skip for pagination offset (integer >= 0, default 0).",
    "maxResultCount": "Maximum number of records to return per page (clamped to 1..100, default 20).",
    "sorting": "Optional sort expression in '<field> asc|desc' format (for example, 'creationTime desc').",
    "assetClass": "Optional asset class filter (for example, FixedAsset or LowValueDurable); inspect values via list_dictionaries.",
    "onExternalLease": "Optional boolean filter: true returns only assets currently on external commercial lease, false excludes them.",
    "isActive": "Optional boolean filter: true returns only active/enabled records, false returns inactive records.",
    "roomType": "Optional room type code (for example, Studio, Warehouse, Office); inspect values via list_dictionaries(types='room-type').",
    "types": "Optional comma-separated dictionary keys (asset-status, asset-health-status, asset-type, asset-class, asset-source-type, lending-status, room-type, transfer-status, transfer-type). Omit to return all dictionaries.",
    "requestCode": "Optional partial or exact procurement request code filter (for example, PR-2026).",
    "title": "Optional partial procurement request title filter.",
    "taskCode": "Optional partial or exact inventory task code filter (for example, INV-2026).",
    "taskName": "Optional partial inventory task name filter.",
    "startDate": "Optional inclusive start timestamp/date filter in ISO-8601 format (for example, 2026-12-01 or 2026-12-01T00:00:00Z).",
    "endDate": "Optional inclusive end timestamp/date filter in ISO-8601 format (for example, 2026-12-31 or 2026-12-31T23:59:59Z).",
    "status": "Optional workflow status code (for example, Pending, InProgress, Completed, InRepair, Open, Resolved).",
    "severity": "Optional anomaly severity level (for example, Low, Medium, High, Critical).",
    "isOverdue": "Optional boolean filter: true returns only overdue maintenance tasks, false returns on-schedule tasks.",
}


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, Any]:
    """Load and return the bundled 32-tool AssetaGuard MCP catalog."""
    resource = resources.files("assetaguard_mcp").joinpath(*_CATALOG_RELATIVE_PATH)
    data = json.loads(resource.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("tools"), list):
        raise ValueError("Bundled AssetaGuard MCP catalog has an invalid format.")
    return data


def list_tools() -> list[dict[str, Any]]:
    """Return a list copy of the 32 catalog tool descriptors."""
    return [dict(tool) for tool in load_catalog()["tools"]]


@lru_cache(maxsize=1)
def get_tool_names() -> frozenset[str]:
    """Return the immutable allowlist of the 32 read-only MCP tool names."""
    return frozenset(str(tool["name"]) for tool in load_catalog()["tools"])


def _map_csharp_type_to_schema(param: dict[str, Any]) -> dict[str, Any]:
    """Convert a C# parameter descriptor from the catalog into JSON Schema."""
    name = str(param.get("name") or "")
    raw_type = str(param.get("type") or "string").strip()
    is_nullable = bool(param.get("nullable")) or raw_type.endswith("?")
    base_type = raw_type.rstrip("?").strip()
    lower = base_type.lower()

    schema: dict[str, Any]
    if lower == "string":
        schema = {"type": "string"}
    elif lower in ("int", "int32", "int64", "long"):
        schema = {"type": "integer"}
    elif lower in ("decimal", "double", "float", "number"):
        schema = {"type": "number"}
    elif lower in ("bool", "boolean"):
        schema = {"type": "boolean"}
    elif lower == "guid":
        schema = {"type": "string", "format": "uuid"}
    elif lower in ("datetime", "datetimeoffset"):
        schema = {"type": "string", "format": "date-time"}
    else:
        schema = {"type": "string"}

    desc = _PARAM_DESCRIPTIONS_EN.get(name)
    if desc:
        schema["description"] = desc
    elif lower not in ("string", "int", "int32", "int64", "long", "decimal", "double", "float", "number", "bool", "boolean", "guid", "datetime", "datetimeoffset"):
        schema["description"] = f"Enumeration value for {base_type}."
    else:
        schema["description"] = f"Parameter {name} ({base_type})."

    if name == "skipCount":
        schema["minimum"] = 0
    elif name == "maxResultCount":
        schema["minimum"] = 1
        schema["maximum"] = 100

    default_raw = param.get("default")
    if default_raw is not None and str(default_raw).lower() != "null":
        if schema.get("type") == "integer":
            try:
                schema["default"] = int(default_raw)
            except (TypeError, ValueError):
                pass
        elif schema.get("type") == "boolean":
            schema["default"] = str(default_raw).lower() == "true"
        elif schema.get("type") == "number":
            try:
                schema["default"] = float(default_raw)
            except (TypeError, ValueError):
                pass
        else:
            schema["default"] = default_raw

    if is_nullable:
        schema["nullable"] = True

    return schema


def to_mcp_tool_definitions() -> list[dict[str, Any]]:
    """Convert the 32 catalog entries into standard MCP tools/list definitions."""
    definitions: list[dict[str, Any]] = []
    for tool in load_catalog()["tools"]:
        tool_name = str(tool["name"])
        properties: dict[str, Any] = {}
        required: list[str] = []

        for param in tool.get("parameters", []):
            name = str(param["name"])
            properties[name] = _map_csharp_type_to_schema(param)
            raw_type = str(param.get("type") or "")
            is_nullable = bool(param.get("nullable")) or raw_type.endswith("?")
            has_default = param.get("default") is not None
            if not is_nullable and not has_default:
                required.append(name)

        input_schema: dict[str, Any] = {
            "type": "object",
            "properties": properties,
            "additionalProperties": False,
        }
        if required:
            input_schema["required"] = required

        description = _TOOL_DESCRIPTIONS_EN.get(tool_name) or str(tool.get("description_zh") or "")
        definitions.append(
            {
                "name": tool_name,
                "description": description,
                "inputSchema": input_schema,
                "annotations": dict(_READ_ONLY_ANNOTATIONS),
            }
        )
    return definitions
