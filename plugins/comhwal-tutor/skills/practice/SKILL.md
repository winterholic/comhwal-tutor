---
name: practice
description: Generate and evaluate independent student practice.
---
# practice
Read knowledge/pedagogy.md and knowledge/runtime.md relative to `${CLAUDE_PLUGIN_ROOT}`. Follow the runtime's MCP-first routing and pending-task policy.
Resume pending work first. For supported Excel topics, demonstrate on a separate demo if needed, then issue practice. Show the task and path, wait, ask learner to save and close, then submit_excel with real hints. For null passed, explain uncertainty and offer manual clarification or explicit abandon, without failure or mastery claim. For Access query use access_practice then submit_access_sql; explain portable evidence. For native-only Access guides (table/form/report/parameter/crosstab/action) use access_guide; for Excel pivot/goal-seek/scenario/macro/VBA use excel_guide; guide one step at a time and ask learner to confirm each check. Call report_guide only after explicit confirmation, with correct outcome and indices. Do not enable macros or modify student work.

If next_activity returns resume-guide, call resume_guide with the issued guide_id. If access-practice, use access_practice. Guided prerequisite progression is not automatic mastery.

For an integrated recommendation use the indicated topic. Pass next_activity.topic to access_practice(topic) for either access.query or access.integrated. Discuss only observed structural checks; no official marks or native Office claims.
