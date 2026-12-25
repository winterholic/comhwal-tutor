import sys, tempfile, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor, study_questions, edition_items

class RevisionSemanticsTests(unittest.TestCase):
    def test_bluetooth_connection_premise_and_feedback_in_both_grades(self):
        for grade in (1,2):
            for correct in (False,True):
                with self.subTest(grade=grade,correct=correct), tempfile.TemporaryDirectory() as tmp:
                    tutor=Tutor(Path(tmp))
                    tutor.init(grade,"theory","2027-01-01")
                    bank=[q for q in edition_items(study_questions(),tutor.read())
                          if q["concept"]=="computer.windows" and q.get("difficulty","basic")=="basic"]
                    for _ in bank:
                        public=tutor.quiz("computer.general","computer.windows","basic")
                        state=tutor.read()["pending"]
                        if state["item"]!="revision27-07":
                            tutor.submit_quiz(public["id"],state["answer"],0)
                            continue
                        self.assertIn("Bluetooth로 페어링한 마우스",public["question"])
                        self.assertNotIn("answer",public)
                        self.assertNotIn("explanation",public)
                        choice="Bluetooth 및 장치" if correct else "시간 및 언어"
                        result=tutor.submit_quiz(public["id"],public["choices"].index(choice)+1,0)
                        self.assertEqual(result["passed"],correct)
                        self.assertFalse(result["official_score"])
                        self.assertIn("USB 수신기",result["feedback"])
                        self.assertIn("Bluetooth",result["feedback"])
                        break
                    else:
                        self.fail("revision27-07 not encountered within eligible bank")
if __name__=="__main__":
    unittest.main()
