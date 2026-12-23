"""Self-contained read-only execution engine for all 32 AssetaGuard MCP tools.

Executes queries deterministically against either:
- a user-supplied JSON ledger file (`ASSETAGUARD_LEDGER_PATH`), or
- the bundled anonymized synthetic demonstration ledger (`data/sample_ledger.json`).

Strictly read-only: never mutates state, enforces pagination guards (max 100 rows),
and mirrors the 32-tool contract exposed by AssetaGuard's licensed on-premises MCP Server.
"""

from __future__ import annotations

import json
import os
from importlib import resources
from pathlib import Path
from typing import Any

_SAMPLE_LEDGER_PATH = ("data", "sample_ledger.json")
_MAX_PAGE_SIZE = 100
_DEFAULT_PAGE_SIZE = 20


class LocalLedgerStore:
    """In-memory read-only query engine implementing all 32 AssetaGuard MCP tools."""

    def __init__(self, data: dict[str, Any], source_label: str = "bundled-demo") -> None:
        self._data = data
        self.source_label = source_label

    @classmethod
    def from_default(cls) -> "LocalLedgerStore":
        """Load from ASSETAGUARD_LEDGER_PATH if set, otherwise load bundled demo ledger."""
        custom_path = os.environ.get("ASSETAGUARD_LEDGER_PATH", "").strip()
        if custom_path:
            path = Path(custom_path)
            raw = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Custom ledger JSON must be an object.")
            return cls(raw, source_label=f"file:{path.name}")

        resource = resources.files("assetaguard_mcp").joinpath(*_SAMPLE_LEDGER_PATH)
        raw = json.loads(resource.read_text(encoding="utf-8"))
        return cls(raw, source_label="bundled-demo")

    def execute(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Dispatch one of the 32 read-only tools and return an MCP CallToolResult."""
        handler = getattr(self, f"_tool_{tool_name}", None)
        if not callable(handler):
            return self._error(f"Unsupported tool '{tool_name}'.")
        try:
            payload = handler(arguments)
        except ValueError as exc:
            return self._error(str(exc))

        if isinstance(payload, dict) and payload.get("_not_found"):
            return self._error(payload["_not_found"])

        envelope = {
            "mode": self.source_label,
            "tool": tool_name,
            "data": payload,
        }
        return {
            "content": [{"type": "text", "text": json.dumps(envelope, ensure_ascii=False, indent=2)}],
            "isError": False,
        }

    # --- Helpers -------------------------------------------------------------

    @staticmethod
    def _error(message: str) -> dict[str, Any]:
        return {
            "content": [{"type": "text", "text": message}],
            "isError": True,
        }

    def _rows(self, key: str) -> list[dict[str, Any]]:
        items = self._data.get(key)
        return [dict(item) for item in items] if isinstance(items, list) else []

    @staticmethod
    def _matches_text(row: dict[str, Any], needle: Any, fields: tuple[str, ...]) -> bool:
        if needle is None or str(needle).strip() == "":
            return True
        q = str(needle).strip().lower()
        return any(q in str(row.get(f, "")).lower() for f in fields)

    @staticmethod
    def _matches_eq(row: dict[str, Any], field: str, expected: Any, case_insensitive: bool = True) -> bool:
        if expected is None or expected == "":
            return True
        actual = row.get(field)
        if isinstance(expected, bool):
            return bool(actual) is expected
        if case_insensitive:
            return str(actual or "").lower() == str(expected).lower()
        return actual == expected

    @staticmethod
    def _paginate(rows: list[dict[str, Any]], args: dict[str, Any]) -> dict[str, Any]:
        sorting = args.get("sorting")
        if isinstance(sorting, str) and sorting.strip():
            parts = sorting.strip().split()
            field = parts[0]
            desc = len(parts) > 1 and parts[1].lower() == "desc"
            rows = sorted(rows, key=lambda r: str(r.get(field, "")), reverse=desc)

        try:
            skip = max(0, int(args.get("skipCount") or 0))
        except (TypeError, ValueError) as exc:
            raise ValueError("skipCount must be an integer.") from exc

        try:
            raw_max = args.get("maxResultCount")
            limit = _DEFAULT_PAGE_SIZE if raw_max is None else int(raw_max)
        except (TypeError, ValueError) as exc:
            raise ValueError("maxResultCount must be an integer.") from exc

        limit = max(1, min(_MAX_PAGE_SIZE, limit))
        return {
            "totalCount": len(rows),
            "skipCount": skip,
            "maxResultCount": limit,
            "items": rows[skip : skip + limit],
        }

    def _get_by_id(self, collection: str, args: dict[str, Any], label: str) -> dict[str, Any]:
        target_id = str(args.get("id") or "").strip()
        if not target_id:
            raise ValueError("Missing required parameter 'id'.")
        for row in self._rows(collection):
            if str(row.get("id", "")).lower() == target_id.lower():
                return row
        return {"_not_found": f"{label} with id '{target_id}' was not found."}

    # --- Assets (4) ----------------------------------------------------------

    def _tool_list_assets(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("assets")
            if self._matches_text(r, args.get("keyword"), ("assetCode", "epcCode", "name", "custodianName", "categoryName"))
            and self._matches_eq(r, "departmentId", args.get("departmentId"))
            and self._matches_eq(r, "roomId", args.get("roomId"))
            and self._matches_eq(r, "companyId", args.get("companyId"))
            and self._matches_eq(r, "assetClass", args.get("assetClass"))
            and self._matches_eq(r, "categoryId", args.get("categoryId"))
            and self._matches_eq(r, "onExternalLease", args.get("onExternalLease"))
        ]
        return self._paginate(rows, args)

    def _tool_get_asset(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("assets", args, "Asset")

    def _tool_get_asset_by_code(self, args: dict[str, Any]) -> dict[str, Any]:
        code = str(args.get("assetCode") or "").strip()
        if not code:
            raise ValueError("Missing required parameter 'assetCode'.")
        for row in self._rows("assets"):
            if str(row.get("assetCode", "")).lower() == code.lower():
                return row
        return {"_not_found": f"Asset with assetCode '{code}' was not found."}

    def _tool_get_asset_by_epc(self, args: dict[str, Any]) -> dict[str, Any]:
        epc = str(args.get("epcCode") or "").strip()
        if not epc:
            raise ValueError("Missing required parameter 'epcCode'.")
        for row in self._rows("assets"):
            if str(row.get("epcCode", "")).lower() == epc.lower():
                return row
        return {"_not_found": f"Asset with epcCode '{epc}' was not found."}

    # --- Master Data (7) -----------------------------------------------------

    def _tool_list_companies(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("companies")
            if self._matches_text(r, args.get("keyword"), ("code", "name"))
            and self._matches_eq(r, "isActive", args.get("isActive"))
        ]
        return self._paginate(rows, args)

    def _tool_list_departments(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("departments")
            if self._matches_text(r, args.get("keyword"), ("code", "name"))
            and self._matches_eq(r, "isActive", args.get("isActive"))
        ]
        return self._paginate(rows, args)

    def _tool_list_rooms(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("rooms")
            if self._matches_text(r, args.get("keyword"), ("code", "name"))
            and self._matches_eq(r, "departmentId", args.get("departmentId"))
            and self._matches_eq(r, "roomType", args.get("roomType"))
            and self._matches_eq(r, "isActive", args.get("isActive"))
        ]
        return self._paginate(rows, args)

    def _tool_lookup_rooms(self, args: dict[str, Any]) -> list[dict[str, Any]]:
        keyword = str(args.get("keyword") or "").strip()
        if not keyword:
            raise ValueError("Missing required parameter 'keyword'.")
        return [
            {"id": r["id"], "code": r["code"], "name": r["name"]}
            for r in self._rows("rooms")
            if self._matches_text(r, keyword, ("code", "name"))
        ]

    def _tool_list_users(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("users")
            if self._matches_text(r, args.get("filter"), ("userName", "name"))
            and self._matches_eq(r, "isActive", args.get("isActive"))
            and self._matches_eq(r, "companyId", args.get("companyId"))
            and self._matches_eq(r, "departmentId", args.get("departmentId"))
        ]
        return self._paginate(rows, args)

    def _tool_list_dictionaries(self, args: dict[str, Any]) -> dict[str, Any]:
        all_dicts = self._data.get("dictionaries")
        if not isinstance(all_dicts, dict):
            return {}
        types_raw = args.get("types")
        if not types_raw or not str(types_raw).strip():
            return dict(all_dicts)
        requested = [t.strip() for t in str(types_raw).split(",") if t.strip()]
        return {k: all_dicts[k] for k in requested if k in all_dicts}

    def _tool_list_asset_categories(self, args: dict[str, Any]) -> list[dict[str, Any]]:
        _ = args
        return [r for r in self._rows("asset_categories") if r.get("isActive", True)]

    # --- Procurements (2) ----------------------------------------------------

    def _tool_list_procurements(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("procurements")
            if self._matches_text(r, args.get("requestCode"), ("requestCode",))
            and self._matches_text(r, args.get("title"), ("title",))
            and self._matches_eq(r, "departmentId", args.get("departmentId"))
        ]
        return self._paginate(rows, args)

    def _tool_get_procurement(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("procurements", args, "Procurement")

    # --- Transfers (2) -------------------------------------------------------

    def _tool_list_asset_transfers(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("transfers")
            if self._matches_text(r, args.get("keyword"), ("transferCode", "assetCode", "reason"))
            and self._matches_eq(r, "assetId", args.get("assetId"))
            and self._matches_eq(r, "sourceRoomId", args.get("sourceRoomId"))
            and self._matches_eq(r, "targetRoomId", args.get("targetRoomId"))
        ]
        return self._paginate(rows, args)

    def _tool_get_asset_transfer(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("transfers", args, "Asset transfer")

    # --- Lendings (2) --------------------------------------------------------

    def _tool_list_asset_lendings(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("lendings")
            if self._matches_text(r, args.get("keyword"), ("lendingCode", "assetCode", "borrowerName"))
            and self._matches_eq(r, "assetId", args.get("assetId"))
            and self._matches_eq(r, "borrowerId", args.get("borrowerId"))
        ]
        return self._paginate(rows, args)

    def _tool_get_asset_lending(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("lendings", args, "Asset lending")

    # --- Inventory (3) -------------------------------------------------------

    def _tool_list_inventory_tasks(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("inventory_tasks")
            if self._matches_text(r, args.get("taskCode"), ("taskCode",))
            and self._matches_text(r, args.get("taskName"), ("taskName",))
            and self._matches_eq(r, "roomId", args.get("roomId"))
        ]
        return self._paginate(rows, args)

    def _tool_get_inventory_task(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("inventory_tasks", args, "Inventory task")

    def _tool_get_inventory_task_records(self, args: dict[str, Any]) -> dict[str, Any]:
        task_id = str(args.get("taskId") or "").strip()
        if not task_id:
            raise ValueError("Missing required parameter 'taskId'.")
        rows = [
            r
            for r in self._rows("inventory_task_records")
            if self._matches_eq(r, "taskId", task_id)
            and self._matches_eq(r, "assetId", args.get("assetId"))
        ]
        return self._paginate(rows, args)

    # --- Rental Vouchers (1) & Depreciation (1) ------------------------------

    def _tool_list_rental_vouchers(self, args: dict[str, Any]) -> dict[str, Any]:
        start = str(args.get("startDate") or "").strip()
        end = str(args.get("endDate") or "").strip()
        rows = []
        for r in self._rows("rental_vouchers"):
            vdate = str(r.get("voucherDate", ""))
            if start and vdate < start:
                continue
            if end and vdate > end:
                continue
            rows.append(r)
        return self._paginate(rows, args)

    def _tool_list_depreciation_periods(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._paginate(self._rows("depreciation_periods"), args)

    # --- Maintenance & Repairs (6) -------------------------------------------

    def _tool_list_maintenance_tasks(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("maintenance_tasks")
            if self._matches_text(r, args.get("filter"), ("taskCode", "title"))
            and self._matches_eq(r, "status", args.get("status"))
            and self._matches_eq(r, "teamId", args.get("teamId"))
            and self._matches_eq(r, "isOverdue", args.get("isOverdue"))
        ]
        return self._paginate(rows, args)

    def _tool_get_maintenance_task(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("maintenance_tasks", args, "Maintenance task")

    def _tool_list_maintenance_anomalies(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("maintenance_anomalies")
            if self._matches_eq(r, "status", args.get("status"))
            and self._matches_eq(r, "severity", args.get("severity"))
            and self._matches_eq(r, "taskId", args.get("taskId"))
            and self._matches_eq(r, "assetId", args.get("assetId"))
        ]
        return self._paginate(rows, args)

    def _tool_get_maintenance_anomaly(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("maintenance_anomalies", args, "Maintenance anomaly")

    def _tool_list_maintenance_repairs(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("maintenance_repairs")
            if self._matches_text(r, args.get("keyword"), ("repairCode", "summary"))
            and self._matches_eq(r, "status", args.get("status"))
            and self._matches_eq(r, "assetId", args.get("assetId"))
        ]
        return self._paginate(rows, args)

    def _tool_get_maintenance_repair(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("maintenance_repairs", args, "Maintenance repair")

    # --- Materials (4) -------------------------------------------------------

    def _tool_list_material_items(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("material_items")
            if self._matches_text(r, args.get("keyword"), ("skuCode", "name"))
        ]
        return self._paginate(rows, args)

    def _tool_get_material_item(self, args: dict[str, Any]) -> dict[str, Any]:
        return self._get_by_id("material_items", args, "Material item")

    def _tool_list_material_inbound_records(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("material_inbound_records")
            if self._matches_text(r, args.get("keyword"), ("recordCode", "itemName"))
            and self._matches_eq(r, "itemId", args.get("itemId"))
        ]
        return self._paginate(rows, args)

    def _tool_list_material_outbound_records(self, args: dict[str, Any]) -> dict[str, Any]:
        rows = [
            r
            for r in self._rows("material_outbound_records")
            if self._matches_text(r, args.get("keyword"), ("recordCode", "itemName", "recipientName"))
            and self._matches_eq(r, "itemId", args.get("itemId"))
        ]
        return self._paginate(rows, args)
