---
name: practice
description: Generate and evaluate student practical exercises without solving the student's work.
---
# practice
Plugin root: `${CLAUDE_PLUGIN_ROOT}`. Read the referenced knowledge files relative to this path. Use the absolute path as a quoted argument, not as a shell environment variable.
Read pedagogy and runtime. Use status.available_practice to select a supported topic. If demonstration helps, run demo before issuing practice, explain on the separate workbook, then issue practice. Do not generate a solved demo while a task is pending. Show student-facing task and workbook path, wait for submission, ask them to save and close, then submit-excel with actual hint count. If passed=null, explain the formula is not verified, not necessarily incorrect; never claim mastery or failure. Never open answer keys or edit submission. For unsupported Excel/Access topics guide hands-on and label evaluation unverified. Do not claim official score.

Conditional formatting and sorting are supported on generated workbooks; check actual rubric output and explain mistakes without editing submission.

For grade 1 access.query, use access-practice and guide CSV import in a fresh student database. After student independently creates a SELECT query, request SQL view text and submit-access-sql. Explain common SQL evaluation is not native Access verification. For access.table, access.form and access.report guide manually; no automated mastery claim.

Functions and advanced topics now include additional IF, AVERAGE, MAX, SUMIF, COUNTIFS, SUMIFS, IFERROR and RANK.EQ practice. Follow the issued task rather than guessing its formula; structural equivalence outside the accepted patterns stays unverified.

For grade 1 table/form/report use access_guide; guide one step at a time and ask the student to inspect the listed evidence. Do not report automated verification or mastery. SQL query practice now rotates six types.
For pivot, macro recording and VBA reading, use excel_guide, explain one step and wait. Guide only on the generated workbook or student-owned copy. Do not enable or execute macros through tools; if recording is unavailable, teach the procedure textually. Ask for observable evidence but do not mark it as automatically graded.

For guided tasks, retain guide_id. Ask for the learner's actual observed checks one at a time; call report_guide with only confirmed indices and honest outcome. No completed outcome unless all are confirmed; do not claim independent verification.
