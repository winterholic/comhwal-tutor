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
