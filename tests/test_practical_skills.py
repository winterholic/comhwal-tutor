import sys
import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,save_json
from practical_skills import cards,evidence,choose
from learning_plan import recommend
import excel_practice as xp


class PracticalSkillTests(unittest.TestCase):
    def test_registry_and_all_new_templates(self):
        registry=cards()
        self.assertEqual(len(registry),57)
        self.assertEqual(len({(c["topic"],c["variant"]) for c in registry}),len(registry))
        for topic in ("excel.calculation-toolbox","excel.function-library","excel.advanced"):
            self.assertEqual({c["variant"] for c in registry if c["topic"]==topic},set(xp.variants(topic)))
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"sample.xlsx"
            for v in xp.variants("excel.function-library"):
                with self.subTest(variant=v):
                    task=xp.build("excel.function-library",v,42,path,solved=True)
                    self.assertTrue(all(r["status"]=="pass" for r in xp.inspect(path,task)))
                    self.assertEqual(task,xp.build("excel.function-library",v,42,path))
                    self.assertTrue(any(r["status"]!="pass" for r in xp.inspect(path,task)))

    def test_demo_and_practice_share_family_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            demo=t.demo("excel.function-library")
            q=t.practice("excel.function-library")
            self.assertEqual(demo["teaching"]["id"],q["skill_id"])
            self.assertNotIn("teaching",q)
            self.assertNotIn("checks",q)
            self.assertEqual(Tutor(tmp).status()["pending"],q)
            state=t.read()
            wb=load_workbook(q["path"])
            for check in state["pending"]["checks"]:
                wb.active[check["cell"]]=check["accepted"][0]
            wb.save(q["path"])
            wb.close()
            self.assertTrue(t.submit_excel(q["id"],0)["passed"])
            self.assertNotEqual(t.demo("excel.function-library")["teaching"]["id"],q["skill_id"])

    def test_distinct_family_and_hint_guard(self):
        registry=[dict(topic="t",variant=1,id="x",title="X"),dict(topic="t",variant=2,id="x",title="X"),dict(topic="t",variant=3,id="y",title="Y")]
        def a(v,passed=True,hints=0):
            return dict(item=f"t-{v}",topic="t",evidence="limited-workbook-structure",passed=passed,hints=hints)
        s={"attempts":[a(1)]}
        self.assertEqual(choose(s,"t",(1,2,3),registry),3)
        s["attempts"].append(a(3,True,1))
        self.assertEqual(choose(s,"t",(1,2,3),registry),3)
        s["attempts"].append(a(3))
        self.assertIsNone(choose(s,"t",(1,2,3),registry))
        s["attempts"].append(a(2,False))
        self.assertFalse(evidence(s,{"t"},registry)[0]["independent_pass"])

    def test_review_demo_matches_and_report_separates_family_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            state=t.read()
            topic="excel.function-library"
            registry=[c for c in cards() if c["topic"]==topic]
            # Reverse completion order so the oldest review is not variant 1.
            state["attempts"].extend(dict(item=f'{topic}-{c["variant"]}',topic=topic,passed=True,hints=0,
                                           evidence="limited-workbook-structure",day="2026-12-13")
                                     for c in reversed(registry))
            save_json(t.state_path,state)
            summary=next(r for r in t.learning_report()["topics"] if r["topic"]==topic)
            self.assertEqual(summary["practical_family_evidence"]["independent_pass"],22)
            self.assertFalse(summary["practical_family_evidence"]["native_verified"])
            demo=t.demo(topic)
            q=t.practice(topic)
            self.assertEqual(demo["teaching"]["id"],q["skill_id"])
            self.assertEqual(q["skill_id"],"reference-dimensions")

    def test_seeded_data_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"sample.xlsx"
            for v in xp.variants("excel.function-library"):
                a=xp.build("excel.function-library",v,42,p)
                b=xp.build("excel.function-library",v,123,p)
                self.assertNotEqual(a["inputs"],b["inputs"],v)
                self.assertEqual(a["checks"],b["checks"],v)

    def test_topic_mastery_cannot_skip_family(self):
        status=dict(topics=[dict(id="excel.function-library",progress=dict(mastered=True,due="2029-01-01"))],
                    available_practice=["excel.function-library"],available_quiz=[],pending=None,due=[])
        rows=evidence({"attempts":[]},{"excel.function-library"})
        result=recommend(status,"2026-12-15",practical_rows=rows)
        self.assertEqual(result["reason"],"practical-subskill-practice")
        self.assertEqual(result["suggested_practical_skill"],"count")


if __name__=="__main__":
    unittest.main()
