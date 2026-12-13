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
