import sys,tempfile,unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from study_budget import focus_rows,priorities
from learning_plan import recommend
from calendar_plan import make_plan

class LearningEfficiencyTests(unittest.TestCase):
    def test_coverage_shortcut_is_not_basic_mastery(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,21)):
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            t.configure_study(10,[1,2,3,4,5,6,7])
            q=t.mock_start("coverage-core")
            for i,item in enumerate(t.read()["pending"]["items"],1):
                t.mock_answer(q["id"],i,item["answer"])
            t.mock_finish(q["id"])
            r=t.next_activity()
            self.assertEqual(r["suggested_difficulty"],"applied")
            self.assertTrue(r["basic_deferred_by_coverage"])
            self.assertEqual(t.status()["attempts"],0)
            q=t.quiz(r["topic"],r["suggested_concept"],"auto")
            self.assertEqual(q["difficulty"],"applied")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"]%4+1,0)
            q=t.quiz(r["topic"],r["suggested_concept"],"auto")
            self.assertEqual(q["difficulty"],"basic")
            t.abandon(q["id"])

    def test_focused_rows_keep_evidence_separate(self):
        raw=dict(id="x",topic="excel.theory",suggested_difficulty="basic",coverage_sample_correct=True,
                 needs_review=False,difficulty_evidence={"applied":"independent-pass"},ordinary_distinct_seen=1)
        result=focus_rows([raw],{"mode":"focused"})[0]
        self.assertEqual(result["suggested_difficulty"],"applied")
        self.assertNotIn("basic",result["difficulty_evidence"])
        self.assertEqual(raw["suggested_difficulty"],"basic")
        self.assertEqual(focus_rows([raw],{"mode":"standard"}),[raw])
        status=dict(topics=[dict(id="excel.theory",progress={"mastered":False})],
                    available_quiz=["excel.theory"],available_practice=[],due=[],pending=None)
        self.assertEqual(recommend(status,"2026-12-21",[result])["action"],"rest")

    def test_calendar_caps_and_skips_completed_guides(self):
        day="2026-12-21"
        prefs=dict(daily_minutes=120,weekdays=list(range(1,8)))
        status=dict(profile=dict(exam_date="2027-02-01",study_preferences=prefs),
                    topics=[dict(id="excel.references",title="참조",phase="practical",progress={}),
                            dict(id="excel.pivot",title="피벗",phase="practical",progress={})],
                    available_practice=["excel.references"],available_quiz=[],available_access_sql=[],
                    completed_guided_topics=["excel.pivot"],due=[],pending=None)
        plan=make_plan(status,day,prefs)
        totals=Counter()
        for d in plan["days"]:
            self.assertEqual(d["minutes"]+d["unallocated_minutes"],120)
            for b in d["blocks"]:
                totals[b["topic"]]+=b["minutes"]
        self.assertEqual(totals,{"excel.references":priorities()["excel.references"]["estimated_minutes"]})
        self.assertTrue(any(d["minutes"]==0 for d in plan["days"]))
        status["due"]=["excel.pivot"]
        self.assertTrue(any(b["topic"]=="excel.pivot" for d in make_plan(status,day,prefs)["days"] for b in d["blocks"]))

if __name__=="__main__":
    unittest.main()
