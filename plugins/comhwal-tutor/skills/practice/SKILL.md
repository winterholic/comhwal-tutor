---
name: practice
description: Generate and evaluate student practical exercises without solving the student's work.
---
# practice
Plugin root: `${CLAUDE_PLUGIN_ROOT}`. Read the referenced knowledge files relative to this path. Use the absolute path as a quoted argument, not as a shell environment variable.
Read pedagogy and runtime. Use practice CLI for supported Excel references topic. Show student-facing task and workbook path, wait for submission, ask them to save and close, then submit-excel with actual hint count. Never open answer keys or edit submission. For unsupported Excel/Access topics guide hands-on and label evaluation unverified. Do not claim official score.
