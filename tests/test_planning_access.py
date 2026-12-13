import sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
import access_lab as al
from calendar_plan import settings

JOIN=" FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID "
SQL={
1:"SELECT Students.StudentID, StudentName, Score"+JOIN+"WHERE Score>=70 ORDER BY Students.StudentID",
2:"SELECT ClassCode,SUM(Score)"+JOIN+"GROUP BY ClassCode ORDER BY ClassCode",
3:"SELECT Students.StudentID,StudentName,Score FROM Students LEFT JOIN Scores ON Students.StudentID=Scores.StudentID ORDER BY Students.StudentID",
4:"SELECT ClassCode,AVG(Score)"+JOIN+"GROUP BY ClassCode HAVING AVG(Score)>=70 ORDER BY ClassCode",
5:"SELECT ClassCode,COUNT(*)"+JOIN+"WHERE Score>=60 GROUP BY ClassCode ORDER BY ClassCode",
6:"SELECT Students.StudentID,StudentName,Score"+JOIN+"ORDER BY Score DESC,Students.StudentID"
}

class PlanningAccessTests(unittest.TestCase):
    def test_six_variants(self):
        for n,sql in SQL.items():
            with self.subTest(n=n),tempfile.TemporaryDirectory() as tmp:
                task=al.build(Path(tmp)/"lab",n,42)
                self.assertTrue(al.grade(sql,task)["passed"])
                self.assertFalse(al.grade(sql,task)["native_access_verified"])
        self.assertFalse(al.grade(SQL[1],{"seed":42,"variant":3})["passed"])

    def test_guided_access(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            for topic in ("access.table","access.form","access.report"):
                r=t.access_guide(topic)
                self.assertFalse(r["graded"])
                self.assertTrue((Path(r["path"])/"Students.csv").is_file())
                self.assertIn(r["title"],(Path(r["path"])/"README.txt").read_text(encoding="utf-8-sig"))
            self.assertEqual(t.status()["attempts"],0)
            self.assertIsNone(t.status()["pending"])
            t.access_practice()
            with self.assertRaises(ValueError):
                t.access_guide("access.form")

    def test_plan_calendar_and_budget(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,13)):
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            self.assertFalse(t.study_plan()["configured"])
            plan=t.configure_study(45,[1,3,5])
            self.assertEqual(plan["study_days_until_exam"],8)
            self.assertEqual(plan["available_minutes"],360)
            for d in plan["days"]:
                self.assertIn(date.fromisoformat(d["date"]).isoweekday(),[1,3,5])
                self.assertLess(date.fromisoformat(d["date"]),date(2027,1,1))
                self.assertEqual(sum(b["minutes"] for b in d["blocks"]),45)
            self.assertEqual(Tutor(tmp).study_plan(),plan)
            self.assertFalse(plan["official_readiness"])
            t.quiz("computer.general")
            with self.assertRaises(ValueError):
                t.configure_study(30,[1])
            self.assertTrue(t.study_plan()["pending"])

    def test_invalid_and_past_plan(self):
        for mins,days in ((0,[1]),(60,[]),(60,[1,1]),(60,[8]),(True,[1])):
            with self.assertRaises(ValueError):
                settings(mins,days)
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,2)):
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            result=t.configure_study(60,[1,2,3,4,5,6,7])
            self.assertEqual(result["days"],[])
            self.assertEqual(result["available_minutes"],0)
