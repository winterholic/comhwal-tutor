import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,load_json,edition_items

class PilotTests(unittest.TestCase):
    def test_bank_pairing_and_disjoint(self):
        k=ROOT/"plugins/comhwal-tutor/knowledge"
        bank=load_json(k/"pilot-assessment.json")
        other=load_json(k/"quiz.json")+load_json(k/"assessment.json")
        self.assertEqual(len(bank),44)
        self.assertEqual(len({q["id"] for q in bank}),44)
        self.assertEqual(len({q["question"] for q in bank}),44)
        self.assertFalse({q["question"] for q in bank}&{q["question"] for q in other})
        for q in bank:
            self.assertEqual(len(set(q["choices"])),4)
            self.assertTrue(1<=q["answer"]<=4)
        for form in ("pilot-pre","pilot-post"):
            self.assertEqual({q["concept"] for q in bank if q["form"]==form},{c["id"] for c in load_json(k/"concepts.json")})

    def test_grade_edition_counts(self):
        for grade,year,n in ((1,2026,20),(1,2027,22),(2,2026,14),(2,2027,16)):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"theory",f"{year}-12-31")
                with self.assertRaises(ValueError):
                    t.mock_start("pilot-post")
                q=t.mock_start("pilot-pre")
                self.assertEqual(q["total"],n)
                self.assertNotIn("answer",q["current"])
                t.mock_finish(q["id"])
                with self.assertRaises(ValueError):
                    t.mock_start("pilot-pre")
                post=t.mock_start("pilot-post")
                self.assertEqual(post["total"],n)
                t.mock_finish(post["id"])
                self.assertEqual(t.learning_report()["pilot_comparison"]["reason"],"incomplete-form")

    def test_complete_pair_and_no_repeat_after_abandon(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            for mode in ("pilot-pre","pilot-post"):
                q=t.mock_start(mode)
                items=t.read()["pending"]["items"]
                for i,item in enumerate(items,1):
                    choice=item["answer"] if mode=="pilot-post" else item["answer"]%4+1
                    t.mock_answer(q["id"],i,choice)
                t.mock_finish(q["id"])
            result=t.learning_report()["pilot_comparison"]
            self.assertTrue(result["comparable"])
            self.assertEqual(result["delta_percentage_points"],100)
            self.assertEqual(result["concept_changes"]["improved"],16)
            self.assertFalse(result["official_readiness"])
            with self.assertRaises(ValueError):
                t.mock_start("pilot-post")
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            q=t.mock_start("pilot-pre")
            t.abandon(q["id"])
            for mode in ("pilot-pre","pilot-post"):
                with self.assertRaises(ValueError):
                    t.mock_start(mode)
