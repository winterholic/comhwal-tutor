"""Portable workbook-structure chart-axis visibility oracles; not Excel rendering."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from openpyxl import load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import PatternFill

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor

TOPIC = "excel.presentation-advanced"
CHART_NS = {"c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
            "a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def populate(path, variant, deleted=None, explicit_visible=False):
    """Build the learner work directly from the visible exercise, not solved output."""
    wb = load_workbook(path)
    try:
        ws = wb["실습"]
        if variant in (1, 2):
            assert ws["E2"].value == 70
            expression = "$B2>=$E$2" if variant == 1 else 'AND($B2>=$E$2,$C2="A")'
            ws.conditional_formatting.add("A2:C6", FormulaRule(
                formula=[expression], fill=PatternFill(patternType="solid", fgColor="FFFFC7CE")))
        else:
            assert [ws.cell(1, i).value for i in (1, 2)] == ["월", "매출"]
            assert [ws.cell(i, 1).value for i in range(2, 6)] == ["1월", "2월", "3월", "4월"]
            assert all(type(ws.cell(i, 2).value) is int for i in range(2, 6))
            assert not ws._charts
            chart = BarChart() if variant == 3 else LineChart()
            if variant == 3:
                chart.type, chart.grouping, chart.legend.position = "col", "clustered", "b"
            else:
                chart.grouping, chart.legend = "standard", None
            chart.title = "월별 매출" if variant == 3 else "매출 추이"
            chart.x_axis.title, chart.y_axis.title = ws["A1"].value, ws["B1"].value
            chart.add_data(Reference(ws, min_col=2, min_row=1, max_row=5), titles_from_data=True)
            chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=5))
            if explicit_visible:
                chart.x_axis.delete = chart.y_axis.delete = False
            if deleted:
                getattr(chart, deleted).delete = True
            ws.add_chart(chart, "D2")
        wb.save(path)
    finally:
        wb.close()


def rewrite_omitted_delete_value(path, deleted_axis):
    """Use the ISO boolean default when the attribute is absent."""
    copy = path.with_name("omitted.xlsx")
    with ZipFile(path) as src, ZipFile(copy, "w") as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "xl/charts/chart1.xml":
                xml = ET.fromstring(data)
                kind = {"x_axis": "catAx", "y_axis": "valAx"}[deleted_axis]
                axes = xml.findall(".//c:" + kind, CHART_NS)
                assert len(axes) == 1
                markers = axes[0].findall("c:delete", CHART_NS)
                assert len(markers) == 1
                marker = markers[0]
                true_markers = [node for node in xml.findall(".//c:delete", CHART_NS)
                                if node.get("val") in ("1", "true")]
                assert len(true_markers) == 1 and true_markers[0] is marker
                del marker.attrib["val"]
                data = ET.tostring(xml, encoding="utf-8")
            dst.writestr(info, data)
    copy.replace(path)


def inspect_raw_axes(path):
    with ZipFile(path) as z:
        xml = ET.fromstring(z.read("xl/charts/chart1.xml"))
    result = {}
    for kind in ("catAx", "valAx"):
        axis = xml.find(".//c:" + kind, CHART_NS)
        assert axis is not None
        title = "".join(x.text or "" for x in axis.findall("c:title//a:t", CHART_NS))
        deleted = axis.find("c:delete", CHART_NS)
        result[kind] = (title, None if deleted is None else deleted.get("val", "implicit-true"))
    return result


class ChartAxisVisibilityTests(unittest.TestCase):
    def test_correct_and_deleted_axes_across_both_chart_types_and_seeds(self):
        for variant in (3, 4):
            for seed in (5, 42, 99):
                for mode in ("default", "explicit-visible", "x_axis", "y_axis", "implicit-x", "implicit-y"):
                    with self.subTest(variant=variant, seed=seed, mode=mode), tempfile.TemporaryDirectory() as tmp:
                        p = Path(tmp) / "learner.xlsx"
                        r = xp.build(TOPIC, variant, seed, p)
                        self.assertIn('가로축 제목 "월", 세로축 제목 "매출"', r["question"])
                        deleted = {"implicit-x": "x_axis", "implicit-y": "y_axis"}.get(mode, mode)
                        populate(p, variant, deleted if deleted.endswith("_axis") else None,
                                 explicit_visible=(mode == "explicit-visible"))
                        if mode.startswith("implicit"):
                            rewrite_omitted_delete_value(p, deleted)
                        expected_default = "0" if mode == "explicit-visible" else None
                        expected = {"catAx": ("월", expected_default), "valAx": ("매출", expected_default)}
                        if deleted.endswith("_axis"):
                            target = "catAx" if deleted == "x_axis" else "valAx"
                            expected[target] = (expected[target][0],
                                                "implicit-true" if mode.startswith("implicit") else "1")
                        self.assertEqual(inspect_raw_axes(p), expected)
                        before = hashlib.sha256(p.read_bytes()).hexdigest()
                        self.assertEqual(xp.inspect(p, r)[0]["status"],
                                         "fail" if deleted.endswith("_axis") else "pass")
                        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), before)

    def test_basic_chart_without_required_axis_titles_preserves_existing_rubric(self):
        for variant in xp.variants("excel.chart"):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp) / "chart.xlsx"
                r = xp.build("excel.chart", variant, 42, p, solved=True)
                self.assertNotIn("title", r["checks"][0])
                wb = load_workbook(p)
                wb.active._charts[0].x_axis.delete = True
                wb.save(p)
                wb.close()
                self.assertEqual(xp.inspect(p, r)[0]["status"], "pass")

    def test_real_tutor_both_grades_reject_then_retry_each_chart_type(self):
        for grade in (1, 2):
            with self.subTest(grade=grade), tempfile.TemporaryDirectory() as tmp:
                tutor = Tutor(tmp)
                tutor.init(grade, "practical", "2027-12-31")
                for seed, variant, deleted in ((4, 1, None), (5, 2, None), (6, 3, "x_axis"),
                                                (7, 3, None), (8, 4, "y_axis"), (9, 4, None)):
                    with patch("tutor.uuid.uuid4", return_value=UUID(int=seed)):
                        q = tutor.practice(TOPIC)
                    self.assertEqual(tutor.read()["pending"]["variant"], variant)
                    self.assertNotIn("checks", q)
                    self.assertNotIn("inputs", q)
                    path = Path(q["path"])
                    populate(path, variant, deleted)
                    r = Tutor(tmp).submit_excel(q["id"], 0)
                    self.assertEqual(r["passed"], deleted is None)
                    self.assertEqual(r["independent"], deleted is None)
                    self.assertEqual(r["evidence"], "limited-workbook-structure")
                    self.assertFalse(r["official_score"])
                    self.assertIsNone(Tutor(tmp).status()["pending"])
                self.assertEqual(Tutor(tmp).status()["attempts"], 6)


if __name__ == "__main__":
    unittest.main()
