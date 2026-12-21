import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from learner_flow import run,LIMIT
from tutor import Tutor
from learning_plan import recommend
from study_budget import theory_work,policy

class LearnerFlowTests(unittest.TestCase):
    def test_synthetic_profiles(self):
        results={name:run(name) for name in ("novice","skilled","short-prep","retake","persistent")}
        for name in ("novice","skilled","short-prep","retake"):
            r=results[name]
            self.assertTrue(r["rest"],r)
            self.assertEqual(r["targets_pending"],[],r)
            self.assertEqual(r["coverage_weak"],0,r)
            self.assertFalse(r["official_readiness"])
        self.assertGreater(results["novice"]["ordinary_questions"],results["skilled"]["ordinary_questions"])
        self.assertLess(results["short-prep"]["ordinary_questions"],results["skilled"]["ordinary_questions"])
        self.assertEqual(results["short-prep"]["tiers"].get("basic",0),0)
        self.assertEqual(results["short-prep"]["tiers"].get("reasoning",0),0)
        self.assertGreater(results["retake"]["tiers"].get("basic",0),0)
        r=results["persistent"]
        self.assertTrue(r["rest"],r)
        self.assertEqual(r["final_reason"],"concept-retry-paused")
        self.assertEqual(r["targets_pending"],["computer.binary"])
        self.assertEqual(r["paused_concept_count"],1)
        self.assertEqual(r["unresolved_failure_attempts"],3)
        self.assertLess(r["ordinary_questions"],LIMIT)
        self.assertLessEqual(r["max_consecutive_concept"],3)
        print("learner-flow:",results)

    def test_two_sample_passes_do_not_zero_theory_budget(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)):
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-02")
            t.configure_study(10,list(range(1,8)))
            for _ in range(2):
                q=t.quiz("computer.general","computer.hardware","basic")
                t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            status=t.status(compact=True)
            self.assertTrue(next(x["progress"]["mastered"] for x in status["topics"] if x["id"]=="computer.general"))
            self.assertGreater(status["theory_work"]["computer.general"]["remaining"],0)
            self.assertEqual(t.next_activity()["study_budget"]["mode"],"focused")
            self.assertGreater(t.study_plan()["study_budget"]["estimated_all_minutes"],160)
            self.assertEqual(t.next_activity()["study_budget"],policy(status,"2027-01-01"))

    def test_wrong_upper_tier_not_skipped_after_prerequisite_pass(self):
        row=dict(id="sample",topic="excel.theory",ordinary_distinct_seen=2,needs_review=True,
                 suggested_difficulty="applied",difficulty_evidence={"basic":"independent-pass","applied":"independent-pass","reasoning":"needs-practice"})
        status=dict(topics=[dict(id="excel.theory",progress={"mastered":True})],available_quiz=["excel.theory"],
                    available_practice=[],due=[],pending=None)
        self.assertEqual(recommend(status,"2027-01-01",[row])["suggested_concept"],"sample")
        self.assertEqual(theory_work([row])["excel.theory"],{"total":3,"remaining":1})

if __name__=="__main__":
    unittest.main()
