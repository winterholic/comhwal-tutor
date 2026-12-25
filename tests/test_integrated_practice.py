import sys,tempfile,unittest
from pathlib import Path
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import excel_practice as xp
import access_lab as al
from tutor import Tutor
from learning_plan import recommend

JOIN=" FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID "
SQL={
    7:"SELECT ClassCode,COUNT(*),COUNT(Scores.Score) FROM Students LEFT JOIN Scores ON Students.StudentID=Scores.StudentID GROUP BY ClassCode ORDER BY ClassCode",
    8:"SELECT ClassCode,COUNT(*),AVG(Score)"+JOIN+"WHERE Score>=60 GROUP BY ClassCode HAVING AVG(Score)>=75 ORDER BY AVG(Score) DESC,ClassCode",
    9:"SELECT ClassCode,MIN(Score),MAX(Score),SUM(Score)"+JOIN+"GROUP BY ClassCode HAVING COUNT(Score)>=2 ORDER BY SUM(Score) DESC,ClassCode"
}

class IntegratedPracticeTests(unittest.TestCase):
    def test_workbooks_all_kinds_and_partial_completion(self):
        for topic in ("excel.integrated","excel.integrated-advanced"):
            for variant in xp.variants(topic):
                with self.subTest(topic=topic,variant=variant),tempfile.TemporaryDirectory() as tmp:
                    path=Path(tmp)/"exercise.xlsx"
                    rubric=xp.build(topic,variant,42,path,solved=True)
                    results=xp.inspect(path,rubric)
                    self.assertGreaterEqual(len({r["kind"] for r in results}),3)
                    self.assertTrue(all(r["status"]=="pass" for r in results))
                    wb=load_workbook(path)
                    cell=next(c["cell"] for c in rubric["checks"] if c["kind"]=="formula")
                    wb.active[cell]=0
                    wb.save(path)
                    wb.close()
                    results=xp.inspect(path,rubric)
                    self.assertTrue(any(r["status"]=="fail" for r in results))
                    self.assertTrue(any(r["status"]=="pass" for r in results))
                    self.assertEqual(rubric,xp.build(topic,variant,42,path))
                    self.assertTrue(any(r["status"]!="pass" for r in xp.inspect(path,rubric)))

    def test_grade_gate_pending_and_unknown_formula(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            self.assertIn("excel.integrated",t.status()["available_practice"])
            for topic in ("excel.integrated-advanced","access.integrated"):
                self.assertNotIn(topic,t.status()["available_practice"])
            with self.assertRaises(ValueError):
                t.practice("excel.integrated-advanced")
            with self.assertRaises(ValueError):
                t.access_practice("access.integrated")
            q=t.practice("excel.integrated")
            self.assertNotIn("checks",q)
            self.assertNotIn("inputs",q)
            self.assertEqual(Tutor(tmp).status()["pending"],q)
            wb=load_workbook(q["path"])
            wb.active["D2"]="=PRODUCT(B2,C2)*(1-$F$2)"
            wb.save(q["path"])
            wb.close()
            self.assertIsNone(t.submit_excel(q["id"],0)["passed"])
            self.assertEqual(t.status()["attempts"],0)
            self.assertEqual(t.status()["pending"]["id"],q["id"])

    def test_sql_variants_and_wrong_boundaries(self):
        for n,sql in SQL.items():
            with self.subTest(variant=n),tempfile.TemporaryDirectory() as tmp:
                task=al.build(Path(tmp)/"sql",n,42)
                r=al.grade(sql,task)
                self.assertTrue(r["passed"])
                self.assertEqual(r["fixtures_total"],8 if n==9 else 7)
                self.assertFalse(r["native_access_verified"])
        wrong={
            7:SQL[7].replace("LEFT JOIN","INNER JOIN"),
            8:SQL[8].replace("AVG(Score)>=75","AVG(Score)>75"),
            9:SQL[9].replace("COUNT(Score)>=2","COUNT(Score)>2")
        }
        for n,sql in wrong.items():
            self.assertFalse(al.grade(sql,{"variant":n,"seed":42})["passed"])

    def test_null_score_not_same_as_missing_score_record(self):
        correct=SQL[7]
        wrong=correct.replace("COUNT(Scores.Score)","COUNT(Scores.StudentID)")
        for seed in (42,99):
            task={"variant":7,"seed":seed}
            self.assertTrue(al.grade(correct,task)["passed"])
            result=al.grade(wrong,task)
            self.assertFalse(result["passed"])
            self.assertEqual(result["fixtures_total"],7)
            self.assertEqual(result["fixtures_passed"],6)

    def test_portable_integrated_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            self.assertIn("access.integrated",t.status()["available_access_sql"])
            for n in (7,8,9):
                q=t.access_practice("access.integrated")
                self.assertEqual(q["topic"],"access.integrated")
                self.assertTrue((Path(q["path"])/"Students.csv").is_file())
                r=t.submit_access_sql(q["id"],SQL[n],0)
                self.assertTrue(r["passed"])
                self.assertFalse(r["mastery_updated"])
            row=next(r for r in t.learning_report()["topics"] if r["topic"]=="access.integrated")
            self.assertEqual(row["portable_correct"],3)
            self.assertFalse(row["sample_mastered"])

    def test_integrated_prerequisite(self):
        status={"topics":[{"id":"excel.references","progress":{}},{"id":"excel.integrated","progress":{}}],
                "available_practice":["excel.references","excel.integrated"],"available_quiz":[],
                "due":[],"pending":None}
        self.assertEqual(recommend(status,"2026-12-14")["topic"],"excel.references")
        status["topics"][0]["progress"]={"mastered":True,"due":"2029-01-01"}
        self.assertEqual(recommend(status,"2026-12-14")["topic"],"excel.integrated")
