import sys
import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor


class ScopePracticeTests(unittest.TestCase):
    def test_shared_topics_available_and_rubric_private(self):
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"practical","2027-01-01")
                for topic in ("excel.lookup-text","excel.validation","excel.print-layout"):
                    self.assertIn(topic,t.status()["available_practice"])
                    q=t.practice(topic)
                    self.assertNotIn("checks",q)
                    t.abandon(q["id"])

    def test_validation_false_positive_guards(self):
        for variant in (1,2):
            for mutation in ("range","error","blank","operator"):
                if variant==2 and mutation=="operator":
                    continue
                with self.subTest(variant=variant,mutation=mutation),tempfile.TemporaryDirectory() as tmp:
                    path=Path(tmp)/"test.xlsx"
                    rubric=xp.build("excel.validation",variant,42,path,solved=True)
                    wb=load_workbook(path)
                    dv=wb.active.data_validations.dataValidation[0]
                    if mutation=="range":
                        dv.sqref="B2:B7"
                    elif mutation=="error":
                        dv.showErrorMessage=False
                    elif mutation=="blank":
                        dv.allowBlank=False
                    else:
                        dv.operator="notBetween"
                    wb.save(path)
                    wb.close()
                    self.assertEqual(xp.inspect(path,rubric)[0]["status"],"fail")

    def test_print_partial_and_input_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.xlsx"
            rubric=xp.build("excel.print-layout",1,42,path,solved=True)
            wb=load_workbook(path)
            wb.active.print_area="A1:C5"
            wb.save(path)
            wb.close()
            results=xp.inspect(path,rubric)
            self.assertEqual([r["target"] for r in results if r["status"]=="fail"],["print_area"])
            wb=load_workbook(path)
            wb.active["B2"]=999
            wb.save(path)
            wb.close()
            with self.assertRaises(ValueError):
                xp.inspect(path,rubric)


if __name__=="__main__":
    unittest.main()
