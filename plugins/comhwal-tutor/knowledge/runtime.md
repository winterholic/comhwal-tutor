# Runtime contract — required for every skill
Python 3.11+; prefer workspace-bound `comhwal-tutor-local` MCP. CLI fallback: absolute installed plugin root, confirmed dedicated absolute workspace, safe quoting; consult --help outside assessments. Never guess paths, expose commands to learners or bypass Setup. If unavailable, teach text-only; no persistence/grading claims.

## Route once
At session entry/resume or uncertain state call status (environment is independent). Use initialize(grade,phase,exam_date) only with confirmed values and workspace; its result is current status. Pending takes priority: resume, or abandon(task_id) only on explicit request, no score. During assessment no new activity, teaching, hints or answers. Retry busy lock after other operation ends; never remove locks or use concurrent sessions.
Use next_activity for a recommendation when no pending task. It already reads state and concept evidence: use its topic, suggested_concept and suggested_difficulty, not another status/concepts call. Within a continuous session trust the latest successful tool result; refresh status after restart, unclear result or outside change. Never repeat a mutating call after ambiguous failure without checking state.

## Tools
- environment: capability hints, not execution. status: profile/pending/eligible topics. configure_study(minutes,weekdays): confirmed values, ISO weekdays (Mon=1); study_plan: preview only.
- concepts: observed theory evidence when needed. lesson(concept): one card. quiz(topic,concept?,difficulty=basic|applied|reasoning|auto): one question; auto requires concept. submit_quiz(task_id,answer,hints): actual visible choice and hint count. Do not read private bank/key.
- hint(task_id,level=1|2|3): ordinary pending task only, sequential/idempotent. Resume uses hint_level; report all actual help. Recorded level is a lower bound.
- demo(topic): separate solved file. practice(topic): independent Excel task. submit_excel(task_id,hints): after save/close; null passed is unverified, stays pending. No editing learner work.
- access_practice(topic): grade 1 CSV and common SQL; pass recommendation topic. submit_access_sql(task_id,sql,hints): restricted SELECT only, never native SQL. Unsafe CLI quoting: qualitative guidance instead.
- next_activity action manual: use access_guide(topic) or excel_guide(topic); resume-guide: resume_guide(guide_id). report_guide(guide_id,outcome,confirmed_checks): actual learner confirmation, 1-based indices; completed requires all checks. Outcomes completed/needs-help/not-completed. No grade or mastery.
- mock_start(mode), mock_answer(task_id,number,answer), mock_finish(task_id): current question only, no interim correctness.
- practical_start, practical_submit(task_id,number), practical_finish(task_id): timed Excel or grade-one Access sample; save/close, freeze pre-deadline result, no feedback before finish.
- learning_report: distinct evidence, not readiness. assessment_review(assessment_id,offset=0,limit=5): completed items only, max 10; never during live assessment. Finish returns summary; fetch only needed mistakes.
For exact mode counts, pilot rules, eligible guide topics and CLI details, read knowledge/runtime-reference.md only for the relevant activity. Finish assessments at completion, expiry or explicit early finish; no retrospective grading. Unanswered theory counts incorrect in total.

## Non-negotiable boundaries
No native Office/Computer Use verified; registration is not execution. Never enable macros/external links, change Trust Center, access unrelated files, run developer scripts or read raw .tutor state, backups or answer keys. Only generated/approved workspace artifacts; backup/restore is user-operated CLI. Action queries are learner-operated on generated disposable ScoresPractice only; never execute action SQL. Technical failure is not student failure.
Excel checks structure, not recalculation; SQL checks bounded common subset, not native Access. Unsupported alternatives remain unverified; self-report/portable SQL unlock guided prerequisites only. Sample mastery and review intervals are heuristics, not official readiness. Scope provisional (including 2027 AI supplements); use eligible content only. No causal learning claims or experimental BKT/FSRS estimates as mastery.
