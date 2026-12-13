import csv
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
import access_lab as al
import guided_excel as ge


class NativeOnlyGuideTests(unittest.TestCase):
    def test_access_fixture_matches_all_checklists(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            for topic in al.GUIDED_QUERY_TOPICS:
                g=t.access_guide(topic)
                folder=Path(g["path"])
                with (folder/"Students.csv").open(encoding="utf-8-sig",newline="") as handle:
                    students={int(row["StudentID"]):row["ClassCode"] for row in csv.DictReader(handle)}
                with (folder/"Scores.csv").open(encoding="utf-8-sig",newline="") as handle:
                    scores={int(row["StudentID"]):int(row["Score"]) for row in csv.DictReader(handle)}
                self.assertEqual(len(students),8)
                self.assertEqual(len(scores),7)
                self.assertEqual([i for i,v in scores.items() if v>=70],[2,3,4,6,7])
                self.assertEqual([i for i,v in scores.items() if v>=90],[4,7])
                self.assertEqual([i for i,v in scores.items() if v<60],[1,5])
                self.assertEqual([[sum(students[i]==group and (v>=70)==passed for i,v in scores.items())
                                   for passed in (True,False)] for group in ("A","B","C")],[[2,1],[1,1],[2,0]])
                self.assertFalse(g["graded"])
                self.assertFalse(Tutor(tmp).resume_guide(g["guide_id"])["graded"])
                result=t.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
                self.assertFalse(result["mastery_updated"])
                self.assertNotIn(topic,t.status()["available_access_sql"])
            self.assertEqual(t.status()["attempts"],0)

    def test_excel_fixtures_and_grade_gates(self):
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"practical","2027-01-01")
                for topic in ("excel.goal-seek","excel.scenario"):
                    g=t.excel_guide(topic)
                    wb=load_workbook(g["path"])
                    try:
                        ws=wb.active
                        self.assertEqual(ws["B4"].value,"=B2*B3")
                        if topic=="excel.goal-seek":
                            self.assertEqual(ws["B5"].value%ws["B2"].value,0)
                            self.assertGreater(ws["B5"].value//ws["B2"].value,ws["B3"].value)
                        else:
                            self.assertEqual([ws[f"D{i}"].value for i in (2,3,4)],["기준","보수","낙관"])
                            self.assertEqual((ws["E2"].value,ws["F2"].value),(ws["B2"].value,ws["B3"].value))
                    finally:
                        wb.close()
                    with ZipFile(g["path"]) as z:
                        self.assertFalse(any("vbaproject" in n.lower() for n in z.namelist()))
                    self.assertFalse(g["native_office_verified"])
                    self.assertNotIn(topic,t.status()["available_practice"])
                if grade==2:
                    for topic in al.GUIDED_QUERY_TOPICS:
                        with self.assertRaises(ValueError):
                            t.access_guide(topic)


if __name__=="__main__":
    unittest.main()
