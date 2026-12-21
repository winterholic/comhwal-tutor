import sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from practical_review import paused_topics
from learning_plan import recommend
import excel_practice as xp

SQL_WRONG="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=100 ORDER BY Students.StudentID"
SQL_OK=SQL_WRONG.replace("Score>=100","Score>=70")


class PracticalRetryTests(unittest.TestCase):
    def test_two_excel_diagnostic_errors_continue_after_pause(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)) as clock:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-15")
            q=t.practical_start("full-excel")
            items=t.read()["pending"]["items"]
            first,second=items[0],items[1]
            self.assertNotEqual(first["topic"],second["topic"])
            t.practical_submit(q["id"],1)
            t.practical_submit(q["id"],2)
            result=t.practical_finish(q["id"])
            self.assertEqual(result["counts"]["fail"],2)
            for i in range(3):
                r=t.next_activity()
                self.assertEqual(r["topic"],first["topic"])
                q=t.practice(r["topic"])
                self.assertFalse(t.submit_excel(q["id"],0)["passed"])
            r=Tutor(tmp).next_activity()
            self.assertEqual(r["topic"],second["topic"])
            self.assertEqual(r["suggested_variant"],second["variant"])
            self.assertIn(first["topic"],r["paused_practical_topics"])
            q=t.practice(second["topic"])
            xp.build(second["topic"],second["variant"],int(q["id"],16),Path(q["path"]),solved=True)
            self.assertTrue(t.submit_excel(q["id"],0)["passed"])
            self.assertEqual(t.learning_report()["practical_review"]["total"],1)
            self.assertNotEqual(t.next_activity().get("topic"),first["topic"])
            clock.return_value=date(2027,1,2)
            self.assertEqual(t.next_activity()["topic"],first["topic"])
            self.assertEqual(t.next_activity()["suggested_variant"],first["variant"])

    def test_both_phase_portable_failure_moves_to_theory(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)):
            t=Tutor(tmp)
            t.init(1,"both","2027-01-15")
            q=t.mock_start("coverage-core")
            for i,item in enumerate(t.read()["pending"]["items"],1):
                t.mock_answer(q["id"],i,item["answer"])
            t.mock_finish(q["id"])
            q=t.practical_start("full-access")
            t.practical_submit(q["id"],2,sql=SQL_WRONG)
            t.practical_finish(q["id"])
            for _ in range(3):
                r=t.next_activity()
                self.assertEqual(r["reason"],"practical-diagnostic-review")
                q=t.access_practice(r["topic"])
                self.assertFalse(t.submit_access_sql(q["id"],SQL_WRONG,0)["passed"])
            r=t.next_activity()
            self.assertEqual(r["action"],"quiz")
            self.assertIn("access.query",r["paused_practical_topics"])
            q=t.quiz(r["topic"],r["suggested_concept"],r["suggested_difficulty"])
            self.assertTrue(t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)["passed"])
            # Explicit retry remains available; correct independent SQL
            # clears the matching review and reopens the topic.
            q=t.access_practice("access.query")
            self.assertEqual(t.next_activity()["action"],"resume")
            self.assertTrue(t.submit_access_sql(q["id"],SQL_OK,0)["passed"])
            self.assertEqual(t.learning_report()["practical_review"]["total"],0)
            self.assertEqual(t.learning_report()["practical_review"]["paused_topics"],[])

    def test_normal_routes_and_no_false_completion(self):
        for topic,action in (("excel.references","practice"),("access.query","access-practice")):
            status=dict(topics=[dict(id=topic,progress={})],available_quiz=[],
                        available_practice=[topic] if action=="practice" else [],
                        available_access_sql=[topic] if action=="access-practice" else [],
                        paused_practical_topics=[topic],pending=None,due=[topic])
            self.assertEqual(recommend(status,"2027-01-01")["reason"],"practical-retry-paused")
            self.assertFalse(recommend(status,"2027-01-01")["official_completion"])
            status["paused_practical_topics"]=[]
            self.assertEqual(recommend(status,"2027-01-02")["action"],action)
        state=dict(attempts=[])
        def add(passed,hints,evidence="limited-workbook-structure",day="2027-01-01"):
            state["attempts"].append(dict(topic="excel.references",passed=passed,hints=hints,evidence=evidence,day=day))
        for _ in range(3):
            add(None,0)
            add(False,0,"unverified-alternative-formula")
        self.assertEqual(paused_topics(state,"2027-01-01",{"excel.references"}),[])
        for _ in range(3):
            add(True,1)
        self.assertEqual(paused_topics(state,"2027-01-01",{"excel.references"}),["excel.references"])
        self.assertEqual(paused_topics(state,"2027-01-02",{"excel.references"}),[])
        add(True,0)
        self.assertEqual(paused_topics(state,"2027-01-01",{"excel.references"}),[])

if __name__=="__main__":
    unittest.main()
