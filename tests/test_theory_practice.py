import sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from datetime import date
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,theory_cards,curriculum
from theory_practice import links,outstanding
from practical_review import identity
import excel_practice as xp

class TheoryPracticeTests(unittest.TestCase):
    def test_registry_eligible_and_templates(self):
        concepts={c["id"]:c for c in theory_cards()}
        topics={t["id"]:t for t in curriculum()["topics"]}
        registry=links()
        self.assertEqual(len(registry),25)
        self.assertEqual(len({r["concept"] for r in registry}),25)
        for r in registry:
            self.assertIn(r["concept"],concepts)
            self.assertIsNotNone(identity(r["topic"],r["variant"]))
            self.assertTrue(r["connection"])
            self.assertEqual(set(topics[concepts[r["concept"]]["topic"]]["grades"]),set(topics[r["topic"]]["grades"]))

    def test_theory_correction_fresh_excel_and_hints(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,21)):
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            concept="excel.counting"
            q=t.quiz("excel.theory",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"]%4+1,0)
            self.assertEqual(t.learning_report()["theory_practice_review"]["ready"],0)
            q=t.quiz("excel.theory",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],1)
            self.assertEqual(t.learning_report()["theory_practice_review"]["ready"],0)
            q=t.quiz("excel.theory",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            t.configure_study(10,[1,2,3,4,5,6,7])
            r=t.next_activity()
            self.assertEqual((r["reason"],r["source_concept"],r["topic"],r["suggested_variant"]),
                ("theory-to-practice-transfer",concept,"excel.function-library",1))
            self.assertNotIn("excel.function-library",r["study_budget"]["deferred_topics"])
            d=t.demo(r["topic"])
            self.assertTrue(Path(d["path"]).is_file())
            for hints in (1,0):
                q=t.practice(r["topic"])
                self.assertEqual(t.read()["pending"]["variant"],1)
                self.assertNotEqual(q["path"],d["path"])
                self.assertEqual(t.next_activity()["action"],"resume")
                xp.build(r["topic"],1,int(q["id"],16),Path(q["path"]),solved=True)
                self.assertTrue(t.submit_excel(q["id"],hints)["passed"])
                self.assertEqual(t.learning_report()["theory_practice_review"]["ready"],int(hints>0))

    def test_theory_only_and_unanswered_do_not_trigger(self):
        for phase in ("theory","both"):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(2,phase,"2027-12-31")
                q=t.mock_start("coverage-detail")
                t.mock_finish(q["id"])
                self.assertEqual(t.learning_report()["theory_practice_review"]["total"],0)
                q=t.quiz("excel.theory","excel.lookup")
                t.submit_quiz(q["id"],t.read()["pending"]["answer"]%4+1,0)
                q=t.quiz("excel.theory","excel.lookup")
                t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
                self.assertEqual(t.learning_report()["theory_practice_review"]["ready"],int(phase=="both"))

    def test_access_link_and_exact_practical_priority(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-12-31")
            concept="access.join-types"
            q=t.quiz("access.theory",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"]%4+1,0)
            q=t.quiz("access.theory",concept)
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertEqual(t.next_activity()["reason"],"theory-to-practice-transfer")
            q=t.practical_start("full-access")
            t.practical_submit(q["id"],2,sql="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=100 ORDER BY Students.StudentID")
            t.practical_finish(q["id"])
            r=t.next_activity()
            self.assertEqual((r["reason"],r["suggested_variant"]),("practical-diagnostic-review",1))
            q=t.access_practice("access.query")
            self.assertEqual(t.read()["pending"]["variant"],1)
            t.submit_access_sql(q["id"],"SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70 ORDER BY Students.StudentID",0)
            r=t.next_activity()
            self.assertEqual((r["reason"],r["suggested_variant"]),("theory-to-practice-transfer",3))
            q=t.access_practice("access.query")
            self.assertEqual(t.read()["pending"]["variant"],3)
            self.assertTrue(t.submit_access_sql(q["id"],"SELECT Students.StudentID,StudentName,Score FROM Students LEFT JOIN Scores ON Students.StudentID=Scores.StudentID ORDER BY Students.StudentID",0)["passed"])
            self.assertEqual(t.learning_report()["theory_practice_review"]["ready"],0)

if __name__=="__main__":
    unittest.main()
