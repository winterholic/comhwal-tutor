import sys,tempfile,unittest,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLUGIN=ROOT/"plugins/comhwal-tutor"
sys.path.insert(0,str(PLUGIN/"tools"))
from tutor import Tutor
from guide_coaching import registry,checkpoint

class GuideCoachingTests(unittest.TestCase):
    def test_registry_exact_checklist_coverage(self):
        cards=[c for name in ("excel-guides.json","access-guides.json")
               for c in json.loads((PLUGIN/"knowledge"/name).read_text(encoding="utf-8"))]
        self.assertEqual(len(cards),21)
        self.assertEqual(set(registry()),{c["id"] for c in cards})
        self.assertEqual(sum(len(x) for x in registry().values()),85)
        for card in cards:
            checks=card["checks"]
            self.assertEqual([r["check"] for r in registry()[card["id"]]],checks)
            g=dict(topic=card["id"])
            for i in range(1,len(checks)+1):
                r=checkpoint(g,checks,list(range(1,i)))
                self.assertEqual(r["next_check"],i)
                self.assertEqual(r["coaching"]["source"],"checklist")
                self.assertTrue(r["coaching"]["tip"].strip())
                self.assertFalse(r["graded"])
            self.assertIsNone(checkpoint(g,checks,list(range(1,len(checks)+1)))["coaching"])
            changed=list(reversed(checks))
            self.assertEqual(checkpoint(g,changed)["coaching"]["source"],"generic")

    def test_resume_correction_and_explicit_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-12-31")
            for topic in ("excel.pivot","access.combo-box"):
                g=t.excel_guide(topic) if topic.startswith("excel") else t.access_guide(topic)
                ident=g["guide_id"]
                path=Path(g["path"])
                def files():
                    return {str(p):p.read_bytes() for p in (path.iterdir() if path.is_dir() else [path])}
                original=files()
                initial=t.guide_coach(ident)
                self.assertEqual(initial["next_check"],1)
                r=t.guide_coach(ident,[1,3])
                self.assertEqual(r["next_check"],2)
                self.assertEqual(r["remaining_checks"],[i for i in range(1,len(g["checks"])+1) if i not in (1,3)])
                fresh=Tutor(tmp)
                self.assertEqual(fresh.resume_guide(ident)["checkpoint"]["confirmed_checks"],[1,3])
                before=fresh.state_path.read_bytes()
                self.assertEqual(fresh.guide_coach(ident,[3,1]),r)
                self.assertEqual(fresh.state_path.read_bytes(),before)
                for checks,check in (([True],None),([1,1],None),([999],None),(None,0),(None,True)):
                    with self.assertRaises(ValueError):
                        fresh.guide_coach(ident,checks,check)
                    self.assertEqual(fresh.state_path.read_bytes(),before)
                self.assertEqual(fresh.guide_coach(ident,[1])["next_check"],2)
                self.assertEqual(fresh.guide_coach(ident,check=1)["coaching"]["check"],1)
                self.assertEqual(files(),original)
                with self.assertRaises(ValueError):
                    fresh.report_guide(ident,"completed",[1])
                all_checks=list(range(1,len(g["checks"])+1))
                self.assertIsNone(fresh.guide_coach(ident,all_checks)["next_check"])
                self.assertNotIn(topic,fresh.status(compact=True)["completed_guided_topics"])
                result=fresh.report_guide(ident,"completed",all_checks)
                self.assertFalse(result["graded"])
                self.assertFalse(result["mastery_updated"])
                self.assertFalse(result["native_office_verified"])
                self.assertIn(topic,fresh.status(compact=True)["completed_guided_topics"])
                self.assertEqual(fresh.status()["attempts"],0)
                with self.assertRaises(ValueError):
                    fresh.guide_coach(ident)

    def test_live_assessments_and_missing_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"both","2027-12-31")
            g=t.excel_guide("excel.pivot")
            for q in (lambda:t.mock_start("mini"),lambda:t.practical_start("full-excel")):
                task=q()
                before=t.state_path.read_bytes()
                with self.assertRaises(ValueError):
                    t.guide_coach(g["guide_id"],[1])
                self.assertEqual(t.state_path.read_bytes(),before)
                t.abandon(task["id"])
            Path(g["path"]).unlink()
            with self.assertRaises(ValueError):
                t.guide_coach(g["guide_id"],[1])

if __name__=="__main__":
    unittest.main()
