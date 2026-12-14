import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
PLUGIN=ROOT/"plugins/comhwal-tutor"
sys.path.insert(0,str(PLUGIN/"tools"))
from tutor import Tutor
from learning_plan import recommend


class PromptBudgetTests(unittest.TestCase):
    def test_entry_budget(self):
        # Measure normalized prompt text, not Windows checkout CRLF overhead.
        def size(path):
            return len(path.read_text(encoding="utf-8").encode("utf-8"))
        core=sum(size(PLUGIN/"knowledge"/name) for name in ("runtime.md","pedagogy.md"))
        reference=size(PLUGIN/"knowledge/runtime-reference.md")
        for skill in (PLUGIN/"skills").glob("*/SKILL.md"):
            self.assertLess(core+size(skill),7000)
            self.assertLess(core+size(skill)+reference,11000)

    def test_single_snapshot_recommendation_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"both","2027-01-01")
            before=t.state_path.read_bytes()
            expected=t.next_activity()
            with patch.object(t,"read",wraps=t.read) as read:
                self.assertEqual(t.next_activity(),expected)
                self.assertEqual(read.call_count,1)
            self.assertEqual(t.state_path.read_bytes(),before)
            q=t.quiz("computer.general")
            with patch.object(t,"read",wraps=t.read) as read:
                self.assertEqual(t.next_activity()["pending"],q)
                self.assertEqual(read.call_count,1)

    def test_lesson_and_auto_quiz_single_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(2,"theory","2027-01-01")
            with patch.object(t,"read",wraps=t.read) as read:
                self.assertEqual(t.lesson("excel.reference")["id"],"excel.reference")
                self.assertEqual(read.call_count,1)
            with patch.object(t,"read",wraps=t.read) as read:
                q=t.quiz("excel.theory","excel.reference","auto")
                self.assertEqual(q["difficulty"],"basic")
                self.assertEqual(read.call_count,1)


if __name__=="__main__":
    unittest.main()
