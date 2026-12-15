import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,study_questions,save_json
from concept_progress import focus


class ContrastFeedbackTests(unittest.TestCase):
    def test_shuffled_feedback_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            concept="excel.mixed-reference"
            # First applied item is the baseline expansion; second is contrast.
            q=t.quiz("excel.theory",concept,"applied")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            q=t.quiz("excel.theory",concept,"applied")
            self.assertNotIn("choice_feedback",q)
            self.assertNotIn("answer",q)
            pending=t.read()["pending"]
            original=next(x for x in study_questions() if x["id"]==pending["item"])
            self.assertTrue(original["id"].startswith("contrast-"))
            fresh=Tutor(tmp)
            self.assertEqual(fresh.status()["pending"],q)
            chosen=next(i for i,v in enumerate(pending["choice_feedback"],1) if v is not None)
            expected=original["choice_feedback"][original["choices"].index(q["choices"][chosen-1])]
            result=fresh.submit_quiz(q["id"],chosen,0)
            self.assertFalse(result["passed"])
            self.assertEqual(result["choice_feedback"],expected)
            self.assertEqual(result["feedback"],original["explanation"])
            row=next(r for r in fresh.concept_status() if r["id"]==concept)
            self.assertEqual(row["recent_choice_feedback"],expected)
            self.assertEqual(focus(fresh.concept_status(),"excel.theory"),concept)
            report=next(r for r in fresh.learning_report()["topics"] if r["topic"]=="excel.theory")
            self.assertIn(expected,report["recent_wrong_choice_samples"])
            q=fresh.quiz("excel.theory",concept,"applied")
            fresh.submit_quiz(q["id"],fresh.read()["pending"]["answer"],0)
            self.assertIsNone(next(r for r in fresh.concept_status() if r["id"]==concept)["recent_choice_feedback"])

    def test_old_pending_and_correct_feedback(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"theory","2027-01-01")
            q=t.quiz("computer.general","computer.hardware")
            r=t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertNotIn("choice_feedback",r)
            q=t.quiz("access.theory","access.null","applied")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            q=t.quiz("access.theory","access.null","applied")
            r=t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertTrue(r["passed"])
            self.assertNotIn("choice_feedback",r)
            self.assertNotIn("choice_feedback",t.read()["attempts"][-1])


if __name__=="__main__":
    unittest.main()
