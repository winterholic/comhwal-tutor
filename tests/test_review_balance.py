import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from learning_plan import recommend,final_review_window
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


    def test_final_window_respects_weekdays_and_exam_boundary(self):
        profile=dict(exam_date="2027-01-11",study_preferences=dict(weekdays=[1,2,3,4,5],daily_minutes=60))
        for day,want in (("2027-01-06",False),("2027-01-07",True),("2027-01-08",True),
                         ("2027-01-09",False),("2027-01-11",False),("2027-01-12",False)):
            self.assertIs(final_review_window(profile,day),want,day)
        self.assertFalse(final_review_window({"exam_date":"2027-01-11"},"2027-01-08"))

    def test_final_window_prefers_weak_due_and_protects_unfinished_core(self):
        day="2027-01-08"
        status=dict(profile={"exam_date":"2027-01-11","study_preferences":{"weekdays":[1,2,3,4,5],"daily_minutes":60}},
                    topics=[dict(id="excel.theory",progress={"mastered":True})],
                    available_quiz=["excel.theory"],available_practice=[],pending=None,due=["excel.theory"])
        def row(cid,due,weak=False,priority="core",applied=True,activity=None):
            return dict(id=cid,topic="excel.theory",review_due=due,ordinary_distinct_seen=2 if applied else 0,
                        needs_review=weak,study_priority=priority,suggested_difficulty="reasoning" if applied else "basic",
                        difficulty_evidence={"basic":"independent-pass","applied":"independent-pass"} if applied else {},
                        review_activity=activity or {})
        old=row("old-extension","2027-01-01",priority="extension")
        weak=row("weak-core","2027-01-08",weak=True)
        fresh=row("fresh-core",None,activity={"day":day,"attempts":1,"due_attempts":1})
        rows=[old,weak,fresh]
        self.assertEqual(recommend(status,day,rows)["suggested_concept"],"weak-core")
        # A second due slot is allowed, but not when a core concept has
        # yet to reach its applied check.
        fresh["difficulty_evidence"]={}
        fresh["ordinary_distinct_seen"]=0
        fresh["suggested_difficulty"]="basic"
        result=recommend(status,day,rows)
        self.assertEqual(result["suggested_concept"],"fresh-core")
        self.assertEqual(result["reason"],"unpracticed-concept")
        fresh["difficulty_evidence"]={"basic":"independent-pass","applied":"independent-pass"}
        fresh["ordinary_distinct_seen"]=2
        fresh["suggested_difficulty"]="reasoning"
        fresh["review_activity"]={"day":day,"attempts":2,"due_attempts":2}
        result=recommend(status,day,rows)
        self.assertEqual(result["suggested_concept"],"fresh-core")
        self.assertEqual(result["reason"],"deeper-concept-practice")

    def test_status_distinguishes_due_today_and_overdue(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)) as clock:
            t=Tutor(tmp)
            t.init(2,"theory","2027-02-01")
            for cid in ("computer.binary","computer.hardware"):
                q=t.quiz("computer.general",cid,"basic")
                t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            clock.return_value=date(2027,1,2)
            summary=t.status(compact=True)["concept_review"]
            self.assertEqual((summary["due"],summary["due_today"],summary["overdue"]),(2,2,0))
            clock.return_value=date(2027,1,3)
            summary=t.status(compact=True)["concept_review"]
            self.assertEqual((summary["due"],summary["due_today"],summary["overdue"]),(2,0,2))

if __name__=="__main__":
    unittest.main()
