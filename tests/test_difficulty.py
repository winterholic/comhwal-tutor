import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,load_json,save_json
from learning_plan import recommend

class DifficultyTests(unittest.TestCase):
    def answer(self,t,q,passed=True,hints=0):
        key=t.read()["pending"]["answer"]
        return t.submit_quiz(q["id"],key if passed else key%4+1,hints)
    def test_adaptive_tiers_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            for tier in ("basic","applied","reasoning"):
                q=t.quiz("excel.theory","excel.reference","auto")
                self.assertEqual(q["difficulty"],tier)
                self.assertNotIn("answer",q)
                self.assertEqual(Tutor(tmp).status()["pending"],q)
                self.assertTrue(self.answer(t,q)["passed"])
            row=next(r for r in t.concept_status() if r["id"]=="excel.reference")
            self.assertEqual(row["difficulty_evidence"],{k:"independent-pass" for k in ("basic","applied","reasoning")})
    def test_hints_and_wrong_do_not_unlock(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            q=t.quiz("excel.theory","excel.reference","auto")
            self.answer(t,q,hints=1)
            q=t.quiz("excel.theory","excel.reference","auto")
            self.assertEqual(q["difficulty"],"basic")
            self.answer(t,q)
            q=t.quiz("excel.theory","excel.reference","auto")
            self.assertEqual(q["difficulty"],"applied")
            self.answer(t,q,passed=False)
            q=t.quiz("excel.theory","excel.reference","auto")
            self.assertEqual(q["difficulty"],"basic")
    def test_grade_edition_and_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2026-12-31")
            for args in (("computer.general","computer.ai","reasoning"),("access.theory","access.sql","applied"),("computer.general",None,"auto"),("excel.theory","excel.reference","bogus")):
                with self.assertRaises(ValueError):
                    t.quiz(*args)
            q=t.mock_start("mini")
            with self.assertRaises(ValueError):
                t.quiz("excel.theory","excel.reference","applied")
            self.assertEqual(t.status()["pending"]["id"],q["id"])
    def test_recommend_deeper_even_after_sample_mastery(self):
        status={"topics":[{"id":"excel.theory","progress":{"mastered":True,"due":"2029-01-01"}}],
                "available_practice":[],"available_quiz":["excel.theory"],"pending":None,"due":[]}
        row={"id":"excel.reference","topic":"excel.theory","ordinary_distinct_seen":1,
             "suggested_difficulty":"applied","difficulty_evidence":{"basic":"independent-pass"}}
        r=recommend(status,"2026-12-14",[row])
        self.assertEqual(r["reason"],"deeper-concept-practice")
        self.assertEqual(r["suggested_difficulty"],"applied")
        row.update(suggested_difficulty="reasoning",difficulty_evidence={"basic":"independent-pass","applied":"independent-pass"})
        self.assertEqual(recommend(status,"2026-12-14",[row])["suggested_difficulty"],"reasoning")
