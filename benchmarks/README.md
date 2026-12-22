# Claude knowledge/context evaluation
24 original short-answer probes across grades, theory and practical knowledge (not actual Office execution). Development 16 / holdout 8; public holdout is a regression set, not a secret test. Do not tune on holdout. 
Compare same Claude model/version and configuration across three arms:
- raw: no supplied facts
- minimal: selected edition/grade/phase only
- scoped: minimal + provisional curriculum topics, verified high-level rules and explicit uncertainty
Run each question in a fresh isolated session (no repository, no answer file, no tools/memory, no network). Do not paste benchmark corpus into model context. Freeze prompts and capture model ID, time, input/output tokens where available. Three repetitions per arm suggested. Score answers offline. Exact normalized matching is conservative; manual semantic adjudication must be recorded separately. No model calls run by default.
```sh
python benchmarks/run.py export --arm raw --split development --out /tmp/raw.json
python benchmarks/run.py score --arm raw --split development --responses /tmp/responses.json
```
Response file: array of {"id":"K01","answer":"RAM","latency_ms":1200,"input_tokens":100,"output_tokens":12}. Optional measurements are nonnegative integers. Score rejects missing/duplicate/extra IDs. Never treat the accuracy as actual exam or teaching effectiveness.
Future evaluation: independently reviewed multi-turn tutoring rubric (one actionable step, accurate explanation, hints without answer leakage, correction, actual evidence), Office UI success, native grader agreement, edition-specific scope, learning outcomes. Compare minimal vs scoped gain against token/latency cost. 

## Synthetic theory flow replay
Run `python benchmarks/learner_flow.py` for five deterministic scripted profiles (novice, skilled, short-prep, retake, persistent failure). Reuses production concept evidence, budget, recommendation, item ordering and spacing on a fixed day. Reports ordinary/diagnostic item counts, tier counts, retained targets, unresolved targets and maximum consecutive concept repeats. Hard cap 360 ordinary actions; persistent failure is intentionally not treated as completion. Tests check policy behavior, not cognitive models, actual learner minutes, native Office or exam readiness. Diagnostic answers are synthetic observations, not actual quiz execution. See `tests/test_learner_flow.py` for small live Tutor integration checks.

Baseline Linux CI 50839981868: novice 192, skilled 144, short-prep 43 ordinary + 48 diagnostic, retake 75 + 70 diagnostic; all four resolved retained targets. Persistent reached cap 360, max same-concept streak 301, 27 pending. Revised replay asserts daily retry pause leaves exactly the unresolved concept, rather than falsely passing or starving other targets. Compare actual CI output before making outcome claims.

## Practical and combined first-pass replay
Run `python benchmarks/practical_flow.py` for four temporary-workspace scripted profiles: grade 2 practical, grade 1 practical, grade 1 both, and grade 2 persistent reference failure. Calls real Tutor methods, solves only generated workbook fixtures using the matching seed, submits common SQL, and simulates checklist reports. Hard cap 420 actions; checks unvisited/unfinished topics, family coverage and theory tiers. Fixed day; no Office, model or human execution, and no elapsed learner time or readiness inference. Test assertions in `tests/test_practical_flow.py`; inspect CI logs before reporting measured counts.

## Longitudinal theory replay
`python benchmarks/longitudinal_flow.py`: 7-day cram (18 questions/day), 14-day weekdays (20/study day), 30-day lapse (24/day). Real Tutor APIs, temporary workspace reopened daily; deterministic correct answers except one scripted lapse for three named concepts. Reports backlog, review count, unvisited/weak concepts and daily allowance. These are synthetic question caps, not measured learner minutes or forgetting rates. Inspect CI before reporting results.

Baseline Linux CI 50845967845: 7d 126 questions/72 due checks, 46/48 concepts; 14d 200/108, 48/48; 30d 403/263, 70/70, all three scripted lapses resolved. Revised replay measures independent applied/reasoning evidence, pending core applied targets and due backlog after soft review balancing. Compare CI results before claiming improvement.

Practical hint coverage is checked by `tests/test_practical_hints.py`: 107 variant identities / 321 stages, seed and private-rubric invariance, synthetic file integrity and assisted submissions. These tests validate routing and accounting, not instructional effectiveness. Native guide coaching still uses existing ungraded steps.

## Latest portable checkpoint
99a2598 / CI 50939752799: Windows and Linux each passed 251 tests. Synthetic grade 2 standard/focused practical routes: 76/39 actions; grade 1: 122/57 actions (focused leaves deferred work); grade 1 both: 332 actions. These are scripted action counts, not hours or real learner results. 68/46 managed practical families reached independent sample evidence in standard grade 1/2 replays respectively. No actual model or native Office evaluation. See [preview handoff](../docs/preview-handoff.md) for next real tests.
