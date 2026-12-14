import csv
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
import access_lab as al
from tutor import Tutor


def rows(folder,name):
    with (folder/(name+".csv")).open(encoding="utf-8-sig",newline="") as handle:
        return list(csv.DictReader(handle))


class AccessObjectGuideTests(unittest.TestCase):
    def test_original_fixtures(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"practical","2027-01-01")
            for topic in al.GUIDED_OBJECT_TOPICS:
                with self.subTest(topic=topic):
                    g=t.access_guide(topic)
                    p=Path(g["path"])
                    self.assertEqual({x.suffix for x in p.iterdir()},{".csv",".txt"})
                    self.assertFalse(g["graded"])
                    self.assertFalse(g["native_access_verified"])
                    self.assertNotIn(topic,t.status()["available_access_sql"])
                    self.assertEqual(Tutor(tmp).resume_guide(g["guide_id"])["checks"],g["checks"])
                    if topic=="access.field-properties":
                        data=rows(p,"FieldPractice")
                        self.assertEqual([r["MemberCode"] for r in data],["001234","002345","003456"])
                        self.assertEqual([int(r["Score"]) for r in data],[0,100,70])
                    elif topic=="access.subform":
                        parents=rows(p,"Students")
                        children=rows(p,"Results")
                        self.assertEqual([sum(c["StudentID"]==r["StudentID"] for c in children) for r in parents],[2,1,0])
                        self.assertEqual(len({r["ResultID"] for r in children}),3)
                    elif topic=="access.combo-box":
                        labels={r["ClassCode"]:r["ClassName"] for r in rows(p,"Classes")}
                        self.assertEqual([labels[r["ClassCode"]] for r in rows(p,"Members")],["기초반","응용반","심화반"])
                    else:
                        data=rows(p,"Students")
                        self.assertEqual([[r["StudentID"] for r in data if r["ClassCode"]==group] for group in ("A","B","Z")],[["1","3"],["2"],[]])
                    report=t.report_guide(g["guide_id"],"completed",list(range(1,len(g["checks"])+1)))
                    self.assertFalse(report["mastery_updated"])
            self.assertEqual(t.status()["attempts"],0)
            self.assertTrue(all(not r["sample_mastered"] for r in t.learning_report()["topics"]))

    def test_grade_and_pending_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            for topic in al.GUIDED_OBJECT_TOPICS:
                with self.assertRaises(ValueError):
                    t.access_guide(topic)
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-01-01")
            q=t.mock_start("mini")
            before=t.state_path.read_bytes()
            for topic in al.GUIDED_OBJECT_TOPICS:
                with self.assertRaises(ValueError):
                    t.access_guide(topic)
            self.assertEqual(before,t.state_path.read_bytes())
            self.assertEqual(t.status()["pending"]["id"],q["id"])


if __name__=="__main__":
    unittest.main()
