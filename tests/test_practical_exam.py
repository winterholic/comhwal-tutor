import sys
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
import mock_exam as me
import excel_practice as xp
from openpyxl import load_workbook

class PracticalTests(unittest.TestCase):
    def test_blueprints_and_grade_phase(self):
        with tempfile.TemporaryDirectory() as tmp:
            for grade,total in ((1,6),(2,5)):
                t=Tutor(Path(tmp)/str(grade))
                t.init(grade,"practical","2027-01-01")
                q=t.practical_start()
                self.assertEqual(len(q["items"]),total)
                self.assertFalse(q["official_score"])
                self.assertEqual(q["coverage"],"excel-only")
                for i in q["items"]:
                    self.assertNotIn("checks",i)
                    self.assertNotIn("inputs",i)
                    self.assertTrue(Path(i["path"]).is_file())
                with self.assertRaises(ValueError):
                    t.practice("excel.functions")
                self.assertEqual(t.next_activity()["pending"]["id"],q["id"])
            t=Tutor(Path(tmp)/"theory")
            t.init(2,"theory","2027-01-01")
            with self.assertRaises(ValueError):
                t.practical_start()

    def test_frozen_submission_and_expiry(self):
        at=datetime(2026,12,13,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            with patch.object(me,"now",return_value=at):
                q=t.practical_start()
                first=t.read()["pending"]["items"][0]
                path=Path(q["items"][0]["path"])
                wb=load_workbook(path)
                for c in first["checks"]:
                    wb.active[c["cell"]]=c["accepted"][0]
                wb.save(path)
                wb.close()
                r=t.practical_submit(q["id"],1)
                self.assertTrue(r["items"][0]["submitted"])
                self.assertNotIn("verdict",r["items"][0])
                with self.assertRaises(ValueError):
                    t.practical_submit(q["id"],1)
                # Changes after submission cannot alter the stored verdict.
                wb=load_workbook(path)
                for c in first["checks"]:
                    wb.active[c["cell"]]=None
                wb.save(path)
                wb.close()
                with self.assertRaises(ValueError):
                    t.lesson("computer.hardware")
            with patch.object(me,"now",return_value=at+timedelta(hours=1)):
                fresh=Tutor(tmp)
                self.assertTrue(fresh.status()["pending"]["expired"])
                with self.assertRaises(ValueError):
                    fresh.practical_submit(q["id"],2)
                result=fresh.practical_finish(q["id"])
                self.assertEqual(result["counts"]["pass"],1)
                self.assertEqual(result["counts"]["unsubmitted"],4)
                self.assertFalse(result["mastery_updated"])
                self.assertEqual(fresh.status()["attempts"],0)
                self.assertEqual(len(fresh.status()["practical_history"]),1)

    def test_unverified_and_abandon(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            q=t.practical_start()
            Path(q["items"][0]["path"]).unlink()
            t.practical_submit(q["id"],1)
            r=t.practical_finish(q["id"])
            self.assertEqual(r["counts"]["unverified"],1)
            q=t.practical_start()
            t.abandon(q["id"])
            self.assertIsNone(t.status()["pending"])
            self.assertEqual(len(t.status()["practical_history"]),1)
