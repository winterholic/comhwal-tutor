import sys,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
from unittest.mock import patch
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
import access_lab as al
from tutor import Tutor

class GradingBoundaryTests(unittest.TestCase):
    def test_xml_declaration_and_allocation_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.xlsx"
            cases=[
                ('xl/worksheets/sheet1.xml','<!DOCTYPE x [<!ENTITY a "text">]><x>&a;</x>'),
                ('xl/worksheets/sheet1.xml','<worksheet><mergeCells><mergeCell ref="A1:XFD1048576"/></mergeCells></worksheet>'),
                ('xl/worksheets/sheet1.xml','<worksheet><sheetData><row r="1048576"><c r="A1048576"/></row></sheetData></worksheet>'),
                ('xl/worksheets/sheet1.xml','<worksheet><cols><col min="1" max="16384"/></cols></worksheet>'),
                ('xl/styles.xml','<x>'*65+'</x>'*65),
                ('xl/styles.xml','<x><broken></x>'),
                ('../outside.xml','<x/>'),
            ]
            for name,raw in cases:
                with self.subTest(name=name,raw=raw[:60]):
                    with ZipFile(p,"w") as z:
                        z.writestr(name,raw)
                    with self.assertRaises(ValueError):
                        xp.safe_zip(p)
            with ZipFile(p,"w") as z:
                z.writestr("xl/styles.xml","<x>"+"<n/>"*20+"</x>")
            with patch.object(xp,"MAX_XML_NODES",10):
                with self.assertRaises(ValueError):
                    xp.safe_zip(p)

    def test_snapshot_is_same_bytes_used_for_inspection(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"lab.xlsx"
            rubric=xp.build("excel.references",1,42,p,solved=True)
            original=xp.validate_archive
            def change_after_validation(data):
                original(data)
                p.write_bytes(b"replaced after check")
            with patch.object(xp,"validate_archive",side_effect=change_after_validation):
                self.assertTrue(all(r["status"]=="pass" for r in xp.inspect(p,rubric)))
            self.assertEqual(p.read_bytes(),b"replaced after check")

    def test_malformed_submission_no_attempt(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            q=t.practice("excel.references")
            before=t.state_path.read_bytes()
            Path(q["path"]).write_bytes(b"not a zip")
            with self.assertRaises(ValueError):
                t.submit_excel(q["id"],0)
            self.assertEqual(t.state_path.read_bytes(),before)
            self.assertEqual(t.status()["pending"]["id"],q["id"])

    def test_sql_incidental_order_and_limits(self):
        task={"variant":1,"seed":42}
        sql="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70"
        self.assertFalse(al.grade(sql,task)["passed"])
        self.assertTrue(al.grade(sql+" ORDER BY Students.StudentID",task)["passed"])
        self.assertIsNone(al.grade(sql+" AND load_extension('bad') IS NULL",task)["passed"])

    def test_invalid_profile_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            for grade in (True,1.0,"1"):
                with self.assertRaises(ValueError):
                    t.init(grade,"both","2027-01-01")
                self.assertFalse(t.state_path.exists())
