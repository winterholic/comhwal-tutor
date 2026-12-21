# Roadmap (2026-12-13 KST)
Status: initial prototype; release blocked.
- [x] Product contract, plugin manifest and marketplace, six education skills.
- [x] Provisional grade 1/2 × theory/practical taxonomy and edition selection.
- [x] Portable workspace state, evidence-driven streak and review scheduling.
- [x] Original theory samples for both grades; restricted Excel sample generation and structural grading.
- [x] Unit tests authored.
- [x] Prior CI (9e7f25e): Linux 14 tests passed; Windows 13 passed, one UTF-8 manifest test failed. Fixed explicit UTF-8 reads; b085c0a CI passed both Windows and Linux.
- [ ] Validate actual Claude plugin install; ef38ae4 CI passed Windows and Linux; bd4eedb CI passed Windows and Linux; 3bdd553 CI passed Windows and Linux; 9e86145 CI passed Windows and Linux; d253938 Linux MCP integration failed due to SDK 2.0.0 transport construction, Windows cancelled; explicit stdio_client and independent matrix execution added; 8f7a380 Linux 40 tests passed; Windows failed only due to temporary path alias comparison (short vs long path). Canonical comparison corrected; bb56507 CI passed Windows and Linux; c2f1b7b CI passed Windows and Linux; e3d4218 CI passed Windows and Linux; 69fa721 CI passed Windows and Linux; 7c6af7e and 6b33009 CI passed Windows and Linux.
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
- [x] Original Excel structural exercises: references, functions, formatting, autofilter, chart, advanced lookup, conditional formatting, sorting (24 variants); 60 original theory questions.
- [x] Grade 1 portable Access query preparation: CSV fixture import, six SQL lab types, bounded read-only multi-fixture result checker; not native Access grading.
- [x] Three guided Access table/form/report labs with synthetic CSV and observable manual checklists, no native evidence.
- [x] Guided Excel pivot, macro recording and VBA reading exercises (3 original workbooks, no active content or native grading).
- [ ] Native Excel pivot, macros and semantic evaluation; native Access sample DB creation, queries, forms/reports and validation.
- [x] Confirmed daily study budget and weekdays, exam-date calendar preview, manual/portable/automatic topic coverage; 3 additional MCP operations.
- [x] Due-day review spacing 1/3/7/14/30 days, early repetition does not postpone review, hinted/failed attempts reset; existing state compatible.
- [x] Deterministic next-activity selection with pending/due/prerequisite/manual boundaries (sample mastery only).
- [x] Timed mini theory diagnostic for both grades: 8/12 original items, resumable, subject breakdown and post-finish feedback; no mastery or official pass claim.
- [x] 14 compact theory concept cards; concept-level evidence and targeted quizzes; timed 40/60-item extended diagnostic using shared study bank.
- [x] Separate public 30-item assessment bank, independent mode (20/30 items, 20/30 minutes); not a blind or validated exam.
- [x] Timed Excel-only practical diagnostic: grade 2 five tasks/25 min, grade 1 six tasks/30 min, frozen submission results, resume and end-of-session feedback; 3 additional MCP operations.
- [ ] Larger independent exam bank, native practical rubrics and Access practical assessment; no fake scores.
- [x] Development Windows setup/launcher, optional typed stdio MCP adapter bound to one workspace (SDK v2); registration and rubric tests authored; subprocess stdio round-trip/restart test added.
- [ ] Actual Windows setup and Claude MCP round trip, native Office adapters, beginner installer/permission UX, dependency lock and update verification.
- [ ] Student pilot: baseline and held-out posttest, time-to-mastery, independent performance, usage, feedback; record limitations.
- [x] Consolidated runtime and six skills with shared pending/assessment policy, MCP-first routing and 26-tool contract check; student Windows Check/Setup/Start entry point and script parsing CI authored.
No public release or claimed production readiness before gates pass.

- [x] Guided exercise IDs, validated one-time learner reports with checklist indices; separate evidence summaries and full offline learning journey regression tests authored. Current CI pending.

- [x] OS advisory per-operation workspace lock, explicit CLI state-only snapshots/checksum/restore with previous bytes preserved, cross-process and corruption regression tests authored. No MCP restore or full artifact backup.

- [x] Portable grading audit: formula cell type, literal normalization, type-aware original data comparison, archive external relationship rejection, combined chart guard, five SQL fixture checks and strict quiz choice types; adversarial tests authored.

- [x] 12d4508 CI passed Windows and Linux. Provisional scope gap register, 8 additional concept cards and 24 original theory questions, edition filter applied to lessons, quizzes and shared-bank mock. Official PDF downloads unavailable; full mapping remains open.

- [x] b0f88b3 CI passed Windows and Linux. Bounded model-facing status and assessment summaries, paged post-assessment review (27th MCP tool), full local history retained, single-pass report grouping and synthetic long-history regression. Actual token measurement remains pending.

- [x] 44 new paired pilot questions across all 22 concept cards, edition-specific one-exposure pre/post forms and descriptive comparison; pilot protocol authored. Existing independent bank remains unchanged. Actual student trial pending; c23e3b0 CI queued at review.

- [x] 5ff4d5f CI passed Windows and Linux; c23e3b0 CI measured 1,036,397 → 3,008 UTF-8 bytes for synthetic status, 72 tests passed. Expanded tutor scenarios to 24 (14 development/10 public holdout), rubric-free packets and paired human-scored comparison with provenance and matched metrics. No model execution.

- [x] df1a128 CI passed Windows/Linux. Pre-Claude audit: guided/portable progression and resume, concept focus recovery, dependency inventory/pip check and synthetic storage profile authored; external release gates remain open. See docs/pre-claude-audit.md.

- [x] Separate ordinary concept exposure from topic mastery and diagnostic participation; prevent premature rest and add regression coverage.

- [x] Prior pre-Claude audit commits f26d99d and 45df8bc passed Windows/Linux; 82 tests per platform. 10,000-attempt synthetic profile: status 14.15/15.18 ms, recommendation 33.48/32.83 ms, report 13.4/14.22 ms, save 63.49/101.3 ms (Linux/Windows median of three). Keep JSON at this scale; no real-world latency claim.
- [x] Review 158 bank entries, clarify five ambiguous explanations/questions, match 22 pilot subskills (form v2), ordinary quiz option shuffle, cross-bank regression checks. New CI pending; independent semantic validation remains open.

- [x] e6d7798 Windows/Linux CI passed. Second grading and MCP boundary audit: immutable workbook snapshot, XML resource limits, SQL resource/scan-order checks, strict scalar inputs, real stdio exam isolation tests authored. Current CI pending.

- [x] b6f55db portable CI passed both platforms (91 tests each). Observed 30 shared dependencies + Windows pywin32 version lock, isolated wheel install, exact version verification and setup readiness marker, offline installed license-file inventory. Fresh lock CI pending; wheel hashes, vulnerability and license-text review still open.

- [x] 9d504db pinned-runtime CI passed Windows/Linux. Added 44 original applied/reasoning study items across 22 concepts, explicit/auto tier routing, recommendation and regression tests. 202 total items; existing diagnostic banks unchanged. Difficulty not calibrated. Current CI pending.

- [x] 03abfb6 adaptive difficulty CI passed Windows/Linux. Four Excel integrated workbooks and three integrated Access SQL tasks, three new curriculum topics, prerequisite routing and regression tests. Current CI pending; native Office and official scope not verified.

- [x] ed82b7b integrated practical CI passed both platforms (104 tests each). Added wheelhouse sealing/verification, offline hash-checked install, retained license evidence and Windows Setup/Check CI smoke. New CI pending; provenance, vulnerability and license review remain open.

- [x] 88883f3 portable unit tests passed on Windows (108); Linux job passed, Windows setup failed because multiple PATH Python executables were treated as one command. Shared Python 3.11 x64 resolver now filters candidates individually, skips Store aliases, and is used by Check/Setup; CI asserts a single executable and exercises offline setup. New CI pending.

- [x] Office provider source preflight: inspected actual MIT texts, identified Access MCP 1.x versus tutor 2.x dependency conflict, prohibited @latest and broad direct registration; added versioned required-schema inventory contract, developer-only stdio discovery/offline inspection and synthetic regression tests. Artifact mapping, protocol execution, native adapter and student authorization remain blocked; CI pending.

- [x] 2b90af7 and 49510b6 CI passed both Windows/Linux (including offline setup). Added developer-only synthetic Excel operation sequence and mock failures (wrong response, timeout, missing owned session, cleanup and file mutation); provider inventory evidence roundtrip recomputes flags. No live transport or student access, CI pending.

- [x] 8f55009 CI passed Windows/Linux. Added offline Access synthetic operation contract with linked-table gate, exact expected objects, bounded response parsing and clean owned-process close requirement; tests cover links, startup object mismatch, timeout and mutation. Recorded Excel v2.6.13 published x64 ZIP digest as a candidate and offline verifier; reviewed source differs from release tag and Access artifact hash is unresolved. No native execution or package authorization; new CI pending.

- [x] 67b4674 CI passed Windows/Linux. Recovered third-party 2024–26 criteria copy (official byte identity/revision pending), recorded practical gap mapping with page references. Added eight original structural Excel exercises for both grades (lookup/text/date, validation, print settings), private rubrics and negative tests. No new MCP tools; existing assessment blueprint unchanged. 2027–29 official attachment still unavailable; new CI pending.

- [x] Added five native-only guided practice topics (Excel goal seek/scenario; Access parameter, crosstab, action queries). Dedicated synthetic fixtures with boundary cases, learner checklists, grade/prerequisite gates, resume/report and routing tests. No native execution, SQL mutation by tutor or automatic mastery; CI pending.

- [x] 8b52c38 CI passed Windows/Linux. Added bounded Excel formula structural signatures for current rubrics, ordered vertical reference segmentation for three aggregate functions and explicit function aliases; preserve anchor/literal/order/grouping constraints and legacy exact matches. Unsupported alternatives stay pending/unverified, no native calculation. Regression tests authored across all 36 variants and end-to-end submission; new CI pending.

- [x] 8add655 CI passed Windows/Linux. Reviewed upstream BKT/FSRS-5 source and Py-FSRS 6.3.4 candidate. Added deterministic synthetic replay for baseline spacing, BKT and optional pinned FSRS; pre-response metrics and independent evidence gates, no production model replacement. Improved recent weak concept selection and due-review rotation; regression tests authored. Actual FSRS execution/learner calibration pending, CI pending.

- [x] 11070b9 CI passed Windows/Linux. Consolidated mandatory runtime rules and moved activity-specific details to optional reference, shortened six skills; recorded exact UTF-8 byte budgets. Single locked state snapshot for next_activity, lesson and auto quiz, no public MCP schema changes. Regression tests authored; actual Claude token/call measurements and new CI pending.

- [x] de6501a CI passed Windows/Linux. Curriculum quality first: 45 candidate coverage rows (not official mapping), 30 provisional topic priorities and time-budget policy shared by calendar/recommendations; focused route defers extension work, retains prerequisites/pending/due and recent weaknesses. Eight calculation-toolbox workbook variants and parser support (ten additional functions), regression tests authored. Official attachments, calibrated weights, native grading, full mock and new CI pending.

- [x] 178b193 CI passed Windows/Linux. Added twelve function-library workbook variants, 18 function names and twenty teaching cards across two calculation topics; independent latest family coverage, matched separate demo, weak/unseen practice routing, budget extension gate and regression tests. Coverage matrix database-function gap now structural samples, official scope remains unverified. New CI pending.

- [x] Function-library follow-up: seeded input variation in all twelve templates, matched review demo/independent task, per-topic observed-family evidence in learning_report, regression checks. Actual Office and learner efficacy remain unverified; CI pending.

- [x] a241344 and 2452f12 CI passed Windows/Linux. Added eight structural Excel basic/analysis variants (custom format, alignment, borders, reversible protection, AND/OR advanced-filter copied results, text split, key deduplication) plus three guided fixtures (subtotal, consolidation, what-if data table). Eight teaching cards, topic/prerequisite/budget/coverage integration, private output grids and mutation tests. Output-only results do not verify menu execution; native guides not graded. New CI pending.

- [x] 5e5e52a CI passed Windows/Linux. Added four presentation variants (relative-row/absolute-column formula conditional formatting including AND, literal chart/axis titles and legend/series checks), two guided workflows (sheet copy/move/rename/hide and grade-one candidate array formulas), four teaching cards, preserved blank numeric inputs in COUNT/COUNTA/DCOUNT. Coverage/prerequisite/budget and regression tests updated. Native array calculation, chart rendering and file operations beyond guide unverified; new CI pending.

- [x] e651dc8 Linux passed; Windows 159 tests, one failure (prompt byte budget 11030 >=11000 with CRLF checkout). Condensed activity reference and normalized UTF-8 prompt measurement without increasing ceilings. Added five grade-one Access object guides with dedicated original CSV fixtures (field properties, one-to-many subform, combo box, search, event reasoning), prerequisites, priority and coverage rows, resume/grade/pending tests. Event procedure is text-only, no native code generated/executed. New CI pending.

- [x] 2c8a6d1 CI passed Windows/Linux. Added 30 original theory concept cards (10 each subject) and 120 study questions (two basic, one applied, one reasoning each), integrated with ordinary lessons, quiz and concept evidence. Expanded bank audit validates uniqueness/tiers/edition and baseline assessment separation; focused mode defers unseen extension concepts but retains observed/weak ones. 52 cards, 322 questions total; baseline diagnostics/pilot unchanged, official scope and calibration pending. New CI pending.

- [x] ebcd244 CI failed both platforms (legacy test helper read quiz.json only, 165 tests on Linux with one error). Use actual eligible basic study bank for rotation test. Added 30 original applied contrast questions and 90 choice-specific corrections, private shuffled alignment, recent observed wrong-choice evidence and recommendation priority, separate report samples. Legacy pending/attempt and string explanation compatible; no inferred misconception diagnosis. 352 total questions, baseline assessments unchanged. New CI pending.

- [x] 0055a51 CI passed Windows/Linux. Separate coverage-v1 diagnostic: 52 original items, optional core/full modes, grade/edition filters, frozen shuffled answers, coverage summary, CLI/MCP routing and bank audit. Baseline assessments unchanged. 404 total questions. CI pending; chronological review connection follows.

- [x] Coverage diagnostic review follow-up: later wrong answered concept reopens earlier studied concept; unhinted ordinary pass or newer correct coverage answer supersedes flag; unanswered does not flag. Existing due review retained, targeted basic review, latest coverage report, regression checks. CI pending.

- [x] e778801 and e2fb0f9 CI passed Windows/Linux. Added optional full-excel mode 40/45 minutes (grade 2/1, 8/9 original tasks, four section counts), preserve default sample mode, freeze per-task checks before deadline, CLI/MCP and report integration, generated fixture/expiry tests. Official guide timing checked 2026-12-21: https://license.korcham.net/co/examguide.do?cd=0103&mm=203 . Complete exam-format row remains partial; no official weights or native Access/Excel execution. CI pending.

- [x] Full-access: optional separate grade-one 45-minute session, one synthetic CSV dataset, two portable SELECT tasks and four manual object tasks (table, form, report, search); no ACCDB inspection or macro execution. Explicit learner confirmation stays unverified, separate counts, no mastery. Extended existing CLI/MCP submit with optional SQL/confirmation, compact summaries now retain bounded section/evidence aggregates. CI pending.

- [x] 782a234 CI passed Windows/Linux. Added exact-template practical remediation for new completed diagnostics: distinguish fail from unverified/manual/unsubmitted, fresh ordinary task/demo, later independent pass or newer assessment pass clears flag, focused budget retains weak topics and calendar prioritizes them. Historical reports lacking template/attempt marker remain readable, not backfilled. CI pending.

- [x] 414516a CI: 180 tests, sole failure prompt budget 11014 >=11000. Compressed runtime-reference preserving routing and evidence boundaries, no ceiling increase. Added 52 original reasoning/transfer questions (one per concept), 156 authored distractor corrections, fixed edition gating and unchanged separate assessments. Total 456 questions, 246 choice-specific corrections. Expanded structural bank audit and rotation tests. New CI pending.

- [x] 35797ed CI passed Windows/Linux. Added 18 supplementary concepts (6 each subject), 54 study items in three tiers, 18 separate detail-v1 diagnostic items. Original coverage-v1, pilot and other assessments unchanged. New optional coverage-detail 12/18 (grade 2/1); evidence links to existing review, report distinguishes versions. 70 concept cards and 528 questions. Original and detail banks audited separately; official scope, frequency and difficulty unverified. CI pending.

- [x] e47c266 CI passed Windows/Linux. Added 25 explicit theory-to-practice sample links, only both-phase learners, observed wrong ordinary/coverage answer plus subsequent unhinted theory pass triggers related fresh template. Exact practical diagnostic failure takes precedence; later matching independent practical pass clears transfer. Manual/unanswered not error evidence, focused budget retains ready links, bounded report. No native/whole-concept mastery claim. CI pending.

- [x] 10ddd22 CI passed Windows/Linux. Focused study now uses correct separate coverage samples to start applied checks without recording a basic pass; wrong/hinted restores normal basic path. Auto quiz tier matches focused recommendation. Avoid topic-level repeat loop after retained concept targets. Calendar caps each topic at provisional estimate, excludes completed manual/portable samples unless urgent, leaves unused minutes; theory/structural sample mastery does not suppress unobserved concepts/families. Regression tests added. CI pending.

- [x] 104aaac CI passed Windows/Linux. Added deterministic synthetic theory flow replay (novice, skilled, short-prep, retake, persistent-failure), bounded 360 ordinary actions and explicit unresolved targets. Fixed topic-level mastery prematurely zeroing theory budget: count remaining concept tiers, keep weak evidence, scale provisional first-pass estimate and calendar. Upper-tier weakness is not skipped when prerequisite already has a pass. Synthetic CI tests, no measured study minutes/learning efficacy, persistent failure deliberately stays unresolved. CI pending.

- [x] Linux CI replay 50839981868: novice 192, skilled 144, short-prep 43+48 diagnostic, retake 75+70 diagnostic; no unresolved retained targets for those four. Persistent hit 360 ordinary tasks, 301 consecutive same-concept, 27 unresolved targets. Daily three non-independent attempt pause for still-weak theory concepts across due/new/diagnostic/deeper routes; no automatic mastery, explicit practice and next-day retry preserved. Regression requires persistent case to leave only failed concept unresolved. New CI pending.

- [x] 5a7ab86 Linux replay verified: persistent 360→87 ordinary tasks, same-concept streak 301→2, unresolved 27→1, exactly three failed attempts; four other profiles unchanged. Windows CI still running at initial check. Added practical topic-level daily retry guard, covers exact diagnostic and transfer override plus normal workbook/portable routes, keeps prerequisite blocks, unverified submissions excluded; explicit/next-day retry allowed. Integration tests use actual generated Excel files, portable SQL and both-phase theory transition. Not full native or full-course replay. New CI pending.

- [x] f02d607 Linux CI: 199 tests, sole failure prompt budget 11034 >=11000; practical retry tests passed. Compacted reference without changing threshold. Added actual Tutor API first-pass replay for grade 2 practical, grade 1 practical, grade 1 both, and persistent reference failure; generated solved workbooks, portable SELECT, synthetic checklist confirmations kept separate. Checks every eligible practical topic and managed family, missing theory tiers, blocked/unvisited topics and bounded termination. CI pending; no native execution or actual learner completion claim.

- [x] dff4701 Linux replay: 201 tests passed; grade 2 practical 62 actions/24 topics, grade 1 81/41, grade 1 both 291/41 + 70 theory concepts; 32/32 Excel families. Persistent reference: 27 actions, 3 failures, 11 unvisited, genuine downstream blocks. Added distinct latest portable SQL variant evidence (9 standard; focused core 1/3/4/7 plus observed weak), remaining budget/calendar and report, visible structural blocked topics. Basic chart depends on data analysis rather than formula reference mastery (literal chart data); genuine calculation dependencies kept. New CI pending, native validation remains absent.

- [x] a4d9ac8 Linux replay confirmed grade 1 88 actions and combined 298, 9/9 SQL variants, 32/32 workbook families. CI sole failure obsolete preflight expecting rest after two SQL passes; updated to solve all seven remaining variants. Managed workbook family estimates now reflect remaining family work despite topic mastery; focused retains all observed weaknesses and selects provisional core function families. Budget exposes selected minutes/shortfall/deferred units and calendar uses focused allocation. Added two focused practical replays. CI pending; estimates are not measured learner durations.

- [x] 6df12d0 CI passed Windows/Linux (206 tests); focused 2급 39 vs standard 62, 1급 53 vs 88, no unresolved retained families/SQL. Focused 1급 access.integrated remains deferred as an entire extension topic. Added per-concept dated ordinary review replay (1/3/7/14/30-day heuristic), independent due selection/status/next date, same-subject due isolation and lapse reset. Multi-day 7/14/30-day theory simulations with question-count cap, skipped weekdays and scripted lapses. Existing workbook spacing remains topic-level, native/retention/time claims unverified. CI pending.

- [x] 98c7ccb Linux longitudinal replay: 7d 126/72 review, 46/48 concepts; 14d 200/108 review, 48/48; 30d 403/263 review, 70/70, three scripted lapses resolved. Added soft alternating due/new theory routing for configured study plans (not a time cap), reconstructed daily due-attempt counts, no lost review dates, pending first. Due checks advance unfinished tier rather than automatically repeating applied; if no non-due learning remains, review continues. Added replay tier metrics and regression tests; new CI pending. No retention calibration.

- [x] e41eb5a Windows/Linux CI passed (210 tests). Longitudinal replay: 7d 126 actions/48 of 48 concepts; 14d 172 vs 200; 30d 357 vs 403, all 70 seen. Exam-day due backlog rose 2→18 and 12→23 in 7d/30d; no retention claim. Added ordinary-task staged hint tool (29 MCP tools), persistent idempotent levels and effective hint floor for theory/workbook/SQL grading. No private rubric access or assessment hints. Korean pedagogy emphasizes retrieval checks, targeted corrections, consent before abandoning for separate example. Four public tutor trial scenarios; real model quality remains untested. CI pending.

- [x] ebdd377 Linux CI: 211/213 passed; stale tool/scenario count tests updated to 29/28. Added 210 authored staged prompts covering 70 theory concepts; concept identity only, private answers/choices/checks unused, generic fallback for legacy and practical tasks. Bank audit enforces complete three-level mapping. Clarified LEFT JOIN cardinality and bound combo assumptions (3 study items); replaced redundant composite-key distractors, completed consolidation explanation. Assessment banks and answer indices unchanged. Not full semantic certification, model-quality or exam-frequency validation. CI pending.

- [x] 502f9fc Linux CI passed at inspection; Windows still running. Authored 231 staged practical prompts across all 68 generated Excel and 9 portable SQL variants. Runtime selects by kind/topic/variant identity only; does not read rubric, question, seed or learner file. Generic fallback for legacy/unknown identity. Tests audit exact registry coverage, seed/private-data invariance, file byte preservation and assisted grading after restart. Guided native Office tasks remain separate; no native or real teaching-quality claim. New CI pending.

- [x] a61e861 Linux CI passed at inspection; Windows still running. Added 85 checklist-specific troubleshooting prompts for all 21 native-guided tasks, guide_coach MCP/CLI (30 tools) with explicit replaceable learner-confirmed checkpoints, resume and next-check routing. No file mutation, automatic completion, grading or native verification. Frozen checklist mismatch falls back to generic support. Live assessment/ordinary pending task and missing artifacts block coaching. Added full registry, persistence/correction, explicit completion and MCP tests. CI pending.

- [x] 07966f0 CI 219/220 Linux tests passed; one guide-coaching test used full status for compact-only field. Fixed test and added explicit post-report assertion. Previous successful Windows CI 50910506430: synthetic history full 1,040,934 B / compact 7,545 B; 10k attempts 2,114,091 B and 63.49/63.19/24.23/97.23 ms status/recommend/report/save. Added grade-one combined real MCP subprocess workflow across restarts (assisted theory, synthetic workbook, portable SQL, guide checkpoint, exam/review, evidence separation). Added fail-closed static preflight inventory retained in CI artifact and a Korean Windows acceptance checklist. Existing prompt thresholds and portable scope unchanged. Actual Windows workstation, Claude, Office, official mapping and release remain unverified. New CI pending.

- [x] 16bbe92 Windows/Linux CI passed incl. cross-session MCP and static preflight. Added 97 independently transcribed calculation/logic answer oracles, integrated into bank audit and CI inventory, plus internal topic/grade matrix cross-check. Clarified Null filtering wording in expansion-22-4 without changing answer index. Hardened snapshot attempt/review/checkpoint shapes and tested checksum-valid invalid records and restored checkpoints. Official source mapping, full semantic audit, real learner effectiveness and native runtime remain unverified. CI pending.

- [x] c4d9bf0 Linux CI passed at inspection; Windows still in progress. Reconfirmed KCCI announcement 2026-06-29 / effective 2027-01-01, all three official PDF attachments inaccessible. Two secondary comparison sources motivate 12 original edition-limited lesson sections and 12 practice questions (AI 6, Windows 3, ICT 3), mapped to existing concepts with unchanged separate assessments. Bank audit enforces section/item coverage and edition boundary; tests verify both grades and actual ordinary quiz reachability. Total theory bank 540, concepts 70. Existing curriculum topic-level mastery does not certify every supplement. Official term lists, full PDF mapping and frequency remain blocked. CI pending.
