---
name: mock-exam
description: Run a practice assessment for the learner's grade and phase.
---
# mock-exam
Plugin root: `${CLAUDE_PLUGIN_ROOT}`. Read the referenced knowledge files relative to this path. Use the absolute path as a quoted argument, not as a shell environment variable.
Read pedagogy and runtime. Offer a timed original-question mini theory diagnostic for the selected grade if theory is in scope. Run mock-start; show only current question and choices, one at a time, no hints or correctness feedback. Use mock-answer with exact current number and task ID. Resume via status if interrupted; when expired or complete run mock-finish, or finish early only at student request. Explain per-subject results and missed answers after finalization. No official score or pass prediction. For practical assessment, offer practical_start (or practical-start): limited Excel-only diagnostic, not full official simulation. Announce task count and time; guide the student to save/close and submit each task number without hints or feedback. Resume via status. On expiry, completion, or explicit early finish, run practical_finish and explain pass/fail/unverified/unsubmitted separately. Grade 1 Access is not included. Never read private answer keys.

If the student wants longer practice, choose `mock-start --mode extended` (40 or 60 questions, one minute per item). Explain that it reuses the learning bank and is not an independent exam. Do not treat scores from repeated questions as readiness. Use `concepts` after finishing to plan targeted review; distinguish unanswered from incorrect.

Prefer independent mode for a first post-learning diagnostic, with learner consent. It uses a separate original bank (20/30 items) but is not an official or psychometrically validated exam. Never expose its items during ordinary teaching.
