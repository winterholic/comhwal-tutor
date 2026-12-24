"""Native-independent full diagnostic coverage of existing validated structures."""
import sys
import tempfile
import unittest
from collections import Counter
import random
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
import excel_practice as xp
import mock_exam as me
import practical_exam as pe


class FullExcelScopeRotationTests(unittest.TestCase):
    def test_repeated_full_forms_rotate_validation_and_print_without_extra_tasks(self):
        at=datetime(2026,12,24,12,tzinfo=timezone.utc)
        for grade,total,minutes in ((1,9,45),(2,8,40)):
            with self.subTest(grade=grade),tempfile.TemporaryDirectory() as tmp,patch.object(me,"now",return_value=at):
                tutor=Tutor(tmp)
                tutor.init(grade,"practical","2027-01-01")
                seen={}
                for _ in range(2):
                    q=tutor.practical_start("full-excel")
                    self.assertEqual(len(q["items"]),total)
                    self.assertEqual(q["planned_minutes"],minutes)
                    self.assertFalse(q["official_score"])
                    self.assertFalse(q["native_office_verified"])
                    self.assertEqual(Tutor(tmp).status()["pending"],q)
                    frozen=tutor.read()["pending"]["items"]
                    for item,view in zip(frozen,q["items"]):
                        if item["topic"] not in ("excel.validation","excel.print-layout"):
                            continue
                        self.assertEqual(item["section"],"basic")
                        self.assertNotIn("checks",view)
                        seen.setdefault(item["topic"],set()).add(item["variant"])
                        rb=xp.build(item["topic"],item["variant"],item["seed"],Path(view["path"]),solved=True)
                        self.assertEqual(rb["checks"],item["checks"])
                        self.assertEqual(rb["inputs"],item["inputs"])
                        before=tutor.practical_submit(q["id"],view["number"])
                        self.assertNotIn("verdict",before["items"][view["number"]-1])
                    result=tutor.practical_finish(q["id"])
                    self.assertFalse(result["mastery_updated"])
                    self.assertFalse(result["official_score"])
                    for row in result["items"]:
                        if row["topic"] in ("excel.validation","excel.print-layout"):
                            self.assertEqual(row["verdict"],"pass")
                            self.assertEqual(row["evidence"],"limited-workbook-structure")
                self.assertEqual(set(seen),{"excel.validation","excel.print-layout"})
                self.assertTrue(all(len(variants)==1 for variants in seen.values()))
                self.assertEqual(tutor.status()["attempts"],0)


    def test_four_completed_form_exposures_cover_each_alternate_variant(self):
        for grade in (1,2):
            counts=Counter()
            rng=random.Random(42)
            observed={}
            for _ in range(4):
                for section,topic,variants in pe.FULL_BLUEPRINT[grade]:
                    chosen,v=pe.choose_full_slot(section,topic,variants,counts,rng)
                    observed.setdefault(chosen,set()).add(v)
            self.assertEqual(observed["excel.validation"],{1,2})
            self.assertEqual(observed["excel.print-layout"],{1,2})


if __name__=="__main__":
    unittest.main()
