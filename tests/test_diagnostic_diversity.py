import sys,tempfile,unittest
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"plugins/comhwal-tutor/tools"),str(ROOT/"benchmarks")]
from tutor import Tutor,study_questions,edition_items
from bank_audit import run
from answer_oracles import expected_answers,verify_answers
from copy import deepcopy
import random
from mock_exam import diverse_sample

class DiagnosticDiversityTests(unittest.TestCase):
    def test_rounds_cover_distinct_concepts_before_repeating(self):
        bank=[dict(id=f"{concept}-{i}",concept=concept)
              for concept,n in (("A",9),("B",2),("C",1)) for i in range(n)]
        for seed in range(20):
            selected=diverse_sample(bank,8,random.Random(seed))
            self.assertEqual(len({q["id"] for q in selected}),8)
            self.assertEqual({q["concept"] for q in selected[:3]},{"A","B","C"})
            self.assertEqual({q["concept"] for q in selected[3:5]},{"A","B"})

    def test_real_tutor_grade_edition_and_frozen_exam(self):
        for grade in (1,2):
            for year in (2026,2027):
                for mode,per_subject in (("mini",4),("extended",20)):
                    with self.subTest(grade=grade,year=year,mode=mode),tempfile.TemporaryDirectory() as tmp:
                        t=Tutor(tmp)
                        t.init(grade,"theory",f"{year}-12-31")
                        eligible={c["id"] for c in t.concept_status()}
                        pool={q["id"]:q for q in edition_items(study_questions(),t.read()) if q["concept"] in eligible}
                        by_topic=defaultdict(set)
                        for q in pool.values():
                            by_topic[q["topic"]].add(q["concept"])
                        q=t.mock_start(mode)
                        items=t.read()["pending"]["items"]
                        self.assertEqual(q["total"],per_subject*(3 if grade==1 else 2))
                        self.assertEqual(len({i["item"] for i in items}),len(items))
                        self.assertTrue(all(i["item"] in pool for i in items))
                        for topic,concepts in by_topic.items():
                            selected=[i for i in items if i["topic"]==topic]
                            self.assertEqual(len(selected),per_subject)
                            self.assertEqual(len({i["concept"] for i in selected}),min(len(concepts),per_subject))
                        self.assertNotIn("answer",q["current"])
                        self.assertEqual(Tutor(tmp).status()["pending"]["current"],q["current"])
                        result=t.mock_finish(q["id"])
                        self.assertFalse(result["official_score"])

    def test_audit_reports_fixed_bank_gaps(self):
        for scope in run()["diagnostic_scope"].values():
            self.assertEqual(scope["eligible_concepts"],scope["shared_pool_concepts"])
            self.assertGreater(len(scope["independent_bank_missing"]),0)
            self.assertEqual(scope["independent_bank_concepts"]+len(scope["independent_bank_missing"]),scope["eligible_concepts"])

    def test_new_independent_and_pilot_oracles(self):
        from bank_audit import load
        rows=[q for name in run()["bank_counts"] for q in load(name)]
        self.assertEqual(verify_answers(rows),172)
        self.assertEqual(len(expected_answers()),172)
        for ident in ("assessment-11","pilot-post-12","computer-20","expansion-25-4","coverage-45"):
            changed=deepcopy(rows)
            q=next(q for q in changed if q["id"]==ident)
            q["answer"]=q["answer"]%4+1
            with self.assertRaisesRegex(ValueError,"Calculated answer mismatch"):
                verify_answers(changed)
