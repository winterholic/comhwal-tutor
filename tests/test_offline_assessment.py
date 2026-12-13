import sys
import tempfile
import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,load_json
import mock_exam as me
import access_lab as al

JOIN="SELECT Students.StudentID, StudentName, Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70 ORDER BY Students.StudentID"
GROUP="SELECT ClassCode, SUM(Score) FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID GROUP BY ClassCode ORDER BY ClassCode"

class OfflineTests(unittest.TestCase):
    def test_access_variants(self):
        for n,sql in ((1,JOIN),(2,GROUP)):
            with self.subTest(n=n), tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"lab"
                task=al.build(path,n,42)
                self.assertTrue((path/"Students.csv").is_file())
                self.assertTrue((path/"Scores.csv").is_file())
                self.assertTrue(al.grade(sql,task)["passed"])
                self.assertFalse(al.grade(sql,task)["native_access_verified"])
                wrong=JOIN.replace(">=70",">=0") if n==1 else GROUP.replace("SUM(Score)","COUNT(Score)")
                self.assertFalse(al.grade(wrong,task)["passed"])

    def test_sql_restrictions(self):
        task={"seed":42,"variant":1}
        for sql in ("DROP TABLE Scores","SELECT load_extension('x')","SELECT * FROM sqlite_master",
                    "SELECT * FROM Scores; DELETE FROM Students","SELECT 1"):
            with self.subTest(sql=sql):
                self.assertIsNone(al.grade(sql,task)["passed"])

    def test_access_profile_and_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            with self.assertRaises(ValueError):
                t.access_practice()
            other=Tutor(Path(tmp)/"one")
            other.init(1,"practical","2027-01-01")
            q=other.access_practice()
            self.assertNotIn("seed",q)
            self.assertIsNone(other.submit_access_sql(q["id"],"SELECT 1",0)["passed"])
            self.assertEqual(other.status()["attempts"],0)
            self.assertTrue(other.submit_access_sql(q["id"],JOIN,0)["passed"])
            self.assertEqual(other.status()["attempts"],1)
            topic=next(x for x in other.status()["topics"] if x["id"]=="access.query")
            self.assertFalse(topic["progress"])
            self.assertEqual(other.access_practice()["kind"],"access-sql")

    def test_mock_grade_and_key_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            for grade,total in ((1,12),(2,8)):
                with self.subTest(grade=grade):
                    t=Tutor(Path(tmp)/str(grade))
                    t.init(grade,"both","2027-01-01")
                    q=t.mock_start()
                    self.assertEqual(q["total"],total)
                    self.assertNotIn("items",q)
                    self.assertNotIn("answer",q["current"])
                    with self.assertRaises(ValueError):
                        t.quiz("computer.general")
                    state=t.read()["pending"]
                    for i,item in enumerate(state["items"],1):
                        r=t.mock_answer(q["id"],i,item["answer"])
                        self.assertNotIn("correct",r)
                    self.assertTrue(r["complete"])
                    result=t.mock_finish(q["id"])
                    self.assertEqual(result["correct"],total)
                    self.assertFalse(result["official_score"])
                    self.assertEqual(len(result["subjects"]),grade==1 and 3 or 2)
                    self.assertEqual(t.status()["attempts"],0)
                    self.assertEqual(len(t.status()["mock_history"]),1)

    def test_mock_expiry_and_resume(self):
        at=datetime(2026,12,13,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            with patch.object(me,"now",return_value=at):
                q=t.mock_start()
                with self.assertRaises(ValueError):
                    t.mock_answer(q["id"],2,1)
                t.mock_answer(q["id"],1,1)
                self.assertEqual(Tutor(tmp).next_activity()["pending"]["current"]["number"],2)
            with patch.object(me,"now",return_value=at+timedelta(hours=1)):
                self.assertTrue(t.status()["pending"]["expired"])
                with self.assertRaises(ValueError):
                    t.mock_answer(q["id"],2,1)
                report=t.mock_finish(q["id"])
                self.assertEqual(sum(x["unanswered"] for x in report["subjects"].values()),7)
                self.assertTrue(report["expired"])
                self.assertIsNone(t.status()["pending"])

    def test_mock_practical_profile_rejects(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            with self.assertRaises(ValueError):
                t.mock_start()

if __name__=="__main__":
    unittest.main()
