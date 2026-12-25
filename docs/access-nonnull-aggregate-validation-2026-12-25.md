# Grade 1 portable Access integrated variant 9 acceptance

Base exact repository main `089e67539817e171afdb2a10bbb48d999172276e`: all 206 original source blobs independently SHA-1 Git-object matched prior exact source checkout; candidate affects only five files (not the parallel theory-to-practice patch).

The task asks groups with at least two students with scores, but previous seven grade-1 variant 9 datasets have no stored NULL score rows. Thus COUNT(*) incorrectly received full acceptance and learner credit. Variant 7 already has stored-NULL coverage and remains unchanged.

Final regression (three identical test methods against base/candidate): actual base failed 3/3 (wrong COUNT(*) accepted by direct grade, ordinary Tutor and full timed assessment); candidate passed 3/3. The first timed test attempt assumed a deterministic second form ordering; raw logs retain that test-only issue. Final test accepts either least-exposed order and verifies all three variants. Actual final focused and adjacent suite: 29/29 pass. Candidate retains seven datasets and adds an eighth fixture to variant 9 only, testing zero, missing rows, stored NULL, all-null group, one score + null rows, exact two valid scores, tied SUM ordering. COUNT(Score) and WHERE Score IS NOT NULL with COUNT(*) are accepted; incorrect COUNT(*) passes 7/8, wrong exclusion of zero fails. Tutor records correct independent portable evidence after retry, refuses false success, and never marks official score or Office mastery. Canonical synthetic replay query updated to COUNT(Score).

Environment: Python 3.12.16, SQLite 3.55.0, openpyxl 3.1.5. Pinned Python 3.11 lock CI still required. Native Office 2021 / actual Claude / actual exam correctness NOT_RUN. No new theory items, no expanded 552/136 claim, no remote mutation or source sharing outside owner-authorized Library.

Actual grade-1 complete practical replay (real Tutor scripted synthetic path): EXIT=0, all 9 portable SQL variants and all 68 practice families independently passed; no unfinished or deferred targets, official/native flags false. This validates the corrected canonical answer in the full simulated route. Not actual learner outcomes.

Raw archive 27,778 bytes SHA256 `6d83e6f4e95f0b8443b7c1bcc3884e080d3dda8f8643bdfd80fcf9d2ef66b35b`. Independently verified all 206 base pins against main `987a91083906cda44d024fc9afda0e008d62959c`, allowing only the two exact prior unrelated transfer source/doc changes; no overlap. Pinned combined CI pending.
