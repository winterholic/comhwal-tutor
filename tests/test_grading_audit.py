import sys,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
import access_lab as al
from tutor import Tutor

class GradingAuditTests(unittest.TestCase):
    def test_formula_as_text_is_not_formula(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"lab.xlsx"
            r=xp.build("excel.functions",1,42,p)
            wb=load_workbook(p)
            wb.active["B8"]="=SUM(B2:B6)"
            wb.active["B8"].data_type="s"
            wb.save(p)
            wb.close()
            self.assertEqual(xp.inspect(p,r)[0]["status"],"fail")

    def test_formula_normalization_preserves_literal(self):
        self.assertEqual(xp.normalize_formula('=if(A1,"abc","XYZ")'),'=IF(A1,"abc","XYZ")')
        self.assertNotEqual(xp.normalize_formula('=IF(A1,"abc","XYZ")'),xp.normalize_formula('=IF(A1,"ABC","XYZ")'))
        self.assertNotEqual(xp.normalize_formula("=SUM(A1 B1)"),xp.normalize_formula("=SUM(A1B1)"))

    def test_boolean_is_not_number(self):
        self.assertFalse(xp.same_value(True,1))
        self.assertTrue(xp.same_value(1.0,1))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"lab.xlsx"
            r=xp.build("excel.references",1,42,p,solved=True)
            wb=load_workbook(p)
            # Make a numeric original cell 1 in the synthetic test rubric and
            # replace it with Boolean true (Python would otherwise compare equal).
            r["inputs"]["B2"]=1
            wb.active["B2"]=True
            wb.save(p)
            wb.close()
            with self.assertRaises(ValueError):
                xp.inspect(p,r)

    def test_external_archive_relationship(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.xlsx"
            with ZipFile(p,"w") as z:
                z.writestr("xl/_rels/workbook.xml.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="test" Target="https://example.invalid" TargetMode="External"/></Relationships>')
            with self.assertRaises(ValueError):
                xp.safe_zip(p)
            with ZipFile(p,"w") as z:
                z.writestr("xl/connections.xml","<connections/>")
            with self.assertRaises(ValueError):
                xp.safe_zip(p)

    def test_sql_challenge_rejects_assumed_keys(self):
        sql="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70 AND Students.StudentID<=8 ORDER BY Students.StudentID"
        task={"variant":1,"seed":42}
        self.assertTrue(all(al.evaluate_one(sql,al.fixture(42+x),1) for x in (0,101,503)))
        r=al.grade(sql,task)
        self.assertFalse(r["passed"])
        self.assertEqual(r["fixtures_total"],5)
        self.assertTrue(al.grade(sql.replace(" AND Students.StudentID<=8",""),task)["passed"])

    def test_sql_threshold_and_missing_row(self):
        join=" FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID "
        self.assertFalse(al.grade("SELECT Students.StudentID,StudentName,Score"+join+"WHERE Score>70 ORDER BY Students.StudentID",{"variant":1,"seed":42})["passed"])
        self.assertFalse(al.grade("SELECT Students.StudentID,StudentName,Score"+join+"ORDER BY Students.StudentID",{"variant":3,"seed":42})["passed"])

    def test_quiz_invalid_choice_types_preserve_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            q=t.quiz("computer.general")
            for answer in (True,2.0,"2"):
                with self.assertRaises(ValueError):
                    t.submit_quiz(q["id"],answer,0)
            self.assertEqual(t.status()["attempts"],0)
            self.assertEqual(t.status()["pending"]["id"],q["id"])
