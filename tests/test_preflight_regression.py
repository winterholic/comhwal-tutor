import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,save_json
from concept_progress import summarize,focus
from learning_plan import recommend

class PreflightRegressionTests(unittest.TestCase):
    def test_access_guided_progression_without_mastery(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            # Isolate the Access curriculum: all automatic Excel samples mastered.
            s=t.read()
            for topic in t.status()["available_practice"]:
                s["progress"][topic]={"mastered":True,"due":"2029-01-01"}
            for topic in ("excel.pivot","excel.macro","excel.vba"):
                s.setdefault("guides",{})[topic]={"topic":topic,"outcome":"completed"}
            # This fixture intentionally isolates Access; seed independent sample
            # coverage for managed Excel families as well as topic-level flags.
            from practical_skills import cards
            s["attempts"].extend(dict(item=f'{c["topic"]}-{c["variant"]}',topic=c["topic"],passed=True,hints=0,evidence="limited-workbook-structure",day="2026-12-13") for c in cards())
            save_json(t.state_path,s)
            self.assertEqual(t.next_activity()["topic"],"access.table")
            g=t.access_guide("access.table")
            fresh=Tutor(tmp)
            self.assertEqual(fresh.next_activity()["action"],"resume-guide")
            self.assertEqual(fresh.next_activity()["guide_id"],g["guide_id"])
            before=fresh.state_path.read_bytes()
            resumed=fresh.resume_guide(g["guide_id"])
            self.assertEqual(resumed["path"],g["path"])
            self.assertEqual(resumed["checks"],g["checks"])
            self.assertEqual(before,fresh.state_path.read_bytes())
            fresh.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
            self.assertEqual(fresh.next_activity()["action"],"access-practice")
            q=fresh.access_practice()
            sql="SELECT Students.StudentID,StudentName,Score FROM Students INNER JOIN Scores ON Students.StudentID=Scores.StudentID WHERE Score>=70 ORDER BY Students.StudentID"
            self.assertTrue(fresh.submit_access_sql(q["id"],sql,0)["passed"])
            self.assertEqual(fresh.next_activity()["topic"],"access.form")
            for topic in ("access.form","access.report"):
                g=fresh.access_guide(topic)
                fresh.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
            self.assertEqual(fresh.next_activity()["topic"],"access.integrated")
            q=fresh.access_practice("access.integrated")
            sql="SELECT ClassCode,COUNT(*),COUNT(Scores.Score) FROM Students LEFT JOIN Scores ON Students.StudentID=Scores.StudentID GROUP BY ClassCode ORDER BY ClassCode"
            self.assertTrue(fresh.submit_access_sql(q["id"],sql,0)["passed"])
            # Newly added native-only guides must be offered before rest.
            for topic in ("excel.goal-seek","excel.scenario","access.parameter-query","access.crosstab-query","access.action-query","excel.subtotal","excel.consolidation","excel.data-table","excel.worksheet","excel.array-formulas","access.field-properties","access.subform","access.combo-box","access.search-form","access.event-procedure"):
                self.assertEqual(fresh.next_activity()["topic"],topic)
                g=fresh.access_guide(topic) if topic.startswith("access.") else fresh.excel_guide(topic)
                fresh.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
            # One SQL pass enables guides, but does not finish the distinct SQL bank.
            sys.path.insert(0,str(ROOT/"benchmarks"))
            from practical_flow import SQL
            for _ in range(7):
                r=fresh.next_activity()
                self.assertEqual(r["reason"],"portable-subskill-practice")
                q=fresh.access_practice(r["topic"])
                n=fresh.read()["pending"]["variant"]
                self.assertEqual(n,r["suggested_variant"])
                self.assertTrue(fresh.submit_access_sql(q["id"],SQL[n],0)["passed"])
            self.assertEqual(fresh.next_activity()["action"],"rest")
            self.assertFalse(fresh.next_activity()["official_completion"])
            self.assertFalse(any(x["sample_mastered"] for x in fresh.learning_report()["topics"] if x["topic"].startswith("access.")))

    def test_guide_resume_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            g=t.excel_guide("excel.pivot")
            q=t.mock_start("mini")
            with self.assertRaises(ValueError):
                t.resume_guide(g["guide_id"])
            t.abandon(q["id"])
            for invalid in ("../state","fake"):
                with self.assertRaises(ValueError):
                    t.resume_guide(invalid)
            Path(g["path"]).unlink()
            with self.assertRaises(ValueError):
                t.resume_guide(g["guide_id"])

    def test_old_mistakes_do_not_permanently_dominate(self):
        bank=[{"id":"a","concept":"c"},{"id":"b","concept":"c"},{"id":"d","concept":"d"}]
        cards=[{"id":c,"topic":"t","title":c} for c in ("c","d")]
        def attempt(i,passed,hints=0):
            return dict(item=i,evidence="original-quiz-key",passed=passed,hints=hints)
        state={"attempts":[attempt("a",False),attempt("b",True),attempt("a",True)],
               "mock_history":[{"concept_evidence":[{"concept":"c","passed":False,"unanswered":False}]}]}
        r=summarize(state,bank,cards,{"t"})
        self.assertEqual(focus(r,"t"),"d")
        self.assertFalse(r[0]["needs_review"])
        state["attempts"].append(attempt("d",True))
        self.assertIsNone(focus(summarize(state,bank,cards,{"t"}),"t"))
        state["attempts"].append(attempt("a",True,1))
        self.assertEqual(focus(summarize(state,bank,cards,{"t"}),"t"),"c")

    def test_subject_sample_mastery_does_not_skip_concepts(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            s=t.read()
            for topic in t.status()["available_quiz"]:
                s["progress"][topic]={"mastered":True,"due":"2029-01-01"}
            s["mock_history"]=[{"id":"baseline","kind":"pilot-pre-theory-diagnostic",
                                "concept_evidence":[{"concept":r["id"],"passed":True,"unanswered":False}
                                                    for r in t.concept_status()]}]
            save_json(t.state_path,s)
            before=t.state_path.read_bytes()
            r=t.next_activity()
            self.assertEqual(r["action"],"quiz")
            self.assertEqual(r["reason"],"unpracticed-concept")
            self.assertIn(r["suggested_concept"],{c["id"] for c in t.concept_status()})
            self.assertEqual(before,t.state_path.read_bytes())
            q=t.quiz(r["topic"],r["suggested_concept"])
            t.submit_quiz(q["id"],1,0)
            next_r=t.next_activity()
            self.assertNotEqual(next_r.get("suggested_concept"),r["suggested_concept"])
