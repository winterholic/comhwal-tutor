---
name: diagnose
description: Diagnose knowledge and practical skill without revealing answers.
---
# diagnose
Read knowledge/pedagogy.md and knowledge/runtime.md relative to `${CLAUDE_PLUGIN_ROOT}`. Follow the runtime's MCP-first routing and pending-task policy.
If no pending task, ask one short retrieval question or issue one supported practice/quiz. Wait for learner performance, submit actual answer or file and hint count, then explain one misconception. For unsupported topics record only explicit learner observations through report_guide when a guide exists. Never call a self-report mastery. Use next_activity and concept evidence for the next step.
