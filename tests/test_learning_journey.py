import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from openpyxl import load_workbook

class LearningJourneyTests(unittest.TestCase):
    def test_full_journey(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,13)):
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            self.assertTrue(t.configure_study(60,[1,3,5])["configured"])
            q=t.quiz("computer.general")
            self.assertTrue(t.submit_quiz(q["id"],q["choices"].index("실행 중인 프로그램 데이터를 임시 저장")+1,0)["passed"])
            q=t.practice("excel.references")
            wb=load_workbook(q["path"])
            for i in range(2,5):
                wb.active[f"D{i}"]=f"=B{i}*C{i}"
            wb.save(q["path"])
            wb.close()
            self.assertTrue(t.submit_excel(q["id"],0)["passed"])
            q=t.access_practice()
            sql="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70 ORDER BY Students.StudentID"
            self.assertTrue(t.submit_access_sql(q["id"],sql,0)["passed"])
            g=t.excel_guide("excel.pivot")
            r=t.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
            self.assertFalse(r["mastery_updated"])
            q=t.mock_start("independent")
            t.mock_answer(q["id"],1,1)
            t.mock_finish(q["id"])
            q=t.practical_start()
            t.practical_finish(q["id"])
            fresh=Tutor(tmp)
            before=fresh.state_path.read_bytes()
            report=fresh.learning_report()
            self.assertEqual(report["totals"]["auto_attempts"],2)
            self.assertEqual(report["totals"]["auto_correct"],2)
            self.assertEqual(report["totals"]["portable_attempts"],1)
            self.assertEqual(report["totals"]["guided_completed"],1)
            self.assertEqual(len(report["theory_assessments"]),1)
            self.assertEqual(len(report["practical_assessments"]),1)
            self.assertFalse(report["official_readiness"])
            self.assertFalse(report["native_office_verified"])
            self.assertFalse(report["pending"])
            self.assertEqual(before,fresh.state_path.read_bytes())
            self.assertFalse(next(x for x in report["topics"] if x["topic"]=="excel.pivot")["sample_mastered"])

    def test_guide_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            g=t.access_guide("access.form")
            gid=g["guide_id"]
            for outcome,checks in (("completed",[]),("needs-help",[999]),("needs-help",[1,1]),("invalid",[])):
                with self.assertRaises(ValueError):
                    t.report_guide(gid,outcome,checks)
            with self.assertRaises(ValueError):
                t.report_guide("fake","needs-help",[])
            q=t.quiz("computer.general")
            with self.assertRaises(ValueError):
                t.report_guide(gid,"needs-help",[1])
            t.abandon(q["id"])
            t.report_guide(gid,"needs-help",[1])
            with self.assertRaises(ValueError):
                t.report_guide(gid,"needs-help",[])
            self.assertEqual(t.status()["attempts"],0)
            self.assertEqual(t.learning_report()["totals"]["guided_needs_help"],1)

    def test_old_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            self.assertEqual(t.learning_report()["totals"]["guided_reports"],0)
            self.assertEqual(t.status()["guided_reports"],[])
            self.assertEqual(t.learning_report()["topic_count"],2)
