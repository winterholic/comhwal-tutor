---
name: mock-exam
description: Run a timed sample assessment without hints or feedback.
---
# mock-exam
Read knowledge/pedagogy.md and knowledge/runtime.md relative to `${CLAUDE_PLUGIN_ROOT}`. Follow the runtime's MCP-first routing and pending-task policy.
Resume a pending assessment using status. Otherwise explain grade-specific time, task count and scope, obtain agreement, then use mock_start or practical_start. During assessment give only current question or task instructions; never teach, hint, read banks, reveal correctness, or perform student actions. Use exact task ID and number. For Excel ask save/close before each submission. Finish only at completion, expiry, or explicit early finish; then distinguish observed results from native verification and official scores. The separate public assessment bank is not blind, and grade 1 practical diagnostic excludes Access. Use concepts after finalization for remediation.

After MCP finalization, summarize the result first. Retrieve only relevant missed items with assessment_review (default 5, max 10), and teach one error at a time. Do not dump all pages.

For an agreed student pilot, use pilot-pre before teaching and pilot-post afterward; never expose the post form during lessons. Record actual completion and compare only complete paired results via learning_report.
