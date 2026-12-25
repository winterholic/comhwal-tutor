"""Grade-1 integrated common-SQL acceptance, not native Access grading."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/comhwal-tutor/tools"))

import access_lab as al
from tutor import Tutor

JOIN = " FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID "
Q7 = ("SELECT ClassCode,COUNT(*),COUNT(Scores.Score) FROM Students LEFT JOIN Scores ON "
      "Students.StudentID=Scores.StudentID GROUP BY ClassCode ORDER BY ClassCode")
Q8 = ("SELECT ClassCode,COUNT(*),AVG(Score)" + JOIN +
      "WHERE Score>=60 GROUP BY ClassCode HAVING AVG(Score)>=75 ORDER BY AVG(Score) DESC,ClassCode")
Q9 = ("SELECT ClassCode,MIN(Score),MAX(Score),SUM(Score)" + JOIN +
      "GROUP BY ClassCode HAVING COUNT(Score)>=2 ORDER BY SUM(Score) DESC,ClassCode")
WRONG = Q9.replace("COUNT(Score)", "COUNT(*)")
WHERE_SQL = Q9.replace("GROUP BY ClassCode HAVING COUNT(Score)", 
                       "WHERE Score IS NOT NULL GROUP BY ClassCode HAVING COUNT(*)")


class NonNullAggregateTests(unittest.TestCase):
    def test_matching_rows_are_not_necessarily_students_with_scores(self):
        for seed in (42, 99):
            task = {"variant": 9, "seed": seed}
            self.assertTrue(al.grade(Q9, task)["passed"])
            self.assertTrue(al.grade(WHERE_SQL, task)["passed"])
            wrong = al.grade(WRONG, task)
            self.assertFalse(wrong["passed"])
            self.assertEqual((wrong["fixtures_passed"], wrong["fixtures_total"]), (7, 8))
            zero_wrong = WHERE_SQL.replace("Score IS NOT NULL", "Score>0")
            self.assertFalse(al.grade(zero_wrong, task)["passed"])

    def test_timed_form_uses_same_nonnull_acceptance(self):
        with tempfile.TemporaryDirectory() as tmp:
            tutor = Tutor(tmp)
            tutor.init(1, "practical", "2027-12-31")
            seen = set()
            for _ in range(3):
                form = tutor.practical_start("full-access")
                item = tutor.read()["pending"]["items"][2]
                variant = item["variant"]
                self.assertNotIn(variant, seen)
                seen.add(variant)
                tutor.practical_submit(form["id"], 3, sql={7: Q7, 8: Q8, 9: WRONG}[variant])
                result = tutor.practical_finish(form["id"])
                counts = result["portable_counts"]
                self.assertEqual(counts["pass"], int(variant != 9))
                self.assertEqual(counts["fail"], int(variant == 9))
                self.assertFalse(result["native_office_verified"])
                self.assertFalse(result["official_score"])
                self.assertFalse(result["mastery_updated"])
            self.assertEqual(seen, {7, 8, 9})

    def test_tutor_does_not_credit_wrong_count_then_retries(self):
        with tempfile.TemporaryDirectory() as tmp:
            tutor = Tutor(tmp)
            tutor.init(1, "practical", "2027-12-31")
            for variant, sql in ((7, Q7), (8, Q8)):
                pending = tutor.access_practice("access.integrated")
                self.assertEqual(tutor.read()["pending"]["variant"], variant)
                self.assertTrue(tutor.submit_access_sql(pending["id"], sql, 0)["passed"])
            pending = tutor.access_practice("access.integrated")
            self.assertEqual(tutor.read()["pending"]["variant"], 9)
            result = tutor.submit_access_sql(pending["id"], WRONG, 0)
            self.assertFalse(result["passed"])
            self.assertFalse(result["independent"])
            self.assertFalse(result["native_access_verified"])
            self.assertFalse(result["mastery_updated"])
            pending = tutor.access_practice("access.integrated")
            self.assertEqual(tutor.read()["pending"]["variant"], 9)
            corrected = tutor.submit_access_sql(pending["id"], Q9, 0)
            self.assertTrue(corrected["passed"])
            self.assertTrue(corrected["independent"])
            self.assertFalse(corrected["mastery_updated"])


if __name__ == "__main__":
    unittest.main()
