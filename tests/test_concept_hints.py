import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,theory_cards
from teaching_support import scaffold,concept_hints
from bank_audit import run

class ConceptHintTests(unittest.TestCase):
    def test_registry_coverage_and_key_independence(self):
        hints=concept_hints()
        self.assertEqual(set(hints),{c["id"] for c in theory_cards()})
        self.assertEqual(run()["concept_hint_count"],210)
        for cid,levels in hints.items():
            a=dict(id="x",kind="quiz",concept=cid,answer=1,choices=["private"],explanation="private",checks=["private"])
            b=dict(id="x",kind="quiz",concept=cid,answer=4,choices=["different"],explanation="different",checks=["different"])
            for level in (1,2,3):
                result=scaffold(a,level)
                self.assertEqual(result,scaffold(b,level))
                self.assertEqual(result["hint"],levels[level-1])
                self.assertEqual(result["hint_source"],"concept")
        for task in (dict(id="x",kind="quiz",concept="legacy-unknown"),dict(id="x",kind="excel"),dict(id="x",kind="access-sql")):
            self.assertEqual(scaffold(task,1)["hint_source"],"generic")

    def test_pending_uses_concept_specific_help(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-12-31")
            q=t.quiz("excel.theory","excel.mixed-reference")
            h=t.hint(q["id"],1)
            self.assertEqual(h["hint"],concept_hints()["excel.mixed-reference"][0])
            self.assertEqual(Tutor(tmp).hint(q["id"],1),h)
            result=t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertFalse(result["independent"])
            self.assertEqual(result["hints"],1)

if __name__=="__main__":
    unittest.main()
