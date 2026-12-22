import sys,tempfile,unittest
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,study_questions,edition_items,load_json
from bank_audit import run

class FullIndependentTests(unittest.TestCase):
    def test_full_length_separate_banks_grade_edition_and_resume(self):
        knowledge=ROOT/"plugins/comhwal-tutor/knowledge"
        study_ids={q["id"] for q in study_questions()}
        pilot_ids={q["id"] for q in load_json(knowledge/"pilot-assessment.json")}
        bank=[q for name in ("assessment.json","coverage-assessment.json","detail-assessment.json","full-assessment-extra.json")
              for q in load_json(knowledge/name)]
        for grade in (1,2):
            for year in (2026,2027):
                with self.subTest(grade=grade,year=year),tempfile.TemporaryDirectory() as tmp:
                    t=Tutor(tmp)
                    t.init(grade,"theory",f"{year}-12-31")
                    eligible={r["id"] for r in t.concept_status()}
                    allowed={q["id"] for q in edition_items(bank,t.read()) if q["concept"] in eligible}
                    task=t.mock_start("independent-full")
                    items=t.read()["pending"]["items"]
                    self.assertEqual(task["total"],60 if grade==1 else 40)
                    self.assertEqual(len({i["concept"] for i in items}),len(items))
                    self.assertEqual(set(Counter(i["topic"] for i in items).values()),{20})
                    used={i["item"] for i in items}
                    self.assertTrue(used<=allowed)
                    self.assertFalse(used&(study_ids|pilot_ids))
                    self.assertNotIn("answer",task["current"])
                    self.assertEqual(Tutor(tmp).status()["pending"]["current"],task["current"])
                    self.assertEqual(t.mock_finish(task["id"])["assessment_bank"],"independent-full-v1")

    def test_full_wrong_answer_reopens_concept_but_unanswered_does_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-12-31")
            q=t.mock_start("independent-full")
            items=t.read()["pending"]["items"]
            first=items[0]
            t.mock_answer(q["id"],1,first["answer"]%4+1)
            result=t.mock_finish(q["id"])
            self.assertFalse(result["official_score"])
            rows={r["id"]:r for r in t.concept_status()}
            self.assertTrue(rows[first["concept"]]["coverage_review_needed"])
            self.assertFalse(rows[items[1]["concept"]]["coverage_review_needed"])
            q=t.quiz(first["topic"],first["concept"],"basic")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            self.assertFalse(next(r for r in t.concept_status() if r["id"]==first["concept"])["coverage_review_needed"])

    def test_bank_pool_all_eligible_concepts(self):
        for r in run()["diagnostic_scope"].values():
            self.assertEqual(r["full_independent_pool_concepts"],r["eligible_concepts"])
