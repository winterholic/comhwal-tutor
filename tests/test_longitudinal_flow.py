import sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor
from longitudinal_flow import run

class LongitudinalTests(unittest.TestCase):
    def test_same_subject_reviews_are_independent_and_rest_date(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)) as clock:
            t=Tutor(tmp)
            t.init(2,"theory","2027-03-01")
            for cid in ("computer.binary","computer.hardware"):
                for tier in ("basic","applied"):
                    q=t.quiz("computer.general",cid,tier)
                    t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            clock.return_value=date(2027,1,4)
            fresh=Tutor(tmp)
            r=fresh.next_activity()
            self.assertEqual(r["reason"],"concept-due-review")
            self.assertEqual(r["suggested_concept"],"computer.binary")
            q=fresh.quiz(r["topic"],r["suggested_concept"],r["suggested_difficulty"])
            fresh.submit_quiz(q["id"],fresh.read()["pending"]["answer"],0)
            rows={r["id"]:r for r in fresh.concept_status()}
            self.assertEqual(rows["computer.binary"]["review_due"],"2027-01-11")
            self.assertEqual(rows["computer.hardware"]["review_due"],"2027-01-04")
            self.assertEqual(fresh.status(compact=True)["concept_review"]["due"],1)
            r=fresh.next_activity()
            self.assertEqual(r["suggested_concept"],"computer.hardware")
            self.assertEqual(r["reason"],"concept-due-review")
            q=fresh.quiz(r["topic"],r["suggested_concept"],r["suggested_difficulty"])
            fresh.submit_quiz(q["id"],fresh.read()["pending"]["answer"]%4+1,0)
            row=next(r for r in fresh.concept_status() if r["id"]=="computer.hardware")
            self.assertEqual(row["review_due"],"2027-01-05")
            self.assertEqual(row["review_interval_days"],1)

    def test_multi_day_profiles(self):
        for name in ("7d-cram","14d-weekdays","30d-lapse"):
            with self.subTest(name=name):
                r=run(name)
                print("longitudinal-flow:",{k:v for k,v in r.items() if k!="ledger"})
                self.assertEqual(len(r["ledger"]),r["days"])
                self.assertGreater(r["reviewed_concepts"],0)
                self.assertTrue(all(x["questions"]<=r["allowance"] for x in r["ledger"]))
                self.assertTrue(all(x["questions"]==0 for x in r["ledger"] if not x["study_day"]))
                self.assertFalse(r["official_readiness"])
                self.assertFalse(r["actual_minutes_measured"])
                self.assertEqual(r["due_at_exam"],r["overdue_at_exam"]+r["due_on_exam"])
                self.assertLessEqual(r["weak_due_at_exam"],r["due_at_exam"])
                self.assertGreater(r["independent_applied"],0)
                self.assertGreaterEqual(r["independent_applied"],r["independent_reasoning"])
                if name=="7d-cram":
                    self.assertGreaterEqual(r["seen_concepts"],46)
                    self.assertEqual(r["first_pass_unfinished"],[])
                    self.assertEqual(r["weak_at_exam"],[])
                if name=="14d-weekdays":
                    self.assertEqual(r["never_seen"],[])
                if name=="30d-lapse":
                    self.assertEqual(len(r["lapse_concepts"]),3)
                    self.assertGreaterEqual(r["reviewed_concepts"],30)

if __name__=="__main__":
    unittest.main()
