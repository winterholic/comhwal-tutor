import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from learning_plan import recommend
from concept_progress import daily_review_activity

class ReviewBalanceTests(unittest.TestCase):
    def test_due_check_advances_tier_and_next_slot_is_new(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)) as clock:
            t=Tutor(tmp)
            t.init(2,"theory","2027-03-01")
            t.configure_study(60,list(range(1,8)))
            for cid in ("computer.binary","computer.hardware"):
                for tier in ("basic","applied"):
                    q=t.quiz("computer.general",cid,tier)
                    t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            clock.return_value=date(2027,1,4)
            r=t.next_activity()
            self.assertEqual(r["reason"],"concept-due-review")
            self.assertEqual(r["suggested_difficulty"],"reasoning")
            q=t.quiz(r["topic"],r["suggested_concept"],r["suggested_difficulty"])
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            fresh=Tutor(tmp)
            self.assertEqual(fresh.status(compact=True)["concept_review"]["today"],dict(attempts=1,due_attempts=1))
            r=fresh.next_activity()
            self.assertNotEqual(r["reason"],"concept-due-review")
            self.assertNotIn(r["suggested_concept"],("computer.binary","computer.hardware"))
            q=fresh.quiz(r["topic"],r["suggested_concept"],r["suggested_difficulty"])
            fresh.submit_quiz(q["id"],fresh.read()["pending"]["answer"],0)
            r=fresh.next_activity()
            self.assertEqual(r["reason"],"concept-due-review")
            self.assertEqual(r["suggested_concept"],"computer.hardware")
            self.assertEqual(r["review_due"],"2027-01-04")

    def test_due_work_not_dropped_after_soft_share(self):
        row=dict(id="x",topic="excel.theory",review_due="2027-01-01",
                 ordinary_distinct_seen=2,needs_review=False,suggested_difficulty="reasoning",
                 difficulty_evidence={"basic":"independent-pass","applied":"independent-pass","reasoning":"independent-pass"},
                 review_activity={"day":"2027-01-02","attempts":1,"due_attempts":1})
        status=dict(profile={"study_preferences":{"daily_minutes":10}},topics=[dict(id="excel.theory",progress={"mastered":True})],
                    available_quiz=["excel.theory"],available_practice=[],pending=None,due=["excel.theory"])
        r=recommend(status,"2027-01-02",[row])
        self.assertEqual(r["reason"],"concept-due-review")
        self.assertEqual(r["suggested_difficulty"],"applied")
        self.assertEqual(r["review_due"],"2027-01-01")
        self.assertEqual(daily_review_activity([row],"2027-01-03"),dict(attempts=0,due_attempts=0))
        status["pending"]={"topic":"excel.theory","id":"existing"}
        self.assertEqual(recommend(status,"2027-01-02",[row])["action"],"resume")

if __name__=="__main__":
    unittest.main()
