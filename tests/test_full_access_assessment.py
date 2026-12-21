import sys,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from context_view import finish_summary
import mock_exam as me

Q1="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70 ORDER BY Students.StudentID"
Q2="SELECT ClassCode,COUNT(*),COUNT(Scores.Score) FROM Students LEFT JOIN Scores ON Students.StudentID=Scores.StudentID GROUP BY ClassCode ORDER BY ClassCode"


class FullAccessAssessmentTests(unittest.TestCase):
    def test_access_task_contract_and_separate_evidence(self):
        at=datetime(2026,12,21,12,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp,patch.object(me,"now",return_value=at):
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            q=t.practical_start("full-access")
            self.assertEqual(q["remaining_seconds"],2700)
            self.assertEqual(len(q["items"]),6)
            self.assertEqual(q["coverage"],"access-portable-and-manual")
            self.assertEqual(len({i["path"] for i in q["items"]}),1)
            self.assertEqual({p.suffix for p in Path(q["items"][0]["path"]).iterdir()},{".csv",".txt"})
            self.assertFalse(q["native_office_verified"])
            self.assertEqual(Tutor(tmp).status()["pending"],q)
            before=t.state_path.read_bytes()
            for number,kwargs in ((1,{}),(1,{"confirmed":False}),(2,{"confirmed":True}),(2,{"sql":Q1,"confirmed":True})):
                with self.assertRaises(ValueError):
                    t.practical_submit(q["id"],number,**kwargs)
            self.assertEqual(before,t.state_path.read_bytes())
            for n in (1,4,5,6):
                out=t.practical_submit(q["id"],n,confirmed=True)
                self.assertTrue(out["items"][n-1]["submitted"])
                self.assertNotIn("verdict",out["items"][n-1])
            t.practical_submit(q["id"],2,sql=Q1)
            t.practical_submit(q["id"],3,sql=Q2)
            r=t.practical_finish(q["id"])
            self.assertEqual(r["portable_counts"]["pass"],2)
            self.assertEqual(r["manual_summary"]["reported"],4)
            self.assertEqual(r["counts"]["unverified"],4)
            self.assertFalse(r["mastery_updated"])
            self.assertEqual(t.status()["attempts"],0)
            self.assertEqual(finish_summary(r)["manual_summary"],r["manual_summary"])
            self.assertNotIn("items",finish_summary(r))
            self.assertEqual(t.assessment_review(q["id"])["items"][0]["evidence"],"learner-reported-manual")

    def test_expiry_unsupported_sql_and_grade_gate(self):
        at=datetime(2026,12,21,12,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            before=t.state_path.read_bytes()
            with self.assertRaises(ValueError):
                t.practical_start("full-access")
            self.assertEqual(before,t.state_path.read_bytes())
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            with patch.object(me,"now",return_value=at):
                q=t.practical_start("full-access")
                t.practical_submit(q["id"],2,sql="DELETE FROM Students")
                with self.assertRaises(ValueError):
                    t.practical_submit(q["id"],2,sql=Q1)
            with patch.object(me,"now",return_value=at+timedelta(minutes=45)):
                with self.assertRaises(ValueError):
                    t.practical_submit(q["id"],1,confirmed=True)
                r=t.practical_finish(q["id"])
                self.assertEqual(r["portable_counts"]["unverified"],1)
                self.assertEqual(r["portable_counts"]["unsubmitted"],1)
                self.assertEqual(r["manual_summary"]["unsubmitted"],4)
                self.assertFalse(r["official_score"])

    def test_excel_mcp_summary_preserves_sections(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            q=t.practical_start("full-excel")
            with self.assertRaises(ValueError):
                t.practical_submit(q["id"],1,confirmed=True)
            r=t.practical_finish(q["id"])
            self.assertEqual(finish_summary(r)["sections"],r["sections"])


if __name__=="__main__":
    unittest.main()
