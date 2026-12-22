import sys,tempfile,unittest
from pathlib import Path
from datetime import datetime,timezone
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor
import practical_exam as pe
import access_lab as al
import excel_practice as xp
from practical_flow import SQL
import random

class PracticalDiversityTests(unittest.TestCase):
    def test_least_exposed_selection_and_full_pool(self):
        history=[]
        rng=random.Random(42)
        for _ in range(26):
            counts=pe.exposures(history,1)
            variant=pe.choose_variant("excel.function-library",xp.variants("excel.function-library"),counts,rng)
            history.append(dict(grade=1,items=[dict(topic="excel.function-library",variant=variant,verdict="unsubmitted")]))
        self.assertEqual({r["items"][0]["variant"] for r in history},set(range(1,27)))
        self.assertEqual(pe.exposures(history,2),{})
        pools={topic:set(variants) for _,topic,variants in pe.FULL_BLUEPRINT[1]}
        self.assertEqual(pools["excel.advanced"],set(range(1,23)))
        self.assertEqual(pools["excel.function-library"],set(range(1,27)))

    def test_access_rotation_and_new_seed_sql_grading(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-12-31")
            firsts=[]; seconds=[]
            for _ in range(6):
                q=t.practical_start("full-access")
                items=t.read()["pending"]["items"]
                a,b=items[1],items[2]
                firsts.append(a["variant"])
                seconds.append(b["variant"])
                self.assertEqual(q["items"][1]["question"],al.question_for(a["variant"]))
                self.assertEqual(q["items"][2]["question"],al.question_for(b["variant"]))
                self.assertEqual(Tutor(tmp).status()["pending"],q)
                t.practical_submit(q["id"],2,sql=SQL[a["variant"]])
                t.practical_submit(q["id"],3,sql=SQL[b["variant"]])
                r=t.practical_finish(q["id"])
                self.assertEqual(r["portable_counts"]["pass"],2)
            self.assertEqual(firsts[0],1)
            self.assertEqual(seconds[0],7)
            self.assertEqual(set(firsts),set(range(1,7)))
            self.assertEqual(set(seconds[:3]),{7,8,9})
            self.assertEqual(set(seconds[3:]),{7,8,9})
            self.assertEqual(t.status()["attempts"],0)

    def test_excel_rotation_resume_and_failed_check_focus(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-12-31")
            q=t.practical_start("full-excel")
            items=t.read()["pending"]["items"]
            variant=items[2]["variant"]
            t.practical_submit(q["id"],3)
            t.practical_finish(q["id"])
            r=t.next_activity()
            self.assertEqual(r["suggested_variant"],variant)
            self.assertEqual(r["failed_check_kinds"],["formula"])
            self.assertEqual(t.learning_report()["practical_review"]["items"][0]["failed_check_kinds"],["formula"])
            q2=t.practical_start("full-excel")
            items2=t.read()["pending"]["items"]
            self.assertNotEqual(items2[2]["variant"],variant)
            self.assertEqual(Tutor(tmp).status()["pending"],q2)
            t.abandon(q2["id"])
            self.assertEqual(t.next_activity()["suggested_variant"],variant)
