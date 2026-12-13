# Product & architecture
## Product contract
One tutor owns the session. Student only answers, performs tasks and requests clarification. No need to choose a lesson, manage prompts or understand CLI. Ask one meaningful question per turn. Do not equate agreeable responses with mastery.
## Layers
1. Claude plugin: start, diagnose, teach, practice, review, mock-exam.
2. Versioned curriculum: grade × theory/practical × exam edition; explicit source verification.
3. Portable Python CLI: profile, verified attempts, review queue, original exercises and restricted grader.
4. Office adapters: native Office read-only inspection + separate demo capabilities; optional MCP; no unrestricted shell execution delegated to external servers.
5. Local learner workspace: no telemetry; .tutor stores profile, attempts and answer keys, generated artifacts separate. Keys are not a security boundary against a local owner; tutor must not expose them.
## Learning loop
Diagnose → explain → ask retrieval question → demo on separate file if needed → student practice → inspect/grade → targeted feedback → independent variation → schedule review. Mastery requires at least two independent successful attempts, no hints, and verified grading. A failed independent attempt resets current mastery streak. A question about understanding is not evidence.
## Boundaries
No answers in student artifacts; demo files separate. Never modify a student's submission to make it correct. Ask permission before screen access and restrict to approved Office file/window. Do not click through login, security prompts, downloads or unrelated personal data. If UI unavailable, guide student with text; if grading unavailable, mark unverified. Never claim full exam score from partial rubrics.
## State and privacy
One workspace per learner; explicit path, local only. Atomic replacement prevents partial JSON writes; OS advisory per-operation lock for local filesystems; simultaneous lessons remain unsupported. No personal info required. Tutor should avoid reading answer keys during teaching except after submission; no automatic uploads.
## Evidence
Runtime validation requires actual Windows Excel and Access and Claude Code. A portable workbook structural check does not recalculate formulas or verify Office behavior. Any benchmark must distinguish exact structural match from live semantic evaluation and human learning outcomes.
