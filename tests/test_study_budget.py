import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
PLUGIN=ROOT/"plugins/comhwal-tutor"
sys.path.insert(0,str(PLUGIN/"tools"))
from tutor import Tutor,save_json
from study_budget import policy,restrict,focus_rows
from learning_plan import PREREQUISITES
import excel_practice as xp


class StudyBudgetTests(unittest.TestCase):
    def test_coverage_registry(self):
        def data(name):
            return json.loads((PLUGIN/"knowledge"/name).read_text(encoding="utf-8"))
        topics={t["id"] for t in data("curriculum.json")["topics"]}
        priorities=data("study-priorities.json")["topics"]
        self.assertEqual(set(priorities),topics)
        self.assertTrue(all(type(v["estimated_minutes"]) is int and v["estimated_minutes"]>0 for v in priorities.values()))
        matrix=data("coverage-matrix.json")
        self.assertFalse(matrix["official_mapping_complete"])
        self.assertFalse(matrix["frequency_verified"])
        self.assertEqual(len({r["id"] for r in matrix["rows"]}),len(matrix["rows"]))
        self.assertEqual({r["topic"] for r in matrix["rows"] if r["topic"]},topics)
        self.assertTrue(all(r["topic"] is None for r in matrix["rows"] if r["status"]=="missing"))

    def test_focused_policy_calendar_and_pending(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,15)):
            t=Tutor(tmp)
            t.init(2,"practical","2026-12-17")
            plan=t.configure_study(20,[1,2,3,4,5,6,7])
            budget=plan["study_budget"]
            self.assertEqual(budget["mode"],"focused")
            self.assertEqual(budget["available_minutes"],40)
            self.assertIn("excel.scenario",budget["deferred_topics"])
            self.assertNotIn("excel.references",budget["deferred_topics"])
            self.assertFalse(budget["official_readiness"])
            before=t.state_path.read_bytes()
            next_result=t.next_activity()
            self.assertEqual(next_result["study_budget"],budget)
            self.assertEqual(t.state_path.read_bytes(),before)
            self.assertFalse(set(budget["deferred_topics"])&{b["topic"] for d in plan["days"] for b in d["blocks"]})
            # Deferral does not prohibit explicit requests, and pending wins.
            q=t.practice("excel.print-layout")
            self.assertEqual(t.next_activity()["pending"],q)
            t.abandon(q["id"])
            s=t.read()
            s["progress"]["excel.print-layout"]={"mastered":True,"due":"2026-12-15"}
            save_json(t.state_path,s)
            self.assertNotIn("excel.print-layout",t.next_activity()["study_budget"]["deferred_topics"])

    def test_abundant_time_and_weakness(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2026,12,15)):
            t=Tutor(tmp)
            t.init(1,"both","2027-06-01")
            self.assertEqual(policy(t.status(),"2026-12-15",PREREQUISITES)["mode"],"unconfigured")
            self.assertEqual(t.configure_study(120,[1,2,3,4,5,6,7])["study_budget"]["mode"],"standard")
        rows=[{"suggested_difficulty":"reasoning","difficulty_evidence":{"applied":"independent-pass"},"needs_review":False},
              {"suggested_difficulty":"reasoning","difficulty_evidence":{"applied":"independent-pass"},"needs_review":True}]
        self.assertEqual([r["suggested_difficulty"] for r in focus_rows(rows,{"mode":"focused"})],["applied","reasoning"])
        self.assertEqual(rows[0]["suggested_difficulty"],"reasoning")

    def test_calculation_toolbox_samples(self):
        for variant in xp.variants("excel.calculation-toolbox"):
            with self.subTest(variant=variant),tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"task.xlsx"
                rubric=xp.build("excel.calculation-toolbox",variant,42,path,solved=True)
                self.assertTrue(all(r["status"]=="pass" for r in xp.inspect(path,rubric)))
                first=next(c for c in rubric["checks"] if c["kind"]=="formula")
                wb=load_workbook(path)
                wb.active[first["cell"]]=1
                wb.save(path)
                wb.close()
                self.assertEqual(xp.inspect(path,rubric)[0]["status"],"fail")
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"practical","2027-01-01")
                q=t.practice("excel.calculation-toolbox")
                self.assertNotIn("checks",q)


if __name__=="__main__":
    unittest.main()
