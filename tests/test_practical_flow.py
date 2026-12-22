import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"benchmarks"))
from practical_flow import run,LIMIT

class PracticalFlowTests(unittest.TestCase):
    def test_complete_first_pass(self):
        for name in ("grade2-practical","grade1-practical","grade1-both"):
            with self.subTest(name=name):
                r=run(name)
                print("practical-flow:",r)
                self.assertTrue(r["rest"],r)
                self.assertLess(r["actions"],LIMIT,r)
                self.assertEqual(r["final_reason"],"sample-review-not-due",r)
                for key in ("unvisited_practical","unfinished_structural","unfinished_portable",
                            "unfinished_guides","missing_theory_targets","paused_topics"):
                    self.assertEqual(r[key],[],r)
                self.assertEqual(r["family_independent"],r["family_total"],r)
                self.assertEqual(r["family_total"],68 if r["grade"]==1 else 46,r)
                self.assertFalse(r["official_readiness"])
                self.assertFalse(r["native_office_verified"])
                self.assertEqual(r["practical_topics"],41 if r["grade"]==1 else 24)
                if name=="grade1-both":
                    self.assertGreater(r["action_counts"].get("quiz",0),0)
                if r["grade"]==1:
                    self.assertEqual(r["action_counts"].get("access-practice",0),9)
                    self.assertEqual(r["portable_variant_independent"],9)
                else:
                    self.assertNotIn("access-practice",r["action_counts"])

    def test_persistent_prerequisite_is_not_falsely_completed(self):
        r=run("persistent-reference")
        print("practical-flow:",r)
        self.assertTrue(r["rest"],r)
        self.assertLess(r["actions"],LIMIT,r)
        self.assertEqual(r["final_reason"],"practical-retry-paused",r)
        self.assertEqual(r["failed_attempts"],{"excel.references":3},r)
        self.assertIn("excel.references",r["paused_topics"])
        self.assertIn("excel.references",r["unfinished_structural"])
        self.assertIn("excel.functions",r["unvisited_practical"])
        self.assertIn("excel.functions",r["blocked_topics"])
        self.assertNotIn("excel.chart",r["unvisited_practical"])
        self.assertNotIn("excel.presentation-advanced",r["unvisited_practical"])
        self.assertLessEqual(len(r["unvisited_practical"]),9)
        self.assertGreater(r["visited_practical"],1,r)
        self.assertFalse(r["official_readiness"])

if __name__=="__main__":
    unittest.main()
