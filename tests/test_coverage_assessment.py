import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor


class CoverageAssessmentTests(unittest.TestCase):
    def test_grade_edition_core_and_full(self):
        for grade,year,full,core in ((1,2026,50,45),(1,2027,52,47),(2,2026,34,31),(2,2027,36,33)):
            for mode,n in (("coverage",full),("coverage-core",core)):
                with self.subTest(grade=grade,year=year,mode=mode),tempfile.TemporaryDirectory() as tmp:
                    t=Tutor(tmp)
                    t.init(grade,"theory",f"{year}-12-31")
                    q=t.mock_start(mode)
                    self.assertEqual(q["total"],n)
                    items=t.read()["pending"]["items"]
                    self.assertEqual(len({i["concept"] for i in items}),n)
                    self.assertTrue(all(i["item"].startswith("coverage-") for i in items))
                    from tutor import load_json
                    original={x["concept"] for x in load_json(ROOT/"plugins/comhwal-tutor/knowledge/coverage-assessment.json")}
                    eligible={r["id"] for r in t.concept_status() if r["id"] in original and (mode=="coverage" or r["study_priority"]=="core")}
                    self.assertEqual({i["concept"] for i in items},eligible)
                    self.assertNotIn("answer",q["current"])
                    self.assertEqual(Tutor(tmp).status()["pending"]["current"],q["current"])
                    r=t.mock_finish(q["id"])
                    self.assertEqual(r["coverage_summary"]["unanswered"],n)
                    self.assertFalse(r["official_score"])

    def test_wrong_diagnostic_reopens_previously_studied_concept(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-12-31")
            concept="computer.binary"
            q=t.quiz("computer.general",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            q=t.mock_start("coverage")
            items=t.read()["pending"]["items"]
            for i,item in enumerate(items,1):
                choice=item["answer"]%4+1 if item["concept"]==concept else item["answer"]
                public=t.mock_answer(q["id"],i,choice)
                self.assertNotIn("correct",public)
            r=t.mock_finish(q["id"])
            self.assertEqual(r["correct"],r["total"]-1)
            self.assertEqual(t.learning_report()["latest_coverage"]["coverage_summary"]["assessed"],36)
            def row():
                return next(c for c in t.concept_status() if c["id"]==concept)
            self.assertTrue(row()["coverage_review_needed"])
            self.assertTrue(row()["needs_review"])
            self.assertEqual(t.next_activity()["suggested_concept"],concept)
            self.assertEqual(t.next_activity()["suggested_difficulty"],"basic")
            q=t.quiz("computer.general",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],1)
            self.assertTrue(row()["coverage_review_needed"])
            q=t.quiz("computer.general",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertFalse(row()["coverage_review_needed"])
            self.assertEqual(t.status()["attempts"],3)

    def test_practical_phase_and_pending_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-12-31")
            with self.assertRaises(ValueError):
                t.mock_start("coverage")
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-12-31")
            q=t.mock_start("coverage-core")
            before=t.state_path.read_bytes()
            with self.assertRaises(ValueError):
                t.mock_start("coverage")
            with self.assertRaises(ValueError):
                t.lesson("computer.binary")
            self.assertEqual(before,t.state_path.read_bytes())
            t.abandon(q["id"])


if __name__=="__main__":
    unittest.main()
