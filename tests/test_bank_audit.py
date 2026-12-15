import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,load_json,save_json
from bank_audit import run

class BankAuditTests(unittest.TestCase):
    def test_all_banks(self):
        result=run()
        self.assertEqual(result["total"],404)
        self.assertEqual(result["concepts"],52)
        self.assertEqual(result["pilot_pairs"],22)
        self.assertFalse(result["semantic_certification"])
        self.assertFalse(result["difficulty_calibrated"])

    def test_shuffled_answer_and_resume(self):
        bank=load_json(ROOT/"plugins/comhwal-tutor/knowledge/quiz.json")
        by_question={q["question"]:q for q in bank}
        orders=set()
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            for _ in range(12):
                q=t.quiz("computer.general","computer.hardware")
                original=by_question[q["question"]]
                self.assertEqual(set(q["choices"]),set(original["choices"]))
                self.assertNotIn("answer",q)
                expected=q["choices"].index(original["choices"][original["answer"]-1])+1
                self.assertEqual(Tutor(tmp).status()["pending"],q)
                self.assertTrue(Tutor(tmp).submit_quiz(q["id"],expected,0)["passed"])
                orders.add(tuple(original["choices"].index(x) for x in q["choices"]))
            self.assertGreater(len(orders),1)

    def test_legacy_pilot_pending_version_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            q=t.mock_start("pilot-pre")
            s=t.read()
            s["pending"].pop("form_version")
            save_json(t.state_path,s)
            self.assertEqual(t.mock_finish(q["id"])["form_version"],1)
            before=t.state_path.read_bytes()
            with self.assertRaises(ValueError):
                t.mock_start("pilot-post")
            self.assertEqual(t.state_path.read_bytes(),before)
