import sys,tempfile,unittest
from pathlib import Path
from datetime import date
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
from context_view import session_summary

class SessionSummaryTests(unittest.TestCase):
    def test_dates_and_activity_are_bounded(self):
        attempts=[]
        for day,evidence in (("2027-01-01","original-quiz-key"),("2027-01-02","original-quiz-key"),
                             ("2027-01-08","original-quiz-key"),("2027-01-08","limited-workbook-structure"),
                             ("2027-01-09","portable-common-sql"),("bad","original-quiz-key"),
                             (None,"original-quiz-key"),("2027-01-08","unsupported-sql")):
            attempts.append(dict(topic="t",evidence=evidence,day=day))
        state=dict(attempts=attempts,pending=None,guides={"a":dict(topic="t",outcome="completed",day="2027-01-02"),
                     "b":dict(topic="t",issued="2027-01-08")})
        r=session_summary(state,"2027-01-08",{"t"})
        self.assertEqual(r["recent_7_days"],dict(from_day="2027-01-02",to_day="2027-01-08",active_days=2,
            theory=2,excel=1,portable_sql=0,guided_reports=1))
        self.assertEqual(r["days_since_recorded_study"],0)
        self.assertFalse(r["actual_minutes_measured"])

    def test_resume_keeps_existing_question_and_report_evidence(self):
        with tempfile.TemporaryDirectory() as tmp,patch("tutor.today",return_value=date(2027,1,1)) as clock:
            t=Tutor(tmp)
            t.init(2,"theory","2027-03-01")
            q=t.quiz("computer.general","computer.binary","basic")
            t.submit_quiz(q["id"],t.read()["pending"]["answer"],0)
            q=t.quiz("computer.general","computer.binary","applied")
            clock.return_value=date(2027,1,10)
            fresh=Tutor(tmp)
            before=fresh.state_path.read_bytes()
            status=fresh.status(compact=True)
            self.assertEqual(status["study_activity"]["days_since_recorded_study"],9)
            self.assertEqual(status["study_activity"]["recent_7_days"]["active_days"],0)
            self.assertEqual(status["study_activity"]["continuation"]["action"],"resume-pending")
            self.assertEqual(status["pending"],q)
            self.assertEqual(fresh.next_activity()["pending"],q)
            r=fresh.learning_report()
            self.assertEqual(r["theory_concepts"]["independent_basic"],1)
            self.assertEqual(r["theory_concepts"]["independent_applied"],0)
            self.assertEqual(r["theory_concepts"]["overdue"],1)
            self.assertFalse(r["official_readiness"])
            self.assertEqual(fresh.state_path.read_bytes(),before)

    def test_assessment_history_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-03-01")
            for start in (lambda:t.mock_start("mini"),lambda:t.practical_start("sample")):
                q=start()
                before=t.state_path.read_bytes()
                self.assertEqual(t.status(compact=True)["study_activity"]["continuation"]["action"],"resume-pending")
                with self.assertRaises(ValueError):
                    t.learning_report()
                self.assertEqual(t.state_path.read_bytes(),before)
                t.abandon(q["id"])
