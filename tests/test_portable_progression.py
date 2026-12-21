import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor
from access_lab import variant_evidence,select_variant
from study_budget import remaining_minutes,priorities,policy
from practical_flow import SQL
from learning_plan import recommend

class PortableProgressionTests(unittest.TestCase):
    def test_latest_variant_evidence_and_focused_selection(self):
        s=dict(attempts=[])
        def add(n,passed=True,hints=0):
            s["attempts"].append(dict(topic="access.query",item=f"access-sql-{n}",evidence="portable-common-sql",passed=passed,hints=hints))
        for n in (1,3,4):
            self.assertEqual(select_variant(s,"access.query",True),n)
            add(n)
        self.assertEqual(select_variant(s,"access.query",False),2)
        add(6,False)
        self.assertEqual(select_variant(s,"access.query",True),6)
        add(6,True,1)
        self.assertEqual(select_variant(s,"access.query",True),6)
        add(6)
        self.assertEqual(sum(r["independent_pass"] for r in variant_evidence(s,{"access.query"})),4)

    def test_portable_remaining_budget_and_no_native_mastery(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)):
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-02")
            t.configure_study(10,list(range(1,8)))
            for n in (1,3,4):
                q=t.access_practice("access.query")
                self.assertEqual(t.read()["pending"]["variant"],n)
                result=t.submit_access_sql(q["id"],SQL[n],0)
                self.assertTrue(result["passed"])
                self.assertFalse(result["mastery_updated"])
            status=t.status(compact=True)
            self.assertEqual(status["portable_work"]["access.query"],{"total":6,"remaining":3})
            self.assertGreater(remaining_minutes(status,"access.query",priorities()),0)
            row=next(r for r in t.learning_report()["topics"] if r["topic"]=="access.query")
            self.assertFalse(row["sample_mastered"])
            self.assertEqual(row["portable_variant_evidence"]["remaining_variants"],[2,5,6])
            self.assertFalse(row["portable_variant_evidence"]["native_verified"])

    def test_subskills_before_rest_and_blocked_structural_visible(self):
        status=dict(topics=[dict(id="access.query",progress={}),dict(id="excel.references",progress={}),dict(id="excel.functions",progress={})],
            available_practice=["excel.references","excel.functions"],available_quiz=[],available_access_sql=["access.query"],
            portable_independent_topics=["access.query"],paused_practical_topics=["excel.references"],pending=None,due=[])
        rows=[dict(topic="access.query",variant=3,observed=False,independent_pass=False,last_index=-1)]
        r=recommend(status,"2027-01-01",portable_rows=rows)
        self.assertEqual((r["action"],r["suggested_variant"]),("access-practice",3))
        r=recommend(status,"2027-01-01",portable_rows=[])
        self.assertEqual(r["reason"],"practical-retry-paused")
        self.assertIn("excel.functions",r["blocked_topics"])

if __name__=="__main__":
    unittest.main()
