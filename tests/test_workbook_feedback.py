import sys,tempfile,unittest
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor

class WorkbookFeedbackTests(unittest.TestCase):
    def test_formula_guidance_distinguishes_unknown_from_literal(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-12-31")
            q=t.practice("excel.functions")
            path=Path(q["path"])
            pending=t.read()["pending"]
            check=pending["checks"][0]
            cell=check["cell"]
            before=t.state_path.read_bytes()
            wb=load_workbook(path)
            wb.active[cell]="=1"
            wb.save(path)
            wb.close()
            r=t.submit_excel(q["id"],0)
            self.assertIsNone(r["passed"])
            self.assertTrue(r["pending"])
            self.assertEqual(t.state_path.read_bytes(),before)
            row=r["feedback"]["checks"][0]
            self.assertEqual(row["reason"],"formula-structure-unverified")
            self.assertIn("guidance",row)
            self.assertNotIn("accepted",row)
            self.assertFalse(any(f in row["guidance"] for f in check["accepted"]))
            wb=load_workbook(path)
            wb.active[cell]=1
            wb.save(path)
            wb.close()
            r=t.submit_excel(q["id"],0)
            self.assertFalse(r["passed"])
            self.assertEqual(r["feedback"]["checks"][0]["reason"],"formula-required")
            self.assertEqual(t.status()["attempts"],1)
