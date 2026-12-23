"""Command-line entrypoint for assetaguard-mcp-client."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .catalog import list_tools
from .client import AssetaGuardMcpClient, AssetaGuardMcpError
from .local_store import LocalLedgerStore
from .server import McpStdioBridgeServer


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="assetaguard-mcp",
        description=(
            "Runnable open-source 32-tool read-only MCP server for AssetaGuard UHF RFID "
            "fixed asset management (local JSON/demo ledger or licensed on-premises adapter)."
        ),
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser(
        "serve",
        help="Run the MCP JSON-RPC 2.0 stdio bridge server (default command).",
    )

    list_parser = subparsers.add_parser(
        "list-tools",
        help="Print the 32 read-only AssetaGuard MCP tools.",
    )
    list_parser.add_argument(
        "--json",
        action="store_true",
        help="Output the tool catalog as formatted JSON.",
    )

    subparsers.add_parser(
        "health",
        help="Verify initialize + tools/list connectivity to the configured /mcp endpoint.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    command = args.command or "serve"

    if command == "list-tools":
        tools = list_tools()
        reconfigure = getattr(sys.stdout, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except Exception:
                pass
        if args.json:
            print(json.dumps({"tool_count": len(tools), "tools": tools}, ensure_ascii=False, indent=2))
        else:
            for tool in tools:
                flag = "paged" if tool.get("paged_guarded") else "unpaged"
                print(f"{tool['name']:32s} [{tool['domain']:15s}] ({flag})")
        return 0

    if command == "health":
        client = AssetaGuardMcpClient.from_env()
        if client is None:
            store = LocalLedgerStore.from_default()
            print(
                json.dumps(
                    {
                        "ok": True,
                        "mode": store.source_label,
                        "tool_count": len(list_tools()),
                        "read_only": True,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0
        try:
            with client:
                summary = client.health_check()
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0
        except AssetaGuardMcpError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False), file=sys.stderr)
            return 1

    # Default: serve over stdio (live proxy when env is configured, static schema mode otherwise).
    client = AssetaGuardMcpClient.from_env()
    server = McpStdioBridgeServer(client=client)
    try:
        server.serve()
    finally:
        if client is not None:
            client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
