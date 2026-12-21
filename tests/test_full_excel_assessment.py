import sys,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor
import practical_exam as pe
import excel_practice as xp
import mock_exam as me


class FullExcelAssessmentTests(unittest.TestCase):
    def test_duration_blueprint_and_private_rubrics(self):
        at=datetime(2026,12,21,12,tzinfo=timezone.utc)
        for grade,total,minutes in ((1,9,45),(2,8,40)):
            with self.subTest(grade=grade),tempfile.TemporaryDirectory() as tmp,patch.object(me,"now",return_value=at):
                t=Tutor(tmp)
                t.init(grade,"practical","2027-01-01")
                q=t.practical_start("full-excel")
                self.assertEqual(q["planned_minutes"],minutes)
                self.assertEqual(q["remaining_seconds"],minutes*60)
                self.assertEqual(len(q["items"]),total)
                self.assertEqual({i["section"] for i in q["items"]},{"basic","calculation","analysis","chart"})
                self.assertFalse(q["official_score"])
                self.assertFalse(q["native_office_verified"])
                self.assertIn("no-access-assessment",q["limitations"])
                self.assertEqual(len({i["path"] for i in q["items"]}),total)
                for i in q["items"]:
                    self.assertNotIn("checks",i)
                    self.assertNotIn("inputs",i)
                    self.assertNotIn("seed",i)
                    self.assertNotIn("verdict",i)
                self.assertEqual(Tutor(tmp).status()["pending"],q)
                for item,visible in zip(t.read()["pending"]["items"],q["items"]):
                    p=Path(visible["path"])
                    rubric=xp.build(item["topic"],item["variant"],item["seed"],p,solved=True)
                    self.assertEqual(rubric["inputs"],item["inputs"])
                    self.assertEqual(rubric["checks"],item["checks"])
                    result=t.practical_submit(q["id"],visible["number"])
                    self.assertNotIn("verdict",result["items"][visible["number"]-1])
                result=t.practical_finish(q["id"])
                self.assertEqual(result["counts"]["pass"],total)
                self.assertEqual(sum(s["pass_count"] for s in result["sections"].values()),total)
                self.assertFalse(result["mastery_updated"])
                self.assertEqual(t.status()["attempts"],0)

    def test_section_verdict_and_expiry(self):
        at=datetime(2026,12,21,12,tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"practical","2027-01-01")
            with patch.object(me,"now",return_value=at):
                q=t.practical_start("full-excel")
                t.practical_submit(q["id"],1)
                Path(q["items"][1]["path"]).unlink()
                t.practical_submit(q["id"],2)
                self.assertNotIn("sections",t.status()["pending"])
            with patch.object(me,"now",return_value=at+timedelta(minutes=40)):
                with self.assertRaises(ValueError):
                    t.practical_submit(q["id"],3)
                r=t.practical_finish(q["id"])
                self.assertEqual(r["sections"]["basic"]["fail"],1)
                self.assertEqual(r["sections"]["basic"]["unverified"],1)
                self.assertEqual(r["counts"]["unsubmitted"],6)
                self.assertEqual(t.learning_report()["practical_assessments"][-1]["mode"],"full-excel")
                self.assertEqual(t.assessment_review(q["id"])["items"][0]["section"],"basic")

    def test_invalid_mode_and_legacy_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            before=t.state_path.read_bytes()
            with self.assertRaises(ValueError):
                t.practical_start("invalid")
            self.assertEqual(before,t.state_path.read_bytes())
            q=t.practical_start()
            self.assertEqual(len(q["items"]),6)
            self.assertNotIn("sections",q)
            self.assertNotIn("mode",q)


if __name__=="__main__":
    unittest.main()
