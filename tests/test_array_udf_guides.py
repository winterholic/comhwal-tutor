import sys,tempfile,unittest
from pathlib import Path
from zipfile import ZipFile
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor

class ArrayUdfGuideTests(unittest.TestCase):
    def test_guided_array_shapes_and_udf_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-12-31")
            for topic,n in (("excel.array-formulas",7),("excel.vba",5)):
                g=t.excel_guide(topic)
                self.assertEqual(len(g["checks"]),n)
                self.assertFalse(g["graded"])
                wb=load_workbook(g["path"])
                try:
                    ws=wb.active
                    if topic=="excel.array-formulas":
                        values=[ws[f"A{i}"].value for i in range(10,16)]
                        self.assertEqual([sum(v<=20 for v in values),sum(20<v<=40 for v in values),sum(v>40 for v in values)],[3,2,1])
                        self.assertEqual([[c.value for c in row] for row in ws["F10:H11"]],[[1,2,3],[4,5,6]])
                        self.assertEqual(ws["A19"].value*ws["B20"].value-ws["B19"].value*ws["A20"].value,6)
                        for ref in ("D10:D12","J10:K12","G19:H20","J19:K20"):
                            self.assertTrue(all(c.value is None for row in ws[ref] for c in row))
                    else:
                        self.assertEqual([ws[f"E{i}"].value for i in range(2,6)],[80,99,100,120])
                        self.assertTrue(all(ws[f"F{i}"].value is None for i in range(2,6)))
                    self.assertFalse(any(c.data_type=="f" for row in ws.iter_rows() for c in row))
                finally:
                    wb.close()
                with ZipFile(g["path"]) as z:
                    self.assertFalse(any("vbaproject" in x.lower() for x in z.namelist()))
                self.assertEqual(t.guide_coach(g["guide_id"],check=n)["coaching"]["source"],"checklist")
                self.assertEqual(Tutor(tmp).resume_guide(g["guide_id"])["checks"],g["checks"])
                self.assertFalse(t.report_guide(g["guide_id"],"completed",list(range(1,n+1)))["mastery_updated"])
            self.assertEqual(t.status()["attempts"],0)

if __name__=="__main__":
    unittest.main()
