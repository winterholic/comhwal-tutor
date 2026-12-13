import sys
import tempfile
import unittest
from pathlib import Path
from openpyxl import load_workbook

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor
from learning_plan import recommend

class LearningPlanTest(unittest.TestCase):
    def test_resume_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-02-01")
            before=t.state_path.read_bytes()
            self.assertEqual(t.next_activity()["topic"],"computer.general")
            self.assertEqual(before,t.state_path.read_bytes())
            q=t.quiz("computer.general")
            self.assertEqual(t.next_activity()["pending"]["id"],q["id"])
            self.assertNotIn("answer",t.next_activity()["pending"])

    def test_due_and_prerequisite(self):
        status={"topics":[{"id":"excel.references","progress":{"mastered":True,"due":"2026-12-13"}},
                          {"id":"excel.functions","progress":{}},
                          {"id":"excel.advanced","progress":{}},
                          {"id":"excel.macro","progress":{}}],
                "available_practice":["excel.references","excel.functions","excel.advanced"],
                "available_quiz":[],"pending":None,"due":["excel.references"]}
        self.assertEqual(recommend(status,"2026-12-13")["reason"],"due-review")
        status["due"]=[]
        self.assertEqual(recommend(status,"2026-12-13")["topic"],"excel.functions")
        status["topics"][1]["progress"]={"mastered":True}
        self.assertEqual(recommend(status,"2026-12-13")["topic"],"excel.advanced")
        status["topics"][2]["progress"]={"mastered":True}
        self.assertEqual(recommend(status,"2026-12-13")["action"],"manual")

    def test_manual_and_rest_no_official_claim(self):
        status={"topics":[{"id":"access.table","progress":{}},{"id":"access.query","progress":{}}],
                "available_practice":[],"available_quiz":[],"pending":None,"due":[]}
        result=recommend(status,"2026-12-13")
        self.assertEqual(result["topic"],"access.table")
        self.assertIn("access.query",result["blocked_topics"])
        status={"topics":[{"id":"computer.general","progress":{"mastered":True,"due":"2026-12-16"}}],
                "available_practice":[],"available_quiz":["computer.general"],"pending":None,"due":[]}
        result=recommend(status,"2026-12-13")
        self.assertEqual(result["action"],"rest")
        self.assertFalse(result["official_completion"])

    def test_sort_wrong_row_association(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"sort.xlsx"
            rubric=xp.build("excel.sort",1,123,path,solved=True)
            wb=load_workbook(path)
            ws=wb.active
            ws["A2"],ws["A3"]=ws["A3"].value,ws["A2"].value
            wb.save(path)
            wb.close()
            self.assertEqual(xp.inspect(path,rubric)[0]["status"],"fail")

    def test_conditional_wrong_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"conditional.xlsx"
            rubric=xp.build("excel.conditional",1,123,path,solved=True)
            wb=load_workbook(path)
            cf=wb.active.conditional_formatting
            cf[list(cf)[0]][0].formula=["D2"]
            wb.save(path)
            wb.close()
            self.assertEqual(xp.inspect(path,rubric)[0]["status"],"fail")

if __name__=="__main__":
    unittest.main()
