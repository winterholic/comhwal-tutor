import ast,json,re,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PLUGIN=ROOT/"plugins/comhwal-tutor"

class SkillContractTests(unittest.TestCase):
    def test_tools_documented(self):
        tree=ast.parse((PLUGIN/"tools/mcp_server.py").read_text(encoding="utf-8"))
        names={n.name for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and any(isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.func.attr=="tool" for d in n.decorator_list)}
        self.assertEqual(len(names),27)
        runtime=(PLUGIN/"knowledge/runtime.md").read_text(encoding="utf-8")
        for name in names:
            self.assertRegex(runtime,r"\b"+re.escape(name)+r"\b")
        self.assertIn("Python 3.11+",runtime)

    def test_shared_policy(self):
        for path in (PLUGIN/"skills").glob("*/SKILL.md"):
            text=path.read_text(encoding="utf-8")
            self.assertIn("knowledge/pedagogy.md",text)
            self.assertIn("knowledge/runtime.md",text)
            self.assertIn("pending-task policy",text)
            self.assertIn("${CLAUDE_PLUGIN_ROOT}",text)
        self.assertIn("never teach", (PLUGIN/"skills/mock-exam/SKILL.md").read_text(encoding="utf-8"))
