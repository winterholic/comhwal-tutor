import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,load_json
from concept_progress import summarize

class ConceptTests(unittest.TestCase):
    def test_bank_integrity(self):
        bank=load_json(ROOT/"plugins/comhwal-tutor/knowledge/quiz.json")
        cs=load_json(ROOT/"plugins/comhwal-tutor/knowledge/concepts.json")
        by_id={c["id"]:c for c in cs}
        self.assertEqual(len(bank),84)
        self.assertEqual(len({q["id"] for q in bank}),84)
        self.assertEqual(len(by_id),22)
        for q in bank:
            self.assertEqual(by_id[q["concept"]]["topic"],q["topic"])
            self.assertEqual(len(set(q["choices"])),4)
            self.assertTrue(1<=q["answer"]<=4)
        for c in cs:
            self.assertGreaterEqual(sum(q["concept"]==c["id"] for q in bank),2)

    def test_targeted_quiz_and_lesson(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            self.assertFalse(any(r["id"].startswith("access.") for r in t.concept_status()))
            self.assertEqual(t.lesson("excel.reference")["topic"],"excel.theory")
            with self.assertRaises(ValueError):
                t.lesson("access.keys")
            q=t.quiz("excel.theory","excel.reference")
            self.assertNotIn("answer",q)
            t.submit_quiz(q["id"],q["choices"].index("A1")+1,0)
            row=next(r for r in t.concept_status() if r["id"]=="excel.reference")
            self.assertEqual(row["incorrect"],1)
            self.assertEqual(row["correct"],0)
            self.assertIsNone(row["independent_successes"])

    def test_extended_diagnostic(self):
        with tempfile.TemporaryDirectory() as tmp:
            for grade,n in ((1,60),(2,40)):
                t=Tutor(Path(tmp)/str(grade))
                t.init(grade,"both","2027-01-01")
                q=t.mock_start("extended")
                self.assertEqual(q["total"],n)
                self.assertEqual(q["mode"],"extended")
                self.assertLessEqual(q["remaining_seconds"],n*60)
                with self.assertRaises(ValueError):
                    t.lesson("computer.hardware")
                t.mock_answer(q["id"],1,1)
                report=t.mock_finish(q["id"])
                self.assertEqual(report["total"],n)
                self.assertFalse(report["official_score"])
                self.assertEqual(sum(r["unanswered"] for r in t.concept_status()),n-1)
                self.assertEqual(t.status()["attempts"],0)

    def test_old_state_without_concepts(self):
        bank=load_json(ROOT/"plugins/comhwal-tutor/knowledge/quiz.json")
        cs=load_json(ROOT/"plugins/comhwal-tutor/knowledge/concepts.json")
        s={"attempts":[{"item":"computer-01","evidence":"original-quiz-key","passed":False,"hints":0}],
           "mock_history":[{"missed":[]}]}
        r=summarize(s,bank,cs,{"computer.general"})
        self.assertEqual(next(x for x in r if x["id"]=="computer.hardware")["incorrect"],1)

if __name__=="__main__":
    unittest.main()
