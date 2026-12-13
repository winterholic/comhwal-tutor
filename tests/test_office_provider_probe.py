import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("office_provider_probe", ROOT / "scripts/office_provider_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class OfficeProviderProbeTests(unittest.TestCase):
    def inventory(self, provider):
        contract = json.loads(probe.CONTRACT.read_text(encoding="utf-8"))
        return [{"name": name, "inputSchema": {"type": "object", "properties": {field: {} for field in fields}}}
                for name, fields in contract["providers"][provider]["required_tools"].items()]

    def test_compatible_never_authorizes(self):
        for provider in ("excel", "access"):
            tools = self.inventory(provider)
            result = probe.inspect_inventory(provider, tools)
            self.assertTrue(result["inventory_compatible"])
            for flag in ("native_office_verified", "artifact_provenance_verified", "authorized_for_students"):
                self.assertFalse(result[flag])
            self.assertEqual(result["schema_sha256"], probe.inspect_inventory(provider, list(reversed(tools)))["schema_sha256"])

    def test_missing_and_changed_tools(self):
        tools = self.inventory("excel")
        tools[0]["inputSchema"]["properties"].pop("file_path")
        tools.pop()
        result = probe.inspect_inventory("excel", tools)
        self.assertFalse(result["inventory_compatible"])
        self.assertIn("missing field: file.file_path", result["errors"])
        self.assertIn("missing tool: range_read", result["errors"])

    def test_unexpected_tools_change_hash_not_permission(self):
        tools = self.inventory("access")
        before = probe.inspect_inventory("access", tools)
        tools.append({"name": "access_run_vba", "inputSchema": {"type": "object"}})
        after = probe.inspect_inventory("access", tools)
        self.assertNotEqual(before["schema_sha256"], after["schema_sha256"])
        self.assertFalse(after["authorized_for_students"])

    def test_evidence_roundtrip_recomputes_flags(self):
        tools = self.inventory("access")
        report = probe.inspect_inventory("access", tools)
        envelope = {"report": dict(report, authorized_for_students=True), "tools": tools}
        self.assertEqual(probe.inspect_inventory("access", probe.inventory_tools(envelope)), report)
        with self.assertRaises(ValueError):
            probe.inventory_tools({"report": {}, "tools": {}})

    def test_invalid_inventory(self):
        tools = self.inventory("access")
        for bad in ([tools[0], tools[0]], [{"name": "bad"}], {}, [None]):
            with self.assertRaises(ValueError):
                probe.inspect_inventory("access", bad)


if __name__ == "__main__":
    unittest.main()
