"""Portable validation/print structure, including actual timed Tutor submission."""
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/comhwal-tutor/tools"))
import excel_practice as xp
import mock_exam as me
from tutor import Tutor


def add_validation(ws, variant, scope="B2:B6"):
    if variant == 1:
        rule = DataValidation(type="whole", operator="between", formula1="1", formula2="20")
    else:
        rule = DataValidation(type="list", formula1='"대기,진행,완료"')
    rule.allowBlank = True
    rule.showErrorMessage = True
    rule.errorStyle = "stop"
    rule.showDropDown = False
    ws.add_data_validation(rule)
    rule.sqref = scope
    return rule


def configure_print(ws, variant, repeat=True):
    ws.page_setup.orientation = "landscape" if variant == 1 else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.print_area = "A1:C6"
    if repeat:
        ws.print_title_rows = "1:1"


class ValidationPrintOracles(unittest.TestCase):
    def test_one_rule_split_range_semantics_and_rejections(self):
        for variant in (1, 2):
            cases = [
                ("canonical", lambda ws,r: None, "pass"),
                ("split-exact", lambda ws,r: setattr(r,"sqref","B2:B3 B4 B5:B6"), "pass"),
                ("scope-hole", lambda ws,r: setattr(r,"sqref","B2:B3 B5:B6"), "fail"),
                ("scope-extra", lambda ws,r: setattr(r,"sqref","B2:B6 C2"), "fail"),
                ("scope-overlap", lambda ws,r: setattr(r,"sqref","B2:B4 B3:B6"), "fail"),
                ("scope-huge", lambda ws,r: setattr(r,"sqref","B2:XFD1048576"), "fail"),
                ("no-rule", lambda ws,r: ws.data_validations.dataValidation.clear(), "fail"),
                ("multiple-rules", lambda ws,r: add_validation(ws,variant,"C2"), "fail"),
                ("blank-disabled", lambda ws,r: setattr(r,"allowBlank",False), "fail"),
                ("error-disabled", lambda ws,r: setattr(r,"showErrorMessage",False), "fail"),
                ("error-warning", lambda ws,r: setattr(r,"errorStyle","warning"), "fail"),
                ("wrong-type", lambda ws,r: setattr(r,"type","decimal"), "fail"),
            ]
            if variant == 1:
                cases += [
                    ("wrong-operator", lambda ws,r: setattr(r,"operator","notBetween"), "fail"),
                    ("wrong-lower", lambda ws,r: setattr(r,"formula1","0"), "fail"),
                    ("wrong-upper", lambda ws,r: setattr(r,"formula2","21"), "fail"),
                ]
            else:
                cases += [
                    ("wrong-list", lambda ws,r: setattr(r,"formula1",'"대기,진행,취소"'), "fail"),
                    ("range-list", lambda ws,r: setattr(r,"formula1","$D$1:$D$3"), "fail"),
                    ("arrow-hidden", lambda ws,r: setattr(r,"showDropDown",True), "fail"),
                ]
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "learner.xlsx"
                for label, change, expected in cases:
                    with self.subTest(variant=variant, case=label):
                        rubric = xp.build("excel.validation",variant,42,path)
                        wb = load_workbook(path)
                        try:
                            rule = add_validation(wb.active, variant)
                            change(wb.active,rule)
                            wb.save(path)
                        finally:
                            wb.close()
                        self.assertEqual(xp.inspect(path,rubric)[0]["status"],expected)

    def test_print_checks_reject_only_the_incorrect_setting(self):
        for variant in (1,2):
            cases = [
                ("canonical", lambda ws: None,None),
                ("wrong-direction", lambda ws: setattr(ws.page_setup,"orientation","portrait" if variant==1 else "landscape"),"orientation"),
                ("wrong-paper", lambda ws: setattr(ws.page_setup,"paperSize",ws.PAPERSIZE_LETTER),"paperSize"),
                ("area-short", lambda ws: setattr(ws,"print_area","A1:C5"),"print_area"),
                ("area-extra", lambda ws: setattr(ws,"print_area",["A1:C6","E1:E6"]),"print_area"),
                ("area-cleared", lambda ws: setattr(ws,"print_area",None),"print_area"),
                ("repeat-extra", lambda ws: setattr(ws,"print_title_rows","1:2"),"print_title_rows"),
                ("repeat-wrong", lambda ws: setattr(ws,"print_title_rows","2:2"),"print_title_rows"),
                ("repeat-absent", lambda ws: None,"print_title_rows"),
            ]
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "learner.xlsx"
                for label,change,failed in cases:
                    with self.subTest(variant=variant,case=label):
                        rubric=xp.build("excel.print-layout",variant,42,path)
                        wb=load_workbook(path)
                        try:
                            configure_print(wb.active,variant,repeat=label!="repeat-absent")
                            change(wb.active)
                            wb.save(path)
                        finally:
                            wb.close()
                        actual={check["target"]:check["status"] for check in xp.inspect(path,rubric)}
                        self.assertEqual(actual,{prop:"fail" if prop==failed else "pass" for prop in
                                                ("orientation","paperSize","print_area","print_title_rows")})

    def test_timed_entry_and_submit_with_frozen_rubric_and_variant_coverage(self):
        at=datetime(2026,12,24,12,tzinfo=timezone.utc)
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp, patch.object(me,"now",return_value=at):
                tutor=Tutor(tmp)
                tutor.init(grade,"practical","2027-01-01")
                observed={"excel.validation":set(),"excel.print-layout":set()}
                for _ in range(4):
                    started=tutor.practical_start("full-excel")
                    frozen=tutor.read()["pending"]["items"]
                    expected={}
                    for item,view in zip(frozen,started["items"]):
                        topic=item["topic"]
                        if topic not in observed:
                            continue
                        variant=item["variant"]
                        observed[topic].add(variant)
                        self.assertNotIn("checks",view)
                        self.assertNotIn("inputs",view)
                        wb=load_workbook(view["path"])
                        try:
                            if topic=="excel.validation":
                                add_validation(wb.active,variant,"B2:B3 B4 B5:B6")
                                expected[topic]="pass"
                            else:
                                configure_print(wb.active,variant)
                                if variant==2:
                                    wb.active.print_title_rows="1:2"
                                expected[topic]="pass" if variant==1 else "fail"
                            wb.save(view["path"])
                        finally:
                            wb.close()
                        response=tutor.practical_submit(started["id"],view["number"])
                        self.assertTrue(response["items"][view["number"]-1]["submitted"])
                        self.assertNotIn("verdict",response["items"][view["number"]-1])
                    result=tutor.practical_finish(started["id"])
                    self.assertFalse(result["mastery_updated"])
                    self.assertFalse(result["official_score"])
                    for row in result["items"]:
                        if row["topic"] in expected:
                            with self.subTest(grade=grade,topic=row["topic"],variant=row["variant"]):
                                self.assertEqual(row["verdict"],expected[row["topic"]])
                                self.assertEqual(row["evidence"],"limited-workbook-structure")
                self.assertEqual(observed,{"excel.validation":{1,2},"excel.print-layout":{1,2}})
                self.assertEqual(tutor.status()["attempts"],0)


if __name__=="__main__":
    unittest.main()
