import importlib.util
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location("bench",Path(__file__).resolve().parents[1]/"benchmarks/run.py")
bench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bench)

class BenchmarkTests(unittest.TestCase):
    def test_splits(self):
        self.assertEqual(len(bench.select("development")),16)
        self.assertEqual(len(bench.select("holdout")),8)
        self.assertFalse({c["id"] for c in bench.select("development")} & {c["id"] for c in bench.select("holdout")})
    def test_no_answer_fields_in_export(self):
        for arm in bench.ARMS:
            rows = bench.export(arm,"development")
            self.assertTrue(all(set(row)=={"id","prompt"} for row in rows))
        self.assertNotEqual(bench.export("raw","development"),bench.export("scoped","development"))
    def test_score_and_coverage(self):
        responses=[{"id":c["id"],"answer":c["answer"],"input_tokens":100} for c in bench.select("holdout")]
        report=bench.score("raw","holdout",responses)
        self.assertEqual(report["correct"],8)
        self.assertEqual(report["metrics"]["input_tokens"]["mean"],100)
        self.assertFalse(report["official_score"])
        self.assertTrue(all(x["total"]>0 for x in report["by_grade_phase"].values()))
        responses[0]["answer"]="wrong"
        self.assertEqual(bench.score("raw","holdout",responses)["correct"],7)
    def test_bad_inputs(self):
        rows=[{"id":c["id"],"answer":c["answer"]} for c in bench.select("holdout")]
        for bad in (rows[:-1],rows+[rows[0]],rows+[{"id":"X","answer":"X"}]):
            with self.assertRaises(ValueError):
                bench.score("raw","holdout",bad)

if __name__=="__main__":
    unittest.main()
