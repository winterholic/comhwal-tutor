"""Portable workbook fixture oracles; these tests never run native Excel."""
import hashlib
import json
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/comhwal-tutor"
sys.path.insert(0, str(PLUGIN / "tools"))
import guided_excel as ge
from tutor import Tutor


def rows(ws, area):
    return [tuple(c.value for c in row) for row in ws[area]]


def label_totals(ws):
    first = rows(ws, "A2:B4")
    second = rows(ws, "D2:E4")
    by_label = dict(first)
    for label, amount in second:
        by_label[label] += amount
    by_position = {
        label: amount + other_amount
        for (label, amount), (_, other_amount) in zip(first, second)
    }
    return first, second, by_label, by_position


class GuidedFixtureOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cards = {
            c["id"]: c
            for c in json.loads((PLUGIN / "knowledge/excel-guides.json").read_text(encoding="utf-8"))
        }

    def inspect_fixture(self, topic, seed):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "guide.xlsx"
            guide = ge.build(p, topic, seed, self.cards[topic])
            self.assertFalse(guide["graded"])
            self.assertFalse(guide["native_office_verified"])
            self.assertEqual(guide["steps"], self.cards[topic]["steps"])
            with ZipFile(p) as z:
                self.assertFalse(any(
                    "vbaproject" in n.lower() or "externallinks/" in n.lower()
                    for n in z.namelist()
                ))
            wb = load_workbook(p, data_only=False)
            try:
                ws = wb["실습"]
                if topic == "excel.subtotal":
                    self.assertIn("A1:C7", guide["steps"][0])
                    self.assertEqual(rows(ws, "A1:C1"), [("지역", "상품", "매출")])
                    observed = rows(ws, "A2:C7")
                    groups = [x[0] for x in observed]
                    self.assertEqual(groups, ["서울", "수원"] * 3)
                    self.assertEqual(len({r[1] for r in observed}), 6)
                    self.assertTrue(all(type(r[2]) is int and r[2] > 0 for r in observed))
                    # Independent arithmetic and sorted-group traversal.
                    totals = defaultdict(int)
                    for group, _, amount in observed:
                        totals[group] += amount
                    sorted_rows = sorted(observed, key=lambda r: r[0])
                    self.assertEqual([r[0] for r in sorted_rows], ["서울"] * 3 + ["수원"] * 3)
                    self.assertEqual(totals["서울"], sum(r[2] for r in sorted_rows[:3]))
                    self.assertEqual(totals["수원"], sum(r[2] for r in sorted_rows[3:]))
                    self.assertEqual(sum(totals.values()), sum(r[2] for r in observed))
                elif topic == "excel.consolidation":
                    self.assertIn("A1:B4", guide["steps"][0])
                    self.assertIn("D1:E4", guide["steps"][0])
                    self.assertIn("G1", guide["steps"][1])
                    self.assertEqual(rows(ws, "A1:B1"), [("상품", "매출")])
                    self.assertEqual(rows(ws, "D1:E1"), [("상품", "매출")])
                    first, second, by_label, by_position = label_totals(ws)
                    self.assertEqual([r[0] for r in first], ["A", "B", "C"])
                    self.assertEqual([r[0] for r in second], ["C", "A", "B"])
                    self.assertTrue(all(type(r[1]) is int and 100 <= r[1] <= 990 for r in first + second))
                    self.assertEqual(sum(by_label.values()), sum(r[1] for r in first + second))
                    # The exact teaching purpose is to distinguish labels from positions.
                    self.assertNotEqual(by_label, by_position, f"seed {seed} hides the label-vs-position distinction")
                    self.assertTrue(all(v is None for row in rows(ws, "G1:H4") for v in row))
                elif topic == "excel.goal-seek":
                    self.assertEqual([ws[f"A{i}"].value for i in range(1,6)], ["항목","단가","수량","매출","목표 매출"])
                    self.assertEqual(ws["B4"].value, "=B2*B3")
                    unit, initial, target = ws["B2"].value, ws["B3"].value, ws["B5"].value
                    answer, remainder = divmod(target, unit)
                    self.assertEqual(remainder, 0)
                    self.assertGreater(answer, initial)
                    self.assertEqual(answer * unit, target)
                    self.assertIn("B4", guide["steps"][1])
                    self.assertIn("B5", guide["steps"][1])
                    self.assertIn("B3", guide["steps"][1])
                elif topic == "excel.scenario":
                    self.assertEqual([ws[f"A{i}"].value for i in range(1,5)], ["항목","수량","단가","매출"])
                    self.assertEqual(ws["B4"].value, "=B2*B3")
                    self.assertEqual(rows(ws, "D1:F1"), [("시나리오","수량","단가")])
                    scenarios = rows(ws, "D2:F4")
                    self.assertEqual([r[0] for r in scenarios], ["기준","보수","낙관"])
                    self.assertEqual(scenarios[0][1:], (ws["B2"].value, ws["B3"].value))
                    self.assertTrue(all(type(x) is int and x > 0 for r in scenarios for x in r[1:]))
                    amounts = {name: quantity * unit for name, quantity, unit in scenarios}
                    self.assertLess(amounts["보수"], amounts["기준"])
                    self.assertLess(amounts["기준"], amounts["낙관"])
                    self.assertIn("B2:B3", guide["steps"][1])
                    self.assertIn("B4", guide["steps"][3])
                elif topic == "excel.data-table":
                    self.assertEqual([ws[f"A{i}"].value for i in range(1,5)], ["항목","단가","수량","매출"])
                    self.assertEqual(ws["B4"].value, "=B2*B3")
                    values = [r[0] for r in rows(ws, "D2:D6")]
                    self.assertEqual(values, [1,2,4,5,8])
                    unit, original = ws["B2"].value, ws["B3"].value
                    self.assertTrue(type(unit) is int and unit > 0)
                    self.assertEqual(original, 3)
                    products = [unit * n for n in values]
                    self.assertEqual(len(set(products)), 5)
                    self.assertNotIn(unit * original, products)
                    self.assertTrue(all(v is None for row in rows(ws, "E1:E6") for v in row))
                    self.assertIn("D1:E6", guide["steps"][1])
                    self.assertIn("E1", guide["steps"][1])
                    self.assertIn("B3", guide["steps"][1])
                else:
                    self.fail(topic)
            finally:
                wb.close()

    def test_seeded_five_topic_workbook_contracts(self):
        for topic in ("excel.subtotal", "excel.consolidation", "excel.goal-seek",
                      "excel.scenario", "excel.data-table"):
            for seed in (0, 5, 20, 42, 8439, 28246):
                with self.subTest(topic=topic, seed=seed):
                    self.inspect_fixture(topic, seed)

    def test_real_tutor_seeded_consolidation_stays_guided(self):
        for grade in (1,2):
            with self.subTest(grade=grade), tempfile.TemporaryDirectory() as tmp:
                t = Tutor(tmp)
                t.init(grade,"both","2027-01-01")
                with patch("tutor.uuid.uuid4", return_value=SimpleNamespace(hex=f"{8439:032x}")):
                    g = t.excel_guide("excel.consolidation")
                path = Path(g["path"])
                original = hashlib.sha256(path.read_bytes()).hexdigest()
                wb = load_workbook(path)
                try:
                    _, _, by_label, by_position = label_totals(wb.active)
                    self.assertNotEqual(by_label, by_position)
                finally:
                    wb.close()
                self.assertFalse(g["graded"])
                self.assertFalse(g["native_office_verified"])
                fresh = Tutor(tmp)
                coaching = fresh.guide_coach(g["guide_id"], [1,2])
                self.assertFalse(coaching["graded"])
                self.assertEqual(fresh.resume_guide(g["guide_id"])["checks"], g["checks"])
                report = fresh.report_guide(g["guide_id"], "completed", list(range(1,len(g["checks"])+1)))
                self.assertFalse(report["graded"])
                self.assertFalse(report["mastery_updated"])
                self.assertFalse(report["native_office_verified"])
                self.assertEqual(fresh.status()["attempts"],0)
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), original)


if __name__ == "__main__":
    unittest.main()
