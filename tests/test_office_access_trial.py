import asyncio
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("office_access_trial", ROOT / "scripts/office_access_trial.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class FakeAccess:
    def __init__(self, fault=None):
        self.calls = []
        self.fault = fault
        self.path = None

    async def __call__(self, name, args):
        self.calls.append((name, args.copy()))
        if name != "access_close":
            self.path = Path(args["db_path"])
            assert self.path.read_bytes() == b"MOCK ONLY: not an Access database"
        if name == "access_list_linked_tables":
            if self.fault == "timeout":
                await asyncio.sleep(1)
            if self.fault == "text-error":
                return "ERROR in tool"
            if self.fault == "linked":
                return json.dumps({"count": 1, "linked_tables": [{"name": "External"}]})
            if self.fault == "incomplete":
                return json.dumps({"count": 0})
            if self.fault == "bool":
                return json.dumps({"count": False, "linked_tables": []})
            return json.dumps({"count": 0, "linked_tables": []})
        if name == "access_list_objects":
            obj = {k: list(v) for k, v in mod.OBJECTS.items()}
            if self.fault == "macro":
                obj["macro"] = ["AutoExec"]
            return json.dumps(obj)
        if name == "access_table_info":
            table = args["table_name"]
            return json.dumps({"table_name": table, "is_linked": self.fault == "late-link",
                               "connect": "", "fields": [{"name": n} for n in mod.FIELDS[table]]})
        if name == "access_close":
            if self.fault == "mutate":
                self.path.write_bytes(b"modified")
            if self.fault == "attached":
                return "MCP disconnected. The user's Access instance remains open."
            return mod.CLOSE_OK
        raise AssertionError("unexpected tool")


class AccessTrialTests(unittest.IsolatedAsyncioTestCase):
    async def test_exact_sequence(self):
        fake = FakeAccess()
        r = await mod.trial(fake)
        self.assertEqual(r["status"], "contract-matched")
        self.assertFalse(r["native_office_verified"])
        self.assertFalse(r["authorized_for_students"])
        self.assertEqual([n for n, _ in fake.calls], ["access_list_linked_tables", "access_list_objects",
                         "access_table_info", "access_table_info", "access_close"])
        self.assertTrue(fake.calls[0][1]["names_only"])
        self.assertTrue(fake.calls[0][1]["mask_password"])
        self.assertEqual(fake.calls[-1][1], {})

    async def test_link_gate(self):
        for fault in ("linked", "incomplete", "text-error", "bool", "timeout"):
            with self.subTest(fault=fault):
                fake = FakeAccess(fault)
                r = await mod.trial(fake, timeout=0.02)
                self.assertEqual(r["status"], "unverified")
                self.assertEqual([n for n, _ in fake.calls], ["access_list_linked_tables", "access_close"])

    async def test_unexpected_objects_and_metadata(self):
        for fault in ("macro", "late-link"):
            fake = FakeAccess(fault)
            r = await mod.trial(fake)
            self.assertEqual(r["status"], "unverified")
            self.assertEqual(fake.calls[-1][0], "access_close")
            self.assertLess(len(fake.calls), 5)

    async def test_cleanup(self):
        for fault in ("attached", "mutate"):
            r = await mod.trial(FakeAccess(fault))
            self.assertEqual(r["status"], "unverified")
            self.assertTrue(r["recovery_required"])


if __name__ == "__main__":
    unittest.main()
