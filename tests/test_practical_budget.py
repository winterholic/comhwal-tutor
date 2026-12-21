import sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,save_json
from study_budget import remaining_minutes,priorities
from practical_skills import evidence,retained,choose
from practical_flow import run
import excel_practice as xp

class PracticalBudgetTests(unittest.TestCase):
    def test_remaining_managed_families_after_two_passes(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)):
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-03")
            t.configure_study(10,list(range(1,8)))
            topic="excel.calculation-toolbox"
            for n in (1,4):
                d=t.demo(topic)
                q=t.practice(topic)
                self.assertEqual(t.read()["pending"]["variant"],n)
                self.assertEqual(d["teaching"]["id"],q["skill_id"])
                xp.build(topic,n,int(q["id"],16),Path(q["path"]),solved=True)
                self.assertTrue(t.submit_excel(q["id"],0)["passed"])
            status=t.status(compact=True)
            self.assertEqual(status["workbook_work"][topic],{"total":8,"remaining":6,"focused_remaining":2})
            self.assertEqual(remaining_minutes(status,topic,priorities()),45)
            self.assertEqual(remaining_minutes(status,topic,priorities(),focused=True),15)
            self.assertGreater(t.next_activity()["study_budget"]["estimated_shortfall_minutes"],0)
            s=t.read()
            s["attempts"].append(dict(topic="excel.function-library",item="excel.function-library-12",
              evidence="limited-workbook-structure",passed=False,hints=0,day="2027-01-01"))
            save_json(t.state_path,s)
            budget=t.next_activity()["study_budget"]
            self.assertNotIn("excel.function-library",budget["deferred_topics"])
            q=t.practice("excel.function-library")
            self.assertEqual(t.read()["pending"]["variant"],12)

    def test_focused_replay(self):
        for name,baseline in (("grade2-focused",62),("grade1-focused",88)):
            with self.subTest(name=name):
                r=run(name)
                print("focused-practical-flow:",r)
                self.assertTrue(r["rest"],r)
                self.assertEqual(r["initial_budget"]["mode"],"focused")
                self.assertGreater(r["initial_budget"]["estimated_shortfall_minutes"],0)
                self.assertLess(r["actions"],baseline,r)
                self.assertEqual(r["pending_retained_families"],[],r)
                self.assertEqual(r["pending_retained_sql"],[],r)
                self.assertFalse(set(r["unvisited_practical"])-set(r["final_budget"]["deferred_topics"]),r)
                self.assertFalse(r["official_readiness"])
                self.assertFalse(r["native_office_verified"])

if __name__=="__main__":
    unittest.main()
