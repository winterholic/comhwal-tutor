import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from review_schedule import update
from openpyxl import load_workbook

class GuidedReviewTests(unittest.TestCase):
    def test_spacing_and_failure(self):
        p={}
        update(p,"a",True,0,"2026-12-13")
        self.assertEqual(p["due"],"2026-12-14")
        update(p,"b",True,0,"2026-12-13")
        self.assertTrue(p["mastered"])
        self.assertEqual(p["due"],"2026-12-16")
        update(p,"c",True,0,"2026-12-14")
        self.assertEqual(p["due"],"2026-12-16")
        update(p,"a",True,0,"2026-12-16")
        self.assertEqual(p["interval_days"],7)
        self.assertEqual(p["due"],"2026-12-23")
        update(p,"b",True,0,"2026-12-16")
        self.assertEqual(p["interval_days"],7)
        update(p,"b",True,1,"2026-12-23")
        self.assertFalse(p["mastered"])
        self.assertEqual(p["due"],"2026-12-24")

    def test_legacy_progress(self):
        p={"mastered":True,"streak_items":["a","b"],"due":"2026-12-13"}
        update(p,"a",True,0,"2026-12-13")
        self.assertEqual(p["interval_days"],7)

    def test_guides_no_active_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            for topic in ("excel.pivot","excel.macro","excel.vba"):
                g=t.excel_guide(topic)
                self.assertFalse(g["graded"])
                self.assertFalse(g["native_office_verified"])
                path=Path(g["path"])
                self.assertEqual(path.parent.name,"excel-guides")
                wb=load_workbook(path)
                try:
                    self.assertEqual(wb.active.max_row,9)
                    self.assertEqual(wb.active["A1"].value,"지역")
                finally:
                    wb.close()
                with ZipFile(path) as z:
                    self.assertFalse(any("vbaProject" in n for n in z.namelist()))
            self.assertEqual(t.status()["attempts"],0)
            t.quiz("computer.general")
            with self.assertRaises(ValueError):
                t.excel_guide("excel.pivot")

    def test_grade_phase(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            with self.assertRaises(ValueError):
                t.excel_guide("excel.vba")
            self.assertTrue(t.excel_guide("excel.pivot")["steps"])
            other=Tutor(Path(tmp)/"theory")
            other.init(1,"theory","2027-01-01")
            with self.assertRaises(ValueError):
                other.excel_guide("excel.macro")
