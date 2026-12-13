import asyncio
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("office_excel_trial", ROOT / "scripts/office_excel_trial.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FakeExcel:
    def __init__(self, fault=None):
        self.fault = fault
        self.calls = []
        self.path = None

    async def __call__(self, name, args):
        self.calls.append((name, args.copy()))
        action = args["action"]
        if action == "open":
            self.path = Path(args["file_path"])
            if not self.path.is_file() or self.path.name != "synthetic.xlsx":
                raise AssertionError("not a generated fixture")
            if self.fault == "missing-session":
                return {"success": True}
            if self.fault == "open-timeout":
                await asyncio.sleep(1)
            return {"success": True, "workbook_session_id": "owned"}
        if action == "inspect":
            if self.fault == "inspect-error":
                return {"success": False, "errorMessage": "provider failure"}
            if self.fault == "inspect-timeout":
                await asyncio.sleep(1)
            if self.fault == "partial":
                return {"success": True, "partialState": {"outcome": "unknown"}}
            if self.fault == "oversize":
                return {"success": True, "data": "x" * 70000}
            return {"success": True, "sheets": {"count": 1, "omittedCount": 0,
                    "items": [{"name": "Wrong" if self.fault == "wrong-shape" else "Synthetic",
                               "usedRowCount": 4, "usedColumnCount": 4}]}}
        if action == "close":
            if self.fault == "close-error":
                return {"success": False}
            if self.fault == "mutate":
                self.path.write_bytes(b"modified")
            return {"success": True}
        raise AssertionError("unexpected action")


class ExcelTrialTests(unittest.IsolatedAsyncioTestCase):
    async def test_success_exact_calls(self):
        fake = FakeExcel()
        result = await module.trial(fake)
        self.assertEqual(result["status"], "contract-matched")
        self.assertTrue(result["fixture_unchanged"])
        self.assertFalse(result["native_office_verified"])
        self.assertFalse(result["authorized_for_students"])
        self.assertEqual([(name, args["action"]) for name, args in fake.calls],
                         [("file", "open"), ("workbook_read", "inspect"), ("file", "close")])
        self.assertEqual(fake.calls[-1][1], {"action": "close", "workbook_session_id": "owned", "save": False})
        self.assertFalse(fake.path.exists())

    async def test_inspection_errors_close_only_owned_session(self):
        for fault in ("inspect-error", "partial", "oversize", "wrong-shape"):
            with self.subTest(fault=fault):
                fake = FakeExcel(fault)
                result = await module.trial(fake)
                self.assertEqual(result["status"], "unverified")
                self.assertTrue(result["close_confirmed"])
                self.assertEqual(fake.calls[-1][1]["workbook_session_id"], "owned")

    async def test_unknown_open_never_discovers_or_attaches(self):
        for fault in ("missing-session", "open-timeout"):
            fake = FakeExcel(fault)
            result = await module.trial(fake, timeout=0.02)
            self.assertTrue(result["recovery_required"])
            self.assertEqual(len(fake.calls), 1)

    async def test_close_failure_and_mutation(self):
        for fault in ("close-error", "mutate", "inspect-timeout"):
            fake = FakeExcel(fault)
            result = await module.trial(fake, timeout=0.02)
            self.assertEqual(result["status"], "unverified")
            self.assertTrue(result["recovery_required"])
        self.assertTrue(result["close_confirmed"])


if __name__ == "__main__":
    unittest.main()
