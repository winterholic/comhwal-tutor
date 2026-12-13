import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"plugins/comhwal-tutor/tools"))
from tutor import Tutor,load_json,edition_items

class EditionScopeTests(unittest.TestCase):
    def test_edition_specific_concepts_and_quizzes(self):
        with tempfile.TemporaryDirectory() as tmp:
            for grade in (1,2):
                for year in (2026,2027):
                    t=Tutor(Path(tmp)/f"{grade}-{year}")
                    t.init(grade,"theory",f"{year}-12-31")
                    ids={c["id"] for c in t.concept_status()}
                    self.assertEqual("computer.ai" in ids,year==2027)
                    self.assertEqual("computer.ai-ethics" in ids,year==2027)
                    if year==2026:
                        with self.assertRaises(ValueError):
                            t.lesson("computer.ai")
                        with self.assertRaises(ValueError):
                            t.quiz("computer.general","computer.ai")
                    else:
                        self.assertEqual(t.lesson("computer.ai")["scope_status"],"provisional-secondary-source")
                        self.assertEqual(t.quiz("computer.general","computer.ai")["topic"],"computer.general")

    def test_old_edition_mock_never_contains_new_ai_items(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Tutor(tmp)
            t.init(1,"theory","2026-12-31")
            task=t.mock_start("extended")
            self.assertEqual(task["total"],60)
            self.assertFalse(any((q.get("concept") or "").startswith("computer.ai") for q in t.read()["pending"]["items"]))

    def test_scope_registry(self):
        data=load_json(ROOT/"plugins/comhwal-tutor/knowledge/scope-register.json")
        self.assertFalse(data["official_mapping_complete"])
        self.assertEqual(len(data["candidate_areas"]),8)
