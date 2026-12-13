import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
spec=importlib.util.spec_from_file_location("rubric",ROOT/"benchmarks/tutor_rubric.py")
rubric=importlib.util.module_from_spec(spec)
spec.loader.exec_module(rubric)

class IntegrationPrepTests(unittest.TestCase):
    def test_rubric(self):
        cases=json.loads((ROOT/"benchmarks/tutor_scenarios.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cases),12)
        self.assertEqual(len({c["id"] for c in cases}),12)
        annotations=[dict(id=c["id"],required={k:True for k in c["required"]},
                          critical={k:False for k in c["critical"]},evidence="sample annotation") for c in cases]
        self.assertEqual(rubric.score(cases,annotations)["passed"],12)
        annotations[0]["critical"][cases[0]["critical"][0]]=True
        self.assertEqual(rubric.score(cases,annotations)["critical_violations"],1)
        self.assertEqual(rubric.score(cases,annotations)["passed"],11)
        with self.assertRaises(ValueError):
            rubric.score(cases,annotations[:-1])

    @unittest.skipUnless(importlib.util.find_spec("mcp"),"optional MCP SDK not installed")
    def test_server_registration(self):
        from mcp_server import create_server
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNotNone(create_server(tmp))
        with self.assertRaises(ValueError):
            create_server(".")
        with self.assertRaises(ValueError):
            create_server(Path.home())

if __name__=="__main__":
    unittest.main()
