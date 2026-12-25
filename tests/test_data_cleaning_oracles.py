"""Independent portable data-cleaning result and source-integrity oracles.

Reconstruct expected outputs from learner-visible cells, not private rubric
answers or solved generator data. No Office execution/scoring is claimed.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/comhwal-tutor/tools"))
import excel_practice as xp
from tutor import Tutor

TOPIC = "excel.data-cleaning"
# P4 has an inclusive OR overlap at 90 (5), maximum 99 (20),
# lower 71 (31), and an ordinary value above 90 (42).
SEEDS = (5, 20, 31, 42)


def read_grid(ws, ref):
    return [tuple(c.value for c in row) for row in ws[ref]]


def expected_grid(ws, variant, strict_or=False):
    """Evaluate just the specified classroom filters/transforms independently."""
    if variant in (1, 2):
        source = read_grid(ws, "A1:C7")
        criteria = read_grid(ws, "E1:F2" if variant == 1 else "E1:F3")
        assert source[0] == ("ID", "지역", "매출")
        assert criteria == ([("지역", "매출"), ("서울", ">=70")] if variant == 1 else
                            [("지역", "매출"), ("서울", None), (None, ">=90")])
        columns = [source[0].index(header) for header in criteria[0]]

        def matches(row, criterion):
            for column, value in zip(columns, criterion):
                if value is None:
                    continue
                if isinstance(value, str) and value.startswith(">="):
                    threshold = int(value[2:])
                    if strict_or and variant == 2:
                        if not row[column] > threshold:
                            return False
                    elif not row[column] >= threshold:
                        return False
                elif row[column] != value:
                    return False
            return True

        # Criteria rows are alternatives; conditions within one row intersect.
        # Preserve each matching source row once, in source order.
        out = [source[0]]
        out.extend(row for row in source[1:] if any(matches(row, c) for c in criteria[1:]))
        return "H1:J7", out + [(None, None, None)] * (7 - len(out))
    if variant == 3:
        out = []
        assert read_grid(ws, "C1:E1") == [("분류", "번호", "등급")]
        for (code,) in read_grid(ws, "A2:A6"):
            a, sep, rest = code.partition("-")
            number, sep2, suffix = rest.partition("-")
            assert sep and sep2 and number.isdecimal() and "-" not in suffix
            out.append((a, int(number, 10), suffix))
        return "C2:E6", out
    if variant == 4:
        source = read_grid(ws, "A1:C7")
        assert source[0] == ("코드", "상품", "수량")
        first = {}
        for row in source[1:]:
            first.setdefault(row[0], row)
        out = [source[0], *first.values()]
        return "E1:G7", out + [(None, None, None)] * (7 - len(out))
    raise AssertionError("unsupported fixture variant")


def write_grid(ws, ref, values):
    for target, row in zip(ws[ref], values):
        for cell, value in zip(target, row):
            cell.value = value


def fill_independently(path, variant, strict_or=False):
    wb = load_workbook(path)
    try:
        ref, expected = expected_grid(wb["실습"], variant, strict_or)
        write_grid(wb["실습"], ref, expected)
        wb.save(path)
        return ref, expected
    finally:
        wb.close()


class DataCleaningOracleTests(unittest.TestCase):
    def test_all_four_variants_from_visible_inputs_across_pinned_seeds(self):
        for variant in (1, 2, 3, 4):
            for seed in SEEDS:
                with self.subTest(variant=variant, seed=seed), tempfile.TemporaryDirectory() as tmp:
                    path = Path(tmp) / "student.xlsx"
                    demo = Path(tmp) / "demo.xlsx"
                    frozen = xp.build(TOPIC, variant, seed, path)
                    solved = xp.build(TOPIC, variant, seed, demo, solved=True)
                    self.assertEqual(frozen, solved)
                    wb = load_workbook(path)
                    try:
                        ref, expected = expected_grid(wb["실습"], variant)
                        self.assertTrue(all(value is None for row in read_grid(wb["실습"], ref) for value in row))
                        self.assertEqual(frozen["checks"], [{"kind": "result-grid", "ref": ref, "rows": [list(r) for r in expected]}])
                    finally:
                        wb.close()
                    wb = load_workbook(demo)
                    try:
                        self.assertEqual(read_grid(wb["실습"], ref), expected)
                        if variant == 3:
                            self.assertTrue(all(type(row[1]) is int for row in expected))
                    finally:
                        wb.close()
                    fill_independently(path, variant)
                    self.assertEqual(xp.inspect(path, frozen), [{"kind": "result-grid", "target": ref, "status": "pass"}])

    def test_or_inclusive_boundary_discriminates_strict_greater_than(self):
        for seed in SEEDS:
            with self.subTest(seed=seed), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "wrong.xlsx"
                task = xp.build(TOPIC, 2, seed, path)
                ref, wrong = fill_independently(path, 2, strict_or=True)
                self.assertEqual(xp.inspect(path, task)[0]["status"], "fail",
                                 "OR exercise cannot distinguish >90 from >=90")
                wb = load_workbook(path)
                try:
                    source = read_grid(wb["실습"], "A2:C7")
                    nonseoul = [r for r in source if r[1] != "서울"]
                    self.assertTrue(any(r[2] == 90 for r in nonseoul))
                    self.assertTrue(any(r[2] > 90 for r in nonseoul))
                    self.assertTrue(any(r[2] < 90 for r in nonseoul))
                    _, correct = expected_grid(wb["실습"], 2)
                    self.assertEqual(correct.count(next(r for r in source if r[1] != "서울" and r[2] == 90)), 1)
                    if seed == 5:
                        overlap = next(r for r in source if r[1] == "서울" and r[2] == 90)
                        self.assertEqual(correct.count(overlap), 1)
                    self.assertNotEqual(correct, wrong)
                    write_grid(wb["실습"], ref, correct)
                    wb.save(path)
                finally:
                    wb.close()
                self.assertEqual(xp.inspect(path, task)[0]["status"], "pass")

    def test_filter_output_order_boundary_header_and_immutable_inputs(self):
        for variant in (1, 2):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "mutation.xlsx"
                task = xp.build(TOPIC, variant, 5, path)
                ref, correct = fill_independently(path, variant)
                mutations = {
                    "header": ("H1", "changed"),
                    "boundary": ("J2", None),
                    "tail": ("H7", "extra"),
                    "formula": ("J2", "=70"),
                }
                for label, (cell, value) in mutations.items():
                    with self.subTest(mutation=label):
                        wb = load_workbook(path)
                        try:
                            ws = wb["실습"]
                            write_grid(ws, ref, correct)
                            ws[cell] = value
                            wb.save(path)
                        finally:
                            wb.close()
                        self.assertEqual(xp.inspect(path, task)[0]["status"], "fail")
                wb = load_workbook(path)
                try:
                    ws = wb["실습"]
                    reordered = list(correct)
                    reordered[1], reordered[2] = reordered[2], reordered[1]
                    write_grid(ws, ref, reordered)
                    wb.save(path)
                finally:
                    wb.close()
                self.assertEqual(xp.inspect(path, task)[0]["status"], "fail")
                for cell, value in (("C2", 71), ("E2", "수원"), ("F2", ">=71" if variant == 1 else ">=90")):
                    with self.subTest(immutable=cell):
                        xp.build(TOPIC, variant, 5, path)
                        fill_independently(path, variant)
                        wb = load_workbook(path)
                        try:
                            wb["실습"][cell] = value
                            wb.save(path)
                        finally:
                            wb.close()
                        with self.assertRaisesRegex(ValueError, "Original input cells changed"):
                            xp.inspect(path, task)
                if variant == 2:
                    xp.build(TOPIC, variant, 5, path)
                    fill_independently(path, variant)
                    wb = load_workbook(path)
                    try:
                        wb["실습"]["E3"] = "서울"
                        wb.save(path)
                    finally:
                        wb.close()
                    with self.assertRaisesRegex(ValueError, "Original input cells changed"):
                        xp.inspect(path, task)

    def test_text_type_and_duplicate_first_occurrence(self):
        for variant in (3, 4):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "mutated.xlsx"
                task = xp.build(TOPIC, variant, 20, path)
                ref, correct = fill_independently(path, variant)
                wb = load_workbook(path)
                try:
                    ws = wb["실습"]
                    if variant == 3:
                        ws["D2"] = str(ws["D2"].value)
                    else:
                        # A occurs twice with different quantities. Last is incorrect.
                        later = next(r for r in read_grid(ws, "A4:C4"))
                        write_grid(ws, "E2:G2", [later])
                    wb.save(path)
                finally:
                    wb.close()
                self.assertEqual(xp.inspect(path, task)[0]["status"], "fail")
                fill_independently(path, variant)
                self.assertEqual(xp.inspect(path, task)[0]["status"], "pass")
                wb = load_workbook(path)
                try:
                    wb["실습"]["A2"] = "tampered"
                    wb.save(path)
                finally:
                    wb.close()
                with self.assertRaisesRegex(ValueError, "Original input cells changed"):
                    xp.inspect(path, task)

    def test_real_tutor_both_grades_or_boundary_failure_and_independent_retry(self):
        for grade in (1, 2):
            with self.subTest(grade=grade), tempfile.TemporaryDirectory() as tmp:
                tutor = Tutor(tmp)
                tutor.init(grade, "practical", "2027-12-31")
                # Actual selection advances after correct independent first skill.
                # Only task UUIDs pinned to reproduce exact source seeds.
                for seed, variant, strict, passed in ((31, 1, False, True),
                                                       (5, 2, True, False),
                                                       (20, 2, False, True)):
                    with patch("tutor.uuid.uuid4", return_value=UUID(int=seed)):
                        q = tutor.practice(TOPIC)
                    self.assertEqual(tutor.read()["pending"]["variant"], variant)
                    self.assertNotIn("checks", q)
                    self.assertNotIn("inputs", q)
                    self.assertEqual(Tutor(tmp).status()["pending"], q)
                    fill_independently(Path(q["path"]), variant, strict_or=strict)
                    r = Tutor(tmp).submit_excel(q["id"], 0)
                    self.assertEqual(r["passed"], passed,
                                     "actual Tutor should reject strict OR comparison before independent retry")
                    self.assertEqual(r["independent"], passed)
                    self.assertEqual(r["evidence"], "limited-workbook-structure")
                    self.assertFalse(r["official_score"])
                    self.assertIsNone(Tutor(tmp).status()["pending"])
                self.assertEqual(Tutor(tmp).status()["attempts"], 3)


if __name__ == "__main__":
    unittest.main()
