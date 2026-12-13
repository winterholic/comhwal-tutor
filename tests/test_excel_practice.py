import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor
from office_probe import probe

class ExcelPracticeTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def test_all_templates_solved_and_blank(self):
        for topic in xp.TOPICS:
            for variant in xp.variants(topic):
                with self.subTest(topic=topic,variant=variant):
                    solved=self.root/"solved.xlsx"
                    blank=self.root/"blank.xlsx"
                    rubric=xp.build(topic,variant,42,solved,solved=True)
                    self.assertTrue(all(r["status"]=="pass" for r in xp.inspect(solved,rubric)))
                    self.assertEqual(rubric,xp.build(topic,variant,42,blank))
                    self.assertTrue(any(r["status"]!="pass" for r in xp.inspect(blank,rubric)))

    def test_grade_and_demo_isolation(self):
        t=Tutor(self.root)
        t.init(2,"both","2027-02-01")
        self.assertNotIn("excel.advanced",t.status()["available_practice"])
        with self.assertRaises(ValueError):
            t.practice("excel.advanced")
        demo=t.demo("excel.functions")
        self.assertEqual(Path(demo["path"]).parent.name,"demos")
        self.assertIsNone(t.status()["pending"])
        q=t.practice("excel.functions")
        self.assertNotIn("checks",q)
        self.assertEqual(Path(q["path"]).parent.name,"exercises")
        with self.assertRaises(ValueError):
            t.demo("excel.functions")

    def test_unknown_formula_not_recorded(self):
        t=Tutor(self.root)
        t.init(2,"practical","2027-02-01")
        q=t.practice("excel.functions")
        wb=load_workbook(q["path"])
        wb.active["B8"]="=SUM(B2,B3,B4,B5,B6)"
        wb.save(q["path"])
        wb.close()
        result=t.submit_excel(q["id"],0)
        self.assertIsNone(result["passed"])
        self.assertEqual(t.status()["attempts"],0)
        self.assertEqual(t.status()["pending"]["id"],q["id"])

    def test_legacy_pending(self):
        t=Tutor(self.root)
        t.init(2,"practical","2027-02-01")
        q=t.practice("excel.references")
        from tutor import save_json
        s=t.read()
        pending=s["pending"]
        pending["formulas"]={c["cell"]:c["accepted"][0] for c in pending.pop("checks")}
        save_json(t.state_path,s)
        wb=load_workbook(q["path"])
        for cell,formula in pending["formulas"].items():
            wb.active[cell]=formula
        wb.save(q["path"])
        wb.close()
        self.assertTrue(t.submit_excel(q["id"],0)["passed"])

    def test_active_content_rejected(self):
        p=self.root/"bad.xlsx"
        with ZipFile(p,"w") as z:
            z.writestr("xl/vbaProject.bin",b"unsafe")
        with self.assertRaises(ValueError):
            xp.safe_zip(p)

    def test_probe_no_native_claim(self):
        result=probe()
        self.assertEqual(result["native_office"],"not-tested")
        self.assertEqual(result["computer_use"],"not-tested")

if __name__=="__main__":
    unittest.main()
