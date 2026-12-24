# Portable validation receipt

Base: winterholic/comhwal-tutor `39ac4099076f471da62ed45f501fe2ab537be352` (local candidate, not pushed by QA).

Five changed files listed in `changes.sha256`. Candidate runtime fingerprint `2f6f7f72ca52b46eb1915e57e00ee4fea9106d649c4c8dbcf77936c863944211`; isolated CPython 3.11.18, exact lock dependencies, `runtime_guard.py verify` passed. Changes rotate previously supported Excel validation/print-layout workbook families into full timed diagnostic via least-exposed completed-form selection. Existing rubric, task counts/timing, first diagnostic form, independent assessment and official/native flags retained.

| Gate | Actual receipt |
|---|---|
| Red regression on baseline | 1 test, 2 grade-specific failures; `rotation-red.log` |
| Green focused regression | 2/2, 10.838s; `rotation-green.log` |
| Full pinned suite | 253 executed, 250 passed, 3 errors; 1611.772s; `fixed-tests.log`, status 1 |
| Baseline isolated MCP | 2/3 passed, one `initialize` request timeout; 149.071s; `repo-mcp-isolated.log` |
| Candidate isolated MCP | 0/3 passed, all `initialize` request timeout; 153.479s; `fixed-mcp-isolated.log` |
| Static preflight on final candidate | PASS (static inventory), `candidate-preflight-early.json`, status 0 |

MCP errors are real subprocess initialization timeouts at existing 20-second setting. Baseline reproduces the timeout, so it is not exclusive to candidate; cloud contention is plausible but not conclusively proved. No transport or timeout modifications made. The suite is not all green; require independent existing CI on exact candidate SHA. Native Office 2021/Windows and actual Claude/model execution NOT_RUN; no learner data, synthetic only, no official grading or release-ready claim. Official KCCI announcement page reverified with 2027-01-01 scope date; PDF bytes could not be re-retrieved in this run, so no new comprehensive official mapping claim.
