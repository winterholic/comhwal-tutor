import sys,tempfile,unittest
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor
from practical_skills import cards


class PresentationWorkflowTests(unittest.TestCase):
    def test_presentation_templates(self):
        topic="excel.presentation-advanced"
        self.assertEqual({c["variant"] for c in cards() if c["topic"]==topic},set(xp.variants(topic)))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"task.xlsx"
            for v in xp.variants(topic):
                with self.subTest(v=v):
                    r=xp.build(topic,v,42,p,solved=True)
                    self.assertTrue(all(x["status"]=="pass" for x in xp.inspect(p,r)))
                    self.assertEqual(r,xp.build(topic,v,42,p))
                    self.assertTrue(any(x["status"]=="fail" for x in xp.inspect(p,r)))

    def test_formula_anchors_and_range(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"task.xlsx"
            for v,formula in ((1,"$B$2>=$E$2"),(1,"B2>=$E$2"),(2,'OR($B2>=$E$2,$C2="A")'),(2,'AND($B2>$E$2,$C2="A")')):
                r=xp.build("excel.presentation-advanced",v,42,p,solved=True)
                wb=load_workbook(p)
                ws=wb.active
                rule=ws.conditional_formatting[list(ws.conditional_formatting)[0]][0]
                rule.formula=[formula]
                wb.save(p)
                wb.close()
                self.assertEqual(xp.inspect(p,r)[0]["status"],"fail")
            r=xp.build("excel.presentation-advanced",1,42,p,solved=True)
            wb=load_workbook(p)
            ws=wb.active
            rule=ws.conditional_formatting[list(ws.conditional_formatting)[0]][0]
            rule.formula=["= ( $B2 >= $E$2 ) "]
            wb.save(p)
            wb.close()
            self.assertEqual(xp.inspect(p,r)[0]["status"],"pass")

    def test_chart_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"task.xlsx"
            for mutation in ("title","axis","legend","series"):
                r=xp.build("excel.presentation-advanced",3,42,p,solved=True)
                wb=load_workbook(p)
                c=wb.active._charts[0]
                if mutation=="title":
                    c.title="다른 제목"
                elif mutation=="axis":
                    c.y_axis.title=None
                elif mutation=="legend":
                    c.legend.position="r"
                else:
                    c.series[0].tx.strRef.f="'실습'!$A$1"
                wb.save(p)
                wb.close()
                self.assertEqual(xp.inspect(p,r)[0]["status"],"fail")

    def test_guided_workflow_grade_gate_and_fixtures(self):
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"practical","2027-01-01")
                g=t.excel_guide("excel.worksheet")
                wb=load_workbook(g["path"])
                self.assertEqual(wb.sheetnames,["실습","참고"])
                wb.close()
                self.assertFalse(t.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))["mastery_updated"])
                if grade==2:
                    with self.assertRaises(ValueError):
                        t.excel_guide("excel.array-formulas")
                else:
                    g=t.excel_guide("excel.array-formulas")
                    wb=load_workbook(g["path"])
                    ws=wb.active
                    self.assertEqual((ws["E2"].value,ws["F2"].value),("서울",70))
                    matched=[r[1] for r in ws.iter_rows(min_row=2,max_row=6,max_col=3,values_only=True)
                             if r[0]=="서울" and r[1]>=70]
                    self.assertEqual(len(matched),3)
                    self.assertIsNone(ws["I2"].value)
                    self.assertIsNone(ws["I3"].value)
                    wb.close()
                    self.assertFalse(t.resume_guide(g["guide_id"])["graded"])
                self.assertEqual(t.status()["attempts"],0)

    def test_blank_numeric_source_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"task.xlsx"
            for v in (1,10,11):
                r=xp.build("excel.function-library",v,42,p,solved=True)
                blank=next(k for k,val in r["inputs"].items() if val is None)
                wb=load_workbook(p)
                wb.active[blank]=0
                wb.save(p)
                wb.close()
                with self.assertRaises(ValueError):
                    xp.inspect(p,r)


if __name__=="__main__":
    unittest.main()
