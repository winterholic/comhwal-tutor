import sys,tempfile,unittest
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,study_questions,load_json
from bank_audit import run
import mock_exam as me

class FeedbackQualityTests(unittest.TestCase):
    def test_detail_and_assessment_annotation_counts(self):
        counts=run()["feedback_counts"]
        self.assertEqual(counts["theory-detail-quiz.json"],18)
        self.assertEqual(counts["full-assessment-extra.json"],12)

    def test_shuffled_assessment_feedback_is_only_released_on_finish(self):
        bank=load_json(ROOT/"plugins/comhwal-tutor/knowledge/full-assessment-extra.json")
        # A synthetic single-item-per-concept bank makes the selected note
        # independently checkable, without depending on random exam selection.
        q=bank[8]
        base=dict(q)
        candidates=[]
        for topic in me.SUBJECTS[2]:
            for i in range(4):
                candidates.append(dict(base,id=f"{topic}-{i}",topic=topic,concept=f"{topic}-{i}"))
        at=datetime(2027,1,1,tzinfo=timezone.utc)
        task=me.create(2,candidates,"a1",at)
        first=task["items"][0]
        wrong=first["answer"]%4+1
        expected=base["choice_feedback"][base["choices"].index(first["choices"][wrong-1])]
        self.assertNotIn("choice_feedback",me.public(task,at)["current"])
        public=me.answer(task,1,wrong,at)
        self.assertNotIn("choice_feedback",public["current"])
        missed=me.finish(task,at)["missed"]
        self.assertEqual(missed[0]["choice_feedback"],expected)
        self.assertTrue(all("choice_feedback" not in x for x in missed[1:]))

    def test_detail_wrong_feedback_and_prerequisite_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-12-31")
            cid="excel.rank-stat"
            for tier in ("basic","applied"):
                q=t.quiz("excel.theory",cid,tier)
                t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            q=t.quiz("excel.theory",cid,"reasoning")
            self.assertNotIn("choice_feedback",q)
            pending=t.read()["pending"]
            wrong=pending["answer"]%4+1
            expected=pending["choice_feedback"][wrong-1]
            r=t.submit_quiz(q["id"],wrong,0)
            self.assertEqual(r["choice_feedback"],expected)
            row=next(r for r in Tutor(tmp).concept_status() if r["id"]==cid)
            self.assertEqual(row["suggested_difficulty"],"applied")
            self.assertEqual(row["recent_choice_feedback"],expected)
            q=t.quiz("excel.theory",cid,"auto")
            self.assertEqual(q["difficulty"],"applied")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            row=next(r for r in t.concept_status() if r["id"]==cid)
            self.assertEqual(row["suggested_difficulty"],"reasoning")
            self.assertIsNone(row["recent_choice_feedback"])

    def test_retry_prefers_fresh_annotated_item_without_repeating(self):
        from unittest.mock import patch
        bank=[dict(id=f"q{i}",topic="computer.general",concept="computer.hardware",
                   question=f"Q{i}",choices=["A","B","C","D"],answer=1,explanation="E",
                   **({"choice_feedback":[None,{"code":"c.1","note":"B"},{"code":"c.2","note":"C"},{"code":"c.3","note":"D"}]} if i==3 else {})) for i in (1,2,3)]
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.study_questions",return_value=bank):
            t=Tutor(tmp)
            t.init(2,"theory","2027-12-31")
            q=t.quiz("computer.general","computer.hardware")
            self.assertEqual(t.read()["pending"]["item"],"q1")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"]%4+1,0)
            q=t.quiz("computer.general","computer.hardware")
            self.assertEqual(t.read()["pending"]["item"],"q3")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"]%4+1,0)
            q=t.quiz("computer.general","computer.hardware")
            self.assertEqual(t.read()["pending"]["item"],"q2")
