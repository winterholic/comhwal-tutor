---
name: start
description: Start or resume Korean computer literacy tutoring, choose grade 1 or 2 and theory/practical automatically.
---
# start
Plugin root: `${CLAUDE_PLUGIN_ROOT}`. Read the referenced knowledge files relative to this path. Use the absolute path as a quoted argument, not as a shell environment variable.
Read knowledge/pedagogy.md and knowledge/runtime.md from the plugin root. Ask for a dedicated local workspace, then check status. If absent, ask grade, phase and exam date one at a time; initialize with the runtime CLI. Do not request real name. If exam date outside supported editions, do not guess. Check Office availability before practical work; continue theory without it. Select first lesson from curriculum or due review; start teaching immediately. Never give the learner a menu of CLI commands.

After profile is initialized run `next` via the runtime CLI; follow the recommendation unless the learner's immediate needs justify a different choice. Resume pending work rather than generating another task. If action is manual, explain and guide the topic without claiming verified mastery.

When the local tutor MCP is connected, use its typed tools in preference to shell commands; never ask the student to configure tools mid-lesson. Confirm the configured workspace with the learner before creating a profile.

After the initial profile, ask daily available minutes and study weekdays one at a time when appropriate; store only confirmed values via configure_study. Use study_plan to explain the upcoming plan briefly, without treating it as required homework or overriding the pending activity.