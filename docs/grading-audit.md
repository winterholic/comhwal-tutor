# Portable grading audit
Findings and fixes:
- A text cell starting with "=" is not an Excel formula: require formula cell type; unsupported formula objects remain unverified.
- Preserve string literal case during normalization and preserve interior whitespace; no arbitrary semantic equivalence claim.
- Python Boolean/numeric equality could hide changed original cells or sorted values: compare types except equivalent finite int/float values.
- Reject external archive relationships, connections, query tables, macro/dialog sheets, duplicate and encrypted archive entries; do not follow targets. This is a conservative rejection policy, not a general malicious-file sandbox. Native Office opening remains blocked.
- Reject combined charts for single-chart rubric. Native chart/conditional-format serialization variants still need real Office tests.
- SQL now checks five datasets: visible, two seeded variations, two boundary cases with different keys, missing positions and exact threshold values. A query assuming keys <=8 no longer passes. Result equivalence on samples is not proof of SQL semantics or native Access correctness.
- Reject non-integer quiz choices before grading. Keep unsupported alternative formula pending; never record failure solely because formula string not recognized.
- Regression tests added; all 24 workbook variants exercised, CI result pending at commit.
Remaining: formula semantic evaluation with verified Office isolation, more adversarial workbook parser resource limits, native Access dialect/objects, official criteria and scoring validation. No actual model calls or native Office execution.

## Second boundary audit
Use one bounded byte snapshot for archive validation and openpyxl parsing, reject DTD/entity declarations across XML, malformed XML, path traversal entries, excessive XML depth/nodes, and oversized worksheet coordinates/merged allocation (2,000 rows, 128 columns, 20,000 merged cells aggregate per worksheet). These intentionally conservative limits target generated sample workbooks, not arbitrary large spreadsheets. Bound SQLite length/column/compound/expression limits and evaluate each fixture in normal/reverse unordered scan modes to detect reliance on incidental row order. This is still not general semantic proof. Strict MCP scalar typing rejects string/Boolean/float coercion for integer fields; direct CLI/core profile grade must be integer. Added real stdio invalid-input and active-exam isolation regression. Not a parser sandbox or native Office security certification.

## Null aggregate and formula feedback follow-up
Variant 7 now tests both a stored SQL NULL score and a missing score record in a group. COUNT(score) and COUNT(score-row key) no longer pass the same seven fixtures. Other SQL tasks and fixture counts unchanged. Workbook grading distinguishes unverified formula structure from a literal/text/missing formula with localized guidance, no private expected formula disclosed. Expanded narrow structural equivalence only; native Excel/Access verification remains false.

SQLite COUNT(rowid alias) follow-up: regression exposed an authorizer callback (READ, Scores, empty column, db=None, source=None) after legitimate main-schema reads. Allow only this columnless callback for an allowlisted table already read in the same statement; actual table access and columns still restricted, no external schema or functions. Preserve fixture discrimination and regression; CI pending.
