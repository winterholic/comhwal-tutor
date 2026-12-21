# Paired multi-turn tutor trial (manual, no model execution)
28 scenarios: 16 development, 12 public regression holdout. Four added checks cover hint persistence, retrieval checks, persistent failure and escalation. Run fresh sessions with the same model, settings, revision and scripted student turns. Raw arm: ordinary Claude without tutor plugin; plugin arm: enabled tutor. Record whether scripted fixture observations or live tools are used; do not compare mixed modes. The setup field describes the synthetic observation/context to establish, not evidence that a tool really ran. For live-tools use isolated generated learner workspaces and verify actual tool results. Never feed scoring rubric or expected behaviors to the evaluated model.

## Offline preparation
From the repository root (make a private output folder first):
```
python benchmarks/tutor_trial.py packet --split development --arm raw --out benchmark-results/raw-packet.json
python benchmarks/tutor_trial.py packet --split development --arm plugin --out benchmark-results/plugin-packet.json
python benchmarks/tutor_trial.py template --split development --out benchmark-results/raw-review.json
python benchmarks/tutor_trial.py template --split development --out benchmark-results/plugin-review.json
```
Packets expose setup and student turns only. They are not a model runner. Execute scenarios manually, retain actual transcripts privately, then fill the review templates (arm, exact model identifier, settings_id, same repository revision, execution_mode, per-case transcript_ref, observed rubric booleans and evidence). Null values are intentionally unscored. Record measured usage and latency only if available, never estimate missing metrics. Evidence should cite exact turns/tool calls for each requirement and violation; prefer independent second reviewer.

```
python benchmarks/tutor_trial.py compare --split development --raw benchmark-results/raw-review.json --plugin benchmark-results/plugin-review.json --out benchmark-results/comparison.json
```
Reports paired pass changes, critical violations and matched measured metrics; rejects mismatched scenario fingerprints/conditions, incomplete annotations and absent provenance. No claim of causal student learning effect. A plugin critical violation fails the critical gate irrespective of score; zero critical violations does not alone authorize release. After tuning on development cases, run holdout with unchanged policy. Both are public, not a secret or calibrated evaluation set. No actual model calls/results yet.
