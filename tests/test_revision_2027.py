import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,study_questions,edition_items
from bank_audit import run

class Revision2027Tests(unittest.TestCase):
    def test_supplement_mapping_and_edition_boundary(self):
        self.assertEqual(run()["revision_2027_skills"],12)
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                old=Tutor(Path(tmp)/"old")
                new=Tutor(Path(tmp)/"new")
                old.init(grade,"theory","2026-12-31")
                new.init(grade,"theory","2027-01-01")
                for cid,n in (("computer.windows",3),("computer.network",3),("computer.ai",6)):
                    if cid!="computer.ai":
                        self.assertNotIn("edition_supplement",old.lesson(cid))
                    self.assertEqual(len(new.lesson(cid)["edition_supplement"]),n)
                self.assertFalse(any(q["id"].startswith("revision27-") for q in edition_items(study_questions(),old.read())))
                self.assertEqual(sum(q["id"].startswith("revision27-") for q in edition_items(study_questions(),new.read())),12)
                # All supplemental items are reachable through ordinary least-recent selection.
                seen=set()
                for cid in ("computer.windows","computer.network","computer.ai"):
                    for tier in ("basic","applied","reasoning"):
                        eligible=[q for q in edition_items(study_questions(),new.read()) if q["concept"]==cid and q.get("difficulty","basic")==tier]
                        for _ in eligible:
                            q=new.quiz("computer.general",cid,tier)
                            task=new.read()["pending"]
                            if task["item"].startswith("revision27-"):
                                seen.add(task["item"])
                            self.assertTrue(new.submit_quiz(q["id"],task["answer"],0)["passed"])
                self.assertEqual(len(seen),12)

if __name__=="__main__":
    unittest.main()
