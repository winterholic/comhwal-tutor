"""An independently asked arithmetic/SQL item must include its input data."""
from contextlib import closing
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor


class StandaloneAggregateQuestionTests(unittest.TestCase):
    def test_first_reasoning_question_has_all_data_and_correct_key(self):
        # No prior lesson or applied quiz: the learner sees only this stem.
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"theory","2027-12-31")
            q=t.quiz("access.theory","access.null","reasoning")
            self.assertEqual(t.read()["pending"]["item"],"expansion-25-4")
            self.assertEqual(t.read()["attempts"],[])
            self.assertIn("0, Null, 80",q["question"])
            self.assertNotIn("answer",q)
            # Independent portable SQL, not Access/Office verification.
            with closing(sqlite3.connect(":memory:")) as db:
                db.execute("CREATE TABLE scores(score INTEGER)")
                db.executemany("INSERT INTO scores VALUES (?)",[(0,),(None,),(80,)])
                avg,count=db.execute("SELECT AVG(score),COUNT(*) FROM scores").fetchone()
            expected=f"{avg:g}과 {count}"
            self.assertEqual(expected,"40과 3")
            result=t.submit_quiz(q["id"],q["choices"].index(expected)+1,0)
            self.assertTrue(result["passed"])
            self.assertTrue(result["independent"])
            self.assertFalse(result["official_score"])
