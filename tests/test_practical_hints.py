"""Registry integrity and runtime boundaries; synthetic files only."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor
from teaching_support import practical_hints,scaffold
import excel_practice as xp
import access_lab as al
from practical_flow import SQL

class PracticalHintTests(unittest.TestCase):
    def test_all_variants_have_three_distinct_stages(self):
        registry=practical_hints()
        expected={t:set(map(str,xp.variants(t))) for t in xp.TOPICS}
        expected.update({t:set(map(str,v)) for t,v in al.TOPIC_VARIANTS.items()})
        self.assertEqual({t:set(v) for t,v in registry.items()},expected)
        self.assertEqual(sum(len(v) for v in registry.values()),107)
        for topic,variants in registry.items():
            kind="excel" if topic.startswith("excel.") else "access-sql"
            for variant,levels in variants.items():
                self.assertEqual(len(levels),3)
                self.assertEqual(len(set(levels)),3)
                self.assertTrue(all(isinstance(h,str) and h.strip() and len(h)<=240 for h in levels))
                a=dict(id="synthetic",kind=kind,topic=topic,variant=int(variant),
                       checks=[{"accepted":["private-a"]}],seed=1,question="private-a",answer="private-a")
                b=dict(a,checks=[{"accepted":["private-b"]}],seed=2,question="private-b",answer="private-b")
                for level,hint in enumerate(levels,1):
                    result=scaffold(a,level)
                    self.assertEqual(result,scaffold(b,level))
                    self.assertEqual(result["hint"],hint)
                    self.assertEqual(result["hint_source"],"practical-variant")
                    self.assertNotIn("private-",str(result))
                    self.assertFalse(result["independent"])
        for task in (dict(id="x",kind="excel",topic="access.query",variant=1),
                     dict(id="x",kind="excel",topic="excel.references",variant=99),
                     dict(id="x",kind="access-sql",topic="access.query",variant=True)):
            self.assertEqual(scaffold(task,1)["hint_source"],"generic")

    def test_actual_workbook_and_sql_hint_restore(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-12-31")
            q=t.practice("excel.references")
            path=Path(q["path"])
            original=path.read_bytes()
            variant=t.read()["pending"]["variant"]
            h=t.hint(q["id"],1)
            self.assertEqual(h["hint"],practical_hints()[q["topic"]][str(variant)][0])
            self.assertEqual(path.read_bytes(),original)
            self.assertEqual(Tutor(tmp).hint(q["id"],1),h)
            xp.build(q["topic"],variant,int(q["id"],16),path,solved=True)
            r=t.submit_excel(q["id"],0)
            self.assertTrue(r["passed"])
            self.assertFalse(r["independent"])
            q=t.access_practice("access.query")
            variant=t.read()["pending"]["variant"]
            path=Path(q["path"])
            original={p.name:p.read_bytes() for p in path.iterdir()}
            t.hint(q["id"],1)
            h=t.hint(q["id"],2)
            self.assertEqual(h["hint"],practical_hints()[q["topic"]][str(variant)][1])
            self.assertEqual({p.name:p.read_bytes() for p in path.iterdir()},original)
            self.assertEqual(Tutor(tmp).hint(q["id"],2),h)
            r=t.submit_access_sql(q["id"],SQL[variant],0)
            self.assertTrue(r["passed"])
            self.assertFalse(r["independent"])
            self.assertEqual(r["hints"],2)

if __name__=="__main__":
    unittest.main()
