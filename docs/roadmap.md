# Roadmap (2026-12-13 KST)
Status: initial prototype; release blocked.
- [x] Product contract, plugin manifest and marketplace, six education skills.
- [x] Provisional grade 1/2 × theory/practical taxonomy and edition selection.
- [x] Portable workspace state, evidence-driven streak and review scheduling.
- [x] Original theory samples for both grades; restricted Excel sample generation and structural grading.
- [x] Unit tests authored.
- [x] Prior CI (9e7f25e): Linux 14 tests passed; Windows 13 passed, one UTF-8 manifest test failed. Fixed explicit UTF-8 reads; b085c0a CI passed both Windows and Linux.
- [ ] Validate actual Claude plugin install; ef38ae4 CI passed Windows and Linux; bd4eedb CI passed Windows and Linux; 3bdd553 CI passed Windows and Linux; 9e86145 CI passed Windows and Linux; new CI pending.
- [x] High-level source register and edition-specific verification policy (docs/exam-scope.md).
- [ ] Map every official 2024–26 and 2027–29 criterion to stable topic IDs; review versions and scoring, capture sources.
- [x] Initial original knowledge benchmark: 24 probes, 3 context arms, split, offline export and scoring.
- [x] 12 multi-turn teaching scenarios, split and evidence-required human rubric scorer.
- [ ] Execute actual Claude runs, edition accuracy and Office operations.
- [x] Six upstream candidates reviewed at pinned repository revisions (selected docs/source, metadata license); see upstream-review.md.
- [ ] Validate release artifacts, transitive licenses, safety and actual Windows runtime before integration.
- [x] Read-only Office registration probe; separate solved demo and learner workbook; bounded archive inspection.
- [x] Developer-only Windows synthetic Office smoke script: Excel SUM and pivot group values, DAO .accdb and saved SELECT result; actual Office execution pending.
- [ ] Native Office capability execution, safe submission inspection and semantic rubric.
- [x] Original Excel structural exercises: references, functions, formatting, autofilter, chart, advanced lookup, conditional formatting, sorting (16 variants); 60 original theory questions.
- [x] Grade 1 portable Access query preparation: CSV fixture import, two SQL lab types, bounded read-only multi-fixture result checker; not native Access grading.
- [ ] Excel pivot, macros and richer semantic evaluation; native Access sample DB creation, queries, forms/reports and validation.
- [x] Deterministic next-activity selection with pending/due/prerequisite/manual boundaries (sample mastery only).
- [x] Timed mini theory diagnostic for both grades: 8/12 original items, resumable, subject breakdown and post-finish feedback; no mastery or official pass claim.
- [x] 14 compact theory concept cards; concept-level evidence and targeted quizzes; timed 40/60-item extended diagnostic using shared study bank.
- [ ] Independent holdout mock bank, practical mock exam timing and native rubrics; no fake scores.
- [x] Development Windows setup/launcher, optional typed stdio MCP adapter bound to one workspace (SDK v2); registration and rubric tests authored; subprocess stdio round-trip/restart test added.
- [ ] Actual Windows setup and Claude MCP round trip, native Office adapters, beginner installer/permission UX, dependency lock and update verification.
- [ ] Student pilot: baseline and held-out posttest, time-to-mastery, independent performance, usage, feedback; record limitations.
No public release or claimed production readiness before gates pass.
