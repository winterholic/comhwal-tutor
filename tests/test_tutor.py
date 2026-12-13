import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/comhwal-tutor/tools"))
from tutor import Tutor, edition_for

class TutorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.t = Tutor(self.tmp.name)
        self.t.init(2, "both", "2027-01-01")

    def test_edition_boundary(self):
        self.assertEqual(edition_for("2026-12-31"), "2024-2026")
        self.assertEqual(edition_for("2027-01-01"), "2027-2029")
        with self.assertRaises(ValueError):
            edition_for("2030-01-01")

    def test_grade_filter(self):
        with self.assertRaises(ValueError):
            self.t.quiz("access.theory")
        self.assertFalse(any(x["id"].startswith("access.") for x in self.t.status()["topics"]))

    def test_grade_one_access(self):
        other = Tutor(Path(self.tmp.name) / "other")
        other.init(1, "theory", "2027-01-01")
        q = other.quiz("access.theory")
        self.assertTrue(other.submit_quiz(q["id"], 1, 0)["passed"])

    def test_quiz_persistence_and_mastery(self):
        q = self.t.quiz("computer.general")
        self.assertNotIn("answer", q)
        with self.assertRaises(ValueError):
            self.t.quiz("computer.general")
        with self.assertRaises(ValueError):
            self.t.submit_quiz("bad-id", 2, 0)
        fresh = Tutor(self.tmp.name)
        self.assertEqual(fresh.status()["pending"]["id"], q["id"])
        self.assertFalse(fresh.submit_quiz(q["id"], 2, 0)["progress"]["mastered"])
        q = fresh.quiz("computer.general")
        self.assertTrue(fresh.submit_quiz(q["id"], 3, 0)["progress"]["mastered"])
        q = fresh.quiz("computer.general")
        r = fresh.submit_quiz(q["id"], 2, 0)
        self.assertEqual(len(r["progress"]["streak_items"]), 2)
        q = fresh.quiz("computer.general")
        self.assertFalse(fresh.submit_quiz(q["id"], 1, 0)["progress"]["mastered"])

    def test_hinted_and_duplicate(self):
        q = self.t.quiz("computer.general")
        self.t.submit_quiz(q["id"], 2, 1)
        q = self.t.quiz("computer.general")
        self.t.submit_quiz(q["id"], 3, 1)
        q = self.t.quiz("computer.general")
        self.t.submit_quiz(q["id"], 2, 0)
        q = self.t.quiz("computer.general")
        self.assertFalse(self.t.submit_quiz(q["id"], 2, 0)["progress"]["mastered"])
        q = self.t.quiz("computer.general")
        self.t.submit_quiz(q["id"], 2, 0)
        q = self.t.quiz("computer.general")
        self.assertTrue(self.t.submit_quiz(q["id"], 3, 0)["progress"]["mastered"])

    def test_excel_structure(self):
        from openpyxl import load_workbook
        q = self.t.practice("excel.references")
        self.assertNotIn("formulas", q)
        path = Path(q["path"])
        wb = load_workbook(path)
        for row in range(2, 5):
            wb.active[f"D{row}"] = f"=C{row}*B{row}"
        wb.save(path)
        wb.close()
        self.assertTrue(self.t.submit_excel(q["id"], 0)["passed"])
        q = self.t.practice("excel.references")
        wb = load_workbook(q["path"])
        for row in range(2, 5):
            wb.active[f"D{row}"] = f"=B{row}*C{row}*(1-$F$2)"
        wb.save(q["path"])
        wb.close()
        self.assertTrue(self.t.submit_excel(q["id"], 0)["progress"]["mastered"])

    def test_excel_reject_changed_input(self):
        from openpyxl import load_workbook
        q = self.t.practice("excel.references")
        wb = load_workbook(q["path"])
        wb.active["B2"] = 999
        wb.save(q["path"])
        wb.close()
        with self.assertRaises(ValueError):
            self.t.submit_excel(q["id"], 0)
        self.assertEqual(self.t.status()["attempts"], 0)
        self.assertEqual(self.t.status()["pending"]["id"], q["id"])

    def test_abandon(self):
        q = self.t.quiz("computer.general")
        self.t.abandon(q["id"])
        self.assertIsNone(self.t.status()["pending"])
        self.assertEqual(self.t.status()["attempts"], 0)

    def test_path_boundary(self):
        with self.assertRaises(ValueError):
            self.t.inside("../outside")

    def test_manifest_and_skills(self):
        plugin = ROOT / "plugins/comhwal-tutor"
        manifest = json.loads((plugin / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], "comhwal-tutor")
        self.assertEqual(len(list((plugin / "skills").glob("*/SKILL.md"))), 6)
        market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertTrue((ROOT / market["plugins"][0]["source"]).is_dir())

if __name__ == "__main__":
    unittest.main()
