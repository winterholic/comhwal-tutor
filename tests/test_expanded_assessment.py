import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor,load_json

class ExpandedAssessmentTests(unittest.TestCase):
    def test_all_formula_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            for topic in ("excel.functions","excel.advanced"):
                for n in xp.variants(topic):
                    with self.subTest(topic=topic,variant=n):
                        path=Path(tmp)/"test.xlsx"
                        rubric=xp.build(topic,n,42,path,solved=True)
                        self.assertTrue(all(r["status"]=="pass" for r in xp.inspect(path,rubric)))
                        blank=xp.build(topic,n,42,path)
                        self.assertEqual(rubric,blank)
                        self.assertTrue(any(r["status"]!="pass" for r in xp.inspect(path,blank)))

    def test_independent_bank(self):
        k=ROOT/"plugins/comhwal-tutor/knowledge"
        bank=load_json(k/"assessment.json")
        study=load_json(k/"quiz.json")
        self.assertEqual(len(bank),30)
        self.assertEqual(len({q["id"] for q in bank}),30)
        self.assertFalse({q["id"] for q in bank}&{q["id"] for q in study})
        self.assertFalse({q["question"] for q in bank}&{q["question"] for q in study})
        for q in bank:
            self.assertTrue(1<=q["answer"]<=len(q["choices"]))
            self.assertEqual(len(set(q["choices"])),4)
        with tempfile.TemporaryDirectory() as tmp:
            for grade,n in ((1,30),(2,20)):
                t=Tutor(Path(tmp)/str(grade))
                t.init(grade,"theory","2027-01-01")
                task=t.mock_start("independent")
                self.assertEqual(task["total"],n)
                self.assertEqual(task["mode"],"independent")
                self.assertTrue(all(q["item"].startswith("assessment-") for q in t.read()["pending"]["items"]))
                result=t.mock_finish(task["id"])
                self.assertFalse(result["official_score"])

if __name__=="__main__":
    unittest.main()
