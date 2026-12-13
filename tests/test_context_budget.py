import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,save_json
from context_view import finish_summary
from learning_plan import recommend

class ContextBudgetTests(unittest.TestCase):
    def test_long_history_bounded_and_lossless(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            s=t.read()
            s["mock_history"]=[dict(id=str(i),kind="mini-theory-diagnostic",correct=4,total=12,concept_evidence=[{"concept":"computer.hardware","passed":True,"unanswered":False}]*12,missed=[{"question":"example"}]) for i in range(1000)]
            s["guides"]={str(i):dict(topic="excel.pivot",outcome="completed",day="2026-12-13") for i in range(1000)}
            s["progress"]["computer.general"]=dict(mastered=True,streak_items=["a","b"],due="2027-01-01")
            save_json(t.state_path,s)
            before=t.state_path.read_bytes()
            full=t.status()
            small=t.status(compact=True)
            a=len(json.dumps(full,ensure_ascii=False).encode("utf-8"))
            b=len(json.dumps(small,ensure_ascii=False).encode("utf-8"))
            print(f"context fixture: full={a} compact={b} bytes")
            self.assertLess(b,12000)
            self.assertLess(b,a/10)
            self.assertEqual(len(small["mock_history"]),3)
            self.assertEqual(small["history_counts"]["theory"],1000)
            self.assertEqual(small["guide_outcome_counts"]["completed"],1000)
            self.assertEqual(small["completed_guided_topics"],["excel.pivot"])
            self.assertNotIn("concept_evidence",small["mock_history"][0])
            self.assertEqual(recommend(full,"2026-12-13"),recommend(small,"2026-12-13"))
            self.assertEqual(t.state_path.read_bytes(),before)
            self.assertEqual(t.learning_report()["totals"]["guided_completed"],1000)

    def test_review_pages_and_exam_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            q=t.mock_start("mini")
            result=t.mock_finish(q["id"])
            summary=finish_summary(result)
            self.assertNotIn("missed",summary)
            self.assertNotIn("concept_evidence",summary)
            self.assertEqual(summary["review_total"],12)
            a=t.assessment_review(q["id"],0,5)
            b=t.assessment_review(q["id"],a["next_offset"],5)
            c=t.assessment_review(q["id"],b["next_offset"],5)
            self.assertEqual(a["items"]+b["items"]+c["items"],result["missed"])
            self.assertIsNone(c["next_offset"])
            for offset,limit in ((-1,5),(0,11),(True,5),(0,0)):
                with self.assertRaises(ValueError):
                    t.assessment_review(q["id"],offset,limit)
            with self.assertRaises(ValueError):
                t.assessment_review("unknown")
            pending=t.practical_start()
            with self.assertRaises(ValueError):
                t.assessment_review(q["id"])
            t.abandon(pending["id"])
