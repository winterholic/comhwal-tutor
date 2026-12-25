"""Previously uncovered original items: each independent oracle detects a wrong key."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))
from answer_oracles import expected_answers, verify_answers
from bank_audit import run, load

ADDITIONAL_IDS = frozenset("""
applied-09 reasoning-09 coverage-06 coverage-33 transfer-33
expansion-11-3 expansion-11-4 expansion-17-2 expansion-17-3 expansion-17-4
contrast-17 coverage-39 transfer-39 expansion-18-3 transfer-40
contrast-22 contrast-23 transfer-45 expansion-22-4 expansion-23-3
reasoning-17 applied-17 transfer-11 detail-13-3 expansion-26-4 detail-14-3 detail-14-4
reasoning-05 coverage-31 transfer-05 transfer-31 expansion-09-3 detail-06-4
computer-06 computer-15 excel-13
""".split())


class AdditionalAnswerOracleTests(unittest.TestCase):
    def test_previously_unchecked_objective_items_are_calculated(self):
        expected = expected_answers()
        self.assertEqual(ADDITIONAL_IDS - set(expected), set())
        self.assertEqual(len(ADDITIONAL_IDS), 36)
        self.assertEqual(len(expected), 136 + len(ADDITIONAL_IDS))
        result = run()
        self.assertEqual(result["total"], 552)
        self.assertEqual(result["calculated_answer_checks"], len(expected))
        self.assertFalse(result["official_scope_verified"])
        self.assertFalse(result["semantic_certification"])

    def test_all_new_oracles_reject_wrong_choice_and_ignore_position(self):
        from bank_audit import load
        rows = [q for name in run()["bank_counts"] for q in load(name)]
        by_id = {q["id"]: q for q in rows}
        self.assertTrue(ADDITIONAL_IDS <= set(by_id))
        for ident in sorted(ADDITIONAL_IDS):
            with self.subTest(item=ident):
                changed = copy.deepcopy(rows)
                item = next(q for q in changed if q["id"] == ident)
                item["answer"] = item["answer"] % 4 + 1
                with self.assertRaisesRegex(ValueError, "Calculated answer mismatch: " + ident + "$"):
                    verify_answers(changed)
                # Move the correct answer to a different choice position. An
                # independent calculation should not depend on the old index.
                item["choices"] = by_id[ident]["choices"][1:] + by_id[ident]["choices"][:1]
                item["answer"] = (by_id[ident]["answer"] - 2) % 4 + 1
                self.assertEqual(verify_answers(changed), len(expected_answers()))
