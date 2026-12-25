"""Verify linked practical remediation after an independent-full theory diagnostic."""
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/comhwal-tutor/tools"))

from tutor import Tutor
import excel_practice as xp

FIXED = SimpleNamespace(hex="1" * 32)
LEFT_JOIN = ("SELECT Students.StudentID, StudentName, Score FROM Students "
             "LEFT JOIN Scores ON Students.StudentID=Scores.StudentID "
             "ORDER BY Students.StudentID")


class IndependentFullTransferTests(unittest.TestCase):
    def wrong_in_full(self, tutor, concept):
        # Public full diagnostic, fixed seed only to make the target sample stable.
        with patch("tutor.uuid.uuid4", return_value=FIXED):
            exam = tutor.mock_start("independent-full")
        selected = tutor.read()["pending"]["items"]
        target = next(i for i, row in enumerate(selected) if row["concept"] == concept)
        for i, row in enumerate(selected[:target + 1]):
            answer = row["answer"] if i != target else row["answer"] % 4 + 1
            tutor.mock_answer(exam["id"], i + 1, answer)
        report = tutor.mock_finish(exam["id"])
        self.assertEqual(report["assessment_bank"], "independent-full-v1")
        self.assertEqual(report["attempts_at_start"], 0)
        self.assertFalse(report["official_score"])
        self.assertTrue(any(row["unanswered"] for row in report["concept_evidence"]))
        return selected[target]["topic"]

    def test_independent_full_errors_transfer_after_only_independent_correction(self):
        cases = (
            (2, "excel.counting", "excel.function-library", 1),
            (1, "access.join-types", "access.query", 3),
        )
        for grade, concept, practical_topic, variant in cases:
            with self.subTest(grade=grade), tempfile.TemporaryDirectory() as tmp, patch("tutor.today", return_value=date(2026,12,25)):
                tutor = Tutor(tmp)
                tutor.init(grade, "both", "2027-02-20")
                topic = self.wrong_in_full(tutor, concept)
                summary = tutor.learning_report()["theory_practice_review"]
                self.assertEqual((summary["total"], summary["ready"]), (1, 0))
                self.assertEqual(summary["items"][0]["concept"], concept)
                self.assertEqual(summary["items"][0]["source"], "independent-full-diagnostic")
                self.assertFalse(summary["items"][0]["native_verified"])
                for hints in (1, 0):
                    q = tutor.quiz(topic, concept)
                    tutor.submit_quiz(q["id"], tutor.read()["pending"]["answer"], hints)
                    self.assertEqual(tutor.learning_report()["theory_practice_review"]["ready"], int(hints == 0))
                next_step = tutor.next_activity()
                self.assertEqual((next_step["reason"], next_step["topic"], next_step["suggested_variant"]),
                                 ("theory-to-practice-transfer", practical_topic, variant))
                self.assertEqual(next_step["source_concept"], concept)
                # Verify a learner can actually perform the recommended linked sample.
                if grade == 2:
                    exercise = tutor.practice(practical_topic)
                    pending = tutor.read()["pending"]
                    self.assertEqual(pending["variant"], variant)
                    xp.build(practical_topic, variant, int(exercise["id"], 16), Path(exercise["path"]), solved=True)
                    self.assertTrue(tutor.submit_excel(exercise["id"], 0)["passed"])
                else:
                    exercise = tutor.access_practice(practical_topic)
                    self.assertEqual(tutor.read()["pending"]["variant"], variant)
                    self.assertTrue(tutor.submit_access_sql(exercise["id"], LEFT_JOIN, 0)["passed"])
                self.assertEqual(tutor.learning_report()["theory_practice_review"]["total"], 0)

    def test_theory_only_independent_full_error_and_unanswered_do_not_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            tutor = Tutor(tmp)
            tutor.init(2, "theory", "2027-02-20")
            self.wrong_in_full(tutor, "excel.counting")
            self.assertEqual(tutor.learning_report()["theory_practice_review"]["total"], 0)
        with tempfile.TemporaryDirectory() as tmp:
            tutor = Tutor(tmp)
            tutor.init(2, "both", "2027-02-20")
            exam = tutor.mock_start("independent-full")
            tutor.mock_finish(exam["id"])
            self.assertEqual(tutor.learning_report()["theory_practice_review"]["total"], 0)


if __name__ == "__main__":
    unittest.main()
