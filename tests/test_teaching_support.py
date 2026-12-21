import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor
from teaching_support import scaffold,effective_hints
from practical_flow import SQL
import excel_practice as xp

class TeachingSupportTests(unittest.TestCase):
    def test_hint_sequence_restart_and_no_independent_credit(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-12-31")
            q=t.quiz("computer.general","computer.binary")
            original=t.state_path.read_bytes()
            for ident,level in (("wrong",1),(q["id"],2),(q["id"],True),(q["id"],4)):
                with self.assertRaises(ValueError):
                    t.hint(ident,level)
            self.assertEqual(t.state_path.read_bytes(),original)
            h=t.hint(q["id"],1)
            self.assertEqual(h["next_level"],2)
            before=t.state_path.read_bytes()
            self.assertEqual(Tutor(tmp).hint(q["id"],1),h)
            self.assertEqual(t.state_path.read_bytes(),before)
            self.assertEqual(Tutor(tmp).status()["pending"]["hint_level"],1)
            self.assertEqual(Tutor(tmp).hint(q["id"],2)["hint_level"],2)
            self.assertIsNone(t.hint(q["id"],3)["next_level"])
            self.assertEqual(t.read()["attempts"],[])
            result=t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertTrue(result["passed"])
            self.assertEqual(result["hints"],3)
            self.assertFalse(result["independent"])
            self.assertEqual(t.read()["attempts"][-1]["hints"],3)
            q=t.quiz("computer.general","computer.binary")
            result=t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertTrue(result["independent"])

    def test_practical_assistance_and_assessment_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-12-31")
            q=t.practice("excel.references")
            t.hint(q["id"],1)
            task=t.read()["pending"]
            xp.build(q["topic"],task["variant"],int(q["id"],16),Path(q["path"]),solved=True)
            r=t.submit_excel(q["id"],0)
            self.assertTrue(r["passed"])
            self.assertEqual(r["hints"],1)
            self.assertFalse(r["independent"])
            q=t.access_practice("access.query")
            t.hint(q["id"],1)
            r=t.submit_access_sql(q["id"],SQL[t.read()["pending"]["variant"]],0)
            self.assertTrue(r["passed"])
            self.assertFalse(r["independent"])
            self.assertEqual(t.read()["attempts"][-1]["hints"],1)
            for start in (lambda:t.mock_start("mini"),lambda:t.practical_start("full-excel")):
                q=start()
                before=t.state_path.read_bytes()
                with self.assertRaises(ValueError):
                    t.hint(q["id"],1)
                self.assertEqual(t.state_path.read_bytes(),before)
                t.abandon(q["id"])

    def test_scaffold_does_not_read_private_answer(self):
        for kind in ("quiz","excel","access-sql"):
            task=dict(id="x",kind=kind,answer="secret-sentinel",checks=["secret-sentinel"])
            for level in (1,2,3):
                h=scaffold(task,level)
                self.assertNotIn("secret-sentinel",str(h))
                self.assertFalse(h["independent"])
            self.assertEqual(effective_hints(task,0),3)
            self.assertEqual(effective_hints(task,5),5)

if __name__=="__main__":
    unittest.main()
