"""Documented Access semantics in actual learner cards and shuffled quiz feedback."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "plugins/comhwal-tutor/tools"), str(ROOT / "benchmarks")]
from tutor import Tutor, study_questions
from bank_audit import run

# Independent expected answer text, not stored numeric answer keys.
EXPECTED = {
    "detail-17-1": "IIf",
    "detail-17-2": "Nz",
    "detail-17-3": "7",
    "expansion-28-1": "Row Source",
    "expansion-28-2": "Bound Column",
    "expansion-28-3": "A",
    "expansion-28-4": "첫 열 너비 0, Limit To List=Yes",
    "contrast-28": "B",
    "transfer-50": "코드를 바운드 열로 두고 코드 열 너비를 0으로 설정",
}

class AccessConceptPrecisionTests(unittest.TestCase):
    def test_learner_cards_do_not_conflate_return_evaluation_or_column_index(self):
        with tempfile.TemporaryDirectory() as path:
            t = Tutor(path)
            t.init(1, "theory", "2027-01-01")
            expressions = t.lesson("access.expressions")
            text = " ".join(expressions[k] for k in ("principle", "check", "misconception"))
            for term in ("참과 거짓 쪽 식을 모두 평가", "0으로 나누는", "길이가 0인 문자열"):
                self.assertIn(term, text)
            combo = t.lesson("access.combo-source")
            text = " ".join(combo[k] for k in ("principle", "check", "misconception"))
            for term in ("Bound Column=0", "ListIndex", "Column(0)", "연결된"):
                self.assertIn(term, text)
            self.assertEqual(combo["scope_status"], "supplementary-unverified")
            self.assertEqual(expressions["scope_status"], "supplementary-unverified")

    def test_shuffled_learner_quizzes_and_feedback(self):
        with tempfile.TemporaryDirectory() as path:
            t = Tutor(path)
            t.init(1, "theory", "2027-01-01")
            found = set()
            for concept in ("access.expressions", "access.combo-source"):
                for difficulty in ("basic", "applied", "reasoning"):
                    n = sum(q.get("concept") == concept and q.get("difficulty") == difficulty
                            and q["id"] in EXPECTED for q in study_questions())
                    for _ in range(n):
                        public = t.quiz("access.theory", concept, difficulty)
                        self.assertNotIn("answer", public)
                        self.assertNotIn("explanation", public)
                        task = t.read()["pending"]
                        item = task["item"]
                        self.assertNotIn(item, found)
                        found.add(item)
                        # Deliberately choose incorrect answers for the two semantic traps.
                        key = public["choices"].index(EXPECTED[item]) + 1
                        incorrect = item in {"detail-17-1", "expansion-28-2"}
                        result = t.submit_quiz(public["id"], key % 4 + 1 if incorrect else key, 0)
                        self.assertEqual(result["passed"], not incorrect)
                        self.assertFalse(result["official_score"])
                        if item == "detail-17-1":
                            self.assertIn("참과 거짓 쪽 식을 모두 평가", result["feedback"])
                        if item == "detail-17-2":
                            self.assertIn("길이가 0인 문자열", result["feedback"])
                        if item == "expansion-28-2":
                            self.assertIn("Bound Column=0", result["feedback"])
                            self.assertIn("ListIndex", result["feedback"])
            self.assertEqual(found, set(EXPECTED))
            self.assertEqual(run()["total"], 552)

    def test_grade_two_rejects_access_concepts(self):
        with tempfile.TemporaryDirectory() as path:
            t = Tutor(path)
            t.init(2, "theory", "2027-01-01")
            for concept in ("access.expressions", "access.combo-source"):
                with self.assertRaises(ValueError):
                    t.lesson(concept)
                with self.assertRaises(ValueError):
                    t.quiz("access.theory", concept)

if __name__ == "__main__":
    unittest.main()
