import sys,tempfile,unittest
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Side, Protection
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor
from practical_skills import cards


class BasicAnalysisTests(unittest.TestCase):
    def test_all_samples_and_private_rubrics(self):
        for topic in ("excel.basic-layout","excel.data-cleaning"):
            for v in xp.variants(topic):
                with self.subTest(topic=topic,v=v),tempfile.TemporaryDirectory() as tmp:
                    p=Path(tmp)/"task.xlsx"
                    r=xp.build(topic,v,42,p,solved=True)
                    self.assertTrue(all(x["status"]=="pass" for x in xp.inspect(p,r)))
                    self.assertEqual(r,xp.build(topic,v,42,p))
                    self.assertTrue(any(x["status"]!="pass" for x in xp.inspect(p,r)))
            self.assertEqual({c["variant"] for c in cards() if c["topic"]==topic},set(xp.variants(topic)))
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"practical","2027-01-01")
                for topic in ("excel.basic-layout","excel.data-cleaning"):
                    d=t.demo(topic)
                    q=t.practice(topic)
                    self.assertEqual(q["skill_id"],d["teaching"]["id"])
                    self.assertNotIn("checks",q)
                    t.abandon(q["id"])

    def test_output_mutations_and_source_criteria(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"task.xlsx"
            for v,cell,value in ((1,"H7","extra"),(2,"J2",False),(3,"D2",'=100'),(4,"G2",999)):
                with self.subTest(v=v):
                    r=xp.build("excel.data-cleaning",v,42,p,solved=True)
                    wb=load_workbook(p)
                    wb.active[cell]=value
                    wb.save(p)
                    wb.close()
                    self.assertEqual(xp.inspect(p,r)[0]["status"],"fail")
            r=xp.build("excel.data-cleaning",2,42,p,solved=True)
            wb=load_workbook(p)
            wb.active["F2"]=">=90"
            wb.save(p)
            wb.close()
            with self.assertRaises(ValueError):
                xp.inspect(p,r)

    def test_layout_mutations(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"task.xlsx"
            for v in (1,2,3,4):
                r=xp.build("excel.basic-layout",v,42,p,solved=True)
                wb=load_workbook(p)
                ws=wb.active
                if v==1:
                    ws["C2"].number_format="General"
                elif v==2:
                    ws["A1"].alignment=Alignment(horizontal="center",vertical="center",wrap_text=False)
                elif v==3:
                    ws["A1"].border=Border(left=Side(style="thin"))
                else:
                    ws["A2"].protection=Protection(locked=False)
                wb.save(p)
                wb.close()
                self.assertTrue(any(x["status"]=="fail" for x in xp.inspect(p,r)))
            r=xp.build("excel.basic-layout",4,42,p,solved=True)
            wb=load_workbook(p)
            wb.active.protection.set_password("synthetic")
            wb.save(p)
            wb.close()
            self.assertEqual(xp.inspect(p,r)[0]["status"],"fail")

    def test_guides_have_matching_fixtures_and_no_grading(self):
        for grade in (1,2):
            with tempfile.TemporaryDirectory() as tmp:
                t=Tutor(tmp)
                t.init(grade,"practical","2027-01-01")
                for topic in ("excel.subtotal","excel.consolidation","excel.data-table"):
                    g=t.excel_guide(topic)
                    self.assertFalse(g["graded"])
                    self.assertEqual(Tutor(tmp).resume_guide(g["guide_id"])["checks"],g["checks"])
                    wb=load_workbook(g["path"])
                    ws=wb.active
                    if topic=="excel.subtotal":
                        self.assertEqual([ws[f"A{i}"].value for i in range(2,8)],["서울","수원"]*3)
                    elif topic=="excel.consolidation":
                        self.assertEqual([ws[f"A{i}"].value for i in range(2,5)],["A","B","C"])
                        self.assertEqual([ws[f"D{i}"].value for i in range(2,5)],["C","A","B"])
                    else:
                        self.assertEqual(ws["B4"].value,"=B2*B3")
                        self.assertEqual([ws[f"D{i}"].value for i in range(2,7)],[1,2,4,5,8])
                    wb.close()
                    report=t.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
                    self.assertFalse(report["mastery_updated"])
                self.assertEqual(t.status()["attempts"],0)


if __name__=="__main__":
    unittest.main()
