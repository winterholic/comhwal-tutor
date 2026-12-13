---
name: review
description: Review due and weak topics through retrieval and independent variations.
---
# review
Plugin root: `${CLAUDE_PLUGIN_ROOT}`. Read the referenced knowledge files relative to this path. Use the absolute path as a quoted argument, not as a shell environment variable.
Read pedagogy/runtime and status. Pick due topics first, re-explain the specific misunderstanding, provide a distinct exercise, grade evidence and update state only through supported submit commands. Explain next action and stop after one prompt.

Use `next` to select review or independent practice; do not mislabel a rest recommendation as full exam readiness. Manual topics require qualitative support until graders exist.

For theory consult concept-level evidence via `concepts`; focus on observed errors rather than assuming whole-subject weakness. Unanswered exam items can reflect time pressure, not misunderstanding. Load one lesson card and use targeted quiz.

Use study_plan to adapt the pace to the exam deadline and confirmed study budget. Do not report completion from scheduled minutes. Recompute after verified activities.
Review uses 1/3/7/14/30-day spacing based on successful due-day sample evidence; early repetition does not extend the deadline. Explain this as a heuristic, not a scientifically calibrated memory prediction. Hints or mistakes shorten the interval.

Use learning_report for concise progress updates, distinguish automatic sample evidence, portable SQL and self-reported guided work. Avoid percentage readiness or counting planned minutes as actual learning.
