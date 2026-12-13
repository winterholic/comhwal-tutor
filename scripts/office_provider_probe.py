"""Developer-only MCP inventory capture. Never calls Office tools or enables a provider."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "docs/office-provider-contract.json"


def inventory_tools(payload):
    # Accept the exported evidence envelope as well as a raw descriptor list.
    if isinstance(payload, dict):
        if not isinstance(payload.get("report"), dict) or not isinstance(payload.get("tools"), list):
            raise ValueError("Invalid inventory evidence envelope")
        return payload["tools"]
    return payload


def inspect_inventory(provider, tools, contract=None):
    contract = contract if contract is not None else json.loads(CONTRACT.read_text(encoding="utf-8"))
    spec = contract["providers"][provider]
    if not isinstance(tools, list):
        raise ValueError("Expected a list of MCP tools")
    seen = {}
    for tool in tools:
        if not isinstance(tool, dict) or not isinstance(tool.get("name"), str) or not tool["name"]:
            raise ValueError("Invalid tool descriptor")
        name = tool["name"]
        if name in seen:
            raise ValueError("Duplicate tool name")
        schema = tool.get("inputSchema")
        if not isinstance(schema, dict):
            raise ValueError("Missing input schema")
        seen[name] = schema
    errors = []
    for name, fields in spec["required_tools"].items():
        if name not in seen:
            errors.append(f"missing tool: {name}")
            continue
        schema = seen[name]
        props = schema.get("properties", {})
        if schema.get("type") != "object" or not isinstance(props, dict):
            errors.append(f"invalid object schema: {name}")
            continue
        for field in fields:
            if field not in props:
                errors.append(f"missing field: {name}.{field}")
    canonical = json.dumps(seen, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return {
        "provider": provider,
        "reviewed_revision": spec["reviewed_revision"],
        "artifact_version_expected": spec["artifact_version"],
        "tool_count": len(seen),
        "schema_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
        "inventory_compatible": not errors,
        "errors": errors,
        "native_office_verified": False,
        "artifact_provenance_verified": False,
        "authorized_for_students": False,
    }


async def capture(executable, arguments):
    from mcp import Client, StdioServerParameters, stdio_client
    params = StdioServerParameters(command=str(executable), args=arguments)
    async with Client(stdio_client(params), read_timeout_seconds=20) as client:
        inventory = []
        # Explicitly no call_tool, even when descriptors claim read-only.
        result = await client.list_tools()
        for _ in range(20):
            inventory.extend(t.model_dump(by_alias=True, mode="json") for t in result.tools)
            cursor = getattr(result, "next_cursor", None)
            if not cursor:
                return inventory
            result = await client.list_tools(cursor=cursor)
        raise ValueError("Inventory pagination limit exceeded")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("provider", choices=("excel", "access"))
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--inventory", type=Path, help="Previously captured JSON tool list")
    source.add_argument("--executable", type=Path, help="Operator-reviewed local executable (no npx/download)")
    parser.add_argument("--argument", action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.inventory:
        if args.argument:
            parser.error("--argument requires --executable")
        if args.inventory.stat().st_size > 8 * 1024 * 1024:
            parser.error("Inventory exceeds 8 MiB")
        tools = inventory_tools(json.loads(args.inventory.read_text(encoding="utf-8")))
    else:
        if not args.executable.is_absolute() or not args.executable.is_file():
            parser.error("Use an absolute existing executable path")
        tools = asyncio.run(capture(args.executable, args.argument))
    report = inspect_inventory(args.provider, tools)
    # Evidence only: never overwrite an earlier capture.
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump({"report": report, "tools": tools}, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report["inventory_compatible"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
