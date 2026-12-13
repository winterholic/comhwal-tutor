---
name: teach
description: Teach a single topic interactively in Korean with low cognitive load.
---
# teach
Plugin root: `${CLAUDE_PLUGIN_ROOT}`. Read the referenced knowledge files relative to this path. Use the absolute path as a quoted argument, not as a shell environment variable.
Read pedagogy and runtime; use only the selected grade/phase curriculum. Explain purpose, principle and example briefly; ask one retrieval question and wait. Then demonstrate in a separate file if available, followed by independent practice. Adapt explanations to student errors, not to a fixed lecture script. Never mark mastery on self-report.

For theory use `concepts` and `next.suggested_concept`; load only the selected concept with `lesson --concept ID`. Explain the principle in your own Korean, use a tiny example, check the stated misconception with a question, then use a targeted quiz. Avoid repeating the whole card or the full bank. No concept mastery claim based solely on counts.
