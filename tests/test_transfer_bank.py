import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,study_questions,theory_cards,edition_items

class TransferBankTests(unittest.TestCase):
    def test_all_concepts_and_edition(self):
        rows=[q for q in study_questions() if q["id"].startswith("transfer-")]
        self.assertEqual(len(rows),52)
        self.assertEqual({q["concept"] for q in rows},{c["id"] for c in theory_cards()}-{q["concept"] for q in study_questions() if q["id"].startswith("detail-")})
        self.assertEqual(sum(sum(v is not None for v in q["choice_feedback"]) for q in rows),156)
        for year,count in ((2026,50),(2027,52)):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(1,"theory",f"{year}-12-31")
                self.assertEqual(len(edition_items(rows,t.read())),count)

    def test_reasoning_rotation_and_private_feedback(self):
        for topic,concept in (("computer.general","computer.binary"),("excel.theory","excel.reference"),("access.theory","access.keys")):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(1,"theory","2027-12-31")
                q=t.quiz(topic,concept,"reasoning")
                t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
                q=t.quiz(topic,concept,"reasoning")
                p=t.read()["pending"]
                self.assertTrue(p["item"].startswith("transfer-"))
                self.assertNotIn("choice_feedback",q)
                choice=next(i for i,x in enumerate(p["choice_feedback"],1) if x is not None)
                expected=p["choice_feedback"][choice-1]
                fresh=Tutor(tmp)
                self.assertEqual(fresh.status()["pending"],q)
                r=fresh.submit_quiz(q["id"],choice,0)
                self.assertFalse(r["passed"])
                self.assertEqual(r["choice_feedback"],expected)

if __name__=="__main__":
    unittest.main()
