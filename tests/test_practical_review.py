import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from practical_review import outstanding
from openpyxl import load_workbook
import excel_practice as xp

SQL_OK="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70 ORDER BY Students.StudentID"


class PracticalReviewTests(unittest.TestCase):
    def test_excel_exact_template_and_clear_on_independent_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-12-31")
            q=t.practical_start("full-excel")
            item=t.read()["pending"]["items"][4]
            t.practical_submit(q["id"],5)
            result=t.practical_finish(q["id"])
            self.assertEqual(result["counts"]["fail"],1)
            self.assertEqual(t.status()["attempts"],0)
            r=t.next_activity()
            self.assertEqual((r["reason"],r["topic"],r["suggested_variant"]),
                ("practical-diagnostic-review",item["topic"],item["variant"]))
            self.assertEqual(t.learning_report()["practical_review"]["total"],1)
            demo=t.demo(item["topic"])
            self.assertTrue(Path(demo["path"]).is_file())
            for hints in (1,0):
                task=t.practice(item["topic"])
                private=t.read()["pending"]
                self.assertEqual(private["variant"],item["variant"])
                self.assertNotEqual(task["path"],q["items"][4]["path"])
                xp.build(item["topic"],item["variant"],int(task["id"],16),Path(task["path"]),solved=True)
                self.assertTrue(t.submit_excel(task["id"],hints)["passed"])
                self.assertEqual(t.learning_report()["practical_review"]["total"],int(hints>0))

    def test_access_wrong_sql_not_manual_or_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-12-31")
            q=t.practical_start("full-access")
            t.practical_submit(q["id"],1,confirmed=True)
            t.practical_submit(q["id"],2,sql=SQL_OK.replace("Score>=70","Score>=100"))
            t.practical_submit(q["id"],3,sql="DELETE FROM Students")
            t.practical_finish(q["id"])
            r=t.next_activity()
            self.assertEqual((r["action"],r["topic"],r["suggested_variant"]),("access-practice","access.query",1))
            task=t.access_practice(r["topic"])
            self.assertEqual(t.read()["pending"]["variant"],1)
            self.assertTrue(t.submit_access_sql(task["id"],SQL_OK,0)["passed"])
            self.assertEqual(t.learning_report()["practical_review"]["total"],0)

    def test_markers_latest_verdict_and_legacy(self):
        t="excel.references"
        ev="limited-workbook-structure"
        def report(verdict,marker,variant=2,evidence=ev):
            return dict(id="assessment",attempts_at_finish=marker,items=[
                dict(number=1,topic=t,variant=variant,verdict=verdict,evidence=evidence)])
        def attempt(item,hints=0):
            return dict(topic=t,item=item,evidence=ev,passed=True,hints=hints)
        s=dict(attempts=[attempt("ref-2"),attempt("ref-1")],practical_history=[report("fail",1)])
        self.assertEqual(len(outstanding(s)),1)
        s["attempts"].append(attempt("ref-2",1))
        self.assertEqual(len(outstanding(s)),1)
        s["attempts"].append(attempt("ref-2"))
        self.assertEqual(outstanding(s),[])
        s["practical_history"].append(report("fail",4))
        self.assertEqual(len(outstanding(s)),1)
        s["practical_history"].append(report("unverified",4))
        self.assertEqual(len(outstanding(s)),1)
        s["practical_history"].append(report("pass",4))
        self.assertEqual(outstanding(s),[])
        s["practical_history"].append(report("fail",None))
        self.assertEqual(outstanding(s),[])

    def test_budget_retains_failed_extension(self):
        from study_budget import policy
        from learning_plan import PREREQUISITES
        from unittest.mock import patch
        from datetime import date
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,21)):
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            q=t.practical_start("full-excel")
            t.practical_submit(q["id"],5)
            t.practical_finish(q["id"])
            plan=t.configure_study(10,[1,2,3,4,5,6,7])
            self.assertNotIn("excel.function-library",plan["study_budget"]["deferred_topics"])
            self.assertEqual(t.next_activity()["topic"],"excel.function-library")


if __name__=="__main__":
    unittest.main()
