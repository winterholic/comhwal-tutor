import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,theory_cards,study_questions,save_json
from study_budget import focus_rows
from bank_audit import run


class TheoryExpansionTests(unittest.TestCase):
    def test_counts_and_all_concepts_have_three_tiers(self):
        audit=run()
        self.assertEqual(audit["total"],552)
        self.assertEqual(audit["concepts"],70)
        self.assertEqual(audit["pilot_pairs"],22)
        for grade,count in ((1,70),(2,48)):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"theory","2027-01-01")
                self.assertEqual(len(t.concept_status()),count)
                if grade==2:
                    with self.assertRaises(ValueError):
                        t.lesson("access.field-rules")
                    with self.assertRaises(ValueError):
                        t.quiz("access.theory","access.field-rules")

    def test_expanded_tiers_resume_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"theory","2027-01-01")
            for concept in ("computer.binary","excel.mixed-reference","access.join-types"):
                c=t.lesson(concept)
                self.assertEqual(c["scope_status"],"supplementary-unverified")
                for tier in ("basic","applied","reasoning"):
                    q=t.quiz(c["topic"],concept,"auto")
                    self.assertEqual(q["difficulty"],tier)
                    self.assertNotIn("answer",q)
                    self.assertEqual(Tutor(tmp).status()["pending"],q)
                    self.assertTrue(t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)["passed"])
                r=next(r for r in t.concept_status() if r["id"]==concept)
                self.assertEqual(r["difficulty_evidence"],{k:"independent-pass" for k in ("basic","applied","reasoning")})

    def test_focused_priority_and_explicit_study(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,15)):
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            t.configure_study(10,[1,2,3,4,5,6,7])
            self.assertEqual(t.study_plan()["study_budget"]["mode"],"focused")
            rows=t.concept_status()
            reduced=focus_rows(rows,{"mode":"focused"})
            self.assertIn("computer.binary",{r["id"] for r in reduced})
            self.assertNotIn("computer.multimedia",{r["id"] for r in reduced})
            self.assertEqual(t.lesson("computer.multimedia")["study_priority"],"extension")
            q=t.quiz("computer.general","computer.multimedia")
            key=t.read()["pending"]["answer"]
            t.submit_quiz(q["id"],key%4+1,0)
            self.assertIn("computer.multimedia",{r["id"] for r in focus_rows(t.concept_status(),{"mode":"focused"})})
            self.assertEqual(len(focus_rows(rows,{"mode":"standard"})),len(rows))

    def test_separate_assessments_unchanged_and_shared_expanded(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"theory","2027-01-01")
            for mode,n in (("extended",60),("independent",30),("pilot-pre",22),("pilot-post",22)):
                q=t.mock_start(mode)
                self.assertEqual(q["total"],n)
                items=t.read()["pending"]["items"]
                if mode=="extended":
                    self.assertTrue(any(x["item"].startswith(("expansion-","contrast-","transfer-","detail-")) for x in items))
                else:
                    prefix="assessment-" if mode=="independent" else mode+"-"
                    self.assertTrue(all(x["item"].startswith(prefix) for x in items))
                t.mock_finish(q["id"])


if __name__=="__main__":
    unittest.main()
