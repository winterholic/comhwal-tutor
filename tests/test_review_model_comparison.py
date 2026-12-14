import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"benchmarks"),str(ROOT/"plugins/comhwal-tutor/tools")]
from review_model_comparison import replay,bkt_predict,bkt_update,INITIAL
from concept_progress import focus,summarize


class ReviewModelTests(unittest.TestCase):
    def test_shadow_is_deterministic_and_no_fake_fsrs(self):
        r=replay()
        self.assertEqual(r,replay())
        self.assertFalse(r["fsrs_executed"])
        self.assertFalse(r["learning_efficacy_verified"])
        self.assertEqual(r["metrics"]["fsrs"]["n"],0)
        self.assertIsNone(r["metrics"]["fsrs"]["brier"])
        self.assertGreater(r["metrics"]["bkt"]["n"],0)
        self.assertEqual(r["metrics"]["bkt"]["n"],r["metrics"]["beta_reference"]["n"])
        self.assertTrue(0<=r["metrics"]["bkt"]["brier"]<=1)

    def test_evidence_and_leakage(self):
        r=replay()
        for scenario in r["scenarios"]:
            seen=set()
            for row in scenario["rows"]:
                key=(row["item"],row["day"])
                if row["hints"] or key in seen:
                    self.assertFalse(row["eligible"])
                if not row["hints"]:
                    seen.add(key)
            self.assertAlmostEqual(scenario["rows"][0]["bkt"],bkt_predict(INITIAL))
        self.assertGreater(bkt_update(INITIAL,True),bkt_update(INITIAL,False))

    def test_focus_recent_not_lifetime_and_due_rotation(self):
        rows=[
            dict(id="a",topic="t",correct=100,incorrect=0,hinted=0,ordinary_distinct_seen=2,
                 needs_review=False,last_ordinary_day="2026-12-01",recent_independent_failures=0),
            dict(id="b",topic="t",correct=10,incorrect=99,hinted=0,ordinary_distinct_seen=2,
                 needs_review=False,last_ordinary_day="2026-12-10",recent_independent_failures=0)]
        self.assertIsNone(focus(rows,"t"))
        self.assertEqual(focus(rows,"t",due_review=True),"a")
        rows[0].update(needs_review=True,recent_independent_failures=2)
        rows[1].update(needs_review=True,recent_independent_failures=1)
        self.assertEqual(focus(rows,"t"),"a")
        rows[1]["ordinary_distinct_seen"]=0
        self.assertEqual(focus(rows,"t"),"b")

    def test_legacy_days_and_recent_evidence(self):
        bank=[dict(id="a",concept="c"),dict(id="b",concept="c")]
        concepts=[dict(id="c",topic="t",title="C")]
        state={"attempts":[dict(item="a",passed=False,hints=0,evidence="original-quiz-key"),
                           dict(item="a",passed=True,hints=0,evidence="original-quiz-key",day="2026-12-01"),
                           dict(item="b",passed=True,hints=0,evidence="original-quiz-key",day="2026-12-03")]}
        row=summarize(state,bank,concepts,{"t"})[0]
        self.assertEqual(row["recent_independent_failures"],0)
        self.assertEqual(row["last_ordinary_day"],"2026-12-03")


if __name__=="__main__":
    unittest.main()
