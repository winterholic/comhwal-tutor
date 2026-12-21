import sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from concept_progress import retry_paused,available_rows
from learning_plan import recommend

class ConceptRetryPauseTests(unittest.TestCase):
    def test_three_failures_switch_and_resume_next_day(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)) as clock:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-02")
            t.configure_study(10,list(range(1,8)))
            cid="computer.binary"
            for n in range(3):
                q=t.quiz("computer.general",cid)
                p=t.read()["pending"]
                t.submit_quiz(q["id"],p["answer"]%4+1,0)
                self.assertEqual(retry_paused(next(r for r in t.concept_status() if r["id"]==cid),"2027-01-01"),n==2)
            r=Tutor(tmp).next_activity()
            self.assertNotEqual(r.get("suggested_concept"),cid)
            self.assertIn(cid,r["paused_concepts"])
            q=t.quiz("computer.general",cid)
            self.assertEqual(t.next_activity()["action"],"resume")
            t.abandon(q["id"])
            clock.return_value=date(2027,1,2)
            row=next(r for r in t.concept_status() if r["id"]==cid)
            self.assertTrue(row["needs_review"])
            self.assertFalse(retry_paused(row,"2027-01-02"))
            self.assertIn(row,available_rows([row],"2027-01-02"))

    def test_diagnostic_and_due_routes_do_not_bypass_pause(self):
        row=dict(id="x",topic="excel.theory",needs_review=True,coverage_review_needed=True,
                 last_ordinary_day="2027-01-01",last_day_nonindependent=3,
                 suggested_difficulty="basic",ordinary_distinct_seen=2)
        status=dict(topics=[dict(id="excel.theory",progress={"due":"2027-01-01"})],
                    available_quiz=["excel.theory"],available_practice=[],pending=None,due=["excel.theory"])
        r=recommend(status,"2027-01-01",[row])
        self.assertEqual(r["reason"],"concept-retry-paused")
        self.assertEqual(r["next_review"],"2027-01-02")
        self.assertFalse(r["official_completion"])
        self.assertEqual(recommend(status,"2027-01-02",[row])["reason"],"due-review")
        other=dict(row,id="y",needs_review=False,coverage_review_needed=False,last_day_nonindependent=0,ordinary_distinct_seen=0)
        self.assertEqual(recommend(status,"2027-01-01",[row,other])["action"],"quiz")
        self.assertEqual(available_rows([row,other],"2027-01-01"),[other])

    def test_hinted_attempt_counts_without_claiming_wrong_answer(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)):
            t=Tutor(tmp)
            t.init(1,"theory","2027-01-02")
            for _ in range(3):
                q=t.quiz("access.theory","access.null")
                t.submit_quiz(q["id"],t.read()["pending"]["answer"],1)
            row=next(r for r in t.concept_status() if r["id"]=="access.null")
            self.assertEqual(row["incorrect"],0)
            self.assertEqual(row["hinted"],3)
            self.assertTrue(retry_paused(row,"2027-01-01"))

if __name__=="__main__":
    unittest.main()
