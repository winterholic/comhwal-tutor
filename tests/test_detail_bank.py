import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,study_questions

class DetailBankTests(unittest.TestCase):
    def test_detail_tiers_and_grade(self):
        questions=[q for q in study_questions() if q["id"].startswith("detail-")]
        self.assertEqual(len(questions),54)
        self.assertEqual(len({q["concept"] for q in questions}),18)
        for grade,total in ((1,18),(2,12)):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"theory","2027-12-31")
                q=t.mock_start("coverage-detail")
                self.assertEqual(q["total"],total)
                items=t.read()["pending"]["items"]
                self.assertTrue(all(i["item"].startswith("detail-") and i["item"].endswith("-4") for i in items))
                self.assertFalse({i["item"] for i in items}&{i["id"] for i in study_questions()})
                concept=items[0]["concept"]
                for i,item in enumerate(items,1):
                    t.mock_answer(q["id"],i,item["answer"]%4+1 if i==1 else item["answer"])
                result=t.mock_finish(q["id"])
                self.assertEqual(result["assessment_bank"],"detail-v1")
                self.assertEqual(result["correct"],total-1)
                self.assertTrue(next(r for r in t.concept_status() if r["id"]==concept)["coverage_review_needed"])
                self.assertEqual(t.learning_report()["latest_detail_coverage"]["total"],total)
                self.assertIsNone(t.learning_report()["latest_coverage"])
                c=t.lesson(concept)
                for difficulty in ("basic","applied","reasoning"):
                    q=t.quiz(c["topic"],concept,"auto")
                    self.assertEqual(q["difficulty"],difficulty)
                    self.assertTrue(t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)["passed"])
                self.assertFalse(next(r for r in t.concept_status() if r["id"]==concept)["coverage_review_needed"])

if __name__=="__main__":
    unittest.main()
