# Context budget
Default MCP status exposes eligible topics, pending activity, recent 3 theory/practical assessment summaries, total history counts and guide outcomes. It omits raw concept evidence, guide IDs and streak item lists; all completed guide topics are retained for recommendation equivalence. Existing CLI status defaults to full history; use --compact for the bounded view.
MCP finish returns a summary plus review_total and review_available. assessment_review pages 1–10 completed assessment items, forbidden during live assessments. CLI finish remains full. No deletion or migration of learner records.
Synthetic test: 1,000 theory histories and 1,000 guide records, compact status <12,000 UTF-8 bytes and <10% full status, unchanged next recommendation and stored bytes. CI prints actual JSON byte counts. This measures serialized payload size, not actual Claude token usage or latency. State remains JSON and still grows on disk; database migration is deferred until profiling shows a need. Report aggregation groups records once rather than scanning all records for each topic.

## Progressive disclosure and single snapshot (2026-12-15 KST)
Core runtime (9793 → 4132 UTF-8 bytes), shared pedagogy unchanged, six skill instructions shortened. Activity-specific reference 2563 bytes; read only for relevant guide/assessment/setup details, not every lesson. Core retains all 28 tool names, pending and assessment safety, evidence boundaries. Entry prompt size excludes tool schemas, chat history and system prompt; assumes one skill plus core/pedagogy. Not measured Claude tokens.

| Skill | Previous bytes | Core path bytes | With full reference bytes |
|---|---:|---:|---:|
| start | 12681 | 6780 | 9343 |
| diagnose | 12500 | 6691 | 9254 |
| teach | 12726 | 6681 | 9244 |
| practice | 13288 | 6874 | 9437 |
| review | 12517 | 6744 | 9307 |
| mock-exam | 13175 | 6906 | 9469 |

next_activity uses a single locked state snapshot for status and concept views; lesson and auto quiz reuse their snapshot. Public tool schema/outputs unchanged. Continuous sessions route with the latest known result rather than redundant status/concepts; refresh after uncertain mutation or restart. Actual Claude call count/latency not measured. Regression tests enforce entry byte budget and one state read for these paths.

## Updated measured baseline (2026-12-22 KST)
Windows CI 50910506430 at a61e861, synthetic 1,000 histories/1,000 guides: full 1,040,934 bytes, compact 7,545 bytes (~99.3% smaller). 10,000 synthetic attempts: 2,114,091 bytes on disk; median-of-three status 63.49 ms, recommendation 63.19 ms, report 24.23 ms, save 97.23 ms. CI runner timings are not student-machine guarantees. With new features, keep hard prompt gates 7,000/11,000 bytes and compact history gate 12,000 bytes; CI preflight inventory now records normalized per-skill instruction sizes and exact registered tools. Actual Claude token accounting remains unmeasured. No database migration justified by this fixture alone.

## 2026-12-22 integration checkpoint
Ubuntu CI 50939048644 at 105e462: synthetic 10,000-attempt state 2,024,079 bytes; median of 3 compact status 48.06ms, next recommendation 48.83ms, learning report 49.15ms, save 45.14ms. Long-history compact/full status 7,988/1,041,053 bytes. These are runner-specific synthetic measurements, not Claude latency or measured tokens. No database migration justified solely by this benchmark.
