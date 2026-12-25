"""Portable array guide oracles; no native Excel, cached results or grading."""
import hashlib
import json
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from zipfile import ZipFile
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/comhwal-tutor"
sys.path.insert(0, str(PLUGIN / "tools"))
from tutor import Tutor
import guided_excel as ge

TOPIC = "excel.array-formulas"


def cells(ws, ref):
    return [[cell.value for cell in row] for row in ws[ref]]


def matmul(a, b):
    return [[sum(x*y for x, y in zip(row, col)) for col in zip(*b)] for row in a]


class ArrayFixtureOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.card = next(c for c in json.loads(
            (PLUGIN / "knowledge/excel-guides.json").read_text(encoding="utf-8")
        ) if c["id"] == TOPIC)

    def check_fixture(self, path):
        wb = load_workbook(path, data_only=False)
        try:
            ws = wb["실습"]
            region, threshold = ws["E2"].value, ws["F2"].value
            sales = cells(ws, "A2:C6")
            selected = [amount for place, amount, _ in sales
                        if place == region and amount >= threshold]
            self.assertEqual(len(selected), 3)
            self.assertNotEqual(selected, [amount for place, amount, _ in sales
                                          if place == region and amount > threshold])
            self.assertNotEqual(sum(selected), sum(amount for place, amount, status in sales
                         if place == region and amount >= threshold and status == "완료"))
            self.assertNotEqual(sum(selected), sum(amount for place, amount, _ in sales
                         if place == region or amount >= threshold))
            self.assertEqual(sum(selected), threshold + 80 + sales[-1][1])
            self.assertEqual([ws["H2"].value, ws["H3"].value], ["조건 합계","조건 개수"])

            values = [row[0] for row in cells(ws, "A10:A15")]
            bins = [row[0] for row in cells(ws, "C10:C11")]
            histogram = [0] * (len(bins) + 1)
            for value in values:
                index = next((i for i, cap in enumerate(bins) if value <= cap), len(bins))
                histogram[index] += 1
            self.assertEqual(histogram, [3,2,1])
            self.assertEqual(sum(histogram), len(values))
            self.assertTrue(all(cap in values for cap in bins))

            transpose = [list(col) for col in zip(*cells(ws, "F10:H11"))]
            self.assertEqual(transpose, [[1,4],[2,5],[3,6]])

            a = cells(ws, "A19:B20")
            b = cells(ws, "D19:E20")
            det = a[0][0] * a[1][1] - a[0][1] * a[1][0]
            self.assertNotEqual(det, 0)
            inv = [[Fraction(a[1][1],det), Fraction(-a[0][1],det)],
                   [Fraction(-a[1][0],det), Fraction(a[0][0],det)]]
            identity = [[1,0],[0,1]]
            self.assertEqual(matmul(a,inv), identity)
            self.assertEqual(matmul(inv,a), identity)
            product = matmul(a,b)
            self.assertEqual(product, [[5,8],[9,12]])
            self.assertNotEqual(product, matmul(b,a))
            self.assertEqual(inv, [[Fraction(1,2),Fraction(-1,6)],
                                   [0,Fraction(1,3)]])

            # Actual workbook targets must be empty and sized to the independent
            # result, not merely present as a declared shape. No precomputed answer.
            results = {"I2:I3": [[sum(selected)],[len(selected)]],
                "D10:D12": [[v] for v in histogram], "J10:K12":transpose,
                "G19:H20":inv, "J19:K20":product}
            for ref, result in results.items():
                area = cells(ws, ref)
                self.assertEqual([len(row) for row in area], [len(row) for row in result])
                self.assertTrue(all(value is None for row in area for value in row))
            self.assertFalse(any(c.data_type == "f" for row in ws.iter_rows() for c in row))
        finally:
            wb.close()
        with ZipFile(path) as z:
            self.assertFalse(any("vbaproject" in n.lower() or "externallinks/" in n.lower()
                                 for n in z.namelist()))

    def test_independent_seeded_array_arithmetic(self):
        for seed in (0,5,20,42,8439,28246):
            with self.subTest(seed=seed), tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)/"array.xlsx"
                result = ge.build(p, TOPIC, seed, self.card)
                self.assertFalse(result["graded"])
                self.assertFalse(result["native_office_verified"])
                self.check_fixture(p)

    def test_real_guide_explains_both_array_input_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Tutor(tmp)
            t.init(1,"practical","2027-12-31")
            with patch("tutor.uuid.uuid4", return_value=SimpleNamespace(hex=f"{42:032x}")):
                guide = t.excel_guide(TOPIC)
            path = Path(guide["path"])
            before = hashlib.sha256(path.read_bytes()).hexdigest()
            self.check_fixture(path)
            self.assertEqual(len(guide["checks"]),7)
            # This contract ensures the exact learner-facing steps teach BOTH
            # legacy multi-cell selection and supported dynamic spill entry.
            instructions = "\n".join(guide["steps"])
            tip = t.guide_coach(guide["guide_id"],check=4)["coaching"]
            for field, value in (("steps",instructions),("coaching",tip["tip"])):
                with self.subTest(field=field):
                    self.assertIn("전체 출력 범위", value)
                    self.assertIn("왼쪽 위 셀", value)
                    self.assertIn("Ctrl+Shift+Enter", value)
                    self.assertIn("일반 Enter", value)
                    self.assertIn("동적 배열", value)
            self.assertEqual(tip["source"], "checklist")
            fresh = Tutor(tmp)
            fresh.guide_coach(guide["guide_id"],[1,2,3,4])
            self.assertEqual(fresh.resume_guide(guide["guide_id"])["steps"],guide["steps"])
            report = fresh.report_guide(guide["guide_id"],"completed",list(range(1,8)))
            self.assertFalse(report["graded"])
            self.assertFalse(report["mastery_updated"])
            self.assertFalse(report["native_office_verified"])
            self.assertEqual(report["evidence"],"learner-self-report")
            self.assertEqual(fresh.status()["attempts"],0)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),before)

    def test_grade_two_cannot_issue_grade_one_array_guide(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-12-31")
            with self.assertRaises(ValueError):
                t.excel_guide(TOPIC)


if __name__=="__main__":
    unittest.main()

