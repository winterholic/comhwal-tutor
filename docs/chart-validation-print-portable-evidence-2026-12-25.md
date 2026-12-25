# Portable validation/print grader evidence: 2026-12-25

Repository winterholic/comhwal-tutor. Initial pinned main 2d0d7e9f3769043f2735cd286c10dabfe836bb31 (216 source blobs verified), then independently fetched exact current main 18579917d58a61b73185bc04e09ae096eca49b93 from GitHub (219 source blobs). Six PR7 changes are disjoint from chart and validation changes; both current test baselines and candidate were reconstructed with those exact files. No remote mutation.

## Defect and scope

A learner workbook carrying ONE openpyxl/Excel-compatible data-validation rule with sqref B2:B3 B4 B5:B6 (covers precisely original required B2:B6) fails standard and list variants. Original code compares sqref strings, not coverage. A narrow scope predicate checks each constituent range is within issued rubric BEFORE enumerating, rejects overlaps, requires exact coverage, and maintains one-rule requirement and all prior type, whole operator, formula, allowBlank, showErrorMessage, stop, list dropdown checks. No task/rubric generation, answer/key disclosure, or print grader change. The print matrix found no defect in requested criteria.

## Exact stack

Latest original Excel grader blob a50a71d6a83925635ece5088a1288e8430864ff5.
Prior chart candidate blob 30386508dd2ac1a1bc4c9a3078efc21f79c3f3b1; chart oracle e87c52d51641082bda015296e744a873121bee4c (archive libfile_ab50d717ea0c8191b245ceb6d4b1c951).
Final combined Excel grader blob 3fc785a82fc3cb0e89b4bf0da6fccb66e1a81d41.
New validation/print oracle a6cfa34fb6956a0fdf53b7fc179ec9ddb45279a7.
Candidate archive includes prior unchanged chart oracle and final combined grader; integrate together. PR7 files excluded.

## Tests

Latest RED baseline pinned to 219 official blobs + exact new test. 3 test methods, 6 subtest failures (2 direct legitimate split scopes, 4 actual Tutor submit cases for both grades and both variants), expected. All other direct negative cases and print controls passed.
Latest GREEN candidate pinned 221 source blobs (219 with grader replaced plus 2 new tests). 48/48 combined regression methods. 30 validation workbook cases (15 per variant), including correct and fragmented identical scopes, missing/extra/overlap/huge scope, rule count, disabled blank/error, warning, incorrect type/operator/formulas/hidden list dropdown; 18 print cases, including correct and wrong orientation, paper size, union/short/omitted print area, wrong/extra/omitted title rows; actual Tutor init→full-excel starts→learner edits→submit→finish through two grade levels and both alternatives, actual four exposures per grade, no verdict before finish, no mastery/official score. No mocked grading (clock frozen only); no Office, Excel calculation/layout rendering, manual printing, Windows UI, or Claude conversation-grade evidence. Print matrix tests structure only.

Commands (from checkout root):
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python -m unittest -v test_validation_print_oracles
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests python -m unittest -v test_validation_print_oracles test_chart_visibility_oracles test_full_excel_scope_rotation test_full_excel_assessment test_practical_exam test_excel_practice test_data_cleaning_oracles test_grading_audit test_grading_boundary test_formula_signature test_array_fixture_oracles test_guided_fixture_oracles

Latest source tree comparison and baseline/stack logs included. Raw prior red and green logs are historical predecessor checks, not latest. Native Office and official exam score NOT_RUN, Windows/Linux CI left for root.

Prior chart candidate raw archive 58,823 bytes SHA256 `9fbd91d1e90b34af868223cbffffe77a5e90c5b1afd2afcc303f7e84214c53c6`; actual baseline 26 false accepts (24 mutated worksheet cases + grade1/2 flows), final 3 methods and existing regression28/28 pass. Combined exact latest stack source raw archive 87,176 bytes SHA256 `b682ac1329b4dda87a895f608bb4719e5aa9903d34e60b9d88e528d2a82729bb`. Supervisor independently verified all 219 original current source pins against 18579917d58a61b73185bc04e09ae096eca49b93. Pinned exact CI required.
